"""Validate every raw incoming prefix independently before reducing to six moments."""
from hashlib import sha256
from pathlib import Path
import json
import sys
import numpy as np
from pyiv import get_injector
from acceptance.config import AcceptanceConfig
from submediant.pressure_analysis import CurvatureSeparator

root=Path(sys.argv[1])
meter=get_injector(AcceptanceConfig()).inject(CurvatureSeparator)
rows=[]
peak=0.
for line in (root/'host'/'observations.json').open():
    if len(line)<10:
        continue
    data=json.loads(line.rstrip(',\n'))
    area, raw = data[8:10]
    pair=np.asarray(raw)
    p=np.vstack(([0.,0.],pair[:,:2]))
    z=1.18*349.5/area
    a=meter.separate(p,pair[:,2],z)
    m=p.mean(axis=1)
    diff=np.convolve(m,[1.5,-3.5,2.5,-.5])[1:len(m)]
    reference=.25*(m[1:]+m[:-1])-(1+.975**-2)*diff/16-z*pair[:,2]*.5
    peak=max(peak, float(np.max(abs(reference-a.incoming_pa))))
    t=np.arange(48)*2*np.pi*1310/48000
    parts=a.incoming_pa.reshape(6,48)
    actual=np.column_stack((parts.sum(1), (parts**2).sum(1),parts@np.cos(t),parts@np.sin(t)))
    assert np.max(abs(actual-data[10]))<1e-10
    rows.append(data[:8]+data[10:])
assert peak<1e-10 and len(rows)==4938
print(peak)
out=root/'re29-re30-pajupilli.json'
out.write_text('[\n'+',\n'.join(json.dumps(row,separators=(',',':')) for row in rows)+'\n]\n')
print(sha256(out.read_bytes()).hexdigest())
