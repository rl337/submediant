"""Render Georgia with frozen playable bowed candidates; preserve authored performance."""
from pathlib import Path
from dataclasses import replace
import argparse,json,zipfile
from hashlib import sha256
import numpy as np
from submediant.bowed_physics import BowedPhysicsModel,PhysicsBowedConfig,definition
from submediant.bowed_continuity import ContinuousBowedConfig,ContinuousBowedOptions
from submediant.performance_model import MusicalSong
from submediant.equipment_studio import EquipmentStudio
from submediant.phrase_directions import PerformanceMode
from submediant.component_model import require,identity,SignalRef
from submediant.instrument_description import canonical_json
from scripts.check_string_trio import build_session
from scripts.auto_modeler import write_new
from scripts.physical_modeler import snapshot
ROOT=Path(__file__).resolve().parents[1]

class GeorgiaOriginalConfig(ContinuousBowedConfig):
    def get_continuous_bowed_options(self):return ContinuousBowedOptions(portamento_frames=288)

def render(study,source,out,*,model_parser=BowedPhysicsModel.parse,candidate_config=PhysicsBowedConfig,arms=('scratch-fit','extended-fit')):
    require(not out.exists(),'Preserve Georgia auditions')
    complete=json.loads((study/'complete.json').read_text());frozen=study/'frozen.json'
    require(sha256(frozen.read_bytes()).hexdigest()==complete['frozen_sha256'],'Changed frozen models')
    models=json.loads(frozen.read_text())['models'];song=MusicalSong.load(source/'trio.song.json');base,_=build_session()
    levels={'violin':.62,'viola':.70,'cello':.78};devices=[]
    for d in base.studio.devices:
        if d.id in levels:d=replace(d,level=levels[d.id],bite=.018)
        elif d.id=='master':d=replace(d,gain=.75)
        devices.append(d)
    original=replace(base.studio,id='georgia-physics-audition',devices=tuple(devices))
    sessions={};performance=None;work={}
    for arm in ('before',*arms):
        studio=original
        if arm!='before':
            ds=tuple(definition(model_parser(canonical_json(models[d.id][arm])),d.id,levels[d.id]) if d.id in levels else d for d in original.devices)
            studio=replace(original,devices=ds)
        s=EquipmentStudio(studio,GeorgiaOriginalConfig if arm=='before' else candidate_config).session(song,base.binding,performance_mode=PerformanceMode.GOAT)
        notes=tuple((p.definition.id,p.notes) for p in s.plan.devices if p.notes)
        signature=identity(notes)
        if performance is None:performance=signature
        require(signature==performance,'Models changed resolved numeric performance')
        require(s.plan.output_frames<=24000*250,'Georgia duration exceeds registered audition bound')
        budget=sum(n.duration_frames*65 for _,ns in notes for n in ns)
        require(budget<=2000000000,'Georgia harmonic work budget exceeded')
        work[arm]=dict(max_harmonic_frame_work=budget,notes=sum(len(ns) for _,ns in notes),frames=s.plan.output_frames)
        sessions[arm]=s
    out.mkdir(parents=True);inputs={str(p):sha256(p.read_bytes()).hexdigest() for p in (frozen,study/'protocol.json',source/'trio.song.json',ROOT/'examples/performance/string-trio/upper-string-profiles.json',ROOT/'docs/architecture/accepted-bowed-baseline.json')}
    write_new(out/'started.json',dict(inputs=inputs,performance_identity=performance,preflight=work))
    with zipfile.ZipFile(out/'source.zip','w',zipfile.ZIP_DEFLATED) as z:
        for name,data in snapshot().items():z.writestr(name,data)
    reports={}
    try:
        for arm,s in sessions.items():
            print('Rendering Georgia',arm,flush=True)
            with s.export(out/(arm+'.wav')) as r:
                peak=max(float(max(abs(c),default=0)) for c in r.signals[SignalRef(('master',),'out')].iter_chunks())
                pcm=r.pcm.tobytes();require(not np.any(np.frombuffer(pcm,'<i2')[-240:]),'Nonzero final tail')
                if arm=='before':
                    historical=json.loads((source/'verification.json').read_text())
                    require(r.wav_sha256==historical['wavSha256'],'Georgia original does not replay exactly')
                reports[arm]=dict(wav_sha256=r.wav_sha256,render_id=r.render_id,seconds=r.frames/24000,peak=peak,
                    signals=len(r.signals),zero_final_tail=True)
                require(np.isfinite(peak) and 0<peak<1,'Clipped/silent performance')
        require(inputs=={p:sha256(Path(p).read_bytes()).hexdigest() for p in inputs},'Audition inputs changed')
        write_new(out/'report.json',dict(renders=reports,performance_identity=performance,preflight=work,inputs=inputs,
            gains='Original violin .62, viola .70, cello .78, master .75; no source RMS matching or normalization.',
            qualifications=['Registered fitted paths auditioned; no winner selected or native promotion.','All three bowed sources replaced, original score and resolved expression preserved.','Calibration scope: '+json.loads((study/'protocol.json').read_text()).get('selection','See study protocol')+' Musical gestures remain a separate audition.','Prescribed modal drive plus independent passive modes; not a solved bow-friction simulation.']))
        write_new(out/'complete.json',{p.name:sha256(p.read_bytes()).hexdigest() for p in out.iterdir() if p.is_file()})
    except BaseException as e:write_new(out/'failed.json',dict(error=str(e)));raise

def main(argv):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('study',type=Path);p.add_argument('output',type=Path);p.add_argument('--source',type=Path,default=ROOT.parent/'submediant/build/georgia-flowing-conversation');a=p.parse_args(argv)
    render(a.study.resolve(),a.source.resolve(),a.output.resolve())
