from itertools import product
import json
from pathlib import Path

history=json.loads(Path('tests/fixtures/wind/re18-re19-pajupilli.json').read_bytes())
seeds={r[1] for r in history}
ramps={r[2] for r in history}
for r in history:
    print(*r[:3],0)
for first, start, count in ((1501,18.75,5),(1601,16.25,6)):
    group=range(first,first+64)
    times=[start+8*i for i in range(count)]
    assert seeds.isdisjoint(group) and ramps.isdisjoint(times)
    for key in product((0,100),group,times):
        print(*key,1)
    seeds.update(group)
    ramps.update(times)
