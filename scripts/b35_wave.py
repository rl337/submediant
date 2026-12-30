"""Replay the point and finite-width measurements at the registered launches."""
import json
from pathlib import Path
import numpy as np
from pyiv import get_injector
from submediant.felt_contact import FixedStringPoint, FeltLaw, MovingPort, WirePatch
from submediant.piano_ports import PianoPortsConfig, PatchWork

d=Path('build/luthier2/batch35')
inject=get_injector(PianoPortsConfig()).inject
law=FeltLaw(.008,2e9,2.3)
for row in (d/'ref').read_text().splitlines():
    hz,_,reference=json.loads(row)
    point=FixedStringPoint(1.,.13,2*hz,.008)
    for rate in (384000,768000):
        frames=round(.008*rate)
        speed=reference['speed']
        port=inject(MovingPort)
        arrivals=np.zeros(frames+1)
        for i in range(20):
            trace=port.trace(law,speed,arrivals,rate,mobility=point.mobility,impact_limit=1)
            force=trace.force_n
            new=port.returns(point,force,rate)
            if np.array_equal(new,arrivals):break
            arrivals=new
        else:raise RuntimeError('Not causal')
        assert trace.departures==1
        end=np.flatnonzero(force)[-1]+1
        work=force@(force*point.mobility+arrivals[:-1])/rate
        velocity=speed-force.sum()/rate/law.mass_kg
        residual=.5*law.mass_kg*(speed**2-velocity**2)-work
        wire=WirePatch(tuple(hz*n for n in range(1,33)),.004,.13,0.)
        upper=inject(PatchWork).energies(wire,force,rate)[16:].sum()/work
        print(hz,rate,work,residual,end/rate,velocity,upper,abs(upper/reference['upper']-1),i)
