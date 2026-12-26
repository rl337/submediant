import json
from acceptance.ports import *
from pyiv import get_injector,Config
i=get_injector(Config())
engine=i.inject(BridgeAssembler)
solver=i.inject(BridgeSolver)
rows=[]
for pitches in ((82,110,147),(330,440,587),(1320,1760,2349)):
  a=engine.assemble(Soundboard(pins=64),contact_points(pitches))
  b=engine.assemble(Soundboard(pins=9),contact_points(pitches))
  ref=mobility(a,pitches)
  rows.append(dict(pitches=pitches,reference=np.linalg.norm(ref),linear=np.linalg.norm(ref-mobility(b,pitches))/np.linalg.norm(ref)))
pitches=(110,440,1760)
a=engine.assemble(Soundboard(pins=64),contact_points(pitches))
ref,z=mechanics(a,solver.compile(a),pitches)
mid,m=mechanics(a,i.inject(MidpointBridge).compile(a),pitches)
print(json.dumps(dict(ports=rows,exact=ref,mid=mid,phase_deg=max(abs(np.angle(z*m.conj(),deg=True)))),indent=2))
