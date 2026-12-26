import json
from itertools import product
from pathlib import Path
old = set()
for row in json.loads(Path('tests/fixtures/wind/re25-re26-pajupilli.json').read_text()):
    aim,seed,ramp = row[:3]
    old.add((seed,ramp))
    if len(row)==8:
        print(aim,seed,ramp,0)
for first, start, count in [(1701, 18.875, 5), (1801, 16.375, 6)]:
    for aim,seed,i in product((0,100),range(first,first+64),range(count)):
        ramp=start+8*i
        assert all(seed!=s and ramp!=r for s,r in old)
        print(aim,seed,ramp,1)
