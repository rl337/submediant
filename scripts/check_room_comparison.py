#!/usr/bin/env python3
"""Compile and render identical rock performances in two native room scenes."""
import argparse
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
import json
import math
from pathlib import Path
import wave
import numpy as np
from submediant import EquipmentStudio, EquipmentStudioDefinition, MusicalSong, PerformanceBinding
from submediant.component_model import RATE, SignalRef, identity
from submediant.room_capture import RoomScene, RoomCaptureConfig
from submediant.room_capture_model import RoomMicrophoneDefinition

ROOT=Path(__file__).resolve().parents[1]


def compiled_document(template,definition):
    """Preserve the template's electrical equipment and encode resolved capture only."""
    document=deepcopy(template);document['version']=3
    microphones={d.id:d for d in definition.devices if isinstance(d,RoomMicrophoneDefinition)}
    document['devices']=[{**d,**microphones[d['id']].capture_fields()} if d['id'] in microphones else d for d in document['devices']]
    document['emitters']=[dict(source=[e.source.device,e.source.port],room=e.room) for e in definition.emitters]
    return document


def write_wav(path,samples):
    with wave.open(str(path),'wb') as stream:
        stream.setparams((2,2,RATE,len(samples),'NONE','not compressed'))
        stream.writeframes(np.rint(samples*32767).astype('<i2').tobytes())


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir',type=Path,default=ROOT/'build/room-comparison')
    parser.add_argument('--early-only',action='store_true',help='Use the legacy broadband image paths')
    args=parser.parse_args();output=args.output_dir.resolve();output.mkdir(parents=True,exist_ok=True)
    template_path=ROOT/'studios/session-ensemble.equipment.json'
    song_path=ROOT/'examples/performance/session-ensemble.song.json'
    binding_path=ROOT/'examples/performance/session-ensemble.binding.json'
    scenes=tuple(RoomScene.load(ROOT/'studios/rooms'/f'{name}.room.json') for name in ('rickshaw-stop','abbey-road-studio-two'))
    if args.early_only:
        scenes=tuple(replace(s,acoustics=None) for s in scenes)
    template=EquipmentStudioDefinition.load(template_path);raw=json.loads(template_path.read_text())
    song=MusicalSong.load(song_path);binding=PerformanceBinding.load(binding_path)
    source_files=(template_path,song_path,binding_path,*(ROOT/'studios/rooms'/f'{scene.id}.room.json' for scene in scenes))
    pins={str(p.relative_to(ROOT)):sha256(p.read_bytes()).hexdigest() for p in source_files}
    report=dict(scope=('Legacy broadband early reflections' if args.early_only else 'Banded reflections and authored late-field parameters'),
        sourceFiles=pins,channels=['left','right'],sampleRate=RATE,rooms={})
    previous_sources=None;previous_direct=None;masters={};capture_ids=set()
    for scene in scenes:
        directory=output/scene.id;directory.mkdir(exist_ok=True)
        definition=RoomCaptureConfig().compile(template,scene)
        compiled_path=directory/'recording.equipment.json'
        compiled_path.write_text(json.dumps(compiled_document(raw,definition),indent=2)+'\n')
        reloaded=EquipmentStudioDefinition.load(compiled_path)
        assert identity(reloaded)==identity(definition),'Compiled capture must replay without the scene compiler'
        microphones=tuple(d for d in definition.devices if isinstance(d,RoomMicrophoneDefinition))
        capture_ids.add(identity(microphones))
        direct=tuple((m.id,a.source,a.paths[0]) for m in microphones for a in m.arrivals)
        if previous_direct is not None:assert direct==previous_direct
        previous_direct=direct
        session=EquipmentStudio(reloaded).session(song,binding)
        print('Rendering '+scene.id,flush=True)
        with session.export(directory/'ensemble.wav') as result:
            sources={}
            for emitter in definition.emitters:
                digest=sha256();signal=result.signals[SignalRef((emitter.source.device,),emitter.source.port)]
                for start in range(0,len(signal),65536):digest.update(signal[start:start+65536].astype('<f8').tobytes())
                sources[emitter.source.device]=digest.hexdigest()
            if previous_sources is not None:assert sources==previous_sources,'Room comparison changed source performance'
            previous_sources=sources
            samples=np.frombuffer(result.pcm.tobytes(),dtype='<i2').astype(np.float64).reshape(-1,2)/32767
            peak=np.max(np.abs(samples),axis=0);rms=np.sqrt(np.mean(samples**2,axis=0))
            assert np.isfinite(samples).all() and np.all(peak>0) and np.all(peak<1)
            masters[scene.id]=samples.copy()
            session.video.boards.create(result,song.title,session.plan.effective_studio,None,definition.skin).frame(35*6,6).save(directory/'components.png')
            captures=[]
            for mic in microphones:
                for arrival in mic.arrivals:
                    reflected=sum(p.amplitude(mic.pattern)**2 for p in arrival.paths[1:])
                    dry=arrival.paths[0].amplitude(mic.pattern)**2
                    capture=dict(microphone=mic.id,source=arrival.source.device,pathCount=len(arrival.paths),
                        directDistanceM=arrival.paths[0].distance_m,latestArrivalMs=max(p.distance_m/343*1000 for p in arrival.paths))
                    if arrival.field:
                        def band_energy(path,gain):
                            return (gain*mic.pattern.response(path.angle_degrees)/max(.25,path.distance_m))**2
                        ratios=[]
                        for band in range(3):
                            ref_energy=band_energy(arrival.paths[0],arrival.field.path_bands[0][band])
                            sum_energy=sum(band_energy(path,gains[band]) for path,gains in
                                           zip(arrival.paths[1:],arrival.field.path_bands[1:]))
                            ratios.append(10*math.log10(sum_energy/ref_energy) if sum_energy and ref_energy else None)
                        capture['reflectedToDirectBandEnergyDb']=ratios
                    else:
                        capture['reflectedToDirectPathEnergyDb']=10*math.log10(reflected/dry) if reflected and dry else None
                    captures.append(capture)
            report['rooms'][scene.id]=dict(sceneId=identity(scene),renderId=result.render_id,wavSha256=result.wav_sha256,
                frames=result.frames,peaks=peak.tolist(),rms=rms.tolist(),emitterPcmSha256=sources,
                captures=captures,provenance=scene.provenance,
                decaySeconds=scene.acoustics.decay(scene.room.size.xyz) if scene.acoustics else None)
    assert len(capture_ids)==len(scenes),'Room captures must have distinct identities'
    assert len({r['renderId'] for r in report['rooms'].values()})==len(scenes),'Room render identities must differ'
    assert len({r['wavSha256'] for r in report['rooms'].values()})==len(scenes),'Room outputs must differ'
    # Listening derivatives only: one constant per complete clip, including tails.
    # Masters retain identical original console settings and no normalization.
    for key,samples in masters.items():
        gain=min(.08/float(np.sqrt(np.mean(samples**2))),.95/float(np.max(np.abs(samples))))
        write_wav(output/key/'ensemble-listening.wav',samples*gain)
        report['rooms'][key]['listeningGain']=gain
        report['rooms'][key]['listeningRms']=float(np.sqrt(np.mean((samples*gain)**2)))
    assert pins=={str(p.relative_to(ROOT)):sha256(p.read_bytes()).hexdigest() for p in source_files}
    report.update(sourcePcmIdentical=True,directPathsIdentical=True,distinctCapturesAndOutputs=True,
        metricNote='Path energy sums squared path gains before interference and capsule filtering; it is not measured reverberant energy or RT60',
        listeningNote='Listening WAVs use a constant per-clip RMS match, peak-capped at 0.95; original ensemble.wav masters retain common console gain')
    (output/'verification.json').write_text(json.dumps(report,indent=2)+'\n')
    print(output/'verification.json',flush=True)


if __name__=='__main__':main()
