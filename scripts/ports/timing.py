from acceptance.ports import *
from pyiv import get_injector
from submediant.modal_ports import ModalPortsConfig
from time import process_time_ns as clock
import gc,tracemalloc,platform
from statistics import median
print(platform.uname().machine,platform.python_version(),np.__version__)
i=get_injector(ModalPortsConfig())
engine=i.inject(BridgeAssembler)
sparse=i.inject(MomentBridge)
solver=i.inject(BridgeSolver)
gc.disable()
for pitch in ((82,110,147),(330,440,587),(1320,1760,2349)):
  strings=contact_points(pitch)
  builders=[lambda:engine.assemble(Soundboard(pins=64),strings),lambda:sparse.assemble(Soundboard(pins=9),strings)]
  for f in builders: f()
  times=[[],[]]
  peaks=[[],[]]
  for run in range(9):
    for j in (run%2,1-run%2):
      t=clock()
      a=builders[j]()
      times[j].append((clock()-t)/1e6)
      del a
  for run in range(9):
    for j in (run%2,1-run%2):
      tracemalloc.start()
      a=builders[j]()
      peaks[j].append(tracemalloc.get_traced_memory()[1])
      tracemalloc.stop()
      del a
  print(pitch,'ms',*[median(r) for r in times],'bytes',*[median(r) for r in peaks])
  for f in builders:
    a=f()
    t=clock()
    response=mobility(a,pitch)
    print('mobility', (clock()-t)/1e6)
pitch=(110,440,1760)
system=engine.assemble(Soundboard(pins=64),contact_points(pitch))
for build in (lambda:solver.compile(system),lambda:i.inject(MidpointBridge).compile(system),lambda:i.inject(HeldMidpoint).compile(system,4)):
    step=build()
    simulate(system,step,37)
    ts=[]; cs=[]
    for _ in range(9):
        t=clock()
        step=build()
        cs.append((clock()-t)/1e3)
        t=clock()
        simulate(system,step,37)
        ts.append((clock()-t)/768e3)
    print('us compile and us/frame',median(cs),median(ts))
