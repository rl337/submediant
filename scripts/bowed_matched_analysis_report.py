"""Frozen matched-analysis comparisons, quality strata, residuals and auditions."""
from pathlib import Path
import numpy as np
from scripts.bowed_matched_analysis import protocol,control_data,frozen,MatchedProbe,arms_for,read,save,digest,source,layers,canonical_json,notes_for,studio_replay,DYNAMICS

def collect(out):
    manifest=read(out/'analysis-complete.json');assert manifest['frozenHash']==digest(out/'frozen.json');rows=[]
    for entry in manifest['index']:
        assert digest(out/entry['path'])==entry['sha256'];rows.append(read(out/entry['path']))
    return rows

def summarize(out,p,rows):
    summaries=[];residuals=[];contrasts=[]
    for fam in p['candidates']:
        for src in ('iowa','tinysol'):
            for role in ('training','nontraining'):
                group=[r for r in rows if r['source']['family']==fam and r['source']['source']==src and (r['source']['role']=='train')==(role=='training')]
                for processed in (False,True):
                    for quality in ('all','tracked','fallback'):
                        rr=[r for r in group if (not source.clean(r))==processed and (quality=='all' or r['pitchStatus']==quality)]
                        if not rr:continue
                        for arm in rr[0]['arms']:
                            for condition in ('flat','matched'):
                                mm={r['key']:r['cells'][f"{r['arms'][arm]}-{condition}"] for r in rr}
                                values=list(mm.values());sens=[v['trajectoryMaskScore'] for v in values if v['trajectoryMaskScore'] is not None]
                                summaries.append(dict(family=fam,source=src,role=role,processed=processed,quality=quality,arm=arm,condition=condition,clips=len(rr),score=source.score(rr,mm),medianFineShapeError=float(np.median([v['fineShapeErrorPercent'] for v in values])),medianTrajectoryMaskScore=float(np.median(sens)) if sens else None))
                        for label in ('baseline-flat','baseline-matched','old-matched','new-matched'):
                            records=[]
                            for r in rr:
                                arm='baseline' if label.startswith('baseline') else r['primaryOld'] if label.startswith('old') else r['primaryNew'];condition='flat' if label.endswith('flat') else 'matched';records.append(r['detailed'][f"{r['arms'][arm]}-{condition}"])
                            harmonics=[]
                            for h in range(16):
                                vals=[d['harmonics'][h]['deltaDb'] for d in records if d['harmonics'][h]['deltaDb'] is not None]
                                harmonics.append(dict(harmonic=h+1,eligible=len(vals),medianDeltaDb=float(np.median(vals)) if vals else None,belowMinus3Fraction=float(np.mean(np.array(vals)<-3)) if vals else None))
                            movement={name:float(np.median([d['movement'][name] for d in records if d['movement'][name] is not None])) for name in ('envelopeShapeDbRmse','pitchTrajectoryCentsRmse') if any(d['movement'][name] is not None for d in records)}
                            residuals.append(dict(family=fam,source=src,role=role,processed=processed,quality=quality,arm=label,clips=len(rr),medianFineShapeError=float(np.median([d['shapeErrorPercent'] for d in records])),medianBodyRemovalDelta=float(np.median([d['bodyDisabledShapeError']-d['shapeErrorPercent'] for d in records])),harmonics=harmonics,movement=movement,
                                absoluteErrorContributions=np.median([d['absolute']['squaredShapeError'] for d in records],axis=0).tolist(),absoluteEdges=records[0]['absolute']['edgesHz'],
                                attackMedian=float(np.median([d['events'][0]['shapeErrorPercent'] for d in records if d['events'][0]['shapeErrorPercent'] is not None])),interiorMedian=float(np.median([d['events'][1]['shapeErrorPercent'] for d in records if d['events'][1]['shapeErrorPercent'] is not None]))))
            rr=[r for r in rows if r['source']['family']==fam and r['source']['source']==src and r['key'] in p['evaluation']]
            groups=source.triples(rr)
            if not groups:continue
            for quality in ('all','tracked','fallback'):
                gg=[g for g in groups if quality=='all' or (all(r['pitchStatus']=='tracked' for r in g.values()))==(quality=='tracked')]
                if not gg:continue
                for arm in gg[0]['mf']['arms']:
                    for condition in ('flat','matched'):
                        pairs=[]
                        for g in gg:
                            pp,ff=[g[d]['cells'][f"{g[d]['arms'][arm]}-{condition}"] for d in ('pp','ff')];pairs.append(dict(key=g['mf']['key'],reference=100*(ff['referenceUpperShare']-pp['referenceUpperShare']),model=100*(ff['upperShare']-pp['upperShare'])))
                        contrasts.append(dict(family=fam,quality=quality,arm=arm,condition=condition,groups=len(pairs),medianReference=float(np.median([v['reference'] for v in pairs])),medianModel=float(np.median([v['model'] for v in pairs])),medianAbsoluteError=float(np.median([abs(v['reference']-v['model']) for v in pairs])),pairs=pairs))
    save(out/'summary.json',dict(scores=summaries,residuals=residuals,contrasts=contrasts,counts=dict(corpus=len(rows),selectionRows=len(p['train']),nontrainingRows=len(p['evaluation']),unselectedTrainingRows=sum(r['source']['role']=='train' and r['key'] not in p['train'] for r in rows),pitchTracked=sum(r['pitchStatus']=='tracked' for r in rows))))
    return summaries,contrasts

def audition(out,p,selected,data):
    import soundfile as sf
    parent=Path(p['parent']);rows={r['key']:r for r in read(parent/'samples.json')['rows']};inv=read(parent/'protocol.json')['inventory'];probe=MatchedProbe(data);folder=out/'auditions';folder.mkdir();reports=[]
    class Tiny(source.SourceResponseConfig):
        def get_block_options(self):return source.BlockOptions(137)
        def get_bowed_interpretation_options(self):return source.BowedInterpretationOptions(amplitude_shape=source.BowAmplitudeShape.flat(),performance_mode=source.PerformanceMode.NON_EXPRESSIVE)
    for fam,groups in p['auditions'].items():
        for register,keys in zip(('low','middle','high'),groups):
            audio={};gains={};parity=[]
            for dyn,key in keys.items():
                r=rows[key];x,_=source.load(r['source'],inv[key]);audio['reference-'+dyn],gains['reference-'+dyn]=layers.rms_match(x);arms=arms_for(p,selected,r)
                for label,arm in (('baseline','baseline'),('old','old-layer-independent'),('new','new-layer-independent')):
                    model=source.SourceResponseModel.parse(canonical_json(p['candidates'][fam][arms[arm]]));native,d,_=probe.outputs(r,model,True,36000);y=native['out'];name=label+'-'+dyn;audio[name],gains[name]=layers.rms_match(y)
                    if register=='middle':
                        notes=notes_for(r,data[key]['observation']['notes'][0],'both');np.testing.assert_array_equal(y,studio_replay(d,notes,36000,Tiny,folder));np.testing.assert_array_equal(y,probe.render(r,source.SourceResponseModel.parse(canonical_json(model.payload())),36000));parity.append(name)
            order=[f'{arm}-{dyn}' for arm in ('reference','baseline','old','new') for dyn in DYNAMICS];headroom=min(1.,.9/max(float(abs(v).max()) for v in audio.values()));sf.write(folder/f'{fam}-{register}.wav',np.concatenate([v for name in order for v in (audio[name]*headroom,np.zeros(6000))]),24000,subtype='PCM_24')
            reports.append(dict(family=fam,register=register,keys=keys,order=order,gains=gains,commonHeadroom=headroom,exactBlock137AndJsonReplay=parity,pitchStatus={dyn:data[key]['observation']['notes'][0]['evidence']['pitch']['status'] for dyn,key in keys.items()},nativeEndpointPeak=max(float(abs(audio[n][-240:]).max()*headroom) for n in audio if not n.startswith('reference'))))
    save(folder/'report.json',dict(tracks=reports,interpretation='Same-reference reconstruction and RMSlevelmatching, not equalperceivedloudness or predictedperformance. Reference1s,native1.5s.'))

def plot(out,scores,contrasts):
    from unchartable import Chart, Series
    from submediant.report_charts import save_report
    charts = []
    for family in ('violin', 'viola', 'cello'):
        values = tuple(next(s['score'] for s in scores if s['family']==family
                            and s['source']=='tinysol' and s['role']=='nontraining'
                            and not s['processed'] and s['quality']=='all'
                            and s['arm']==arm and s['condition']==condition)
                       for arm, condition in (('old-layer-independent','flat'),
                           ('old-layer-independent','matched'), ('new-layer-independent','flat'),
                           ('new-layer-independent','matched')))
        charts.append(Chart(('Old flat', 'Old matched', 'Refit flat', 'Refit matched'),
                            (Series('Distance', values),), title=family,
                            y_label='Spectral distance (lower better)'))
    save_report(out/'performance-factorial.png', charts, columns=3,
                title='Independent dynamic layers',
                caption='Same nontraining recordings; fixed scoring masks')

def run(out):
    p=protocol(out);selected=frozen(out);data=control_data(out);rows=collect(out);scores,contrasts=summarize(out,p,rows);plot(out,scores,contrasts);audition(out,p,selected,data)
    folder=out/'models';folder.mkdir()
    for fam,groups in selected.items():
        for group,arms in groups.items():
            for arm,choice in arms.items():save(folder/f'{fam}-{group}-{arm}.json',choice['model'])
    protocol(out);control_data(out);frozen(out);save(out/'complete.json',{str(f.relative_to(out)):digest(f) for f in sorted(out.rglob('*')) if f.is_file()});print('Completed matched analysis',out,flush=True)
