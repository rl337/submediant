"""Registered, bounded decay-only revision of the effective native marimba."""
from dataclasses import replace
from pathlib import Path
from hashlib import sha256
import argparse
import json
import zipfile
import numpy as np
from scipy.optimize import least_squares
from pyiv import get_injector
from submediant.component_model import require
from submediant.instrument_timbre import InstrumentTimbreAnalyzer
from submediant.marimba_transfer import MarimbaStudyConfig,MarimbaFeatures
from submediant.struck_bar_response import StruckBarRenderer
from submediant.sonic_model import SonicModel,SonicNote
from scripts.instrument_timbre_study import write_new
from scripts.mallet_timbre_backfill import checksum

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'build/marimba-damping-v1'
from scripts.marimba_baseline_archive import BASE


class DampingStudy:
    def __init__(self,renderer: StruckBarRenderer,features: MarimbaFeatures,timbre: InstrumentTimbreAnalyzer):
        self.renderer,self.features,self.timbre=renderer,features,timbre
    def response(self,old,x,pitch):
        u=(pitch-48)/23
        # Four fitted parameters: fundamental low/high, upper-band low endpoints.
        high=BASE_LAW['t60_high'];low=(np.exp(x[0]),np.exp(x[2]),np.exp(x[3]))
        end=(np.exp(x[1]),high[1],high[2])
        decay=np.exp((1-u)*np.log(low)+u*np.log(end))
        return replace(old,modes=tuple(replace(m,t60_seconds=float(t)) for m,t in zip(old.modes,decay)))
    def band_power(self,samples,f0,ratios):
        values=np.zeros(48000);values[:min(len(samples),48000)]=samples[:48000]
        hz=np.fft.rfftfreq(960,1/24000)
        masks=[abs(hz-f0*r)<=max(50,.03*f0*r) for r in ratios]
        return np.array([[float(power[m].sum()) for m in masks]
            for power in (self.timbre.spectrum(values[s:s+960])[0] for s in range(0,47041,240))])
    def residual(self,reference,predicted,mask):
        pieces=[]
        for band,indexes in enumerate(mask):
            if not indexes:continue
            a=reference[indexes,band];b=predicted[indexes,band]
            # Absolute floor fixed at registration, no candidate-dependent masks.
            a=10*np.log10(np.maximum(a,1e-16)/max(float(a[:3].mean()),1e-16))
            b=10*np.log10(np.maximum(b,1e-16)/max(float(b[:3].mean()),1e-16))
            pieces.append((b-a)/30/np.sqrt(len(a)))
        require(bool(pieces),'No fixed reference support')
        return np.concatenate(pieces)/np.sqrt(len(pieces))


class DampingConfig(MarimbaStudyConfig):
    def configure(self):
        super().configure();self.register(DampingStudy,DampingStudy,singleton=True)


# Immutable authored baseline coefficients copied from the pinned profile endpoints.
BASE_LAW=dict(t60_high=(2.5781845082345827,.060047168715231566,.06000000003745055))


def inputs():
    from submediant.marimba_reference import read_marimba_scale
    frozen=json.loads((ROOT/'build/marimba-validation-v1/fit.json').read_text())
    hits=[];hashes={}
    for label,pitch in (('C3B3',48),('C4B4',60)):
        name=f'Marimba.yarn.mf.{label}.aif';path=ROOT/'.env/data/marimba-transfer-v1'/name
        h=checksum(path);require(h==frozen['registration']['source_sha256'][name],'Reference hash changed')
        hashes[str(path.relative_to(ROOT))]=h;notes,_=read_marimba_scale(path,pitch);hits.extend(notes)
    model=SonicModel.parse(json.dumps(json.loads(BASE.read_text())['model']))
    require(tuple(m.t60_seconds for m in model.notes[-1].response.modes)==BASE_LAW['t60_high'],'Baseline high endpoints changed')
    return model,{h.pitch:h for h in hits},hashes


def code_paths():return sorted((ROOT/'src/submediant').rglob('*.py'))+[Path(__file__)]


def register():
    require(not OUT.exists(),'Experiment exists; preserve frozen evidence')
    model,hits,sources=inputs();engine=get_injector(DampingConfig()).inject(DampingStudy);masks={};coverage={}
    for note in model.notes:
        h=hits[note.pitch];ratios=tuple(m.frequency_hz/note.response.modes[0].frequency_hz for m in note.response.modes)
        report=engine.timbre.analyze(h.samples,sample_rate=24000,fundamental_hz=h.measured_f0,partial_ratios=ratios).report()
        times=np.array(report['trajectorySeconds']);selected=[]
        for band in report['partials']:
            d=band.get('decay',{});indexes=[]
            if d.get('status')=='ok' and not d.get('renewedEnergyAfterCutoff'):
                indexes=np.flatnonzero((times>=max(.04,d['startSeconds']))&(times<=min(.9,d['endSeconds']))).tolist()
                if len(indexes)<6 or (indexes[-1]-indexes[0])*240<1920:indexes=[]
            selected.append(indexes)
        require(bool(selected[0]),'Missing fundamental reference support')
        masks[str(note.pitch)]=selected;coverage[str(note.pitch)]=[len(x) for x in selected]
    low=model.notes[0].response.modes;high=model.notes[-1].response.modes
    baseline=np.log([low[0].t60_seconds,high[0].t60_seconds,low[1].t60_seconds,low[2].t60_seconds]).tolist()
    OUT.mkdir(parents=True)
    protocol=dict(version=1,objective='submediant.marimba-fixed-reference-decay-shape-v1',
        baselineSha256=checksum(BASE),sources=sources,code={str(p.relative_to(ROOT)):checksum(p) for p in code_paths()},
        training=list(range(48,72,2)),check=list(range(49,72,2)),masks=masks,coverage=coverage,
        parameters=['log fundamental low','log fundamental high','log second low','log third low'],
        fixedHighUpperEndpoints=BASE_LAW['t60_high'][1:],bounds=[.06,3],
        starts=[baseline,np.log([2.5,1.1,.6,.18]).tolist()],maxNfev=30,maxFitRenders=6000,
        objectiveDetail='40ms Hann/10ms hop band powers; fixed reference-quality postpeak masks40..900ms; each signal normalized by own first3 selected frame powers; floor1e-16; differences/30dB; equal notes then available bands then frames.',
        acceptance=dict(checkDecayRatio=.9,checkOriginalLossRatio=1.05,perCheckNoteOriginalLossRatio=1.25,lossFloor=1e-4,
            attackCentroidMeanAbsoluteErrorIncreaseHz=25,attackAbove4F0MeanAbsoluteErrorIncrease=.01),
        qualification='All recordings previously examined. Even-note fitting / odd-note development interpolation check; no independent holdout. Only effective envelope coefficients change; physical dimensions and redistribution licensing unresolved.')
    write_new(OUT/'protocol.json',protocol)
    with zipfile.ZipFile(OUT/'source.zip','x',compression=zipfile.ZIP_DEFLATED) as archive:
        for p in code_paths():archive.write(p,str(p.relative_to(ROOT)))
    print(json.dumps(dict(coverage=coverage,protocol=str(OUT/'protocol.json')),indent=2))


def checked():
    p=json.loads((OUT/'protocol.json').read_text())
    require(checksum(BASE)==p['baselineSha256'],'Baseline changed')
    for name,h in {**p['sources'],**p['code']}.items():require(checksum(ROOT/name)==h,'Frozen input/code changed: '+name)
    return p


def fit():
    p=checked();require(not (OUT/'fit.json').exists(),'Fit already frozen')
    model,hits,_=inputs();engine=get_injector(DampingConfig()).inject(DampingStudy)
    lookup={n.pitch:n.response for n in model.notes};ratios={pitch:tuple(m.frequency_hz/r.modes[0].frequency_hz for m in r.modes) for pitch,r in lookup.items()}
    targets={pitch:engine.band_power(hits[pitch].samples,hits[pitch].measured_f0,ratios[pitch]) for pitch in p['training']}
    calls=0
    def objective(x):
        nonlocal calls
        require(calls+12<=p['maxFitRenders'],'Fit render budget exhausted')
        rows=[]
        for pitch in p['training']:
            response=engine.response(lookup[pitch],x,pitch);samples=engine.renderer.render(response).samples;calls+=1
            predicted=engine.band_power(samples,hits[pitch].measured_f0,ratios[pitch])
            rows.append(engine.residual(targets[pitch],predicted,p['masks'][str(pitch)]))
        return np.concatenate(rows)/np.sqrt(12)
    best=np.array(p['starts'][0]);r=objective(best);best_loss=float(r@r);trials=[]
    for start in p['starts']:
        solved=least_squares(objective,start,bounds=(np.log(.06),np.log(3)),max_nfev=p['maxNfev'],diff_step=1e-3,ftol=1e-5,xtol=1e-5,gtol=1e-5)
        loss=float(solved.fun@solved.fun)
        trials.append(dict(parameters=solved.x.tolist(),loss=loss,converged=bool(solved.success),termination=solved.message,nfev=solved.nfev))
        if solved.success and loss<best_loss:best=solved.x;best_loss=loss
        print(json.dumps(dict(loss=loss,converged=bool(solved.success),renders=calls)),flush=True)
    checked();write_new(OUT/'fit.json',dict(parameters=best.tolist(),trainingLoss=best_loss,trials=trials,actualFitRenders=calls,protocolSha256=checksum(OUT/'protocol.json')))


def evaluate():
    p=checked();fitted=json.loads((OUT/'fit.json').read_text());require(fitted['protocolSha256']==checksum(OUT/'protocol.json'),'Fit protocol changed')
    require(not (OUT/'evaluation.json').exists(),'Evaluation already recorded')
    model,hits,_=inputs();engine=get_injector(DampingConfig()).inject(DampingStudy);rows=[];notes=[]
    for note in model.notes:
        hit=hits[note.pitch];response=engine.response(note.response,fitted['parameters'],note.pitch);notes.append(SonicNote(note.pitch,response))
        ratios=tuple(m.frequency_hz/note.response.modes[0].frequency_hz for m in response.modes)
        target=engine.band_power(hit.samples,hit.measured_f0,ratios);reference=engine.features.measure(hit.samples,hit.measured_f0);records={}
        for name,r in (('baseline',note.response),('candidate',response)):
            samples=engine.renderer.render(r).samples;power=engine.band_power(samples,hit.measured_f0,ratios)
            decay=engine.residual(target,power,p['masks'][str(note.pitch)]);actual=engine.features.measure(samples,hit.measured_f0)
            old=(actual['vector']-reference['vector'])*engine.features.scale
            diag=engine.timbre.compare_render(hit.samples,samples,sample_rate=24000,fundamental_hz=hit.measured_f0,partial_ratios=ratios,anchor_source='measured reference f0; unchanged native modal ratios')
            records[name]=dict(decayLoss=float(decay@decay),originalLoss=float(old@old),timbre=diag,peak=float(abs(samples).max()))
        rows.append(dict(pitch=note.pitch,split='training' if note.pitch in p['training'] else 'check',**records))
    summary={}
    for split in ('training','check'):
        selected=[r for r in rows if r['split']==split];summary[split]={}
        for name in ('baseline','candidate'):
            summary[split][name]={k:float(np.mean([r[name][k] for r in selected])) for k in ('decayLoss','originalLoss')}
            for k in ('centroidHz','above4F0Share'):
                summary[split][name][k+'MAE']=float(np.mean([abs(r[name]['timbre']['predictedMinusReference']['brightness'][0][k]) for r in selected]))
    a=p['acceptance'];old=summary['check']['baseline'];new=summary['check']['candidate']
    gates=dict(decay=new['decayLoss']<=a['checkDecayRatio']*old['decayLoss'],original=new['originalLoss']<=a['checkOriginalLossRatio']*old['originalLoss'],
        perNote=all(r['candidate']['originalLoss']<=a['perCheckNoteOriginalLossRatio']*max(r['baseline']['originalLoss'],a['lossFloor']) for r in rows if r['split']=='check'),
        brightness=new['centroidHzMAE']<=old['centroidHzMAE']+a['attackCentroidMeanAbsoluteErrorIncreaseHz'],
        highShare=new['above4F0ShareMAE']<=old['above4F0ShareMAE']+a['attackAbove4F0MeanAbsoluteErrorIncrease'],
        headroom=all(r['candidate']['peak']<1 for r in rows))
    candidate=SonicModel('marimba-damping-v2',tuple(notes),checksum(OUT/'fit.json'),p['qualification'])
    write_new(OUT/'candidate-model.json',json.loads(candidate.to_json()))
    write_new(OUT/'evaluation.json',dict(summary=summary,gates=gates,accepted=all(gates.values()),rows=rows,
        actualEvaluationRenders=48,fitSha256=checksum(OUT/'fit.json'),candidateIdentity=candidate.identity))
    print(json.dumps(dict(summary=summary,gates=gates,accepted=all(gates.values())),indent=2))


def main(arguments):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=('register','fit','evaluate'))
    args=parser.parse_args(arguments)
    {'register':register,'fit':fit,'evaluate':evaluate}[args.action]()
