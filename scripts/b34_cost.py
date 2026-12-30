"""Timing study at 391d71b. Use taskset and a single OpenBLAS thread."""
from dataclasses import replace
from hashlib import sha256
import json
import math
from pathlib import Path
from statistics import median
import sys
from time import process_time_ns
import tracemalloc

import numpy as np
from pyiv import get_injector

from acceptance.fidelity import StudioBench, _same, _errors
from acceptance.playback import PlaybackSessions
from acceptance.ports import contact_points, mobility
from acceptance.stages import observations
from submediant.luthier_bridge import BridgeAssembler, Soundboard
from submediant.luthier_family_config import FamilyCandidateConfig
from submediant.luthier_sparse_bridge import MomentBridge


def digest(x):
    return sha256(np.asarray(x).tobytes()).hexdigest()


def emit(**kw):
    print(json.dumps(kw, allow_nan=False), flush=True)


def stat():
    fn = Path('/sys/fs/cgroup/cpu.stat')
    if fn.exists():
        emit(cgroup=fn.read_text())


GESTURES = (('piano', 60, .45), ('piano', 67, .45), ('piano', 55, .32),
            ('piano', 72, .65), ('kit', 0, .45), ('kit', 0, .70))
EDITS = {'piano': (.009, .014), 'kit': (0, 4)}
BUDGET = {'piano': (18, 16), 'kit': (2048, 1024)}
PITCHES = ((82,110,147), (330,440,587), (1320,1760,2349))


def capture(sessions, gesture, setting, reduced):
    kind, pitch, velocity = gesture
    count = BUDGET[kind][reduced]
    row, timing = StudioBench(sessions).capture(*gesture, setting, count if reduced else None, False)
    assert row.budget == count and min(timing.values()) > 0
    data = dict(wav=row.wav, budget=row.budget, gesture=row.gesture,
                frames=len(row.signals['pcm16']),
                taps={k:digest(x) for k,x in row.signals.items()})
    if kind == 'piano':
        assert data['frames'] == 4800 + row.definition.tail_frames
    assert row.signals['master'][4800:].any()
    emit(session=gesture, setting=setting, render=row.render, budget=count, **timing)
    historic = observations('retry', *gesture)
    if gesture not in GESTURES[2:4]:
        assert len(historic) == 8
        matching = [r for r in historic if r['setting']==setting and r['budget']==count]
        assert len(matching)==2 and all(r['wav']==row.wav and r['gesture']==row.gesture for r in matching)
    return row, data, timing


def assembler(cls):
    class Selected(FamilyCandidateConfig):
        def get_bridge_assembler_class(self): return cls
    return get_injector(Selected()).inject(BridgeAssembler)


def boards(cls):
    board = Soundboard(pins=64 if cls is BridgeAssembler else 9)
    return board, replace(board, bridge_kg=.032, width_m=.34)


def sets(pitches):
    a,b,c = contact_points(pitches)
    return (a,b,c), (a,replace(b, position=.39, spring_n_m=132.),c)


def system_reading(system, pitches):
    start = process_time_ns()
    response = mobility(system,pitches)
    elapsed = process_time_ns()-start
    data = dict(fields=[digest(getattr(system,k)) for k in ('mass','stiffness','damping','ports')],
                response=digest(response), norm=float(np.linalg.norm(response)))
    assert data['norm'] > 0
    return data, response, elapsed


def freeze():
    result = dict(sessions={}, controls={})
    for g in GESTURES:
        for v in EDITS[g[0]]:
            for small in (False,True):
                row, data, timing = capture(PlaybackSessions(), g,v,small)
                result['sessions'][str((g,v,small))] = dict(data=data, render=row.render, timing=timing)
    for pitches in PITCHES:
        for cls in (BridgeAssembler,MomentBridge):
            model = assembler(cls)
            for i,board in enumerate(boards(cls)):
                for j,strings in enumerate(sets(pitches)):
                    data, _, cost = system_reading(model.assemble(board,strings), pitches)
                    result['controls'][str((pitches,i,j,cls.__name__))] = data
                    emit(grid=pitches, model=cls.__name__, board=i, strings=j, sweep_ns=cost)
    return result


def balanced(reference, choose):
    for g in GESTURES:
        readings, times = [], []
        for value in EDITS[g[0]]:
            rows = []
            for small in (False,True,True,False):
                owner = choose(g[0], small)
                row, data, timing = capture(owner, g,value,small)
                expected = reference['sessions'][str((g,value,small))]
                assert data == expected['data']
                assert (row.render != expected['render']) == (g[0]=='piano' and small)
                rows.append(row)
                times.append(sum(timing.values())/1e6)
            a,b,c,d = rows
            assert _same(a,d) and _same(b,c)
            assert a.gesture == b.gesture and a.render != b.render
            readings.extend((a,b))
        a,c,b,d = readings
        assert a.gesture == b.gesture
        for original, edited in ((a,b),(c,d)):
            assert original.render != edited.render and original.wav != edited.wav
            assert not np.array_equal(original.signals['pcm16'],edited.signals['pcm16'])
        signal,edit = _errors((a,b,c,d), 'pcm16')
        edits = signal<.05 and edit<.25 and (g[0]=='piano' or signal==edit==0)
        fast = all(times[i]<=2000 for i in (1,2,5,6))
        emit(re35=g,times=times,errors=[signal,edit],frames=len(a.signals['pcm16']),edits=edits,fast=fast)


def cost(model, sequence):
    start = process_time_ns()
    for board, strings in sequence:
        model.assemble(board, strings)
    return (process_time_ns()-start)/len(sequence)


def workload(cls, scenario, index, pitches):
    b = boards(cls)
    ss = sets(pitches)
    if scenario=='miss':
        return [(b[i%2],ss[i//2%2]) for i in range(100)]
    return [(b[index],ss[i%2]) for i in range(100)]


def allocations(model, batch, prep):
    tracemalloc.start()
    try:
        if prep:
            model.assemble(*batch[-1])
        retained = tracemalloc.get_traced_memory()[0]
        tracemalloc.reset_peak()
        returned = model.assemble(*batch[0])
        return retained, tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()


def breakeven(control, miss, hit):
    if hit>=control:
        return None
    return max(1, math.floor((miss-hit)/(control-hit))+1)


def sequence_cpu(models,batch):
    start = process_time_ns()
    for model,(board,strings) in zip(models,batch,strict=True):
        model.assemble(board,strings)
    return (process_time_ns()-start)/len(batch)


def compare_time(pitches, cls, scenario, index):
    samples = [[],[]]
    peaks = [[],[]]
    held = [[],[]]
    kinds = (BridgeAssembler, cls)
    calls = [workload(c,scenario,index,pitches) for c in kinds]
    for c,batch in zip(kinds,calls,strict=True):
        cost(assembler(c),batch[:2])
    for i in range(9):
        for j in (i%2,1-i%2):
            if scenario=='cold':
                models = [assembler(kinds[j]) for _ in range(100)]
            else:
                model = assembler(kinds[j])
                model.assemble(*calls[j][-1])
                models = [model]*100
            samples[j].append(sequence_cpu(models,calls[j]))
    for i in range(9):
        for j in (i%2,1-i%2):
            batch = calls[j]
            if i%2:
                batch = batch[1:]+batch[:1]
            current,peak = allocations(assembler(kinds[j]),batch,scenario in ('warm','miss'))
            held[j].append(current)
            peaks[j].append(peak)
    result = dict(ns=list(map(median,samples)), peak=list(map(median,peaks)),
                  retained=list(map(median,held)),windows=samples)
    emit(re56=pitches,case=scenario,board=index,**result)
    return result


class GroupedSessions(PlaybackSessions):
    def plan(self, config, instrument, part, frames, observed):
        from submediant.piano_equipment import PianoAudio, PianoFactory
        from submediant.piano_panel_radiation import GroupedPanelTransfer

        class Grouped(PianoAudio):
            implementation_id = GroupedPanelTransfer.implementation_id

            def _board_kernel(self):
                profile = self.profile.action.radiation
                assert profile is not None
                return GroupedPanelTransfer.kernel(profile)

        class Factory(PianoFactory):
            def create(self, definition):
                observed.add(definition.profile.partials)
                return Grouped(definition, self.options)

            def implementation_identity(self):
                return (*super().implementation_identity(),Grouped.implementation_id)

        class Selected(config):
            def get_piano_factory_class(self): return Factory

        return super().plan(Selected,instrument,part,frames,observed)


def choose(kind,small):
    return GroupedSessions() if kind=='piano' and small else PlaybackSessions()


def grids(reference):
    from submediant.luthier_sparse_bridge import PreparedMomentBridge
    for pitches in PITCHES:
        kinds = (BridgeAssembler,MomentBridge,PreparedMomentBridge)
        models = [assembler(cls) for cls in kinds]
        for i,j in [(0,0),(0,1),(1,0),(1,1),(0,1),(0,0)]:
            costs, responses = [], []
            for k,model in enumerate(models):
                board = boards(kinds[k])[i]
                wires = sets(pitches)[j]
                row, response, elapsed = system_reading(model.assemble(board,wires),pitches)
                control = kinds[min(k,1)]
                assert row == reference['controls'][str((pitches,i,j,control.__name__))]
                costs.append(elapsed)
                responses.append(response)
            error = np.linalg.norm(responses[0]-responses[-1])/np.linalg.norm(responses[0])
            emit(grid=pitches, board=i, strings=j, relative=error, sweep_ns=costs)
        miss = compare_time(pitches, PreparedMomentBridge,'miss',None)
        for i in (0,1):
            cubic = compare_time(pitches, MomentBridge,'cubic',i)
            cold = compare_time(pitches, PreparedMomentBridge,'cold',i)
            warm = compare_time(pitches, PreparedMomentBridge,'warm',i)
            for label,price in [('cold',cold),('replacement',miss)]:
                n = price['ns'][1]
                marginal = warm['ns'][1]
                emit(pitches=pitches,board=i,start=label,
                     vs_dense=breakeven(warm['ns'][0],n,marginal),
                     vs_cubic=breakeven(cubic['ns'][1],n,marginal))


if __name__ == '__main__':
    mode, filename = sys.argv[1:]
    stat()
    if mode == 'freeze':
        data = freeze()
        with Path(filename).open('x') as fh:
            json.dump(data,fh,sort_keys=True,indent=2)
            fh.write('\n')
    elif mode=='paired':
        reference = json.loads(Path(filename).read_text())
        balanced(reference,choose)
        stat()
        grids(reference)
    else:
        raise ValueError(mode)
    stat()
