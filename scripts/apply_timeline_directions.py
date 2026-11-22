"""Author a newly pinned timeline using explicit frame directions and source groups."""
from pathlib import Path
from dataclasses import asdict
import argparse,json
from pyiv import get_injector
from submediant.song_model import SongData
from submediant.studio import StudioDefinition
from submediant.timeline_directions import TimelineDirections,TimelineDirectionCompiler
from submediant.timeline_direction_config import TimelineDirectionConfig
from submediant.output_paths import check_output_paths
from submediant.phrase_directions import PerformanceMode

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('sequence',type=Path);p.add_argument('directions',type=Path);p.add_argument('output',type=Path);p.add_argument('--performance-mode',choices=[m.value for m in PerformanceMode],default='normal');a=p.parse_args()
    report=a.output.with_name(a.output.stem+'.interpretation.json');check_output_paths([a.sequence,a.directions],[a.output,report])
    song=SongData.from_json(a.sequence.read_bytes());directions=TimelineDirections.load(a.directions)
    compiler=get_injector(TimelineDirectionConfig(song,StudioDefinition.wiggle())).inject(TimelineDirectionCompiler)
    result=compiler.compile(song,directions,PerformanceMode(a.performance_mode))
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result.song.to_wire(),separators=(',',':'))+'\n')
    report.write_text(json.dumps(dict(algorithm=compiler.implementation_id,interpretationIdentity=result.interpretation_identity,sourceWavSha256=song.expected_wav_sha256,wavSha256=result.song.expected_wav_sha256,changedEvents=result.changed_events,trace=[asdict(t) for t in result.trace]),indent=2)+'\n')
    print(str(a.output)+' sha256='+result.song.expected_wav_sha256+' changed='+str(result.changed_events))
if __name__=='__main__':main()
