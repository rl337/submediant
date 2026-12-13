"""Portable original Foley production; all runtime inputs ship beside this file.

Run from a checkout: python examples/foley/riverbed/render.py --help.
The renderer synthesizes the complete deterministic performance before cropping
an optional PCM16 excerpt, preserving wind state, camera time and ring-downs.
"""
import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import shutil
import sys
import wave
import numpy as np
from scipy import signal
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT / 'src'), str(ROOT), str(HERE)]
from scripts.luthier_vessel_study import restore, rng, digest, environment
from submediant.luthier_vessels import VesselStudyOptions, VesselMode
from submediant.luthier_can_contact import CanContactRenderer, CanContactOptions
from submediant.mastering_dsp import write_pcm24, independent_true_peak
from submediant.production_model import BusLayout
from ground_rain import response as rain_response
RATE, CLOCK, FRAMES, CONTROL_RATE, SEED = 24000, 48000, 216*24000, 240, 924711

def load(path):
    return json.loads(path.read_text())

def save(path, value):
    with path.open('x') as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write('\n')

@dataclass(frozen=True)
class SpatialOptions:
    reference_distance_m:float=2.5
    soft_radius_m:float=1.
    minimum_gain:float=.35
    maximum_gain:float=1.4

OPTIONS=SpatialOptions()

def spatial_gains(eyes,targets,source,options=OPTIONS):
    eyes=np.asarray(eyes,dtype=float); targets=np.asarray(targets,dtype=float)
    forward=targets-eyes
    assert np.all(np.linalg.norm(forward,axis=-1)>1e-8)
    forward=forward/np.linalg.norm(forward,axis=-1)[...,None]
    right=np.cross(forward,[0.,0.,1.]); length=np.linalg.norm(right,axis=-1)
    assert np.all(length>1e-5),'Vertical camera requires an explicit roll/up basis'
    right/=length[...,None]
    delta=np.asarray(source)-eyes
    distance=np.linalg.norm(delta,axis=-1)
    side=np.clip(np.sum(delta*right,axis=-1)/np.maximum(distance,1e-12),-1,1)
    attenuation=np.clip(math.sqrt(options.reference_distance_m**2+options.soft_radius_m**2)/np.sqrt(distance**2+options.soft_radius_m**2),options.minimum_gain,options.maximum_gain)
    angle=(side+1)*np.pi/4
    gains=attenuation[...,None]*np.stack([np.cos(angle),np.sin(angle)],axis=-1)
    return gains,distance,side

class CameraTrack:
    def __init__(self,records):
        assert len(records)==5185
        self.times=np.arange(5185)/24
        self.eyes=np.array([r['eye'] for r in records])
        self.targets=np.array([r['target'] for r in records])
    def sample(self,times):
        times=np.asarray(times)
        assert np.all((times>=0)&(times<=216))
        return tuple(np.column_stack([np.interp(times,self.times,data[:,i]) for i in range(3)]) for data in [self.eyes,self.targets])
    def gains(self,times,source):return spatial_gains(*self.sample(times),source)

def decode(path):
    with path.open('rb') as f:
        header=f.read(68)
        assert header[:4]==b'RIFF' and header[60:64]==b'data'
        assert int.from_bytes(header[24:28],'little')==48000
        raw=np.frombuffer(f.read(),dtype='u1').reshape(-1,3).astype('i4')
    v=raw[:,0]|raw[:,1]<<8|raw[:,2]<<16
    return (np.where(v>=2**23,v-2**24,v)/2**23).reshape(-1,2)

def inputs():
    """Verify the distributed data before resolving any source or camera."""
    provenance=load(HERE/'provenance.json')
    for name,expected in provenance['inputs'].items():
        if digest(HERE/'data'/name)!=expected:
            raise ValueError('Example input changed: '+name)
    score=load(HERE/'data/composition.json')
    cameras=load(HERE/'data/camera.json')
    layout={o['source_id']:o for o in load(HERE/'data/layout.json')['objects']}
    contacts=load(HERE/'data/contacts.json')
    cues={e['id']:e for e in contacts}
    if len(cues)!=len(contacts):raise ValueError('Duplicate contact ID')
    events=score['impacts']+score['groundRain']['events']
    if {e['id'] for e in events}!=set(cues):raise ValueError('Contact coverage differs')
    for e in events:
        if e['impactFrame']!=cues[e['id']]['impactFrame']:
            raise ValueError('Film and score disagree on contact time')
    if set(layout)!={o['id'] for o in score['objects']}:
        raise ValueError('Film and score disagree on object identity')
    positions={}
    for obj in score['objects']:
        oid=obj['id']; placed=layout[oid]
        matching=[cues[e['id']]['contactPosition_m'] for e in score['impacts'] if e['objectId']==oid]
        if matching:
            if np.max(np.ptp(matching,axis=0))>1e-10:raise ValueError('Moving source requires moving source controls')
            positions[oid]=matching[0]
        else:
            p=list(placed['position_m']);p[2]+=placed['parameters']['height_m']
            if obj['role']!='wind-glass':p[0]+=.48*placed['parameters']['diameter_m']
            positions[oid]=p
    return score,CameraTrack(cameras),layout,cues,positions,provenance


def synthesize(score,camera,cues,positions):
    """Keep the original mono performances; apply camera gains for their full lives."""
    renderer=CanContactRenderer(VesselStudyOptions(),CanContactOptions(enabled=True))
    bodies={o['id']:restore(o['body']) for o in score['objects']}
    times=np.arange(216*CONTROL_RATE+1)/CONTROL_RATE
    ids=sorted(positions)
    gains={oid:camera.gains(times,positions[oid])[0] for oid in ids}
    tracks={k:np.zeros((FRAMES,2)) for k in ['glass','tins','wind','rain']}
    sends=np.zeros(FRAMES);ledger=[]
    def add(track,sound,start,event,oid=None,point=None):
        end=start+len(sound)
        if not 0<=start<end<=FRAMES:raise ValueError('Response would be truncated')
        age=(np.arange(len(sound))+start)/RATE
        if oid is None:control=camera.gains(age,point)[0]
        else:control=np.column_stack([np.interp(age,times,gains[oid][:,i]) for i in range(2)])
        tracks[track][start:end]+=sound[:,None]*control
        sends[start:end]+=sound*(.25 if track=='rain' else 1.)
        ledger.append(dict(id=event,source=oid or 'wet_sand',startFrame=start*2,dryEndFrame=end*2,monoSourceSha256=hashlib.sha256(sound.astype('<f8').tobytes()).hexdigest()))
    for track in ['glass','tins']:
        for e in score['impacts']:
            oid=e['objectId']
            if ('glass' if oid.startswith('glass_') else 'tins')!=track:continue
            pulse=np.sin(np.pi*(np.arange(12)+.5)/12);pulse/=pulse.sum()
            sound=renderer.contact_response(bodies[oid],pulse,e['seed'])*e['strength']
            add(track,sound,e['impactFrame']//2,e['id'],oid=oid)
    for w in score['wind']:
        b=bodies[w['objectId']];knots=np.array(w['knots'])
        start=int(knots[0,0]//2);end=int(knots[-1,0]//2)
        env=np.interp(np.arange(start,end)*2,knots[:,0],knots[:,1])
        drive=rng(w['seed'],w['id']).standard_normal(end-start)*env
        modes=tuple(VesselMode(b.cavity.frequency_hz*r,b.cavity.amplitude_t60_s,g) for r,g in zip(w['harmonicRatios'],w['harmonicGains']))
        sound=renderer.response(modes,drive)
        add('wind',sound,start,w['id'],oid=w['objectId'])
    for e in score['groundRain']['events']:
        sound=rain_response(e)*score['groundRain']['mixGain']
        add('rain',sound,e['impactFrame']//2,e['id'],point=cues[e['id']]['contactPosition_m'])
    ir=np.zeros((round(.18*RATE),2))
    for seconds,level in [(.018,.028),(.043,.017),(.079,.010),(.13,.005)]:
        ir[round(seconds*RATE),0]=level
        ir[round((seconds+.004)*RATE),1]=level*.92
    wet=np.column_stack([signal.fftconvolve(sends/np.sqrt(2),ir[:,c]) for c in range(2)])
    if np.max(abs(wet[FRAMES:]))>1e-14:raise ValueError('Reflections would be truncated')
    tracks['outdoor_reflections']=wet[:FRAMES]
    gain=.82/independent_true_peak(sum(tracks.values()))
    return tracks,gain,ledger,np.stack([gains[k] for k in ids]),ids


def source_plan_hash(ledger):
    pairs=sorted((e['id'],e['monoSourceSha256']) for e in ledger)
    return hashlib.sha256(json.dumps(pairs,separators=(',',':')).encode()).hexdigest()


def output_path(raw):
    path=Path(raw).resolve()
    if not path.is_relative_to((ROOT/'build').resolve()) or path==(ROOT/'build').resolve():
        raise ValueError('Output must be a new directory under build/')
    if path.exists():raise ValueError('Output already exists; preserve runs and choose a new path')
    return path


def render(out,start=0.,seconds=None):
    score,camera,layout,cues,positions,provenance=inputs()
    tracks,gain,ledger,controls,ids=synthesize(score,camera,cues,positions)
    plan=source_plan_hash(ledger)
    if plan!=provenance['monoSourcePlanSha256']:
        raise ValueError('Original mono source performance differs; do not silently promote')
    out.mkdir(parents=True)
    master=None
    for i,(name,data) in enumerate(tracks.items()):
        audio=signal.resample_poly(data*gain,2,1,axis=0)
        if write_pcm24(out/f'{name}.wav',audio,CLOCK,BusLayout.STEREO,SEED+i)['clippedSamples']:
            raise ValueError('Stem clipped')
        if master is None:master=audio.copy()
        else:master+=audio
    peak=independent_true_peak(master)
    if peak>=.9:raise ValueError('Master exceeds headroom')
    if write_pcm24(out/'master.wav',master,CLOCK,BusLayout.STEREO,SEED+99)['clippedSamples']:
        raise ValueError('Master clipped')
    pcm=np.rint(master*32767).astype('<i2')
    def audition(path,values):
        with wave.open(str(path),'wb') as stream:
            stream.setnchannels(2);stream.setsampwidth(2);stream.setframerate(CLOCK)
            stream.writeframes(values.tobytes())
    audition(out/'listen.wav',pcm)
    excerpt=None
    if start or seconds is not None:
        duration=216-start if seconds is None else seconds
        a=round(start*CLOCK);b=round((start+duration)*CLOCK)
        audition(out/'excerpt.wav',pcm[a:b])
        excerpt=dict(sourceStartFrame=a,frames=b-a,sourceClockHz=CLOCK,path='excerpt.wav')
    np.savez_compressed(out/'spatial-controls.npz',object_ids=np.array(ids),frames=np.arange(216*CONTROL_RATE+1,dtype=np.int64)*(CLOCK//CONTROL_RATE),gains=controls)
    save(out/'renderer-ledger.json',ledger)
    # The supplied resolved score and accepted contact/camera data remain timing authority.
    for name in ['composition.json','camera.json','layout.json','contacts.json']:
        shutil.copy2(HERE/'data'/name,out/name)
    save(out/'animation-timeline.json',dict(format='submediant.riverbed-example',version=1,title=provenance['title'],clockHz=CLOCK,durationFrames=216*CLOCK,pictureRate=[24,1],pictureFrameOneAtSample=0,composition='composition.json',contacts='contacts.json',camera='camera.json',layout='layout.json',spatialControls='spatial-controls.npz',wind=score['wind'],sections=score['sections'],master='master.wav',stems={k:k+'.wav' for k in tracks},notes='Supplied example interchange, not a general Waxworks importer; no Doppler or propagation delay. World metres, Z up.'))
    actual=decode(out/'master.wav');summed=np.zeros_like(actual)
    for name in tracks:summed+=decode(out/f'{name}.wav')
    error=float(np.max(abs(actual-summed)))
    if error>9/2**23:raise ValueError('Decoded stem reconstruction failed')
    save(out/'validation.json',dict(monoSourcePlanSha256=plan,frames=len(actual),decodedTruePeak=independent_true_peak(actual),commonGain=gain,decodedReconstructionError=error,tolerance=9/2**23,excerpt=excerpt))
    save(out/'run.json',dict(title=provenance['title'],owner='Richard Lee / Submediant Foley example',purpose='Reproduce the original riverbed Foley production from distributed sources',command=['python','examples/foley/riverbed/render.py','--output',str(out.relative_to(ROOT)),'--start',str(start),*(['--seconds',str(seconds)] if seconds is not None else [])],createdUtc=datetime.now(timezone.utc).isoformat(),status='complete',retention='Retained reproducible Foley example render',environment=environment(),producerSha256=digest(Path(__file__)),inputProvenanceSha256=digest(HERE/'provenance.json'),files={p.name:digest(p) for p in out.iterdir() if p.is_file()}))
    return out


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',default='build/music/riverbed-example/v1')
    parser.add_argument('--start',type=float,default=0.,help='Optional excerpt start in original song seconds; complete mix still renders')
    parser.add_argument('--seconds',type=float,help='Optional excerpt duration; cropped after complete synthesis')
    parser.add_argument('--validate-only',action='store_true',help='Verify distributed inputs and contact/object identity without synthesis')
    args=parser.parse_args()
    if not math.isfinite(args.start) or not 0<=args.start<216:parser.error('start must be in [0,216)')
    if args.seconds is not None and (not math.isfinite(args.seconds) or not 0<args.seconds<=216-args.start):parser.error('seconds must fit inside the piece')
    if args.validate_only:
        score,*_=inputs()
        print(json.dumps(dict(status='inputs_validated',vessels=len(score['objects']),impacts=len(score['impacts']),rain=len(score['groundRain']['events']))))
        return
    try:out=output_path(args.output)
    except ValueError as error:parser.error(str(error))
    print(render(out,args.start,args.seconds))

if __name__=='__main__':main()
