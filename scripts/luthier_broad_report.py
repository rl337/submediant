"""Report frozen broad mechanism results without refitting or reselection."""
import argparse
from pathlib import Path
from html import escape
import json
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'src')]
from scripts import luthier_broad_study as study
from scripts.urmp_phrase_study import save, digest

def run(parent,out):
    if out.exists():raise ValueError('Preserve reports; use a new output directory')
    study.protocol(parent);study.prior.verify(parent)
    p=study.read(parent/'protocol.json');tracks=study.read(parent/'frozen-tracks.json')
    crossed=study.read(parent/'frozen-cross.json');evaluation=study.read(parent/'evaluation.json')
    sensitivity=study.read(parent/'joint-sensitivity.json');prep=study.read(Path(p['prepared'])/'preparation.json')
    rows={r['index']:r for r in prep['records']};pairids=evaluation['pairs']
    reference=np.array([rows[i]['evidence']['referenceLoss'] for i in pairids])
    benchmark=float(100*np.sqrt(np.mean([reference[[j for j,i in enumerate(pairids) if rows[i]['pitch']==pitch]].mean() for pitch in sorted({rows[i]['pitch'] for i in pairids})])))
    selected={}
    for source,arm in crossed['selections'].items():
        body=arm['body']
        if body=='baseline':geometry=dict(length=.355,width=.16,top=.0028,back=.0035,depth=.03,post=60000.,damping=.04)
        else:
            gi,vi=map(int,body.split('-'));geometry={**p['geometries'][gi],**p['bodyVariants'][vi]}
        model=p['excitation'][arm['excitation']]
        selected[source]=dict(body=geometry,excitation={k:model[k] for k in ('bow_fraction','contact_width','rolloff','damping','scale_position','scale_width')})
    per_pair={}
    for name,arm in evaluation['arms'].items():
        loss=np.array(arm['loss']);base=np.array(evaluation['arms']['baseline']['loss'])
        per_pair[name]={source:dict(improvesBaseline=int(np.sum(loss[:,s]<base[:,s])),beatsPairedReference=int(np.sum(loss[:,s]<reference)),pairs=len(pairids)) for s,source in enumerate(study.SOURCES)}
    correlations={}
    for name,r in sensitivity['reports'].items():
        correlations[name]={}
        for source,v in r['sources'].items():
            matrix=np.array(v['columnCosine']);pairs=[]
            for i in range(len(matrix)):
                for j in range(i+1,len(matrix)):
                    if abs(matrix[i,j])>=.95:pairs.append(dict(parameters=[sensitivity['parameterOrder'][i],sensitivity['parameterOrder'][j]],cosine=float(matrix[i,j])))
            correlations[name][source]=dict(rank=v['relativeRankAtOnePerThousand'],singularValues=v['singularValues'],nearCollinear=pairs)
    fullband={}
    details=study.read(parent/'diagnostics.json')
    for owner in ('iowa','tinysol','pooled'):
        fullband[owner]={}
        for source in study.SOURCES:
            cells=[r for r in details if r['owner']==owner and r['source']==source];losses={};ratios=[]
            for r in cells:
                a=np.array([b['referencePower'] for b in r['percentile']['bands']]);b=np.array([b['predictedPower'] for b in r['percentile']['bands']])
                ratios.append(float(b.sum()/a.sum()));loss=float(.5*np.sum((np.sqrt(a/a.sum())-np.sqrt(b/b.sum()))**2))
                losses.setdefault(r['pair'],[]).append(loss)
            pitches=sorted({rows[i]['pitch'] for i in losses})
            mean=np.mean([np.mean([np.mean(v) for i,v in losses.items() if rows[i]['pitch']==pitch]) for pitch in pitches])
            fullband[owner][source]=dict(percentileShapeDistance=float(100*np.sqrt(mean)),medianUncalibratedPowerRatio=float(np.median(ratios)))
    # Report-only repeat of the motivating G3 note, with unchanged frozen arms.
    g3=next(r for r in prep['records'] if r['pitch']==55)
    probe=study.matched.MatchedProbe(study.matched.control_data(Path(p['controls'])))
    injector=study.get_injector(study.BroadSearchConfig());analyzer=injector.inject(study.BodyInferenceAnalyzer);renderer=injector.inject(study.BodyInferenceRenderer)
    body_payloads=study.read(parent/'selected-bodies.json');g3results={}
    with np.load(Path(p['prepared'])/f"pair-{g3['index']:03d}.npz") as arrays:
        for name in ('baseline','cross-iowa','cross-tinysol','cross-pooled'):
            arm=evaluation['arms'][name]['arm'];model=study.SourceResponseModel.parse(study.canonical_json(p['excitation'][arm['excitation']]))
            body=study.dimensions.parse_body(body_payloads[arm['body']]);kernel=renderer.kernel(body,study.dimensions.RECEIVERS[1:]);g3results[name]={}
            for s,(source,row) in enumerate(zip(study.SOURCES,g3['rows'])):
                native,d,_=probe.outputs(row,model);waves=renderer.render(native['pitched']*d.level.as_dsp_float(),kernel)
                shares=np.array([analyzer.vector(analyzer.spectra.mean_spectrum(w),arrays['mask_'+source])[0] for w in waves])
                g3results[name][source]=dict(meanHarmonicShares=shares.mean(axis=0).tolist(),distance=100*float(np.sqrt(np.mean([analyzer.loss(np.array(g3['evidence']['referenceVectors'][s]),v) for v in shares]))))
    g3report=dict(harmonics=[*g3['evidence']['harmonics'],'residual'],references=dict(zip(study.SOURCES,g3['evidence']['referenceVectors'])),
        arms=g3results,supplementalNativeRenders=probe.calls,qualification='Post-selection motivating-note diagnosis; unchanged frozen performance and candidate parameters;30–900Hz mean four observers. No reselection.')
    out.mkdir(parents=True)
    summary=dict(bodyPasses=tracks['bodyPasses'],bodyFailures=tracks['bodyFailures'],crossCombinations=crossed['combinations'],
        referenceBenchmark=benchmark,nontraining={k:v['distanceBySource'] for k,v in evaluation['arms'].items()},
        training={k:100*np.sqrt(v['trainingLoss']) for k,v in crossed['selections'].items()},selected=selected,
        perPair=per_pair,sensitivity=correlations,fullRangePercentileDiagnostics=fullband,g3=g3report,
        qualification='Previously exposed nontraining pitches; 30–900Hz pitch-balanced harmonic-envelope Hellinger distances, not physical error percentages. Full-range uncalibrated percentile diagnostics remain in parent. Numerical failures are exclusions, not acoustic rejection.')
    save(out/'summary.json',summary)
    save(out/'g3.json',g3report)
    plot(out, summary, benchmark)
    html='<!doctype html><meta charset="utf-8"><title>Luthier broad mechanism investigation</title><style>body{font:16px system-ui;max-width:1150px;margin:30px auto;padding:20px;line-height:1.5}img{width:100%}td,th{padding:8px;border-bottom:1px solid #ddd;text-align:left}pre{white-space:pre-wrap}</style><h1>Separate-source mechanism investigation</h1>'
    html+=f'<p>257 excitation candidates; {tracks["bodyPasses"]} numerically admitted and {tracks["bodyFailures"]} excluded body configurations; {crossed["combinations"]} crossed combinations. Four informative training pairs, ten previously examined nontraining pairs. No accepted instrument changed.</p><h2>Full-range percentile diagnostics</h2><p>Frozen reference-only partition. Above 900 Hz the body response is unsupported extrapolation. Power ratios are uncalibrated, not loudness matches.</p><pre>'+escape(json.dumps(fullband,indent=2))+'</pre><h2>Checked-band comparison</h2><img src="broad-results.png"><p>'+escape(summary['qualification'])+'</p><h2>Frozen parameter hypotheses</h2><pre>'+escape(json.dumps(selected,indent=2))+'</pre>'
    html+='<h2>Motivating G3 diagnosis</h2><pre>'+escape(json.dumps(g3report,indent=2))+'</pre><h2>Interpretation limits</h2><p>Contact parameters describe prescribed modal excitation, not a measured friction law. The body is a flat rectangular cut plate with one back mode and approximate free-field radiation. Dataset labels mix instrument, performer and recording setup. Local sensitivity covers eight parameters conditional on discrete top geometry, not uniqueness or uncertainty of recovered dimensions.</p><p><a href="summary.json">Exact results and sensitivity</a></p>'
    (out/'report.html').write_text(html)
    save(out/'manifest.json',dict(parentCompleteHash=digest(parent/'complete.json'),scriptHash=digest(Path(__file__)),outputs={f.name:digest(f) for f in out.iterdir() if f.is_file()}))
    print(json.dumps(summary,indent=2))

def plot(out, summary, benchmark):
    from unchartable import Chart, Series
    from submediant.report_charts import save_report
    names = ('baseline','excitation-iowa','body-iowa','cross-iowa','excitation-tinysol','body-tinysol','cross-tinysol','excitation-pooled','body-pooled','cross-pooled')
    chart = Chart(names, tuple(Series(source, tuple(summary['nontraining'][n][source] for n in names))
                               for source in study.SOURCES) +
                  (Series('Paired real references', (benchmark,)*len(names), kind='line', marker_radius=0),),
                  title='Separate-source fits and crossed mechanisms · 30–900 Hz',
                  y_label='Nontraining distance (0–100)')
    save_report(out/'broad-results.png', (chart,), panel_width=2200)

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    r=sub.add_parser('run');r.add_argument('study',type=Path);r.add_argument('output',type=Path)
    args=parser.parse_args(argv);run(args.study,args.output)

if __name__=='__main__':main()
