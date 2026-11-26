"""Pinned post-hoc stability and per-pair summaries; never reselect a model."""
import argparse
from pathlib import Path
from hashlib import sha256
import json
import math
import numpy as np
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'src')]


def read(path):return json.loads(path.read_text())
def digest(path):return sha256(path.read_bytes()).hexdigest()
def save(path,value):path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')


def run(parent,out):
    if out.exists():raise ValueError('Preserve report attempts')
    for name,value in read(parent/'complete.json').items():
        if digest(parent/name)!=value:raise ValueError('Completed study changed')
    names=['protocol.json','frozen.json','evaluation.json','mechanics.json','training.npz','cohort.json','complete.json']
    pins={str((parent/n).resolve()):digest(parent/n) for n in names};protocol=read(parent/'protocol.json');frozen=read(parent/'frozen.json');evaluation=read(parent/'evaluation.json');cohort=read(parent/'cohort.json');losses=np.load(parent/'training.npz')['loss']
    ids=frozen['eligibleTrainPairs'];valid=sorted(r['id'] for r in read(parent/'mechanics.json')['cases'] if r['passed']);rows={r['index']:r for r in cohort['records']};stability={};counts={};nontraining=evaluation['summary']['nontraining']
    for s,source in enumerate(('iowa','tinysol')):
        folds=[]
        for held in ids:
            training=[i for i in ids if i!=held];best=min(valid,key=lambda g:(float(losses[g,training,s].mean()),g))
            ranked=sorted(valid,key=lambda g:(float(losses[g,training,s].mean()),g))
            folds.append(dict(heldPair=held,pitch=rows[held]['pitch'],selected=best,label=protocol['candidates'][best]['label'],frozenWinnerRank=ranked.index(frozen['selections'][source]['geometry'])+1,remainingTrainingDistance=float(100*np.sqrt(losses[best,training,s].mean())),heldTrainingDistance=float(100*np.sqrt(losses[best,held,s].mean()))))
        stability[source]=dict(folds=folds,distinctWinners=sorted({r['selected'] for r in folds}),originalWinner=frozen['selections'][source]['geometry'])
        pairs=nontraining['perPair'];counts[source]=dict(betterThanDry=sum(r['physical'][source]<r['dry'][source] for r in pairs),belowPairedReferenceDistance=sum(r['physical'][source]<r['realReferenceDistance'] for r in pairs),pairs=len(pairs))
    out.mkdir(parents=True);save(out/'summary.json',dict(stability=stability,nontrainingCounts=counts,qualification='Post-hoc leave-one-training-pair-out sensitivity over the same predeclared finite bank, without reselection of the frozen delivered models. Reduced-training folds are descriptive; not independent cross-validation or identification of dimensions.'))
    # Inspect the shared lowest-note mismatch without selecting a new model.
    from pyiv import get_injector
    from submediant.luthier_source_inference import BodyInferenceConfig,BodyInferenceAnalyzer,BodyInferenceRenderer
    from scripts import luthier_dimensions_study as dimensions
    injector=get_injector(BodyInferenceConfig());analyzer=injector.inject(BodyInferenceAnalyzer);renderer=injector.inject(BodyInferenceRenderer)
    low=min((r for r in cohort['records'] if r['role']!='train' and r['evidence']['eligible']),key=lambda r:(r['pitch'],r['index']))
    path=Path(protocol['prepared'])/f"pair-{low['index']:03d}.npz";pins[str(path.resolve())]=digest(path);arrays=np.load(path);harmonic_rows={}
    for s,source in enumerate(('iowa','tinysol')):
        g=frozen['selections'][source]['geometry'];path=parent/f'body-{g:03d}.json';pins[str(path.resolve())]=digest(path);model=dimensions.parse_body(read(path))
        rendered=renderer.render(arrays['drive_'+source],renderer.kernel(model,dimensions.RECEIVERS[1:]));mask=arrays['mask_'+source]
        dry,_=analyzer.vector(analyzer.spectra.mean_spectrum(arrays['drive_'+source]),mask)
        physical=np.mean([analyzer.vector(analyzer.spectra.mean_spectrum(wave),mask)[0] for wave in rendered],axis=0)
        harmonics=low['evidence']['harmonics'];freq=np.array(harmonics)*low['evidence']['anchors'][s]
        transfer=np.mean([abs(model.transfer(freq,r)) for r in dimensions.RECEIVERS[1:]],axis=0)
        harmonic_rows[source]=dict(harmonics=[*harmonics,'residual'],reference=low['evidence']['referenceVectors'][s],dry=dry.tolist(),physicalMeanShares=physical.tolist(),frequencyHz=freq.tolist(),meanAbsoluteTransferAtAnchors=transfer.tolist())
    arrays.close();save(out/'lowest-note-harmonics.json',dict(pair=low['index'],pitch=low['pitch'],sources=harmonic_rows,qualification='Post-hoc diagnosis of the lowest informative nontraining pair. Shares use the exact frozen objective masks and actual rendered outputs, mean over four scenarios. Point-frequency transfer is supplementary and does not capture the whole vibrato/finite-window response. No fitting, gain adjustment or causal identification of the reference instrument.'))
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,ax=plt.subplots(figsize=(10,5));x=np.arange(2);width=.19
    for shift,name in ((-1.5,'dry'),(-.5,'incumbent'),(.5,'physical'),(1.5,'transferred')):
        values=[]
        for source,other in (('iowa','tinysol'),('tinysol','iowa')):
            values.append(nontraining['controls'][source][name] if name in ('dry','incumbent') else nontraining['fits'][source if name=='physical' else other][source])
        ax.bar(x+shift*width,values,width,label=name)
    ax.axhline(nontraining['realReferenceDistance'],color='black',linestyle='--',label='Real ↔ real benchmark')
    ax.set_xticks(x,['Iowa','TinySOL']);ax.set_ylabel('Nontraining harmonic-envelope distance (0–100)');ax.set_title(f"Physical radiation only · 30–900 Hz · {nontraining['pairs']} informative reference pairs");ax.legend(ncol=2);fig.tight_layout();fig.savefig(out/'source-validation.png',dpi=150);plt.close(fig)
    from html import escape
    body='<!doctype html><meta charset="utf-8"><title>Luthier source inference results</title><style>body{font:16px system-ui;max-width:1100px;margin:30px auto;padding:20px;line-height:1.5}img{width:100%}td,th{padding:8px;text-align:left;border-bottom:1px solid #ddd}table{border-collapse:collapse;width:100%}</style><h1>Source-separated physical inference</h1>'
    body+=f'<p>{len(valid)} numerically supported hypotheses of {len(protocol["candidates"])} registered. {len(ids)} informative training pairs. The model has no inherited-body or audible dry branch.</p><img src="source-validation.png"><h2>Training-pair sensitivity</h2><p>Each row removes one training pair and ranks the same hypothesis bank using the others. This diagnostic does not change the frozen selections.</p><table><tr><th>Source</th><th>Omitted MIDI pitch</th><th>Selected hypothesis</th><th>Omitted-pair distance</th></tr>'
    for source,result in stability.items():
        for r in result['folds']:body+=f"<tr><td>{source}</td><td>{r['pitch']}</td><td>{escape(r['label'])}</td><td>{r['heldTrainingDistance']:.2f}</td></tr>"
    below=[s for s in ('iowa','tinysol') if nontraining['fits'][s][s]<nontraining['realReferenceDistance']]
    body+=f'</table><p>{len(below)} of two independent physical fits beat the aggregate nontraining real-reference benchmark. Source preferences and sparse training do not establish unique wood properties or dimensions. The benchmark includes distinct real performances and recording chains. This is low-band, previously examined evidence.</p><p><a href="summary.json">Exact stability and per-pair counts</a> · <a href="lowest-note-harmonics.json">Lowest-note harmonic diagnosis</a></p>'
    (out/'source-inference-summary.html').write_text(body);source=Path(__file__);(out/source.name).write_bytes(source.read_bytes())
    save(out/'manifest.json',dict(inputs=pins,sourceHash=digest(source),files={p.name:digest(p) for p in out.iterdir()}))
    for name,value in pins.items():
        if digest(Path(name))!=value:raise ValueError('Input changed during reporting')
    print(out)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('study',type=Path);parser.add_argument('output',type=Path);args=parser.parse_args();run(args.study,args.output)
