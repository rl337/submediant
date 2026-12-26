import json
from pyiv import get_injector
from acceptance.config import AcceptanceConfig
from acceptance.stages import StageBench, StudioBench
from pathlib import Path
import numpy as np

root = Path('build/luthier2/history')
injector = get_injector(AcceptanceConfig())
plain = injector.inject(StudioBench)
probe = injector.inject(StageBench)
def observe(kind, key, velocity, setting, count, profile=False):
    if profile:
        row, timing, stages = probe.piano(key)
    else:
        row, timing = plain.capture(kind, key, velocity, setting, count, False)
        stages = {}
    return dict(kind=kind, pitch=key, velocity=velocity, setting=setting, budget=row.budget,
                wav=row.wav, render=row.render, gesture=row.gesture, stages=stages, **timing), row.signals['pcm16']

def record(file, row):
    print(row['kind'], row['pitch'], row['budget'], row['render_ns']/1e6, row['stages'], flush=True)
    with (root/file).open('a') as dest:
        print(json.dumps(row), file=dest)

for key in (60,67):
    for active in (False,True,True,False):
        row,_=observe('piano',key,.45,.009,18,active)
        record('profile.jsonl',row)
cases=[(kind,k,v,d,b) for kind,keys,edits,b in [
    ('piano',[(60,.45),(67,.45)],(.009,.014),18),
    ('kit',[(0,.45),(0,.7)],(0,4),None)] for k,v in keys for d in edits]
for case in cases:
    record('full.jsonl',observe(*case)[0])
