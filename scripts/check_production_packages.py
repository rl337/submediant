#!/usr/bin/env python3
"""Retain both full room recordings; prove source-free remix and mix regeneration."""
import argparse
from dataclasses import replace
import json
from pathlib import Path
from submediant.production import ProductionPackage,ProductionConfig
from submediant.production_audio import ProductionCapture,file_hash
from submediant.production_storage import read_package,package_path
from submediant.master_meter import MeterOptions

ROOT=Path(__file__).resolve().parents[1]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir',type=Path,default=ROOT/'build/productions')
    parser.add_argument('--ffmpeg',default='ffmpeg');args=parser.parse_args()
    class Config(ProductionConfig):
        def get_meter_options(self):return MeterOptions(args.ffmpeg)
    class NoCapture(ProductionCapture):
        def render(self,*args):raise AssertionError('Remix executed capture')
    class RemixConfig(Config):
        def get_capture_class(self):return NoCapture
    output=args.output_dir.resolve();output.mkdir(parents=True,exist_ok=True);report={}
    source=dict(song=ROOT/'examples/performance/session-ensemble.song.json',studio=ROOT/'studios/session-ensemble.equipment.json',binding=ROOT/'examples/performance/session-ensemble.binding.json')
    pins={str(p):file_hash(p) for p in source.values()}
    for room_id in ('rickshaw-stop','abbey-road-studio-two'):
        root=output/room_id;package=ProductionPackage(root,Config)
        if not root.exists():package.initialize(room_id,**source,room=ROOT/'studios/rooms'/f'{room_id}.room.json')
        print('Building retained recording: '+room_id,flush=True)
        original=package.build();recipe,_=read_package(root)
        narrower=replace(recipe.mixes[0],id='closer-stereo',strips=tuple(replace(s,sends=(s.sends[0]*.75+s.sends[1]*.25,s.sends[0]*.25+s.sends[1]*.75)) for s in recipe.mixes[0].strips))
        remix=ProductionPackage(root,RemixConfig);remix.add_mix(narrower);built=remix.build()
        assert {a.subject:a.sha256 for a in original.artifacts if a.role=='capture'}=={a.subject:a.sha256 for a in built.artifacts if a.role=='capture'}
        expected={a.id:a.sha256 for a in built.artifacts}
        remix.clean('mixes');assert not remix.verify()['complete']
        rebuilt=remix.build();assert expected=={a.id:a.sha256 for a in rebuilt.artifacts}
        assert remix.verify()['complete']
        measurements={a.subject:json.loads(package_path(root,a.path).read_text()) for a in rebuilt.artifacts if a.role=='measurement'}
        report[room_id]=dict(captureId=recipe.capture_id,sourceFreeRemix=True,mixDeleteRebuildExact=True,
            captureCount=len(recipe.tracks),mixes=[m.id for m in rebuilt.mixes],
            measurements={name:{key:r[key] for key in ('integratedLufs','maximumShortTermLufs','loudnessRangeLu','truePeakDbtp')} for name,r in measurements.items()},
            manifest=str(root/'manifest.json'))
    assert pins=={str(p):file_hash(p) for p in source.values()}
    (output/'verification.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(output/'verification.json',flush=True)


if __name__=='__main__':main()
