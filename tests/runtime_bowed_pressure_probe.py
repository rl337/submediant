"""Fresh-process playback of pressure candidates without corpus/compilation access."""
import json
from pathlib import Path
import sys
from unittest.mock import patch
import numpy as np
from pyiv import get_injector
from scripts.bowed_pressure_study import PressureStudyConfig
from submediant.bowed_pressure import PressureBowedModel
from submediant.bowed_contact import ContactState
from submediant.bowed_physics import definition, TUNINGS
from submediant.bowed_dsp import BowedInstrumentFactory
from submediant.bowed_performance import BowedNote, BowTechnique, BowedPerformer, BowedInterpretationOptions
from submediant.phrase_directions import BeatClock, PerformanceMode
from submediant.instrument_description import canonical_json
raw=json.loads(Path(sys.argv[1]).read_text())
models=[PressureBowedModel.parse(canonical_json(m)) for arms in raw.values() for m in arms.values()]
factory=get_injector(PressureStudyConfig()).inject(BowedInstrumentFactory)
performer=BowedPerformer(BowedInterpretationOptions(performance_mode=PerformanceMode.NON_EXPRESSIVE))
def forbidden(*a,**kw):raise AssertionError('Playback attempted file access or offline compilation')
with patch.object(Path,'read_text',forbidden),patch.object(Path,'read_bytes',forbidden),patch.object(ContactState,'compile',forbidden):
    for model in models:
        d=definition(model);n=BowedNote('n',0,2400,TUNINGS[model.family][1]+5,.7,'m',bow=BowTechnique(string='string-2',pressure=.9))
        notes=performer.resolve(d,(n,),(),BeatClock(120))
        a=factory.create(d).process(notes,{},5000).outputs['out'];b=factory.create(d).process(notes,{},5000).outputs['out']
        np.testing.assert_array_equal(a,b);assert np.isfinite(a).all()
print('Fresh-process deterministic pressure playback with no corpus/compile access:',len(models))
