"""Frozen-boundary convergence, resonance attribution and enriched-bank rendering."""
import argparse,json,multiprocessing,resource,time,subprocess
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict,replace
from pathlib import Path
import numpy as np
from pyiv import get_injector
from scripts import luthier_source_inference_study as prior
from scripts import luthier_dimensions_study as dimensions
from scripts.luthier_numerical_fixes_study import protocol as previous_protocol,case_options,intervals
from scripts.luthier_wideband_report import errors
from scripts.urmp_phrase_study import save,digest
from submediant.luthier_fixed_boundary import FixedBoundaryConfig,FixedBoundaryOptions,FixedCutBoundary,FixedBoundaryPlateSolver,FixedBoundaryGeometry,EnrichedBodyCompiler,EnrichedModalBank
from submediant.luthier_fholes import FHoleShape
from submediant.luthier_cut_body import volume_load
from submediant.luthier_numerical_refinement import NumericalRefinement
from submediant.luthier_wideband import WidebandMechanics
from submediant.luthier_spatial_body import SpatialOptions
from submediant.luthier_body_assembly import RadiationSnapshot
from submediant.luthier_oversampled_body import OversampledBodyRenderer
from submediant.luthier_resonance_attribution import ResonanceAttributor

read=dimensions.read
ROOT=Path(__file__).resolve().parents[1]
HZ=np.arange(30.,3600.1,.5)
RECEIVERS=np.array(dimensions.RECEIVERS[1:])
FIELDS=('filters','observations','positions','compact','squared_frequency','damping','force')


def save_bank(path,bank):
    np.savez_compressed(path.with_suffix('.npz'),**{k:getattr(bank,k) for k in FIELDS})
    save(path.with_suffix('.json'),dict(options=asdict(bank.options),case_identity=bank.case_identity,sample_rate=bank.sample_rate))


def load_bank(path):
    meta=read(path.with_suffix('.json'));meta['options']=SpatialOptions(**meta['options'])
    with np.load(path.with_suffix('.npz')) as a:return EnrichedModalBank(**{k:a[k] for k in FIELDS},**meta)


def register(parent,out):
    if out.exists():raise ValueError('Preserve studies; select a new output')
    p=previous_protocol(parent,False);prior.verify(parent);groups={}
    for case in p['cases']:groups.setdefault(tuple(case['geometry'].values()),[]).append(case['name'])
    tasks=[];maximum=0
    for names in groups.values():
        g=next(c['geometry'] for c in p['cases'] if c['name']==names[0]);nx=int(np.ceil(g['length']/.0018));ny=int(np.ceil(g['width']/.0018))
        maximum=max(maximum,3*(nx*3+1)*(ny*3+1))
        for kind,factor in (('fixed',1),('fixed',2),('fixed',3),('recut',2)):
            tasks.append(dict(name='-'.join(names)+f'-{kind}-{factor}',cases=names,kind=kind,factor=factor))
    if maximum>500000:raise ValueError('Nested mesh budget exceeded')
    memory=int(subprocess.check_output(['sysctl','-n','hw.memsize'],text=True).strip())
    out.mkdir(parents=True);code=prior.archive(out)
    save(out/'protocol.json',dict(version='fixed-raster-enriched-render-v1',parent=str(parent.resolve()),
        inputs={str(x.resolve()):digest(x) for x in (parent/'complete.json',parent/'protocol.json',parent/'source.zip',Path(p['geometryProtocol']))},
        code=code,archiveHash=digest(out/'source.zip'),cases=p['cases'],geometryProtocol=p['geometryProtocol'],tasks=tasks,
        baseSpacing=.0018,factors=[1,2,3],preflightMaximumDofs=maximum,maximumDofs=500000,memoryBudgetBytes=min(int(memory*.75),96*1024**3),physicalMemoryBytes=memory,
        pilot='nominal-fixed-3',maximumWorkers=3,workerHeadroom=1.4,
        geometry='Freeze coarse1.8mm material raster and subdivide rectangles. Same represented boundary, connectivity, area, load moments and fixed16x16radiationpatchpoints. Recut2 reevaluatesauthoredcontour onIDENTICALfactor2grid; samepatchpartition andobservationpositions.',
        mechanics='Same eigen-plus-static144tier,96tiercheck, Rayleighpost/back/cavity equations forallsources. Originalcoefficient configurations pluscommon.01damping counterfactual; nofitting.',
        frequencyGrid='30..3600Hz every0.5Hz; equalweightsperreceiver/frequency; disjoint900/1800/3600intervals.',
        direct='Finestfixedmesh:210,735,1515,2735Hz plusstrongestmeanreceiverpressurepoint in30..900 and900..1800. FullFE andprojectedmechanicaloracle.5%reduction/direct,10%mesh eachinterval/receiver.',
        renderer='Enriched144tier actualcoefficients finestfixedmesh;192kfinite-waveformimpulse; fullimage/aliastransfer,continuousphysicalcoefficients,block257vs4096,ringdown, explicit192baserateframelatency.181frequencies30..3600.',
        resonance='Comparefixed2->fixed3 andfixed2->recut2, originalandlowdamping. Plate/backfieldMAC excludes concentratedaperture entries;frequencyratio<=1.1,MAC>=.8;merge.5%clusters;qualifiedsingletons onlypoles/residueswaps. PolepackageincludesRayleighdamping. Signedcoherentallocationincludingunmatchedsums1;ownnormsnonadditive;linewidthproxyc/(2pi).',
        limits=['Convergence of frozen raster, not authored-contour validation. Allmodelsstillflatplate/singlebackmode/freefield approximations.',
            'Numerical discrepancy, not recordingfit or identifiedinstrument dimensions; noaccepteddefinition changes.',
            'Mode matching is an observation-field diagnostic, not fullmechanicalmode identity. Ambiguous/unmatchedresidual remains explicit.',
            'Finite-waveform adapter, notstreaming VM integration. Nophysicalcoefficient retuning.']))
    save(out/'registered.json',dict(protocolHash=digest(out/'protocol.json')))
    print('Registered',len(tasks),'mesh tasks, maximumDOFs',maximum,flush=True)


def protocol(out,live=True):
    import zipfile
    from hashlib import sha256
    p=read(out/'protocol.json')
    if digest(out/'protocol.json')!=read(out/'registered.json')['protocolHash']:raise ValueError('Protocol changed')
    if digest(out/'source.zip')!=p['archiveHash']:raise ValueError('Archive changed')
    for path,h in p['inputs'].items():
        if digest(Path(path))!=h:raise ValueError('Input changed:'+path)
    with zipfile.ZipFile(out/'source.zip') as z:
        for name,h in p['code'].items():
            if sha256(z.read(name)).hexdigest()!=h:raise ValueError('Archived code changed')
            if live and digest(ROOT/name)!=h:raise ValueError('Live code changed:'+name)
    return p


def base_positions(boundary,divisions):
    nx,ny=boundary.holes.shape;ix,iy=np.where(~boundary.holes);ids=(ix*divisions//nx)*divisions+iy*divisions//ny
    counts=np.bincount(ids,minlength=divisions**2)
    return np.column_stack((np.bincount(ids,weights=(ix+.5)*boundary.length/nx-boundary.length/2,minlength=divisions**2)/counts,
        np.bincount(ids,weights=(iy+.5)*boundary.width/ny-boundary.width/2,minlength=divisions**2)/counts))


def bank_response(bank,hz=HZ):return np.array([bank.transfer(hz,r) for r in RECEIVERS])


def render_check(bank,renderer):
    hz=np.linspace(30.,3600.,181);drive=np.zeros(8192);drive[1024]=1;observed=[];predicted=[];continuous=[];block=0.;tail=0.
    for receiver in RECEIVERS:
        a=renderer.render(bank,drive,receiver,4096,True);b=renderer.render(bank,drive,receiver,257,True)
        block=max(block,float(np.max(abs(a-b))));tail=max(tail,float(np.max(abs(a[-256:]))))
        observed.append(np.exp(-2j*np.pi*hz[:,None]*(np.arange(len(a))-1024)/24000)@a)
        predicted.append(renderer.transfer(bank,hz,receiver));continuous.append(bank.components(hz,receiver,True).sum(axis=0))
    observed=np.array(observed);predicted=np.array(predicted);continuous=np.array(continuous)
    return dict(implementation=errors(observed,predicted),continuous=intervals(observed,continuous,hz),blockDifference=block,tailPeak=tail,
        sampleRate=192000,bankIdentity=bank.case_identity),dict(hz=hz,observed=observed,predicted=predicted,continuous=continuous)


def mesh_task(args):
    out,task=args;out=Path(out);p=protocol(out);folder=out/task['name']
    if (folder/'complete.json').exists():prior.verify(folder);return read(folder/'metadata.json')
    folder.mkdir(exist_ok=False);save(folder/'started.json',dict(protocolHash=digest(out/'protocol.json')))
    start=time.monotonic();gp=read(Path(p['geometryProtocol']));old=RadiationSnapshot.from_evidence(gp['physical']['evidence'])
    cases=[c for c in p['cases'] if c['name'] in task['cases']];plate,_,_=case_options(old,gp,cases[0]);shape=FHoleShape(**gp['shape'])
    boundary=FixedCutBoundary.from_shape(plate,shape,p['baseSpacing'],gp['area']);factor=task['factor']
    injector=get_injector(FixedBoundaryConfig());geometry=injector.inject(FixedBoundaryGeometry);reducer=injector.inject(NumericalRefinement)
    mechanics=injector.inject(WidebandMechanics);compiler=injector.inject(EnrichedBodyCompiler);renderer=injector.inject(OversampledBodyRenderer)
    solver=FixedBoundaryPlateSolver(plate,boundary,factor,geometry.options)
    print('Assemble',task['name'],flush=True)
    system=solver.assemble_fixed(p['baseSpacing'],gp['area']) if task['kind']=='fixed' else solver.assemble(shape,'f',p['baseSpacing'],gp['area'])
    matrix,xy=geometry.patches(system,boundary,factor,16);points=base_positions(boundary,16)
    if task['kind']=='fixed':np.testing.assert_allclose(xy,points,atol=1e-13,rtol=0)
    patches=matrix,points
    coords=system.nodes[system.free//3];loads={}
    for name,load,cy in (('left',system.left,-plate.foot_spacing_m/2),('right',system.right,plate.foot_spacing_m/2)):
        np.testing.assert_allclose([load.sum(),*(load@coords)],[1.,0.,cy],atol=1e-12,rtol=0)
        loads[name]=[float(load.sum()),*(load@coords).tolist()]
    removed=float((~system.material_mask).sum()*system.hx*system.hy)
    if task['kind']=='fixed':np.testing.assert_allclose(removed,boundary.holes.sum()*boundary.length*boundary.width/boundary.holes.size,rtol=1e-14)
    print('Eigensolve',task['name'],len(system.force),flush=True)
    reductions,values,vectors,proof=reducer.reductions(system);del vectors
    arrays={};case_results={}
    for case in cases:
        name=case['name'];_,options,conductance=case_options(old,gp,case);back=case['body']['back']
        bank=compiler.compile(reductions[144],patches,16,options,back,conductance)
        small=compiler.compile(reductions[96],patches,16,options,back,conductance)
        low=compiler.compile(reductions[144],patches,16,replace(options,damping_ratio=.01),back,conductance)
        for label,value in (('actual',bank),('low',low)):save_bank(folder/f'{name}-{label}',value);arrays[name+'-'+label]=bank_response(value)
        arrays[name+'-96']=bank_response(small)
        item=dict(reduction=intervals(arrays[name+'-96'],arrays[name+'-actual'],HZ))
        if task['factor']==3 and task['kind']=='fixed':
            power=np.mean(abs(arrays[name+'-actual'])**2,axis=0);check=[210.,735.,1515.,2735.]
            for lo,hi in ((30,900),(900,1800)):
                ids=np.flatnonzero((HZ>=lo)&(HZ<=hi));check.append(float(HZ[ids[np.argmax(power[ids])]]))
            check=np.array(sorted(set(check)));direct=[];residual=[]
            for hz in check:
                print('Full FE',name,hz,flush=True)
                state=mechanics.direct(system,volume_load(system),plate,options,back,conductance,hz)
                direct.append(mechanics.pressure(system,patches,16,plate,options.rib_depth_m,state,RECEIVERS,hz));residual.append(state[-1])
            direct=np.array(direct).T;bankcheck=bank_response(bank,check)
            oracle=reducer.response(reductions[144],patches,16,options,back,conductance,check,RECEIVERS)
            item.update(direct=intervals(bankcheck,direct,check),bankOracle=errors(bankcheck,oracle),checkHz=check.tolist(),equilibriumResidual=max(residual))
            item['renderer'],render_arrays=render_check(bank,renderer)
            np.savez_compressed(folder/f'{name}-renderer.npz',**render_arrays)
        case_results[name]=item;print('Completed case',task['name'],name,round(time.monotonic()-start),flush=True)
    np.savez_compressed(folder/'responses.npz',hz=HZ,**arrays)
    save(folder/'results.json',case_results)
    metadata=dict(task=task,seconds=time.monotonic()-start,maxRssBytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        dofs=len(system.force),spacing=[system.hx,system.hy],removedAreaM2=removed,loadMoments=loads,reduction=proof,plateHz=(np.sqrt(values)/(2*np.pi)).tolist())
    save(folder/'metadata.json',metadata);prior.finish(folder);return metadata


def report(out):
    p=protocol(out);service=get_injector(FixedBoundaryConfig()).inject(ResonanceAttributor);results={};resonances={};summary={}
    for case in p['cases']:
        name=case['name'];tasks={f"{t['kind']}-{t['factor']}":t for t in p['tasks'] if name in t['cases']};folders={k:out/t['name'] for k,t in tasks.items()}
        for f in folders.values():prior.verify(f)
        data={k:np.load(f/'responses.npz') for k,f in folders.items()}
        item={};attribution={}
        for arm in ('actual','low'):
            item[arm]=dict(fixedSteps=[intervals(data[f'fixed-{i}'][name+'-'+arm],data[f'fixed-{i+1}'][name+'-'+arm],HZ) for i in (1,2)],
                boundaryEffect=intervals(data['fixed-2'][name+'-'+arm],data['recut-2'][name+'-'+arm],HZ))
            old=load_bank(folders['fixed-2']/f'{name}-{arm}')
            attribution[arm]={}
            for label in ('fixed-3','recut-2'):
                bank=load_bank(folders[label]/f'{name}-{arm}')
                attribution[arm][label]=service.compare(old,bank,HZ[HZ<=900],RECEIVERS)
        fine=read(folders['fixed-3']/'results.json')[name];item['fineChecks']=fine
        results[name]=item;resonances[name]=attribution
        worst=lambda bands:100*max(row['relativeL2'] for values in bands.values() for row in values)
        summary[name]=dict(fixedMeshWorstPercent=worst(item['actual']['fixedSteps'][-1]),lowDampingFixedMeshWorstPercent=worst(item['low']['fixedSteps'][-1]),
            sameGridBoundaryWorstPercent=worst(item['actual']['boundaryEffect']),lowDampingBoundaryWorstPercent=worst(item['low']['boundaryEffect']),
            enrichedDirectWorstPercent=worst(fine['direct']),rendererContinuousWorstPercent=worst(fine['renderer']['continuous']),
            rendererImplementationWorst=max(x['relativeL2'] for x in fine['renderer']['implementation']),rendererBlockDifference=fine['renderer']['blockDifference'])
        for z in data.values():z.close()
    save(out/'results.json',results);save(out/'resonances.json',resonances);save(out/'summary.json',summary)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    names=list(summary);x=np.arange(len(names));fig,axes=plt.subplots(1,2,figsize=(12,5))
    axes[0].bar(x-.2,[summary[n]['fixedMeshWorstPercent'] for n in names],.4,label='Fixed boundary, 2×→3× mesh')
    axes[0].bar(x+.2,[summary[n]['sameGridBoundaryWorstPercent'] for n in names],.4,label='Same 2× mesh, redrawn boundary')
    axes[1].bar(x-.2,[summary[n]['enrichedDirectWorstPercent'] for n in names],.4,label='Enriched bank vs full FE')
    axes[1].bar(x+.2,[summary[n]['rendererContinuousWorstPercent'] for n in names],.4,label='192 kHz render vs continuous bank')
    for ax in axes:
        ax.set_xticks(x,names);ax.set_ylabel('Worst interval/receiver error (%)');ax.set_yscale('log');ax.legend(fontsize=8)
    fig.tight_layout();fig.savefig(out/'fixed-boundary.png',dpi=150);plt.close(fig)
    maximum=max(v['fixedMeshWorstPercent'] for v in summary.values());render=max(v['rendererContinuousWorstPercent'] for v in summary.values())
    (out/'report.html').write_text(f'<!doctype html><meta charset="utf-8"><title>Luthier fixed-boundary conclusions</title><style>body{{font:16px system-ui;max-width:1100px;margin:30px auto;padding:20px}}img{{width:100%}}</style><h1>Fixed-boundary and enriched-render conclusions</h1><p>Finest fixed-boundary mesh change: maximum {maximum:.3f}% across the four actual coefficient configurations. Combined enriched-bank/192 kHz renderer: maximum {render:.3f}% against its continuous bank. These are numerical response discrepancies, not recording-fit errors.</p><img src="fixed-boundary.png"><p><a href="summary.json">Outcome summary</a> · <a href="results.json">Full tests</a> · <a href="resonances.json">Resonance attribution</a> · <a href="protocol.json">Frozen protocol</a></p><p>Fixed raster convergence does not validate the authored contour. Source-specific parameters share all equations and algorithms. No accepted instruments or physical coefficients changed.</p>')
    prior.finish(out);print('Completed',json.dumps(summary),flush=True)


def run(out):
    p=protocol(out);pilot=next(t for t in p['tasks'] if t['name']==p['pilot'])
    metadata=mesh_task((str(out),pilot))
    workers=max(1,min(p['maximumWorkers'],int((p['memoryBudgetBytes']-2*1024**3)/(metadata['maxRssBytes']*p['workerHeadroom']))))
    save(out/'resources.json',dict(pilotPeakBytes=metadata['maxRssBytes'],workers=workers,workerHeadroom=p['workerHeadroom'],budgetBytes=p['memoryBudgetBytes']))
    with ProcessPoolExecutor(max_workers=workers,mp_context=multiprocessing.get_context('spawn')) as pool:
        for result in pool.map(mesh_task,[(str(out),t) for t in p['tasks'] if t!=pilot]):print('Sealed',result['task']['name'],flush=True)
    report(out)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    r=sub.add_parser('register');r.add_argument('parent',type=Path);r.add_argument('output',type=Path)
    for name in ('run','audit'):sub.add_parser(name).add_argument('output',type=Path)
    a=parser.parse_args(argv)
    if a.command=='register':register(a.parent,a.output)
    elif a.command=='run':run(a.output)
    else:protocol(a.output,False);prior.verify(a.output);print('Audit passed',a.output)

if __name__=='__main__':main()
