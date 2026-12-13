"""Luthier: Submediant physical modeling and reference-conditioned analysis.

Run through: python3 scripts/instrument_study.py luthier --help
"""
import argparse
from hashlib import sha256
from pathlib import Path


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def compare(reference, candidates, output, performance, legacy=False):
    """Compare equal-support prepared clips against ONE frozen reference schema."""
    import io
    import wave
    import numpy as np
    from pyiv import get_injector
    from submediant.reference_energy_bands import ReferenceBandConfig, ReferenceBandAnalyzer
    from scripts.instrument_timbre_study import write_new
    if performance not in ('matched','flat-counterfactual','percussive-decay','unmatched-diagnostic'):
        raise ValueError('Unknown performance preparation')
    if not candidates:
        raise ValueError('At least one candidate required')
    if output.exists():
        raise ValueError('Output exists; preserve prior evidence')
    if len(set(p.resolve() for p in candidates)) != len(candidates):
        raise ValueError('Duplicate candidates')
    paths=[reference, *candidates]
    raw=[p.read_bytes() for p in paths]
    pins={str(p.resolve()):sha256(data).hexdigest() for p,data in zip(paths,raw)}
    analyzer=get_injector(ReferenceBandConfig()).inject(ReferenceBandAnalyzer)
    clips=[]
    for data in raw:
        with wave.open(io.BytesIO(data),'rb') as source:
            if source.getframerate()!=24000 or source.getnchannels()!=1 or source.getsampwidth()!=2 or not 0<source.getnframes()<=240000:
                raise ValueError('Expected <=10 second 24 kHz mono PCM16 WAV')
            frames=source.getnframes();samples=source.readframes(frames)
            if len(samples)!=frames*2:
                raise ValueError('Truncated WAV')
        clips.append(np.frombuffer(samples,dtype='<i2').astype(float)/32768)
    observations=[analyzer.energy.analyze_samples(clip,sample_rate=24000) for clip in clips]
    lengths=[len(clip) for clip in clips]
    if len(set(lengths)) != 1:
        raise ValueError('Equal observation lengths required; align clips explicitly')
    schema=analyzer.fit(observations[0])
    rows=[]
    for path, observation in zip(candidates,observations[1:]):
        report=analyzer.compare_analyses(observations[0],observation,schema)
        error=sum(b['squaredDiscrepancy'] for b in report['bands'])
        report['fullSpectrumMagnitudeErrorPercent']=float(100*np.sqrt(error/report['reference']['totalPower']))
        ref_power=observations[0].mean_power_spectrum
        pred_power=observation.mean_power_spectrum
        report['normalizedShapeErrorPercent']=float(100*np.sqrt(.5*np.sum((np.sqrt(ref_power/ref_power.sum())-np.sqrt(pred_power/pred_power.sum()))**2))) if pred_power.sum()>1e-30 else None
        row=dict(path=str(path.resolve()),percentile=report)
        if legacy:
            row['legacyAbsolute']=observation.report()
        rows.append(row)
    for path, pin in pins.items():
        if digest(Path(path)) != pin:
            raise ValueError('Input changed during analysis: '+path)
    result=dict(format='submediant.luthier-comparison',version=1,
        performancePreparation=dict(declared=performance,source='caller',provenanceVerified=False), inputs=pins,
        implementationSha256={name:digest(Path(__file__).resolve().parents[1]/name) for name in ('scripts/luthier.py','src/submediant/reference_energy_bands.py','src/submediant/spectral_energy.py')},
        schema=schema.to_json(),candidates=rows,
        metrics=dict(fullSpectrumMagnitudeErrorPercent='100 sqrt(sum((sqrt(Pref)-sqrt(Pcandidate))^2)/sum(Pref)); level-sensitive, unbounded',normalizedShapeErrorPercent='100 sqrt(0.5 sum((sqrt(Pref/sum(Pref))-sqrt(Pcandidate/sum(Pcandidate)))^2)); Hellinger distance scaled 0-100, unavailable for silent candidate'),
        qualification='Report-only supplied clips; performance declaration is caller supplied, not verified control provenance. No fitting, alignment, gain matching or promotion. Static spectra do not prove temporal agreement.')
    if legacy:
        result['legacyAbsoluteReference']=observations[0].report()
    write_new(output,result)
    print(output)


def main(arguments=None):
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest='command',required=True)
    c=commands.add_parser('compare',help='Reference-percentile comparison of prepared PCM16 mono 24 kHz clips')
    c.add_argument('reference',type=Path);c.add_argument('candidates',type=Path,nargs='+')
    c.add_argument('--output',type=Path,required=True)
    c.add_argument('--performance',required=True,choices=('matched','flat-counterfactual','percussive-decay','unmatched-diagnostic'),help='Explicit preparation declaration; matched studies additionally require frozen control provenance')
    c.add_argument('--legacy-absolute',action='store_true')
    for name, help_text in (
        ('liquid-matrix','Bottle/liquid/fill parameter matrix and air-only previews'),
        ('can-contact','Can-only contact and structural-response comparison'),
        ('vessels','Registered bottle/can resonances and cave-entrance sketch'),
        ('family-body','Fit detailed viola and cello bodies and render the trio'),
        ('violin-trio','Audition the provisional physical violin in Thread of Dusk'),
        ('body-poles','Lower body modes versus high-frequency compensation'),
        ('source-body-phrase','Source/body factorial with identical frozen harmonic correction'),
        ('phrase-windows','Window length versus harmonic movement on the frozen phrase'),
        ('phrase-combo','Continuous expressive reference versus combined violin audition'),
        ('harmonic-combo','Targeted harmonic balance and sustained movement factorial'),
        ('harmonic-detail','Sustained harmonic placement and motion diagnostics'),
        ('crispness','Shelf versus onset-local brightness diagnostics'),
        ('spectral-balance','Frozen-body balance, excitation and texture diagnostics'),
        ('violin-candidates','Fit and replay unparented offline reference violin candidates'),
        ('fixed-boundary','Fixed cuts, resonance attribution and enriched rendering'),
        ('numerical-attribution','Separate mesh and reduction error'),
        ('numerical-fixes','Shared-model numerical refinement and rendering'),
        ('wideband-checks','Fixed-model high-frequency numerical checks'),
        ('broad-search','Broad separate-source mechanism investigations'),
        ('reference-variation','Descriptive source and played-string reference variation'),
        ('source-inference','Source-separated physical body inference and bounds'),
        ('dimensions','Measured bounds and geometry-response surfaces'),
        ('coupling','Mechanical soundpost and cavity topology study'),
        ('landscape','Factorial error contours for body replacement'),
        ('assembly','Body assembly, radiation observations and percentile feature attribution'),
        ('cut-body','Playable coupled cut-plate body experiment'),
        ('f-holes','Physical aperture airflow and cut-plate mechanics'),
        ('geometry-body','Geometry-derived coupled plates, cavity and aperture study'),
        ('buzz-isolation','Registered pitched, body and contact isolation'),
        ('hollow-report','Audited continuous hollow-body listening comparisons'),
        ('hollow-body','Registered cavity, direct-path and room hypotheses'),
        ('body-response-report','Audited percentile-first reduced-response report'),
        ('body-response','Registered reduced violin body response experiment'),
        ('body-feed-report','Audited body-feed curves and listening comparisons'),
        ('body-feed','Registered body-excitation cutoff experiment'),
        ('experiment-components','Replay frozen score components and target harmonic deficits'),
        ('experiment-report','Audited comparisons and plots for completed experiments'),
        ('experiments','Registered local-source, dynamics and texture experiments'),
        ('matched','Register, extract controls, fit, analyze, report or audit matched bowed studies'),
        ('bands','Frozen percentile bands and diagnostic removal'),
        ('residual','Frequency residual diagnosis'),
        ('timbre','Attack, decay and static timbre diagnostics; historical backfills'),
        ('model','Physical description to unparented candidate')):
        sub=commands.add_parser(name,help=help_text,add_help=False)
        sub.add_argument('arguments',nargs=argparse.REMAINDER)
    import sys
    arguments=list(sys.argv[1:] if arguments is None else arguments)
    if len(arguments)==2 and arguments[1] in ('--help','-h') and arguments[0] != 'compare':
        arguments=[arguments[0], '--', '--help']
    a=parser.parse_args(arguments)
    if hasattr(a,'arguments') and a.arguments[:1]==['--']:
        a.arguments=a.arguments[1:]
    if a.command=='compare':
        compare(a.reference,a.candidates,a.output,a.performance,a.legacy_absolute)
    elif a.command=='vessels':
        from scripts.luthier_vessel_study import main as run
        run(a.arguments)
    elif a.command=='can-contact':
        from scripts.luthier_can_contact import main as run
        run(a.arguments)
    elif a.command=='liquid-matrix':
        from scripts.luthier_liquid_matrix import main as run
        run(a.arguments)
    elif a.command=='family-body':
        from scripts.luthier_family_body import main as run
        run(a.arguments)
    elif a.command=='violin-trio':
        from scripts.luthier_violin_trio import main as run
        run(a.arguments)
    elif a.command=='body-poles':
        from scripts.luthier_body_pole_study import main as run
        run(a.arguments)
    elif a.command=='source-body-phrase':
        from scripts.luthier_source_body_phrase import main as run
        run(a.arguments)
    elif a.command=='phrase-windows':
        from scripts.luthier_window_study import main as run
        run(a.arguments)
    elif a.command=='phrase-combo':
        from scripts.luthier_phrase_combo_study import main as run
        run(a.arguments)
    elif a.command=='harmonic-combo':
        from scripts.luthier_harmonic_combo_study import main as run
        run(a.arguments)
    elif a.command=='harmonic-detail':
        from scripts.luthier_harmonic_detail_study import main as run
        run(a.arguments)
    elif a.command=='crispness':
        from scripts.luthier_crispness_study import main as run
        run(a.arguments)
    elif a.command=='spectral-balance':
        from scripts.luthier_spectral_balance_study import main as run
        run(a.arguments)
    elif a.command=='violin-candidates':
        from scripts.luthier_violin_candidate_study import main as run
        run(a.arguments)
    elif a.command=='fixed-boundary':
        from scripts.luthier_fixed_boundary_study import main as run
        run(a.arguments)
    elif a.command=='numerical-attribution':
        from scripts.luthier_numerical_attribution import main as run
        run(a.arguments)
    elif a.command=='numerical-fixes':
        from scripts.luthier_numerical_fixes_study import main as run
        run(a.arguments)
    elif a.command=='wideband-checks':
        from scripts.luthier_wideband_study import main as run
        run(a.arguments)
    elif a.command=='broad-search':
        from scripts.luthier_broad_study import main as run
        run(a.arguments)
    elif a.command=='reference-variation':
        from scripts.luthier_reference_variation import main as run
        run(a.arguments)
    elif a.command=='source-inference':
        from scripts.luthier_source_inference_study import main as run
        run(a.arguments)
    elif a.command=='dimensions':
        from scripts.luthier_dimensions_study import main as run
        run(a.arguments)
    elif a.command=='coupling':
        from scripts.luthier_coupling_study import main as run
        run(a.arguments)
    elif a.command=='landscape':
        from scripts.luthier_landscape_study import main as run
        run(a.arguments)
    elif a.command=='assembly':
        from scripts.luthier_assembly_study import main as run
        run(a.arguments)
    elif a.command=='cut-body':
        from scripts.luthier_cut_body_study import main as run
        run(a.arguments)
    elif a.command=='f-holes':
        from scripts.luthier_fhole_study import main as run
        run(a.arguments)
    elif a.command=='geometry-body':
        from scripts.luthier_geometry_study import main as run
        run(a.arguments)
    elif a.command=='buzz-isolation':
        from scripts.luthier_buzz_study import main as run
        run(a.arguments)
    elif a.command=='hollow-report':
        from scripts.luthier_hollow_report import main as run
        run(a.arguments)
    elif a.command=='hollow-body':
        from scripts.luthier_hollow_study import main as run
        run(a.arguments)
    elif a.command=='body-response-report':
        from scripts.luthier_body_response_report import main as run
        run(a.arguments)
    elif a.command=='body-response':
        from scripts.luthier_body_response_study import main as run
        run(a.arguments)
    elif a.command=='body-feed-report':
        from scripts.luthier_body_feed_report import main as run
        run(a.arguments)
    elif a.command=='body-feed':
        from scripts.luthier_body_feed_study import main as run
        run(a.arguments)
    elif a.command=='experiment-components':
        from scripts.luthier_experiment_components import main as run
        run(a.arguments)
    elif a.command=='experiment-report':
        from scripts.luthier_experiments_report import main as run
        run(a.arguments)
    elif a.command=='experiments':
        from scripts.luthier_experiments import main as run
        run(a.arguments)
    elif a.command=='matched':
        from scripts.bowed_matched_analysis import main as run
        run(a.arguments)
    elif a.command=='bands':
        from scripts.reference_band_study import main as run
        run(a.arguments)
    elif a.command=='residual':
        from scripts.frequency_residual_study import main as run
        run(a.arguments)
    elif a.command=='timbre':
        from scripts.instrument_timbre_study import main as run
        run(a.arguments)
    else:
        from scripts.physical_modeler import main as run
        run(a.arguments)
