"""Logical monitoring groups for Wiggle's song phrases and seven kit voices.

These scope taps are not exported stems. Final clipping, bus gain, room effects
and summation belong to the actual timeline mixer, not these group previews.
"""

from dataclasses import dataclass
from collections import defaultdict
import re

import numpy as np

from .trace import NodeTrace, RenderTrace
from .sequence import Bundle, js_round


_MUSIC = {
    'music/lead': 'Lead voice',
    'music/reply': 'Plucked voice',
    'music/harmony': 'Harmony voice',
    'music/bass': 'Bass voice',
    'music/other': 'Other phrase voices',
}
_DRUMS = {
    'deep-hull-kick': ('drum/kick', 'Kick'),
    'parade-snare': ('drum/snare', 'Snare'),
    'kit-high-tom': ('drum/high-tom', 'High tom'),
    'kit-low-tom': ('drum/low-tom', 'Low tom'),
    'kit-hat-closed': ('drum/closed-hat', 'Closed hat'),
    'kit-hat-open': ('drum/open-hat', 'Open hat'),
    'kit-crash': ('drum/crash', 'Crash cymbal'),
}
_STAGE = {
    'sine': 'Sine oscillator', 'triangle': 'Triangle oscillator',
    'square': 'Square oscillator', 'sawtooth': 'Sawtooth oscillator',
    'noise': 'Noise source', 'envelope': 'Envelope', 'transport': 'Transport',
    'delay': 'Delay', 'lowpass': 'Low-pass filter', 'gain': 'Gain',
    'mix': 'Mixer', 'multiply': 'Modulator', 'split3': 'Signal split',
    'tune': 'Tuning', 'filter': 'Filter', 'input': 'Input',
}
_BRANCH = re.compile(r'(n\d+)[a-z]\Z')
_PUBLISHED_GENERATORS = ('square','sine','triangle','sawtooth','noise')


@dataclass(frozen=True)
class FaceSection:
    id: str
    label: str
    node_ids: tuple[str, ...]
    nodes: tuple[NodeTrace, ...]
    settings: tuple[dict, ...]

    def peak(self, frame, end):
        """Largest actual sample peak from nodes in this section."""
        peak=0
        for trace in self.nodes:
            lo=max(frame,trace.start_frame)-trace.start_frame
            hi=min(end,trace.start_frame+len(trace.samples))-trace.start_frame
            if lo < hi:
                peak=max(peak,int(np.abs(trace.samples[lo:hi]).max(initial=0)))
        return peak


@dataclass(frozen=True)
class ComponentFace:
    id: str
    label: str
    sections: tuple[FaceSection, ...]
    ports: tuple[dict, ...]


@dataclass(frozen=True)
class InstrumentGroup:
    key: str
    label: str
    kind: str
    start_frame: int
    samples: np.ndarray
    node_labels: tuple[str, ...]
    nodes: tuple[NodeTrace, ...]
    settings: tuple[dict, ...] = ()
    group_id: str | None = None
    group_label: str | None = None
    defined: bool = False
    component: ComponentFace | None = None

    def _clip(self, frame, end):
        lo = max(0,frame-self.start_frame)
        hi = min(len(self.samples),end-self.start_frame)
        return self.samples[lo:hi] if lo < hi else self.samples[0:0]

    def peak(self, frame, end):
        """Unnormalized absolute sample peak over a half-open frame window."""
        return int(np.abs(self._clip(frame,end).astype(np.int64)).max(initial=0))

    def active_nodes(self, frame, end, limit=4):
        """Strongest actual node spans overlapping this interval."""
        scored=[]
        for i,n in enumerate(self.nodes):
            lo=max(frame,n.start_frame)-n.start_frame
            hi=min(end,n.start_frame+len(n.samples))-n.start_frame
            if hi > lo:
                peak=int(np.abs(n.samples[lo:hi]).max(initial=0))
                if peak:
                    scored.append((-peak,i,n))
        return tuple(n for _,_,n in sorted(scored)[:limit])


def _voice_role(nodes, prefix):
    """Reconstruct the published harmony compiler voice tag from its topology.

    Unknown graphs are deliberately left unclassified. The role map depends on
    graph shape and published parameter signatures, not a frequency heuristic.
    """
    osc=nodes.get(prefix+'s')
    env=nodes.get(prefix+'e')
    if not osc or osc['op'] not in _PUBLISHED_GENERATORS or not env or env['op']!='envelope':
        return 'music/other'
    f=nodes.get(prefix+'f',{})
    q=nodes.get(prefix+'q',{})
    z=nodes.get(prefix+'z',{})
    m=nodes.get(prefix+'m',{})
    h=nodes.get(prefix+'h',{})
    source=env.get('inputs',{}).get('in')
    op=osc['op']
    duration=osc.get('params',{}).get('durationMs',0)
    attack,release=(env.get('params',{}).get(k) for k in ('attackMs','releaseMs'))

    def envelope(a,r):
        return (attack,release)==(min(a,int(duration*.27+.5)),min(r,int(duration*.66+.5)))

    if source==prefix+'m' and m.get('op')=='mix':
        inputs=set(m.get('inputs',{}).values())
        if op=='triangle' and q.get('op')=='sawtooth' and f.get('op')=='lowpass' and inputs=={prefix+'s',prefix+'f'}:
            if f.get('params',{}).get('alphaMilli')==180 and f.get('inputs',{}).get('in')==prefix+'q' and (envelope(32,72) or envelope(5,15)):
                return 'music/lead'
        if op=='triangle' and q.get('op')=='sine' and f.get('op')=='sine' and inputs=={prefix+'s',prefix+'q',prefix+'f'} and (envelope(24,90) or envelope(5,15)):
            return 'music/lead'
        if op=='triangle' and z.get('op')=='envelope' and z.get('inputs',{}).get('in')==prefix+'q' and inputs=={prefix+'s',prefix+'z'}:
            if q.get('op')=='sine' and envelope(3,42):
                return 'music/lead'
            if q.get('op')=='square' and envelope(21,135):
                return 'music/reply'
        if op=='sine' and h.get('op')=='sine' and inputs=={prefix+'s',prefix+'h'} and envelope(9,215):
            return 'music/lead'
    if source==prefix+'f' and op=='square' and f.get('op')=='lowpass' and f.get('inputs',{}).get('in')==prefix+'s':
        alpha=f.get('params',{}).get('alphaMilli')
        if alpha==105 and envelope(15,80):
            return 'music/harmony'
        if alpha==210 and envelope(3,22):
            return 'music/lead'
    if source==prefix+'s' and ((op=='triangle' and envelope(6,44)) or (op=='sine' and envelope(22,138))):
        return 'music/bass'
    return 'music/other'


def harbor_visual_rig(sequence):
    """Explicit authoring helper for the Harbor album's known compiler.

    The generic renderer never calls this profile automatically. A caller can
    export its result as JSON and adapt channel labels and routing as desired.
    """
    sources=defaultdict(list)
    for bundle, assets in sequence['assets'].items():
        for a in assets:
            recipe=a.get('recipe')
            if not recipe:
                continue
            key=_DRUMS.get(a['id'])
            if key:
                sources[key[0]].append(dict(bundle=bundle,asset=a['id']))
            if not a['id'].startswith('harmony-phrase-'):
                continue
            graph={n['id']:n for n in recipe['nodes']}
            for n in graph.values():
                match=_BRANCH.fullmatch(n['id'])
                if match is None or n['id']!=match.group(1)+'e':
                    continue
                prefix=match.group(1)
                group=_voice_role(graph,prefix)
                sources[group].append(dict(bundle=bundle,asset=a['id'],
                    node=prefix+'d' if prefix+'d' in graph else prefix+'e'))
    groups=[]
    for gid,label,kind,names in (
        ('music','Voices','music',_MUSIC),
        ('drum','Drum kit','drum',dict(_DRUMS.values())),
    ):
        channels=[dict(id=k.split('/')[1],label=name,sources=sources[k])
                  for k,name in names.items() if k in sources]
        if channels:
            groups.append(dict(id=gid,label=label,kind=kind,channels=channels))
    return dict(version=1,groups=groups)


def _id(value, label):
    if not isinstance(value,str) or re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,79}',value) is None:
        raise ValueError(f"Invalid visual rig {label}")
    return value


def _label(value):
    if not isinstance(value,str) or not value.strip() or len(value)>160:
        raise ValueError('Expected visual rig label with 1–160 characters')
    return value


def _fields(value, required, optional=()):
    if not isinstance(value,dict) or not set(required)<=set(value) or not set(value)<=set(required)|set(optional):
        raise ValueError('Invalid visual rig fields')


def _component_defs(items):
    if not isinstance(items,list) or len(items)>128:
        raise ValueError('Expected 0–128 visual rig components')
    result={}
    for component in items:
        _fields(component,('id','label','sections'),('ports',))
        identifier=_id(component['id'],'component id')
        if identifier in result:
            raise ValueError(f'Duplicate visual component id: {identifier}')
        label=_label(component['label'])
        raw_sections=component['sections']
        if not isinstance(raw_sections,list) or not 1 <= len(raw_sections) <= 32:
            raise ValueError('Expected 1–32 sections per visual component')
        used_nodes=set()
        sections={}
        for section in raw_sections:
            _fields(section,('id','label','nodeIds'))
            sid=_id(section['id'],'section id')
            if sid in sections:
                raise ValueError(f'Duplicate visual section id: {sid}')
            nodes=section['nodeIds']
            if not isinstance(nodes,list) or not 1<=len(nodes)<=128:
                raise ValueError('Expected actual node IDs for visual section')
            validated=[]
            for node in nodes:
                _id(node,'section node id')
                if node in used_nodes:
                    raise ValueError(f'Duplicate visual section node: {node}')
                used_nodes.add(node)
                validated.append(node)
            sections[sid]=(sid,_label(section['label']),tuple(validated))
        raw_ports=component.get('ports',[])
        if not isinstance(raw_ports,list) or len(raw_ports)>128:
            raise ValueError('Expected 0–128 exposed visual component ports')
        ids=set()
        connectors=set()
        ports=[]
        for port in raw_ports:
            _fields(port,('id','label','direction','section','node'),('port',))
            pid=_id(port['id'],'component port id')
            if pid in ids:
                raise ValueError(f'Duplicate visual component port id: {pid}')
            ids.add(pid)
            section=_id(port['section'],'port section id')
            node=_id(port['node'],'port node id')
            if section not in sections or node not in sections[section][2]:
                raise ValueError(f'Visual port node {node} is outside section {section}')
            direction=port['direction']
            if direction not in ('in','out'):
                raise ValueError('Expected visual component port direction in or out')
            name=port.get('port')
            if 'port' in port and direction!='in':
                raise ValueError('Only an input visual port may name a native jack')
            if 'port' in port:
                _id(name,'native input port')
            connector=(direction,node,name)
            if connector in connectors:
                raise ValueError(f'Duplicate visual component boundary endpoint: {node}')
            connectors.add(connector)
            ports.append(dict(port,label=_label(port['label'])))
        result[identifier]=(identifier,label,tuple(sections.values()),tuple(ports))
    return result


def _face_boundary(component, taps, assets, graphs):
    ident,label,sections,ports=component
    sources={(b,a) for b,a,_ in taps}
    if len(sources)!=1:
        raise ValueError(f'Visual component {ident} must reference a single native graph asset')
    source=next(iter(sources))
    graph=graphs.get(source)
    if graph is None:
        raise ValueError(f'Visual component {ident} requires a native recipe')
    selected={n for _,_,nodes in sections for n in nodes}
    missing=selected-set(graph)
    if missing:
        raise ValueError(f'Visual component {ident} has unknown section node: {sorted(missing)[0]}')
    if any(node not in selected for _,_,node in taps):
        raise ValueError(f'Visual component {ident} must include its channel output tap')
    graph_output=assets[source]['recipe']['output']
    for port in ports:
        node=port['node']
        source_node=graph[node]
        pin=port.get('port')
        if port['direction']=='in':
            if pin is None:
                valid=source_node['op']=='input'
            else:
                incoming=source_node['inputs'].get(pin)
                valid=incoming is not None and incoming not in selected
        else:
            valid=node==graph_output or any(
                node in ext['inputs'].values()
                for nid,ext in graph.items() if nid not in selected
            )
        if not valid:
            raise ValueError(f'Visual port {port["id"]} is not a native component boundary')
    return source,ident,label,sections,ports


def _declared_rig(rig, assets, graphs):
    _fields(rig, ('version','groups'), ('components',))
    if type(rig['version']) is not int or rig['version']!=1:
        raise ValueError('Unsupported visual rig version')
    if not isinstance(rig['groups'],list) or len(rig['groups'])>128:
        raise ValueError('Expected at most 128 visual groups')
    components=_component_defs(rig.get('components',[]))
    gids=set()
    source_count=0
    for g in rig['groups']:
        _fields(g,('id','label','kind','channels'))
        gid=_id(g['id'],'group id')
        if gid in gids:
            raise ValueError(f'Duplicate visual group id: {gid}')
        gids.add(gid)
        label=_label(g['label'])
        kind=g['kind']
        if kind not in ('music','drum'):
            raise ValueError('Visual group kind must be music or drum')
        if not isinstance(g['channels'],list) or not 1<=len(g['channels'])<=128:
            raise ValueError('Expected 1–128 visual channels per group')
        ids=set()
        for channel in g['channels']:
            _fields(channel,('id','label','sources'),('component',))
            cid=_id(channel['id'],'channel id')
            if cid in ids:
                raise ValueError(f'Duplicate visual channel id: {gid}/{cid}')
            ids.add(cid)
            refs=channel['sources']
            if not isinstance(refs,list) or not refs:
                raise ValueError(f'Expected sources on visual channel {gid}/{cid}')
            source_count+=len(refs)
            if source_count>40000:
                raise ValueError('Too many visual rig sources')
            taps=[]
            local=set()
            for ref in refs:
                _fields(ref,('bundle','asset'),('node',))
                bk=ref['bundle']
                ak=ref['asset']
                if not isinstance(bk,str) or not isinstance(ak,str) or (bk,ak) not in assets:
                    raise ValueError(f'Unknown visual source asset: {bk!r}/{ak!r}')
                nk=ref.get('node')
                if 'node' in ref and (not isinstance(nk,str) or nk not in graphs.get((bk,ak),{})):
                    raise ValueError(f'Unknown visual source node: {bk}/{ak}/{nk!r}')
                if nk is None:
                    nk=assets[bk,ak].get('recipe',{}).get('output')
                tap=(bk,ak,nk)
                if tap in local:
                    raise ValueError(f'Duplicate visual source on {gid}/{cid}: {tap}')
                local.add(tap)
                taps.append(tap)
            face=None
            if 'component' in channel:
                ref=_id(channel['component'],'component reference')
                if ref not in components:
                    raise ValueError(f'Unknown visual component: {ref}')
                face=_face_boundary(components[ref],taps,assets,graphs)
            yield f'{gid}/{cid}',_label(channel['label']),kind,gid,label,taps,None,face


def _generic_rig(sequence, assets):
    roots=dict.fromkeys((e['bus'],e['bundle'],e['rootId']) for e in sequence['events'])
    aliases=defaultdict(set)
    for bus,bundle,asset in roots:
        aliases[asset].add((bus,bundle))
    for index,(bus,bundle,asset) in enumerate(roots,1):
        if (bundle,asset) not in assets:
            raise ValueError(f'Unknown visual source asset: {bundle!r}/{asset!r}')
        kind='drum' if bus=='drums' else 'music'
        output=assets[bundle,asset].get('recipe',{}).get('output')
        label=asset if len(aliases[asset])==1 else f'{asset} · {bundle} · {bus}'
        yield f'auto/{index}',label,kind,None,f'{bus.title()} bus',[(bundle,asset,output)],bus,None


def _ancestors(graph,node):
    seen=set()
    pending=[node]
    while pending:
        current=pending.pop()
        if current not in seen:
            seen.add(current)
            pending.extend(graph[current]['inputs'].values())
    return seen


def instrument_groups(sequence: dict, trace: RenderTrace) -> list[InstrumentGroup]:
    """Return actual observed signal taps in the authored rig or generic root order.

    An explicit visualRig contains sidecar-only display groups; it never
    enters native manifest hashing or audio replay. Only graph nodes needed
    by a channel are displayed as its source settings/telemetry. Without a
    rig, every actual placement root is surfaced, without inferring a kit.
    """
    start,stop=trace.start_frame,trace.stop_frame
    if stop is None or not trace.signals:
        raise ValueError('Render the trace before grouping instruments')
    assets={(b,a['id']):a for b,bundle in sequence['assets'].items() for a in bundle}
    graphs={key:{n['id']:n for n in a['recipe']['nodes']} for key,a in assets.items() if 'recipe' in a}
    declared='visualRig' in sequence
    if declared:
        specs=list(_declared_rig(sequence['visualRig'],assets,graphs))
    else:
        specs=list(_generic_rig(sequence,assets))
    if not specs:
        return []
    events={t['occurrence']:t for t in trace.events}
    captures=defaultdict(list)
    for rec in trace.nodes:
        if rec.occurrence in events and not any(isinstance(item,str) for item in rec.scope):
            captures[rec.bundle,rec.asset].append(rec)

    def scope_gain(event,scope):
        gain=event['gain']/(1000 if event['gainMode']=='milli' else 1)
        if event['bus']=='drums':
            gain*=sequence.get('drumGain',1)
        current=assets[event['bundle'],event['rootId']]
        for index in scope:
            track=current['tracks'][index]
            gain*=track['gainMilli']/1000
            current=assets[event['bundle'],track['sourceId']]
        return gain

    # Render native asset output for composition roots (or focus-independent
    # generic stems). These are real pinned samples, not node-activity proxies.
    cached_assets={}
    bundles={}
    def asset_data(bundle,asset):
        key=(bundle,asset)
        if key not in cached_assets:
            if bundle not in bundles:
                bundles[bundle]=Bundle(sequence['assets'][bundle])
            cached_assets[key]=bundles[bundle].render(asset)
        return cached_assets[key]

    def settings_for(bundle,asset,seen=frozenset()):
        if asset in seen:
            return ()
        native=graphs.get((bundle,asset))
        if native is not None:
            return tuple(native.values())
        graphless=assets[bundle,asset]
        for track in graphless.get('tracks',()):
            value=settings_for(bundle,track['sourceId'],seen|{asset})
            if value:
                return value
        return ()

    def composed_placements(event,wanted):
        bundle=event['bundle']
        def walk(source,scope,origin,lo,hi):
            if max(lo,start)>=min(hi,stop):
                return
            if source==wanted:
                yield scope,origin,max(lo,start),min(hi,stop)
            for i,t in enumerate(assets[bundle,source].get('tracks',())):
                child=t['sourceId']
                placement=origin+24*t['offsetMs']
                trim=24*t['trimStartMs']
                child_end=(len(asset_data(bundle,child)) if t['trimEndMs'] is None else 24*t['trimEndMs'])
                yield from walk(child,(*scope,i),placement-trim,max(lo,placement),min(hi,placement+child_end-trim))
        at=event['offsetFrames']
        yield from walk(event['rootId'],(),at-event['trimStartFrames'],at,event['endFrame'])

    # Bound retention of audio for dormant generic cards. Distinct inactive
    # channels can reuse one read-only silence buffer over the same excerpt.
    silence=np.zeros(stop-start,dtype=np.int32)
    silence.setflags(write=False)
    result=[]
    for key,label,kind,gid,group_label,taps,root_bus,raw_face in specs:
        pcm=None
        nodes=[]
        defs={}
        def add(offset,values,gain):
            nonlocal pcm
            if pcm is None:
                pcm=np.zeros(stop-start,dtype=np.int64)
            pcm[offset:offset+len(values)]+=js_round(values.astype(np.float64)*gain)
        for bundle,asset,node in taps:
            graph=graphs.get((bundle,asset),{})
            root_output=assets[bundle,asset].get('recipe',{}).get('output')
            pool=captures[bundle,asset]
            if node is not None:
                ances=_ancestors(graph,node)
                selected=[n for n in pool if n.node['id'] in ances and (root_bus is None or n.bus==root_bus)]
                nodes.extend(selected)
                for nid in sorted(ances):
                    d=graph[nid]
                    identity=(bundle,asset,d['id']) if kind=='drum' or len(taps)==1 else (d['op'],repr(d['params']))
                    defs.setdefault(identity,d)
                for n in selected:
                    if n.node['id']==node:
                        add(n.start_frame-start,n.samples,scope_gain(events[n.occurrence],n.scope))
                if declared and node!=root_output:
                    continue
            else:
                for d in settings_for(bundle,asset):
                    identity=(bundle,asset,d['id']) if kind=='drum' or len(taps)==1 else (d['op'],repr(d['params']))
                    defs.setdefault(identity,d)
            seen_output={(n.occurrence,n.scope) for n in pool if n.node['id']==node}
            for occurrence,event in events.items():
                if event['bundle']!=bundle or (root_bus is not None and event['bus']!=root_bus):
                    continue
                if not declared:
                    if event['rootId']!=asset:
                        continue
                    at=event['offsetFrames']
                    placements=[((),at-event['trimStartFrames'],max(at,start),min(event['endFrame'],stop))]
                    # Expose actual traced nodes inside the stem rather than
                    # inserting fake launch telemetry for a composition.
                    if not graph:
                        nodes.extend(n for n in trace.nodes if n.occurrence==occurrence and n.bus==event['bus'])
                else:
                    placements=composed_placements(event,asset)
                for scope,origin,lo,hi in placements:
                    if (occurrence,scope) in seen_output or lo>=hi:
                        continue
                    values=asset_data(bundle,asset)[lo-origin:hi-origin]
                    add(lo-start,values,scope_gain(event,scope))
        if pcm is None:
            pcm=silence
        else:
            pcm=pcm.astype(np.int32)
            pcm.setflags(write=False)
        settings=tuple(defs.values())
        labels=tuple(sorted({_STAGE.get(d['op'],d['op']) for d in settings}))
        face=None
        if raw_face is not None:
            source,ident,face_label,parts,ports=raw_face
            graph=graphs[source]
            pool=captures[source]
            sections=tuple(FaceSection(
                sid,part_label,node_ids,tuple(n for n in pool if n.node['id'] in node_ids),
                tuple(graph[nid] for nid in node_ids),
            ) for sid,part_label,node_ids in parts)
            face=ComponentFace(ident,face_label,sections,ports)
        result.append(InstrumentGroup(key,label,kind,start,pcm,labels,tuple(nodes),settings,gid,group_label,declared,face))
    return result
