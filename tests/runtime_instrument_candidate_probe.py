"""Fresh-process candidate playback with research modules unavailable."""
import sys
from pathlib import Path
import importlib.abc
from hashlib import sha256

class BlockResearch(importlib.abc.MetaPathFinder):
    def find_spec(self,fullname,path=None,target=None):
        if fullname in ('submediant.physical_modeler','submediant.bar_geometry','submediant.bar_auto_modeler',
                        'submediant.ukulele_calibration','submediant.guitar_modeling','submediant.marimba_transfer','submediant.reference_audio','soundfile'):
            raise ImportError('Playback attempted research import: '+fullname)
sys.meta_path.insert(0,BlockResearch())
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from pyiv import get_injector
from submediant.instrument_candidate import InstrumentCandidate,CandidateFactory,CandidateConfig
from submediant.sonic_model import SonicModel
from submediant.performance_model import Note
from submediant.marimba_profile import response_frames
# scipy.signal currently imports optimize transitively; prohibit execution, not imports.
import scipy.optimize
def forbidden(*args,**kwargs):raise AssertionError('Playback invoked optimization')
scipy.optimize.least_squares=forbidden
scipy.optimize.minimize=forbidden
scipy.optimize.minimize_scalar=forbidden
candidate=InstrumentCandidate.parse(Path(sys.argv[1]).read_text())
factory=get_injector(CandidateConfig()).inject(CandidateFactory)
if isinstance(candidate.model,SonicModel):
    row=candidate.model.notes[0];note=Note('n',0,2400,row.pitch,.7,f'bar-{row.pitch}');frames=response_frames(row.response)
else:
    from submediant.guitar_candidate import GuitarPhysicsModel
    note=Note('n',0,2400,candidate.model.tuning[0],.7,'string-1')
    tail=candidate.model.release_frames+127 if isinstance(candidate.model,GuitarPhysicsModel) else factory.create_equipment_definition(candidate,'u','U').tail_frames
    frames=2400+tail
if candidate.resonance is not None:frames+=candidate.resonance.tail_frames+4096
samples=factory.create_audio_component(candidate).process((note,),{},frames).outputs['out']
print(sha256(samples.astype('<f8').tobytes()).hexdigest())
