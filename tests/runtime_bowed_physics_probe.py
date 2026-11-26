"""Replay serialized bowed models without any corpus or filesystem reads during DSP."""
import sys,json
from pathlib import Path
from pyiv import get_injector
from scripts.bowed_physics_study import StudyConfig,probe
from submediant.bowed_dsp import BowedInstrumentFactory
from submediant.bowed_physics import BowedPhysicsModel
from submediant.instrument_description import canonical_json
raw=json.loads(Path(sys.argv[1]).read_text())['models']
models=[BowedPhysicsModel.parse(canonical_json(p)) for paths in raw.values() for p in paths.values()]
factory=get_injector(StudyConfig()).inject(BowedInstrumentFactory)
def forbidden(*args,**kwargs):raise AssertionError('Runtime attempted filesystem access')
Path.read_text=forbidden;Path.read_bytes=forbidden
for m in models:
    result=probe(factory,m,67,frames=6000)
    assert len(result)==6000
print(json.dumps(dict(models_replayed=len(models),filesystem_reads_prohibited_during_dsp=True)))
