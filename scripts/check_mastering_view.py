#!/usr/bin/env python3
"""Export the rock ensemble with real stereo mastering observations and cables."""
import argparse
from dataclasses import replace
from pathlib import Path
from pyiv import get_injector
from submediant import EquipmentStudio,EquipmentStudioDefinition,MusicalSong,PerformanceBinding
from submediant.mastering import MasteringConfig
from submediant.mastering_performance import MasteringPerformanceExporter
from submediant.studio_video import VideoOptions

ROOT=Path(__file__).resolve().parents[1]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir',type=Path,default=ROOT/'build/mastering-view')
    parser.add_argument('--excerpt',type=int,help='First N seconds for a short verification movie')
    parser.add_argument('--video',action='store_true')
    args=parser.parse_args();output=args.output_dir;output.mkdir(parents=True,exist_ok=True)
    song=MusicalSong.load(ROOT/'examples/performance/session-ensemble.song.json')
    if args.excerpt:
        frames=args.excerpt*24000
        song=replace(song,duration_frames=frames,phrases=(),parts=tuple(replace(p,notes=tuple(n for n in p.notes if n.end_frame<=frames),events=tuple(e for e in p.events if e.frame<frames)) for p in song.parts))
    session=EquipmentStudio(EquipmentStudioDefinition.load(ROOT/'studios/session-ensemble.equipment.json')).session(song,PerformanceBinding.load(ROOT/'examples/performance/session-ensemble.binding.json'))
    exporter=get_injector(MasteringConfig()).inject(MasteringPerformanceExporter)
    # Instrument counters prove these are the same live executions, not replayed
    # or resynthesized merely to obtain animation observations.
    calls={'synthesis':0,'mastering':0}
    def counted(owner,name,key):
        original=getattr(owner,name)
        def invoke(*a,**kw):calls[key]+=1;return original(*a,**kw)
        setattr(owner,name,invoke)
    counted(session.renderer,'render','synthesis');counted(exporter.engine,'render','mastering')
    report=exporter.export(session,output/'master.wav',preview=output/'components.png',metadata=output/'measurements.json',
        video=output/'mastering.mp4' if args.video else None,options=VideoOptions(fps=2),preview_seconds=min(8,args.excerpt-1) if args.excerpt else 8)
    assert calls=={'synthesis':1,'mastering':1},calls
    assert report['visualization']['stageRates']==dict(input=24000,eq=24000,compression=24000,gain=24000,limiter=192000,delivery=48000)
    print(dict(calls=calls,frames=report['outputFrames'],rate=report['outputRate'],preview=str(output/'components.png')),flush=True)


if __name__=='__main__':main()
