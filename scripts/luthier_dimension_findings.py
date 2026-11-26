"""Pinned, report-only mechanics/propagation decomposition and solution-region summaries."""
import argparse
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'src')]
import numpy as np
from scripts import luthier_dimensions_study as study
from scripts.urmp_phrase_study import save,digest


def propagation_accuracy(parent,p,out,pins):
    """Compare actual windowed-sinc kernels with ideal free-field delays."""
    delays=[]
    for path in sorted(parent.glob('geometry-*-body.json')):
        pins[str(path.resolve())]=digest(path)
        body=study.parse_body(study.read(path))
        for receiver in p['receivers'][1:]:
            distances=np.linalg.norm(body.positions-np.asarray(receiver),axis=1)
            delays.extend((64+(distances-1)*24000/343).tolist())
    if not delays:return
    lo,hi=min(delays),max(delays)
    tested=np.unique(np.r_[delays,np.arange(np.ceil(lo*4),np.floor(hi*4)+1)/4])
    n=np.arange(129);hz=np.linspace(0,900,901);omega=2*np.pi*hz/24000
    error=magnitude=phase=0.;limit=.001
    for start in range(0,len(tested),256):
        delay=tested[start:start+256]
        kernels=np.sinc(n[None,:]-delay[:,None])*np.kaiser(129,8.6)
        kernels/=kernels.sum(axis=1,keepdims=True)
        actual=(kernels@np.exp(-1j*n[:,None]*omega[None,:]))*np.exp(1j*64*omega)
        ideal=np.exp(-1j*(delay[:,None]-64)*omega[None,:]);relative=actual/ideal
        error=max(error,float(np.max(abs(relative-1))))
        magnitude=max(magnitude,float(np.max(abs(abs(relative)-1))))
        phase=max(phase,float(np.max(abs(np.angle(relative)))))
    save(out/'propagation-accuracy.json',dict(delayFrames=[lo,hi],testedDelays=tested.tolist(),frequencyHz=[0,900],frequencyStepHz=1,
        maximumComplexError=error,maximumMagnitudeError=magnitude,maximumPhaseErrorRadians=phase,limit=limit,passed=error<=limit,
        qualification='Post hoc independent verification, threshold fixed before verification. All unique realized delays plus quarter-sample grid; frequencies sampled at 1 Hz, not a continuous bound. 129-tap Kaiser(8.6) normalized sinc versus ideal exponential with common64frame delay compensated on both sides. Exact inverse-distance scaling cancels in relative error. Checks propagation approximation, not acoustic validity.'))
    if error>limit:raise ValueError('Propagation delay approximation exceeds declared 0.1% check')


def timbre_diagnostics(parent,p,out,pins):
    """Use the shared onset/partial-band analyzer without changing selection."""
    from submediant.instrument_timbre import TimbreAnalysisConfig,InstrumentTimbreAnalyzer
    if not (parent/'complete.json').exists():return
    study.prior.audit(parent)
    for name in ('complete.json','frozen.json'):
        pins[str((parent/name).resolve())]=digest(parent/name)
    stem_path=Path(p['parent'])/'stems.npz';pins[str(stem_path.resolve())]=digest(stem_path)
    schema_path=Path(p['parent'])/'schema.json';pins[str(schema_path.resolve())]=digest(schema_path)
    service=study.get_injector(TimbreAnalysisConfig()).inject(InstrumentTimbreAnalyzer)
    schema=study.ReferenceBandSchema.parse(study.read(schema_path));stems=study.coupling.context(p)
    waves={'baseline':stems['base']};best=study.read(parent/'frozen.json')['bestGeometry']
    if best is not None:
        body=study.parse_body(study.read(parent/f"geometry-{best['geometry']:03d}-body.json"))
        legacy,gain=study.MIXES[best['mix']];assembler=study.BodyAssembler(study.AssemblyOptions())
        for name,raw in zip(('front','back','side','oblique'),body.render_many(stems['direct'],p['receivers'][1:])):
            waves[name]=stems['direct']+legacy*stems['legacy']+gain*p['pressureScale']*assembler.low(raw,'aligned-fir')
    rows=[]
    for role in ('fit','validation'):
        for note in p['track']['notes']:
            if note['index'] not in p['roles'][role]:continue
            sl=slice(note['start_frame'],note['start_frame']+note['duration_frames'])
            comparisons={name:service.compare(stems['reference'][sl],wave[sl],sample_rate=24000,
                fundamental_hz=note['hz'],partial_ratios=tuple(range(1,9)),reference_band_schema=schema,
                anchor_source='Frozen URMP note onset and note frequency; pitch/AM matched rendering; harmonic bands are diagnostics, not identified modes') for name,wave in waves.items()}
            rows.append(dict(note=note['index'],role=role,comparisons=comparisons))
    save(out/'timbre-diagnostics.json',dict(rows=rows,qualification='Report-only shared onset brightness, 5 ms attack energy, harmonic-band energy and gated decay slopes. Fixed note-frequency anchors do not track instantaneous vibrato; energy can move outside a band. Note support does not establish free decay or body T60; continued bowing and pitch movement confound decay. No new alignment, gain fitting or optimization.'))


def mesh_score_sensitivity(parent,p,out,pins):
    """Re-evaluate the frozen finalist on the coarse mesh; never reselect."""
    if not (parent/'complete.json').exists():return
    best=study.read(parent/'frozen.json')['bestGeometry']
    if best is None:return
    geometry=p['geometries'][best['geometry']]
    system,reduced=study.plate_data(p,geometry,p['pilot']['coarseSpacing'],16)
    body=study.create_body(p,geometry,system,reduced)
    save(out/'coarse-finalist-body.json',study.body_payload(body))
    stems=study.coupling.context(p);legacy,gain=study.MIXES[best['mix']]
    assembler=study.BodyAssembler(study.AssemblyOptions())
    waves=[stems['direct']+legacy*stems['legacy']+gain*p['pressureScale']*assembler.low(y,'aligned-fir') for y in body.render_many(stems['direct'],p['receivers'][1:])]
    analyzer=study.get_injector(study.DimensionsConfig()).inject(study.ReferenceBandAnalyzer)
    schema=study.ReferenceBandSchema.parse(study.read(Path(p['parent'])/'schema.json'));rows={}
    for role,name in (('fit','training.npz'),('validation','development.npz')):
        fine=np.load(parent/name);coarse=[];indices=[2+best['geometry']*20+d*4+best['mix'] for d in range(1,5)]
        for wave in waves:
            losses=[]
            for note in p['track']['notes']:
                if note['index'] not in p['roles'][role]:continue
                sl=slice(note['start_frame'],note['start_frame']+note['duration_frames'])
                result=analyzer.compare_samples(stems['reference'][sl],wave[sl],sample_rate=24000,schema=schema)
                losses.append(sum(b['squaredDiscrepancy'] for b in result['bands'])/result['reference']['totalPower'])
            coarse.append(float(np.mean(losses)))
        rows[role]=dict(coarseDirectionErrors=(100*np.sqrt(coarse)).tolist(),fineDirectionErrors=(100*np.sqrt(fine['loss'][indices])).tolist(),coarseMeanError=float(100*np.sqrt(np.mean(coarse))),fineMeanError=float(100*np.sqrt(fine['loss'][indices].mean())))
    save(out/'mesh-score-sensitivity.json',dict(geometry=geometry,mix=best['mix'],rows=rows,qualification='Post hoc numerical sensitivity of the frozen winner only. Same16level reduction, four receivers, controls, assembly, calibration, reference partition and equal-note scoring. Coarse1.8mm versus fine1.35mm. No reselection; not a statistical confidence interval.'))


def run(parent,out):
    if out.exists():raise ValueError('Preserve report attempts')
    p=study.prior.protocol(parent,False);study.coupling.verify(parent,'pilot-complete.json')
    out.mkdir(parents=True);hz=np.geomspace(30,900,400)
    nominal=study.parse_body(study.read(parent/'pilot-nominal-body.json'))
    paths=list(parent.glob('pilot-*-body.json'));pins={str(path.resolve()):digest(path) for path in paths}
    pins[str((parent/'protocol.json').resolve())]=digest(parent/'protocol.json')
    rows=[]
    for path in paths:
        body=study.parse_body(study.read(path));case=path.stem.removeprefix('pilot-').removesuffix('-body');items=[]
        for i,receiver in enumerate(p['receivers'][1:]):
            baseline=nominal.transfer(hz,receiver)
            both=body.transfer(hz,receiver)
            mechanics=body.transfer(hz,receiver,nominal.positions)
            propagation=nominal.transfer(hz,receiver,body.positions)
            den=np.linalg.norm(baseline)
            items.append(dict(scenario=i,mechanicsRelative=float(np.linalg.norm(mechanics-baseline)/den),propagationRelative=float(np.linalg.norm(propagation-baseline)/den),bothRelative=float(np.linalg.norm(both-baseline)/den),
                baselineReal=baseline.real.tolist(),baselineImag=baseline.imag.tolist(),mechanicsReal=mechanics.real.tolist(),mechanicsImag=mechanics.imag.tolist(),propagationReal=propagation.real.tolist(),propagationImag=propagation.imag.tolist(),bothReal=both.real.tolist(),bothImag=both.imag.tolist()))
        rows.append(dict(case=case,scenarios=items))
    save(out/'decomposition.json',dict(frequencyHz=hz.tolist(),rows=rows,qualification='Report-only hybrids at fixed primary pilot cases. Mechanics includes regional volume-observation changes. Propagation changes only patch positions. Same-index patches map corresponding regions; neither hybrid is a constructed violin. Relative complex transfer change, not recording error.'))
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    chosen=[r for r in rows if r['case']!='nominal'];names=[r['case'] for r in chosen];fig,ax=plt.subplots(figsize=(12,6));x=np.arange(len(names))
    for shift,key,label in ((-.25,'mechanicsRelative','Mechanics / regional motion'),(0,'propagationRelative','Propagation positions'),(.25,'bothRelative','Both')):
        values=[100*np.mean([v[key] for v in r['scenarios']]) for r in chosen];ax.bar(x+shift,values,width=.25,label=label)
    ax.set_xticks(x,names,rotation=35,ha='right');ax.set_ylabel('Mean relative complex-transfer change (%)');ax.set_title('One-axis extrema: mechanics versus propagation · 30–900 Hz\nEqual mean of four receiver scenarios; changes are not additive or recording error');ax.legend();fig.tight_layout();fig.savefig(out/'mechanics-vs-propagation.png',dpi=150);plt.close(fig)
    if (parent/'report.json').exists():
        study.coupling.verify(parent,'evaluated-complete.json');report=study.read(parent/'report.json');frozen=study.read(parent/'frozen.json');train=np.load(parent/'training.npz');dev=np.load(parent/'development.npz')
        for n in ('report.json','frozen.json','training.npz','development.npz'):pins[str((parent/n).resolve())]=digest(parent/n)
        best=frozen['bestGeometry'];summary={}
        if best is not None:
            mix=best['mix'];ids=np.array([[2+i*20+d*4+mix for d in range(1,5)] for i in range(len(p['geometries']))])
            losses=train['loss'][ids].mean(axis=1);near=np.where(losses<=best['loss']*1.05)[0];parameters=np.array([[g[k] for k in study.AXIS_KEYS] for g in p['geometries']])
            summary=dict(fixedMix=mix,nearOptimalGeometryCount=len(near),nearGeometryIds=near.tolist(),ranges={k:[float(parameters[near,j].min()),float(parameters[near,j].max())] if len(near) else None for j,k in enumerate(study.AXIS_KEYS)},
                allGridRanges={k:[float(parameters[:,j].min()),float(parameters[:,j].max())] for j,k in enumerate(study.AXIS_KEYS)},
                qualification='Training-only5%relative squaredloss neighborhood at one fixed assembly. Other neighborhood points have not all passed finalist transfer/numerical gates. Correlations in a small discrete grid do not establish a maker optimum or causal tradeoff.')
            deviations=parameters[near].std(axis=0) if len(near) else np.zeros(5)
            varying=np.where(deviations>1e-12)[0]
            summary['varyingAxes']=[study.AXIS_KEYS[i] for i in varying]
            summary['correlation']=np.corrcoef(parameters[near][:,varying].T).tolist() if len(near)>2 and len(varying)>1 else None
            note_loss=dev['notes'][ids[best['geometry']]].mean(axis=0);baseline=dev['notes'][0]
            summary['selectedNotesImproved']=int(np.sum(note_loss<baseline-1e-12));summary['selectedNotesRegressed']=int(np.sum(note_loss>baseline+1e-12))
            fig,axes=plt.subplots(1,2,figsize=(12,5))
            for ax,y,name in zip(axes,(2,4),('Uniform top thickness','Rib depth')):
                sc=ax.scatter(parameters[:,0]*1000,parameters[:,y]*1000,c=100*np.sqrt(losses),s=20,alpha=.3)
                ax.scatter(parameters[near,0]*1000,parameters[near,y]*1000,facecolors='none',edgecolors='black',s=70,label='Within5%squaredloss')
                ax.set(xlabel='Body length (mm)',ylabel=name+' (mm)',title='Projection; other dimensions overlap');ax.legend(fontsize=8);fig.colorbar(sc,ax=ax,label='Training scenario-mean error (%)')
            fig.tight_layout();fig.savefig(out/'near-optimal-region.png',dpi=150);plt.close(fig)
        save(out/'solution-region.json',summary)
    propagation_accuracy(parent,p,out,pins)
    timbre_diagnostics(parent,p,out,pins)
    mesh_score_sensitivity(parent,p,out,pins)
    source=Path(__file__);(out/source.name).write_bytes(source.read_bytes())
    save(out/'manifest.json',dict(inputs=pins,sourceHash=digest(source),files={f.name:digest(f) for f in out.iterdir()}))
    for n,h in pins.items():
        if digest(Path(n))!=h:raise ValueError('Input changed during reporting')
    print(out)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('parent',type=Path);p.add_argument('out',type=Path);a=p.parse_args();run(a.parent,a.out)


if __name__=='__main__':main()
