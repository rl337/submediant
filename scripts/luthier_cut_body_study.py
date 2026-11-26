"""Make the coupled cut-plate experiment audible with frozen performance controls."""
import argparse
import json
import zipfile
from dataclasses import asdict, replace
from hashlib import sha256
from pathlib import Path
import numpy as np
from scipy import signal
from pyiv import get_injector
from scripts import luthier_geometry_study as geo
from scripts.luthier_fhole_study import FHoleStudyConfig
from scripts.physical_modeler import snapshot
from scripts.urmp_phrase_study import save, digest, studio_replay
from submediant.luthier_cut_body import CutBodyOptions, CutBodyCompiler, response_error
from submediant.luthier_fholes import FHoleShape, CutPlateOptions, CutPlateSolver
from submediant.luthier_geometry_body import CompiledGeometryBody, GeometryBodyOptions, GeometryBowedBody
from submediant.bowed_dsp import BowedInstrumentFactory
from submediant.audio_component import BlockOptions
from submediant.reference_energy_bands import ReferenceBandAnalyzer
from submediant.instrument_timbre import InstrumentTimbreAnalyzer
from submediant.component_model import identity

RATE = 24000
prior = geo.prior
read = geo.read


class CutBodyStudyConfig(FHoleStudyConfig):
    def get_cut_body_options(self): return CutBodyOptions()
    def configure(self):
        super().configure()
        self.register_instance(CutBodyOptions, self.get_cut_body_options())
        self.register(CutBodyCompiler, CutBodyCompiler, singleton=True)


def register(parent, aperture, out):
    if out.exists(): raise ValueError('Preserve prior study; choose a new output')
    parent = parent.resolve(); aperture = aperture.resolve()
    prior.audit(parent); prior.audit(aperture)
    p = prior.protocol(parent, False); holes = prior.protocol(aperture, False)
    if not read(aperture/'report.json')['summary']['allGatesPassed']: raise ValueError('Aperture study gates failed')
    air = read(aperture/'airflow.json')
    conductance = {k: air['records'][k][-1]['finiteWallConductivityM'] for k in ('f', 'circle')}
    inputs = {**p['inputs'], **{str(folder/n): digest(folder/n) for folder, names in (
        (parent, ('protocol.json', 'complete.json')), (aperture, ('protocol.json', 'complete.json', 'airflow.json', 'report.json')))
        for n in names}}
    out.mkdir(parents=True); files = snapshot()
    with zipfile.ZipFile(out/'source.zip', 'x', zipfile.ZIP_DEFLATED) as z:
        for n, b in files.items(): z.writestr(n, b)
    save(out/'protocol.json', dict(version=1, parent=str(parent), apertureParent=str(aperture),
        track=p['track'], roles=p['roles'], base=p['base'], license=p['license'], inputs=inputs,
        code={n:sha256(b).hexdigest() for n,b in files.items()}, archiveHash=digest(out/'source.zip'),
        shape=holes['shape'], plate=holes['plate'], areaReferenceM2=holes['areaReferenceM2'], conductance=conductance,
        options=asdict(CutBodyOptions()), meshStepsM=[.001, .0008], levels=[6, 8], crossoverHz=700.,
        variants={'f': ['f','f'], 'circle':['circle','circle'], 'stiff-control':['uncut','f'], 'air-control':['f','circle']},
        mixtures=[.25,.5,1.], objective='No audio optimization or winner selection. Fixed physical auditions, same historical full-spectrum and reference-percentile diagnostics.',
        selection='None. Freeze physical candidates before decoding reference; training only determines one common pressure-to-audio scale. No promotion.',
        calibration='One positive scalar from training-only700Hz-lowpassed nominal f pressure and incumbent powers. Same across all mixtures, mechanics and airflow controls. Per-arm training RMS matching only in separately labeled listening files.',
        controls='Inherited frozen reference timing, pitch and AM for every candidate. Contact muted. Source unchanged. Flat counterfactual retains timing but removes pitch/AM motion.',
        quadrature='Uniform weights on2000log-spaced30–900Hz samples for reduction and mesh norms. Direct checkpoints use uniform weights per sample:31log seeds plus mapped resonances and ±one linewidth, plus five largest dense6-v8 discrepancy locations. No pointwise division at zeros.',
        gates=dict(staticPorts=1e-7, reductionAggregate=.005, fullAggregate=.01, fullPeakNormalized=.03,
                   portAggregate=.01, meshAggregate=.15, completeTransferPeak=32.),
        budget=dict(plateAssemblies=6, reductions=9, directCheckpointsPerShape=100, nativeRenders=24,
                    preparationNativeRenders=6, renderScope='Total full native instrument executions: six fixed preparation/oracle renders, one whole and one studio replay per arm, plus one flat counterfactual.'),
        stop='Fail and preserve attempt on pins, numerical gates, finite/tail/transfer caps, or native/cache/block disagreement. No corpus retuning after evaluation.',
        limits=[
            '200x120mm flat coupon plus one flat back sine mode and30mm cavity, not a violin outline or measured recorded instrument.',
            'Right-foot post attachment, authored material/dimensions and fixed proportional damping are hypotheses. No arch, bassbar, ribs, flexible bridge, string feedback or directional radiation.',
            'All reduced modes retained under bilinear transform: high analog modes warp, not alias; high-frequency resonances are numerical closure, not validated physical sound.',
            'Compact monopole pressure at1m is only a low-frequency approximation.700Hz crossover is a model boundary, not a validated acoustic threshold.',
            'Uncut-with-open-cavity control is deliberately nonphysical: stiffness-only ablation with a separate virtual opening.',
            'Previously examined URMP violin development recording; inherited fitted source and upper response. No fresh validation or full scratch instrument claim.',
            'Contact is muted after listening diagnosis; natural friction texture remains unresolved. No room reverb added.',
            'Local corpus archive is not byte-authenticated against published distribution; licensing metadata and measurement gaps inherited.']))
    save(out/'registered.json', dict(protocolHash=digest(out/'protocol.json')))


def compiler_for(p):
    class Selected(CutBodyStudyConfig):
        def get_plate_options(self): return CutPlateOptions(**{k:v for k,v in p['plate'].items() if k not in ('format','version')})
        def get_cut_body_options(self): return CutBodyOptions(**p['options'])
    return get_injector(Selected()).inject(CutBodyCompiler)


def checkpoints(compiled, evidence, dense, other):
    points = list(np.geomspace(30, 900, 31))
    for hz, zeta in zip(evidence['assembledHz'], evidence['modalDampingRatio']):
        mapped = RATE/np.pi*np.arctan(np.pi*hz/RATE)
        if 30 <= mapped <= 900:
            width = max(1., hz*zeta/(1+(np.pi*hz/RATE)**2))
            points.extend((mapped-width, mapped, mapped+width))
    delta = abs(compiled.transfer(dense)-other.transfer(dense))
    points.extend(dense[np.argsort(delta)[-5:]])
    return np.unique(np.clip(points, 30, 900))


def compile_models(out):
    p = prior.protocol(out)
    if (out/'compile-started.json').exists(): raise ValueError('Preserve compilation attempt')
    save(out/'compile-started.json', dict(protocolHash=digest(out/'protocol.json')))
    compiler = compiler_for(p); shape = FHoleShape(**p['shape']); dense = np.geomspace(30, 900, 2000)
    models = {}; numerical = {}; gates = []; calls = 0
    for kind in ('uncut', 'f', 'circle'):
        coarse = None
        for step in p['meshStepsM']:
            system = compiler.plate_solver.assemble(shape, kind, step, p['areaReferenceM2']); calls += 1
            reduced = compiler.reduce(system)
            conductivity = p['conductance']['circle' if kind == 'circle' else 'f']
            compiled, evidence = compiler.compile(reduced, conductivity)
            print('Compiled', kind, step, evidence['dimension'], 'modes', flush=True)
            if coarse is None:
                coarse = compiled
            else:
                enriched = compiler.reduce(system, p['levels'][-1])
                extra, extra_evidence = compiler.compile(enriched, conductivity)
                reduction = response_error(compiled.transfer(dense), extra.transfer(dense))
                mesh = response_error(coarse.transfer(dense), compiled.transfer(dense))
                hz = checkpoints(compiled, evidence, dense, extra)
                if len(hz) > p['budget']['directCheckpointsPerShape']: raise ValueError('Full-solve budget exceeded')
                print('Checking full sparse network', kind, len(hz), 'frequencies', flush=True)
                full, ports = compiler.direct(system, hz, conductivity)
                direct = response_error(compiled.transfer(hz), full)
                projected = compiler.reduced_ports(reduced, hz)
                scale = np.sqrt(np.outer(np.diag(reduced.static_ports), np.diag(reduced.static_ports)))
                port_error = response_error(projected/scale, ports/scale)
                record = dict(reduction=reduction, mesh=mesh, full=direct, ports=port_error,
                    checkpointsHz=hz.tolist(), fullReal=full.real.tolist(), fullImag=full.imag.tolist(),
                    baseModes=evidence['dimension'], enrichedModes=extra_evidence['dimension'],
                    staticPortNormalizedError=reduced.static_error.tolist())
                record['passed'] = (reduction['aggregate'] <= p['gates']['reductionAggregate'] and
                    mesh['aggregate'] <= p['gates']['meshAggregate'] and direct['aggregate'] <= p['gates']['fullAggregate'] and
                    direct['peakNormalized'] <= p['gates']['fullPeakNormalized'] and port_error['aggregate'] <= p['gates']['portAggregate'])
                numerical[kind] = record; gates.append(record['passed'])
                save(out/('numerical-'+kind+'.json'), record)
                for name, (mechanical, acoustic) in p['variants'].items():
                    if mechanical == kind:
                        c, e = compiler.compile(reduced, p['conductance'][acoustic])
                        models[name] = dict(compiled=c.payload(), evidence=e)
                print(kind, json.dumps({k:record[k] for k in ('reduction','mesh','full','ports','passed')}), flush=True)
    if calls > p['budget']['plateAssemblies']: raise ValueError('Assembly budget exceeded')
    save(out/'numerical.json', numerical)
    if not all(gates): raise ValueError('Physical reduction failed: preserve evidence, do not audition')
    save(out/'physical-models.json', models)
    save(out/'compiled-complete.json', {n:digest(out/n) for n in ('physical-models.json','numerical.json')})
    prior.protocol(out)


def render(out):
    import soundfile as sf
    from submediant.bowed_performance import BowTechnique, BowedPerformer, BowedInterpretationOptions
    from submediant.phrase_directions import PerformanceMode, BeatClock
    p = prior.protocol(out)
    for n, h in read(out/'compiled-complete.json').items():
        if digest(out/n) != h: raise ValueError('Changed compiled candidate')
    arm_count = 1+sum(len(p['mixtures']) if name=='f' else 1 for name in p['variants'])
    if p['budget'].get('preparationNativeRenders',6)+2*arm_count+1 > p['budget']['nativeRenders']:
        raise ValueError('Total native render budget insufficient; register a new protocol')
    if (out/'render-started.json').exists(): raise ValueError('Preserve render attempt')
    save(out/'render-started.json', dict(protocolHash=digest(out/'protocol.json')))
    models = read(out/'physical-models.json'); ctx = geo.context(p)
    training = geo.hollow.rows_for(p, ctx, 'fit')
    low = signal.butter(4, p['crossoverHz'], fs=RATE, output='sos')
    nominal = CompiledGeometryBody.parse(models['f']['compiled'])
    base_power = geo.training_power(training, signal.sosfilt(low, ctx['base']))
    pressure_power = geo.training_power(training, signal.sosfilt(low, geo.physical_wave(ctx['drive'], nominal)))
    scale = float(np.sqrt(base_power/pressure_power))
    opts = dict(baseline=ctx['baseOptions'])
    for name, model in models.items():
        for mix in (p['mixtures'] if name == 'f' else [.5]):
            label = name if mix == .5 else name+'-'+str(mix)
            opts[label] = replace(ctx['baseOptions'], compiled=CompiledGeometryBody.parse(model['compiled']), pressure_scale=scale, mix=mix, crossover_hz=p['crossoverHz'])
    frozen = {n:o.payload() for n,o in opts.items()}
    save(out/'frozen.json', frozen)
    save(out/'calibration.json', dict(pressureScale=scale, baselineLowPower=base_power, nominalPressureLowPower=pressure_power, qualification=p['calibration']))
    save(out/'frozen-complete.json', {n:digest(out/n) for n in ('frozen.json','calibration.json')})
    # Evaluation starts only after physical models, one training scalar and all mixes are frozen.
    rows = geo.hollow.rows_for(p, ctx, 'validation')
    analyzer = ctx['injector'].inject(ReferenceBandAnalyzer)
    timbre = ctx['injector'].inject(InstrumentTimbreAnalyzer)
    f0 = np.loadtxt(p['track']['f0']); f0[:,0] = np.rint(f0[:,0]*RATE)
    results = {}; proofs = {}; waves = dict(reference=ctx['reference'])
    control_id = identity(ctx['notes'])
    for name, option in opts.items():
        body = GeometryBowedBody(ctx['definition'], option)
        peak = geo.curve_peak(body)
        if not np.isfinite(peak) or peak > p['gates']['completeTransferPeak']: raise ValueError('Complete transfer cap failed '+name)
        factory = get_injector(geo.config(option)()).inject(BowedInstrumentFactory)
        native = factory.create(ctx['definition']).process(ctx['resolved'], {}, ctx['frames']).outputs
        expected = geo.cached(ctx['base'], ctx['drive'], option)
        np.testing.assert_allclose(native['out'], expected, atol=2e-14, rtol=0)
        np.testing.assert_array_equal(native['bite'], np.zeros(ctx['frames']))
        runtime = geo.config(option, True)
        class Tiny(runtime):
            def get_block_options(self): return BlockOptions(137)
        replay = studio_replay(ctx['definition'], ctx['notes'], ctx['frames'], Tiny, out)
        np.testing.assert_array_equal(native['out'], replay)
        if not np.isfinite(replay).all() or abs(replay[-240:]).max() > 1e-8: raise ValueError('Invalid output tail')
        y = replay*ctx['gain']; waves[name] = y; details = []
        for r in rows:
            n = r['note']; pred = y[r['sl']]; ref = r['reference']
            details.append(dict(noteId=n['index'], percentile=analyzer.compare_samples(ref,pred,sample_rate=RATE),
                loss=prior.loss(r['target'], prior.power(prior.transform(pred))),
                harmonic=prior.harmonic_motion(ref,pred,n,f0),
                timbre=timbre.compare_steady(ref,pred,sample_rate=RATE,fundamental_hz=n['hz'])))
        results[name] = dict(percentileError=100*np.sqrt(float(np.mean([sum(b['squaredDiscrepancy'] for b in r['percentile']['bands'])/r['percentile']['reference']['totalPower'] for r in details]))),
            shapeError=100*np.sqrt(float(np.mean([r['loss'] for r in details]))), notes=details)
        proofs[name] = dict(nativeCacheError=float(abs(native['out']-expected).max()), block137Exact=True, contactZero=True,
            tailPeak=float(abs(replay[-240:]).max()), completeTransferPeak=peak, performanceIdentity=control_id,
            factoryIdentity=factory.implementation_id)
        save(out/(name+'-candidate.json'), dict(format='submediant.experimental-geometry-body', version=1, parent=None,
            model=ctx['seed'].payload(), options=option.payload(), geometry=None, factoryIdentity=factory.implementation_id,
            qualification='Unparented coupled flat cut-plate body experiment, inherited source/upper response; dimensions not measured.'))
        print(name, 'percentile / shape', results[name]['percentileError'], results[name]['shapeError'], flush=True)
    for r in results.values():
        if [n['percentile']['schemaId'] for n in r['notes']] != [n['percentile']['schemaId'] for n in results['baseline']['notes']]: raise ValueError('Reference partition changed')
    flat = tuple(replace(n,bends=(),bow=BowTechnique(string=n.bow.string)) for n in ctx['notes'])
    performer = BowedPerformer(BowedInterpretationOptions(performance_mode=PerformanceMode.NON_EXPRESSIVE))
    resolved = performer.resolve(ctx['definition'],flat,(),BeatClock(120))
    waves['flat-counterfactual'] = get_injector(geo.config(opts['f'])()).inject(BowedInstrumentFactory).create(ctx['definition']).process(resolved,{},ctx['frames']).outputs['out']*ctx['gain']
    orders = dict(comparison=['reference','baseline','f'], cuts=['f','circle'], mixtures=['f-0.25','f','f-1.0'],
                  mechanisms=['f','stiff-control','air-control'], performance=['reference','flat-counterfactual','f'])
    ref_power = geo.training_power(training,ctx['reference'])
    rms = {n:float(np.sqrt(ref_power/geo.training_power(training,y))) for n,y in waves.items()}
    sl = slice(p['track']['start_frame'],p['track']['start_frame']+6*RATE); listening = {}
    for mode in ('common-gain','rms-matched'):
        gains = {n:(1. if n == 'reference' else rms[n] if mode == 'rms-matched' else rms['baseline']) for n in waves}
        headroom = min(1.,.9/max(float(abs(y[sl]*gains[n]).max()) for n,y in waves.items()))
        clips = {}
        for n,y in waves.items():
            clip = y[sl].copy()*gains[n]*headroom; clip[-120:] *= np.linspace(1,0,120); clips[n] = clip
            sf.write(out/(mode+'-'+n+'.wav'),clip,RATE,subtype='PCM_24')
        for n,order in orders.items():
            sf.write(out/(mode+'-'+n+'.wav'),np.concatenate([v for name in order for v in (clips[name],np.zeros(RATE//2))]),RATE,subtype='PCM_24')
        listening[mode] = dict(gains=gains,headroom=headroom,orders=orders,support='First6seconds of same development excerpt; mixed fit/evaluation notes. No claim of perceptual loudness equality.')
    for n,y in waves.items(): sf.write(out/(n+'-full-phrase.wav'),y[p['track']['start_frame']:p['track']['stop_frame']],RATE,subtype='FLOAT')
    tracking = []
    for path in p['inputs']:
        if path.endswith('/violin-controls.json'):
            tracking.append(dict(path=path,sha256=digest(Path(path)),details=read(Path(path))))
    save(out/'performance-controls.json',dict(identity=control_id,controls=p['track']['controls'],tracking=tracking,
        qualification='Inherited reference-derived controls, unchanged for all arms. Tracking coverage/fallback details retained from original extraction. No inferred physical pressure measurements.'))
    save(out/'evaluation.json',results); save(out/'proofs.json',proofs)
    save(out/'report.json',dict(scores={n:{k:v for k,v in r.items() if k!='notes'} for n,r in results.items()},
        flatCounterfactualShapeError=100*np.sqrt(geo.score(rows,waves['flat-counterfactual'])),
        calibration=read(out/'calibration.json'),listening=listening,numerical=read(out/'numerical.json'),limits=p['limits'],license=p['license']))
    plot(out, opts, models)
    prior.protocol(out)
    for n,h in read(out/'frozen-complete.json').items():
        if digest(out/n)!=h: raise ValueError('Frozen candidate changed')
    save(out/'complete.json',prior.pins(out))


def plot(out, options, models):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(10,5),layout='constrained'); hz=np.geomspace(20,5000,1500)
    for name, model in models.items():
        c=CompiledGeometryBody.parse(model['compiled'])
        ax.semilogx(hz,20*np.log10(np.maximum(abs(c.transfer(hz)),1e-12)),label=name)
    ax.axvline(700,color='gray',linestyle='--')
    ax.set(title='Coupled cut-plate experiment · raw monopole transfer',xlabel='Hz',ylabel='dB re1Pa/N at1m',ylim=(-100,20))
    ax.legend();ax.grid(alpha=.2);fig.savefig(out/'cut-body-response.png',dpi=150);plt.close(fig)


def main(arguments=None):
    parser=argparse.ArgumentParser(description=__doc__); sub=parser.add_subparsers(dest='action',required=True)
    r=sub.add_parser('register');r.add_argument('parent',type=Path);r.add_argument('aperture',type=Path);r.add_argument('out',type=Path)
    r=sub.add_parser('review');r.add_argument('parent',type=Path);r.add_argument('out',type=Path)
    for name in ('compile','render','run','audit','summary'):sub.add_parser(name).add_argument('out',type=Path)
    a=parser.parse_args(arguments)
    if a.action=='register':register(a.parent,a.aperture,a.out)
    elif a.action=='review':
        from scripts.luthier_cut_body_review import review
        review(a.parent,a.out)
    elif a.action=='compile':compile_models(a.out)
    elif a.action=='render':render(a.out)
    elif a.action=='audit':prior.audit(a.out)
    elif a.action=='summary':prior.audit(a.out);print(json.dumps(read(a.out/'report.json')['scores'],indent=2))
    else:compile_models(a.out);render(a.out);prior.audit(a.out)


if __name__=='__main__':main()
