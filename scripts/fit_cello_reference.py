"""Bounded spectral-color comparison against a real solo-cello recording.

Input is the CC0 Fopseh BWV1007 original decoded to mono24k, under build/.
Train0–32s and held-out70–102s are fixed beforehand. Short stable windows are
heuristic note candidates, not a transcription, bow-force measurement or stems.
"""
from pathlib import Path
from dataclasses import replace
import argparse,json,hashlib
import numpy as np
from scipy import signal
from scipy.io import wavfile
from submediant.bowed_equipment import CelloDefinition
from submediant.bowed_amplitude import BowAmplitudeShape
from submediant.bowed_dsp import BowedStringAudio,PassiveBowedBody
from submediant.bowed_performance import BowedNote,BowTechnique,BowedPerformer,BowedInterpretationOptions
from submediant.phrase_directions import BeatClock
RATE=24000;WINDOW=2048


def pitch(x):
    y=signal.sosfilt(signal.butter(2,1200,btype='low',fs=RATE,output='sos'),x)
    y=y-y.mean();ac=signal.fftconvolve(y,y[::-1],mode='full')[len(y)-1:];ac/=max(ac[0],1e-20)
    ix,_=signal.find_peaks(ac[24:320]);ix+=24
    if not len(ix):return None
    best=max(ac[ix]);eligible=ix[ac[ix]>=max(.60,.9*best)]
    if not len(eligible):return None
    lag=eligible[0];a,b,c=ac[lag-1:lag+2];delta=.5*(a-c)/(a-2*b+c)
    return RATE/(lag+delta)


def features(x,f0):
    p=abs(np.fft.rfft(x*np.hanning(len(x)),n=8192))**2;hz=np.fft.rfftfreq(8192,1/RATE)
    energy=np.array([p[abs(hz-h*f0)<28].sum() for h in range(1,13)])
    return np.clip(10*np.log10(np.maximum(energy,1e-20)/max(energy.sum(),1e-20)),-55,0)


def candidates(x,start,stop):
    found=[];seen={}
    for at in np.arange(start,stop,.1):
        i=round(at*RATE);clip=x[i:i+WINDOW]
        if len(clip)<WINDOW or np.sqrt(np.mean(clip*clip))<.005:continue
        f=pitch(clip);a=pitch(clip[:1024]);b=pitch(clip[1024:])
        if any(v is None for v in (f,a,b)):continue
        midi=round(69+12*np.log2(f/440))
        if not 43<=midi<=74 or abs(1200*np.log2(a/b))>18 or abs(1200*np.log2(f/(440*2**((midi-69)/12))))>30:continue
        if seen.get(midi,0)>=2:continue
        seen[midi]=seen.get(midi,0)+1;found.append(dict(frame=i,midi=midi,f0=f,features=features(clip,f).tolist()))
    if len(found)<4:raise ValueError('Insufficient stable cello windows')
    return found


def generated(midi,color,seed):
    d=CelloDefinition('cello','Cello',color=color,seed=seed)
    string=next(s for s in reversed(d.strings) if s.open_pitch.as_int()<=midi)
    n=BowedNote('probe',0,24000,midi,.56,'melody',bow=BowTechnique(string=string.id))
    notes=BowedPerformer(BowedInterpretationOptions(amplitude_shape=BowAmplitudeShape.flat())).resolve(d,(n,),(),BeatClock(120))
    result=BowedStringAudio(d,string).process(notes,{},12000).outputs
    body=PassiveBowedBody(d).process((),{'in':result['pitched']},12000).outputs['out']
    x=(result['out']+body)[3600:3600+WINDOW]
    return features(x,440*2**((midi-69)/12))


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--directory',type=Path,default=Path('build/cello-study'));args=parser.parse_args()
    rate,raw=wavfile.read(args.directory/'reference.wav')
    if rate!=RATE or raw.ndim!=1 or raw.dtype!=np.int16:raise ValueError('Expected mono24k signed16 reference')
    x=raw.astype(float)/32768;train=candidates(x,0,32)
    cache={}
    def score(rows,color,seeds):
        values=[]
        for row in rows:
            for seed in seeds:
                key=(row['midi'],color,seed)
                if key not in cache:cache[key]=generated(*key)
                values.append(float(np.mean(abs(cache[key]-row['features']))))
        return float(np.mean(values))
    grid=np.arange(-12,12.01,1).tolist();scores=[score(train,v,(337,)) for v in grid]
    color=grid[int(np.argmin(scores))] # frozen before opening held-out windows
    heldout=candidates(x,70,102)
    report=dict(source='https://commons.wikimedia.org/wiki/File:Bach_Cello_Suite_1_Prelude_(BWV_1007)_Played_by_Chris.ogg',author='Fopseh',license='CC0-1.0',sha256=hashlib.sha256((args.directory/'reference.ogg').read_bytes()).hexdigest(),
        study='Grain and Ember is original music, not a transcription of this recording.',objective='12 normalized harmonic-energy dB MAE; no level fitting',sourceAmplitudeProfile='flat',windowFrames=WINDOW,trainSeconds=[0,32],holdoutSeconds=[70,102],trainingSeed=337,validationSeeds=[991,992,993],
        controls=dict(color=color),trainBefore=score(train,0,(337,)),trainAfter=score(train,color,(337,)),holdoutBefore=score(heldout,0,(991,992,993)),holdoutAfter=score(heldout,color,(991,992,993)),trainingCandidates=train,heldoutCandidates=heldout,
        limitations=['Single performer/room and compressed source; temporal holdout, not independent hardware.','Automatic short stable-pitch windows, no technique labels or force measurements.','Only spectral color fitted; bite/body dynamics and phrase interpretations remain authored.','Corpus fit in the inherited cello profile has separate Iowa/TinySOL scope.'])
    report['accepted']=report['trainAfter']<report['trainBefore'] and report['holdoutAfter']<report['holdoutBefore']
    (args.directory/'reference-fit.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ('trainingCandidates','heldoutCandidates')},indent=2))

if __name__=='__main__':main()
