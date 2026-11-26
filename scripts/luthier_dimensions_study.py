"""Documented dimensional bounds, spatial pilot and bounded geometry grid."""
import argparse
from dataclasses import asdict,replace
from hashlib import sha256
from itertools import product
from pathlib import Path
import zipfile
import csv
import numpy as np
from pyiv import get_injector
from scripts import luthier_coupling_study as coupling
from scripts.physical_modeler import snapshot
from scripts.urmp_phrase_study import save,digest
from submediant.luthier_spatial_body import SpatialOptions,SpatialBody,SpatialBodyCompiler,SpatialReductionOptions,SpatialReducer,SpatialSnapshot,patch_ports
from submediant.luthier_body_assembly import RadiationSnapshot,BodyAssembler,AssemblyOptions
from submediant.luthier_fholes import CutPlateOptions,CutPlateSolver,FHoleShape
from submediant.luthier_cut_body import CutBodyOptions,CutBodyCompiler
from submediant.luthier_error_landscape import LandscapeSpectra
from submediant.reference_energy_bands import ReferenceBandAnalyzer,ReferenceBandSchema
from scipy import optimize

prior=coupling.prior;read=coupling.read;RATE=24000
CATALOG=Path('examples/instruments/violin-dimension-references.json')
AXIS_KEYS=['length','width','top','back','depth']
RECEIVERS=[None,[0,0,1],[0,0,-1],[0,1,0],[1/np.sqrt(3)]*3]
MIXES=[(0.,.125),(0.,.5),(1.,.125),(1.,.5)]


class DimensionsConfig(coupling.CouplingConfig):
    def __init__(self,back=.0035):self.back=back;super().__init__()
    def get_spatial_options(self):return SpatialOptions(back_thickness_m=self.back)
    def get_spatial_compiler_class(self):return SpatialBodyCompiler
    def configure(self):
        super().configure();self.register_instance(SpatialOptions,self.get_spatial_options())
        self.register(SpatialBodyCompiler,self.get_spatial_compiler_class(),singleton=True)
        self.register_instance(SpatialReductionOptions,SpatialReductionOptions());self.register(SpatialReducer,SpatialReducer,singleton=True)


def body_payload(body):
    return {**{k:getattr(body,k).tolist() for k in ('filters','observations','positions','compact')},'options':asdict(body.options)}


def parse_body(value):return SpatialBody(**{k:np.array(v) for k,v in value.items() if k!='options'},options=SpatialOptions(**value['options']))


def register(parent,out):
    if out.exists():raise ValueError('Preserve experiments; choose a new directory')
    parent=parent.resolve();prior.audit(parent);p=prior.protocol(parent,False);catalog=read(CATALOG)
    b=catalog['searchBounds'];axes=dict(length=b['bodyLengthM'],width=b['equivalentRectangleWidthM'],top=b['topUniformThicknessM'],back=b['backUniformThicknessM'],depth=b['ribDepthM'])
    geometries=[dict(id=i,**dict(zip(axes,values))) for i,values in enumerate(product(*axes.values()))]
    cut=read(next(Path(n) for n in p['inputs'] if n.endswith('luthier-cut-body-v1/protocol.json')))
    files=snapshot();out.mkdir(parents=True)
    with zipfile.ZipFile(out/'source.zip','x',zipfile.ZIP_DEFLATED) as z:
        for n,data in files.items():z.writestr(n,data)
    inputs={**p['inputs'],str(CATALOG.resolve()):digest(CATALOG),**{str(parent/n):digest(parent/n) for n in ('protocol.json','complete.json','stems.npz','schema.json','source-model.json')}}
    save(out/'protocol.json',dict(version=1,parent=str(parent),inputs=inputs,code={n:sha256(data).hexdigest() for n,data in files.items()},archiveHash=digest(out/'source.zip'),
        track=p['track'],roles=p['roles'],base=p['base'],pressureScale=p['pressureScale'],license=p['license'],physical=p['physical'],axes=axes,geometries=geometries,receivers=RECEIVERS,mixes=MIXES,
        shape=cut['shape'],area=cut['areaReferenceM2'],catalog=catalog,objective=p['objective'],
        selection='For each geometry/assembly average squared loss over four fixed receiver scenarios; training loss,geometry,mix ranking. Wavepeak<=1. Refine complete transfer<=8 allfour receivers, then mechanical convergence/64patch gate; atmost3distinct finalist geometries tested, otherwise stop retaining incumbent. Compact report-only. Exact incumbent/direct-only eligible. No development reselection.',
        pilot=dict(coarseSpacing=.0018,fineSpacing=.00135,levels=[12,16],patchDivisions=[2,4,8],mechanicsBand=[30.,900.],reductionTolerance=.05,meshTolerance=.10,patchTolerance=.05),
        budget=dict(geometryCount=243,assemblyScores=4862,topPlatePairs=27,maximumMeshAssemblies=54,nativeRenders=2,priorFailedPilotMeshAssemblies=14,priorFailedPilot='build/luthier-dimensions-v1',offlineModalLimit=50),
        controls='Frozen source,pitch/AM,drive calibration,material,post60k,Rayleighalpha/beta,absolute7cmfholes/64mmseparation,32mmbridgefeet andcentercontact. Flatrectangularoutline; uniformthickness; fixedphysicalholes. Depthchangescavityandpatchz. Backthicknesschangesmass/stiffness. No pergeometrynormalization.',
        radiation='16 integrated top patches,16 sine back patches,2 aperture point volumes. Retarded spherical free-space Green functions via normalized129tapKaiser8.6sinc fractional delays; common64frame causal delay applied to all branches then compensated offline. No baffling/scattering/feedback loading. Distances1m in four scenarios; observation grid is not uniform solidangle.',
        stop='Nominal and one-axis extrema must pass regional reduction, mesh and spatial quadrature gates before fitting. Failed models remain artifacts; no automatic promotion.',
        limits=[*p['limits'],'Reference catalogue has incomplete, differently defined dimensions. Price is not a fitting weight. Equivalent rectangle width and uniform thickness are hypotheses, not measured museum geometry.',
            'Flat rectangular cut plate and one back sine mode; arching, ribs, actual outline and radiation boundary scattering omitted. A fitted region is model/recording-conditioned, not a violin-quality surface.']))
    save(out/'registered.json',dict(protocolHash=digest(out/'protocol.json')))


def key(g):return '-'.join(str(round(g[k]*1e6)) for k in ('length','width','top'))


def plate_data(p,g,spacing,levels):
    o=replace(RadiationSnapshot.from_evidence(p['physical']['evidence']).plate,length_m=g['length'],width_m=g['width'],thickness_m=g['top'])
    solver=CutPlateSolver(o);compiler=CutBodyCompiler(CutBodyOptions(),solver);shape=FHoleShape(**p['shape'])
    system=solver.assemble(shape,'f',spacing,p['area']);reduced=get_injector(DimensionsConfig()).inject(SpatialReducer).reduce(system,levels)
    return system,reduced


def create_body(p,g,system,reduced,divisions=4,positions_geometry=None):
    old=RadiationSnapshot.from_evidence(p['physical']['evidence'])
    # Same fixed aperture contour: update only the finite-wall inverse conductivity.
    conductance=1/(1/old.conductance+(g['top']-old.plate.thickness_m)/p['area'])
    snap=SpatialSnapshot(system.options,replace(old.options,rib_depth_m=g['depth']),conductance,tuple(map(tuple,reduced.stiffness)),tuple(map(tuple,reduced.projected_ports)))
    ports,xy=patch_ports(system,reduced.basis,divisions)
    compiler=get_injector(DimensionsConfig(g['back'])).inject(SpatialBodyCompiler)
    body=compiler.compile(snap,ports,xy,divisions)
    if positions_geometry is not None:
        positions=body.positions.copy();positions[:,0]*=positions_geometry['length']/g['length'];positions[:,1]*=positions_geometry['width']/g['width'];positions[:,2]*=positions_geometry['depth']/g['depth']
        # Actual aperture coordinates stay fixed in millimetres on the top plane.
        positions[-2:,0]=0;positions[-2:,1]=[-.032,.032]
        body=replace(body,positions=positions)
    return body


def relative(a,b):return float(np.linalg.norm(a-b)/max(np.linalg.norm(b),1e-20))


def pilot(out):
    p=prior.protocol(out)
    if (out/'pilot-started.json').exists():raise ValueError('Preserve pilot attempt')
    save(out/'pilot-started.json',dict(protocolHash=digest(out/'protocol.json')))
    nominal={k:v[1] for k,v in p['axes'].items()};cases=[dict(name='nominal',**nominal)]
    for k in AXIS_KEYS:
        for index,label in ((0,'low'),(2,'high')):cases.append(dict(nominal,name=k+'-'+label,**{k:p['axes'][k][index]}))
    cases.sort(key=lambda g:(0 if g['name']=='nominal' else 1 if g['name']=='length-high' else 2))
    hz=np.geomspace(30,900,240);cache={};reports=[]
    for g in cases:
        k=key(g)
        if k not in cache:
            coarse,low=plate_data(p,g,p['pilot']['coarseSpacing'],12)
            high=get_injector(DimensionsConfig()).inject(SpatialReducer).reduce(coarse,16)
            fine,ref=plate_data(p,g,p['pilot']['fineSpacing'],16)
            cache[k]=(coarse,low,high,fine,ref)
        coarse,low,high,fine,ref=cache[k]
        a=create_body(p,g,coarse,low);b=create_body(p,g,coarse,high);c=create_body(p,g,fine,ref)
        reduction=relative(a.regional_transfer(hz),b.regional_transfer(hz));mesh=relative(b.regional_transfer(hz),c.regional_transfer(hz))
        spatial_mesh=max(relative(b.transfer(hz,r),c.transfer(hz,r)) for r in p['receivers'][1:])
        d=create_body(p,g,fine,ref,8)
        quadrature=max(relative(c.transfer(hz,r),d.transfer(hz,r)) for r in p['receivers'][1:])
        result=dict(case=g,reduction=reduction,regionalMesh=mesh,spatialMesh=spatial_mesh,quadrature=quadrature,
            ranks=[low.basis.shape[1],high.basis.shape[1],ref.basis.shape[1]],actualMeshM=[[s.hx,s.hy] for s in (coarse,fine)],removedAreasM2=[float((~s.material_mask).sum()*s.hx*s.hy) for s in (coarse,fine)],staticPortError=float(ref.static_error.max()),
            passed=bool(reduction<=p['pilot']['reductionTolerance'] and max(mesh,spatial_mesh)<=p['pilot']['meshTolerance'] and quadrature<=p['pilot']['patchTolerance']))
        reports.append(result);save(out/('pilot-'+g['name']+'.json'),result)
        save(out/('pilot-'+g['name']+'-body.json'),body_payload(c))
        print('Pilot',g['name'],result,flush=True)
        if g['name']=='nominal':
            x=np.zeros(48000);x[0]=.001
            discrepancies=[float(np.max(abs(y-c.direct_render(x,r)))) for y,r in zip(c.render_many(x,p['receivers']),p['receivers'])]
            if max(discrepancies)>1e-10:raise ValueError('Spatial time/frequency oracle failed')
            save(out/'propagation-proof.json',dict(directFFTErrors=discrepancies,commonDelayFrames=64))
    save(out/'pilot.json',dict(cases=reports,passed=all(r['passed'] for r in reports)))
    save(out/'pilot-complete.json',{f.name:digest(f) for f in out.glob('pilot-*.json')})
    if not all(r['passed'] for r in reports):raise ValueError('Spatial pilot failed; preserve diagnostics and do not fit dimensions')


def load_models(out):return [parse_body(read(path)) for path in sorted(out.glob('geometry-*-body.json'))]


def finalist_gate(p,g):
    coarse,low=plate_data(p,g,p['pilot']['coarseSpacing'],12)
    high=get_injector(DimensionsConfig()).inject(SpatialReducer).reduce(coarse,16)
    fine,ref=plate_data(p,g,p['pilot']['fineSpacing'],16)
    a=create_body(p,g,coarse,low);b=create_body(p,g,coarse,high);c=create_body(p,g,fine,ref);d=create_body(p,g,fine,ref,8)
    hz=np.geomspace(30,900,240)
    reduction=relative(a.regional_transfer(hz),b.regional_transfer(hz));mesh=max(relative(b.regional_transfer(hz),c.regional_transfer(hz)),*[relative(b.transfer(hz,r),c.transfer(hz,r)) for r in p['receivers'][1:]])
    patch=max(relative(c.transfer(hz,r),d.transfer(hz,r)) for r in p['receivers'][1:])
    return dict(reduction=reduction,mesh=mesh,patch=patch,passed=bool(reduction<=.05 and mesh<=.1 and patch<=.05))


def transfer_peak(p,body,mix,receiver):
    from submediant.luthier_body_response import ReducedBowedBody,BodyResponseOptions
    from submediant.bowed_contact import parse_contact_candidate
    from submediant.bowed_physics import definition
    from submediant.instrument_description import canonical_json
    seed=parse_contact_candidate(canonical_json(read(Path(p['parent'])/'source-model.json')))
    old=ReducedBowedBody(definition(seed),BodyResponseOptions.parse(p['base']));assembler=BodyAssembler(AssemblyOptions());l,g=MIXES[mix]
    def response(hz):return 1+l*(old.transfer(hz)-1)+g*p['pressureScale']*assembler.transfer(hz,'aligned-fir')*body.transfer(hz,receiver)
    hz=np.linspace(0,12000,12001)
    for row in body.filters:
        pole=np.roots(row[3:])[0];center=abs(np.angle(pole))*RATE/(2*np.pi);width=max(.1,-np.log(abs(pole))*RATE/(2*np.pi));hz=np.r_[hz,center+np.arange(-4,5)*width/2]
    hz=np.unique(np.clip(hz,0,12000));values=abs(response(hz));peak=float(values.max())
    for i in np.where((values[1:-1]>values[:-2])&(values[1:-1]>values[2:]))[0]+1:
        point=optimize.minimize_scalar(lambda f:-float(abs(response(np.array([f]))[0])),bounds=(hz[i-1],hz[i+1]),method='bounded')
        peak=max(peak,-float(point.fun))
    return peak


def mechanics(out,p):
    models=[];cache={};reports=[]
    for g in p['geometries']:
        k=key(g)
        if k not in cache:
            system,reduced=plate_data(p,g,p['pilot']['fineSpacing'],16)
            # Keep only one plate in memory; dimensions are ordered by top then back/depth.
            cache={k:(system,reduced)}
        system,reduced=cache[k];body=create_body(p,g,system,reduced)
        save(out/f"geometry-{g['id']:03d}-body.json",body_payload(body));models.append(body)
        print('Compiled geometry',g['id'],flush=True)
    return models


def score(p,stems,models,role,schema):
    service=get_injector(DimensionsConfig()).inject(LandscapeSpectra);energy=service.energy
    notes=[n for n in p['track']['notes'] if n['index'] in p['roles'][role]];count=2+len(models)*20;nb=len(schema.bin_edges)-1
    result=dict(loss=np.zeros(count),shape=np.zeros(count),power_ratio=np.zeros(count),bands=np.zeros((count,nb)),missing=np.zeros((count,nb)),excess=np.zeros((count,nb)),notes=np.zeros((count,len(notes))),wavePeak=np.zeros(count))
    targets=[energy.analyze_samples(stems['reference'][n['start_frame']:n['start_frame']+n['duration_frames']],sample_rate=RATE).mean_power_spectrum for n in notes]
    def measure(ids,basis,cs):
        result['wavePeak'][ids]=[np.max(abs(c@basis)) for c in cs]
        for j,(n,target) in enumerate(zip(notes,targets)):
            sl=slice(n['start_frame'],n['start_frame']+n['duration_frames']);gram=service.prepare(basis[:,sl]);scores=service.scores(gram,cs,target,schema.weights())
            for name,v in scores.items():result[name][ids]+=v/len(notes)
            result['notes'][ids,j]=scores['loss']
    measure([0,1],np.array([stems['direct'],stems['legacy'],np.zeros(len(stems['direct']))]),np.array([[1,1,0],[1,0,0]]))
    assembler=BodyAssembler(AssemblyOptions());cs=np.array([[1,l,g] for l,g in MIXES])
    for i,body in enumerate(models):
        for d,y in enumerate(body.render_many(stems['direct'],p['receivers'])):
            physical=assembler.low(y*p['pressureScale'],'aligned-fir')
            measure(list(range(2+i*20+d*4,2+i*20+d*4+4)),np.array([stems['direct'],stems['legacy'],physical]),cs)
        print('Scored',role,i,flush=True)
    return result


def fit(out):
    p=prior.protocol(out)
    if not read(out/'pilot.json')['passed']:raise ValueError('Pilot required')
    coupling.verify(out,'pilot-complete.json')
    if (out/'fit-started.json').exists():raise ValueError('Preserve fit attempt')
    save(out/'fit-started.json',dict(pilotHash=digest(out/'pilot.json')))
    models=mechanics(out,p);stems=coupling.context(p);schema=ReferenceBandSchema.parse(read(Path(p['parent'])/'schema.json'))
    results=score(p,stems,models,'fit',schema);np.savez_compressed(out/'training.npz',**results)
    losses=[]
    for i in range(len(models)):
        for m in range(4):
            ids=[2+i*20+d*4+m for d in range(1,5)]
            losses.append(dict(geometry=i,mix=m,loss=float(results['loss'][ids].mean()),worst=float(results['loss'][ids].max()),peak=float(results['wavePeak'][ids].max())))
    # All directions must be bounded. No favorable microphone selection.
    allowed=sorted([r for r in losses if r['peak']<=1],key=lambda r:(r['loss'],r['geometry'],r['mix']));best=None;gates={};attempts=[]
    for r in allowed:
        peaks=[transfer_peak(p,models[r['geometry']],r['mix'],receiver) for receiver in p['receivers'][1:]]
        if max(peaks)>8:attempts.append(dict(candidate=r,peaks=peaks,accepted=False));continue
        gid=r['geometry']
        if gid not in gates:
            if len(gates)>=3:break
            gates[gid]=finalist_gate(p,p['geometries'][gid])
        okay=gates[gid]['passed'];attempts.append(dict(candidate=r,peaks=peaks,accepted=okay))
        if okay:best=r;break
    control=int(np.argmin(results['loss'][:2]));selected=dict(control=control) if best is None or results['loss'][control]<=best['loss'] else best
    save(out/'frozen.json',dict(selected=selected,bestGeometry=best,scenarioScores=losses,mechanicalGates=gates,selectionAttempts=attempts,policy=p['selection']))
    save(out/'fit-complete.json',{f.name:digest(f) for f in out.iterdir() if f.name.startswith('geometry-') or f.name in ('training.npz','frozen.json')})
    print('Frozen geometry',best,'selected',selected,flush=True)


def evaluate(out):
    p=prior.protocol(out);coupling.verify(out,'fit-complete.json')
    if (out/'evaluation-started.json').exists():raise ValueError('Preserve evaluation attempt')
    save(out/'evaluation-started.json',dict(fitHash=digest(out/'fit-complete.json')))
    models=load_models(out);stems=coupling.context(p);schema=ReferenceBandSchema.parse(read(Path(p['parent'])/'schema.json'))
    results=score(p,stems,models,'validation',schema);np.savez_compressed(out/'development.npz',**results)
    training=np.load(out/'training.npz');frozen=read(out/'frozen.json');rows=[]
    for row in frozen['scenarioScores']:
        i=row['geometry'];m=row['mix'];ids=[2+i*20+d*4+m for d in range(1,5)]
        rows.append(dict(**p['geometries'][i],mix=m,legacy=MIXES[m][0],gain=MIXES[m][1],trainError=100*np.sqrt(row['loss']),developmentError=float(100*np.sqrt(results['loss'][ids].mean())),worstDirection=float(100*np.sqrt(results['loss'][ids].max())),directionSpread=float(np.ptp(100*np.sqrt(results['loss'][ids]))),compactTrain=float(100*np.sqrt(training['loss'][2+i*20+m])),compactDevelopment=float(100*np.sqrt(results['loss'][2+i*20+m]))))
    with (out/'matrix.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    best=frozen['bestGeometry'];chosen=None if best is None else next(r for r in rows if r['id']==best['geometry'] and r['mix']==best['mix'])
    near=[] if best is None else [r for r in rows if (r['trainError']/100)**2<=best['loss']*1.05]
    report=dict(baselineTrain=float(100*np.sqrt(training['loss'][0])),baselineDevelopment=float(100*np.sqrt(results['loss'][0])),bestGeometry=chosen,nearOptimalWithin5PercentSquaredLoss=len(near),nearOptimal=near,
        scope='Fixed four-receiver scenario mean, one exposed recording. Museum anchors are incomplete dimensional context, not known points on a quality surface.',limits=p['limits'])
    save(out/'report.json',report);save(out/'evaluated-complete.json',{n:digest(out/n) for n in ('development.npz','report.json','matrix.csv')})


def report(out):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    p=prior.protocol(out,False);pilot_result=read(out/'pilot.json')
    catalog=p['catalog'];records=catalog['records'];fig,axes=plt.subplots(1,2,figsize=(12,5))
    for record in records:
        axes[0].scatter(record['bodyLength'],record['lowerBout']);axes[0].annotate(record['id'],(record['bodyLength'],record['lowerBout']),fontsize=7,xytext=(3,3),textcoords='offset points')
        if record['ribHeightRange']:
            a,b=record['ribHeightRange'];axes[1].plot([record['bodyLength']]*2,[a,b],'-o',label=record['id'])
    axes[0].set(xlabel='Reported body length (mm; conventions differ)',ylabel='Reported lower-bout width (mm)',title='Documented dimensional anchors')
    axes[1].set(xlabel='Reported body length (mm)',ylabel='Reported rib-height range (mm)',title='Only reported rib measurements');axes[1].legend(fontsize=8)
    fig.suptitle('Reference context—not sound-quality labels or complete model geometries');fig.tight_layout();fig.savefig(out/'dimension-anchors.png',dpi=150);plt.close(fig)
    if (out/'report.json').exists():
        data=read(out/'report.json');rows=list(csv.DictReader((out/'matrix.csv').open()));fig,axes=plt.subplots(1,3,figsize=(14,4))
        for ax,key in zip(axes,['length','width','top']):
            for mix in range(4):
                profile=[]
                for value in p['axes'][key]:
                    r=min((r for r in rows if int(r['mix'])==mix and float(r[key])==value),key=lambda r:float(r['trainError']))
                    profile.append(float(r['trainError']))
                ax.plot(np.array(p['axes'][key])*1000,profile,'o-',label=str(MIXES[mix]))
            ax.set(xlabel=key+' (mm)',ylabel='Training error (%)');ax.grid(alpha=.2)
        axes[-1].legend(title='(legacy,physical gain)',fontsize=8);fig.suptitle('Profiled minima: other dimensions vary; fixed four-receiver scenario mean');fig.tight_layout();fig.savefig(out/'dimension-profiles.png',dpi=150);plt.close(fig)
    html='<!doctype html><meta charset="utf-8"><title>Luthier dimensions</title><style>body{font:16px system-ui;max-width:1100px;margin:30px auto}img{width:100%}pre{white-space:pre-wrap}</style><h1>Luthier: dimensions and spatial radiation</h1><img src="dimension-anchors.png"><p>Published lengths include unspecified and over-arch conventions. Lower-bout width is not equivalent rectangular width. Missing measurements remain unknown. Price is not an acoustic score.</p>'
    if (out/'report.json').exists():html+='<img src="dimension-profiles.png"><p><a href="matrix.csv">Geometry matrix</a> · <a href="report.json">Results and near-optimal region</a></p>'
    html+='<p><a href="pilot.json">Numerical pilot gates</a> · <a href="protocol.json">Protocol, sources, bounds and limitations</a></p><p>Flat rectangular top, one back sine mode and free-space point-volume quadrature. No acoustic boundary solve or claim of an optimal real violin. Previously examined recording; no promotion.</p>'
    (out/'dimensions-report.html').write_text(html)


def deliver(out):
    import soundfile as sf
    from submediant.bowed_contact import parse_contact_candidate
    from submediant.bowed_physics import definition
    from submediant.instrument_description import canonical_json
    from submediant.bowed_performance import BowTechnique,BowedPerformer,BowedInterpretationOptions
    from submediant.phrase_directions import PerformanceMode,BeatClock
    from submediant.bowed_dsp import BowedInstrumentFactory
    from submediant.luthier_geometry_body import GeometryBodyOptions
    from submediant.luthier_body_response import BodyResponseOptions
    p=prior.protocol(out);coupling.verify(out,'fit-complete.json');coupling.verify(out,'evaluated-complete.json')
    if (out/'delivery-started.json').exists():raise ValueError('Preserve delivery attempt')
    save(out/'delivery-started.json',dict(evaluationHash=digest(out/'evaluated-complete.json')))
    frozen=read(out/'frozen.json');best=frozen['bestGeometry'];stems=coupling.context(p);models=load_models(out);assembler=BodyAssembler(AssemblyOptions())
    waves=dict(reference=stems['reference'],baseline=stems['base']);proofs={};details={}
    bands=get_injector(DimensionsConfig()).inject(ReferenceBandAnalyzer);schema=ReferenceBandSchema.parse(read(Path(p['parent'])/'schema.json'))
    if best is not None:
        body=models[best['geometry']];l,g=MIXES[best['mix']]
        raw=body.render_many(stems['direct'],p['receivers'][1:])
        for j,y in enumerate(raw):
            name=('front','back','side','oblique')[j];wave=stems['direct']+l*stems['legacy']+g*p['pressureScale']*assembler.low(y,'aligned-fir')
            direct=body.direct_render(stems['direct'],p['receivers'][j+1]);error=float(abs(direct-y).max())
            if error>1e-8 or abs(wave).max()>1 or abs(wave[-240:]).max()>1e-8:raise ValueError('Spatial audition failed')
            waves[name]=wave;proofs[name]=dict(directFFTErrors=error,wavePeak=float(abs(wave).max()))
            details[name]={}
            for role,file in [('fit','training.npz'),('validation','development.npz')]:
                cached=np.load(out/file);rows=[];index=2+best['geometry']*20+(j+1)*4+best['mix']
                for n_index,n in enumerate(n for n in p['track']['notes'] if n['index'] in p['roles'][role]):
                    sl=slice(n['start_frame'],n['start_frame']+n['duration_frames'])
                    a=bands.energy.analyze_samples(stems['reference'][sl],sample_rate=RATE);b=bands.energy.analyze_samples(wave[sl],sample_rate=RATE)
                    record=bands.compare_analyses(a,b,schema);loss=sum(v['squaredDiscrepancy'] for v in record['bands'])/record['reference']['totalPower']
                    if abs(loss-cached['notes'][index,n_index])>1e-10:raise ValueError('Direct spectral score disagrees')
                    rows.append(dict(note=n['index'],percentile=record))
                details[name][role]=rows
        seed=parse_contact_candidate(canonical_json(read(Path(p['parent'])/'source-model.json')));d=definition(seed)
        authored=prior.texture.notes_for(p['track']);flat=tuple(replace(n,bends=(),bow=BowTechnique(string=n.bow.string)) for n in authored)
        resolved=BowedPerformer(BowedInterpretationOptions(performance_mode=PerformanceMode.NON_EXPRESSIVE)).resolve(d,flat,(),BeatClock(120))
        opts=GeometryBodyOptions(base=BodyResponseOptions.parse(p['base']));factory=get_injector(coupling.landscape.geo.config(opts)()).inject(BowedInstrumentFactory)
        a=factory.create(d).process(resolved,{},len(stems['reference'])).outputs;b=factory.create(d).process(resolved,{},len(stems['reference'])).outputs
        np.testing.assert_array_equal(a['out'],b['out']);gain=p['track']['fixed_model_gain'];drive=a['pitched']*d.level.as_dsp_float()*gain
        flatphysical=body.render_many(drive,[p['receivers'][1]])[0]
        waves['flat-front']=drive+l*(a['out']*gain-drive)+g*p['pressureScale']*assembler.low(flatphysical,'aligned-fir')
    clip=slice(p['track']['start_frame'],p['track']['start_frame']+6*RATE);headroom=min(1.,.95/max(abs(y[clip]).max() for y in waves.values()))
    for name,y in waves.items():sf.write(out/(name+'.wav'),y[clip]*headroom,RATE,subtype='FLOAT')
    order=[n for n in ('reference','baseline','front','side') if n in waves]
    sf.write(out/'comparison.wav',np.concatenate([np.r_[waves[n][clip]*headroom,np.zeros(RATE//2)] for n in order]),RATE,subtype='FLOAT')
    save(out/'listening.json',dict(order=order,commonGain=float(headroom),nativeRenders=2 if best is not None else 0,scope='Common-gain best geometry at specified directions; not independently selected receiver or promoted instrument.'))
    save(out/'render-proofs.json',proofs);save(out/'selected-details.json',details);report(out)
    prior.protocol(out);save(out/'complete.json',{f.name:digest(f) for f in out.iterdir() if f.is_file() and f.name!='complete.json'});prior.audit(out)


def main(arguments=None):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='action',required=True)
    reg=sub.add_parser('register');reg.add_argument('parent',type=Path);reg.add_argument('out',type=Path)
    for name in ('pilot','fit','evaluate','report','deliver','run','audit'):sub.add_parser(name).add_argument('out',type=Path)
    a=parser.parse_args(arguments)
    if a.action=='register':register(a.parent,a.out)
    elif a.action=='pilot':pilot(a.out)
    elif a.action=='fit':fit(a.out)
    elif a.action=='evaluate':evaluate(a.out)
    elif a.action=='report':report(a.out)
    elif a.action=='deliver':deliver(a.out)
    elif a.action=='audit':prior.audit(a.out)
    else:
        pilot(a.out);fit(a.out);evaluate(a.out);deliver(a.out)


if __name__=='__main__':main()
