"""Fixed-model reduction, mesh, radiation and direct-FE wideband checks."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path
import multiprocessing
import resource
import time
import numpy as np
from pyiv import get_injector
from scripts import luthier_dimensions_study as dimensions
from scripts import luthier_source_inference_study as prior
from scripts.urmp_phrase_study import save,digest
from submediant.luthier_wideband import WidebandConfig,WidebandMechanics,WidebandPlateSolver,WidebandOptions
from submediant.luthier_cut_body import volume_load
from submediant.luthier_fholes import FHoleShape
from submediant.luthier_spatial_body import SpatialSnapshot,SpatialBodyCompiler,SpatialReducer
from submediant.luthier_body_assembly import RadiationSnapshot

read=dimensions.read
SPACINGS=(.0018,.00135,.001)
DIVISIONS=(4,8,12,16)
FREQUENCIES=np.arange(30.,3600.1,2.)

def register(parent,out):
    if out.exists():raise ValueError('Preserve experiments; choose a new directory')
    prior.verify(parent)
    p=read(parent/'protocol.json');winners=read(parent/'frozen-cross.json')['selections']
    original=read(Path(p['bodies'])/'protocol.json');geometry=Path(original['geometry'])/'protocol.json'
    cases=[dict(name='nominal',geometry=dict(length=.355,width=.16,top=.0028),body=dict(back=.0035,depth=.03,post=60000.,damping=.04))]
    for name,winner in winners.items():
        if winner['body']=='baseline':continue
        gi,vi=map(int,winner['body'].split('-'));cases.append(dict(name=name,geometry=p['geometries'][gi],body=p['bodyVariants'][vi]))
    out.mkdir(parents=True);code=prior.archive(out)
    save(out/'protocol.json',dict(version='wideband-fixed-mechanics-v1',parent=str(parent.resolve()),
        inputs={str(f.resolve()):digest(f) for f in (parent/'complete.json',parent/'protocol.json',parent/'frozen-cross.json',geometry)},
        geometryProtocol=str(geometry.resolve()),cases=cases,code=code,archiveHash=digest(out/'source.zip'),
        spacings=SPACINGS,divisions=DIVISIONS,bands=[900,1800,3600],
        reduction='Static16 versus nested damped complex-shift real bases:static3port span plus real/imaginary snapshots at4/7shifts, at most27/45states. Project original mass/stiffness. Reference damping.04 at200/900Hz for constructing all bases; candidate damping unchanged.',
        shiftsHz=[600,1200,2400,3600,900,1800,3000],
        directFixedHz=[210,415,735,1035,1515,2055,2735,3275,3515],
        directAdaptive='Two strongest finest-reduction16patch mean-receiver pressure peaks, one in900..1800 and one in1800..3600; eachcenter and±1%, clipped30..3600. No reference audio used. Fixed off-shift checks reported separately.',
        objective='No fitting, no winner reselection. Compare complex retarded pressure atfourfixedobservers; eachband andobserverrelativeL2. Mesh<=10%,reduction/patch/direct<=5%. All failures retained. Regional totals alone are not spatial convergence evidence.',
        digital='Direct prewarped FE usesomega=48000*tan(pi*f/24000), complete Rayleigh coupledstiffness and same129tap propagationFIR. Unwarped continuum repeatsFE atomega=2pi*f withanalytic free-space propagation; report separately.',
        budget=dict(maximumDofs=300000,meshGroups=3,maximumMeshes=9,maximumReductionFactorizations=81,maximumDirectFactorizations=120,directRightHandSidesPerFactorization=3,maximumWorkers=2,memoryBudgetBytes=64*1024**3),
        limits=['Frozen experimental parameters, not recovered dimensions. No audio refit or accepted instrument change.',
            'Convergence supports this flat-plate/single-back-mode/freefield approximation only. Arching, bridge dynamics, scattering and acoustic loading remain omitted.',
            'Direct checks are finite checkpoints and neighborhoods; not a proof across all frequencies. Digital prewarping is implementation verification, not physical frequency equivalence.']))
    save(out/'registered.json',dict(protocolHash=digest(out/'protocol.json')))
    print('Registered fixed cases', [c['name'] for c in cases],flush=True)

def protocol(out):
    p=read(out/'protocol.json')
    if digest(out/'protocol.json')!=read(out/'registered.json')['protocolHash']:raise ValueError('Protocol changed')
    for path,h in p['inputs'].items():
        if digest(Path(path))!=h:raise ValueError('Parent changed')
    root=Path(__file__).resolve().parents[1]
    for name,h in p['code'].items():
        if digest(root/name)!=h:raise ValueError('Code changed:'+name)
    return p

def compile_body(gp,case,system,reduced,patches,divisions):
    old=RadiationSnapshot.from_evidence(gp['physical']['evidence']);g=case['geometry'];v=case['body']
    conductance=1/(1/old.conductance+(g['top']-old.plate.thickness_m)/gp['area'])
    options=replace(old.options,rib_depth_m=v['depth'],post_stiffness_n_m=v['post'],damping_ratio=v['damping'])
    snap=SpatialSnapshot(system.options,options,conductance,tuple(map(tuple,reduced.stiffness)),tuple(map(tuple,reduced.projected_ports)))
    matrix,xy=patches
    body=get_injector(dimensions.DimensionsConfig(v['back'])).inject(SpatialBodyCompiler).compile(snap,matrix@reduced.basis,xy,divisions)
    return body,options,conductance

def transfer(body,hz):return np.array([body.transfer(hz,r) for r in dimensions.RECEIVERS[1:]])

def group_task(task):
    out,names=task;out=Path(out);p=protocol(out);cases=[c for c in p['cases'] if c['name'] in names]
    folder=out/('-'.join(names));folder.mkdir(exist_ok=True)
    if (folder/'complete.json').exists():prior.verify(folder);return names
    if (folder/'started.json').exists():raise ValueError('Preserve interrupted unsealed numerical group')
    save(folder/'started.json',dict(protocolHash=digest(out/'protocol.json')))
    start=time.monotonic();gp=read(Path(p['geometryProtocol']));old=RadiationSnapshot.from_evidence(gp['physical']['evidence'])
    service=get_injector(WidebandConfig()).inject(WidebandMechanics);g=cases[0]['geometry'];arrays={};metadata=[]
    for mi,spacing in enumerate(SPACINGS):
        plate=replace(old.plate,length_m=g['length'],width_m=g['width'],thickness_m=g['top'])
        system=WidebandPlateSolver(plate,service.options).assemble(FHoleShape(**gp['shape']),'f',spacing,gp['area'])
        reductions=service.reductions(system)
        reductions['static16']=get_injector(dimensions.DimensionsConfig()).inject(SpatialReducer).reduce(system,16)
        metadata.append(dict(spacing=spacing,actualSpacing=[system.hx,system.hy],dofs=len(system.force),ranks={k:r.basis.shape[1] for k,r in reductions.items()}))
        patches={d:service.patches(system,d) for d in DIVISIONS}
        for case in cases:
            print('Mechanics',case['name'],'spacing',spacing,'dofs',len(system.force),flush=True)
            for label,reduced in reductions.items():
                for d in DIVISIONS:
                    body,options,conductance=compile_body(gp,case,system,reduced,patches[d],d)
                    arrays[f"{case['name']}-{mi}-{label}-{d}"]=transfer(body,FREQUENCIES)
            if mi==2:
                body,options,conductance=compile_body(gp,case,system,reductions['targeted7'],patches[16],16)
                curve=arrays[f"{case['name']}-{mi}-targeted7-16"];amplitude=np.mean(abs(curve)**2,axis=0)
                frequencies=list(map(float,p['directFixedHz']))
                for lo,hi in ((900,1800),(1800,3600)):
                    ids=np.flatnonzero((FREQUENCIES>=lo)&(FREQUENCIES<=hi));center=FREQUENCIES[ids[np.argmax(amplitude[ids])]]
                    frequencies.extend(float(np.clip(center*factor,30,3600)) for factor in (.99,1.,1.01))
                frequencies=np.array(sorted(set(frequencies)));direct=[];continuous=[];residual=[];volume=volume_load(system)
                for hz in frequencies:
                    state=service.direct(system,volume,plate,options,case['body']['back'],conductance,hz)
                    direct.append(service.pressure(system,patches[16],16,plate,options.rib_depth_m,state,np.array(dimensions.RECEIVERS[1:]),hz));residual.append(state[-1])
                    state=service.direct(system,volume,plate,options,case['body']['back'],conductance,hz,False)
                    continuous.append(service.pressure(system,patches[16],16,plate,options.rib_depth_m,state,np.array(dimensions.RECEIVERS[1:]),hz,False));residual.append(state[-1])
                prefix=case['name']
                arrays[prefix+'-checkHz']=frequencies;arrays[prefix+'-direct']=np.array(direct).T
                arrays[prefix+'-continuous']=np.array(continuous).T;arrays[prefix+'-residuals']=np.array(residual)
                arrays[prefix+'-reducedCheck']=transfer(body,frequencies)
                print('Direct checks',case['name'],'complete',flush=True)
        del system,reductions,patches
    np.savez_compressed(folder/'responses.npz',**arrays)
    save(folder/'metadata.json',dict(meshes=metadata,seconds=time.monotonic()-start,maxRssBytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
    prior.finish(folder);return names

def run(out):
    p=protocol(out);groups={}
    for case in p['cases']:groups.setdefault(tuple(case['geometry'].values()),[]).append(case['name'])
    groups=list(groups.values());group_task((str(out),groups[0]))
    rss=read(out/('-'.join(groups[0]))/'metadata.json')['maxRssBytes']
    workers=max(1,min(2,int(p['budget']['memoryBudgetBytes']/max(rss,1))))
    save(out/'resources.json',dict(pilotMaxRssBytes=rss,workers=workers))
    with ProcessPoolExecutor(max_workers=workers,mp_context=multiprocessing.get_context('spawn')) as pool:
        for names in pool.map(group_task,[(str(out),g) for g in groups[1:]]):print('Completed',names,flush=True)
    report(out)

def relative(a,b):return [float(np.linalg.norm(x-y)/max(np.linalg.norm(y),1e-20)) for x,y in zip(a,b)]

def report(out):
    p=protocol(out);results={}
    for folder in sorted(out.iterdir()):
        if not folder.is_dir():continue
        prior.verify(folder)
        with np.load(folder/'responses.npz') as arrays:
            for case in p['cases']:
                name=case['name']
                if name+'-checkHz' not in arrays:continue
                cases={};check=arrays[name+'-checkHz'];fixed=np.isin(check,p['directFixedHz'])
                for band in p['bands']:
                    mask=FREQUENCIES<=band;points=check<=band
                    curves=lambda mi,r,d:arrays[f'{name}-{mi}-{r}-{d}'][:,mask]
                    cases[str(band)]=dict(
                        staticToTargeted=relative(curves(2,'static16',16),curves(2,'targeted7',16)),
                        targetedReduction=relative(curves(2,'targeted4',16),curves(2,'targeted7',16)),
                        meshCoarse=relative(curves(0,'targeted7',16),curves(1,'targeted7',16)),
                        meshFine=relative(curves(1,'targeted7',16),curves(2,'targeted7',16)),
                        patch4to8=relative(curves(2,'targeted7',4),curves(2,'targeted7',8)),
                        patch8to12=relative(curves(2,'targeted7',8),curves(2,'targeted7',12)),
                        patch12to16=relative(curves(2,'targeted7',12),curves(2,'targeted7',16)),
                        directFixed=relative(arrays[name+'-reducedCheck'][:,points&fixed],arrays[name+'-direct'][:,points&fixed]),
                        directAll=relative(arrays[name+'-reducedCheck'][:,points],arrays[name+'-direct'][:,points]),
                        discretization=relative(arrays[name+'-direct'][:,points],arrays[name+'-continuous'][:,points]))
                results[name]=dict(bands=cases,directHz=check.tolist(),maxEquilibriumResidual=float(arrays[name+'-residuals'].max()))
    save(out/'results.json',results)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(2,2,figsize=(12,8))
    for ax,(name,item) in zip(axes.flat,results.items()):
        for key in ('targetedReduction','meshFine','patch12to16','directAll','discretization'):
            ax.plot(p['bands'],[100*max(item['bands'][str(b)][key]) for b in p['bands']],marker='o',label=key)
        ax.axhline(5,color='gray',linestyle='--');ax.set_title(name);ax.set_xlabel('Upper frequency (Hz)');ax.set_ylabel('Worst-observer relative error (%)');ax.legend(fontsize=8)
    fig.tight_layout();fig.savefig(out/'wideband-checks.png',dpi=150);plt.close(fig)
    prior.finish(out);print('Results',results,flush=True)

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    r=sub.add_parser('register');r.add_argument('parent',type=Path);r.add_argument('out',type=Path)
    for name in ('run','audit'):sub.add_parser(name).add_argument('out',type=Path)
    a=parser.parse_args(argv)
    if a.command=='register':register(a.parent,a.out)
    elif a.command=='run':run(a.out)
    else:protocol(a.out);prior.verify(a.out);print('Audit passed',a.out)

if __name__=='__main__':main()
