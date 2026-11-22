"""Reproduce the accepted trio from checked-in inputs, with optional verified video."""
from dataclasses import dataclass,replace
from pathlib import Path
from typing import ClassVar
import argparse,json,math,re,subprocess
import numpy as np
from submediant.bowed_equipment import BowedInstrumentDefinition,BowedStringSetup,BowedSynthesisProfile,BodyMode,CelloDefinition
from submediant.equipment_model import EquipmentStudioDefinition
from submediant.equipment_studio import EquipmentStudio
from submediant.performance_model import MusicalSong,PerformanceBinding
from submediant.component_model import SignalRef,record,require
from submediant.studio_video import VideoOptions
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'examples/performance/string-trio'

@dataclass(frozen=True)
class TrioUpperStringDefinition(BowedInstrumentDefinition):
    string_count: ClassVar[int]=4
    KIND: ClassVar[str]='research-upper-string'
    @property
    def component(self):return replace(super().component,exposed_interface_only=True)

@dataclass(frozen=True)
class TrioCelloDefinition(CelloDefinition):
    @property
    def component(self):return replace(super().component,exposed_interface_only=True)

def build_session():
    manifest=json.loads((ROOT/'docs/architecture/accepted-bowed-baseline.json').read_text())
    raw=json.loads((DATA/'upper-string-profiles.json').read_text());record(raw,('version','qualification','profiles'));require(type(raw['version']) is int and raw['version']==1,'Unsupported audition profiles')
    require(isinstance(raw['profiles'],list) and len(raw['profiles'])==2,'Expected violin and viola profiles')
    definitions={}
    for p in raw['profiles']:
        record(p,('family','id','knots','spectral','harmonic_knots','excitation','pizzicato','modes','source_commit','source_pins'))
        family=p['family'];require(family in ('violin','viola') and family not in definitions,'Invalid audition family')
        profile=BowedSynthesisProfile(**{k:v for k,v in p.items() if k not in ('family','modes')},modes=tuple(BodyMode(*m) for m in p['modes']))
        settings=manifest['instruments'][family]
        definitions[family]=TrioUpperStringDefinition(family,family.title()+' / fitted excitation',strings=tuple(BowedStringSetup(f'string-{i+1}',pitch) for i,pitch in enumerate(settings['tuning'])),profile=profile,level=settings['level'],body_gain=settings['bodyGain'],bite=settings['bite'],color=settings['color'])
    base=EquipmentStudioDefinition.load(ROOT/'studios/cello-room.equipment.json');original=next(d for d in base.devices if d.id=='cello')
    cello=TrioCelloDefinition(original.id,original.label,level=original.level,body_gain=original.body_gain,bite=original.bite,color=original.color)
    parts=('violin','viola','cello')
    connections=tuple(replace(c,source=replace(c.source,device=p)) for p in parts for c in base.connections if c.source.device=='cello')+tuple(c for c in base.connections if c.source.device!='cello')
    studio=replace(base,id='thread-of-dusk-studio',devices=(definitions['violin'],definitions['viola'],cello,*[d for d in base.devices if d.id!='cello']),connections=connections)
    song=MusicalSong.load(DATA/'thread-of-dusk.song.json')
    binding=PerformanceBinding.from_dict(dict(format='submediant.binding',version=1,assignments=[dict(part=p,device=p) for p in parts]))
    return EquipmentStudio(studio).session(song,binding),manifest

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output-dir',type=Path,default=ROOT/'build/string-trio');parser.add_argument('--video',action='store_true');args=parser.parse_args();out=args.output_dir.resolve();out.mkdir(parents=True,exist_ok=True)
    session,baseline=build_session();movie=out/'trio.mp4' if args.video else None
    with session.export(out/'trio.wav',movie,options=VideoOptions(fps=12),inputs=(DATA/'upper-string-profiles.json',ROOT/'docs/architecture/accepted-bowed-baseline.json')) as result:
        assert result.wav_sha256==baseline['verification']['wavSha256'],'Accepted trio WAV changed'
        assert result.frames==baseline['verification']['samples'] and len(result.signals)==116
        for family in ('violin','viola'):assert all(not np.any(x) for x in result.signals[SignalRef((family,),'body')].iter_chunks())
        report=dict(wavSha256=result.wav_sha256,samples=result.frames,seconds=result.frames/24000,signalCount=len(result.signals),acceptedBaselineExact=True)
        if args.video:
            decoded=subprocess.check_output(['ffmpeg','-v','error','-i',str(movie),'-map','0:a:0','-f','s16le','pipe:1']);assert decoded==result.pcm.tobytes()
            progress=subprocess.check_output(['ffmpeg','-v','error','-i',str(movie),'-map','0:v:0','-c','copy','-f','null','-progress','pipe:1','-'],text=True);frames=int(re.findall(r'frame=(\d+)',progress)[-1]);assert frames==math.ceil(result.frames*12/24000)
            report.update(decodedAudioSampleExact=True,videoFrames=frames)
    if args.video:
        playback=out/'trio-playback.mp4';subprocess.run(['ffmpeg','-v','error','-y','-i',str(movie),'-c:v','copy','-c:a','aac','-b:a','192k','-ar','48000','-ac','2','-movflags','+faststart',str(playback)],check=True)
        samples=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',str(playback),'-map','0:a:0','-f','f32le','pipe:1']),'<f4');assert np.isfinite(samples).all() and .001<np.max(abs(samples))<1;assert abs(len(samples)/96000-report['seconds'])<.05;report['aacPeak']=float(np.max(abs(samples)))
    (out/'verification.json').write_text(json.dumps(report,indent=2)+'\n');print(out/'verification.json')

if __name__=='__main__':main()
