"""Fresh-process independent texture playback and new-seed cache proof."""
import json
from dataclasses import replace
from pathlib import Path
import sys
from unittest.mock import patch
import numpy as np
from pyiv import get_injector
from scripts.bowed_texture_study import TextureStudyConfig, context, native_basis, guarded
from submediant.bowed_texture import TextureBowedModel
from submediant.bowed_contact import ContactState
from submediant.bowed_physics import definition, TUNINGS
from submediant.bowed_dsp import BowedInstrumentFactory
from submediant.bowed_performance import BowedNote, BowTechnique, BowedPerformer, BowedInterpretationOptions
from submediant.phrase_directions import BeatClock, PerformanceMode
from submediant.instrument_description import canonical_json
folder=Path(sys.argv[1]);raw=json.loads((folder/'frozen.json').read_text());protocol=json.loads((folder/'protocol.json').read_text())
models=[TextureBowedModel.parse(canonical_json(m)) for arms in raw['models'].values() for m in arms.values()]
inj=get_injector(TextureStudyConfig());factory=inj.inject(BowedInstrumentFactory)
performer=BowedPerformer(BowedInterpretationOptions(performance_mode=PerformanceMode.NON_EXPRESSIVE))
def forbidden(*a,**kw):raise AssertionError('Playback attempted corpus access or offline compilation')
with patch.object(Path,'read_text',forbidden),patch.object(Path,'read_bytes',forbidden),patch.object(ContactState,'compile',forbidden):
    for model in models:
        d=definition(model);n=BowedNote('n',0,2400,TUNINGS[model.family][1]+5,.7,'m',bow=BowTechnique(string='string-2',pressure=.9))
        notes=performer.resolve(d,(n,),(),BeatClock(120))
        a=factory.create(d).process(notes,{},5000).outputs['out'];b=factory.create(d).process(notes,{},5000).outputs['out']
        np.testing.assert_array_equal(a,b);assert np.isfinite(a).all()
print('Fresh-process deterministic playback without corpus/compilation:',len(models),flush=True)
for track in protocol['tracks']:
    family=track['family'];ctx=context(track,inj)
    for law,payload in raw['models'][family].items():
        fit=raw['fits'][family][law]
        assert fit['selected_training']['guard_passed'] and guarded(fit['native_training'],fit['baseline_training']), 'Unqualified training selection'
        model=TextureBowedModel.parse(canonical_json(payload));model=replace(model,texture=replace(model.texture,noise_seed=1237))
        wave=factory.create(definition(model)).process(ctx['resolved'],{},ctx['frames']).outputs['out']*ctx['gain']
        basis,_=native_basis(ctx,model.texture,inj,False);cached=ctx['dry'].copy()
        for gain,band in zip(model.texture.band_gains,basis):cached+=gain*band
        np.testing.assert_allclose(wave,cached,rtol=0,atol=2e-14)
        print(family,law,'training qualified; new-seed native/cache max error',float(np.max(np.abs(wave-cached))),flush=True)
