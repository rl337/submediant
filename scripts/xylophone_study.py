"""Reproduce the experimental IDL → compiler → procedural xylophone audition.

Run from the repository root: PYTHONPATH=src python scripts/xylophone_study.py
Optional audio-only development fit: --iowa-aiff <local-file> (install .[research])
Downloads are deliberately outside this script and are never runtime inputs.
"""
import argparse
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import platform
import tempfile
from time import perf_counter
import wave
import numpy as np
from scipy.signal import find_peaks

from submediant.component_model import RATE,require
from submediant.instrument_description import InstrumentDescription,canonical_json
from submediant.xylophone_compiler import XylophoneCompiler,CompiledXylophone
from submediant.xylophone_runtime import BarStrike,xylophone_session
from submediant.reference_audio import read_reference_audio
from submediant.output_paths import check_output_paths

IOWA_URL='https://theremin.music.uiowa.edu/sound%20files/MIS/Percussion/Xylophone/xylophone.hardrubber.mf.C5B5.aif'
IOWA_SHA256='5c4b667c35ea9f787b3d6e4ff3c2375c19f99593f8518f00564e8215b12cf2aa'
PERMISSION_URL='https://theremin.music.uiowa.edu/MIS.html'


def study_spec():
    """An exploratory concert range with explicit unknown physical measurements."""
    def unknown(unit): return dict(value=None,unit=unit,provenance='unknown',source=None,uncertainty=None)
    bars=[dict(id=f'bar-{pitch}',pitch=pitch,length=unknown('mm'),width=unknown('mm'),thickness=unknown('mm'),
               density=unknown('kg/m3'),elasticModulus=unknown('GPa')) for pitch in range(53,109)]
    return InstrumentDescription.parse(canonical_json(dict(idlVersion='0.1-experimental',
        instrumentId='exploratory-concert-xylophone',family='tuned-bar-percussion',bars=bars,mallets=['hard','soft'],
        relations=[dict(kind='struck',source=m,target=b['id']) for m in ('hard','soft') for b in bars])))


def read_iowa(path):
    """Pinned one-file C5–B5 pilot, verified pitch ordering, no speculative labels."""
    from submediant.xylophone_fitting import CalibrationHit
    path=Path(path);digest=sha256(path.read_bytes()).hexdigest()
    require(digest==IOWA_SHA256,'Iowa reference pin mismatch; inspect/re-pin explicitly, do not relabel unknown audio')
    samples,conversion=read_reference_audio(path)
    rms=np.sqrt(np.mean(samples[:len(samples)//240*240].reshape(-1,240)**2,axis=1))
    peaks,_=find_peaks(rms,height=max(rms)*.1,distance=100,prominence=max(rms)*.08)
    require(len(peaks)==12,'Expected 12 isolated chromatic hits; manual onset investigation required')
    hits=[];onsets=[];cents=[]
    for pitch,peak in zip(range(72,84),peaks):
        # Search a 100 ms pre-peak window. Require three consecutive 1 ms
        # windows above 3% of the local peak to avoid single-sample noise.
        first=max(0,int(peak-10)*240);last=int(peak+1)*240
        energy=np.sqrt(np.mean(samples[first:last].reshape(-1,24)**2,axis=1))
        active=energy>max(energy)*.03
        starts=np.flatnonzero(np.convolve(active.astype(int),np.ones(3,dtype=int),'valid')==3)
        require(len(starts)>0,'No stable onset detected')
        onset=first+int(starts[0])*24
        hit=samples[onset:onset+12000]
        require(len(hit)==12000,'Incomplete reference hit')
        spectrum=np.abs(np.fft.rfft(hit,n=65536));freqs=np.fft.rfftfreq(65536,1/RATE)
        hz=freqs[np.argmax(spectrum)];target=440*2**((pitch-69)/12)
        offset=float(1200*np.log2(hz/target))
        require(abs(offset)<30,'Reference pitch order/tuning check failed')
        cents.append(offset);onsets.append(onset)
        hits.append(CalibrationHit(pitch,tuple(hit)))
    return tuple(hits),dict(url=IOWA_URL,sha256=digest,permission_source=PERMISSION_URL,
        permission_checked='2026-11-21',qualification='Audio-only; exact instrument model and bar dimensions unknown.',
        preprocessing='SoundFile decode, arithmetic mono downmix, SciPy 24 kHz resample; 1 ms RMS onset grid, 3-window threshold, no per-hit normalization.',
        conversion=conversion,
        onset_frames=onsets,measured_tuning_cents=cents,source_format='AIFF chromatic-scale hard-rubber mf file')


def audition_events():
    events=[];cues=[];frame=0
    def add(pitch,strength=.6,mallet='hard',step=6000):
        nonlocal frame
        events.append(BarStrike(f'hit-{len(events)}',frame,f'bar-{pitch}',strength,.37,mallet));frame+=step
    cues.append(dict(section='isolated dynamics and registers',start_frame=frame))
    for mallet in ('hard','soft'):
        for pitch in (53,72,84,96,108):
            for strength in (.2,.6,1.): add(pitch,strength,mallet,18000)
    cues.append(dict(section='chromatic concert range',start_frame=frame))
    for pitch in range(53,109): add(pitch,step=3600)
    cues.append(dict(section='repeated-note roll',start_frame=frame))
    for i in range(24): add(72,.35+.4*(i%4)/3,step=1200)
    cues.append(dict(section='arpeggio and short melody',start_frame=frame))
    for pitch in (60,64,67,72,76,79,84,79,76,72,67,64,72,74,76,79,77,76,74,72): add(pitch,step=6000)
    return tuple(events),frame,cues


def render_audition(model,path):
    events,authored,cues=audition_events();session=xylophone_session(model)
    digest=sha256();peak=0.;energy=0.;frames=0;start=perf_counter()
    # Stage WAV before publication. All inputs/outputs here live in the study directory.
    with tempfile.TemporaryDirectory(prefix='.xylophone-',dir=path.parent) as directory:
        staged=Path(directory)/'audition.wav'
        with wave.open(str(staged),'wb') as out:
            out.setnchannels(1);out.setsampwidth(2);out.setframerate(RATE)
            for block in session.blocks(events,authored):
                values=block.outputs['out'];peak=max(peak,float(np.max(np.abs(values),initial=0)))
                energy+=float(np.dot(values,values));frames+=len(values)
                payload=np.rint(values*32767).astype('<i2').tobytes();digest.update(payload);out.writeframesraw(payload)
        staged.replace(path)
    return dict(render_identity=session.identity,pcm_sha256=digest.hexdigest(),wav_sha256=sha256(path.read_bytes()).hexdigest(),
        peak=peak,rms=(energy/frames)**.5,frames=frames,seconds=frames/RATE,render_seconds=perf_counter()-start,
        event_count=len(events),cues=cues)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir',type=Path,default=Path('build/xylophone-study'))
    parser.add_argument('--iowa-aiff',type=Path)
    parser.add_argument('--max-evaluations',type=int,default=25)
    args=parser.parse_args()
    # Generated artifacts belong under the ignored root, never overwrite a source.
    root=Path('build').resolve();output=args.output_dir.resolve()
    require(output.is_relative_to(root) and output!=root,'Study output directory must be below build/')
    check_output_paths([args.iowa_aiff],[output/name for name in (
        'xylophone.idl.json','xylophone.compiled.json','audition.wav','audition-repeat.wav','report.json')])
    output.mkdir(parents=True,exist_ok=True)
    spec=study_spec();compiler=XylophoneCompiler();profile=None;calibration=None;source=None
    if args.iowa_aiff:
        from pyiv import get_injector
        from submediant.spectral_energy import BandAnalysisConfig,BandEnergyAnalyzer
        from submediant.xylophone_fitting import fit_profiles
        hits,source=read_iowa(args.iowa_aiff)
        analyzer=get_injector(BandAnalysisConfig()).inject(BandEnergyAnalyzer)
        profile,calibration=fit_profiles(spec,hits,((source['url'],source['sha256'],source['permission_source']),),
                                         analyzer=analyzer,max_evaluations=args.max_evaluations)
    model=compiler.compile(spec,profile,policy='pitch-anchored-prior')
    spec_path=output/'xylophone.idl.json';spec_path.write_text(spec.to_json()+'\n')
    model_path=output/'xylophone.compiled.json';model_path.write_text(model.to_json()+'\n')
    restored=CompiledXylophone.parse(model_path.read_text())
    first=render_audition(restored,output/'audition.wav')
    second=render_audition(restored,output/'audition-repeat.wav')
    require(first['wav_sha256']==second['wav_sha256'],'Repeated render differs')
    report=dict(status='experimental playable research instrument; not EquipmentStudio integration',
        model_identity=model.identity,family=asdict(model.family),profile=asdict(model.profile),
        source=source,calibration=calibration,audition=first,repeat_wav_sha256=second['wav_sha256'],
        python=platform.python_version(),numpy=np.__version__,platform=platform.platform(),
        limitations=model.limitations,physical_measurements='All bar dimensions, density and modulus remain unknown/null.')
    (output/'report.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    summary=None if calibration is None else {name:calibration[name] for name in (
        'selected_architecture','selected_modes','heldout_log_energy_mse','baseline_heldout_log_energy_mse',
        'streaming_seconds_per_hit','baseline_streaming_seconds_per_hit')}
    print(json.dumps(dict(output=str(output),model_identity=model.identity,audition=first,calibration=summary),indent=2))


if __name__=='__main__': main()
