"""Original-note probes: coherent layer powers, phase ratios and gain responses.

Uses float64 observations from the WAV-producing spooled execution. No listening
reference or inferred reference stem ratios are required.
"""
from dataclasses import replace
from itertools import combinations
from pathlib import Path
from hashlib import sha256
import argparse,json,platform
import numpy as np
from pyiv import get_injector
from submediant.component_model import SignalRef,RATE
from submediant.equipment_model import EquipmentStudioDefinition
from submediant.equipment_studio import EquipmentStudio
from submediant.performance_model import MusicalSong,PerformanceBinding
from submediant.spectral_energy import BandAnalysisConfig,BandAnalysisOptions,partition

LAYERS=('pitched','body','bite','room')
PAIRS=tuple(combinations(range(4),2))


def spectral_matrix(samples,options):
    """Per-band real Gram matrix; off-diagonal entries need a factor of two."""
    x=np.asarray(samples,dtype=float)
    if x.ndim!=2 or x.shape[0]!=options.window_frames or not 1<=x.shape[1]<=8 or not np.isfinite(x).all():
        raise ValueError('Expected finite window-by-layer samples (up to eight layers)')
    w=np.hanning(len(x));z=np.fft.rfft((x-x.mean(axis=0))*w[:,None],axis=0)
    scale=np.full(len(z),2.);scale[[0,-1]]=1;scale/=len(x)*float(w@w)
    return np.einsum('fi,fj,bf,f->bij',z,z.conj(),partition(options),scale).real


def gained_power(matrix,gains):
    gains=np.asarray(gains,dtype=float)
    if gains.shape!=(matrix.shape[-1],) or not np.isfinite(gains).all():raise ValueError('Invalid layer gains')
    return np.einsum('i,...bij,j->...b',gains,matrix,gains)


def metrics(matrix,quiet_dbfs=-70):
    # Average window matrices for phase mean-square units and a duration-independent quiet gate.
    # Sum-and-normalize gives the same shares, but not the same absolute power.
    diag=np.diagonal(matrix,axis1=-2,axis2=-1).sum(axis=0)
    own_total=float(diag.sum());dry=gained_power(matrix,[1,1,1,0]);master=gained_power(matrix,[1,1,1,1])
    threshold=10**(quiet_dbfs/10)
    def shares(p):return (p/p.sum()).tolist() if p.sum()>=threshold else None
    def ratio(a,b):return float(10*np.log10(a/b)) if a>=10**(quiet_dbfs/10) and b>=10**(quiet_dbfs/10) else None
    return dict(stemPower=dict(zip(LAYERS,diag.tolist())),summedStemPower=own_total,
        stemPowerShares=None if own_total<threshold else dict(zip(LAYERS,(diag/own_total).tolist())),
        dryStemPowerShares=None if diag[:3].sum()<threshold else dict(zip(LAYERS[:3],(diag[:3]/diag[:3].sum()).tolist())),
        bodyToPitchedDb=ratio(diag[1],diag[0]),biteToPitchedDb=ratio(diag[2],diag[0]),
        crossPower={f'{LAYERS[i]}:{LAYERS[j]}':float(2*matrix[:,i,j].sum()) for i,j in PAIRS},
        dryBandShares=shares(dry),masterBandShares=shares(master),dryPower=float(dry.sum()),masterPower=float(master.sum()),
        stemBandShares={name:shares(matrix[:,i,i]) for i,name in enumerate(LAYERS)})


def probe_score(pitch,shape,context=None):
    # Highest playable open string, consistent across all comparisons.
    string=f'string-{max(i+1 for i,p in enumerate((36,43,50,57)) if p<=pitch)}'
    start=.2 if context is None else 1.2
    def note(id_,at,duration,p,stroke=None):
        bow=dict(string=string,vibrato=dict(depthCents=0,rateHz=5.1,startFraction=.55),amplitude=dict(points=[dict(at=0,level=1),dict(at=1,level=1)]) if shape=='flat' else dict(points=[dict(at=t,level=v) for t,v in ((0,.65),(.2,1),(.55,.7),(.9,.45),(1,.35))]))
        if stroke:bow.update(stroke=stroke,style='slur')
        return dict(id=id_,startFrame=round(at*RATE),durationFrames=round(duration*RATE),pitch=p,velocity=.65,voice='melody',bow=bow)
    notes=[]
    if context:notes.append(note('preceding',.2,1.,pitch-2,'shared' if context=='slur' else None))
    notes.append(note('target',start,2.4,pitch,'shared' if context=='slur' else None))
    return dict(format='submediant.performance',version=1,title='Original cello layer probe',sampleRate=RATE,durationFrames=round((start+3.6)*RATE),parts=[dict(id='cello',family='string',notes=notes)]),start


def run_probe(out,label,pitch,shape,options,*,seed=337,color=7,pressure=.6,context=None,body_gain=.5,bite_gain=.03):
    data,start=probe_score(pitch,shape,context)
    for note in data['parts'][0]['notes']:note['bow']['pressure']=pressure
    path=out/(label+'.song.json');path.write_text(json.dumps(data,indent=2)+'\n')
    song=MusicalSong.load(path);studio=EquipmentStudioDefinition.load('studios/cello-room.equipment.json')
    studio=replace(studio,devices=tuple(replace(d,seed=seed,color=color,body_gain=body_gain,bite=bite_gain) if d.id=='cello' else d for d in studio.devices))
    binding=PerformanceBinding.load('examples/performance/grain-and-ember.binding.json')
    instrument=next(d for d in studio.devices if d.id=='cello');level=instrument.level.as_dsp_float()
    wav=out/(label+'.wav');half=options.window_frames//2
    centers=np.arange(round(start*RATE)+half,round((start+2.8)*RATE),options.hop_frames,dtype=int)
    matrices=[];sample_error=0.;power_error=0.
    with EquipmentStudio(studio).session(song,binding).export(wav) as result:
        for center in centers:
            a,b=int(center-half),int(center+half)
            x=np.column_stack([result.signals[SignalRef(('cello',),p)][a:b]*level for p in LAYERS[:3]]+[result.signals[SignalRef(('room',),'out')][a:b]])
            dry=result.signals[SignalRef(('cello',),'out')][a:b];master=result.signals[SignalRef(('master',),'out')][a:b]
            sample_error=max(sample_error,float(np.max(abs(x[:,:3].sum(1)-dry))),float(np.max(abs(x.sum(1)-master))))
            m=spectral_matrix(x,options);direct=spectral_matrix(np.column_stack((dry,master)),options)
            power_error=max(power_error,float(np.max(abs(gained_power(m,[1,1,1,0])-direct[:,0,0]))),float(np.max(abs(gained_power(m,[1,1,1,1])-direct[:,1,1]))))
            matrices.append(m)
        digest=result.wav_sha256;render_id=result.render_id
    assert sample_error<1e-12 and power_error<1e-12,(sample_error,power_error)
    matrices=np.array(matrices);relative=centers/RATE-start
    np.savez_compressed(out/(label+'.powers.npz'),seconds=relative,matrix=matrices)
    phases={}
    for phase,left,right in (('early',.045,.125),('sustain',.72,1.68),('late',1.92,2.34),('tail',2.45,2.7)):
        mask=(relative>=left)&(relative<=right)
        assert mask.sum()>=2
        phases[phase]=dict(centerBoundsSeconds=[left,right],firstCenterSeconds=float(relative[mask][0]),lastCenterSeconds=float(relative[mask][-1]),windows=int(mask.sum()),**metrics(matrices[mask].mean(0)))
    # Instrument-only counterfactual gains; room must be rerendered if controls change.
    sweeps=[]
    for body_gain in (0,.25,.5,.75,1):
        for bite_gain in (0,.01,.03,.06):
            gains=[1,body_gain/instrument.body_gain.as_dsp_float(),bite_gain/instrument.bite.as_dsp_float(),0]
            sweeps.append(dict(bodyGain=body_gain,bite=bite_gain,phases={name:(lambda p:(p/p.sum()).tolist())(gained_power(matrices[(relative>=lo)&(relative<=hi)].mean(0),gains)) for name,lo,hi in (('early',.045,.125),('sustain',.72,1.68),('late',1.92,2.34))}))
    return dict(label=label,pitch=pitch,string=data['parts'][0]['notes'][-1]['bow']['string'],shape=shape,context=context,seed=seed,color=color,pressure=pressure,level=level,bodyGain=instrument.body_gain.as_dsp_float(),bite=instrument.bite.as_dsp_float(),wavSha256=digest,renderId=render_id,sampleReconstructionMaxError=sample_error,powerReconstructionMaxError=power_error,phases=phases,gainSweeps=sweeps)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output-dir',type=Path,default=Path('build/bowed-layer-balance'));args=p.parse_args();out=args.output_dir;out.mkdir(parents=True,exist_ok=True)
    options=get_injector(BandAnalysisConfig()).inject(BandAnalysisOptions)
    results=[]
    for pitch in (43,52,54,55,62,69):
        for shape in ('flat','shaped'):
            label=f'm{pitch}-{shape}';results.append(run_probe(out,label,pitch,shape,options));print(label,flush=True)
    for kwargs,label in ((dict(seed=338),'seed338'),(dict(seed=339),'seed339'),(dict(color=0),'color0'),(dict(color=-7),'color-7'),(dict(pressure=.3),'pressure03'),(dict(pressure=.9),'pressure09'),(dict(context='detached'),'after-detached'),(dict(context='slur'),'after-slur'),(dict(body_gain=1,bite_gain=.06),'double-layer-gains')):
        results.append(run_probe(out,'m54-'+label,54,'flat',options,**kwargs));print(label,flush=True)
    base=np.load(out/'m54-flat.powers.npz')['matrix'];changed=np.load(out/'m54-double-layer-gains.powers.npz')['matrix']
    gain_error=float(np.max(abs(gained_power(base,[1,2,2,0])-gained_power(changed,[1,1,1,0]))));assert gain_error<1e-12
    report=dict(gainRerenderPowerMaxError=gain_error,toolSourceSha256=sha256(Path(__file__).read_bytes()).hexdigest(),format='submediant.bowed-layer-probe',version=1,method={**options.method(),'framing':'Full windows centered at target onset + half-window + k*hop; no zero padding; phase boundaries are relative center times.','aggregation':'Arithmetic mean of raw window Gram matrices within each phase; identical shares to sum-then-normalize, absolute values remain mean-square powers.'},layers=LAYERS,units='normalized-sample mean-square power; dB ratios are 10log10 power ratios',normalization='Stem shares divide by sum of self powers, not audible mixture power; cross terms are signed and kept separate.',gainConvention='Pitched/body/bite observed post respective gains then multiplied by common instrument level once. Room is actual separate post-effect signal.',counterfactualScope='Instrument only; static body and bite gains are feed-forward multipliers. Room is excluded from counterfactual gain spectra.',versions=dict(python=platform.python_version(),numpy=np.__version__),sourceDigests={str(p):sha256(p.read_bytes()).hexdigest() for p in (Path('src/submediant/bowed_dsp.py'),Path('src/submediant/bowed_equipment.py'),Path('studios/cello-room.equipment.json'))},probes=results)
    (out/'layer-report.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(out/'layer-report.json')

if __name__=='__main__':main()
