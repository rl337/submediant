"""Registered high-shelf versus transient-brightness comparisons on frozen audio."""
import argparse
from pathlib import Path
import numpy as np
from scipy import signal
from pyiv import get_injector
from scripts import luthier_spectral_balance_study as parent_study
from scripts import luthier_source_inference_study as archive
from scripts.urmp_phrase_study import save,digest
from submediant.luthier_crispness import CrispnessConfig,CrispnessAnalyzer
from submediant.instrument_timbre import TimbreAnalysisConfig,InstrumentTimbreAnalyzer

read=parent_study.read
SOURCES=parent_study.SOURCES


def register(parent,out):
    if out.exists():raise ValueError('Use a new study directory')
    pp=parent_study.protocol(parent,False);archive.verify(parent);out.mkdir(parents=True);code=archive.archive(out)
    save(out/'protocol.json',dict(version='crispness-full-spectrum-v1',parent=str(parent.resolve()),
        inputs={str((parent/n).resolve()):digest(parent/n) for n in ('complete.json','protocol.json','frozen.json','freeze-complete.json')},code=code,archiveHash=digest(out/'source.zip'),
        shelf=[[2500.,0.]]+[[f,g] for f in (1500.,2500.,4000.) for g in (3.,6.,9.,12.)],
        attack=[[40,0.]]+[[t,a] for t in (20,40,80,120) for a in (.5,1.,2.)],
        objective='Versioncrispness-full-spectrum-v1: .5attack+.5sustain squaredHellinger normalizedspectralpower, fullDC..Nyquist. Attack1024Hann completewindowsstart0..1792hop256, scoreeachwindowbeforeaveraging withfrozenreference-windowenergyweights. Sustainexisting8192Hannmeanpowers200..882.667ms. Equalpitchthenrecordsandfourreceivers. Silentpredictionloss1. Stereoaveragechannelpowers. Reportoldharmonicmetric separately; scoresnotcomparable acrossobjectiveversions.',
        selection='Nine trainingpairs only. Independentlychoose shelfandattack bystrictminimum, nullfirst; retainbestnonzerochallengers. Combinedselectedandcombinedchallenger fixedbeforedevelopment/evaluation, neverjointlyretuned.',
        baseline='Last study balance-corrected arm, no texture; original uncorrected arm retained. No claimuseridentifiedaparticulararm. Same frozenbody/source/referencecontrols. Diagnosticscanalterphase,attackandenergyenvelope.',
        filters='Shelf analog(G*s+wc)/(s+wc), G=10^(boost/20), wc=48000tan(pi*polecorner/24000), bilinear24k. Causal firstorder; polecornernotmidpoint. Attack adds amount*sin²(pi*t/T)*highpass2500Hzcopy for0<=t<T, peakT/2; exactzerooutside. Samefixedhighpassallcandidates. Not a physicalbowattackmodel.',
        initialization='Inheritedreference onsetframes retained; originalpreparation onsetwas5%earlymonopeak, so completeattacknotguaranteed. Priorbalancedwaves maycontainFIRpreringing. Missing filterprehistory approximatedbyconstantfirstsampleextension (steadyinitialstate). Selectedchallengers alsorendered withzeroinitialstate toquantify sensitivity. No newalignment.',
        compensation='One scalar perclip acrossallfourreceivers preserves baselinewaveformenergy; bound.01..100; uncompensatedwaves/gainsretained. No perwindowgain orreferencelevelmatching. Source recordinggain inheritedunchanged. Onecommonheadroomforlistening.',
        listening='Primary fourreceivercompensatedlevelreel retained. Supplementary RMSleveled copies useoneplayback-onlyscalar foreachcomplete1secondclip,targetingbaseline receiver0 RMS; stereo reference usesmeanchannelpower. Allscalarsrecorded; noanalysis/selectionusesleveledcopies.',
        controls='Original,balancedbaseline,shelf,attack,both,nonzerochallengers,broadbandonsetaccentwithsamegate/amount,zero-statevariants,flatbaseline/combined. Attackenergyshapeandtiming reportedseparately, notoptimized. Above3600Hz empiricaldiagnosticoutsidebodydemonstratedrange.',
        maximumEvaluatedWaves=5000,auditions=pp['auditions'],licensing=pp['licensing'],limits=pp['limits']))
    save(out/'registered.json',dict(protocolHash=digest(out/'protocol.json')))


def protocol(out,live=True):return parent_study.protocol(out,live)


class Study:
    def __init__(self,out):
        self.out=out;self.p=protocol(out);self.parent=Path(self.p['parent']);pp=read(self.parent/'protocol.json');self.prepared=Path(pp['parent']);self.pp=pp
        self.records=read(self.prepared/'prepared/records.json')['records'];self.data={r['index']:dict(np.load(self.prepared/f"prepared/pair-{r['index']:03d}.npz")) for r in self.records}
        self.waves={(r['index'],s):dict(np.load(self.parent/f"waves/{r['index']:03d}-{s}.npz")) for r in self.records for s in SOURCES}
        self.c=get_injector(CrispnessConfig()).inject(CrispnessAnalyzer);self.a=self.c.spectra
        self.gains={s:v['gain'] for s,v in read(self.prepared/'frozen.json')['selections'].items()}
    def transform(self,base,shelf=None,attack=None,steady=True,broadband=False):
        y=base
        if shelf is not None:y=self.c.shelf(y,*shelf,steady=steady)
        if attack is not None:y=self.c.attack(y,*attack,steady=steady,broadband=broadband)
        normalized,gain=self.c.normalize(y,base);return normalized,y,gain


def fit(out):
    study=Study(out);records=[r for r in study.records if r['role']=='train'];scores={};frozen={}
    for source in SOURCES:
        scores[source]={};frozen[source]={}
        for kind in ('shelf','attack'):
            rows=[]
            for index,parameters in enumerate(study.p[kind]):
                metrics=[]
                for r in records:
                    base=study.waves[r['index'],source]['balance'];y,_,_=study.transform(base,**{kind:parameters})
                    metrics.append(study.c.measure(study.data[r['index']]['reference_'+source],y))
                rows.append(dict(index=index,parameters=parameters,**{key:study.a.score([v[key] for v in metrics],records) for key in ('loss','attackLoss','sustainLoss','attackEnergyShapeLoss')}))
            scores[source][kind]=rows;frozen[source][kind]=dict(selected=min(rows,key=lambda r:r['loss']),challenger=min(rows[1:],key=lambda r:r['loss']))
        print('Training choices',source,frozen[source],flush=True)
    save(out/'training.json',scores);save(out/'frozen.json',frozen);save(out/'freeze-complete.json',{n:digest(out/n) for n in ('training.json','frozen.json')})


def evaluate(out):
    import soundfile as sf
    study=Study(out);archive.verify(out,'freeze-complete.json');frozen=read(out/'frozen.json');folder=out/'waves';folder.mkdir();auditions=out/'auditions';auditions.mkdir()
    timbre=get_injector(TimbreAnalysisConfig()).inject(InstrumentTimbreAnalyzer);details=[];reels={s:[] for s in SOURCES};level_reels={s:[] for s in SOURCES};level_factors={s:[] for s in SOURCES};count=0
    prior_choices=read(study.parent/'frozen.json');prior_curves=read(study.parent/'curves.json')
    for r in study.records:
        for source in SOURCES:
            index=r['index'];key=f'{index:03d}-{source}';old=study.waves[index,source];base=old['balance'];ref=study.data[index]['reference_'+source];gain=study.gains[source]
            choices=frozen[source];shelf=choices['shelf']['selected']['parameters'];attack=choices['attack']['selected']['parameters'];sc=choices['shelf']['challenger']['parameters'];ac=choices['attack']['challenger']['parameters']
            recipes={'shelf':dict(shelf=shelf),'attack':dict(attack=attack),'both':dict(shelf=shelf,attack=attack),
                'shelf-challenger':dict(shelf=sc),'attack-challenger':dict(attack=ac),'both-challengers':dict(shelf=sc,attack=ac),
                'broadband-accent':dict(attack=ac,broadband=True),'zero-state-shelf':dict(shelf=sc,steady=False),'zero-state-attack':dict(attack=ac,steady=False)}
            waves={'original':old['baseline'],'baseline':base};raw={};compensation={}
            for name,recipe in recipes.items():waves[name],raw[name],compensation[name]=study.transform(base,**recipe)
            flat=old['baseline-flat'];pc=prior_choices[source]['balance'];f0=r['evidence']['anchors'][SOURCES.index(source)]
            flat=study.c.balance.filter(flat,f0,pc['coordinate'],prior_curves[source][pc['coordinate']]['db'],pc['strength'])
            flat,_=study.c.normalize(flat,old['baseline-flat']);waves['flat-baseline']=flat;waves['flat-both'],raw['flat-both'],compensation['flat-both']=study.transform(flat,shelf=shelf,attack=attack)
            spectral={};onset=dict(inheritedOnsetFrame=r['rows'][SOURCES.index(source)]['preprocessing']['onset_frame'],referenceFirstFrame=ref[0].tolist(),baselineFirstFrame=base[:,0].tolist(),
                referenceFirst5msRms=float(np.sqrt(np.mean(ref[:120]**2))),baselineFirst5msRms=float(np.sqrt(np.mean((base[:,:120]*gain)**2))),qualification='Inherited5%threshold alignment; not verifiedcompleteattack')
            headroom=min(1.,.9/max(np.max(abs(ref)),*[np.max(abs(y*gain)) for y in waves.values()],1e-30))
            for name,y in waves.items():
                power=np.mean([study.a.power(v) for v in y],axis=0);reference_power=study.data[index]['power_'+source];mask=study.data[index]['mask_'+source];v,_=study.a.vector(reference_power,mask)
                harmonic=float(np.mean([study.a.loss(v,study.a.vector(study.a.power(value),mask)[0]) for value in y]))
                spectral[name]=dict(**study.c.measure(ref,y*gain),harmonicLoss=harmonic,raw=study.a.report(reference_power,power,name+'raw'),calibrated=study.a.report(reference_power,power*gain**2,name),
                    diagnosticGain=compensation.get(name),energyRatioToBaseline=float(np.sum(y*y)/np.sum(base*base)))
                if name in raw:spectral[name]['uncompensatedMetrics']=study.c.measure(ref,raw[name]*gain)
                if name in ('baseline','shelf','attack','both','shelf-challenger','attack-challenger','both-challengers'):
                    spectral[name]['temporalByChannel']=[timbre.compare(ref[:,ch]*headroom,y[0]*gain*headroom,sample_rate=24000,fundamental_hz=f0,partial_ratios=tuple(range(1,9)),anchor_source='FrozenreferenceF0; causaldiagnostic shelf andonsetbrightness; unchangedonsetalignment') for ch in range(ref.shape[1])]
                count+=len(y)
            for name in ('shelf','attack','both'):
                repeat,_,_=study.transform(base,**recipes[name]);np.testing.assert_array_equal(repeat,waves[name])
            init={name:float(np.linalg.norm(waves['zero-state-'+name]-waves[name+'-challenger'])/max(np.linalg.norm(waves[name+'-challenger']),1e-30)) for name in ('shelf','attack')}
            details.append(dict(pair=index,source=source,role=r['role'],pitch=r['pitch'],arms=spectral,onset=onset,initializationSensitivity=init,headroom=headroom,
                interactionLoss=spectral['both']['loss']-spectral['shelf']['loss']-spectral['attack']['loss']+spectral['baseline']['loss']))
            np.savez_compressed(folder/(key+'.npz'),**waves,**{'uncompensated_'+name:y for name,y in raw.items()})
            if index in study.p['auditions']:
                rr=np.repeat(ref,2,axis=1) if ref.shape[1]==1 else ref;reels[source].extend([rr,np.zeros((4800,2))])
                target_rms=float(np.sqrt(np.mean((base[0]*gain)**2)));reference_level=target_rms/max(float(np.sqrt(np.mean(rr**2))),1e-30)
                level_reels[source].extend([rr*reference_level,np.zeros((4800,2))]);factors={'reference':reference_level}
                for name in ('baseline','shelf-challenger','attack-challenger','both-challengers'):reels[source].extend([np.repeat((waves[name][0]*gain)[:,None],2,axis=1),np.zeros((4800,2))])
                reels[source].append(np.zeros((12000,2)))
                for name in ('baseline','shelf-challenger','attack-challenger','both-challengers'):
                    yy=waves[name][0]*gain;level=target_rms/max(float(np.sqrt(np.mean(yy**2))),1e-30);factors[name]=level
                    level_reels[source].extend([np.repeat((yy*level)[:,None],2,axis=1),np.zeros((4800,2))])
                level_reels[source].append(np.zeros((12000,2)));level_factors[source].append(dict(pair=index,targetRms=target_rms,factors=factors))
            print('Evaluated',key,flush=True)
    if count>study.p['maximumEvaluatedWaves']:raise ValueError('Evaluation render budget exceeded')
    summary={}
    for source in SOURCES:
        summary[source]={}
        for role in ('train','development','evaluation'):
            rr=[r for r in details if r['source']==source and r['role']==role];summary[source][role]={}
            for arm in rr[0]['arms']:
                summary[source][role][arm]={key:100*np.sqrt(study.a.score([r['arms'][arm][key] for r in rr],rr)) for key in ('loss','attackLoss','sustainLoss','attackEnergyShapeLoss','harmonicLoss')}
        reel=np.concatenate(reels[source]);scale=min(1.,.9/max(np.max(abs(reel)),1e-30));sf.write(auditions/(source+'-crispness.wav'),reel*scale,24000,subtype='PCM_16')
        save(auditions/(source+'-order.json'),dict(order=['reference','balanced baseline','nonzero shelf challenger','nonzero attack challenger','both challengers'],pairs=study.p['auditions'],commonDisplayGain=scale,qualification='Challengers remain audible even if nullwins; see frozenchoices'))
        leveled=np.concatenate(level_reels[source]);headroom=min(1.,.9/max(np.max(abs(leveled)),1e-30));sf.write(auditions/(source+'-crispness-rms.wav'),leveled*headroom,24000,subtype='PCM_16')
        save(auditions/(source+'-rms-leveling.json'),dict(window='Wholeone-secondclip; stereo meanchannelpower; referenceandmodels targetbaselinereceiver0RMS',purpose='Supplementaryplaybackonly, notperceptualloudnessmatch',headroom=headroom,clips=level_factors[source]))
    save(out/'diagnostics.json',details);save(out/'summary.json',summary);save(out/'render-proof.json',dict(evaluatedReceiverWaves=count,repeatExact=True))
    filter_data=[]
    for corner,boost in study.p['shelf']:
        b,a=study.c.shelf_coefficients(corner,boost);hz=np.linspace(0,12000,4097);response=abs(signal.freqz(b,a,worN=hz,fs=24000)[1]);filter_data.append(dict(poleCorner=corner,boostDb=boost,b=b.tolist(),a=a.tolist(),dcGain=float(response[0]),nyquistGain=float(response[-1]),maximumGain=float(response.max())))
    save(out/'filter-responses.json',filter_data);render_report(out);protocol(out);archive.finish(out)


def render_report(out):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    data=read(out/'summary.json');frozen=read(out/'frozen.json');details=read(out/'diagnostics.json');p=read(out/'protocol.json')
    fig,axes=plt.subplots(2,2,figsize=(14,9),layout='constrained')
    for i,source in enumerate(SOURCES):
        row=next(r for r in details if r['source']==source and r['pair']==p['auditions'][0]);ref=row['arms']['baseline']['calibrated']['percentiles'];n=ref['schema']['effectiveBands'];x=np.arange(n);edges=ref['schema']['frequencyEdgesHz']
        for shift,name in zip((-.3,-.1,.1,.3),('reference','baseline','shelf-challenger','both-challengers')):
            quantile=ref if name=='reference' else row['arms'][name]['calibrated']['percentiles'];shares=quantile['reference' if name=='reference' else 'predicted']['shares'];axes[i,0].bar(x+shift,np.array(shares)*100,.2,label=name)
        axes[i,0].set_xticks(x,[f'{a:.0f}–{b:.0f}' for a,b in zip(edges[:-1],edges[1:])],rotation=50,ha='right');axes[i,0].set(title=source+': predeclared G3 percentile distribution',ylabel='Full-spectrum energy share (%)',xlabel='Reference band (Hz)');axes[i,0].legend(fontsize=8)
        arms=('baseline','shelf','attack','both','shelf-challenger','attack-challenger','both-challengers');xx=np.arange(len(arms))
        for shift,key,label in ((-.25,'attackLoss','Attack spectrum'),(0,'sustainLoss','Sustain spectrum'),(.25,'attackEnergyShapeLoss','Attack energy timing')):
            axes[i,1].bar(xx+shift,[data[source]['evaluation'][arm][key] for arm in arms],.25,label=label)
        axes[i,1].set_xticks(xx,arms,rotation=45,ha='right');axes[i,1].set(title=source+': evaluation trade-offs',ylabel='Distance (0–100; separate metrics)');axes[i,1].legend(fontsize=8)
    fig.savefig(out/'crispness.png',dpi=150);plt.close(fig)
    body='<!doctype html><meta charset="utf-8"><title>Luthier crispness</title><style>body{font:16px system-ui;max-width:1200px;margin:30px auto;padding:20px;line-height:1.5}img,audio{width:100%}</style><h1>Spectral versus transient clarity</h1><p>Reference-percentile view includes all energy through Nyquist. Main baseline is the prior balance-corrected arm, without texture. Shelf and onset-local high-frequency accent are diagnostic interventions, not physical-model changes.</p><img src="crispness.png">'
    for source in SOURCES:
        c=frozen[source];body+=f'<h2>{source}</h2><p>Training-selected shelf: {c["shelf"]["selected"]["parameters"]} [pole Hz, dB]. Attack: {c["attack"]["selected"]["parameters"]} [duration ms, copy amount]. Nonzero audition challengers: shelf {c["shelf"]["challenger"]["parameters"]}; attack {c["attack"]["challenger"]["parameters"]}.</p>'
        for role in ('train','development','evaluation'):
            body+='<p>'+role+': '+', '.join(f'{arm} {data[source][role][arm]["loss"]:.2f}' for arm in ('baseline','shelf','attack','both'))+' (new50/50attack+sustain distance).</p>'
        body+=f'<p>Eachnote: reference → balancedbaseline → nonzeroshelf → nonzeroattack → bothchallengers. Onecommonlisteninggain; diagnosticarms preservebaselineenergy acrossfourreceivers.</p><audio controls src="auditions/{source}-crispness.wav"></audio>'
        body+=f'<p>Supplementary RMS-leveled listening copies, same order; playback-only gains, never used for fitting:</p><audio controls src="auditions/{source}-crispness-rms.wav"></audio>'
    body+='<p>Above3600Hz remains an empirical listening diagnostic outside the body model’s numerically demonstrated band. Inherited5%onsetalignment may truncate the original attack. Constant-first-sample filter history is an assumption; zero-state sensitivity and attack-energy timing are reported. New full-spectrum objective is not comparable to older harmonic scores. Previously examined evaluation data is not fresh validation.</p><p><a href="diagnostics.json">All percentile, temporal and initialization reports</a> · <a href="training.json">Training grid</a> · <a href="protocol.json">Protocol</a> · <a href="frozen.json">Frozen choices</a></p>'
    (out/'report.html').write_text(body)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True);r=sub.add_parser('register');r.add_argument('parent',type=Path);r.add_argument('output',type=Path)
    for name in ('run','fit','evaluate','audit'):sub.add_parser(name).add_argument('output',type=Path)
    a=parser.parse_args(argv)
    if a.command=='register':register(a.parent,a.output)
    elif a.command=='run':fit(a.output);evaluate(a.output)
    elif a.command=='fit':fit(a.output)
    elif a.command=='evaluate':evaluate(a.output)
    else:protocol(a.output,False);archive.verify(a.output);print('Audit passed')

if __name__=='__main__':main()
