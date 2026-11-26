"""Independent interval audit and separation of digital mechanics/propagation."""
import argparse
from pathlib import Path
from hashlib import sha256
import json
import sys
import zipfile
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'src')]
from scripts import luthier_wideband_study as study
from scripts.urmp_phrase_study import save,digest
from submediant.luthier_cut_body import volume_load

INTERVALS=(('30-900',30,900),('900-1800',900,1800),('1800-3600',1800,3600))

def errors(a,b):
    common=max(float(np.linalg.norm(b)),1e-30);rows=[]
    for x,y in zip(a,b):
        scale=float(np.linalg.norm(y));peak=float(np.max(abs(y)));delta=x-y
        rows.append(dict(relativeL2=float(np.linalg.norm(delta)/max(scale,1e-30)),
            peakNormalizedMaximum=float(np.max(abs(delta))/max(peak,1e-30)),
            commonReferenceNormalized=float(np.linalg.norm(delta)/common),
            referenceNorm=scale,weakDirection=scale<common*1e-4))
    return rows

def run(parent,out,names=None):
    if out.exists():raise ValueError('Choose a new report directory')
    study.protocol(parent);p=study.read(parent/'protocol.json')
    completed=(parent/'complete.json').exists()
    if completed:study.prior.verify(parent)
    elif names is None:raise ValueError('Full report requires completed parent')
    if digest(parent/'source.zip')!=p['archiveHash']:raise ValueError('Source archive changed')
    with zipfile.ZipFile(parent/'source.zip') as archive:
        for name,h in p['code'].items():
            if sha256(archive.read(name)).hexdigest()!=h:raise ValueError('Archived code changed')
    out.mkdir(parents=True);save(out/'protocol.json',dict(parent=str(parent.resolve()),parentCompleteHash=digest(parent/'complete.json') if completed else None,parentProtocolHash=digest(parent/'protocol.json'),cases=names,
        sourceHash=digest(Path(__file__)),intervals=INTERVALS,
        weights='Equal2Hzfrequency samples in each interval; direct checkpoints equalweight, both fixed-only andall supported checkpoints reported.',
        gate='Reduction/direct5%,mesh10%,patch5%,eachreceiver; report peak/common-normalized errors and weak direction threshold1e-4, not additional acceptance thresholds.',
        supplementaryBudget=dict(meshes=4,maximumComplexFactorizations=60,topPortRightHandSidesPerFactorization=3),
        method='Repeat unwarped direct FE at frozen check frequencies; apply FIR and analytic propagation to SAME nodal solution. No model or frequency reselection.'))
    gp=study.read(Path(p['geometryProtocol']));old=study.RadiationSnapshot.from_evidence(gp['physical']['evidence'])
    broad=study.read(Path(p['parent'])/'protocol.json');bodies=study.read(Path(p['parent'])/'selected-bodies.json');choices=study.read(Path(p['parent'])/'frozen-cross.json')['selections']
    service=study.get_injector(study.WidebandConfig()).inject(study.WidebandMechanics);report={}
    for folder in sorted(parent.iterdir()):
        if not folder.is_dir():continue
        if names is not None and not set(names).intersection(folder.name.split('-')):continue
        study.prior.verify(folder)
        if study.read(folder/'started.json')['protocolHash']!=digest(parent/'protocol.json'):raise ValueError('Numerical group provenance mismatch')
        with np.load(folder/'responses.npz') as arrays:
            for case in p['cases']:
                name=case['name']
                if names is not None and name not in names:continue
                if name+'-checkHz' not in arrays:continue
                payload=bodies['baseline' if name=='nominal' else choices[name]['body']]
                archived=study.dimensions.parse_body(payload);expected=study.transfer(archived,study.FREQUENCIES)
                actual=arrays[f'{name}-1-static16-4'];parity=float(np.max(abs(actual-expected)))
                np.testing.assert_allclose(actual,expected,rtol=1e-8,atol=1e-11)
                g=case['geometry'];v=case['body'];plate=study.replace(old.plate,length_m=g['length'],width_m=g['width'],thickness_m=g['top'])
                system=study.WidebandPlateSolver(plate,service.options).assemble(study.FHoleShape(**gp['shape']),'f',.001,gp['area'])
                patches=service.patches(system,16);volume=volume_load(system)
                options=study.replace(old.options,rib_depth_m=v['depth'],post_stiffness_n_m=v['post'],damping_ratio=v['damping'])
                conductance=1/(1/old.conductance+(g['top']-old.plate.thickness_m)/gp['area'])
                check=arrays[name+'-checkHz'];fir=[];repeated=[]
                for hz in check:
                    state=service.direct(system,volume,plate,options,v['back'],conductance,hz,False)
                    ideal=service.pressure(system,patches,16,plate,options.rib_depth_m,state,np.array(study.dimensions.RECEIVERS[1:]),hz,False)
                    # pressure(prewarp=True) uses the native FIR and prewarped
                    # acceleration. Correct only its acceleration factor to
                    # apply that FIR to this same unwarped mechanical solution.
                    native_delay=service.pressure(system,patches,16,plate,options.rib_depth_m,state,np.array(study.dimensions.RECEIVERS[1:]),hz,True)*(2*np.pi*hz/float(service.omega(hz)))**2
                    repeated.append(ideal);fir.append(native_delay)
                repeated=np.array(repeated).T;fir=np.array(fir).T
                np.testing.assert_allclose(repeated,arrays[name+'-continuous'],rtol=1e-8,atol=1e-11)
                np.savez_compressed(out/(name+'-propagation.npz'),hz=check,unwarpedFir=fir,unwarpedIdeal=repeated,prewarpedFir=arrays[name+'-direct'])
                sections={};fixed=np.isin(check,p['directFixedHz'])
                for label,lo,hi in INTERVALS:
                    mask=((study.FREQUENCIES>=lo) if lo==30 else (study.FREQUENCIES>lo))&(study.FREQUENCIES<=hi)
                    points=((check>=lo) if lo==30 else (check>lo))&(check<=hi)
                    curve=lambda mi,r,d:arrays[f'{name}-{mi}-{r}-{d}'][:,mask]
                    sections[label]=dict(
                        targetedReduction=errors(curve(2,'targeted4',16),curve(2,'targeted7',16)),
                        mesh=errors(curve(1,'targeted7',16),curve(2,'targeted7',16)),
                        patch=errors(curve(2,'targeted7',12),curve(2,'targeted7',16)),
                        directFixed=errors(arrays[name+'-reducedCheck'][:,points&fixed],arrays[name+'-direct'][:,points&fixed]),
                        directAll=errors(arrays[name+'-reducedCheck'][:,points],arrays[name+'-direct'][:,points]),
                        mechanicalWarping=errors(arrays[name+'-direct'][:,points],fir[:,points]),
                        propagationApproximation=errors(fir[:,points],repeated[:,points]))
                report[name]=dict(archivedResponseMaximumAbsoluteDifference=parity,intervals=sections)
                save(out/'results-in-progress.json',report)
                print('Separated errors',name,flush=True)
    finish(out,report)

def finish(out,report):
    save(out/'results.json',report)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    keys=('targetedReduction','mesh','patch','directAll','mechanicalWarping','propagationApproximation')
    values=np.array([[100*max(v['relativeL2'] for v in data['intervals'][interval][key]) for key in keys]
        for name,data in report.items() for interval,_,_ in INTERVALS])
    fig,ax=plt.subplots(figsize=(11,8));plot=ax.imshow(np.log10(np.maximum(values,.000001)),aspect='auto',cmap='viridis')
    ax.set_xticks(range(len(keys)),['Reduction','Mesh','Patches','Direct FE','Warping','Delay FIR'],rotation=20)
    ax.set_yticks(range(len(values)),[name+' '+interval+' Hz' for name in report for interval,_,_ in INTERVALS])
    for i in range(len(values)):
        for j in range(len(keys)):ax.text(j,i,f'{values[i,j]:.3g}%',ha='center',va='center',color='white' if plot.norm(np.log10(max(values[i,j],.000001)))<.55 else 'black',fontsize=9)
    ax.set_title('Worst-receiver error by interval · logarithmic color scale');fig.colorbar(plot,ax=ax,label='log10(error percent)');fig.tight_layout();fig.savefig(out/'interval-checks.png',dpi=150);plt.close(fig)
    (out/'report.html').write_text('<!doctype html><meta charset="utf-8"><title>Luthier wideband checks</title><style>body{font:16px system-ui;max-width:1100px;margin:30px auto;padding:20px;line-height:1.5}img{width:100%}</style><h1>Fixed-model wideband numerical checks</h1><p>Original parameters unchanged; archived responses reproduced. These checks assess the current approximation, not omitted violin-body physics. Gates: reduction/direct/patch5%,mesh10%,eachreceiver. Warping and FIR columns are separately measured diagnostics.</p><img src="interval-checks.png"><p><a href="results.json">Full interval metrics, peak errors and weak-direction flags</a></p>')
    save(out/'complete.json',{f.name:digest(f) for f in out.iterdir() if f.is_file()})
    print('Report complete',out)

def combine(parent,out,parts):
    if out.exists():raise ValueError('Choose a new report directory')
    study.protocol(parent);study.prior.verify(parent);p=study.read(parent/'protocol.json');report={}
    for part in parts:
        study.prior.verify(part);rp=study.read(part/'protocol.json')
        if rp['parentProtocolHash']!=digest(parent/'protocol.json') or rp['sourceHash']!=digest(Path(__file__)):raise ValueError('Supplementary report provenance changed')
        rows=study.read(part/'results.json')
        if set(rows)&set(report):raise ValueError('Duplicate case reports')
        report.update(rows)
    if set(report)!={c['name'] for c in p['cases']}:raise ValueError('Missing fixed cases')
    out.mkdir(parents=True);save(out/'protocol.json',dict(parent=str(parent.resolve()),parentCompleteHash=digest(parent/'complete.json'),sourceHash=digest(Path(__file__)),parts={str(part.resolve()):digest(part/'complete.json') for part in parts}))
    finish(out,report)

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    r=sub.add_parser('run');r.add_argument('parent',type=Path);r.add_argument('output',type=Path)
    r=sub.add_parser('case');r.add_argument('parent',type=Path);r.add_argument('output',type=Path);r.add_argument('name',choices=('nominal','iowa','tinysol','pooled'))
    r=sub.add_parser('combine');r.add_argument('parent',type=Path);r.add_argument('output',type=Path);r.add_argument('parts',type=Path,nargs='+')
    a=parser.parse_args(argv)
    if a.command=='case':run(a.parent,a.output,[a.name])
    elif a.command=='combine':combine(a.parent,a.output,a.parts)
    else:run(a.parent,a.output)

if __name__=='__main__':main()
