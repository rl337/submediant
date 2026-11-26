"""Explicitly in-sample inspection and reconstruction of one open-C6 recording."""
import json
import numpy as np
import soundfile as sf
from scipy.signal import find_peaks
from scripts.ukulele_transfer_audit import decode,onset,STUDY,checksum,verify
from scripts.ukulele_reference_sources import write_json


def inspect():
    verify();values=decode(726819,120)[:,0];start=onset(values)
    excerpt=values[start:start+6*24000];bins=excerpt[:len(excerpt)//120*120].reshape(-1,120)
    rms=np.sqrt(np.mean(bins*bins,axis=1));smooth=np.convolve(rms,np.ones(4)/4,mode='same')
    peaks,_=find_peaks(smooth,distance=20,prominence=.08*smooth.max())
    rows=[]
    for a in range(0,48000,240):
        clip=excerpt[a:a+960];t=np.arange(len(clip))/24000;window=np.hanning(len(clip))
        powers=[float(abs(np.sum(clip*window*np.exp(-2j*np.pi*(440*2**((pitch-69)/12))*t)))**2) for pitch in (67,60,64,69)]
        rows.append(dict(seconds=a/24000,fundamentalPower=powers))
    estimated=[];power=np.array([r['fundamentalPower'] for r in rows])
    for i,string in enumerate(('G','C','E','A')):
        threshold=.2*power[:,i].max();cross=int(np.flatnonzero(power[:,i]>=threshold)[0])
        local,_=find_peaks(power[:,i],distance=10,prominence=.2*power[:,i].max())
        estimated.append(dict(string=string,thresholdWindowStartSeconds=cross*.01,
            prominentWindowPeaksSeconds=(local*.01).tolist(),peakPower=float(power[:,i].max())))
    write_json(STUDY/'strum-inspection.json',dict(sourceId=726819,channel=0,sourceOnsetFrame=start,
        seconds=len(values)/24000,earlyPeaksSeconds=(peaks*.005).tolist(),earlyFundamentalEnvelope=rows,
        approximateStringEntries=estimated,
        qualification='Calibration material opened for transcription inspection only. Spectral windows smear onset and harmonics leak across strings. No instrument fit.'))
    sf.write(STUDY/'strum-calibration-first-six-seconds.wav',excerpt,24000,subtype='PCM_16')
    print(json.dumps(dict(onsetSeconds=start/24000,peaksSeconds=(peaks*.005).tolist(),approximateStringEntries=estimated),indent=2))


def run(action):
    if action=='inspect':inspect()
    elif action=='render':render()
    elif action=='audition':audition()
    else:raise ValueError('Unknown strum calibration action')


def render():
    """Audition a declared approximate transcription without fitting parameters."""
    from scripts.ukulele_fit_study import services,profile_from_dict
    from submediant.ukulele_equipment import UkuleleDefinition
    from submediant.ukulele_dsp import UkuleleStringBank
    from submediant.performance_model import Note
    from submediant.equipment_dsp import finite_convolve
    verify()
    protocol=json.loads((STUDY/'protocol.json').read_text())
    inspection=json.loads((STUDY/'strum-inspection.json').read_text())
    schedule=[dict(string=i,pitch=p,seconds=s,velocity=.7) for i,p,s in
        ((1,67,0.),(2,60,.29),(3,64,.82),(4,69,1.19))]
    plan=dict(schedule=schedule,frames=96000,sampleRate=24000,
        qualification='In-sample approximate slow C6 sweep transcription. Equal velocities assumed; timing and string dynamics are not independently predicted. No model fit or promotion.',
        inspectionSha256=checksum(STUDY/'strum-inspection.json'),
        protocolSha256=checksum(STUDY/'protocol.json'),
        normalization='Each listening clip scaled to RMS .035 over its first two seconds; fixed-gain native clips also retained.')
    plan_path=STUDY/'strum-render-plan.json'
    if plan_path.exists():
        if json.loads(plan_path.read_text())!=plan:raise ValueError('Strum render plan changed')
    else:write_json(plan_path,plan)
    renderer,_=services();frames=plan['frames'];start=inspection['sourceOnsetFrame']
    reference=decode(726819,120)[start:start+frames,0]
    if len(reference)!=frames:raise ValueError('Short reference excerpt')
    signals={'recording':reference}
    notes=tuple(Note(f'pluck-{e["string"]}',round(e['seconds']*24000),72000,e['pitch'],e['velocity'],f'string-{e["string"]}') for e in schedule)
    for key,data in protocol['candidates'].items():
        profile=profile_from_dict(data)
        bank=UkuleleStringBank(UkuleleDefinition('uke','C6 calibration',level=1,profile=profile),renderer.compiler)
        source=bank.process(notes,{},frames).outputs['out']
        signals[key]=finite_convolve(source,renderer.body.kernel(profile),frames)
    records={}
    for key,values in signals.items():
        rms=float(np.sqrt(np.mean(values[:48000]**2)))
        if not np.isfinite(values).all() or rms<=0:raise ValueError('Invalid audition')
        matched=values*(.035/rms)
        if np.max(abs(matched))>=1:raise ValueError('Audition would clip')
        sf.write(STUDY/f'c6-{key}-fixed.wav',values,24000,subtype='FLOAT')
        path=STUDY/f'c6-{key}-matched.wav';sf.write(path,matched,24000,subtype='PCM_16')
        records[key]=dict(rmsFirstTwoSeconds=rms,gain=.035/rms,path=str(path),sha256=checksum(path))
    write_json(STUDY/'strum-render-results.json',dict(planSha256=checksum(plan_path),clips=records,
        qualifications=['Four-second cropped listening excerpts, not complete native tails.',
            'Slow spread chord, not a typical rapid strum. Extra broadband peak near .925 seconds remains unexplained and unmodelled.',
            'RMS matching controls listening level, not excitation force or dynamics.']))
    print(json.dumps(records,indent=2))


def audition():
    """User-directed listening balance; not a measured loudness calibration."""
    reference,rate=sf.read(STUDY/'c6-recording-matched.wav')
    model,model_rate=sf.read(STUDY/'c6-source-1-matched.wav')
    if rate!=model_rate or reference.shape!=model.shape:
        raise ValueError('Comparison formats differ')
    adjustment_db=-6.0
    adjusted=model*10**(adjustment_db/20)
    combined=np.concatenate((reference,np.zeros(rate),adjusted))
    if not np.isfinite(combined).all() or np.max(abs(combined))>=1:
        raise ValueError('Invalid comparison audio')
    path=STUDY/'c6-recording-then-source-1-minus6db.wav'
    sf.write(path,combined,rate,subtype='PCM_16')
    write_json(STUDY/'strum-audition-balance.json',dict(path=str(path),
        order=['recording','one second silence','source-1'],modelAdjustmentDb=adjustment_db,
        qualification='Listening adjustment following user feedback, not measured perceptual loudness matching. Instrument and audit results unchanged.',
        inputs={name:checksum(STUDY/name) for name in
            ('c6-recording-matched.wav','c6-source-1-matched.wav')},sha256=checksum(path)))
    print(path)
