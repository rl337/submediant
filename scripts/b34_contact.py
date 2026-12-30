"""Measure matched-work release on original and finer bases."""
import sys
import json
from pathlib import Path
import numpy as np
from pyiv import get_injector
from submediant.felt_contact import FeltLaw, WirePatch, PatchImpact, FeltContactConfig

def releases(path):
    patch=get_injector(FeltContactConfig()).inject(PatchImpact)
    for row in path.read_text().splitlines():
        hz,count,width,memory,ref=json.loads(row)
        if count<192:continue
        wire=WirePatch(tuple(hz*n for n in range(1,count+1)),.004,.13,width)
        for rate in (384000,768000):
            r=patch.release(FeltLaw(.008,2e9,2.3),wire,ref['speed'],rate,.008,strength=memory,relaxation_s=.00025)
            work=r.energy_j.sum()
            upper=r.energy_j[16:32].sum()/work
            print('felt',hz,count,rate,width,memory,upper,r.loop_j,r.velocity_m_s,abs(work-.005),r.elapsed_s,
                  abs(10*np.log10(upper/ref['upper'])),abs(r.loop_j-ref['loop']),abs(r.velocity_m_s-ref['velocity']))

if __name__=='__main__':
    for arg in sys.argv[1:]:releases(Path(arg))
