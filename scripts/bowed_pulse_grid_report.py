"""Immutable grid visualization and listening sweeps, without further selection."""
import argparse
from dataclasses import replace
from pathlib import Path
import json
from hashlib import sha256
import zipfile
import numpy as np
from pyiv import get_injector
from scripts.bowed_pulse_grid import audit,verify,native,read
from scripts.bowed_pulse_audition import PulseStudyConfig
from scripts.bowed_texture_study import context
from scripts.urmp_phrase_study import save,digest
from scripts.physical_modeler import snapshot
from submediant.bowed_pulse import PulseBowedModel,PulseResponse
from submediant.instrument_description import canonical_json

def report(parent,out):
    import soundfile as sf
    audit(parent);p,corpus=verify(parent,False)
    if out.exists():raise ValueError('Use new report directory')
    out.mkdir(parents=True);frozen=read(parent/'frozen.json');result=read(parent/'report.json');source=snapshot()
    with zipfile.ZipFile(out/'source.zip','x',zipfile.ZIP_DEFLATED) as z:
        for name,data in source.items():z.writestr(name,data)
    save(out/'protocol.json',dict(parent=str(parent),parent_complete_sha256=digest(parent/'complete.json'),source_sha256={n:sha256(d).hexdigest() for n,d in source.items()},source_zip_sha256=digest(out/'source.zip'),
        scope='Post-selection listening sweeps and scientific report. No refit or reselection. Rate sweep keeps selected gain/boost; gain sweep keeps selected rate/boost.'))
    inj=get_injector(PulseStudyConfig());summaries=[];models={}
    for track in corpus['tracks']:
        family=track['family'];folder=out/family;folder.mkdir();ctx=context(track,inj);chosen=PulseBowedModel.parse(canonical_json(frozen[family]['model'])).pulse
        responses={**{f'gain-{g:g}':replace(chosen,clone_gain=g) for g in p['gains'][1:]},**{f'rate-{r}':replace(chosen,rate_hz=r) for r in p['rates']}}
        waves={'original':ctx['tagged']};models[family]={};memo={};checks=[]
        for name,response in responses.items():
            key=(response.clone_gain,response.rate_hz,response.gate_boost)
            if key not in memo:
                model,raw=native(dict(ctx,gain=1.),response,inj);memo[key]=(model,raw)
                assert np.isfinite(raw).all() and np.max(abs(raw[-240:]))<1e-8
            model,raw=memo[key];waves[name]=raw*ctx['gain'];models[family][name]=model.payload()
            if response==chosen:
                prior,rate=sf.read(parent/family/'selected-raw.wav');assert rate==24000
                np.testing.assert_array_equal(raw.astype(np.float32),prior.astype(np.float32));checks.append(name)
        common=min(1.,.9/max(float(np.max(abs(w))) for w in waves.values()));clips={}
        for name,w in waves.items():
            chunks=[]
            for r in track['audition_ranges']:
                x=w[r['start_frame']:r['stop_frame']].copy()*common;edge=min(120,len(x)//2);x[:edge]*=np.linspace(0,1,edge);x[-edge:]*=np.linspace(1,0,edge);chunks.extend([x,np.zeros(4800)])
            clips[name]=np.concatenate(chunks)
        orders={'mix':['original',*[f'gain-{g:g}' for g in p['gains'][1:]]],'rate':['original',*[f'rate-{r}' for r in p['rates']]]}
        for name,order in orders.items():sf.write(folder/(name+'-sweep.wav'),np.concatenate([v for arm in order for v in (clips[arm],np.zeros(12000))]),24000,subtype='PCM_24')
        summaries.append(dict(family=family,orders=orders,common_gain=common,selected_replay_exact=checks))
        print(family,'listening sweeps complete',flush=True)
    save(out/'models.json',models);save(out/'report.json',dict(tracks=summaries))
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(3,3,figsize=(13,10),sharex=True,sharey=True)
    for col,family in enumerate(frozen):
        trials=frozen[family]['trials'];baseline=trials[0]['summary']['loss']
        for row,boost in enumerate(p['boosts']):
            matrix=np.zeros((len(p['gains']),len(p['rates'])));guards=np.ones_like(matrix,bool)
            for gi,gain in enumerate(p['gains'][1:],1):
                for ri,rate in enumerate(p['rates']):
                    t=next(t for t in trials if t['response']['clone_gain']==gain and t['response']['rate_hz']==rate and t['response']['gate_boost']==boost)
                    matrix[gi,ri]=100*(1-t['summary']['loss']/baseline);guards[gi,ri]=t['guard']
            ax=axes[row,col];im=ax.imshow(matrix,origin='lower',aspect='auto',cmap='RdYlGn',vmin=-5,vmax=35)
            for (gi,ri),v in np.ndenumerate(matrix):ax.text(ri,gi,f'{v:.1f}'+('×' if not guards[gi,ri] else ''),ha='center',va='center',fontsize=8)
            ax.set_title(f'{family.title()} · curve boost {boost}');ax.set_xticks(range(5),p['rates']);ax.set_yticks(range(5),[f'{g:.0%}' for g in p['gains']]);ax.set_xlabel('Tremolo cycles/sec');ax.set_ylabel('Copy amplitude')
    fig.suptitle('Fitting-error reduction (%) across every registered pulse mix\n183 candidates; × means guard failed. Upper-edge minima are not established optima.',fontsize=12)
    fig.tight_layout(rect=(0,0,1,.94));fig.savefig(out/'grid.png',dpi=170);plt.close(fig)
    audit(parent);save(out/'complete.json',{str(x.relative_to(out)):digest(x) for x in sorted(out.rglob('*')) if x.is_file()})
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='action',required=True);a=sub.add_parser('report');a.add_argument('parent',type=Path);a.add_argument('output',type=Path);args=p.parse_args();report(args.parent,args.output)
