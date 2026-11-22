"""Fresh-process portability probe: fail if playback imports research services."""
import sys
from pathlib import Path
import importlib.abc
import hashlib
import json

class BlockResearch(importlib.abc.MetaPathFinder):
    def find_spec(self,fullname,path=None,target=None):
        if fullname in ('submediant.bar_geometry','submediant.bar_auto_modeler','submediant.marimba_transfer',
                        'submediant.reference_audio','soundfile'):
            raise ImportError('Runtime attempted research import: '+fullname)

sys.meta_path.insert(0,BlockResearch())
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from pyiv import get_injector
from submediant.sonic_model import SonicModel,SonicModelConfig,SonicModelRenderer
assert not any(name in sys.modules for name in ('submediant.bar_geometry','submediant.bar_auto_modeler',
    'submediant.marimba_transfer','submediant.reference_audio','soundfile'))

# Existing package bootstrap imports scipy.optimize through scipy.signal.
# It is a transitive dependency, not an operation needed by this renderer.
import scipy.optimize
def forbidden(*args,**kwargs):raise AssertionError('Playback invoked optimization')
scipy.optimize.least_squares=forbidden
scipy.optimize.minimize=forbidden
scipy.optimize.minimize_scalar=forbidden

model=SonicModel.parse(Path(sys.argv[1]).read_text())
renderer=get_injector(SonicModelConfig()).inject(SonicModelRenderer)
print(json.dumps({str(n.pitch):hashlib.sha256(renderer.render(model,n.pitch).astype('<f8').tobytes()).hexdigest() for n in model.notes}))
