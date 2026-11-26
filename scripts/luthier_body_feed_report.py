"""Audited body-feed results: frozen winners, energy controls and error curves."""
import argparse,json
from pathlib import Path
import numpy as np
from scripts.luthier_body_feed_study import audit,read,ARMS
from scripts.urmp_phrase_study import save,digest

def run(parent,out):
    if out.exists():raise ValueError('Use a new report directory')
    audit(parent);summary=read(parent/'summary.json');isolated=read(parent/'isolated/frozen.json');phrases=read(parent/'phrases/frozen.json');evaluation=read(parent/'phrases/evaluation.json');protocol=read(parent/'protocol.json');out.mkdir(parents=True)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(2,3,figsize=(14,8),constrained_layout=True);results={}
    for j,fam in enumerate(('violin','viola','cello')):
        result=summary['results'][fam];results[fam]={}
        for row,scope in enumerate(('TinySOL isolated notes','URMP phrase windows')):
            group=result['isolated']['tinysol'] if row==0 else result['phrase'];baseline=group['arms']['1000']['raw']['score'];ax=axes[row,j]
            for mode,color in (('raw','#8794a7'),('compensated','#274c77')):
                values=[group['arms'][name][mode]['score']-baseline if group['arms'][name][mode] else float('nan') for name in ARMS[:-1]]
                ax.plot(range(5),values,marker='o',label=mode,color=color)
            ax.axhline(0,color='#555555',linewidth=.7)
            ax.axhline(group['arms']['muted']['raw']['score']-baseline,color='#9b6c4d',linestyle='--',label='muted body')
            ax.set_xticks(range(5),('1k','2k','4k','8k','bypass'));ax.set_xlabel('Body-feed cutoff (Hz; k = 1000)');ax.set_ylabel('Error change (Hellinger points; lower is better)');ax.set_title(f'{fam.title()} · {scope}');ax.spines[['top','right']].set_visible(False);ax.legend(fontsize=8)
        for src in ('iowa','tinysol'):
            group=result['isolated'][src];name=group['primary'];base=group['arms']['1000']['raw'];selected=group['arms'][name]['compensated'];raw=group['arms'][name]['raw'];results[fam][src]=dict(n=group['n'],primary=name,rawWinner=group['rawWinner'],baseline=base,selected=selected,selectedRaw=raw,delta=selected['score']-base['score'],compensation=isolated[fam][src]['gains'][name],bypass=group['arms']['bypass'],muted=group['arms']['muted']['raw'])
        group=result['phrase'];name=group['primary'];base=group['arms']['1000']['raw'];selected=group['arms'][name]['compensated'];record=next(v for v in evaluation if v['family']==fam);strata={}
        for arm in ('1000',name,'bypass','muted'):
            mode='compensated' if arm!='muted' else 'raw'
            if record['arms'][arm][mode] is None:strata[arm]=None;continue
            items=record['arms'][arm][mode]['rows'];strata[arm]={s:100*float(np.sqrt(np.mean([v['loss'] for v in items if v['stratum']==s]))) for s in sorted({v['stratum'] for v in items})}
        results[fam]['phrase']=dict(primary=name,rawWinner=group['rawWinner'],baseline=base,selected=selected,delta=selected['score']-base['score'],compensation=phrases[fam]['gains'][name],bypass=group['arms']['bypass'],muted=group['arms']['muted']['raw'],strata=strata,order=record['order'])
    fig.suptitle('Body excitation: nontraining error relative to the unchanged 1 kHz feed',fontsize=14);fig.savefig(out/'body-feed.png',dpi=160);plt.close(fig)
    import soundfile as sf
    listening=[]
    for fam in results:
        folder=parent/'phrases'/fam;order=['reference','baseline','bypass-compensated'];parts=[]
        for name in order:
            path=folder/(name+'.wav')
            if not path.exists():continue
            wave,rate=sf.read(path);assert rate==24000;parts.extend((wave,np.zeros(12000)))
        sf.write(out/f'{fam}-comparison.wav',np.concatenate(parts),24000,subtype='PCM_24');listening.append(dict(family=fam,order=[n for n in order if (folder/(n+'.wav')).exists()],gain='Inherited common headroom from original phrase comparison; no extra normalization'))
    save(out/'report.json',dict(results=results,listening=listening,inputs={str(parent.resolve()/'complete.json'):digest(parent/'complete.json')},scriptSha256=digest(Path(__file__)),limits=protocol['limits'],metric='100 sqrt(weighted mean normalized full-bin squared Hellinger); gains frozen on training, no decay inference. Plot zero is each group baseline; curves do not select evaluation winners.'))
    save(out/'complete.json',{p.name:digest(p) for p in out.iterdir() if p.is_file()});print(json.dumps(results,indent=2))

def main(arguments=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('parent',type=Path);parser.add_argument('output',type=Path);a=parser.parse_args(arguments);run(a.parent,a.output)
if __name__=='__main__':main()
