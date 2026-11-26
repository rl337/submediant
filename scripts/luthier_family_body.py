"""Fit detailed viola/cello bodies with frozen sources and performance controls."""
import argparse
import json
import math
import multiprocessing
import resource
import shutil
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict,replace
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import soundfile as sf
from scipy import signal
from scipy.stats import qmc
from pyiv import get_injector
from scripts import luthier_fixed_boundary_study as fixed
from scripts import luthier_source_inference_study as archive
from scripts import bowed_matched_analysis as matched
from scripts.expanded_bowed_study import weights
from scripts.urmp_phrase_study import save,digest
from submediant.instrument_description import canonical_json
from submediant.luthier_fholes import CutPlateOptions,FHoleShape,ApertureSolver,ApertureSolveOptions
from submediant.luthier_cut_body import CutBodyOptions,volume_load
from submediant.luthier_fixed_boundary import FixedBoundaryOptions,FixedBoundaryGeometry,FixedBoundaryPlateSolver,FixedCutBoundary,EnrichedBodyCompiler
from submediant.luthier_numerical_refinement import NumericalRefinement,NumericalRefinementOptions
from submediant.luthier_violin_candidate import ViolinCandidateConfig,ViolinFitAnalyzer,ViolinKernelRenderer
from submediant.luthier_wideband import WidebandMechanics
from submediant.bowed_source_response import SourceResponseModel

ROOT=Path(__file__).resolve().parents[1]
FAMILIES=('viola','cello')
HZ=np.arange(30.,3600.1,.5)
read=fixed.read

class FamilyConfig(ViolinCandidateConfig):
    def get_numerical_refinement_options(self): return NumericalRefinementOptions((144,256,384),416)
    def get_fixed_boundary_options(self):return FixedBoundaryOptions(900000,(1,2,3,4))

class CelloConfig(FamilyConfig):
    def get_numerical_refinement_options(self):return NumericalRefinementOptions((256,384,512),640)

def config_for(family):return CelloConfig() if family=='cello' else FamilyConfig()

def geometry(description):
    d=description;s=d['body_length_mm']/358.
    plate=CutPlateOptions(length_m=d['body_length_mm']/1000,width_m=d['body_width_mm']*.8/1000,
        thickness_m=d['plate_thickness_mm']/1000,density_kg_m3=d['density_kg_m3'],
        ex_pa=d['longitudinal_modulus_gpa']*1e9,ey_pa=d['transverse_modulus_gpa']*1e9,
        gxy_pa=d['shear_modulus_gpa']*1e9,poisson_xy=d['poisson_lt'],
        foot_spacing_m=.032*s,bridge_height_m=.032*s,patch_length_m=.008*s,patch_width_m=.005*s)
    shape=FHoleShape(**{k:v*s for k,v in asdict(FHoleShape()).items()})
    assert shape.length_m/2+shape.eye_radius_m<plate.length_m/2
    assert shape.separation_m/2+shape.sweep_m+shape.eye_radius_m<plate.width_m/2
    assert plate.foot_spacing_m/2+plate.patch_width_m/2<shape.separation_m/2-shape.sweep_m-shape.eye_radius_m
    return plate,shape,.0022*d['body_length_mm']/406.4

def register(controls,out,numerical_parent=None):
    if out.exists(): raise ValueError('Use a new output directory')
    matched.audit(controls);mp=matched.protocol(controls,False);parent=Path(mp['parent'])
    rows=read(parent/'samples.json')['rows'];train=set(mp['train'])
    rows=[r for r in rows if r['source']['family'] in FAMILIES and r['source']['articulation']=='arco'
          and r['source']['role'] in ('train','development','evaluation')
          and r['source'].get('source_metadata',{}).get('Needed digital retuning','FALSE')=='FALSE']
    # Keep all qualified notes for reporting; only inherited Iowa training keys fit.
    descriptions={f:read(ROOT/f'examples/instruments/geometry-first-bowed/{f}.json') for f in FAMILIES}
    models={f:read(controls/f'models/{f}-iowa-sourceOnly.json') for f in FAMILIES}
    files=[controls/'protocol.json',controls/'controls-complete.json',controls/'frozen.json',parent/'samples.json',parent/'protocol.json']
    files += [ROOT/f'examples/instruments/geometry-first-bowed/{f}.json' for f in FAMILIES]
    files += [controls/f'models/{f}-iowa-sourceOnly.json' for f in FAMILIES]
    inv=read(parent/'protocol.json')['inventory']
    pins={str(f.resolve()):digest(f) for f in files}
    for r in rows:pins[inv[r['key']]['path']]=inv[r['key']]['sha256']
    grid=qmc.scale(qmc.Sobol(2,scramble=True,seed=71125).random_base2(5),[0,.01],[300000,.15]).tolist()
    out.mkdir(parents=True)
    if numerical_parent is not None:
        old=audit(numerical_parent)
        if old['models']!=models or old['descriptions']!=descriptions or old['controls']!=str(controls) or old['parent']!=str(parent):
            raise ValueError('Cannot reuse geometry/preparation from different frozen physical or corpus inputs')
        for f in ('qualification.json','failure.json','protocol.json'):
            if (numerical_parent/f).exists():pins[str(numerical_parent/f)]=digest(numerical_parent/f)
        for folder in (numerical_parent/'geometry').iterdir():
            if (folder/'complete.json').exists():pins[str(folder/'complete.json')]=digest(folder/'complete.json')
        for name in ('prepared/complete.json','qualification.json','qualified.json'):
            if (numerical_parent/name).exists():pins[str(numerical_parent/name)]=digest(numerical_parent/name)
    save(out/'protocol.json',dict(version='detailed-family-body-v5',controls=str(controls),parent=str(parent),inputs=pins,
        code=archive.archive(out),archiveHash=digest(out/'source.zip'),descriptions=descriptions,models=models,
        rows=[{k:v for k,v in r.items() if k!='report'} for r in rows],trainKeys=sorted(train),
        candidates=[[60000,.04],[0,.04],*grid],localCount=8,workers=2,geometryWorkers=1,
        numericalParent=str(numerical_parent) if numerical_parent else None,
        numerics=dict(viola=dict(tier=384,checkTier=256,eigenvectors=416),cello=dict(tier=512,checkTier=384,eigenvectors=640)),
        geometry='Existing assumed family lengths/depth/thickness/material; equivalent rectangular width0.8*maximumwidth. F-hole/bridge footprint dimensions scaled from nominalviolin bylength; compute airflow fromactualf-holegeometry. Flat top,singlebackmode,post/cavity coupling andfinite radiation shared. Back thickness equals assumed top thickness. No geometry/source fit.',
        numerical='Samefixedraster; factors3,4 within900kDOF; viola256vs384, cello384vs512,416/640eigenvectors. Reuse closed535modecellofine4basis from560vectors. Complextransfer relativeL2<=5% perinterval/receiver,0.5Hzgrid30..3600 atpost0/300k,damping.01/.15 andbaseline. Denominator normfloor1e-30;weakdirection/peaknormalized errors retained. Finalists samegate andfullFE. No gate relaxation. Singleworker memorypilot.',
        objective='Iowa inherited trainingkeys only. 8192Hann mean sustainedpowers; H1..24 plusresidual30..3600Hz, reference-only masks from observedpitchrange; squaredHellingershape, equalpitch/string weighting fromexisting weights. TinySOL andnontrain inaccessible toselection. No pernotegain. FullDC..Nyquistpercentile/energyreport separate.',
        calibration='One training-derived gain per family fromweighted meanreference/predicted fullbandpower, clamp.01..100; frozen for allnontraining andtrio.',
        performance='Frozen matchedF0/AM controls; nativepitchedsource only. Matched andflatdiagnostics. Nooldbody/contact/violin shelf/oraclecorrection.',
        selection='34coarsecells +8localSobol ±37500N/m,.0175damping aroundeligibleminimum,clipbounds. Qualify everyactualcandidate before acoustic scoring; always scorefactor4. Numericalfailures areunresolved,notpoorfit. Preserveallcorners; donotclaimcontinuousboxqualification. Ifanyactualcandidatefails, saveallresultsandstopbeforefreeze for targetedrefinement review. Top3plusbaseline directFEwinner;freeze beforeevaluation.',
        budget='4geometryreductions;84searchcells;maximum8finalists;allqualified family samples only; no newcorpus acquisition.',
        licensing=mp['licensing'],limits=mp['limitations']+['Dimensions are assumptions, not measured sample instruments. Previously examined evaluation is not fresh validation. Fullband acoustic accuracy and hollow/bite remain unproven.'],
        violin=str(ROOT/'build/luthier-violin-trio-v1')))
    save(out/'registered.json',dict(protocolHash=digest(out/'protocol.json')))
    if numerical_parent is not None:
        for name in ('viola-3','viola-4','cello-3','cello-4'):
            source=numerical_parent/'geometry'/name
            if (source/'complete.json').exists():
                if name=='cello-3' and '512' not in read(source/'metadata.json')['proof']['tiers']:continue
                archive.verify(source);shutil.copytree(source,out/'geometry'/name)
        if (numerical_parent/'prepared/complete.json').exists():
            archive.verify(numerical_parent/'prepared');shutil.copytree(numerical_parent/'prepared',out/'prepared')
            for name in ('qualification.json','qualified.json','cello-pilot.json'):
                shutil.copyfile(numerical_parent/name,out/name)
    print('Registered',len(rows),'family recordings',flush=True)

def audit(out,live=False):
    p=read(out/'protocol.json')
    assert digest(out/'protocol.json')==read(out/'registered.json')['protocolHash']
    assert digest(out/'source.zip')==p['archiveHash']
    for path,h in p['inputs'].items():
        if digest(Path(path))!=h:raise ValueError('Changed input '+path)
    if live:
        for path,h in p['code'].items():
            if digest(ROOT/path)!=h:raise ValueError('Changed code '+path)
    return p

def geometry_task(args):
    output,family,factor=args;out=Path(output);p=read(out/'protocol.json');folder=out/f'geometry/{family}-{factor}'
    if (folder/'complete.json').exists():archive.verify(folder);return
    folder.mkdir(parents=True);plate,shape,spacing=geometry(p['descriptions'][family]);area=shape.area_reference()
    inj=get_injector(config_for(family));service=inj.inject(FixedBoundaryGeometry)
    boundary=FixedCutBoundary.from_shape(plate,shape,spacing,area)
    system=FixedBoundaryPlateSolver(plate,boundary,factor,service.options).assemble_fixed(spacing,area)
    print('Eigensolve',family,factor,len(system.force),'DOFs',flush=True)
    reduced,_,_,proof=inj.inject(NumericalRefinement).reductions(system)
    patches,xy=service.patches(system,boundary,factor,16)
    arrays={'xy':xy,'boundary':boundary.holes}
    for tier,r in reduced.items():arrays.update({f'k{tier}':r.stiffness,f'ports{tier}':r.projected_ports,f'patches{tier}':patches@r.basis})
    # Conductance remains a separate, dimensioned aperture calculation.
    aperture=ApertureSolver(ApertureSolveOptions(wall_m=plate.thickness_m))
    air,_,_=aperture.contour(shape,'f',.0012*plate.length_m/.358,area)
    np.savez_compressed(folder/'projection.npz',**arrays)
    save(folder/'metadata.json',dict(plate=plate.payload(),shape=asdict(shape),spacing=spacing,area=area,conductance=air['finiteWallConductivityM'],air=air,proof=proof,dofs=len(system.force),peakBytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
    archive.finish(folder);print('Geometry complete',family,factor,proof['tiers'],flush=True)

def compile_bank(out,family,coeff,factor=3,tier=None):
    p=read(out/'protocol.json');folder=out/f'geometry/{family}-{factor}';m=read(folder/'metadata.json')
    tier=tier or p.get('numerics',{}).get(family,{}).get('tier',384)
    plate=CutPlateOptions(**{k:v for k,v in m['plate'].items() if k not in ('format','version')})
    with np.load(folder/'projection.npz') as a:
        k=a[f'k{tier}'];r=SimpleNamespace(system=SimpleNamespace(options=plate),stiffness=k,projected_ports=a[f'ports{tier}'],basis=np.eye(len(k)))
        patches=a[f'patches{tier}'],a['xy']
    options=CutBodyOptions(rib_depth_m=p['descriptions'][family]['rib_depth_mm']/1000,post_stiffness_n_m=float(coeff[0]),damping_ratio=float(coeff[1]))
    return get_injector(FamilyConfig()).inject(EnrichedBodyCompiler).compile(r,patches,16,options,plate.thickness_m,m['conductance'],m['shape']['separation_m'])

def gate_case(out,family,coeff):
    p=read(out/'protocol.json');n=p.get('numerics',{}).get(family,dict(tier=384,checkTier=256));coarse,fine=(3,4) if 'numerics' in p else (2,3)
    banks=[compile_bank(out,family,coeff,f,t) for f,t in ((coarse,n['tier']),(fine,n['tier']),(fine,n['checkTier']))]
    responses=[fixed.bank_response(b,HZ) for b in banks]
    errors={name:fixed.intervals(responses[i],responses[1],HZ) for name,i in (('mesh',0),('reduction',2))}
    worst=max(v['relativeL2'] for d in errors.values() for band in d.values() for v in band)
    return dict(coefficients=list(coeff),worst=worst,passed=bool(worst<=.05),errors=errors,maximumModalHz=[float(np.sqrt(b.squared_frequency.max())/(2*np.pi)) for b in banks])

def qualify(out):
    p=audit(out,True)
    with ProcessPoolExecutor(max_workers=p['geometryWorkers'],mp_context=multiprocessing.get_context('spawn')) as pool:
        list(pool.map(geometry_task,[(str(out),'cello',n) for n in (4,3)]))
        pilot=[gate_case(out,'cello',c) for c in ((0,.01),(0,.15))]
        save(out/'cello-pilot.json',pilot)
        if not all(r['passed'] for r in pilot):raise ValueError('Cello refinement pilot failed; investigate before expanding compute')
        list(pool.map(geometry_task,[(str(out),'viola',n) for n in (4,3)]))
    result={}
    for f in FAMILIES:
        result[f]=[gate_case(out,f,c) for c in ((0,.01),(300000,.01),(0,.15),(300000,.15),(60000,.04))]
        print('Qualification',f,[round(r['worst'],5) for r in result[f]],flush=True)
    save(out/'qualification.json',result)
    if not all(rows[-1]['passed'] for rows in result.values()):raise ValueError('Baseline qualification failed')
    save(out/'qualified.json',dict(sha256=digest(out/'qualification.json'),scope='Baselines qualified; box corners diagnostic. Every actual candidate must separately pass before acoustic scoring.'))

def recheck(out):
    audit(out);results={f:[gate_case(out,f,c) for c in ((0,.01),(300000,.01),(0,.15),(300000,.15),(60000,.04))] for f in FAMILIES}
    save(out/'qualification-half-hz.json',results)
    print({f:[r['worst'] for r in rr] for f,rr in results.items()},flush=True)

def prepare(out):
    p=audit(out,True);assert read(out/'qualified.json')['sha256']==digest(out/'qualification.json')
    controls=matched.control_data(Path(p['controls']));probe=matched.MatchedProbe(controls)
    analyzer=get_injector(FamilyConfig()).inject(ViolinFitAnalyzer);inv=read(Path(p['parent'])/'protocol.json')['inventory']
    folder=out/'prepared';folder.mkdir();records=[]
    for row in p['rows']:
        family=row['source']['family'];item=inv[row['key']];x,rate=sf.read(item['path'],always_2d=True)
        g=math.gcd(24000,rate);x=signal.resample_poly(x,24000//g,rate//g,axis=0);onset=row['preprocessing']['onset_frame'];x=x[onset:onset+24000]
        model=SourceResponseModel.parse(canonical_json(p['models'][family]));arrays={'reference':x,'power':analyzer.power(x)}
        for condition in ('matched','flat'):
            outputs,d,notes=probe.outputs(row,model,condition=='matched');arrays[condition]=outputs['pitched']*d.level.as_dsp_float();arrays['old-'+condition]=outputs['out']
        f=row['preprocessing']['f0'];ranges=row['preprocessing']['pitch_windows']+[f]
        evidence,masks=analyzer.masks([f,f],[(min(ranges),max(ranges))]*2);arrays['mask']=masks[0]
        eligible=row['key'] in p['trainKeys'] and row['source']['source']=='iowa' and len(evidence['harmonics'])>=2
        record=dict(index=row['index'],key=row['key'],source=row['source'],train=eligible,harmonics=evidence['harmonics'],pitchStatus=controls[row['key']]['observation']['notes'][0]['evidence']['pitch']['status'])
        records.append(record);np.savez_compressed(folder/f"{row['index']:04d}.npz",**arrays)
    save(folder/'records.json',records);archive.finish(folder);print('Prepared',len(records),'matched/flat references',flush=True)

def score(out,family,kernel,records=None):
    records=records or [r for r in read(out/'prepared/records.json') if r['source']['family']==family and r['train']]
    inj=get_injector(FamilyConfig());analyzer=inj.inject(ViolinFitAnalyzer);renderer=inj.inject(ViolinKernelRenderer);losses=[];powers=[];refs=[]
    for r in records:
        with np.load(out/f"prepared/{r['index']:04d}.npz") as a:
            v,_=analyzer.vector(a['power'],a['mask']);ys=renderer.render(a['matched'],kernel)
            pp=[analyzer.power(y) for y in ys];losses.append(float(np.mean([analyzer.loss(v,analyzer.vector(q,a['mask'])[0]) for q in pp])))
            powers.append(float(np.mean([q.sum() for q in pp])));refs.append(float(a['power'].sum()))
    w=np.asarray(weights([r['source'] for r in records]));return dict(loss=float(w@losses),pairLosses=losses,power=float(w@powers),referencePower=float(w@refs))

def fit_task(args):
    output,family,index,coeff,factor=args;out=Path(output);folder=out/f'training/{family}-{index:03d}-{factor}'
    if (folder/'complete.json').exists():archive.verify(folder);return read(folder/'score.json')
    folder.mkdir(parents=True)
    check=gate_case(out,family,coeff);save(folder/'numerical-check.json',check)
    if not check['passed']:
        result=dict(family=family,index=index,factor=factor,coefficients=list(coeff),qualified=False,loss=None,reason='Numerically unresolved; no acoustic objective evaluated')
        save(folder/'score.json',result);archive.finish(folder);return result
    bank=compile_bank(out,family,coeff,factor)
    kernel=get_injector(FamilyConfig()).inject(ViolinKernelRenderer).measure(bank,fixed.RECEIVERS)
    result=dict(score(out,family,kernel),family=family,index=index,factor=factor,coefficients=list(coeff),qualified=True)
    fixed.save_bank(folder/'bank',bank);np.save(folder/'kernel.npy',kernel);save(folder/'score.json',result);archive.finish(folder)
    print('Fit',family,index,factor,round(100*np.sqrt(result['loss']),3),flush=True);return result

def fit(out):
    p=audit(out,True);archive.verify(out/'prepared');grid=p['candidates'];results=[];grids={}
    with ProcessPoolExecutor(max_workers=p['workers'],mp_context=multiprocessing.get_context('spawn')) as pool:
        results=list(pool.map(fit_task,[(str(out),f,i,c,4) for f in FAMILIES for i,c in enumerate(grid)]))
        tasks=[]
        for f in FAMILIES:
            best=min((r for r in results if r['family']==f and r['qualified']),key=lambda r:(r['loss'],r['index']))
            offsets=(qmc.Sobol(2,scramble=True,seed=71126).random_base2(3)*2-1)*[37500,.0175]
            local=np.clip(np.array(best['coefficients'])+offsets,[0,.01],[300000,.15]).tolist();grids[f]=grid+local
            tasks.extend((str(out),f,len(grid)+i,c,4) for i,c in enumerate(local))
        results+=list(pool.map(fit_task,tasks))
    save(out/'training-scores.json',results);save(out/'search.json',grids)
    if any(not r['qualified'] for r in results):raise ValueError('Actual candidates numerically unresolved; review targeted refinement before freeze')

def freeze(out):
    p=audit(out,True);results=read(out/'training-scores.json');selections={};gates={}
    assert all(r['qualified'] for r in results), 'Resolve actual candidate numerical failures before freezing'
    for family in FAMILIES:
        rows=sorted((r for r in results if r['family']==family),key=lambda r:(r['loss'],r['index']));ids={0,*[r['index'] for r in rows[:3]]};eligible=[];gates[family]=[]
        for r in rows:
            if r['index'] not in ids:continue
            check=gate_case(out,family,r['coefficients']);gates[family].append(check)
            if check['passed']:eligible.append(fit_task((str(out),family,r['index'],r['coefficients'],4)))
        if not eligible:raise ValueError('No numerically qualified finalists')
        best=min(eligible,key=lambda r:(r['loss'],r['index']));selections[family]=best
        gain=math.sqrt(best['referencePower']/best['power']);best['recordingGain']=float(np.clip(gain,.01,100));best['idealGain']=gain
        # Independent full finite-element solves, including response maxima.
        m=read(out/f'geometry/{family}-4/metadata.json');plate,shape,spacing=geometry(p['descriptions'][family]);inj=get_injector(FamilyConfig());geom=inj.inject(FixedBoundaryGeometry)
        boundary=FixedCutBoundary.from_shape(plate,shape,spacing,m['area']);system=FixedBoundaryPlateSolver(plate,boundary,4,geom.options).assemble_fixed(spacing,m['area']);patches=geom.patches(system,boundary,4,16)
        bank=fixed.load_bank(out/f"training/{family}-{best['index']:03d}-4/bank");response=fixed.bank_response(bank,HZ);hz=[210.,735.,1515.,2735.]
        for lo,hi in ((30,900),(900,1800),(1800,3600)):
            ix=np.flatnonzero((HZ>=lo)&(HZ<=hi));hz.append(float(HZ[ix[np.argmax(np.mean(abs(response[:,ix])**2,axis=0))]]))
        hz=np.array(sorted(set(hz)));mechanics=inj.inject(WidebandMechanics);options=CutBodyOptions(rib_depth_m=p['descriptions'][family]['rib_depth_mm']/1000,post_stiffness_n_m=best['coefficients'][0],damping_ratio=best['coefficients'][1]);actual=[]
        for frequency in hz:
            state=mechanics.direct(system,volume_load(system),plate,options,plate.thickness_m,m['conductance'],frequency)
            actual.append(mechanics.pressure(system,patches,16,plate,options.rib_depth_m,state,fixed.RECEIVERS,frequency,aperture_separation=shape.separation_m))
        check=fixed.intervals(fixed.bank_response(bank,hz),np.array(actual).T,hz);worst=max(v['relativeL2'] for band in check.values() for v in band)
        save(out/f'direct-{family}.json',dict(hz=hz.tolist(),error=check,worst=worst,passed=bool(worst<=.05)))
        if worst>.05:raise ValueError('Selected direct FE check failed')
        print('Frozen',family,best['coefficients'],'direct error',worst,flush=True)
    save(out/'gates.json',gates);save(out/'frozen.json',selections)
    for family,best in selections.items():
        folder=out/'candidates'/family;folder.mkdir(parents=True);source=out/f"training/{family}-{best['index']:03d}-4"
        for n in ('bank.json','bank.npz','kernel.npy'):shutil.copyfile(source/n,folder/n)
        save(folder/'candidate.json',dict(format='submediant.offline-family-body',version=1,parent=None,family=family,source=p['models'][family],geometry=p['descriptions'][family],recordingGain=best['recordingGain'],coefficients=best['coefficients'],shelfDb=0,poleScale=1,status='experimental-fitted',limits=p['limits'],files={n:digest(folder/n) for n in ('bank.json','bank.npz','kernel.npy')}));archive.finish(folder)

def evaluate(out):
    p=audit(out,True);selected=read(out/'frozen.json');freezehash=digest(out/'frozen.json');records=read(out/'prepared/records.json');inj=get_injector(FamilyConfig());analyzer=inj.inject(ViolinFitAnalyzer);renderer=inj.inject(ViolinKernelRenderer);result=[]
    for family,best in selected.items():
        folder=out/'candidates'/family;archive.verify(folder);kernel=np.load(folder/'kernel.npy');bank=fixed.load_bank(folder/'bank')
        native=renderer.check(bank,kernel,fixed.RECEIVERS,[np.r_[np.zeros(256),1.,np.zeros(1791)]])
        for r in records:
            if r['source']['family']!=family:continue
            with np.load(out/f"prepared/{r['index']:04d}.npz") as a:
                reports={}
                for condition in ('matched','flat'):
                    ys=renderer.render(a[condition],kernel)*best['recordingGain'];power=np.mean([analyzer.power(y) for y in ys],axis=0)
                    reports[condition]=analyzer.report(a['power'],power,family+'-'+condition)
                reports['old-matched']=analyzer.report(a['power'],analyzer.power(a['old-matched']),family+'-old')
                result.append(dict(record=r,reports=reports))
        save(folder/'runtime-check.json',dict(nativeKernelRelativeErrors=native))
    assert digest(out/'frozen.json')==freezehash
    summary={}
    for family in FAMILIES:
        summary[family]={}
        for source in ('iowa','tinysol'):
            for role in ('train','development','evaluation'):
                rr=[r for r in result if r['record']['source']['family']==family and r['record']['source']['source']==source and r['record']['source']['role']==role]
                if not rr:continue
                w=np.asarray(weights([r['record']['source'] for r in rr]));summary[family][source+'-'+role]=dict(count=len(rr),fineShape={arm:float(w@[r['reports'][arm]['fineShapePercent'] for r in rr]) for arm in ('matched','flat','old-matched')},magnitude={arm:float(w@[r['reports'][arm]['magnitudePercent'] for r in rr]) for arm in ('matched','flat','old-matched')})
    save(out/'evaluation.json',result);save(out/'summary.json',summary);save(out/'evaluated.json',dict(frozenHash=freezehash));print(json.dumps(summary,indent=2),flush=True)

def trio(out):
    from scripts.check_string_trio import build_session
    from scripts.bowed_source_response_study import NativeProbe,SourceStudyConfig
    from submediant.bowed_physics import definition
    from submediant.bowed_dsp import BowedInstrumentFactory
    from submediant.audio_component import BlockOptions
    from submediant.equipment_dsp import AcousticRoom,Mixer
    from submediant.component_model import identity
    p=audit(out,True);assert read(out/'evaluated.json')['frozenHash']==digest(out/'frozen.json')
    old=Path(p['violin']);archive.verify(old)
    session,_=build_session();signature=identity(tuple((d.definition.id,d.notes) for d in session.plan.devices))
    assert signature==read(old/'checks.json')['performanceIdentity']
    frames=session.plan.output_frames+96000
    with np.load(old/'raw-stems.npz') as a:stems={'violin':np.pad(a['violin'],(0,frames-len(a['violin'])))}
    renderer=get_injector(FamilyConfig()).inject(ViolinKernelRenderer);probe=NativeProbe();checks={}
    class Tiny(SourceStudyConfig):
        def get_block_options(self):return BlockOptions(137)
    other=get_injector(Tiny()).inject(BowedInstrumentFactory)
    for family in FAMILIES:
        folder=out/'candidates'/family;archive.verify(folder);candidate=read(folder/'candidate.json')
        planned=next(d for d in session.plan.devices if d.definition.id==family)
        d=definition(SourceResponseModel.parse(canonical_json(candidate['source'])),level=planned.definition.level.as_dsp_float())
        drive=probe.factory.create(d).process(planned.notes,{},frames).outputs['pitched']*d.level.as_dsp_float()
        repeat=other.create(d).process(planned.notes,{},frames).outputs['pitched']*d.level.as_dsp_float();np.testing.assert_array_equal(drive,repeat)
        stems[family]=renderer.render(drive,np.load(folder/'kernel.npy'))[0]*candidate['recordingGain']
        checks[family]=dict(block137Exact=True,candidateHash=digest(folder/'candidate.json'),level=d.level.as_dsp_float(),recordingGain=candidate['recordingGain'])
    expected={(part,'out',target,'in',1.) for part in ('violin','viola','cello') for target in ('room','master')}|{('room','out','master','in',1.)}
    assert {(c.source.device,c.source.port,c.target.device,c.target.port,c.gain.as_dsp_float()) for c in session.studio.connections}==expected
    dry=stems['violin']+stems['viola']+stems['cello']
    room=next(d.definition for d in session.plan.devices if d.definition.id=='room');master=next(d.definition for d in session.plan.devices if d.definition.id=='master')
    wet=AcousticRoom(room).process((),{'in':dry},frames).outputs['out'];audio=Mixer(master).process((),{'in':dry+wet},frames).outputs['out']
    assert np.isfinite(audio).all() and max(abs(audio[-24000:]))<1e-8
    end=max(session.plan.output_frames,int(np.flatnonzero(abs(audio)>1e-8)[-1])+2401);audio=audio[:end]
    peak=float(max(abs(signal.resample_poly(audio,4,1))));gain=min(1.,.9/peak)
    folder=out/'trio';folder.mkdir();sf.write(folder/'thread-of-dusk.wav',audio*gain,24000,subtype='PCM_24')
    for family,x in stems.items():sf.write(folder/f'{family}-raw.wav',x[:end],24000,subtype='FLOAT')
    save(folder/'checks.json',dict(performanceIdentity=signature,violinExact=True,violinCandidateHash=digest(old/'candidate.json'),families=checks,commonPlaybackGain=gain,oversampledPeak=peak,seconds=end/24000,tailPeak=float(max(abs(audio[-2400:])))))
    archive.finish(folder);archive.finish(out);print(folder/'thread-of-dusk.wav',flush=True)

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    r=sub.add_parser('register');r.add_argument('controls',type=Path);r.add_argument('output',type=Path);r.add_argument('--numerical-parent',type=Path)
    for name in ('recheck','qualify','prepare','fit','freeze','evaluate','trio','audit'):sub.add_parser(name).add_argument('output',type=Path)
    a=parser.parse_args(argv);out=a.output.resolve()
    if a.command=='register':register(a.controls.resolve(),out,a.numerical_parent.resolve() if a.numerical_parent else None)
    elif a.command=='audit':audit(out);print('Audit passed')
    elif a.command=='qualify':qualify(out)
    elif a.command=='recheck':recheck(out)
    elif a.command=='prepare':prepare(out)
    elif a.command=='fit':fit(out)
    elif a.command=='freeze':freeze(out)
    elif a.command=='evaluate':evaluate(out)
    elif a.command=='trio':trio(out)

if __name__=='__main__':main()
