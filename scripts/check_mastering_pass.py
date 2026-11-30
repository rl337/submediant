#!/usr/bin/env python3
"""Master both retained room mixes, verify delivery and preserve original packages."""
import argparse
import json
from pathlib import Path
import wave
from unittest.mock import patch
from submediant.mastering import MasteringPackage,MasteringConfig
from submediant.mastering_model import MasteringSettings
from submediant.master_meter import MeterOptions
from submediant.production_storage import read_package,package_path,read_json
from submediant.production_audio import file_hash,ProductionCapture

ROOT=Path(__file__).resolve().parents[1]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-dir',type=Path,default=ROOT/'build/productions-bandlimited')
    parser.add_argument('--output-dir',type=Path,default=ROOT/'build/masters-first-pass')
    parser.add_argument('--ffmpeg',default='ffmpeg');args=parser.parse_args()
    class Config(MasteringConfig):
        def get_meter_options(self):return MeterOptions(args.ffmpeg)
    output=args.output_dir.resolve();output.mkdir(parents=True,exist_ok=True);summary={}
    for name in ('rickshaw-stop','abbey-road-studio-two'):
        source=args.source_dir/name;recipe,manifest=read_package(source)
        original=[package_path(source,a.path) for a in manifest.artifacts]+[package_path(source,s.path) for s in recipe.inputs]
        original+=[source/'production.json',source/'manifest.json']
        pins={str(path):file_hash(path) for path in original}
        master=MasteringPackage(output/name,Config)
        with patch.object(ProductionCapture,'render',side_effect=AssertionError('Mastering attempted capture')):
            if not master.path.exists():master.initialize(name+'-gentle',source_package=source,settings=MasteringSettings())
            print('Mastering '+name,flush=True);built=master.build()
        assert master.verify()['complete']
        artifacts={a.role:a for a in built.artifacts}
        report=read_json(package_path(master.path,artifacts['measurements'].path))
        delivery=package_path(master.path,artifacts['pcm24-master'].path)
        with wave.open(str(delivery)) as stream:
            assert (stream.getframerate(),stream.getsampwidth(),stream.getnchannels(),stream.getnframes())==(48000,3,2,report['outputFrames'])
        assert report['independentFloatPeak']['dbtp']<=-1 and report['independentDeliveryPeak']['dbtp']<=-1
        assert report['loudnessGoal']['achievedLufs']==report['measurements']['delivered_pcm24']['integratedLufs']
        assert report['quantization']['clippedSamples']==0 and report['comparison']['status']=='loudness-matched'
        assert abs(report['listening']['reference']['achievedLufs']-report['listening']['master']['achievedLufs'])<=.2
        assert report['outputAlgorithmicLatency']==dict(frames=64.,rate=48000)
        assert pins=={str(path):file_hash(path) for path in original}
        summary[name]=dict(recipe=str(master.path/'mastering.json'),manifest=str(master.path/'manifest.json'),
            floatMaster=str(package_path(master.path,artifacts['float-master'].path)),delivery24=str(delivery),
            listening={label:str(package_path(master.path,artifacts[role].path)) for label,role in
                (('reference','reference-listening'),('master','master-listening'))},
            inputMeasurements={key:report['measurements']['input'][key] for key in ('integratedLufs','loudnessRangeLu','truePeakDbtp','correlation')},
            deliveredMeasurements={key:report['measurements']['delivered_pcm24'][key] for key in ('integratedLufs','loudnessRangeLu','truePeakDbtp','correlation')},
            compressionMaximumReductionDb=report['compression']['maximumReductionDb'],limiterMaximumReductionDb=report['limiter']['maximumReductionDb'],
            constantGainDb=report['constantGainDb'],eqBypassed=report['eqBypassed'],comparison=report['comparison'],
            sourceBytesUnchanged=True,noCaptureExecution=True,artisticAcceptance='Pending human listening')
    (output/'verification.json').write_text(json.dumps(summary,indent=2,allow_nan=False)+'\n')
    print(output/'verification.json',flush=True)


if __name__=='__main__':main()
