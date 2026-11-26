"""Shared-model mesh, spectral-reduction and implemented multirate checks."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path
import multiprocessing
import resource
import time
import zipfile
from hashlib import sha256
import numpy as np
from scipy.interpolate import RegularGridInterpolator
from scipy.optimize import linear_sum_assignment
from pyiv import get_injector
from scripts import luthier_dimensions_study as dimensions
from scripts import luthier_source_inference_study as prior
from scripts.urmp_phrase_study import save,digest
from scripts.luthier_wideband_report import errors,INTERVALS
from submediant.luthier_numerical_refinement import NumericalRefinementConfig,NumericalRefinement
from submediant.luthier_wideband import WidebandMechanics,WidebandPlateSolver
from submediant.luthier_fholes import FHoleShape
from submediant.luthier_body_assembly import RadiationSnapshot
from submediant.luthier_cut_body import volume_load
from submediant.luthier_oversampled_body import OversampledBodyConfig,OversampledBodyOptions,OversampledBodyRenderer
from submediant.luthier_discretization import DiscretizationAnalyzer

ROOT=Path(__file__).resolve().parents[1]
read=dimensions.read
SPACINGS=(.0018,.00135,.001,.0008)
FIXED=np.array([210.,415.,735.,1035.,1515.,2055.,2735.,3275.,3515.])
HZ=np.unique(np.r_[np.arange(30.,901.,2.),np.arange(910.,3601.,10.),FIXED])
RECEIVERS=np.array(dimensions.RECEIVERS[1:])


def register(parent,out):
    if out.exists():raise ValueError('Preserve attempts; use a new directory')
    prior.verify(parent);p=read(parent/'protocol.json');broad=Path(p['parent']);prior.verify(broad)
    maximum=max((int(np.ceil(c['geometry']['length']/.0008))+1)*(int(np.ceil(c['geometry']['width']/.0008))+1)*3 for c in p['cases'])
    if maximum>300000:raise ValueError('Preflight DOF budget insufficient')
    pilot=read(parent/'resources.json')['pilotMaxRssBytes']
    workers=max(1,min(2,int(64*1024**3/(pilot*(.001/.0008)**3))))
    out.mkdir(parents=True);code=prior.archive(out)
    inputs=[parent/'complete.json',parent/'protocol.json',parent/'source.zip',Path(p['geometryProtocol']),broad/'complete.json',broad/'selected-bodies.json',broad/'frozen-cross.json']
    save(out/'protocol.json',dict(version='shared-model-numerical-fixes-v1',parent=str(parent.resolve()),broad=str(broad),
        inputs={str(f.resolve()):digest(f) for f in inputs},code=code,archiveHash=digest(out/'source.zip'),cases=p['cases'],geometryProtocol=p['geometryProtocol'],
        spacings=SPACINGS,tiers=[48,96,144],eigenvectors=160,clusterGap=.005,damping=[.01,.04,.15],directHz=FIXED.tolist(),
        frequencies=HZ.tolist(),division=16,workers=workers,maximumDofs=300000,preflightMaximumDofs=maximum,
        memoryBudgetBytes=64*1024**3,priorMeasuredPeakBytes=pilot,estimatedFineWorkerBytes=pilot*(.001/.0008)**3,
        rule='Identical algorithms and numerical inventory for every case. No source-name branch changes equations. Original case coefficients and a common damping-only sweep. No parameter fitting.',
        reduction='Generalized eigenvectors plus residualized exact three-port static span.48/96/144 requested modes; complete adjacent clusters with <0.5% gap within160computed modes. Native48/50state contracts unchanged.',
        mesh='All four spacings for all cases; finest144tier pressure compared at fixed damping. Transverse mode maps sampled on common51x31grid; pairwise MAC assignment and near-degenerate subspace singular values, not sorted-index identity.',
        direct='9fixed off-enrichment checkpoints at1.0and0.8mm for each original case; full unreduced equilibrium. Reduced tier comparisons on shared mixed-density grid; separate900/1800/3600intervals.5%reduction/direct and10%mesh gates, eachreceiver.',
        rates=[24000,48000,96000,192000],rateTest='Archived reduced bodies; actual finite-waveform impulse response versus all-image transfer and continuous target at181frequencies. Same complete multirate implementation for every case. Physical parameters fixed. Block257versus4096 at192k.',
        limits=['Numerical response errors are not recording-fit errors. No corpus fitting, audio-reference preparation or accepted instrument changes.',
            'Flat top, single back mode, post, cavity and free-field patch radiation remain the same approximations; no recovered specimen dimensions.',
            'Archived-body rate experiment and enriched-FE experiment are separate comparisons; do not combine percentages.',
            'Finite waveform resampling with chunked modal filtering is not a realtime streaming resampler. Cropped comparison output and full tail are distinct.']))
    save(out/'registered.json',dict(protocolHash=digest(out/'protocol.json')))
    print('Registered',maximum,'DOFs maximum;',workers,'workers',flush=True)


def protocol(out,live=True):
    p=read(out/'protocol.json')
    if digest(out/'protocol.json')!=read(out/'registered.json')['protocolHash']:raise ValueError('Protocol changed')
    if digest(out/'source.zip')!=p['archiveHash']:raise ValueError('Archive changed')
    for path,h in p['inputs'].items():
        if digest(Path(path))!=h:raise ValueError('Input changed:'+path)
    with zipfile.ZipFile(out/'source.zip') as archive:
        for name,h in p['code'].items():
            if sha256(archive.read(name)).hexdigest()!=h:raise ValueError('Archived source changed:'+name)
            if live and digest(ROOT/name)!=h:raise ValueError('Live code changed:'+name)
    return p


def case_options(old,gp,case):
    g=case['geometry'];v=case['body']
    plate=replace(old.plate,length_m=g['length'],width_m=g['width'],thickness_m=g['top'])
    options=replace(old.options,rib_depth_m=v['depth'],post_stiffness_n_m=v['post'],damping_ratio=v['damping'])
    conductance=1/(1/old.conductance+(g['top']-old.plate.thickness_m)/gp['area'])
    return plate,options,conductance


def mode_maps(system,vectors):
    nx,ny=system.material_mask.shape
    full=np.zeros((len(system.nodes)*3,32));full[system.free]=vectors[:,:32]
    transverse=full[::3].reshape(nx+1,ny+1,32)
    active=np.zeros(len(system.nodes)*3);active[system.free]=1
    active=active[::3].reshape(nx+1,ny+1)
    x=np.linspace(-system.options.length_m/2,system.options.length_m/2,nx+1)
    y=np.linspace(-system.options.width_m/2,system.options.width_m/2,ny+1)
    xx,yy=np.meshgrid(np.linspace(x[0],x[-1],51),np.linspace(y[0],y[-1],31),indexing='ij');points=np.column_stack((xx.ravel(),yy.ravel()))
    valid=RegularGridInterpolator((x,y),active)(points)>.999999
    maps=RegularGridInterpolator((x,y),transverse)(points);maps[~valid]=np.nan
    return maps


def group(task):
    out,names=task;out=Path(out);p=protocol(out);folder=out/('-'.join(names))
    if (folder/'complete.json').exists():prior.verify(folder);return
    folder.mkdir(exist_ok=False);save(folder/'started.json',dict(protocolHash=digest(out/'protocol.json')))
    start=time.monotonic();gp=read(Path(p['geometryProtocol']));old=RadiationSnapshot.from_evidence(gp['physical']['evidence'])
    injector=get_injector(NumericalRefinementConfig());service=injector.inject(NumericalRefinement);mechanics=injector.inject(WidebandMechanics)
    cases=[c for c in p['cases'] if c['name'] in names];arrays={};metadata=[]
    for mi,spacing in enumerate(SPACINGS):
        plate,_,_=case_options(old,gp,cases[0]);solver=WidebandPlateSolver(plate,mechanics.options)
        system=solver.assemble(FHoleShape(**gp['shape']),'f',spacing,gp['area'])
        print('Eigensolve',names,spacing,len(system.force),flush=True)
        reductions,values,vectors,proof=service.reductions(system)
        arrays[f'modes-{mi}']=np.sqrt(values)/(2*np.pi);arrays[f'maps-{mi}']=mode_maps(system,vectors)
        proof.update(spacing=spacing,actualSpacing=[system.hx,system.hy],dofs=len(system.force),
            removedAreaM2=float((~system.material_mask).sum()*system.hx*system.hy),materialAreaM2=float(system.material_mask.sum()*system.hx*system.hy))
        metadata.append(proof);patches=mechanics.patches(system,16)
        for case in cases:
            name=case['name'];_,options,conductance=case_options(old,gp,case)
            for damping in p['damping']:
                o=replace(options,damping_ratio=damping)
                arrays[f'{name}-{mi}-damping-{damping}']=service.response(reductions[144],patches,16,o,case['body']['back'],conductance,HZ,RECEIVERS)
            if mi>=2:
                for tier in (48,96,144):
                    arrays[f'{name}-{mi}-tier-{tier}']=service.response(reductions[tier],patches,16,options,case['body']['back'],conductance,HZ,RECEIVERS)
                reference=[];residuals=[]
                for hz in FIXED:
                    state=mechanics.direct(system,volume_load(system),plate,options,case['body']['back'],conductance,hz)
                    reference.append(mechanics.pressure(system,patches,16,plate,options.rib_depth_m,state,RECEIVERS,hz));residuals.append(state[-1])
                arrays[f'{name}-{mi}-direct']=np.array(reference).T;arrays[f'{name}-{mi}-residual']=np.array(residuals)
            print('Completed curves',name,spacing,'seconds',round(time.monotonic()-start),flush=True)
        np.savez_compressed(folder/f'mesh-{mi}.npz',**{k:v for k,v in arrays.items() if k.startswith(('modes-','maps-')) or f'-{mi}-' in k})
        del system,reductions,vectors,patches
    np.savez_compressed(folder/'responses.npz',**arrays)
    save(folder/'metadata.json',dict(meshes=metadata,seconds=time.monotonic()-start,maxRssBytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
    prior.finish(folder)


def rates(out):
    p=protocol(out);folder=out/'rates'
    if (folder/'complete.json').exists():prior.verify(folder);return
    folder.mkdir(exist_ok=False);save(folder/'started.json',dict(protocolHash=digest(out/'protocol.json')))
    broad=Path(p['broad']);bodies=read(broad/'selected-bodies.json');choices=read(broad/'frozen-cross.json')['selections']
    hz=np.linspace(30,3600,181);arrays={};results={};drive=np.zeros(24000);drive[1024]=1
    for name,arm in {'nominal':dict(body='baseline'),**choices}.items():
        body=dimensions.parse_body(bodies[arm['body']]);analyzer=get_injector(OversampledBodyConfig()).inject(DiscretizationAnalyzer)
        continuous=analyzer.responses(body,hz,RECEIVERS)[0]['continuous'];item={}
        for factor in (1,2,4,8):
            class Config(OversampledBodyConfig):
                def get_oversampled_body_options(self):return OversampledBodyOptions(factor=factor)
            service=get_injector(Config()).inject(OversampledBodyRenderer);actual=[];expected=[];blockerror=0.;tailpeak=0.
            for receiver in RECEIVERS:
                rendered=service.render(body,drive,receiver,4096,True)
                if factor==8:
                    other=service.render(body,drive,receiver,257,True);blockerror=max(blockerror,float(np.max(abs(rendered-other))))
                observed=np.exp(-2j*np.pi*hz[:,None]*(np.arange(len(rendered))-1024)/24000)@rendered
                actual.append(observed);expected.append(service.transfer(body,hz,receiver));tailpeak=max(tailpeak,float(np.max(abs(rendered[-256:]))))
            actual=np.array(actual);expected=np.array(expected)
            item[str(24000*factor)]=dict(implementation=errors(actual,expected),continuous=intervals(actual,continuous,hz),
                latencyFrames=service.latency_frames(),maximumBlockDifference=blockerror if factor==8 else None,maximumTail=tailpeak)
            arrays[f'{name}-{factor}']=actual
        results[name]=item;arrays[name+'-continuous']=continuous
        print('Rendered rate checks',name,flush=True)
    save(folder/'results.json',results);np.savez_compressed(folder/'responses.npz',hz=hz,**arrays);prior.finish(folder)


def intervals(a,b,hz):
    return {label:errors(a[:,((hz>=lo) if lo==30 else hz>lo)&(hz<=hi)],b[:,((hz>=lo) if lo==30 else hz>lo)&(hz<=hi)]) for label,lo,hi in INTERVALS}


def correspondence(a,b,fa,fb):
    valid=np.isfinite(a).all(axis=1)&np.isfinite(b).all(axis=1);a=a[valid];b=b[valid]
    a/=np.linalg.norm(a,axis=0);b/=np.linalg.norm(b,axis=0);mac=abs(a.T@b)**2
    rows,cols=linear_sum_assignment(-mac);groups=[];start=0
    for end in range(1,len(fa)+1):
        if end<len(fa) and np.sqrt((fa[end]/fa[end-1])**2)-1<.005:continue
        selected=cols[start:end];qa=np.linalg.qr(a[:,start:end])[0];qb=np.linalg.qr(b[:,selected])[0]
        groups.append(dict(indices=list(range(start,end)),matched=selected.tolist(),minimumSubspaceCosine=float(np.linalg.svd(qa.T@qb,compute_uv=False).min())))
        start=end
    return dict(commonPoints=int(valid.sum()),assignments=[dict(mode=int(i),matched=int(j),mac=float(mac[i,j]),relativeFrequencyShift=float(fb[j]/fa[i]-1)) for i,j in zip(rows,cols)],clusters=groups)


def report(out):
    p=protocol(out);results={};meshes={};groups={}
    for c in p['cases']:groups.setdefault(tuple(c['geometry'].values()),[]).append(c['name'])
    for names in groups.values():
        folder=out/('-'.join(names));prior.verify(folder);meta=read(folder/'metadata.json');meshes['-'.join(names)]=meta
        with np.load(folder/'responses.npz') as a:
            meta['correspondence']=[correspondence(a[f'maps-{i}'],a[f'maps-{i+1}'],a[f'modes-{i}'][:32],a[f'modes-{i+1}'][:32]) for i in range(3)]
            for name in names:
                item=dict(mesh={},reduction={},direct={})
                for damping in p['damping']:
                    item['mesh'][str(damping)]=[intervals(a[f'{name}-{i}-damping-{damping}'],a[f'{name}-{i+1}-damping-{damping}'],HZ) for i in range(3)]
                for mi in (2,3):
                    item['reduction'][str(mi)]={f'{low}to{high}':intervals(a[f'{name}-{mi}-tier-{low}'],a[f'{name}-{mi}-tier-{high}'],HZ) for low,high in ((48,96),(96,144))}
                    item['direct'][str(mi)]={str(tier):intervals(a[f'{name}-{mi}-tier-{tier}'][:,np.isin(HZ,FIXED)],a[f'{name}-{mi}-direct'],FIXED) for tier in (48,96,144)}
                results[name]=item
    prior.verify(out/'rates');rate=read(out/'rates/results.json')
    save(out/'results.json',dict(mechanics=results,meshes=meshes,rates=rate))
    summary={name:dict(finestDirectWorstPercent={tier:100*max(row['relativeL2'] for band in item['direct']['3'][tier].values() for row in band) for tier in ('48','96','144')},
        finestMeshWorstPercent={d:100*max(row['relativeL2'] for band in comparisons[-1].values() for row in band) for d,comparisons in item['mesh'].items()},
        rateWorstPercent={r:100*max(row['relativeL2'] for band in q['continuous'].values() for row in band) for r,q in rate[name].items()}) for name,item in results.items()}
    save(out/'summary.json',summary)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(1,3,figsize=(15,4.5))
    for name,item in summary.items():
        axes[0].plot([48,96,144],list(item['finestDirectWorstPercent'].values()),marker='o',label=name)
        axes[1].plot([.01,.04,.15],list(item['finestMeshWorstPercent'].values()),marker='o',label=name)
        axes[2].plot([24,48,96,192],list(item['rateWorstPercent'].values()),marker='o',label=name)
    for ax,title,xlabel in zip(axes,['Fine reduction vs direct FE','1.0 to 0.8 mm mesh sensitivity','Implemented rate vs continuous'],['Requested plate modes','Rayleigh damping ratio','Internal rate (kHz)']):
        ax.set_title(title);ax.set_xlabel(xlabel);ax.set_ylabel('Worst interval/receiver error (%)');ax.set_yscale('log');ax.legend(fontsize=8)
    fig.tight_layout();fig.savefig(out/'numerical-fixes.png',dpi=150);plt.close(fig)
    (out/'report.html').write_text('<!doctype html><meta charset="utf-8"><title>Luthier shared-model numerical fixes</title><style>body{font:16px system-ui;max-width:1200px;margin:30px auto;padding:20px}img{width:100%}</style><h1>One model, different coefficients</h1><p>Same mesh, reduction, coupling, damping and multirate implementation for all four configurations. Numerical response errors, not recording-fit scores. Rate tests use archived reductions; mesh tests use enriched FE models. Do not add or subtract errors across these experiments.</p><img src="numerical-fixes.png"><p><a href="summary.json">Summary</a> · <a href="results.json">Full per-receiver results, mode correspondence and cut areas</a> · <a href="protocol.json">Frozen protocol and limitations</a></p><p>No accepted instrument or realtime VM changes. Unknown physical dimensions remain hypotheses.</p>')
    prior.finish(out);print('Completed',summary,flush=True)


def run(out):
    p=protocol(out);groups={}
    for c in p['cases']:groups.setdefault(tuple(c['geometry'].values()),[]).append(c['name'])
    with ProcessPoolExecutor(max_workers=p['workers'],mp_context=multiprocessing.get_context('spawn')) as pool:
        futures=[pool.submit(group,(str(out),names)) for names in groups.values()]
        rates(out)
        for future in futures:future.result()
    report(out)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    a=sub.add_parser('register');a.add_argument('parent',type=Path);a.add_argument('output',type=Path)
    for command in ('run','audit'):sub.add_parser(command).add_argument('output',type=Path)
    a=parser.parse_args(argv)
    if a.command=='register':register(a.parent,a.output)
    elif a.command=='run':run(a.output)
    else:protocol(a.output,False);prior.verify(a.output);print('Audit passed',a.output)

if __name__=='__main__':main()
