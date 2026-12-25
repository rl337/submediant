"""MOVE03. Frozen first contact, score preparation through the next accent."""
from hashlib import sha256
from itertools import product
from pathlib import Path

PATTERNS = ('RLRLRLRL','RRLLRRLL','RLRRLRLL')
HEIGHT = 150


def height(last, i, gap):
    # 40 ms recovery then a symmetric lift and descent at 2 mm/ms.
    return HEIGHT if last < 0 else min(HEIGHT,max(0,(i-last)*gap-40))


def evaluate(path,gap):
    last = {'R':-1,'L':-1}
    heights = []
    for i,hand in enumerate(path):
        heights.append(height(last[hand],i,gap))
        last[hand] = i
    return heights


def objective(path, pattern, gap):
    values = evaluate(path,gap)
    return (sum(h<30 for h in values[:-1]) + int(values[-1]<130),
            -values[-1],sum(a!=b for a,b in zip(path,pattern)),path)


def greedy(pattern,gap):
    path = pattern[:1]
    for i,want in enumerate(pattern[1:],1):
        path += min('LR',key=lambda h:(height(path.rfind(h),i,gap)<(130 if i==7 else 30),h!=want))
    return path


class StickingMeasurement:
    def baseline(self):
        rows = []
        for pattern in PATTERNS:
            for gap in (60,75,90,110,140,180):
                paths = ('R'+''.join(p) for p in product('LR',repeat=7))
                target = min(paths,key=lambda p:objective(p,pattern,gap))
                old = greedy(pattern,gap)
                rows.append(dict(pattern=pattern,gap_ms=gap,target=target,greedy=old,
                                 conflicts=objective(old,pattern,gap)[0],height_mm=evaluate(old,gap)[-1]))
        return dict(study='MOVE03-v1',cases=rows,measurement_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                    rule='Match every exhaustive assignment, reduce aggregate conflicts and increase '
                    'total available accent height with first hand frozen. No added conflicts per case.')
