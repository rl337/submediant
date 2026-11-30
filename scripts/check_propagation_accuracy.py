#!/usr/bin/env python3
"""Qualify propagation and compare new packages with untouched linear-delay captures.

Run room/production comparison scripts first into separate bandlimited directories.
This checker reads all media paths from package inventories and never rebuilds old
packages. Listening acceptance remains a separate human judgment.
"""
import argparse
import json
import math
import wave
from hashlib import sha256
from pathlib import Path
import numpy as np
from submediant.component_model import RATE
from submediant.fractional_delay import bandlimited_kernel
from submediant.production import ProductionPackage
from submediant.production_audio import open_audio
from submediant.production_storage import read_package,package_path,read_json

ROOT=Path(__file__).resolve().parents[1]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT/'build/fractional-delay/verification.json')
    args=parser.parse_args()
    frequencies=np.linspace(0,11000,4097);w=2*np.pi*frequencies/RATE
    transform=np.exp(-1j*np.outer(w,np.arange(65)))
    worst_gain=0.;worst_phase=0.
    for fraction in (*np.linspace(0,1,33,endpoint=False),1e-12,.5,1-1e-12):
        response=transform@bandlimited_kernel(float(fraction))
        worst_gain=max(worst_gain,float(np.max(np.abs(20*np.log10(np.abs(response))))))
        worst_phase=max(worst_phase,float(np.max(np.abs(np.angle(response*np.exp(1j*w*(32+fraction)))))))
    assert worst_gain<.01 and worst_phase<.001
    old_room=read_json(ROOT/'build/room-comparison/verification.json')
    new_room=read_json(ROOT/'build/room-comparison-bandlimited/verification.json')
    report=dict(profile='Kaiser sinc65 beta8.6; model2',sampleRate=RATE,algorithmicLatencyFrames=32,
        qualifiedBandHz=[0,11000],maximumMagnitudeErrorDb=worst_gain,maximumPhaseErrorRadians=worst_phase,
        listeningAcceptance='Not performed; human audition required',rooms={})
    for name in ('rickshaw-stop','abbey-road-studio-two'):
        assert old_room['rooms'][name]['emitterPcmSha256']==new_room['rooms'][name]['emitterPcmSha256']
        old_root=ROOT/'build/productions'/name;new_root=ROOT/'build/productions-bandlimited'/name
        old_status=ProductionPackage(old_root).verify();new_status=ProductionPackage(new_root).verify()
        assert old_status['complete'] and new_status['complete'] and new_status['runtimeCompatible']
        old_recipe,old_manifest=read_package(old_root);new_recipe,new_manifest=read_package(new_root)
        def snapshot(root,recipe,role):return next(s for s in recipe.inputs if s.role==role)
        for role in ('song','binding','room'):assert snapshot(old_root,old_recipe,role).sha256==snapshot(new_root,new_recipe,role).sha256
        old_studio=read_json(package_path(old_root,snapshot(old_root,old_recipe,'studio').path))
        new_studio=read_json(package_path(new_root,snapshot(new_root,new_recipe,'studio').path))
        assert old_recipe.mixes==new_recipe.mixes
        for old,new in zip(old_studio['devices'],new_studio['devices']):
            if old['kind']=='room-microphone':
                assert old.get('modelVersion','1')=='1' and new['modelVersion']=='2'
                assert {k:v for k,v in old.items() if k!='modelVersion'}=={k:v for k,v in new.items() if k!='modelVersion'}
            else:assert old==new
        timing=read_json(package_path(new_root,snapshot(new_root,new_recipe,'capture-timing').path))
        assert {t['algorithmicLatencyFrames'] for t in timing['tracks']}=={32}
        media={}
        for label,root,manifest in (('legacyLinear',old_root,old_manifest),('bandlimited',new_root,new_manifest)):
            a=next(a for a in manifest.artifacts if a.role=='mix' and a.subject=='console-original')
            samples=open_audio(package_path(root,a.path),a.frames,2)
            square=0.;peak=0.
            for start in range(0,a.frames,65536):
                block=samples[start:start+65536]
                square+=float(np.sum(block**2));peak=max(peak,float(np.max(np.abs(block))))
            rms=math.sqrt(square/(a.frames*2));gain=min(.08/rms,.95/peak)
            target=args.output.parent/'listening'/name/(label+'.wav');target.parent.mkdir(parents=True,exist_ok=True)
            with wave.open(str(target),'wb') as stream:
                stream.setparams((2,2,RATE,a.frames,'NONE','not compressed'))
                for start in range(0,a.frames,65536):stream.writeframes(np.rint(samples[start:start+65536]*gain*32767).astype('<i2').tobytes())
            media[label]=dict(path=str(target),sha256=sha256(target.read_bytes()).hexdigest(),gain=gain,
                sourceMixSha256=a.sha256,frames=a.frames,sampleRate=RATE,channels=['FL','FR'],
                policy='Constant whole-clip RMS match to0.08, peak-capped0.95; round-to-even PCM16 audition only')
        direct=next(a for d in new_studio['devices'] if d['id']=='drums-mic' for a in d['arrivals'] if a['source'][0]=='drums')['paths'][0]
        delay=direct['distanceM']*RATE/343;fraction=delay-math.floor(delay)
        response=[]
        for hz in (8000,10000,11000,11250,11500,11750,12000):
            angle=2*np.pi*hz/RATE
            old=abs(1-fraction+fraction*np.exp(-1j*angle))
            new=abs(np.sum(bandlimited_kernel(fraction)*np.exp(-1j*angle*np.arange(65))))
            response.append(dict(hz=hz,legacyGainDb=float(20*np.log10(old)),bandlimitedGainDb=float(20*np.log10(new)),qualified=hz<=11000))
        report['rooms'][name]=dict(sourcePcmIdentical=True,physicalPathsAndCapsuleUnchanged=True,
            legacyByteVerification=True,legacyRebuildRuntimeAvailable=old_status['runtimeCompatible'],
            newByteVerification=True,media=media,drumDirectPathDelayFrames=delay,pathFrequencyResponse=response)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(args.output)


if __name__=='__main__':main()
