"""Frozen native-model transfer audit; does not fit or promote an instrument."""
from hashlib import sha256
from pathlib import Path
import json
import math
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly,correlate,find_peaks
from scripts.ukulele_reference_sources import ROOT,DATA,OUTPUT,write_json
from scripts.ukulele_fit_study import services,profile_from_dict

STUDY=OUTPUT/'transfer-v1'


def checksum(path):
    digest=sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda:stream.read(65536),b''):digest.update(chunk)
    return digest.hexdigest()


def headers():
    manifest=json.loads((OUTPUT/'freesound-originals.json').read_text());rows=[]
    for entry in manifest['files']:
        path=DATA/entry['path']
        if checksum(path)!=entry['sha256']:raise ValueError('Original bytes changed')
        with sf.SoundFile(path) as source:
            rows.append(dict(id=entry['id'],frames=source.frames,rate=source.samplerate,channels=source.channels,
                format=source.format,subtype=source.subtype,seconds=source.frames/source.samplerate))
    write_json(STUDY/'headers.json',dict(records=rows,originalManifestSha256=checksum(OUTPUT/'freesound-originals.json'),audioDecoded=False))
    print('Verified headers for '+str(len(rows))+' recordings; no waveform reads')


def register():
    path=STUDY/'protocol.json'
    if path.exists():raise ValueError('Transfer protocol already frozen')
    metadata=json.loads((OUTPUT/'freesound-metadata.json').read_text());lookup={r['id']:r for r in metadata['records']}
    reservations=json.loads((OUTPUT/'reservations-v2.json').read_text())
    inventory=json.loads((STUDY/'headers.json').read_text());header_lookup={r['id']:r for r in inventory['records']}
    selection=json.loads((ROOT/'build/ukulele-fit-v1/selection.json').read_text())
    candidates={key:selection['candidates'][key]['profile'] for key in ('baseline','source-1','body-1')}
    slots=[]
    for row in reservations['records']:
        if row['role']=='transfer-audit-then-development' and row['microphone']=='NT5':
            record=lookup[row['id']];header=header_lookup[row['id']]
            if header['rate']!=48000 or header['channels']!=2 or header['seconds']>15:raise ValueError('Unexpected designated note header')
            slots.append(dict(id=row['id'],group=row['group'],classification=record['classification']))
    if len(slots)!=16:raise ValueError('Expected four strings times four designated frets')
    payload=dict(version=1,slots=slots,candidates=candidates,
        inputs={name:checksum(OUTPUT/name) for name in ('freesound-originals.json','freesound-metadata.json','reservations-v2.json')},
        headerSha256=checksum(STUDY/'headers.json'),codeSha256=checksum(Path(__file__)),
        nativeCode={name:checksum(ROOT/name) for name in ('src/submediant/ukulele_calibration.py','src/submediant/ukulele_dsp.py','src/submediant/ukulele_profile.py')},
        observation='NT5 L primary, R sensitivity with same L-derived onset and f0. No highpass/EQ or stereo averaging. No microphone matching or gain fit.',
        segmentation='First5ms RMS block above5% of highest first2sec block RMS; refine start within that block to first sample>=1% first2sec peak; first900ms only; no best-hit search.',
        quality='Original WAV<=15sec stereo48k, finite normalized values; selected900ms primarychannelpeak<.9999, earlypeak>1e-5, >=900ms afteronset. Isolation:20ms energy bins, from80ms onward flag any bin>4x minimumpreceding3bins AND >15%highestbin. This conservative reattack gate can miss softer excitations. Independent autocorrelation100..2000Hz on50–300ms: firstlocalpeak>=90%max, max>=.6 and pitchwithin50cents; FFT32768 logparabolic f0 within50cents. Anyfailure retained. Right-channel failures do not exclude left; candidate failures do not remove reference slots.',
        objective='Existing117term weighted11absolute/11relative/7temporal feature vector, identical900ms protocol; no recording filter. Report paired-slot mean, perstring/perfret, eachslot; incomplete coverage is not full-corpus success.',
        work='16 slots x3 candidates=48 native 900ms renders maximum. No optimizer, repeated fit, or candidate selection.',
        strumCalibration='Separate subsequent calibration exercise on designated IDs726819/726820. Inspect only this calibration material before choosing transcription method. No strum estimator is validated or frozen by this note protocol.',
        outcome='Descriptive transfer audit only; candidates and default unchanged. Reserved fret/old-session/other-strum/Mahalo groups remain unopened.')
    with path.open('x') as stream:json.dump(payload,stream,indent=2);stream.write('\n')
    print(path)


def verify():
    protocol=json.loads((STUDY/'protocol.json').read_text())
    if checksum(Path(__file__))!=protocol['codeSha256']:raise ValueError('Frozen audit code changed')
    for name,digest in protocol['inputs'].items():
        if checksum(OUTPUT/name)!=digest:raise ValueError('Frozen input changed')
    for name,digest in protocol['nativeCode'].items():
        if checksum(ROOT/name)!=digest:raise ValueError('Native implementation changed')
    return protocol


def decode(sound_id,max_seconds):
    manifest=json.loads((OUTPUT/'freesound-originals.json').read_text())
    entry=next(r for r in manifest['files'] if r['id']==sound_id);path=DATA/entry['path']
    if checksum(path)!=entry['sha256']:raise ValueError('Original bytes changed')
    with sf.SoundFile(path) as source:
        if source.samplerate!=48000 or source.channels!=2 or source.format!='WAV' or source.frames>48000*max_seconds:
            raise ValueError('Decode header budget exceeded')
        values=source.read(source.frames+1,dtype='float64',always_2d=True)
        if len(values)!=source.frames:raise ValueError('Decode length mismatch')
    if not np.isfinite(values).all() or np.max(abs(values))>1:raise ValueError('Invalid reference')
    return resample_poly(values,1,2,axis=0)


def onset(values):
    window=values[:48000];peak=float(np.max(abs(window)))
    if peak<1e-5:raise ValueError('Missing attack')
    blocks=window[:len(window)//120*120].reshape(-1,120);energy=np.mean(blocks*blocks,axis=1)
    index=int(np.flatnonzero(energy>=energy.max()*.05**2)[0])*120
    active=np.flatnonzero(abs(values[index:index+120])>=peak*.01)
    start=index+(int(active[0]) if len(active) else 0)
    if len(values)-start<21600:raise ValueError('Insufficient post-onset support')
    return start


def fundamental(values,pitch):
    segment=values[1200:7200];segment=segment-segment.mean();nominal=440*2**((pitch-69)/12)
    correlation=correlate(segment,segment,mode='full',method='fft')[len(segment)-1:]
    cumulative=np.r_[0,np.cumsum(segment*segment)];lags=np.arange(12,241)
    norm=correlation[lags]/np.sqrt(np.maximum(cumulative[len(segment)-lags]*(cumulative[-1]-cumulative[lags]),1e-30))
    peaks,_=find_peaks(norm)
    if not len(peaks) or norm[peaks].max()<.6:raise ValueError('Ambiguous autocorrelation pitch')
    index=int(peaks[norm[peaks]>=.9*norm[peaks].max()][0]);a,b,c=norm[index-1:index+2]
    independent=24000/(lags[index]+.5*(a-c)/(a-2*b+c))
    if abs(1200*np.log2(independent/nominal))>50:raise ValueError('Independent pitch gate failed')
    power=abs(np.fft.rfft(segment*np.hanning(len(segment)),32768))**2;hz=np.fft.rfftfreq(32768,1/24000)
    indexes=np.flatnonzero((hz>=nominal*2**(-50/1200))&(hz<=nominal*2**(50/1200)))
    index=int(indexes[np.argmax(power[indexes])]);a,b,c=np.log(np.maximum(power[index-1:index+2],1e-30))
    f0=float((index+.5*(a-c)/(a-2*b+c))*24000/32768)
    if abs(1200*np.log2(f0/nominal))>50:raise ValueError('FFT pitch gate failed')
    return f0


def serial(value):return {k:v.tolist() if isinstance(v,np.ndarray) else v for k,v in value.items() if k!='vector'}


def isolated(values):
    if np.max(abs(values))>=.9999:raise ValueError('Selected channel excerpt clips')
    energy=np.mean(values[:len(values)//480*480].reshape(-1,480)**2,axis=1)
    repeated=[i*480 for i in range(4,len(energy)) if energy[i]>4*max(float(energy[i-3:i].min()),1e-20) and energy[i]>.15*energy.max()]
    if repeated:raise ValueError('Possible additional excitation at frames '+str(repeated))


def evaluate():
    protocol=verify();renderer,features=services();rows=[]
    with (STUDY/'audit-opened.json').open('x') as stream:json.dump(dict(protocolSha256=checksum(STUDY/'protocol.json')),stream)
    for slot in protocol['slots']:
        row=dict(slot)
        try:
            values=decode(slot['id'],15);start=onset(values[:,0]);clip=values[start:start+21600];c=slot['classification']
            isolated(clip[:,0]);f0=fundamental(clip[:,0],c['midi']);left=features.measure(clip[:,0],f0)
            try:
                isolated(clip[:,1]);right=features.measure(clip[:,1],f0)
            except ValueError as error:right=None;row['rightError']=str(error)
            row.update(status='ok',onsetFrame=start,f0=f0,referenceLeft=serial(left),referenceRight=serial(right) if right is not None else None,candidates={})
        except ValueError as error:
            row.update(status='failed',error=str(error));rows.append(row);continue
        for key,data in protocol['candidates'].items():
            try:
                wave=renderer.render(profile_from_dict(data),c['midi'],f0,voice={'G':'string-1','C':'string-2','E':'string-3','A':'string-4'}[c['string']])
                measured=features.measure(wave,f0)
                loss=lambda r:float((measured['vector']-r['vector'])@(measured['vector']-r['vector']))
                row['candidates'][key]=dict(status='ok',leftLoss=loss(left),rightLoss=loss(right) if right is not None else None,features=serial(measured))
            except ValueError as error:row['candidates'][key]=dict(status='failed',error=str(error),leftLoss=None,rightLoss=None)
        rows.append(row)
    accepted=[r for r in rows if r['status']=='ok'];summary={}
    for key in protocol['candidates']:
        summary[key]={}
        for field in ('leftLoss','rightLoss'):
            subset=accepted if field=='leftLoss' else [r for r in accepted if r['referenceRight'] is not None]
            values=[r['candidates'][key][field] for r in subset]
            summary[key][field]=float(np.mean(values)) if values and all(v is not None for v in values) else None
            summary[key][field+'Slots']=len(values)
    write_json(STUDY/'results.json',dict(requested=len(rows),accepted=len(accepted),summary=summary,rows=rows,
        protocolSha256=checksum(STUDY/'protocol.json'),selection='none; descriptive fixed-candidate comparison'))
    print(json.dumps(dict(requested=len(rows),accepted=len(accepted),summary=summary),indent=2))


def run(action):
    if action=='headers':headers()
    elif action=='register':register()
    elif action=='evaluate':evaluate()
    else:raise ValueError('Unknown transfer action')
