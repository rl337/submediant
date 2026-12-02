"""Many-recording bowed resonance diagnostics; no fitting or instrument promotion."""
import argparse,json,zipfile,time
from pathlib import Path
from dataclasses import replace,asdict
from hashlib import sha256
from collections import defaultdict
import numpy as np
from pyiv import get_injector
from scripts.urmp_phrase_study import save,digest
from scripts.expanded_bowed_study import load,probe_note
from scripts.bowed_pulse_audition import PulseStudyConfig
from scripts.bowed_texture_study import audit as audit_texture
from scripts.physical_modeler import snapshot
from submediant.bowed_resonance_diagnostics import ResonanceAnalyzer,ResonanceConfig,ABSOLUTE_EDGES
from submediant.bowed_contact import parse_contact_candidate
from submediant.bowed_physics import definition
from submediant.bowed_dsp import BowedInstrumentFactory
from submediant.bowed_performance import BowedPerformer,BowedInterpretationOptions
from submediant.bowed_amplitude import BowAmplitudeShape
from submediant.performance_model import BendPoint
from submediant.phrase_directions import BeatClock,PerformanceMode
from submediant.instrument_description import canonical_json

class StudyConfig(ResonanceConfig,PulseStudyConfig):pass

def read(path):return json.loads(path.read_text())

def prepare(corpus,texture,out):
    if out.exists():raise ValueError('Preserve existing experiment directories')
    corpus=corpus.resolve();texture=texture.resolve();out=out.resolve()
    completed=read(corpus/'complete.json')
    for name in ('analysis','frozen','protocol'):
        if digest(corpus/(name+'.json'))!=completed[name+'_sha256']:raise ValueError('Corpus parent changed')
    audit_texture(texture)
    rows=[r for r in read(corpus/'analysis.json')['rows'] if r['source']['articulation']=='arco']
    assert len({r['source']['key'] for r in rows})==len(rows)
    assert all(r['source']['role'] in ('train','development','evaluation') for r in rows)
    inv=read(corpus/'evaluation-inventory.json');seeds={t['family']:t['seed_model'] for t in read(texture/'protocol.json')['tracks']}
    pins={str(p):digest(p) for p in (corpus/'complete.json',corpus/'analysis.json',corpus/'protocol.json',corpus/'evaluation-inventory.json',texture/'protocol.json',texture/'complete.json')}
    for r in rows:pins[inv[r['source']['key']]['path']]=inv[r['source']['key']]['sha256']
    out.mkdir(parents=True);files=snapshot()
    with zipfile.ZipFile(out/'source.zip','x',zipfile.ZIP_DEFLATED) as z:
        for name,data in files.items():z.writestr(name,data)
    a=get_injector(StudyConfig()).inject(ResonanceAnalyzer)
    save(out/'protocol.json',dict(corpus=str(corpus),texture=str(texture),inputs=pins,rows=rows,inventory=inv,seeds=seeds,options=asdict(a.options),absoluteEdgesHz=ABSOLUTE_EDGES,
        source_sha256={n:sha256(d).hexdigest() for n,d in files.items()},source_zip_sha256=digest(out/'source.zip'),
        roles='All previously qualified arco observations from prior exposed train/development/evaluation rows. Reserved files unopened. No fitting, target selection or promotion.',
        pitch='Existing qualified measured F0 applied as constant bend; no waveform retiming. Common paired harmonic masks cover both F0 ranges with same resolution allowance.',
        levels='Primary sustained mean spectra normalized separately to unit total power (shape only). Raw RMS ratio retained. Event views have one fixed whole-observation RMS gain; frame-normalized shape separately labeled.',
        body='Native final-sum body stem subtracted without rerender; sum parity asserted. Fixed whole-observation gain and independently normalized shape both reported. Does not test adding alternative resonances.',
        sourceControls='Keep family/source/dynamic/string/processing separate. TinySOL pp/mf/ff only exact pitch,string,instance,technique,processing matched. Iowa/TinySOL samefamily/pitch/string/ff reference-reference control; no universal irreducible error floor.',
        limits=['Recordings are not independent specimens. TinySOL instance ID encodes played string, not specimen.','Iowa ff-only versus TinySOL pp/mf/ff; pressure/speed/position unknown.','Stereo averaging follows historical preprocessing; recording-chain effects unresolved.',
            'No physical causal identification from spectral consistency alone. Full body-disabled contrasts concern only implemented graph.','URMP event attribution is limited to3previous phrases; spectral bite proxy is circular evidence, not measured bow force.',
            'No isolated-note release inference: one-second observed onset/interior support only.'],
        licensing='Previously acquired Iowa permission statement, TinySOL CC BY4.0, URMP CC0 retained in parent evidence; no raw corpus redistribution or new licensing inference.'))
    save(out/'registered.json',dict(protocol_sha256=digest(out/'protocol.json')));print('Registered',len(rows),'arco recordings',flush=True)

def protocol(out):
    p=read(out/'protocol.json');assert digest(out/'protocol.json')==read(out/'registered.json')['protocol_sha256'];return p

def analyze(out):
    p=protocol(out);require_new=out/'samples-complete.json'
    if require_new.exists():raise ValueError('Preserve completed sample analysis')
    inj=get_injector(StudyConfig());a=inj.inject(ResonanceAnalyzer);factory=inj.inject(BowedInstrumentFactory)
    options=BowedInterpretationOptions(amplitude_shape=BowAmplitudeShape.flat(),performance_mode=PerformanceMode.NON_EXPRESSIVE)
    performer=BowedPerformer(options);models={f:parse_contact_candidate(canonical_json(m)) for f,m in p['seeds'].items()}
    folder=out/'samples';folder.mkdir();results=[];began=time.monotonic()
    for index,prior in enumerate(p['rows']):
        row=prior['source'];x,meta=load(row,p['inventory'][row['key']]);assert meta['onset_frame']==prior['preprocessing']['onset_frame'] and abs(meta['f0']-prior['preprocessing']['f0'])<1e-8
        model=models[row['family']];d=definition(model);bend=float(12*np.log2(meta['f0']/(440*2**((row['pitch']-69)/12))));assert abs(bend)<=.5
        note=replace(probe_note(row),bends=(BendPoint(0,bend),));resolved=performer.resolve(d,(note,),(),BeatClock(120))
        native=factory.create(d).process(resolved,{},24000).outputs;y=native['out'];level=d.level.as_dsp_float();body=native['body']*level
        np.testing.assert_allclose(y,level*(native['pitched']+native['body']+native['bite']),rtol=0,atol=2e-14)
        f0_range=(min(*meta['pitch_windows'],meta['f0']),max(*meta['pitch_windows'],meta['f0']))
        report=a.compare(x,y,f0_range,meta['f0']);removed=a.compare(x,y-body,f0_range,meta['f0'])
        # Equal whole-note scalar for full and body-disabled fixed-gain intervention.
        gain=float(np.sqrt(np.mean(x*x)/np.mean(y*y)));rp=a.mean_spectrum(x);mp=a.mean_spectrum(y)*gain**2;bp=a.mean_spectrum(y-body)*gain**2
        fixed=lambda q:100*float(np.sqrt(((np.sqrt(rp)-np.sqrt(q))**2).sum()/rp.sum()))
        report['bodyDisabled']=dict(shapeErrorPercent=removed['shapeErrorPercent'],fixedGainErrorPercent=fixed(bp),originalFixedGainErrorPercent=fixed(mp),wholeNoteGain=gain,
            bodyToOutputRms=float(np.sqrt(np.mean(body*body)/np.mean(y*y))),qualification='Correlated stem RMS ratio is not an energy fraction.')
        report['events']=a.events(x,y,[(0,2400,'attack'),(3600,21600,'interior')])
        name=f'{index:04d}';np.savez_compressed(folder/(name+'.npz'),reference=rp,model=a.mean_spectrum(y),bodyDisabled=a.mean_spectrum(y-body))
        entry=dict(index=index,key=row['key'],source=row,preprocessing=meta,pitchCorrectionSemitones=bend,modelId=model.identity,report=report)
        save(folder/(name+'.json'),entry);results.append(entry)
        if (index+1)%75==0:print('Analyzed',index+1,'/',len(p['rows']),'in',round(time.monotonic()-began,1),'seconds',flush=True)
    save(out/'samples.json',dict(rows=results));save(require_new,dict(samples_sha256=digest(out/'samples.json'),files={str(f.relative_to(out)):digest(f) for f in sorted(folder.iterdir())},seconds=time.monotonic()-began))
    print('Sample analysis complete',len(results),flush=True)

def summarize(out):
    p=protocol(out);rows=read(out/'samples.json')['rows'];groups=defaultdict(list)
    for r in rows:groups[(r['source']['family'],r['source']['source'])].append(r)
    summaries=[]
    for (family,source),rr in sorted(groups.items()):
        bands=[]
        for i,(lo,hi) in enumerate(zip(ABSOLUTE_EDGES,ABSOLUTE_EDGES[1:])):
            eligible=[r for r in rr if r['report']['absolute']['deltaDb'][i] is not None]
            vals=[r['report']['absolute']['deltaDb'][i] for r in eligible]
            bands.append(dict(lowHz=lo,highHz=hi,recordings=len(vals),medianDeltaDb=float(np.median(vals)) if vals else None,
                deficitFraction=float(np.mean(np.array(vals)<-1)) if vals else None,excessFraction=float(np.mean(np.array(vals)>1)) if vals else None,
                medianReferenceShare=float(np.median([r['report']['absolute']['referenceShares'][i] for r in rr])),
                medianErrorContribution=float(np.median([r['report']['absolute']['squaredShapeError'][i] for r in rr]))))
        harms=[]
        for h in range(16):
            vals=[r['report']['harmonics'][h]['deltaDb'] for r in rr if r['report']['harmonics'][h]['deltaDb'] is not None]
            harms.append(dict(harmonic=h+1,recordings=len(vals),medianDeltaDb=float(np.median(vals)) if vals else None,deficitFraction=float(np.mean(np.array(vals)<-1)) if vals else None,excessFraction=float(np.mean(np.array(vals)>1)) if vals else None))
        events=[r['report']['events'] for r in rr];pairs=[(e[0]['shapeErrorPercent'],e[1]['shapeErrorPercent']) for e in events if all(v.get('shapeErrorPercent') is not None for v in e)]
        summary=dict(family=family,source=source,recordings=len(rr),pitches=sorted({r['source']['pitch'] for r in rr}),shapeErrorMedian=float(np.median([r['report']['shapeErrorPercent'] for r in rr])),
            attackMedian=float(np.median([a for a,b in pairs])),interiorMedian=float(np.median([b for a,b in pairs])),attackWorseFraction=float(np.mean([a>b for a,b in pairs])),
            bodyRemovalShapeDeltaMedian=float(np.median([r['report']['bodyDisabled']['shapeErrorPercent']-r['report']['shapeErrorPercent'] for r in rr])),
            bodyRemovalFixedDeltaMedian=float(np.median([r['report']['bodyDisabled']['fixedGainErrorPercent']-r['report']['bodyDisabled']['originalFixedGainErrorPercent'] for r in rr])),bands=bands,harmonics=harms)
        summaries.append(summary);print(family,source,'n',len(rr),'sustain',round(summary['shapeErrorMedian'],2),'attack/interior',round(summary['attackMedian'],2),round(summary['interiorMedian'],2),'body removal',round(summary['bodyRemovalShapeDeltaMedian'],3),flush=True)
    # Exact dynamic matches; do not treat TinySOL instance as a specimen identifier.
    matched=defaultdict(dict)
    for r in rows:
        s=r['source'];m=s.get('source_metadata',{})
        if s['source']!='tinysol':continue
        key=(s['family'],s['pitch'],s['physical_string'],m.get('Instance ID'),m.get('Technique (abbr.)'),m.get('Needed digital retuning'))
        if s['dynamic'] in matched[key]:raise ValueError('Ambiguous dynamic pairing')
        matched[key][s['dynamic']]=r
    dynamics=[]
    for key,arms in matched.items():
        if set(arms)!={'pp','mf','ff'}:continue
        def high(r,arm):return r['report']['above4F0'][arm]
        dynamics.append(dict(family=key[0],pitch=key[1],string=key[2],instance=key[3],technique=key[4],retuned=key[5],keys={d:r['key'] for d,r in arms.items()},
            referenceFfMinusPp=high(arms['ff'],'reference')-high(arms['pp'],'reference'),modelFfMinusPp=high(arms['ff'],'model')-high(arms['pp'],'model')))
    save(out/'summary.json',dict(groups=summaries,dynamicMatches=dynamics,unmatchedDynamicGroups=len(matched)-len(dynamics)))
    plot(out,summaries,dynamics)

def plot(out,summaries,dynamics):
    from unchartable import Chart, Series, Axis, Scale
    from submediant.report_charts import save_report
    charts = []
    for family in ('violin', 'viola', 'cello'):
        groups = [r for r in summaries if r['family']==family]
        for field, title, xlabel in (('bands', family+' sustained shape', 'Absolute frequency (Hz)'),
                                     ('harmonics', family+' paired pitch masks', 'Harmonic order')):
            if not groups:
                raise ValueError('No resonance observations for '+family)
            coordinates = lambda r: (tuple(float(np.sqrt(max(v['lowHz'],40)*v['highHz'])) for v in r[field])
                                     if field=='bands' else tuple(range(1,len(r[field])+1)))
            x = coordinates(groups[0])
            if any(coordinates(r)!=x for r in groups):
                raise ValueError('Source comparisons require matching frequency coordinates')
            series = tuple(Series(f"{r['source']} n={r['recordings']}",
                                  tuple(v['medianDeltaDb'] if v['recordings']>=10 else None for v in r[field]))
                           for r in groups)
            charts.append(Chart(tuple(str(v) for v in x), series, kind='line', x_values=x,
                                x_axis=Axis(Scale('log' if field=='bands' else 'linear')),
                                title=title, x_label=xlabel, y_label='Model/reference shape (dB)'))
    save_report(out/'persistent-shape.png', charts, columns=2,
                title='Sustained shape, source-separated',
                caption='Only bands with at least 10 supported recordings are plotted; missing values remain gaps.')

def finalize(out):
    p=protocol(out)
    for path,h in p['inputs'].items():
        if digest(Path(path))!=h:raise ValueError('Input changed: '+path)
    complete=read(out/'samples-complete.json')
    assert digest(out/'samples.json')==complete['samples_sha256']
    for path,h in complete['files'].items():assert digest(out/path)==h
    assert (out/'summary.json').exists() and (out/'persistent-shape.png').exists()
    save(out/'complete.json',{str(f.relative_to(out)):digest(f) for f in sorted(out.rglob('*')) if f.is_file()})
    audit(out)

def audit(out):
    for path,h in read(out/'complete.json').items():
        if digest(out/path)!=h:raise ValueError('Artifact changed: '+path)
    p=read(out/'protocol.json')
    if (out/'registered.json').exists():assert digest(out/'protocol.json')==read(out/'registered.json')['protocol_sha256']
    for path,h in p.get('inputs',{}).items():
        if digest(Path(path))!=h:raise ValueError('Input changed: '+path)
    if 'samples_complete_sha256' in p:
        parent=Path(p['parent']);assert digest(parent/'samples-complete.json')==p['samples_complete_sha256']
        manifest=read(parent/'samples-complete.json');assert digest(parent/'samples.json')==manifest['samples_sha256']
        for path,h in manifest['files'].items():assert digest(parent/path)==h
    with zipfile.ZipFile(out/'source.zip') as archive:
        for name,h in p['source_sha256'].items():assert sha256(archive.read(name)).hexdigest()==h
    print('Verified',out,flush=True)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='action',required=True)
    a=s.add_parser('prepare');a.add_argument('corpus',type=Path);a.add_argument('texture',type=Path);a.add_argument('output',type=Path)
    for name in ('analyze','summarize','finalize','audit'):
        a=s.add_parser(name);a.add_argument('output',type=Path)
    a=s.add_parser('match');a.add_argument('study',type=Path);a.add_argument('output',type=Path)
    a=s.add_parser('events')
    for name in ('bands','texture','bites','output'):a.add_argument(name,type=Path)
    a=s.add_parser('findings')
    for name in ('many','matched','events','output'):a.add_argument(name,type=Path)
    a=s.add_parser('sensitivity')
    for name in ('study','matched','output'):a.add_argument(name,type=Path)
    a=p.parse_args(argv)
    if a.action=='prepare':prepare(a.corpus,a.texture,a.output)
    elif a.action=='analyze':analyze(a.output)
    elif a.action=='summarize':summarize(a.output)
    elif a.action=='finalize':finalize(a.output)
    elif a.action=='audit':audit(a.output)
    elif a.action=='match':
        from scripts.matched_bowed_reference_study import run
        run(a.study,a.output)
    elif a.action=='sensitivity':
        from scripts.bowed_resonance_sensitivity import run
        run(a.study,a.matched,a.output)
    elif a.action=='findings':
        from scripts.bowed_resonance_findings import run
        run(a.many,a.matched,a.events,a.output)
    else:
        from scripts.bowed_resonance_events import run
        run(a.bands,a.texture,a.bites,a.output)
if __name__=='__main__':main()
