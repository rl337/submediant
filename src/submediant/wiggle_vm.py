"""Integer PCM renderer for Wiggle v1–v3 and an opt-in Submediant modal engine.

Graph limits, oscillator tables and integer arithmetic mirror the reference
Wiggle JS runtime. Soundscape lineage and manifest identity are separate.
"""
from __future__ import annotations

import re

import numpy as np

from .song_model import (Recipe, RecipePlan, PlannedNode, FilterAsset, decode_node, encode_node,
    OscillatorNode, NoiseNode, InputNode, GainNode, MixNode, MultiplyNode,
    EnvelopeNode, LowpassNode, DelayNode, TransportNode, TuneNode, SplitNode, FilterNode,
    ImpulseNode, ModalNode, ModalMode)
from .wire_format import ENGINES, MODAL_ENGINE, accepts_engine

SAMPLE_RATE = 24_000
MAX_SAMPLES = 240_000
GENERATORS = {"noise", "sine", "square", "sawtooth", "triangle"}
NAME = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,47}\Z")
SHA256 = re.compile(r"[0-9a-f]{64}\Z")
RESERVED = {"constructor", "prototype", "__proto__"}

# Pinned integer synthesis tables from the Wiggle reference.
SINE_TABLE = np.array((
  0, 201, 402, 603, 804, 1005, 1206, 1407, 1608, 1809, 2009, 2210, 2410, 2611, 2811, 3012,
  3212, 3412, 3612, 3811, 4011, 4210, 4410, 4609, 4808, 5007, 5205, 5404, 5602, 5800, 5998, 6195,
  6393, 6590, 6786, 6983, 7179, 7375, 7571, 7767, 7962, 8157, 8351, 8545, 8739, 8933, 9126, 9319,
  9512, 9704, 9896, 10087, 10278, 10469, 10659, 10849, 11039, 11228, 11417, 11605, 11793, 11980, 12167, 12353,
  12539, 12725, 12910, 13094, 13279, 13462, 13645, 13828, 14010, 14191, 14372, 14553, 14732, 14912, 15090, 15269,
  15446, 15623, 15800, 15976, 16151, 16325, 16499, 16673, 16846, 17018, 17189, 17360, 17530, 17700, 17869, 18037,
  18204, 18371, 18537, 18703, 18868, 19032, 19195, 19357, 19519, 19680, 19841, 20000, 20159, 20317, 20475, 20631,
  20787, 20942, 21096, 21250, 21403, 21554, 21705, 21856, 22005, 22154, 22301, 22448, 22594, 22739, 22884, 23027,
  23170, 23311, 23452, 23592, 23731, 23870, 24007, 24143, 24279, 24413, 24547, 24680, 24811, 24942, 25072, 25201,
  25329, 25456, 25582, 25708, 25832, 25955, 26077, 26198, 26319, 26438, 26556, 26674, 26790, 26905, 27019, 27133,
  27245, 27356, 27466, 27575, 27683, 27790, 27896, 28001, 28105, 28208, 28310, 28411, 28510, 28609, 28706, 28803,
  28898, 28992, 29085, 29177, 29268, 29358, 29447, 29534, 29621, 29706, 29791, 29874, 29956, 30037, 30117, 30195,
  30273, 30349, 30424, 30498, 30571, 30643, 30714, 30783, 30852, 30919, 30985, 31050, 31113, 31176, 31237, 31297,
  31356, 31414, 31470, 31526, 31580, 31633, 31685, 31736, 31785, 31833, 31880, 31926, 31971, 32014, 32057, 32098,
  32137, 32176, 32213, 32250, 32285, 32318, 32351, 32382, 32412, 32441, 32469, 32495, 32521, 32545, 32567, 32589,
  32609, 32628, 32646, 32663, 32678, 32692, 32705, 32717, 32728, 32737, 32745, 32752, 32757, 32761, 32765, 32766,
  32767,
), dtype=np.int64)
TUNE_RATIOS = (4194304,4443710,4707947,4987896,5284492,5598724,5931642,6284355,6658043,7053950,7473400,7917792,8388608,8887421,9415894,9975792,10568984,11197448,11863283,12568711,13316085,14107901,14946800,15835583,16777216,17774841,18831788,19951585,21137968,22394897,23726566,25137421,26632170,28215802,29893600,31671166,33554432,35549682,37663576,39903169,42275935,44789793,47453133,50274843,53264341,56431603,59787201,63342333,67108864)
TUNE_SCALE = 1 << 24


def _record(v, label, allowed=None):
    if not isinstance(v, dict) or not all(isinstance(k, str) for k in v):
        raise ValueError(f"{label} must be a plain record")
    if allowed is not None and set(v).difference(allowed):
        raise ValueError(f"unsupported {label} field")
    return v


def _integer(v, lo, hi, label):
    if type(v) is not int or not lo <= v <= hi:
        raise ValueError(f"{label} must be an integer from {lo} to {hi}")
    return v


def _name(v):
    if not isinstance(v, str) or not NAME.fullmatch(v) or v in RESERVED:
        raise ValueError(f"invalid VM node/port name: {v!r}")
    return v


def _default(record, key, value):
    found = record.get(key)
    return value if found is None else found


def _ports(inputs, expected):
    if set(inputs) != set(expected):
        raise ValueError(f"expected named ports {sorted(expected)!r}")


def _params(params, input_names, specs, expected):
    _record(params, "node parameters", specs)
    _ports(input_names, expected)
    return {k: _integer(_default(params, k, default), lo, hi, k)
            for k, (default, lo, hi) in specs.items()}


def _normalize_node(raw):
    _record(raw, "node", {"id", "op", "params", "inputs"})
    id_ = _name(raw.get("id"))
    op = raw.get("op")
    if not isinstance(op, str):
        raise ValueError("invalid VM operation")
    params = _record(_default(raw, "params", {}), "node parameters")
    connections = _record(_default(raw, "inputs", {}), "node inputs")
    inputs = {_name(k): _name(connections[k]) for k in sorted(connections)}

    fixed = {
        "gain": ({"gainMilli": (1000, 0, 2000)}, ["in"]),
        "multiply": ({}, ["signal", "mod"]),
        "envelope": ({"attackMs": (10, 0, 10000), "releaseMs": (100, 0, 10000)}, ["in"]),
        "lowpass": ({"alphaMilli": (180, 1, 1000), "tailMs": (100, 0, 2000)}, ["in"]),
        "delay": ({"delayMs": (100, 1, 2000)}, ["in"]),
        "split3": ({}, ["in"]),
        "tune": ({"durationMs": (800, 1, 10000), "semitones": (0, -24, 24)}, ["in"]),
    }
    if op in GENERATORS:
        specs = {"durationMs": (800, 1, 10000), "amplitudeMilli": (800, 0, 1000)}
        specs.update(seed=(337, 1, 0xffffffff)) if op == "noise" else specs.update(
            frequencyMilliHz=(220000, 1, 12000000), phase=(0, 0, 0xffffffff)
        )
        normalized = _params(params, inputs, specs, [])
    elif op in fixed:
        specs, expected = fixed[op]
        normalized = _params(params, inputs, specs, expected)
    elif op == 'impulse':
        normalized = _params(params, inputs, {
            'durationMs': (1, 1, 10000), 'amplitudeMilli': (1000, 0, 1000)}, [])
    elif op == 'modal':
        _record(params, 'modal parameters', {'modes', 'tailMs'})
        _ports(inputs, ['in'])
        modes = params.get('modes')
        if not isinstance(modes, list) or not 1 <= len(modes) <= 32:
            raise ValueError('modal requires one to 32 modes')
        normalized_modes = []
        for mode in modes:
            _record(mode, 'modal mode', {'a1Q30', 'a2Q30', 'b1Q30'})
            checked = ModalMode(mode.get('a1Q30'), mode.get('a2Q30'), mode.get('b1Q30'))
            normalized_modes.append(dict(a1Q30=checked.a1_q30, a2Q30=checked.a2_q30, b1Q30=checked.b1_q30))
        normalized = dict(modes=normalized_modes,
                          tailMs=_integer(_default(params, 'tailMs', 1000), 0, 2000, 'tailMs'))
    elif op == "input":
        _record(params, "external input", {"name", "maxDurationMs"})
        _ports(inputs, [])
        normalized = {"name": _name(params.get("name")),
                      "maxDurationMs": _integer(_default(params, "maxDurationMs", 2000), 1, 10000, "maxDurationMs")}
    elif op == "mix":
        _record(params, "mixer", {"weights"})
        if not 2 <= len(inputs) <= 8:
            raise ValueError("mixers require two to eight inputs")
        weights = _record(_default(params, "weights", dict.fromkeys(inputs, 1000)), "mix weights")
        _ports(weights, inputs)
        normalized = {"weights": {k: _integer(weights[k], 0, 2000, "mix weight") for k in inputs}}
    elif op == "transport":
        _record(params, "transport", {"durationMs", "points"})
        _ports(inputs, ["in"])
        duration = _integer(_default(params, "durationMs", 800), 1, 10000, "durationMs")
        points = _default(params, "points", [{"atMs": 0, "positionMilli": 0},
                                               {"atMs": duration, "positionMilli": 1000}])
        if not isinstance(points, list) or not 2 <= len(points) <= 64:
            raise ValueError("a transport curve needs 2–64 points")
        points = [
            {"atMs": _integer(_record(point, "transport point", {"atMs", "positionMilli"}).get("atMs"),
                              0, duration, "curve time"),
             "positionMilli": _integer(point.get("positionMilli"), 0, 1000, "source position")}
            for point in points
        ]
        times = [x["atMs"] for x in points]
        if times[0] != 0 or times[-1] != duration or any(a >= b for a, b in zip(times, times[1:])):
            raise ValueError("transport times must increase from zero to the duration")
        normalized = {"durationMs": duration, "points": points}
    elif op == "filter":
        _record(params, "filter reference", {"recipeHash"})
        ref = params.get("recipeHash")
        if not isinstance(ref, str) or not SHA256.fullmatch(ref):
            raise ValueError("invalid filter recipe hash")
        normalized = {"recipeHash": ref}
    else:
        raise ValueError(f"unsupported VM operation {op!r}")
    return {"id": id_, "op": op, "params": normalized, "inputs": inputs}


def _graph(raw):
    _record(raw, "recipe", {"version", "engine", "kind", "nodes", "output"})
    version, engine, kind = raw.get("version"), raw.get("engine"), raw.get("kind")
    if type(version) is not int or version != 1 or not isinstance(engine,str) or engine not in ENGINES or not isinstance(kind,str) or kind not in {"sound", "filter"}:
        raise ValueError("unsupported VM recipe version, engine or kind")
    raw_nodes = raw.get("nodes")
    if not isinstance(raw_nodes, list) or not 1 <= len(raw_nodes) <= 64:
        raise ValueError("a VM graph needs 1–64 nodes")
    nodes = sorted((_normalize_node(n) for n in raw_nodes), key=lambda n: n["id"])
    by_id = {n["id"]: n for n in nodes}
    if len(by_id) != len(nodes):
        raise ValueError("duplicate node ID")
    external = {}
    split_uses = {n["id"]: 0 for n in nodes if n["op"] == "split3"}
    for n in nodes:
        op, p = n["op"], n["params"]
        if op in {'modal', 'impulse'} and engine != MODAL_ENGINE:
            raise ValueError('operation requires the Submediant modal engine')
        if (op == "transport" and engine == 'wiggle-vm-v1') or (op in {"split3", "tune"} and engine in {'wiggle-vm-v1', 'wiggle-vm-v2'}):
            raise ValueError("operation requires a newer engine")
        if op == "input":
            if kind != "filter" or p["name"] in external:
                raise ValueError("external inputs must be uniquely named filter ports")
            external[p["name"]] = p["maxDurationMs"] * 24
        for source in n["inputs"].values():
            if source in split_uses:
                split_uses[source] += 1
    if any(v > 3 for v in split_uses.values()):
        raise ValueError("splitter fanout greater than three")
    if kind == "filter" and not external:
        raise ValueError("filter must expose an input")
    output = _name(raw.get("output"))
    order, active, seen = [], set(), set()

    def visit(id_):
        if id_ in active:
            raise ValueError("signal cycle")
        if id_ in seen:
            return
        if id_ not in by_id:
            raise ValueError(f"missing node {id_}")
        active.add(id_)
        node = by_id[id_]
        for source in node["inputs"].values():
            visit(source)
        active.remove(id_)
        seen.add(id_)
        order.append(node)

    visit(output)
    if len(seen) != len(nodes):
        raise ValueError("every node must contribute to output")
    return {"version": 1, "engine": engine, "kind": kind, "nodes": nodes, "output": output}, order, external


def _library(entries):
    if not isinstance(entries, (list, tuple)):
        raise ValueError("filter library must be an array")
    result = {}
    for ent in entries:
        if isinstance(ent,FilterAsset):
            key=ent.recipe_hash
            if key in result: raise ValueError('filter library must have unique SHA-256 references')
            result[key]=ent.recipe
            continue
        _record(ent, "filter library entry")
        key = ent.get("recipeHash")
        if not isinstance(key, str) or not SHA256.fullmatch(key) or key in result:
            raise ValueError("filter library must have unique SHA-256 references")
        result[key] = ent.get("recipe")
    return result


def _recipe(value):
    if isinstance(value,Recipe): return value
    normalized,_,_=_graph(value)
    return Recipe.from_normalized(normalized)


def _recipe_ports(recipe):
    return {n.name:n.max_duration_ms*24 for n in recipe.nodes if isinstance(n,InputNode)}


def _recipe_order(recipe):
    by_id={n.id:n for n in recipe.nodes};seen=set();order=[]
    def visit(id_):
        if id_ in seen: return
        node=by_id[id_]
        for source in node.inputs.values(): visit(source)
        seen.add(id_);order.append(node)
    visit(recipe.output)
    return order


def _plan(raw, library, input_lengths, budget, depth=1, refs=frozenset()):
    if depth>8: raise ValueError('nested filter depth exceeds eight')
    recipe=_recipe(raw);ports=_recipe_ports(recipe)
    if set(input_lengths).difference(ports): raise ValueError('unknown external input')
    lengths,planned={},[]
    for node in _recipe_order(recipe):
        sizes={k:lengths[v] for k,v in node.inputs.items()};nested=None
        if isinstance(node,(OscillatorNode,NoiseNode,ImpulseNode)):
            length=node.duration_ms*24
        elif isinstance(node,InputNode):
            length=_integer(input_lengths.get(node.name,ports[node.name]),1,ports[node.name],'input sample count')
        elif isinstance(node,FilterNode):
            key=node.recipe_hash
            if key in refs or key not in library: raise ValueError('cyclic or missing reusable filter')
            inner=_recipe(library[key]);inner_ports=_recipe_ports(inner)
            if inner.kind!='filter' or not accepts_engine(recipe.engine,inner.engine):
                raise ValueError('invalid reusable filter definition or engine')
            _ports(sizes,inner_ports)
            nested=_plan(inner,library,sizes,budget,depth+1,refs|{key});length=nested.frames
        elif isinstance(node,(TransportNode,TuneNode)):
            length=node.duration_ms*24
            if isinstance(node,TuneNode):
                required=((length-1)*TUNE_RATIOS[node.semitones+24]+TUNE_SCALE-1)//TUNE_SCALE+1
                if sizes['in']<required: raise ValueError(f'tune needs at least {required} input samples')
        elif isinstance(node,DelayNode): length=sizes['in']+node.delay_ms*24
        elif isinstance(node,LowpassNode): length=sizes['in']+node.tail_ms*24
        elif isinstance(node,ModalNode): length=sizes['in']+node.tail_ms*24
        else: length=max(sizes.values())
        _integer(length,1,MAX_SAMPLES,'rendered sample count')
        budget[0]+=1
        budget[1]+=length+(sizes['in'] if isinstance(node,(TransportNode,TuneNode)) else 0)
        if isinstance(node,ModalNode): budget[1] += length*len(node.modes)
        if budget[0]>128 or budget[1]>16_000_000: raise ValueError('expanded VM graph exceeds its resource budget')
        lengths[node.id]=length;planned.append(PlannedNode(node,length,nested))
    return RecipePlan(recipe,tuple(planned),ports,lengths[recipe.output])


def normalize_recipe(recipe, library=()):
    """Return the same default-filled, ID-sorted recipe as the JS reference."""
    return _plan(recipe, _library(library), {}, [0, 0]).recipe.to_wire()


# Alias for integrations using that name; hashing/JSON encoding are separate.
canonicalize_recipe = normalize_recipe


def _trunc_div(n, d):
    return (np.abs(n) // d) * np.sign(n)


def _saturate(n):
    return np.clip(n, -32768, 32767).astype(np.int32, copy=False)


def _oscillator(node, length):
    op=node.op
    if op == "noise":
        seed = node.seed
        value = np.zeros(length, dtype=np.int64)
        for i in range(length):
            seed ^= (seed << 13) & 0xffffffff
            seed ^= seed >> 17
            seed ^= (seed << 5) & 0xffffffff
            value[i] = (seed >> 16) - 32768
    else:
        increment = node.frequency_millihz * (1 << 32) // 24_000_000
        phase = (np.arange(length, dtype=np.int64) * increment + node.phase) & 0xffffffff
        if op == "square":
            value = np.where(phase < 0x80000000, 32767, -32768)
        elif op == "sawtooth":
            value = (phase >> 16) - 32768
        else:
            quadrant = phase >> 30
            within = phase & 0x3fffffff
            if op == "triangle":
                position = within >> 15
                value = np.select([quadrant == 0, quadrant == 1, quadrant == 2],
                                  [position, 32767-position, -position], default=position-32767)
            else:
                position = np.where(quadrant % 2 == 0, within, 0x40000000-within)
                index = position >> 22
                fraction = position & 0x3fffff
                value = SINE_TABLE[index] + ((SINE_TABLE[np.minimum(index+1, 256)] -
                                              SINE_TABLE[index]) * fraction >> 22)
                value = np.where(quadrant >= 2, -value, value)
    return _saturate(_trunc_div(value * node.amplitude_milli, 1000))


def _lowpass(samples, length, alpha):
    # The first-order recurrence stays inside the int16 range; no intermediate
    # overflow and no rounding-to-nearest at this node.
    result = [0] * length
    last = 0
    for i, frame in enumerate(samples.tolist()):
        delta = (frame - last) * alpha
        last += delta // 1000 if delta >= 0 else -((-delta) // 1000)
        result[i] = last
    for i in range(len(samples), length):
        delta = -last * alpha
        last += delta // 1000 if delta >= 0 else -((-delta) // 1000)
        result[i] = last
    return np.asarray(result, dtype=np.int32)


def _interpolate(samples, addr, scale):
    index = addr // scale
    fract = addr % scale
    left = samples[index].astype(np.int64)
    right = samples[np.minimum(index + 1, len(samples) - 1)].astype(np.int64)
    return _saturate(_trunc_div(left * (scale - fract) + right * fract, scale))


def _transport(samples, node, length):
    coords = [( (2 * x.at_ms * (length - 1) + node.duration_ms) // (2 * node.duration_ms),
                x.position_milli * (len(samples) - 1) * 65536 // 1000)
              for x in node.points]
    out = np.empty(length, dtype=np.int32)
    begin = 0
    for (t0, a0), (t1, a1) in zip(coords, coords[1:]):
        frames = np.arange(begin, t1 + 1, dtype=np.int64)
        delta = a1 - a0
        # Exact fixed-point interpolation. With the Wiggle bounds, NumPy
        # int64 handles the product directly, unlike JS double integers.
        address = a0 + _trunc_div(delta * (frames - t0), t1 - t0)
        out[begin:t1 + 1] = _interpolate(samples, address, 65536)
        begin = t1 + 1
    return out


def _execute(plan: RecipePlan, external, observe=None, scope=()):
    buffers = {}
    for planned in plan.nodes:
        node,length,nested=planned.node,planned.frames,planned.nested
        sources = {k: buffers[v] for k,v in node.inputs.items()}
        a = sources.get("in")
        if isinstance(node,(OscillatorNode,NoiseNode)):
            out = _oscillator(node,length)
        elif isinstance(node,ImpulseNode):
            out = np.zeros(length,dtype=np.int32)
            out[0] = 32767*node.amplitude_milli//1000
        elif isinstance(node,ModalNode):
            from .modal_synthesis import render_modal
            out = render_modal(a,length,node.modes)
        elif isinstance(node,InputNode):
            out = external[node.name]
        elif isinstance(node,FilterNode):
            out = _execute(nested,sources,observe,(*scope,node.id))
        elif isinstance(node,SplitNode):
            out = a
        elif isinstance(node,GainNode):
            out = _saturate(_trunc_div(a.astype(np.int64)*node.gain_milli,1000))
        elif isinstance(node,MixNode):
            accum = np.zeros(length,dtype=np.int64)
            for key,samples in sources.items():
                accum[:len(samples)] += samples.astype(np.int64)*node.weights[key]
            out = _saturate(_trunc_div(accum,1000))
        elif isinstance(node,MultiplyNode):
            v,mod=sources["signal"],sources["mod"]
            out=np.zeros(length,dtype=np.int32); n=min(len(v),len(mod))
            out[:n]=_saturate(_trunc_div(v[:n].astype(np.int64)*mod[:n],32768))
        elif isinstance(node,EnvelopeNode):
            f=np.arange(length,dtype=np.int64);gain=np.full(length,1000,dtype=np.int64)
            if node.attack_ms:
                np.minimum(gain,f*1000//(node.attack_ms*24),out=gain)
            if node.release_ms:
                np.minimum(gain,(length-1-f)*1000//(node.release_ms*24),out=gain)
            gain[-1]=0
            out=_saturate(_trunc_div(a.astype(np.int64)*gain,1000))
        elif isinstance(node,LowpassNode):
            out=_lowpass(a,length,node.alpha_milli)
        elif isinstance(node,DelayNode):
            out=np.zeros(length,dtype=np.int32);out[node.delay_ms*24:]=a
        elif isinstance(node,TransportNode):
            out=_transport(a,node,length)
        elif isinstance(node,TuneNode):
            addr=np.arange(length,dtype=np.int64)*TUNE_RATIOS[node.semitones+24]
            out=_interpolate(a,addr,TUNE_SCALE)
        else:
            raise ValueError(f'Unsupported executable node: {type(node).__name__}')
        buffers[node.id]=out
        if observe is not None:
            # Existing public trace callbacks receive detached wire records.
            observe(encode_node(node),out,scope)
    return buffers[plan.recipe.output]


def render_recipe(recipe, library=(), inputs=None, *, _observe=None):
    """Render a versioned graph to a one-dimensional int32 mono sample array.

    Args:
        recipe: Serialized sound/filter recipe or a typed Recipe. Declares its
            engine, nodes, and output; duration is determined by that graph.
        library: Dependency entries used by reusable filter references.
        inputs: Mapping of every named filter input to one-dimensional integer
            samples, or a record with ``sampleRate: 24000`` and ``samples``.
            Each input contains 1–240,000 samples in [-32768, 32767].
        _observe: Internal observation hook; applications normally omit it.

    Returns:
        numpy.ndarray: Signed int32 storage, shape ``(frames,)``, at 24,000 Hz.
        Signal values retain the VM's signed 16-bit range. For 16-bit bytes use
        ``pcm.astype('<i2').tobytes()``; the returned array is not a WAV file.

    Raises:
        ValueError: Unsupported engine/graph, exceeded limits, invalid input
            samples, or missing/mismatched filter ports.

    This is graph synthesis, not a note-to-instrument performance or a complete
    sequence replay. Engine acceptance is bounded by the supported fixtures;
    it does not establish complete interoperability with every upstream graph.
    """
    external = {}
    for port, samples in _record({} if inputs is None else inputs, "external inputs").items():
        if isinstance(samples, dict):
            if samples.get("sampleRate") != SAMPLE_RATE:
                raise ValueError("external audio must be mono 24 kHz")
            samples = samples.get("samples")
        a = np.asarray(samples)
        if (a.ndim != 1 or not 1 <= len(a) <= MAX_SAMPLES or a.dtype.kind not in "iu"
                or int(a.min()) < -32768 or int(a.max()) > 32767):
            raise ValueError("external audio must be int16-range mono PCM")
        external[port] = a.astype(np.int32, copy=False)
    plan = _plan(recipe, _library(library), {k: len(a) for k, a in external.items()}, [0, 0])
    if set(plan.inputs) != set(external):
        raise ValueError("every named filter input requires PCM")
    return _execute(plan, external, _observe)
