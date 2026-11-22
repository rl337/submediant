"""Offline-only, small deterministic modal search on rendered acoustic features.

This module is deliberately absent from runtime imports. Recording permissions,
onset labels and pitch splits are inputs; geometry is never inferred by fitting.
"""
from dataclasses import dataclass, replace, asdict
from time import perf_counter
import numpy as np
from scipy.optimize import least_squares

from .component_model import RATE,integer,require
from .instrument_description import InstrumentDescription
from .xylophone_compiler import EffectiveBarProfile,XylophoneCompiler
from .xylophone_runtime import BarStrike,XylophoneAudio
from .audio_component import BlockOptions
from .spectral_energy import BandEnergyAnalyzer

TEMPORAL_LABELS=('time_0_10ms','time_10_30ms','time_30_80ms','time_80_160ms','time_160_320ms','time_320_500ms')
OBJECTIVE_VERSION='xylophone-11-band-log-share-v2'
# Preserve the original total temporal/spectral influence (6/11 and 5/11).
# mean(weighted 17 residuals squared) = 6/11*mean(time²) + 5/11*mean(band²).
FEATURE_SCALE=np.sqrt(np.r_[np.full(6,17/11),np.full(11,17*5/121)])


@dataclass(frozen=True)
class CalibrationHit:
    pitch: int
    samples: tuple[float,...]
    def __post_init__(self):
        integer(self.pitch,53,108,'calibration pitch')
        require(isinstance(self.samples,(tuple,list)) and len(self.samples)==12000,'Calibration requires onset-aligned 500 ms mono 24 kHz')
        values=np.asarray(self.samples)
        require(values.dtype.kind in 'fi' and np.isfinite(values).all() and np.max(np.abs(values))<=1
                and np.linalg.norm(values)>1e-8,'Invalid or silent calibration waveform')
        object.__setattr__(self,'samples',tuple(float(v) for v in values))


def acoustic_features(samples,analyzer):
    """Log relative spectral and temporal energy; absolute RMS reported separately."""
    samples=np.asarray(samples,dtype=float)
    require(samples.shape==(12000,) and np.isfinite(samples).all(),'Expected finite 500 ms waveform')
    energy=float(np.dot(samples,samples))
    require(energy>1e-20,'Cannot score silent waveform')
    temporal=np.array([np.dot(samples[a:b],samples[a:b]) for a,b in
                       ((0,240),(240,720),(720,1920),(1920,3840),(3840,7680),(7680,12000))])/energy
    spectral=analyzer.analyze_samples(samples,sample_rate=RATE).composition_share
    require(spectral is not None,'Cannot score an undefined spectral distribution')
    return np.log10(np.maximum(np.r_[temporal,spectral],1e-6))


def fit_profiles(spec,hits,source_pins,*,analyzer,max_evaluations=25):
    """Fit train, choose complexity on validation, then score untouched test pitches.

    Fixed splits are one-octave development evidence, not an independent specimen
    validation. No stochastic optimizer or recorded audio is needed at playback.
    """
    require(isinstance(spec,InstrumentDescription),'Expected parsed specification')
    require(isinstance(analyzer,BandEnergyAnalyzer) and len(analyzer.options.centers_hz)==11,
            'Xylophone fitting requires an injected eleven-band analyzer')
    require(isinstance(hits,(tuple,list)) and len(hits)==12 and all(isinstance(h,CalibrationHit) for h in hits)
            and {h.pitch for h in hits}==set(range(72,84)),'Expected one hit per C5–B5 pitch')
    integer(max_evaluations,1,100,'optimizer evaluation budget')
    train=(72,74,76,77,79,81);validation=(73,78,82);test=(75,80,83)
    base=EffectiveBarProfile(status='audio-only-fit',
        evidence=f'Audio-only hard-mallet mf C5–B5 development calibration; objective {OBJECTIVE_VERSION}; see source pins. Specimen dimensions unknown; no same-object physical match.',
        source_pins=source_pins,train_pitches=train,validation_pitches=validation,test_pitches=test)
    references={h.pitch:acoustic_features(h.samples,analyzer) for h in hits}
    ref_rms={h.pitch:float(np.sqrt(np.mean(np.square(h.samples)))) for h in hits}
    by_pitch={b.pitch:b.id for b in spec.bars}
    require(set(range(72,84))<=set(by_pitch),'Specification lacks corpus pitches')
    compiler=XylophoneCompiler()

    def render(profile,pitches):
        model=compiler.compile(spec,profile,policy='pitch-anchored-prior')
        audio=XylophoneAudio(model);result={}
        for pitch in pitches:
            event=BarStrike('calibration',0,by_pitch[pitch],.6,.37,'hard')
            # Include the full declared tail even though features use the first 500 ms.
            result[pitch]=audio.process((event,),{},max(12000,model.frames_for((event,),1))).outputs['out'][:12000]
        return result

    def errors(profile,pitches):
        waves=render(profile,pitches)
        return np.concatenate([(acoustic_features(waves[p],analyzer)-references[p])*FEATURE_SCALE for p in pitches])

    baseline=replace(EffectiveBarProfile(),ratios=(1.,4.,10.,16.))
    candidates=[]
    for label,prior in (('uniform-beam',base),('authored-undercut',replace(base,ratios=baseline.ratios))):
        for count in (2,3,4):
            def unpack(x):
                gains=(1.,*(float(v) for v in x[1:count]),*(0. for _ in range(4-count)))
                decays=tuple(float(v) for v in x[count:count+count])+tuple(prior.t60_seconds[count:])
                return replace(prior,gains=gains,t60_seconds=decays,tuning_cents=float(x[0]))
            x0=np.r_[0.,prior.gains[1:count],prior.t60_seconds[:count]]
            lower=np.r_[-30.,np.full(count-1,.001),np.full(count,.06)]
            upper=np.r_[30.,np.ones(count-1),np.full(count,1.2)]
            # Absolute RMS is excluded deliberately; the fit must not conceal it.
            solved=least_squares(lambda x:errors(unpack(x),train),x0,bounds=(lower,upper),
                                 max_nfev=max_evaluations,diff_step=1e-3,ftol=1e-5,xtol=1e-5,gtol=1e-5)
            fitted=unpack(solved.x)
            val=float(np.mean(errors(fitted,validation)**2))
            names=['tuning_cents',*[f'gain_{i+1}' for i in range(1,count)],*[f't60_{i+1}' for i in range(count)]]
            candidates.append((val+.002*count,label,count,fitted,dict(
                architecture=label,modes=count,train_log_energy_mse=float(np.mean(solved.fun**2)),
                validation_log_energy_mse=val,selection_score=val+.002*count,nfev=int(solved.nfev),converged=bool(solved.success),
                termination=str(solved.message),parameters=dict(zip(names,[float(v) for v in solved.x])),
                parameters_at_bounds=[name for name,x,lo,hi in zip(names,solved.x,lower,upper)
                                      if abs(x-lo)<1e-4 or abs(hi-x)<1e-4])))
    selected=min(candidates,key=lambda c:c[0]);profile=selected[3]
    # Test set is evaluated only after architecture and all coefficients freeze.
    test_error=float(np.mean(errors(profile,test)**2))
    baseline_error=float(np.mean(errors(baseline,test)**2))
    start=perf_counter();waves=render(profile,test);elapsed=perf_counter()-start
    absolute=[20*np.log10(max(float(np.sqrt(np.mean(waves[p]**2))),1e-20)/ref_rms[p]) for p in test]
    def block_cost(candidate):
        model=compiler.compile(spec,candidate,policy='pitch-anchored-prior')
        start=perf_counter()
        for pitch in test:
            event=BarStrike('cost',0,by_pitch[pitch],.6,.37,'hard')
            for _ in XylophoneAudio(model).audio_blocks((event,),{},model.frames_for((event,),1),BlockOptions()): pass
        return (perf_counter()-start)/len(test)
    all_waves=render(profile,train+validation+test)
    rendered_features={p:acoustic_features(w,analyzer) for p,w in all_waves.items()}
    reference_analyses={h.pitch:analyzer.analyze_samples(np.asarray(h.samples),sample_rate=RATE,source_name=f'reference-{h.pitch}') for h in hits}
    rendered_analyses={p:analyzer.analyze_samples(w,sample_rate=RATE,source_name=f'rendered-{p}') for p,w in all_waves.items()}
    baseline_waves=render(baseline,train+validation+test)
    baseline_analyses={p:analyzer.analyze_samples(w,sample_rate=RATE,source_name=f'baseline-{p}') for p,w in baseline_waves.items()}
    reference_shares={p:a.composition_share for p,a in reference_analyses.items()}
    rendered_shares={p:a.composition_share for p,a in rendered_analyses.items()}
    baseline_shares={p:a.composition_share for p,a in baseline_analyses.items()}
    report=dict(candidates=[c[4] for c in candidates],selected_architecture=selected[1],selected_modes=selected[2],
        heldout_log_energy_mse=test_error,baseline_heldout_log_energy_mse=baseline_error,
        heldout_absolute_rms_error_db=dict(zip(test,absolute)),seconds_per_hit=elapsed/len(test),
        cost_method='seconds_per_hit is batch oracle including compilation; streaming cost excludes compilation',
        streaming_seconds_per_hit=block_cost(profile),baseline_streaming_seconds_per_hit=block_cost(baseline),
        baseline_profile=asdict(baseline),baseline_model_identity=compiler.compile(spec,baseline,policy='pitch-anchored-prior').identity,
        reference_features={p:f.tolist() for p,f in references.items()},
        rendered_features={p:f.tolist() for p,f in rendered_features.items()},
        residuals={p:(rendered_features[p]-references[p]).tolist() for p in references},
        feature_order=[*TEMPORAL_LABELS,*[f'band_center_{c:g}Hz' for c in analyzer.options.centers_hz]],
        evaluation_status='reused-development-pitches; excluded from coefficient fitting, not a fresh final test',
        objective=dict(version=OBJECTIVE_VERSION,log_floor=1e-6,
            loss='6/11 * mean(six temporal log-share residuals squared) + 5/11 * mean(eleven spectral log-share residuals squared)',
            temporal_weight=6/11,spectral_weight=5/11,method=analyzer.options.method(),implementation_id=analyzer.implementation_id),
        band_shares=dict(centers_hz=analyzer.options.centers_hz,
            units='fraction; residuals are rendered minus reference in percentage points',
            per_note_aggregation='sum all centered-window band powers, then normalize once; quiet gating excluded',
            across_notes_aggregation='equal-note arithmetic mean of per-note distributions; not composition-energy weighting',
            reference={p:s.tolist() for p,s in reference_shares.items()},
            rendered={p:s.tolist() for p,s in rendered_shares.items()},
            baseline={p:s.tolist() for p,s in baseline_shares.items()},
            residual_pp={p:(100*(rendered_shares[p]-reference_shares[p])).tolist() for p in references},
            baseline_residual_pp={p:(100*(baseline_shares[p]-reference_shares[p])).tolist() for p in references},
            evaluation_mean_residual_pp=np.mean([100*(rendered_shares[p]-reference_shares[p]) for p in test],axis=0).tolist(),
            evaluation_mean_absolute_residual_pp=np.mean([100*np.abs(rendered_shares[p]-reference_shares[p]) for p in test],axis=0).tolist(),
            evaluation_mean_note_l1_error_pp=float(np.mean([100*np.abs(rendered_shares[p]-reference_shares[p]).sum() for p in test])),
            baseline_evaluation_mean_note_l1_error_pp=float(np.mean([100*np.abs(baseline_shares[p]-reference_shares[p]).sum() for p in test])),
            reference_analyses={p:a.report() for p,a in reference_analyses.items()},
            rendered_analyses={p:a.report() for p,a in rendered_analyses.items()}),
        runtime_limits=dict(max_modes=4,max_active_rings=32,max_events=4096,block_frames=2048),
        feature_window_ms=500,train_pitches=train,validation_pitches=validation,test_pitches=test,
        selection_penalty_per_mode=.002,seed=None,
        limitations=['One take per pitch at one dynamic/mallet; no independent instrument test.',
                     'Evaluation pitches were inspected under the earlier five-band protocol: this is reused development evaluation, not a fresh final test.',
                     'Eleven-band objective and centered-window protocol differ from the earlier five-band objective; scores are not directly comparable.',
                     'Fit scores deliberately normalize energy; absolute level is separately reported, never fitted away.',
                     'Early 500 ms only; noise floor, room/mic response and long-tail residuals are not identified.',
                     'Ratios are selected between two fixed priors, not continuously optimized; no resonators/noise model.',
                     'Untested dynamics, registers and mallets are authored extrapolations.'])
    return profile,report
