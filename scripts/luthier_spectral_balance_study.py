"""Frozen-body spectral balance, native excitation and texture factorial study."""
import argparse
from dataclasses import replace
from pathlib import Path
import numpy as np
from scipy import signal
from pyiv import get_injector
from scripts import luthier_violin_candidate_study as prior
from scripts import luthier_source_inference_study as archive
from scripts import bowed_matched_analysis as matched
from scripts.urmp_phrase_study import save,digest
from submediant.instrument_description import canonical_json
from submediant.bowed_source_response import SourceResponseModel
from submediant.luthier_violin_candidate import ViolinFitAnalyzer,ViolinKernelRenderer
from submediant.luthier_spectral_balance import SpectralBalanceConfig,SpectralBalanceAnalyzer
from submediant.instrument_timbre import TimbreAnalysisConfig,InstrumentTimbreAnalyzer

SOURCES=prior.SOURCES
read=prior.read


def register(parent,out):
    if out.exists():raise ValueError('New study directory required')
    p=prior.protocol(parent,False);archive.verify(parent);out.mkdir(parents=True);code=archive.archive(out)
    models={}
    for source in SOURCES:
        seed=SourceResponseModel.parse(canonical_json(p['models'][source]));rows=[seed.payload()]
        for rolloff in (.5,.8,1.1,1.4,1.7,2.):
            for damping in (0.,.00025,.001,.0025,.005,.008):rows.append(replace(seed,rolloff=rolloff,damping=damping).payload())
        models[source]=rows
    save(out/'protocol.json',dict(version='fixed-body-balance-texture-v1',parent=str(parent.resolve()),
        inputs={str((parent/n).resolve()):digest(parent/n) for n in ('complete.json','protocol.json','frozen.json','prepared/complete.json')},
        code=code,archiveHash=digest(out/'source.zip'),models=models,coordinates=['frequency','harmonic'],strengths=[0.,.25,.5,.75,1.],
        texture=[[r,m] for r in (40.,80.,120.,180.) for m in (.2,.5)],nativeRenderBudget=1000,
        objective=p['objective'],selection='Alltrainonly; strictfirstminimum. Fitdiagnosticcurves onlynine trainingpairs, selectcoordinateandstrengthusingactualFIRrenders andexistingharmonicloss. Selectnative37modelssourceindependently; exactincumbentindex0. Texturechoosebestnonzerochallengerforaudition, separatelyreportwhethernullwins. Neverretunecombinedarm. Freezeallbefore nontraining scoring. Nearoptimalnative region loss<=best*1.01+1e-6.',
        curves='12logknots, fixedHz100..3600 orharmonicorder.5..24. Unequaleffectivecapacity disclosed. Frozenreference medianF0, nontrackingnote-conditionedfilter. Reference/modelnormalizedfullPSD smoothedGaussian sigma2bins; fit30..3600Hz halflogpowerratio, floor=max(refmax*1e-6,1e-10), cliptarget±12dB. Referencepowerweights plus.001uniformdomainweight, equalpitchweights. Curvaturepenalty.02, ridge1e-6; unsupportedcoverage<=1e-10coefficientsfixedzero. Finalcurveclip±12dB. Actual1025tapHannFIR, zeroextendedanddelaycompensated; prer ringingpossible. Taper0at30/3600,full100..3300Hz; outsideunity.',
        energy='Post-body diagnosticEQ andpre-body pulseclone independentlyandcombined. Singlewaveformenergy-preservingscalar perclip sharedacrossfourreceivers relativebaseline; no targetenergymatching. Saveuncompensatedandcompensatedwavesandgains. Cannotbeusedasphysicalefficiencyinference. Nativecoefficientarmgetsone training-onlyrecordinggain,notperclipnormalization.',
        texturePolicy='Existingdeterministiccosinepulseclone beforebody, constantgate; deliberatefastAMperturbation onfrozenpitchandobservedslowAM. No inferredbiteevent. Constantcopy samemean1+mix/2 control. Sidebands retainedinresidual/fullbanderrors. Challengerisnotpromotion.',
        limits=[*p['limits'],'Frequency/harmonic-coordinate transfer is descriptive, not causal separation of excitation/body/recording chain. Diagnostic EQ is not a physical model.',
            'Currentselected TinySOL body retainedasfrozencontrol although previouscoefficienttweakdidnotgeneralize. No newphysicalcoefficient identification.'],
        licensing=p['licensing'],auditions=p['auditions']))
    save(out/'registered.json',dict(protocolHash=digest(out/'protocol.json')))


def protocol(out,live=True):return prior.protocol(out,live)


class Study:
    def __init__(self,out):
        self.out=out;self.p=protocol(out);self.parent=Path(self.p['parent']);self.pp=read(self.parent/'protocol.json')
        self.records=read(self.parent/'prepared/records.json')['records'];self.frozen=read(self.parent/'frozen.json')['selections']
        self.data={r['index']:dict(np.load(self.parent/f"prepared/pair-{r['index']:03d}.npz")) for r in self.records}
        inj=get_injector(SpectralBalanceConfig());self.a=inj.inject(ViolinFitAnalyzer);self.balance=inj.inject(SpectralBalanceAnalyzer);self.renderer=inj.inject(ViolinKernelRenderer)
        self.kernels={s:np.load(self.parent/'candidates'/s/'kernel.npy') for s in SOURCES}
        self.probe=matched.MatchedProbe(matched.control_data(Path(self.pp['controls'])))
        self.baselines={(r['index'],s):self.renderer.render(self.data[r['index']][f'{s}_{s}_matched'],self.kernels[s]) for r in self.records for s in SOURCES}
    def power(self,waves):return np.array([self.a.power(y) for y in waves])
    def loss(self,r,source,waves):
        data=self.data[r['index']];mask=data['mask_'+source];v,_=self.a.vector(data['power_'+source],mask)
        return float(np.mean([self.a.loss(v,self.a.vector(p,mask)[0]) for p in self.power(waves)]))
    def native(self,r,source,payload,matched_controls=True):
        row=r['rows'][SOURCES.index(source)];model=SourceResponseModel.parse(canonical_json(payload))
        output,d,_=self.probe.outputs(row,model,matched_controls);drive=output['pitched']*d.level.as_dsp_float()
        if self.probe.calls>self.p['nativeRenderBudget']:raise ValueError('Native source render budget exceeded')
        return self.renderer.render(drive,self.kernels[source])
    def eq(self,r,source,waves,choice,curves):
        return self.balance.filter(waves,r['evidence']['anchors'][SOURCES.index(source)],choice['coordinate'],curves[choice['coordinate']]['db'],choice['strength'])
    def texture(self,r,source,choice,steady=False):
        drive=self.data[r['index']][f'{source}_{source}_matched']
        return self.renderer.render(self.balance.texture(drive,*choice,steady=steady),self.kernels[source])


def fit(out):
    study=Study(out);p=study.p;records=[r for r in study.records if r['role']=='train'];pitches={r['pitch'] for r in records};curves={};choices={};all_scores={}
    for source in SOURCES:
        observations=[]
        for r in records:
            weight=1/len(pitches)/sum(v['pitch']==r['pitch'] for v in records)
            observations.append((study.data[r['index']]['power_'+source],study.power(study.baselines[r['index'],source]).mean(axis=0),r['evidence']['anchors'][SOURCES.index(source)],weight))
        curves[source]={coord:study.balance.fit(observations,coord) for coord in p['coordinates']}
        diagnostic=[]
        for coord in p['coordinates']:
            for strength in p['strengths']:
                choice=dict(coordinate=coord,strength=strength);loss=[]
                for r in records:
                    base=study.baselines[r['index'],source];raw=study.eq(r,source,base,choice,curves[source]);wave,_=study.balance.preserve_energy(raw,base);loss.append(study.loss(r,source,wave))
                diagnostic.append(dict(**choice,loss=study.a.score(loss,records)))
        textures=[]
        for rate,mix in [[40.,0.],*p['texture']]:
            losses=[]
            for r in records:
                wave,_=study.balance.preserve_energy(study.texture(r,source,[rate,mix]),study.baselines[r['index'],source]);losses.append(study.loss(r,source,wave))
            textures.append(dict(rate=rate,mix=mix,loss=study.a.score(losses,records)))
        native=[]
        for index,model in enumerate(p['models'][source]):
            losses=[]
            for r in records:
                wave=study.native(r,source,model)
                if index==0:np.testing.assert_array_equal(wave,study.baselines[r['index'],source])
                losses.append(study.loss(r,source,wave))
            native.append(dict(index=index,rolloff=model['rolloff'],damping=model['damping'],loss=study.a.score(losses,records)))
            print('Native training',source,index,round(100*np.sqrt(native[-1]['loss']),3),flush=True)
        best_native=min(native,key=lambda v:v['loss']);best_eq=min(diagnostic,key=lambda v:v['loss']);challenger=min(textures[1:],key=lambda v:v['loss'])
        model=p['models'][source][best_native['index']];ref=[];pred=[]
        for r in records:
            a=study.data[r['index']];mask=a['mask_'+source];ref.append(study.a.vector(a['power_'+source],mask)[1]);pred.append(np.mean([study.a.vector(v,mask)[1] for v in study.power(study.native(r,source,model))]))
        ideal=float(np.sqrt(study.a.score(ref,records)/study.a.score(pred,records)))
        choices[source]=dict(balance=best_eq,textureChallenger=challenger,textureSelected=min(textures,key=lambda v:v['loss']),native=best_native,
            nativeGain=float(np.clip(ideal,.01,100)),nativeIdealGain=ideal,nearOptimalNative=[r for r in native if r['loss']<=best_native['loss']*1.01+1e-6])
        all_scores[source]=dict(balance=diagnostic,texture=textures,native=native)
    save(out/'curves.json',curves);save(out/'training.json',all_scores);save(out/'frozen.json',choices);save(out/'training-renders.json',dict(nativeRenders=study.probe.calls))
    save(out/'freeze-complete.json',{n:digest(out/n) for n in ('curves.json','training.json','frozen.json','training-renders.json')})
    print('Frozen all choices',choices,flush=True)


def evaluate(out):
    import soundfile as sf
    study=Study(out);archive.verify(out,'freeze-complete.json');curves=read(out/'curves.json');choices=read(out/'frozen.json')
    folder=out/'waves';folder.mkdir();auditions=out/'auditions';auditions.mkdir();details=[];reels={s:[] for s in SOURCES};patterns=[];proofs=[]
    timbre=get_injector(TimbreAnalysisConfig()).inject(InstrumentTimbreAnalyzer)
    for r in study.records:
        for source in SOURCES:
            a=study.data[r['index']];base=study.baselines[r['index'],source];choice=choices[source];key=f"{r['index']:03d}-{source}";gain=study.frozen[source]['gain']
            texture=[choice['textureChallenger']['rate'],choice['textureChallenger']['mix']]
            raw_eq=study.eq(r,source,base,choice['balance'],curves[source]);raw_texture=study.texture(r,source,texture)
            raw_both=study.eq(r,source,raw_texture,choice['balance'],curves[source]);raw_steady=study.texture(r,source,texture,True)
            waves={'baseline':base};uncompensated={'balance':raw_eq,'texture':raw_texture,'both':raw_both,'constant-copy':raw_steady};gains={}
            for arm,wave in uncompensated.items():waves[arm],gains[arm]=study.balance.preserve_energy(wave,base)
            np.testing.assert_allclose(waves['constant-copy'],base,rtol=1e-10,atol=1e-12)
            model=study.p['models'][source][choice['native']['index']]
            waves['native']=study.native(r,source,model);waves['native-flat']=study.native(r,source,model,False)
            waves['baseline-flat']=study.renderer.render(a[f'{source}_{source}_flat'],study.kernels[source])
            if r['index']==0:
                repeat=study.native(r,source,model);np.testing.assert_array_equal(waves['native'],repeat)
                proofs.append(dict(source=source,nativeDeterministic=True,constantCopyMaxDifference=float(np.max(abs(waves['constant-copy']-base)))))
            f0=r['evidence']['anchors'][SOURCES.index(source)];fir,hz,requested=study.balance.coefficients(f0,choice['balance']['coordinate'],curves[source][choice['balance']['coordinate']]['db'],choice['balance']['strength'])
            realized=abs(signal.freqz(fir,worN=hz,fs=24000)[1]);realized_db=20*np.log10(np.maximum(realized,1e-30))
            np.savez_compressed(folder/(key+'-filter.npz'),fir=fir,hz=hz,requested=requested,realized=realized)
            powers=study.power(base).mean(axis=0);reference=a['power_'+source];domain=(hz>=30)&(hz<=3600)
            delta=powers/powers.sum()-reference/reference.sum();idx=np.flatnonzero(domain)[np.argmax(delta[domain])]
            mask=a['mask_'+source];rv,_=study.a.vector(reference,mask);mv,_=study.a.vector(powers,mask)
            patterns.append(dict(pair=r['index'],source=source,role=r['role'],pitch=r['pitch'],f0=f0,excessPeakHz=float(hz[idx]),excessPeakHarmonic=float(hz[idx]/f0),
                harmonics=r['newEvidence']['harmonics'],referenceEnvelope=rv.tolist(),modelEnvelope=mv.tolist(),relativeDb=(10*np.log10((mv+1e-8)/(rv+1e-8))).tolist()))
            arm_reports={};listen={}
            for arm,wave in waves.items():
                recording_gain=choice['nativeGain'] if arm in ('native','native-flat') else gain
                power=study.power(wave).mean(axis=0);arm_reports[arm]=dict(harmonicLoss=study.loss(r,source,wave),recordingGain=recording_gain,
                    raw=study.a.report(reference,power,arm),calibrated=study.a.report(reference,power*recording_gain**2,arm),
                    energyRatioToBaseline=float(np.sum(wave**2)/np.sum(base**2)),diagnosticEnergyGain=gains.get(arm))
                listen[arm]=wave[0]*recording_gain
            common=min(1.,.9/max(np.max(abs(a['reference_'+source])),*[np.max(abs(v)) for v in listen.values()],1e-30))
            for arm in ('baseline','balance','texture','both','native'):
                arm_reports[arm]['temporalByChannel']=[timbre.compare(a['reference_'+source][:,ch]*common,listen[arm]*common,sample_rate=24000,fundamental_hz=f0,partial_ratios=tuple(range(1,9)),anchor_source='Frozen reference F0; diagnosticFIRmayprering, fastAMdeliberatelyperturbed') for ch in range(a['reference_'+source].shape[1])]
            details.append(dict(pair=r['index'],source=source,role=r['role'],pitch=r['pitch'],arms=arm_reports,temporalCommonHeadroom=common,
                realizedFilter=dict(minDb=float(realized_db.min()),maxDb=float(realized_db.max()),overshootBeyond12Db=float(max(0,np.max(abs(realized_db))-12)),frozenReferenceF0=f0),
                interactionLoss=arm_reports['both']['harmonicLoss']-arm_reports['balance']['harmonicLoss']-arm_reports['texture']['harmonicLoss']+arm_reports['baseline']['harmonicLoss']))
            np.savez_compressed(folder/(key+'.npz'),**waves,**{'uncompensated_'+k:v for k,v in uncompensated.items()})
            if r['index'] in study.p['auditions']:
                ref=a['reference_'+source];ref=np.repeat(ref,2,axis=1) if ref.shape[1]==1 else ref
                reels[source].extend([ref,np.zeros((4800,2))])
                for arm in ('baseline','balance','texture','both','native'):reels[source].extend([np.repeat(listen[arm][:,None],2,axis=1),np.zeros((4800,2))])
                reels[source].append(np.zeros((12000,2)))
            print('Evaluated',key,flush=True)
    summary={}
    for source in SOURCES:
        summary[source]={}
        for role in ('train','development','evaluation'):
            rows=[r for r in details if r['source']==source and r['role']==role]
            summary[source][role]={arm:dict(harmonicPercent=100*np.sqrt(study.a.score([r['arms'][arm]['harmonicLoss'] for r in rows],rows)),
                fineShapePercent=np.sqrt(study.a.score([r['arms'][arm]['calibrated']['fineShapePercent']**2 for r in rows],rows)),
                magnitudePercent=np.sqrt(study.a.score([r['arms'][arm]['calibrated']['magnitudePercent']**2 for r in rows],rows))) for arm in rows[0]['arms']}
        reel=np.concatenate(reels[source]);display=min(1.,.9/max(np.max(abs(reel)),1e-30));sf.write(auditions/(source+'-factorial.wav'),reel*display,24000,subtype='PCM_16')
        save(auditions/(source+'-order.json'),dict(pairs=study.p['auditions'],order=['reference','baseline','balance','texture challenger','both','native excitation'],commonDisplayGain=display))
    modulation=[]
    for rate,mix in study.p['texture']:
        multiplier=study.balance.texture(np.ones(24000),rate,mix);spectrum=abs(np.fft.rfft(multiplier))/24000
        modulation.append(dict(rateHz=rate,cloneMix=mix,meanMultiplier=float(multiplier.mean()),minimum=float(multiplier.min()),maximum=float(multiplier.max()),
            fractionalHalfDepth=float((multiplier.max()-multiplier.min())/(2*multiplier.mean())),measuredCosineAmplitude=float(2*spectrum[int(rate)]),
            otherBinMaximum=float(np.max(np.delete(spectrum,[0,int(rate)]))),branch='Beforebody,constantgate',shape='One cosine; each input sinusoid creates carrier and two sidebands before body filtering'))
    save(out/'modulation.json',modulation)
    native_renders=read(out/'training-renders.json')['nativeRenders']+study.probe.calls
    if native_renders>study.p['nativeRenderBudget']:raise ValueError('Total native render budget exceeded')
    save(out/'render-counts.json',dict(totalNativeRenders=native_renders,budget=study.p['nativeRenderBudget']))
    save(out/'reference-benchmark.json',{s:{role:read(study.parent/'summary.json')[s][role]['realRealHarmonicPercent'] for role in ('train','development','evaluation')} for s in SOURCES})
    save(out/'summary.json',summary);save(out/'diagnostics.json',details);save(out/'patterns.json',patterns);save(out/'proofs.json',proofs)
    report(out);protocol(out);archive.finish(out)


def report(out):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    p=read(out/'protocol.json');curves=read(out/'curves.json');patterns=read(out/'patterns.json');summary=read(out/'summary.json');choices=read(out/'frozen.json');training=read(out/'training.json')
    fig,axes=plt.subplots(2,3,figsize=(15,9),layout='constrained')
    for row,source in enumerate(SOURCES):
        for coordinate in p['coordinates']:
            data=curves[source][coordinate];axes[row,0].plot(np.arange(12),data['db'],'o-',label=coordinate)
        axes[row,0].set(title=source+' training diagnostic curves',xlabel='Knot index (different coordinates/support)',ylabel='Requested amplitude gain (dB)');axes[row,0].legend()
        data=[r for r in patterns if r['source']==source]
        for role in ('train','development','evaluation'):
            rows=[r for r in data if r['role']==role];axes[row,1].scatter([r['f0'] for r in rows],[r['excessPeakHz'] for r in rows],label=role)
        axes[row,1].set(title='Largest normalized spectral excess, 30–3600Hz',xlabel='Reference F0 (Hz)',ylabel='Excess frequency (Hz)');axes[row,1].legend()
        native=training[source]['native'];plot=axes[row,2].scatter([r['rolloff'] for r in native],[r['damping'] for r in native],c=[100*np.sqrt(r['loss']) for r in native],cmap='viridis_r',s=60)
        axes[row,2].set(title='Native source training surface',xlabel='Harmonic rolloff exponent',ylabel='Source harmonic damping');fig.colorbar(plot,ax=axes[row,2],label='Envelope distance')
    fig.savefig(out/'balance-study.png',dpi=150);plt.close(fig)
    body='<!doctype html><meta charset="utf-8"><title>Luthier spectral balance</title><style>body{font:16px system-ui;max-width:1200px;margin:30px auto;padding:20px;line-height:1.5}img,audio{width:100%}</style><h1>Fixed-body spectral balance and texture</h1><p><a href="diagnostics.json">Primary full-domain reference-percentile, missing/excess and temporal diagnostics</a>. Frozen reference pitch/slow-amplitude controls; fast modulation and diagnostic filtering explicitly change texture. Previously exposed evaluation notes are not fresh validation.</p><img src="balance-study.png">'
    for source in SOURCES:
        choice=choices[source];body+=f'<h2>{source}</h2><p>Diagnostic balance: {choice["balance"]["coordinate"]}, strength {choice["balance"]["strength"]}. Nonzero texture challenger: {choice["textureChallenger"]["rate"]}Hz, clone {choice["textureChallenger"]["mix"]}. Best texture including null: {choice["textureSelected"]["mix"]}. Native source: rolloff {choice["native"]["rolloff"]}, damping {choice["native"]["damping"]}.</p>'
        for role in ('train','development','evaluation'):
            values=summary[source][role];body+='<p>'+role+': '+', '.join(f'{arm} {values[arm]["harmonicPercent"]:.2f}' for arm in ('baseline','balance','texture','both','native'))+' (harmonic-envelope distance).</p>'
        body+=f'<p>Each note: reference → baseline → balance → texture challenger → both → native excitation. One common listening gain; diagnostic arms preserve baseline energy across four receivers, native uses a training-only recording scalar.</p><audio controls src="auditions/{source}-factorial.wav"></audio>'
    body+='<p>Filters are offline, note-conditioned diagnostics, not physical instruments. Post-body EQ and pre-body excitation changes do not uniquely identify a cause. Curves have different supported degrees of freedom; their training coverage is in <a href="curves.json">curves.json</a>. Realized FIRs and both compensated/uncompensated outputs are in waves/. Nonzero texture is a challenger even when worse. No Gaussian noise, accepted-model changes or promotion.</p><p><a href="protocol.json">Protocol</a> · <a href="frozen.json">Frozen choices and near-optimal coefficient regions</a> · <a href="summary.json">All controls</a></p>'
    (out/'report.html').write_text(body)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    r=sub.add_parser('register');r.add_argument('parent',type=Path);r.add_argument('output',type=Path)
    for name in ('run','fit','evaluate','audit'):sub.add_parser(name).add_argument('output',type=Path)
    a=parser.parse_args(argv)
    if a.command=='register':register(a.parent,a.output)
    elif a.command=='run':fit(a.output);evaluate(a.output)
    elif a.command=='fit':fit(a.output)
    elif a.command=='evaluate':evaluate(a.output)
    else:protocol(a.output,False);archive.verify(a.output);print('Audit passed')

if __name__=='__main__':main()
