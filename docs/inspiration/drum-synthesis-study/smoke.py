"""Quick source-free validations. Does not load, fetch or require reference PCM."""
from pathlib import Path
import json
import sys
import numpy as np

root=Path(__file__).resolve().parent
sys.path[:0]=[str(root/p) for p in ('validated_cymbals','validated_toms','cymbal_amen_tune')]
import cymbal_model
import tom
import kick_learned
import snare_optimized

toms=json.loads((root/'validated_toms/fit.json').read_text())
for name in ('crash','ride','htom_center','ltom_center','kick','snare-accent','snare-ghost'):
    if name in ('crash','ride'):
        render=lambda v,s,d: cymbal_model.synthesize(name,v,s,policy='combined' if d else 'fixed',seconds=.7)
    elif name in toms:
        render=lambda v,s,d: tom.synth(toms[name],v,'both' if d else 'gain',s)
    elif name=='kick':
        render=lambda v,s,d: kick_learned.synthesize(seed=s,velocity=v)
    else:
        render=lambda v,s,d: snare_optimized.synthesize(seed=s,velocity=v,ghost=name=='snare-ghost')
    x=render(.77,123,True)
    assert x.ndim==1 and len(x)>1000 and np.isfinite(x).all() and np.any(x)
    assert np.array_equal(x,render(.77,123,True))
    assert not np.array_equal(x,render(.77,124,True))
    if name in ('crash','ride',*toms):
        a=render(.77,123,False)
        assert not np.allclose(x/np.linalg.norm(x),a/np.linalg.norm(a))
    print(f'{name}: {len(x)} frames, finite, deterministic, seed diversity OK')
# Cymbal choke is local in the standalone voice. Multi-piece integration is not tested here.
a=cymbal_model.synthesize('crash',.77,123,seconds=.7)
b=cymbal_model.synthesize('crash',.77,123,seconds=.7,choke=.15)
assert np.array_equal(a[:3600],b[:3600]) and not np.any(b[3720:])
assert not np.any(cymbal_model.synthesize('crash',0,123,seconds=.7))
print('Cymbal zero strength and local choke OK')
