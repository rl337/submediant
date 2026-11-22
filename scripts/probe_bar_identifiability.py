"""Demonstrate what the current uniform-bar compiler can and cannot identify.

All physical inputs are synthetic inferred values, not instrument measurements.
This probe changes no profile, default or runtime algorithm.
"""
from hashlib import sha256
import json
from pathlib import Path
import numpy as np
from submediant.instrument_description import InstrumentDescription,canonical_json
from submediant.xylophone_compiler import XylophoneCompiler
from submediant.xylophone_runtime import XylophoneAudio,BarStrike
from submediant.spectral_energy import BandAnalysisOptions,BandEnergyAnalyzer


def synthetic_spec(*,length=.4,thickness=.02,modulus=12e9,density=800):
    def q(value,unit):
        return dict(value=value,unit=unit,provenance='inferred',
                    source='Synthetic identifiability probe; no measured instrument',uncertainty=None)
    return InstrumentDescription.parse(canonical_json(dict(
        idlVersion='0.1-experimental',instrumentId='synthetic-bar',family='tuned-bar-percussion',
        bars=[dict(id='bar',pitch=72,length=q(length,'m'),width=q(.04,'m'),thickness=q(thickness,'m'),
                   density=q(density,'kg/m3'),elasticModulus=q(modulus,'Pa'))],
        mallets=['hard'],relations=[dict(kind='struck',source='hard',target='bar')])))


def run_probe():
    compiler=XylophoneCompiler();analyzer=BandEnergyAnalyzer(BandAnalysisOptions())
    baseline=compiler.compile(synthetic_spec())
    event=(BarStrike('probe',0,'bar',.6,.37,'hard'),)
    frames=max(12000,baseline.frames_for(event,1))
    reference=XylophoneAudio(baseline).process(event,{},frames).outputs['out']
    assert np.max(np.abs(reference))>.001,'Probe must compare audible, nonzero synthesis'
    ref_share=analyzer.analyze_samples(reference,sample_rate=24000).composition_share
    variants=[]
    for label,spec in (
        ('double length / quadruple thickness',synthetic_spec(length=.8,thickness=.08)),
        ('quadruple modulus / quadruple density',synthetic_spec(modulus=48e9,density=3200))):
        model=compiler.compile(spec)
        audio=XylophoneAudio(model).process(event,{},frames).outputs['out']
        share=analyzer.analyze_samples(audio,sample_rate=24000).composition_share
        pcm=np.rint(audio*32767).astype('<i2').tobytes()
        assert model.spec.identity!=baseline.spec.identity
        assert pcm==np.rint(reference*32767).astype('<i2').tobytes()
        variants.append(dict(case=label,spec=json.loads(spec.to_json()),predicted_hz=model.bars[0].predicted_hz,
            max_sample_error=float(np.max(np.abs(audio-reference))),pcm_sha256=sha256(pcm).hexdigest(),
            max_band_share_error_pp=float(100*np.max(np.abs(share-ref_share)))))
    scalings=[]
    for name,changes,expected in (
        ('length x 1.1',dict(length=.44),1/1.1**2),
        ('thickness x 1.1',dict(thickness=.022),1.1),
        ('modulus x 1.21',dict(modulus=14.52e9),1.1),
        ('density x 1.21',dict(density=968),1/1.1)):
        actual=compiler.compile(synthetic_spec(**changes)).bars[0].predicted_hz/baseline.bars[0].predicted_hz
        assert abs(actual-expected)<1e-12
        scalings.append(dict(intervention=name,predicted_frequency_ratio=expected,render_model_frequency_ratio=actual))
    return dict(status='synthetic model-identifiability demonstration; no real-instrument inference',
        baseline_spec=json.loads(baseline.spec.to_json()),baseline_predicted_hz=baseline.bars[0].predicted_hz,
        equivalent_models=variants,scaling_checks=scalings,
        log_frequency_sensitivity=dict(length=-2,thickness=1,elasticModulus=.5,density=-.5),
        identified_combination='thickness / length^2 * sqrt(elasticModulus / density)',
        limitations=['Equality follows from this compiler using geometry for frequencies only, with independent fixed effective gains/T60 and fractional strike position.',
                     'Mass, force/contact, absolute impact position, radiation and capture response are not modeled here; additional measurements/models can distinguish these objects.',
                     'Matching eleven-band shares does not establish unique geometry, material, graph topology or real-world equivalence.'])


if __name__=='__main__':
    output=Path('build/physics-graph-learning');output.mkdir(parents=True,exist_ok=True)
    result=run_probe();destination=output/'bar-identifiability.json'
    destination.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(json.dumps(dict(report=str(destination),baseline_hz=result['baseline_predicted_hz'],
        equivalent_models=[{k:v for k,v in item.items() if k!='spec'} for item in result['equivalent_models']],
        scaling_checks=result['scaling_checks']),indent=2))
