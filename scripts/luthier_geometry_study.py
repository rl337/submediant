"""Registered geometry-derived violin body experiment with frozen performance."""
import argparse
import json
import zipfile
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import numpy as np
from scipy import signal, optimize
from pyiv import get_injector
from scripts import luthier_hollow_study as hollow
from scripts.physical_modeler import snapshot
from scripts.urmp_phrase_study import save, digest, studio_replay
from submediant.component_model import identity
from submediant.bowed_dsp import BowedBodyFactory, BowedInstrumentFactory
from submediant.bowed_physics import definition
from submediant.bowed_contact import parse_contact_candidate
from submediant.instrument_description import canonical_json
from submediant.luthier_body_response import BodyResponseOptions
from submediant.luthier_geometry_body import (
    CoupledBodyGeometry, GeometryBodyCompiler, GeometryBodyOptions,
    GeometryBowedBody, GeometryBodyFactory, GeometryBodyRuntimeConfig,
)
from submediant.reference_energy_bands import ReferenceBandAnalyzer
from submediant.instrument_timbre import InstrumentTimbreAnalyzer
from submediant.audio_component import BlockOptions

RATE = 24000
prior = hollow.prior
read = hollow.source.read


class GeometryStudyConfig(hollow.source.SourceStudyConfig):
    def get_geometry_body_options(self): return GeometryBodyOptions()
    def configure(self):
        super().configure()
        self.register_instance(GeometryBodyOptions, self.get_geometry_body_options())
        self.register(BowedBodyFactory, GeometryBodyFactory, singleton=True)
        self.register(GeometryBodyCompiler, GeometryBodyCompiler, singleton=True)


def config(options, runtime=False):
    parent = GeometryBodyRuntimeConfig if runtime else GeometryStudyConfig
    class Selected(parent):
        def get_geometry_body_options(self): return options
    return Selected


def grid():
    nominal = CoupledBodyGeometry()
    result = [nominal]
    for arch in (.012, .015, .018):
        for thickness in (.0024, .0028, .0032):
            for width in (.004, .006, .008):
                for depth in (.026, .030, .034):
                    g = replace(nominal, top=replace(nominal.top, arch_height_m=arch, thickness_m=thickness),
                                openings=replace(nominal.openings, width_m=width), rib_depth_m=depth)
                    if g not in result: result.append(g)
    return result


def register(parent, out):
    if out.exists(): raise ValueError('Use a new experiment directory')
    parent = parent.resolve(); prior.audit(parent); p = prior.protocol(parent, False)
    geometries = grid(); compiler = get_injector(GeometryStudyConfig()).inject(GeometryBodyCompiler)
    preflight = [compiler.compile(g)[1] for g in geometries]
    out.mkdir(parents=True); files = snapshot()
    with zipfile.ZipFile(out/'source.zip', 'x', zipfile.ZIP_DEFLATED) as archive:
        for name, data in files.items(): archive.writestr(name, data)
    inputs = {**p['inputs'], **{str(parent/n): digest(parent/n) for n in ('protocol.json', 'complete.json', 'frozen.json')}}
    save(out/'protocol.json', dict(
        version=1, parent=str(parent), track=p['track'], roles=p['roles'], base=p['base'],
        inputs=inputs, code={n: sha256(b).hexdigest() for n, b in files.items()}, archiveHash=digest(out/'source.zip'),
        license=p['license'], geometries=[g.payload() for g in geometries], mix=[.25, .5, 1.],
        crossoverHz=700., peakCap=8., budget=dict(objectiveCalls=245, nativeRenders=24),
        objective='coupled-geometry-v1: equal-note mean full DC-Nyquist squared Hellinger, 2048 Hann /240hop; no per-note gain fitting. Reference-percentile reporting unchanged.',
        selection='Contact-free incumbent first; strict training improvement only over81geometry x3mix grid. Retain exact incumbent if none passes complete complex transfer cap. Freeze before evaluation; no evaluation selection.',
        calibration='One positive pressure-to-audio scalar from equal-note training powers after fixed700Hz lowpass: baseline versus nominal raw pressure. Same scalar across ALL geometries, aperture/no-air controls and flat counterfactual. No per-candidate peak normalization.',
        controls='Original source, reference timing/pitch/AM and resolved performance fixed. Contact bite0 for every arm. Baseline is prior richer body, contact-free. Low branch old+mix*L*(scaledPhysical-old); high response inherited. Continuous phrase filtering before note extraction.',
        physical='Top breathing(1,1), top rocking(1,2), back breathing(1,1), expelled air. SI mass/stiffness; cavity rank-one energy rho*c²/V aaT; installed off-center post spring; bridge force pair; assembled modal damping. Compact monopole sum of volume accelerations at1m. Independent ellipse conductivity with finite-wall correction.',
        nominalControls='Nominal mix0.5, equal-total-area single circular opening, air coupling disabled. Same scale; no control retuning. Counterfactuals isolate acoustic opening effects, not local wood-cut stiffness.',
        stop='Fixed grid; preserve attempts/failures; fail on pins, nonfinite output, invalid mechanics, native/cache mismatch or deterministic replay failure. No promotion.',
        evidence=['https://doi.org/10.1098/rspa.2014.0905', 'https://euphonics.org/5-3-0-the-origin-of-the-signature-modes-of-a-violin/', 'https://euphonics.org/5-3-signature-modes-and-formants/'],
        historicalParentLimits=p['limits'],
        limits=[
            'One previously examined URMP violin recording; disjoint development notes, not fresh validation. All reference performance controls are target-conditioned.',
            'Inherited higher response and source were already fitted; this is a low-frequency mechanism study, not an independent full instrument fit.',
            'All dimensions/materials are authored hypotheses, not measurements of this recording. Equivalent rectangle is not the violin outline.',
            'Ellipses approximate aperture acoustics; actual f contours, inter-hole interactions and bridge-island cut flexibility are omitted.',
            'Arch restraint and installed post stiffness are effective unknowns. No solved in-plane relaxation, ribs, bassbar, bridge mass, higher shell modes, dipole radiation or string-loading feedback.',
            'Compact monopole is a low-frequency approximation.700Hz crossover is a modeling boundary, not a validated acoustic-validity threshold.',
            'Hybrid retains empirically fitted high response and prescribed pitched source. This is not a full from-scratch violin or calibrated force/pressure recording.',
            'Contact is deliberately muted following user listening; missing natural friction texture remains unresolved.']))
    save(out/'preflight.json', preflight)
    save(out/'registered.json', dict(protocolHash=digest(out/'protocol.json')))
    print('Registered', len(geometries), 'geometry hypotheses; contact muted', flush=True)


def context(p):
    ctx = hollow.context(p)
    seed = replace(ctx['seed'], bite=0); d = definition(seed)
    opts = GeometryBodyOptions(BodyResponseOptions.parse(p['base']))
    factory = get_injector(config(opts)()).inject(BowedInstrumentFactory)
    outputs = factory.create(d).process(ctx['resolved'], {}, ctx['frames']).outputs
    np.testing.assert_array_equal(outputs['bite'], np.zeros(ctx['frames']))
    np.testing.assert_array_equal(outputs['pitched']*d.level.as_dsp_float(), ctx['drive'])
    ctx.update(seed=seed, definition=d, base=outputs['out'], baseOptions=opts)
    return ctx


def physical_wave(drive, compiled):
    return sum(signal.lfilter(row[:3], row[3:], drive) for row in compiled.filters)


def cached(base, drive, opts):
    if opts.mix == 0: return base.copy()
    pressure = physical_wave(drive, opts.compiled)*opts.pressure_scale
    low = signal.butter(4, opts.crossover_hz, fs=RATE, output='sos')
    return base+opts.mix*signal.sosfilt(low, pressure-base)


def curve_peak(body):
    frequencies = np.linspace(0, 12000, 12001)
    values = abs(body.transfer(frequencies)); peak = float(values.max())
    for i in np.where((values[1:-1] > values[:-2]) & (values[1:-1] > values[2:]))[0]+1:
        opt = optimize.minimize_scalar(lambda f: -float(abs(body.transfer(np.array([f]))[0])),
                                      bounds=(frequencies[i-1], frequencies[i+1]), method='bounded')
        peak = max(peak, -float(opt.fun))
    return peak


def score(rows, wave):
    return float(np.mean([prior.loss(r['target'], prior.power(prior.transform(wave[r['sl']]))) for r in rows]))


def training_power(rows, wave):
    value = float(np.mean([np.mean(wave[r['sl']]**2) for r in rows]))
    if not np.isfinite(value) or value <= 1e-30: raise ValueError('Unavailable training calibration power')
    return value


def fit(out):
    p = prior.protocol(out)
    if (out/'fit-started.json').exists(): raise ValueError('Preserve fitting attempt')
    save(out/'fit-started.json', dict(protocolHash=digest(out/'protocol.json')))
    ctx = context(p); rows = hollow.rows_for(p, ctx, 'fit')
    compiler = get_injector(GeometryStudyConfig()).inject(GeometryBodyCompiler)
    geometries = [CoupledBodyGeometry.parse(g) for g in p['geometries']]
    compiled, evidence = compiler.compile(geometries[0])
    low = signal.butter(4, p['crossoverHz'], fs=RATE, output='sos')
    base_power = training_power(rows, signal.sosfilt(low, ctx['base']))
    raw_power = training_power(rows, signal.sosfilt(low, physical_wave(ctx['drive'], compiled)))
    scale = float(np.sqrt(base_power/raw_power))
    save(out/'calibration.json', dict(pressureScale=scale, baselineLowPower=base_power, nominalRawPressureLowPower=raw_power,
         qualification='One training-only audio conversion; not measured Newtons, microphone sensitivity or perceived loudness. Same across candidates.'))
    base = replace(ctx['baseOptions'], crossover_hz=p['crossoverHz'])
    best = dict(options=base.payload(), loss=score(rows, ctx['base']), geometry=None,
                peak=curve_peak(GeometryBowedBody(ctx['definition'], base)), status='retained incumbent')
    frozen = dict(baseline=best); trace = []; calls = 1
    for i, geometry in enumerate(geometries):
        compiled, evidence = compiler.compile(geometry)
        physical = scale*physical_wave(ctx['drive'], compiled)
        correction = signal.sosfilt(low, physical-ctx['base'])
        for mix in p['mix']:
            opts = replace(base, compiled=compiled, pressure_scale=scale, mix=mix)
            value = score(rows, ctx['base']+mix*correction); calls += 1
            if calls > p['budget']['objectiveCalls']: raise ValueError('Objective budget exhausted')
            record = dict(geometryIndex=i, mix=mix, loss=value, status='not improving')
            if value < best['loss']:
                peak = curve_peak(GeometryBowedBody(ctx['definition'], opts))
                record.update(peak=peak, status='passed' if peak <= p['peakCap'] else 'rejected peak')
                if peak <= p['peakCap']:
                    best = dict(options=opts.payload(), loss=value, geometry=geometry.payload(), evidence=evidence, peak=peak, status='selected on training')
            trace.append(record)
        if i % 10 == 0: print('Geometry', i+1, '/', len(geometries), 'best train shape', 100*np.sqrt(best['loss']), flush=True)
    frozen['selected'] = best
    nominal = geometries[0]
    controls = dict(nominal=nominal, circular=replace(nominal, openings=nominal.openings.equal_area_circle()), no_air=replace(nominal, air_coupled=False))
    for name, geometry in controls.items():
        compiled, evidence = compiler.compile(geometry)
        opts = replace(base, compiled=compiled, pressure_scale=scale, mix=.5)
        peak = curve_peak(GeometryBowedBody(ctx['definition'], opts))
        if not np.isfinite(peak) or peak > 32: raise ValueError('Unsafe fixed diagnostic transfer')
        frozen[name] = dict(options=opts.payload(), geometry=geometry.payload(), evidence=evidence, peak=peak, status='fixed preregistered diagnostic; not selected')
    save(out/'training.json', dict(objectiveCalls=calls, trace=trace))
    save(out/'frozen.json', frozen)
    save(out/'fit-complete.json', {n: digest(out/n) for n in ('frozen.json', 'training.json', 'calibration.json')})
    prior.protocol(out)


def evaluate(out):
    import soundfile as sf
    from submediant.bowed_performance import BowTechnique, BowedPerformer, BowedInterpretationOptions
    from submediant.phrase_directions import PerformanceMode, BeatClock
    p = prior.protocol(out); pins = read(out/'fit-complete.json')
    for n, h in pins.items():
        if digest(out/n) != h: raise ValueError('Changed frozen fit '+n)
    if (out/'evaluation-started.json').exists(): raise ValueError('Preserve evaluation attempt')
    save(out/'evaluation-started.json', pins)
    ctx = context(p); rows = hollow.rows_for(p, ctx, 'validation'); frozen = read(out/'frozen.json')
    bands = ctx['injector'].inject(ReferenceBandAnalyzer); timbre = ctx['injector'].inject(InstrumentTimbreAnalyzer)
    f0 = np.loadtxt(p['track']['f0']); f0[:, 0] = np.rint(f0[:, 0]*RATE)
    results = {}; proofs = {}; waves = dict(reference=ctx['reference'])
    for name, record in frozen.items():
        opts = GeometryBodyOptions.parse(record['options'])
        factory = get_injector(config(opts)()).inject(BowedInstrumentFactory)
        outputs = factory.create(ctx['definition']).process(ctx['resolved'], {}, ctx['frames']).outputs
        native = outputs['out']; expected = cached(ctx['base'], ctx['drive'], opts)
        np.testing.assert_allclose(native, expected, atol=2e-14, rtol=0)
        np.testing.assert_array_equal(outputs['bite'], np.zeros(ctx['frames']))
        base_runtime = config(opts, True)
        class Tiny(base_runtime):
            def get_block_options(self): return BlockOptions(137)
        replay = studio_replay(ctx['definition'], ctx['notes'], ctx['frames'], Tiny, out)
        np.testing.assert_array_equal(native, replay)
        if not np.isfinite(native).all() or abs(native[-240:]).max() > 1e-8: raise ValueError('Nonfinite output or unbounded tail')
        y = native*ctx['gain']; waves[name] = y; details = []
        for r in rows:
            n = r['note']; ref = r['reference']; pred = y[r['sl']]
            target = r['target']; power = prior.power(prior.transform(pred))
            low_mask = np.fft.rfftfreq(2048, 1/RATE) <= p['crossoverHz']
            details.append(dict(noteId=n['index'], pitch=n['pitch'], loss=prior.loss(target, power),
                lowSquaredDiscrepancy=float(np.sum((np.sqrt(target[low_mask])-np.sqrt(power[low_mask]))**2)), lowReferencePower=float(target[low_mask].sum()),
                percentile=bands.compare_samples(ref, pred, sample_rate=RATE),
                harmonic=prior.harmonic_motion(ref, pred, n, f0),
                timbre=timbre.compare_steady(ref, pred, sample_rate=RATE, fundamental_hz=n['hz'])))
        supported = [v['harmonic'] for v in details if v['harmonic']['available']]
        results[name] = dict(percentileError=100*np.sqrt(float(np.mean([sum(b['squaredDiscrepancy'] for b in r['percentile']['bands'])/r['percentile']['reference']['totalPower'] for r in details]))),
            shapeError=100*np.sqrt(float(np.mean([r['loss'] for r in details]))),
            lowMagnitudeError=100*np.sqrt(float(np.mean([r['lowSquaredDiscrepancy']/r['lowReferencePower'] for r in details]))),
            harmonicMotionRMSE=float(np.mean([r['rmse'] for r in supported])) if supported else None, harmonicNotes=len(supported), notes=details)
        proofs[name] = dict(nativeCacheError=float(abs(native-expected).max()), block137Exact=True, contactZero=True,
                            tailPeak=float(abs(native[-240:]).max()), factoryIdentity=factory.implementation_id)
        save(out/(name+'-candidate.json'), dict(format='submediant.experimental-geometry-body', version=1, parent=None,
            model=ctx['seed'].payload(), options=opts.payload(), geometry=record['geometry'], factoryIdentity=factory.implementation_id,
            qualification='Unparented hybrid candidate. Runtime reads compiled filters; dimensions are unmeasured hypotheses.'))
        print(name, 'evaluation', results[name]['percentileError'], results[name]['shapeError'], flush=True)
    for record in results.values():
        for a, b in zip(results['baseline']['notes'], record['notes']):
            if a['percentile']['schemaId'] != b['percentile']['schemaId']: raise ValueError('Changed reference bands')
    flat = tuple(replace(n, bends=(), bow=BowTechnique(string=n.bow.string)) for n in ctx['notes'])
    performer = BowedPerformer(BowedInterpretationOptions(performance_mode=PerformanceMode.NON_EXPRESSIVE))
    resolved = performer.resolve(ctx['definition'], flat, (), BeatClock(120))
    opts = GeometryBodyOptions.parse(frozen['selected']['options'])
    waves['flat-counterfactual'] = get_injector(config(opts)()).inject(BowedInstrumentFactory).create(ctx['definition']).process(resolved, {}, ctx['frames']).outputs['out']*ctx['gain']
    flat_score = score(rows, waves['flat-counterfactual'])
    # All gains estimated from training notes only, frozen models and fixed excerpt.
    training = hollow.rows_for(p, ctx, 'fit')
    ref_power = training_power(training, ctx['reference'])
    rms = {n: float(np.sqrt(ref_power/training_power(training, y))) for n, y in waves.items()}
    sl = slice(p['track']['start_frame'], p['track']['start_frame']+6*RATE)
    orders = dict(comparison=['reference', 'baseline', 'selected'], mechanisms=['reference', 'nominal', 'circular', 'no_air'])
    listening = {}
    for mode in ('common-gain', 'rms-matched'):
        gains = {n: (1. if n == 'reference' else rms[n] if mode == 'rms-matched' else rms['baseline']) for n in waves}
        headroom = min(1., .9/max(float(abs(y[sl]*gains[n]).max()) for n, y in waves.items()))
        clips = {}
        for name, y in waves.items():
            clip = y[sl].copy()*gains[name]*headroom; clip[-120:] *= np.linspace(1, 0, 120); clips[name] = clip
            sf.write(out/(mode+'-'+name+'.wav'), clip, RATE, subtype='PCM_24')
        for name, order in orders.items():
            sf.write(out/(mode+'-'+name+'.wav'), np.concatenate([v for n in order for v in (clips[n], np.zeros(12000))]), RATE, subtype='PCM_24')
        listening[mode] = dict(gains=gains, headroom=headroom, orders=orders, support='First6seconds: mixed development fit/evaluation notes, not new validation')
    for name, y in waves.items():
        sf.write(out/(name+'-full-phrase.wav'), y[p['track']['start_frame']:p['track']['stop_frame']], RATE, subtype='FLOAT')
    save(out/'evaluation.json', results); save(out/'proofs.json', proofs)
    save(out/'report.json', dict(scores={n: {k: v for k, v in r.items() if k != 'notes'} for n, r in results.items()},
        flatCounterfactualShapeError=100*np.sqrt(flat_score), calibration=read(out/'calibration.json'), listening=listening, limits=p['limits'], license=p['license']))
    plot(out, ctx, frozen, results)
    prior.protocol(out); save(out/'complete.json', prior.pins(out))


def plot(out, ctx, frozen, results):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2, 2, figsize=(12, 8), layout='constrained')
    f = np.geomspace(20, 5000, 1800)
    for name, record in frozen.items():
        opts = GeometryBodyOptions.parse(record['options'])
        response = GeometryBowedBody(ctx['definition'], opts).transfer(f)
        axes[0, 0].semilogx(f, 20*np.log10(np.maximum(abs(response), 1e-12)), label=name)
        if opts.compiled:
            raw = opts.compiled.transfer(f)
            axes[0, 1].semilogx(f, 20*np.log10(np.maximum(abs(raw), 1e-12)), label=name)
    axes[0, 0].set(title='Complete hybrid response', xlabel='Hz', ylabel='dB / source amplitude', ylim=(-40, 25))
    axes[0, 1].set(title='Raw compact monopole transfer (no calibration)', xlabel='Hz', ylabel='dB re 1 Pa/N at 1m', ylim=(-100, 20))
    for ax in axes[0]:
        ax.axvline(700, color='gray', linestyle='--'); ax.legend(fontsize=8); ax.grid(alpha=.2)
    names = list(results)
    axes[1, 0].bar(names, [results[n]['percentileError'] for n in names]); axes[1, 0].set(title='Reference-percentile magnitude error', ylabel='% (lower is better)')
    axes[1, 1].bar(names, [results[n]['shapeError'] for n in names]); axes[1, 1].set(title='Full-spectrum shape distance', ylabel='0–100 (lower is better)')
    fig.suptitle('Coupled geometry hypotheses · contact muted · frozen performance · development recording')
    fig.savefig(out/'geometry-body.png', dpi=150); plt.close(fig)


def inspect(out):
    if out.exists(): raise ValueError('Preserve prior inspection')
    out.mkdir(parents=True)
    compiler = get_injector(GeometryStudyConfig()).inject(GeometryBodyCompiler)
    rows = []
    for g in grid():
        compiled, evidence = compiler.compile(g)
        rows.append(dict(geometry=g.payload(), compiled=compiled.payload(), evidence=evidence))
    save(out/'mechanics.json', rows)
    print(json.dumps(rows[0]['evidence'], indent=2))


def probe(candidate, out):
    """Replay a compiled snapshot independently of corpus and geometry compiler."""
    if out.exists(): raise ValueError('Use a new probe directory')
    out.mkdir(parents=True); data = read(candidate)
    if data['format'] != 'submediant.experimental-geometry-body' or data['version'] != 1: raise ValueError('Wrong candidate format')
    opts = GeometryBodyOptions.parse(data['options'])
    injector = get_injector(config(opts)())
    if injector.inject(BowedInstrumentFactory).implementation_id != data['factoryIdentity']: raise ValueError('Candidate implementation identity mismatch')
    d = definition(parse_contact_candidate(canonical_json(data['model'])))
    body = injector.inject(BowedBodyFactory).create(d)
    x = np.zeros(96000); x[0] = 1
    whole = body.process((), {'in': x}, len(x)).outputs['out']+x
    blocks = np.concatenate([b.outputs['out'] for b in body.audio_blocks((), {'in': x}, len(x), BlockOptions(137))])+x
    np.testing.assert_array_equal(whole, blocks)
    if not np.isfinite(whole).all() or abs(whole[-240:]).max() > 1e-8: raise ValueError('Invalid compiled response tail')
    np.save(out/'impulse.npy', whole)
    save(out/'proof.json', dict(candidateHash=digest(candidate), block137Exact=True, finite=True, tailPeak=float(abs(whole[-240:]).max()), corpusAccess=False, physicalCompilation=False))


def compile_description(description, out):
    """Compile strict physical JSON without sample access or fitting."""
    if out.exists(): raise ValueError('Use a new compilation directory')
    geometry = CoupledBodyGeometry.parse(read(description))
    compiler = get_injector(GeometryStudyConfig()).inject(GeometryBodyCompiler)
    compiled, evidence = compiler.compile(geometry)
    out.mkdir(parents=True)
    save(out/'geometry.json', geometry.payload()); save(out/'compiled.json', compiled.payload())
    save(out/'physics.json', dict(evidence=evidence, inputHash=digest(description), sourceHash=digest(Path(__file__).resolve().parents[1]/'src/submediant/luthier_geometry_body.py'),
        qualification='Uncalibrated physical transfer. To play a full instrument, supply this compiled body through GeometryBodyOptions with a source definition and explicit pressure scale. No fitted profile or hierarchy placement.'))


def report(parent, out):
    """Audited listening sidecar; never refit or rewrite the registered run."""
    import soundfile as sf
    prior.audit(parent)
    if out.exists(): raise ValueError('Use a new report directory')
    parent = parent.resolve(); source = read(parent/'report.json'); out.mkdir(parents=True)
    order = ['reference', 'baseline', 'nominal']
    for mode in ('common-gain', 'rms-matched'):
        clips = []
        for name in order:
            samples, rate = sf.read(parent/(mode+'-'+name+'.wav'))
            if rate != RATE: raise ValueError('Unexpected listening sample rate')
            clips.extend((samples, np.zeros(RATE//2)))
        sf.write(out/(mode+'-physical-comparison.wav'), np.concatenate(clips), RATE, subtype='PCM_24')
    save(out/'report.json', dict(parent=str(parent), parentCompleteHash=digest(parent/'complete.json'), order=order,
        scores=source['scores'], listening=source['listening'],
        qualification='Fixed nominal physical diagnostic, not a winner. Selected arm may be unchanged incumbent. No new gain, fit, or evaluation. First6seconds mixes fit/evaluation notes.',
        historicalLimitClarification='For v1, inherited parent limits refer to earlier experiments. This run does not peak-normalize physical candidates and has contact muted; its damping is assigned to assembled modes.',
        reportSourceHash=digest(Path(__file__))))
    save(out/'complete.json', prior.pins(out))


def main(arguments=None):
    parser = argparse.ArgumentParser(description=__doc__); sub = parser.add_subparsers(dest='action', required=True)
    reg = sub.add_parser('register'); reg.add_argument('parent', type=Path); reg.add_argument('out', type=Path)
    rep = sub.add_parser('report'); rep.add_argument('parent', type=Path); rep.add_argument('out', type=Path)
    comp = sub.add_parser('compile'); comp.add_argument('description', type=Path); comp.add_argument('out', type=Path)
    pr = sub.add_parser('probe'); pr.add_argument('candidate', type=Path); pr.add_argument('out', type=Path)
    for name in ('inspect', 'fit', 'evaluate', 'audit', 'run'): sub.add_parser(name).add_argument('out', type=Path)
    a = parser.parse_args(arguments)
    if a.action == 'register': register(a.parent, a.out)
    elif a.action == 'report': report(a.parent, a.out)
    elif a.action == 'compile': compile_description(a.description, a.out)
    elif a.action == 'inspect': inspect(a.out)
    elif a.action == 'fit': fit(a.out)
    elif a.action == 'evaluate': evaluate(a.out)
    elif a.action == 'audit': prior.audit(a.out)
    elif a.action == 'probe': probe(a.candidate, a.out)
    else: fit(a.out); evaluate(a.out); prior.audit(a.out)


if __name__ == '__main__': main()
