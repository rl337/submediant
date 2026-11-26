"""Registered study of mechanical connection topology, not audio filter order."""
import argparse
import csv
from dataclasses import asdict, replace
from hashlib import sha256
from pathlib import Path
import zipfile
import numpy as np
from scipy import optimize
from pyiv import get_injector
from scripts import luthier_landscape_study as landscape
from scripts.physical_modeler import snapshot
from scripts.urmp_phrase_study import save,digest
from submediant.luthier_coupling import CouplingOptions,CouplingCompiler
from submediant.luthier_body_assembly import RadiationSnapshot,combine_radiation,BodyAssembler,AssemblyOptions
from submediant.luthier_geometry_body import CompiledGeometryBody
from submediant.luthier_cut_body import CutBodyCompiler
from submediant.luthier_fholes import CutPlateSolver,FHoleShape
from submediant.luthier_error_landscape import LandscapeSpectra
from submediant.reference_energy_bands import ReferenceBandAnalyzer,ReferenceBandSchema
from submediant.luthier_body_response import ReducedBowedBody,BodyResponseOptions
from submediant.bowed_contact import parse_contact_candidate
from submediant.bowed_physics import definition
from submediant.instrument_description import canonical_json

prior=landscape.prior;read=landscape.read;RATE=24000


class CouplingConfig(landscape.LandscapeConfig):
    def __init__(self,options=CouplingOptions()):self.options=options;super().__init__()
    def get_coupling_options(self):return self.options
    def get_coupling_compiler_class(self):return CouplingCompiler
    def configure(self):
        super().configure();self.register_instance(CouplingOptions,self.get_coupling_options())
        self.register(CouplingCompiler,self.get_coupling_compiler_class(),singleton=True)


def inventory():
    networks=[]
    for name,post,cavity in [('coupled','linked','shared'),('post-grounded','grounded','shared'),('post-released','released','shared'),
                             ('cavity-grounded','linked','grounded'),('post-sign-mismatch','reversed','shared'),('cavity-sign-mismatch','linked','reversed')]:
        for factor in ([1.] if post=='released' else [.25,1.,4.]):
            networks.append(dict(id=len(networks),name=name,options=asdict(CouplingOptions(post,cavity,factor)),diagnostic='mismatch' in name))
    candidates=[dict(id=0,network=None,method='aligned-fir',legacy=1.,physical=0.),dict(id=1,network=None,method='aligned-fir',legacy=0.,physical=0.)]
    for n in networks:
        for method in ('aligned-fir','iir'):
            for legacy in (0.,1.):
                for gain in (.125,.5,1.):candidates.append(dict(id=len(candidates),network=n['id'],method=method,legacy=legacy,physical=gain))
    return networks,candidates


def register(parent,out):
    if out.exists():raise ValueError('Use a new output directory')
    parent=parent.resolve();prior.audit(parent);p=prior.protocol(parent,False)
    # The fine plate source pins describe the already accepted numerical mesh, not new geometry.
    cut=next(Path(n) for n in p['inputs'] if n.endswith('luthier-cut-body-v1/protocol.json'))
    cp=read(cut);networks,candidates=inventory();files=snapshot();out.mkdir(parents=True)
    with zipfile.ZipFile(out/'source.zip','x',zipfile.ZIP_DEFLATED) as z:
        for n,b in files.items():z.writestr(n,b)
    pinned=['protocol.json','complete.json','stems.npz','schema.json','source-model.json','proofs.json','listening.json']
    protocol=dict(version=1,parent=str(parent),inputs={**p['inputs'],**{str(parent/n):digest(parent/n) for n in pinned}},
        code={n:sha256(b).hexdigest() for n,b in files.items()},archiveHash=digest(out/'source.zip'),
        track=p['track'],roles=p['roles'],base=p['base'],physical=p['physical'],pressureScale=p['pressureScale'],license=p['license'],
        mesh=dict(shape=cp['shape'],spacing=cp['meshStepsM'][-1],area=cp['areaReferenceM2'],levels=8),
        networks=networks,candidates=candidates,objective=p['objective'],
        selection='Training-only loss,id ranking; baseline/direct eligible. Orientation mismatch excluded from eligible selection. Freeze best overall and best coupled (all three strengths) separately. Grounding/release are intervention controls, not identified instruments. No development reselection.',
        mechanics='Outward plate coordinates; outward aperture integrated volume flow. Post energy kp/2*(pt qt+pb qb)^2; cavity energy rho c²/(2V)*(at qt+ab qb+qa)^2. Grounded variants remove off-block coupling but preserve each entire port self-block. Rayleigh alpha,beta fixed; stiffness-proportional damping follows each changed K.',
        assembly='direct+legacyWeight*legacy+physicalGain*L700(top+back+aperture). All observation weights1; same frozen pressure scale; methods aligned FIR and IIR.',
        primarySlice=dict(method='aligned-fir',legacy=0.,physical=.5),
        gates=dict(transferPeak=8.,reductionRelative=.02,coordinateTransfer=1e-8,defaultTransfer=1e-8,scoreParity=1e-10),
        budget=dict(networks=16,assemblies=194,meshAssemblies=1,enrichedReductions=1,nativeRenders=2),
        sources=['https://www.repository.cam.ac.uk/items/ff459c73-9ddc-4d96-b606-e34fbd43bc86','https://euphonics.org/5-3-0-the-origin-of-the-signature-modes-of-a-violin/'],
        limits=[*p['limits'],'This study changes mechanical connectivity and proportional damping terms, not radiation geometry. Grounding is a diagnostic constraint change; it is not a viable violin construction.',
            'Orientation mismatch is passive but inconsistent with the declared geometry; excluded from physical selection.',
            'The inherited model and one exposed violin performance remain confounds. Coordinate invariance and numerical convergence establish mathematical consistency, not real-instrument correctness.'])
    save(out/'protocol.json',protocol);save(out/'registered.json',dict(protocolHash=digest(out/'protocol.json')))
    print('Registered',len(networks),'networks and',len(candidates),'assemblies',flush=True)


def compile_models(out,p):
    archived=RadiationSnapshot.from_evidence(p['physical']['evidence'])
    plate=CutPlateSolver(archived.plate);compiler=CutBodyCompiler(archived.options,plate)
    shape=FHoleShape(**p['mesh']['shape']);system=plate.assemble(shape,'f',p['mesh']['spacing'],p['mesh']['area'])
    enriched=compiler.reduce(system,p['mesh']['levels'])
    extra=replace(archived,stiffness=tuple(map(tuple,enriched.stiffness)),ports=tuple(map(tuple,enriched.projected_ports)))
    save(out/'enriched-snapshot.json',asdict(extra))
    hz=np.geomspace(30,900,2000);models={};evidence={};proofs={}
    nominal=CompiledGeometryBody.parse(p['physical']['compiled']);nominal_norm=np.linalg.norm(nominal.transfer(hz))
    for spec in p['networks']:
        service=get_injector(CouplingConfig(CouplingOptions(**spec['options']))).inject(CouplingCompiler)
        network=service.network(archived);parts=service.compile(network,archived.options);model=combine_radiation(parts)
        expanded=combine_radiation(service.compile(service.network(extra),extra.options))
        error=np.linalg.norm(model.transfer(hz)-expanded.transfer(hz));den=np.linalg.norm(expanded.transfer(hz))
        relative=float(error/max(den,nominal_norm*1e-6));nominal_relative=float(error/nominal_norm)
        if relative>p['gates']['reductionRelative']:raise ValueError('Reduction convergence failed '+str(spec))
        signs=np.ones(len(network.mass));signs[-2]=-1
        flipped=combine_radiation(service.compile(network.coordinates(signs),archived.options))
        coordinate=float(np.max(abs(flipped.transfer(hz)-model.transfer(hz))))
        if coordinate>p['gates']['coordinateTransfer']:raise ValueError('Coordinate invariance failed')
        impulse=np.zeros(24000);impulse[0]=.01
        a=landscape.geo.physical_wave(impulse,model);b=landscape.geo.physical_wave(impulse,flipped)
        waveform_error=float(np.max(abs(a-b)))
        if waveform_error>1e-10:raise ValueError('Coordinate waveform changed')
        if spec['name']=='coupled' and spec['options']['post_factor']==1:
            parity=float(np.max(abs(model.transfer(hz)-nominal.transfer(hz))))
            if parity>p['gates']['defaultTransfer']:raise ValueError('Nominal network changed')
        detail=service.evidence(network,archived.options,np.geomspace(30,900,181))
        dense=np.array(detail['pressureReal'])+1j*np.array(detail['pressureImag'])
        direct_error=float(np.max(abs(model.transfer(np.array(detail['frequencyHz']))-dense.sum(axis=1))))
        if direct_error>1e-7:raise ValueError('Dense modal oracle mismatch')
        proofs[str(spec['id'])]=dict(reductionRelative=relative,reductionNominalNormalized=nominal_relative,nearSilent=bool(den<nominal_norm*1e-6),coordinateTransferError=coordinate,coordinateWaveformError=waveform_error,denseTransferError=direct_error)
        models[str(spec['id'])]=model.payload();evidence[str(spec['id'])]=dict(spec=spec,**detail)
        print('Mechanical checks',spec['name'],spec['options']['post_factor'],relative,flush=True)
    save(out/'models.json',models);save(out/'mechanics.json',evidence);save(out/'mechanical-proofs.json',proofs)
    return {int(k):CompiledGeometryBody.parse(v) for k,v in models.items()}


def context(p):
    parent=Path(p['parent']);data=np.load(parent/'stems.npz')
    return {k:data[k] for k in ('direct','legacy','base','reference')}


def render(p,stems,c,models):
    if c['network'] is None:return stems['base'].copy() if c['legacy']==1 else stems['direct'].copy()
    wave=p['pressureScale']*landscape.geo.physical_wave(stems['direct'],models[c['network']])
    return stems['direct']+c['legacy']*stems['legacy']+c['physical']*BodyAssembler(AssemblyOptions()).low(wave,c['method'])


def score(p,stems,models,role,schema):
    inj=get_injector(CouplingConfig());service=inj.inject(LandscapeSpectra);energy=service.energy
    notes=[n for n in p['track']['notes'] if n['index'] in p['roles'][role]];count=len(p['candidates']);nb=len(schema.bin_edges)-1
    results=dict(loss=np.zeros(count),shape=np.zeros(count),power_ratio=np.zeros(count),bands=np.zeros((count,nb)),missing=np.zeros((count,nb)),excess=np.zeros((count,nb)),notes=np.zeros((count,len(notes))))
    targets=[energy.analyze_samples(stems['reference'][n['start_frame']:n['start_frame']+n['duration_frames']],sample_rate=RATE).mean_power_spectrum for n in notes]
    groups={}
    for c in p['candidates']:groups.setdefault((c['network'],c['method']),[]).append(c)
    max_parity=0.
    for (network,method),items in groups.items():
        physical=np.zeros(len(stems['direct'])) if network is None else BodyAssembler(AssemblyOptions()).low(p['pressureScale']*landscape.geo.physical_wave(stems['direct'],models[network]),method)
        basis=np.array([stems['direct'],stems['legacy'],physical]);cs=np.array([[1,c['legacy'],c['physical']] for c in items]);ids=[c['id'] for c in items]
        for j,(note,target) in enumerate(zip(notes,targets)):
            sl=slice(note['start_frame'],note['start_frame']+note['duration_frames']);gram=service.prepare(basis[:,sl]);scores=service.scores(gram,cs,target,schema.weights())
            for name,value in scores.items():results[name][ids]+=value/len(notes)
            results['notes'][ids,j]=scores['loss']
            if j==0:
                waveform=cs[0]@basis[:,sl]
                if abs(waveform).max()<=1:
                    psd=energy.analyze_samples(waveform,sample_rate=RATE).mean_power_spectrum
                    discrepancy=abs(float(np.sum((np.sqrt(psd)-np.sqrt(target))**2)/target.sum()-scores['loss'][0]));max_parity=max(max_parity,discrepancy)
        print(role,'scored',network,method,flush=True)
    if max_parity>p['gates']['scoreParity']:raise ValueError('Direct-score parity failed')
    results['parity']=np.array(max_parity);return results


def response(p,c,models,hz):
    seed=parse_contact_candidate(canonical_json(read(Path(p['parent'])/'source-model.json')))
    old=ReducedBowedBody(definition(seed),BodyResponseOptions.parse(p['base'])).transfer(hz)
    if c['network'] is None:return old if c['legacy']==1 else np.ones(len(hz),dtype=complex)
    low=BodyAssembler(AssemblyOptions()).transfer(hz,c['method'])
    return 1+c['legacy']*(old-1)+c['physical']*low*p['pressureScale']*models[c['network']].transfer(hz)


def peak(p,c,models,refine=False):
    hz=np.linspace(0,12000,4001 if not refine else 12001)
    if refine and c['network'] is not None:
        for row in models[c['network']].filters:
            pole=np.roots(row[3:])[0];center=abs(np.angle(pole))*RATE/(2*np.pi);width=max(.1,-np.log(abs(pole))*RATE/(2*np.pi))
            hz=np.r_[hz,center+np.arange(-4,5)*width/2]
        hz=np.unique(np.clip(hz,0,12000))
    values=abs(response(p,c,models,hz));maximum=float(values.max())
    if refine:
        for i in np.where((values[1:-1]>values[:-2])&(values[1:-1]>values[2:]))[0]+1:
            fit=optimize.minimize_scalar(lambda f:-float(abs(response(p,c,models,np.array([f]))[0])),bounds=(hz[i-1],hz[i+1]),method='bounded')
            maximum=max(maximum,-float(fit.fun))
    return maximum


def fit(out):
    p=prior.protocol(out)
    if (out/'fit-started.json').exists():raise ValueError('Preserve fitting attempt')
    save(out/'fit-started.json',dict(protocolHash=digest(out/'protocol.json')))
    models=compile_models(out,p);stems=context(p);schema=ReferenceBandSchema.parse(read(Path(p['parent'])/'schema.json'))
    scores=score(p,stems,models,'fit',schema);scores['screenPeak']=np.array([peak(p,c,models) for c in p['candidates']])
    np.savez_compressed(out/'training.npz',**scores);refined={};rejected=[]
    def allowed(c):return c['network'] is None or not p['networks'][c['network']]['diagnostic']
    def accept(i):
        if str(i) not in refined:refined[str(i)]=peak(p,p['candidates'][i],models,True)
        good=refined[str(i)]<=p['gates']['transferPeak']
        if not good:rejected.append(i)
        return good
    ranking=sorted(range(len(p['candidates'])),key=lambda i:(scores['loss'][i],i))
    def choose(predicate):
        return next((i for i in ranking if predicate(p['candidates'][i]) and scores['screenPeak'][i]<=p['gates']['transferPeak'] and accept(i)),None)
    best=choose(allowed);coupled=choose(lambda c:c['network'] is not None and p['networks'][c['network']]['name']=='coupled')
    if best is None:raise ValueError('No eligible assembly')
    # Fixed mechanical slice is preregistered; coefficient1 for every topology.
    representatives={}
    for spec in p['networks']:
        if spec['options']['post_factor']==1:
            i=next(c['id'] for c in p['candidates'] if c['network']==spec['id'] and all(c[k]==v for k,v in p['primarySlice'].items()))
            if accept(i):representatives[spec['name']]=i
    accept(0);accept(1)
    save(out/'frozen.json',dict(best=best,bestCoupled=coupled,representatives=representatives,refinedPeaks=refined,rejected=rejected))
    save(out/'fit-complete.json',{n:digest(out/n) for n in ('training.npz','models.json','mechanics.json','mechanical-proofs.json','enriched-snapshot.json','frozen.json')})
    prior.protocol(out);print('Frozen',best,coupled,flush=True)


def verify(out,manifest):
    for n,h in read(out/manifest).items():
        if digest(out/n)!=h:raise ValueError('Frozen artifact changed '+n)


def evaluate(out):
    p=prior.protocol(out);verify(out,'fit-complete.json')
    if (out/'evaluation-started.json').exists():raise ValueError('Preserve evaluation attempt')
    save(out/'evaluation-started.json',dict(fitHash=digest(out/'fit-complete.json')))
    models={int(k):CompiledGeometryBody.parse(v) for k,v in read(out/'models.json').items()};stems=context(p)
    schema=ReferenceBandSchema.parse(read(Path(p['parent'])/'schema.json'));dev=score(p,stems,models,'validation',schema)
    np.savez_compressed(out/'development.npz',**dev);train=np.load(out/'training.npz');frozen=read(out/'frozen.json')
    rows=[]
    for c in p['candidates']:
        i=c['id'];spec=None if c['network'] is None else p['networks'][c['network']]
        rows.append(dict(**c,topology=('incumbent' if i==0 else 'direct-only') if spec is None else spec['name'],postFactor=None if spec is None else spec['options']['post_factor'],
            diagnostic=False if spec is None else spec['diagnostic'],trainError=float(100*np.sqrt(train['loss'][i])),developmentError=float(100*np.sqrt(dev['loss'][i])),
            developmentShape=float(100*np.sqrt(dev['shape'][i])),developmentPower=float(dev['power_ratio'][i]),notesImproved=int(np.sum(dev['notes'][i]<dev['notes'][0]-1e-12)),notesRegressed=int(np.sum(dev['notes'][i]>dev['notes'][0]+1e-12)),screenPeak=float(train['screenPeak'][i]),refinedPeak=frozen['refinedPeaks'].get(str(i))))
    with (out/'matrix.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    primary=[r for r in rows if r['network'] is not None and all(r[k]==v for k,v in p['primarySlice'].items())]
    report=dict(baseline=rows[0],directOnly=rows[1],best=rows[frozen['best']],bestCoupled=rows[frozen['bestCoupled']] if frozen['bestCoupled'] is not None else None,
        primarySlice=primary,rows=rows,developmentParity=float(dev['parity']),scope='One already-examined violin; winners frozen before development; orientation mismatches diagnostic only.',limits=p['limits'])
    save(out/'report.json',report);save(out/'evaluated-complete.json',{n:digest(out/n) for n in ('development.npz','report.json','matrix.csv')})
    print('Results',report['baseline'],report['best'],report['bestCoupled'],flush=True)


def deliver(out):
    import soundfile as sf
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from submediant.bowed_performance import BowTechnique,BowedPerformer,BowedInterpretationOptions
    from submediant.phrase_directions import PerformanceMode,BeatClock
    from submediant.bowed_dsp import BowedInstrumentFactory
    from submediant.luthier_geometry_body import GeometryBodyOptions
    p=prior.protocol(out);verify(out,'fit-complete.json');verify(out,'evaluated-complete.json')
    if (out/'delivery-started.json').exists():raise ValueError('Preserve delivery attempt')
    save(out/'delivery-started.json',dict(evaluationHash=digest(out/'evaluated-complete.json')))
    models={int(k):CompiledGeometryBody.parse(v) for k,v in read(out/'models.json').items()};stems=context(p);frozen=read(out/'frozen.json');report=read(out/'report.json')
    chosen=dict(baseline=0,direct_only=1,selected=frozen['best'],**frozen['representatives'])
    if frozen['bestCoupled'] is not None:chosen['coupled-selected']=frozen['bestCoupled']
    waves={};proofs={};details={};inj=get_injector(CouplingConfig());bands=inj.inject(ReferenceBandAnalyzer)
    schema=ReferenceBandSchema.parse(read(Path(p['parent'])/'schema.json'))
    for name,i in chosen.items():
        c=p['candidates'][i];y=render(p,stems,c,models);repeated=render(p,stems,c,models)
        np.testing.assert_array_equal(y,repeated)
        if not np.isfinite(y).all() or abs(y).max()>1 or abs(y[-240:]).max()>1e-8:raise ValueError('Invalid audition '+name)
        waves[name]=y;proofs[name]=dict(exactReplay=True,peak=float(abs(y).max()),tail=float(abs(y[-240:]).max()));detail={}
        for role,filename in [('fit','training.npz'),('validation','development.npz')]:
            cached=np.load(out/filename);rows=[]
            for j,n in enumerate(n for n in p['track']['notes'] if n['index'] in p['roles'][role]):
                sl=slice(n['start_frame'],n['start_frame']+n['duration_frames'])
                ref=bands.energy.analyze_samples(stems['reference'][sl],sample_rate=RATE);pred=bands.energy.analyze_samples(y[sl],sample_rate=RATE)
                detail_note=bands.compare_analyses(ref,pred,schema);loss=sum(b['squaredDiscrepancy'] for b in detail_note['bands'])/detail_note['reference']['totalPower']
                if abs(loss-cached['notes'][i,j])>p['gates']['scoreParity']:raise ValueError('Audition score mismatch')
                rows.append(dict(note=n['index'],pitch=n['pitch'],percentile=detail_note))
            detail[role]=rows
        details[name]=detail
    # One contact-free flat source, repeated natively for deterministic verification.
    seed=parse_contact_candidate(canonical_json(read(Path(p['parent'])/'source-model.json')));d=definition(seed)
    authored=prior.texture.notes_for(p['track']);flat=tuple(replace(n,bends=(),bow=BowTechnique(string=n.bow.string)) for n in authored)
    performer=BowedPerformer(BowedInterpretationOptions(performance_mode=PerformanceMode.NON_EXPRESSIVE));resolved=performer.resolve(d,flat,(),BeatClock(120))
    opts=GeometryBodyOptions(base=BodyResponseOptions.parse(p['base']));factory=get_injector(landscape.geo.config(opts)()).inject(BowedInstrumentFactory)
    native=factory.create(d).process(resolved,{},len(stems['reference'])).outputs
    replay=factory.create(d).process(resolved,{},len(stems['reference'])).outputs
    np.testing.assert_array_equal(native['out'],replay['out']);gain=p['track']['fixed_model_gain'];direct=native['pitched']*d.level.as_dsp_float()*gain
    fs=dict(direct=direct,legacy=native['out']*gain-direct,base=native['out']*gain)
    for name in ('coupled','selected'):
        if name in chosen:waves['flat-'+name]=render(p,fs,p['candidates'][chosen[name]],models)
    waves['reference']=stems['reference'];clip=slice(p['track']['start_frame'],p['track']['start_frame']+6*RATE)
    headroom=min(1.,.95/max(float(abs(y[clip]).max()) for y in waves.values()))
    for name,y in waves.items():sf.write(out/(name+'.wav'),y[clip]*headroom,RATE,subtype='FLOAT')
    orders=dict(comparison=['reference','baseline','selected'],topology=[n for n in ('reference','coupled','post-grounded','post-released','cavity-grounded') if n in waves],performance=['reference','flat-selected','selected'])
    if 'coupled-selected' in waves:orders['coupled-comparison']=['reference','baseline','coupled-selected']
    for name,order in orders.items():sf.write(out/(name+'.wav'),np.concatenate([np.r_[waves[n][clip]*headroom,np.zeros(RATE//2)] for n in order]),RATE,subtype='FLOAT')
    save(out/'listening.json',dict(orders=orders,commonGain=headroom,nativeRenders=2,flatNativeExact=True,scope='First6seconds; identical common headroom; no candidate gain fitting or RMS normalization.'))
    save(out/'render-proofs.json',proofs);save(out/'selected-details.json',details)
    primary=report['primarySlice'];names=list(dict.fromkeys(r['topology'] for r in primary));fig,axes=plt.subplots(1,2,figsize=(13,5),sharey=True)
    for ax,key,title in zip(axes,('trainError','developmentError'),('Training','Exposed development')):
        for name in names:
            rows=[r for r in primary if r['topology']==name];ax.plot([r['postFactor'] for r in rows],[r[key] for r in rows],'o--' if 'mismatch' in name else 'o-',label=name)
        ax.axhline(report['baseline'][key],color='gray',ls=':',label='Incumbent');ax.set(xscale='log',xlabel='Soundpost stiffness factor (nominal 60 kN/m)',title=title);ax.grid(alpha=.2)
    axes[0].set_ylabel('Reference-percentile magnitude error (%)');axes[1].legend(fontsize=8)
    fig.suptitle('Mechanical connectivity · fixed audio assembly: direct + 0.5 physical, aligned 700 Hz\nAll output weights 1; common calibration; sign mismatches are diagnostic')
    fig.tight_layout();fig.savefig(out/'coupling-errors.png',dpi=150);plt.close(fig)
    evidence=read(out/'mechanics.json');fig,axes=plt.subplots(2,1,figsize=(10,8),sharex=True)
    for spec in p['networks']:
        if spec['options']['post_factor']!=1 or spec['diagnostic']:continue
        e=evidence[str(spec['id'])];hz=np.array(e['frequencyHz']);mob=np.array(e['mobilityReal'])+1j*np.array(e['mobilityImag']);pressure=np.array(e['pressureReal'])+1j*np.array(e['pressureImag'])
        axes[0].semilogy(hz,np.maximum(abs(mob),1e-20),label=spec['name']);axes[1].semilogy(hz,np.maximum(abs(pressure.sum(axis=1)),1e-20),label=spec['name'])
    axes[0].set(ylabel='Generalized driving-point mobility magnitude',title='Mechanical responses at nominal soundpost strength');axes[1].set(ylabel='Compact pressure transfer magnitude',xlabel='Digital frequency (Hz)');axes[0].legend()
    for ax in axes:ax.grid(alpha=.2)
    fig.tight_layout();fig.savefig(out/'mechanical-responses.png',dpi=150);plt.close(fig)
    # Native HTML is a repeatable study report, alongside the full machine-readable matrix.
    rows=''.join('<tr>'+''.join('<td>'+str(r[k])+'</td>' for k in ('topology','postFactor','trainError','developmentError','notesImproved','notesRegressed'))+'</tr>' for r in primary)
    html='''<!doctype html><meta charset="utf-8"><title>Luthier mechanical coupling</title><style>body{font:16px system-ui;max-width:1050px;margin:30px auto;padding:20px}img{width:100%}td,th{padding:8px;border-bottom:1px solid #ddd;text-align:right}audio{width:100%}</style><h1>Luthier: mechanical coupling study</h1><p>16 mechanical networks, 194 audio assemblies. Performance controls and pressure calibration fixed. Previously examined violin development recording; no promotion. Coordinate changes are invariant tests; inconsistent-sign connections are diagnostics.</p><p>Outward-normal plate motion makes soundpost extension top + back. Cavity compression depends on plate volume change + outward aperture volume displacement. Grounding removes cross-port forces, not output sound.</p><img src="coupling-errors.png"><img src="mechanical-responses.png"><h2>Fixed assembly results</h2><p>Direct + 0.5 physical, no inherited body, aligned700. Primary errors are percentages; development note counts compare with incumbent. Network topology changes may also change Rayleigh stiffness-proportional damping.</p><table><tr><th>Topology</th><th>Post factor</th><th>Training error</th><th>Development error</th><th>Improved notes</th><th>Regressed notes</th></tr>'''+rows+'''</table><h2>Reference → incumbent → training-selected assembly</h2><audio controls src="comparison.wav"></audio><h2>Reference → coupled → grounded post → released post → grounded cavity</h2><audio controls src="topology.wav"></audio><p><a href="matrix.csv">All 194 assemblies</a> · <a href="report.json">Numerical report</a> · <a href="mechanics.json">Modes, static compliance and signed transfer contributions</a> · <a href="mechanical-proofs.json">Convergence and invariance</a> · <a href="selected-details.json">Per-note percentile analysis</a></p><p>Flat coupon, single back mode, simplified cavity and no directional radiation. Installed soundpost strength is hypothetical. Corpus/license/measurement gaps remain inherited. Grounded controls are not proposed violin constructions; sign mismatches are excluded from eligible selection.</p>'''
    (out/'coupling-report.html').write_text(html)
    prior.protocol(out);save(out/'complete.json',{x.name:digest(x) for x in out.iterdir() if x.is_file() and x.name!='complete.json'});prior.audit(out)


def main(arguments=None):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='action',required=True)
    reg=sub.add_parser('register');reg.add_argument('parent',type=Path);reg.add_argument('out',type=Path)
    for name in ('fit','evaluate','deliver','run','audit'):sub.add_parser(name).add_argument('out',type=Path)
    a=parser.parse_args(arguments)
    if a.action=='register':register(a.parent,a.out)
    elif a.action=='fit':fit(a.out)
    elif a.action=='evaluate':evaluate(a.out)
    elif a.action=='deliver':deliver(a.out)
    elif a.action=='audit':prior.audit(a.out)
    else:fit(a.out);evaluate(a.out);deliver(a.out)


if __name__=='__main__':main()
