"""Retrospective shared diagnostics of the pinned native mallet instruments."""
from hashlib import sha256
from pathlib import Path
import json
import zipfile
import numpy as np
from pyiv import get_injector
from submediant.component_model import require,identity
from submediant.instrument_timbre import TimbreAnalysisConfig,InstrumentTimbreAnalyzer
from submediant.studio_instruments import RecipeRenderer
from submediant.xylophone_dsp import XylophoneKernelProvider,XylophonePreparationOptions
from submediant.marimba_dsp import MarimbaKernelProvider,MarimbaResponseRenderer,MarimbaPreparationOptions
from scripts.instrument_timbre_study import write_new

ROOT=Path(__file__).resolve().parents[1]


def checksum(path):
    h=sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(65536),b''):h.update(block)
    return h.hexdigest()


class BackfillConfig(TimbreAnalysisConfig):
    def configure(self):
        super().configure()
        self.register(RecipeRenderer,RecipeRenderer,singleton=True)
        self.register_instance(XylophonePreparationOptions,XylophonePreparationOptions())
        self.register(XylophoneKernelProvider,XylophoneKernelProvider,singleton=True)
        self.register(MarimbaResponseRenderer,MarimbaResponseRenderer,singleton=True)
        self.register_instance(MarimbaPreparationOptions,MarimbaPreparationOptions())
        self.register(MarimbaKernelProvider,MarimbaKernelProvider,singleton=True)


def summary(rows):
    def stats(values):
        present=[v for v in values if v is not None]
        return dict(available=len(present),requested=len(values),
            mean=float(np.mean(present)) if present else None,
            median=float(np.median(present)) if present else None,
            minimum=float(min(present)) if present else None,maximum=float(max(present)) if present else None,
            positive=sum(v>0 for v in present),negative=sum(v<0 for v in present))
    result={}
    for family in sorted({r['family'] for r in rows}):
        for condition in sorted({r['condition'] for r in rows if r['family']==family}):
            group=[r for r in rows if r['family']==family and r['condition']==condition]
            brightness=[r['timbre']['predictedMinusReference']['brightness'] for r in group]
            bands=[b for r in group for b in r['timbre']['predictedMinusReference']['decay']]
            per_band=[]
            for index in range(len(group[0]['timbre']['reference']['partials'])):
                pairs=[(r['timbre']['reference']['partials'][index].get('decay',{}).get('slopeDbPerSecond'),
                        r['timbre']['predicted']['partials'][index].get('decay',{}).get('slopeDbPerSecond')) for r in group]
                paired=[(a,b) for a,b in pairs if a is not None and b is not None]
                per_band.append(dict(band=index+1,ratio=group[0]['timbre']['reference']['partials'][index]['ratio'],
                    pairedNotes=len(paired),requestedNotes=len(group),
                    referenceSlope=stats([a for a,b in paired]),nativeSlope=stats([b for a,b in paired]),
                    deltaSlope=stats([b-a for a,b in paired])))
            result[family+'/'+condition]=dict(notes=len(group),
                attackCentroidDeltaHz=stats([b[0]['centroidHz'] for b in brightness]),
                attackCentroidDeltaOverF0=stats([b[0]['centroidOverF0'] for b in brightness]),
                earlySustainCentroidDeltaHz=stats([b[1]['centroidHz'] for b in brightness]),
                attackAbove4F0DeltaPercentagePoints=stats([100*b[0]['above4F0Share'] if b[0]['above4F0Share'] is not None else None for b in brightness]),
                decaySlopeDeltaDbPerSecond=stats([b['slopeDbPerSecond'] for b in bands]),decayByBand=per_band,
                partialAvailability={side:dict(total=sum(len(r['timbre'][side]['partials']) for r in group),
                    bandAvailable=sum(b['status']=='band-energy-only' for r in group for b in r['timbre'][side]['partials']),
                    decayAvailable=sum(b.get('decay',{}).get('status')=='ok' for r in group for b in r['timbre'][side]['partials']),
                    renewedAfterCutoff=sum(b.get('decay',{}).get('renewedEnergyAfterCutoff',False) for r in group for b in r['timbre'][side]['partials'])) for side in ('reference','predicted')})
    return result


def shared_decay_sensitivity(timbre):
    """Fixed 40–120 ms window; neither signal chooses the other's fit interval."""
    times=np.array(timbre['reference']['trajectorySeconds']);frames=np.rint(times*24000).astype(int)
    indexes=np.flatnonzero((frames>=960)&(frames<=2880));rows=[]
    for a,b in zip(timbre['reference']['partials'],timbre['predicted']['partials']):
        row=dict(ratio=a['ratio'],status='unavailable',reason='insufficient common above-cutoff support')
        if len(indexes)>=6 and frames[indexes[-1]]-frames[indexes[0]]>=1920 and all(
                p['status']=='band-energy-only' and all(p['relativeDb'][i] is not None for i in indexes) for p in (a,b)):
            fits=[]
            for p in (a,b):
                y=np.array([p['relativeDb'][i] for i in indexes]);x=times[indexes]
                slope,intercept=np.polyfit(x,y,1);variance=float(np.sum((y-y.mean())**2))
                r2=1-float(np.sum((y-(slope*x+intercept))**2))/variance if variance>1e-20 else 0
                valid=slope<0 and y[0]-y[-1]>=3 and r2>=.8 and not np.any(y-np.minimum.accumulate(y)>3)
                fits.append(dict(status='ok' if valid else 'unavailable',slopeDbPerSecond=float(slope) if valid else None,rSquared=float(r2)))
            row.update(status='ok' if all(f['status']=='ok' for f in fits) else 'unavailable',
                reason=None if all(f['status']=='ok' for f in fits) else 'shared-window decay fit criteria not met',
                reference=fits[0],predicted=fits[1],frames=len(indexes))
        rows.append(row)
    return dict(startSeconds=.04,endSeconds=.12,timeConvention='Hann-frame centers; each 40 ms window extends 20 ms on either side',bands=rows,
        qualification='Separate fixed-window sensitivity, not a replacement for post-peak decay; both trajectories must remain above their original cutoffs.')


def annotate(rows):
    for row in rows:
        report=row['timbre'];factor=2**(row['pitchErrorCents']/1200)
        row['frequencyAttribution']=[]
        for p in report['reference']['partials']:
            center=p['centerHz']*factor;lo,hi=p['supportHz'];margin=min(center-lo,hi-center)
            row['frequencyAttribution'].append(dict(ratio=p['ratio'],declaredNativeCenterHz=center,
                centerBasis='unquantized analytic target; quantized VM pole frequencies not measured' if row.get('family')=='xylophone' else 'compiled response modal target',
                distanceToBandBoundaryHz=margin,inside=margin>=0,
                qualification='Center containment only; neighboring energy, leakage and reference mode identity remain unresolved.'))
        row['sharedWindowSensitivity']=shared_decay_sensitivity(report)


def run(output=None):
    from scripts.fitted_bridge_evidence import verify_archive
    from submediant.mallet_response_graph import ResponseParameters,MalletResponseRenderer,RATIOS
    from submediant.mallet_transfer_study import read_scale
    from submediant.marimba_reference import read_marimba_scale
    from submediant.xylophone_profile import load_xylophone_profile
    from submediant.marimba_equipment import MarimbaDefinition
    from submediant.sonic_model import digest
    output=output or ROOT/'build/mallet-timbre-v4'
    require(not output.exists(),'Backfill output already exists; preserve evidence')
    xylo_run=ROOT/'build/mallet-transfer-v2';marimba_run=ROOT/'build/marimba-validation-v1'
    frozen=verify_archive(xylo_run)
    xylo_eval=json.loads((xylo_run/'evaluation.json').read_text())
    require(xylo_eval['freeze_sha256']==frozen['freeze_sha256'],'Xylophone evaluation freeze mismatch')
    marimba=json.loads((marimba_run/'fit.json').read_text());expected=marimba.pop('freeze_sha256')
    require(digest(marimba)==expected,'Marimba freeze changed')
    evaluation=json.loads((marimba_run/'evaluation.json').read_text())
    require(evaluation['freeze_sha256']==expected,'Marimba evaluation freeze mismatch')
    with zipfile.ZipFile(marimba_run/'source.zip') as archive:
        for name,h in marimba['registration']['code_sha256'].items():
            require(sha256(archive.read(name)).hexdigest()==h,'Archived marimba source changed')
    from scripts.marimba_baseline_archive import BASE,load_archived_baseline
    profile=load_xylophone_profile();definition=MarimbaDefinition('marimba','Audit',level=1,profile=load_archived_baseline())
    require(profile.source_freeze_sha256==frozen['freeze_sha256'],'Packaged xylophone freeze mismatch')
    parameters=ResponseParameters(**frozen['fit']['candidates'][profile.candidate]['parameters'])
    require(identity(parameters)==profile.parameter_identity,'Packaged xylophone candidate mismatch')
    require(definition.profile.model.identity==evaluation['candidates']['register']['model_identity'],'Packaged marimba differs from evaluated model')
    sources={}
    for directory,hashes in ((ROOT/'.env/data/xylophone-iowa',frozen['source_sha256']),
                            (ROOT/'.env/data/marimba-transfer-v1',marimba['registration']['source_sha256'])):
        for name,h in hashes.items():
            path=directory/name;require(checksum(path)==h,'Reference bytes changed: '+name);sources[str(path.relative_to(ROOT))]=h
    evidence_paths=[xylo_run/'fit.freeze.json',xylo_run/'evaluation.json',marimba_run/'fit.json',marimba_run/'evaluation.json',
        ROOT/'src/submediant/data/xylophone/effective-tilt-v2.json',BASE]
    evidence={str(p.relative_to(ROOT)):checksum(p) for p in evidence_paths}
    code_paths=sorted((ROOT/'src/submediant').rglob('*.py'))+[Path(__file__),ROOT/'scripts/instrument_timbre_study.py']
    code={str(p.relative_to(ROOT)):checksum(p) for p in code_paths}
    output.mkdir(parents=True,exist_ok=False)
    with zipfile.ZipFile(output/'source.zip','x',compression=zipfile.ZIP_DEFLATED) as archive:
        for path in code_paths:archive.write(path,str(path.relative_to(ROOT)))
    write_new(output/'registration.json',dict(evidence=evidence,sources=sources,code=code,
        sourceArchiveSha256=checksum(output/'source.zip'),
        expectedNotes=dict(xylophone=38,marimba=24),
        qualification='Retrospective development diagnostics of shipped native profiles. Original test/training labels are historical only; no new holdout or fit. Runtime pins required. Dataset redistribution licensing and physical dimensions remain unresolved.'))
    injector=get_injector(BackfillConfig());analyzer=injector.inject(InstrumentTimbreAnalyzer)
    xylo_provider=injector.inject(XylophoneKernelProvider);marimba_provider=injector.inject(MarimbaKernelProvider)
    rows=[];conversion=[]
    for mallet in ('hardrubber','rosewood'):
        for label,first,count in (('F4B4',65,7),('C5B5',72,12)):
            hits,source=read_scale(ROOT/'.env/data/xylophone-iowa'/f'xylophone.{mallet}.mf.{label}.aif',mallet,first,count)
            conversion.append(source)
            for hit in hits:
                pin=profile.hit(hit.pitch,mallet);rendered=xylo_provider.prepare((pin,))[hit.pitch]
                f0=MalletResponseRenderer().mode_frequencies(parameters,hit.pitch)[0]
                rows.append(dict(family='xylophone',condition=mallet,pitch=hit.pitch,referenceOnsetFrame=hit.onset,
                    runtimePin=pin.wav_sha256,pitchErrorCents=float(1200*np.log2(f0/hit.measured_f0)),
                    timbre=analyzer.compare_render(hit.samples,rendered,sample_rate=24000,fundamental_hz=hit.measured_f0,
                        partial_ratios=RATIOS[:4],anchor_source='measured reference f0; four beam-prior ratios; native recipe not retuned')))
    for label,first in (('C3B3',48),('C4B4',60)):
        hits,source=read_marimba_scale(ROOT/'.env/data/marimba-transfer-v1'/f'Marimba.yarn.mf.{label}.aif',first)
        conversion.append(source)
        for hit in hits:
            pin=definition.profile.hit(hit.pitch);rendered=marimba_provider.prepare(definition,(pin,))[hit.pitch]
            modes=definition.profile.response(hit.pitch).modes;f0=modes[0].frequency_hz
            rows.append(dict(family='marimba',condition='yarn',pitch=hit.pitch,referenceOnsetFrame=hit.onset,
                runtimePin=pin.float64le_sha256,pitchErrorCents=float(1200*np.log2(f0/hit.measured_f0)),
                timbre=analyzer.compare_render(hit.samples,rendered,sample_rate=24000,fundamental_hz=hit.measured_f0,
                    partial_ratios=tuple(m.frequency_hz/f0 for m in modes),anchor_source='measured reference f0; packaged model ratios; native response not retuned')))
    require(len(rows)==62,'Incomplete note inventory')
    annotate(rows)
    require(all(checksum(ROOT/name)==h for name,h in {**sources,**evidence,**code}.items()),'Inputs changed during backfill')
    write_new(output/'report.json',dict(registrationSha256=checksum(output/'registration.json'),rows=rows,sourceConversions=conversion,
        summary=summary(rows),registerSummary=summary([dict(r,condition=r['condition']+'/MIDI-'+str(r['pitch']//12*12)+'-'+str(r['pitch']//12*12+11)) for r in rows]),
        interpretation='Deltas are native minus reference. Positive decay-slope delta is slower decay where both fits qualify. Means are descriptive, not pass/fail thresholds; ratios, capture chain and observation limits remain confounded.'))
    write_new(output/'complete.json',dict(reportSha256=checksum(output/'report.json'),notes=len(rows),runtimePinsVerified=62))
    print(json.dumps(summary(rows),indent=2))
