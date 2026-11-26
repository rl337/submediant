"""Audio-only rock audition of frozen physical candidates, without native promotion."""
import argparse,json,math,wave
from pathlib import Path
from hashlib import sha256
from dataclasses import replace
import numpy as np
from pyiv import get_injector
from submediant.component_model import require,RATE
from submediant.component_model import SignalRef
from submediant.performance_model import MusicalSong,PerformanceBinding,Note
from submediant.equipment_model import EquipmentStudioDefinition
from submediant.equipment_studio import EquipmentStudio
from submediant.guitar_candidate import GuitarPhysicsModel,GuitarPhysicsCompiler,GuitarPhysicsBank,GuitarCandidateOptions
from submediant.batch_trial_models import BatchTrialModel,BatchTrialRenderer,BASS_TUNING
from submediant.percussion_events import DrumStrike,DrumArticulation
from submediant.instrument_description import canonical_json
from scripts.physics_batch_study import BatchConfig,audit_target
from scripts.auto_modeler import wav_file,write_new
ROOT=Path(__file__).resolve().parents[1]
SHELLS=('kick','snare','high-tom','low-tom','floor-tom')

def pin(path):return sha256(path.read_bytes()).hexdigest()
def read(path):return json.loads(path.read_text())
def rms(x):return float(np.sqrt(np.mean(x*x)))

def string_state(model,notes,frames,tuning,compiler):
    """Explicit tuning validation; shared modal arithmetic preserves note gates."""
    require(len(notes)<=1024,'Event budget exceeded');previous={};entries=[];work=0;edges=[]
    for n in sorted(notes,key=lambda n:(n.start_frame,n.voice,n.id)):
        require(type(n) is Note and not n.bends and n.slide_from is None and n.finger_lift,'Unsupported string gesture')
        require(n.voice in tuple(f'string-{i+1}' for i in range(len(tuning))),'Invalid string assignment')
        opening=tuning[int(n.voice.split('-')[1])-1]
        require(opening<=n.pitch<=opening+24 and previous.get(n.voice,0)<=n.start_frame,'Invalid fret or overlapping gate')
        previous[n.voice]=n.end_frame;modes=compiler.modes(model,n.pitch)
        length=min(n.duration_frames+model.release_frames,max(m.frames for m in modes))
        require(n.start_frame+length+127<=frames,'Truncated string tail')
        bound=sum(abs(m.velocity_coefficient) for m in modes)*n.velocity
        edges.extend(((n.start_frame,1,n.voice,bound),(n.start_frame+length+127,-1,n.voice,bound)))
        entries.append((n,modes,length));work+=length*len(modes)
    require(work<=1000000000,'Offline ensemble work budget exceeded')
    active={};headroom=0
    for _,delta,voice,bound in sorted(edges):
        active[voice]=active.get(voice,0)+delta;headroom+=delta*bound
        require(active[voice]<=8 and headroom<.95,'String density/headroom budget exceeded')
    return dict(entries=tuple(entries),kernel=compiler.electrical_kernel(model))

def render_strings(model,notes,frames,tuning,compiler,block=16384):
    state=string_state(model,notes,frames,tuning,compiler)
    bank=GuitarPhysicsBank(model,compiler,GuitarCandidateOptions());out=np.zeros(frames)
    for first in range(0,frames,block):out[first:first+block]=bank.window(state,first,min(frames,first+block)).outputs['out']
    return out

def route(plan,factories,sources):
    """Replay external ports only; this deliberately does not manufacture panel signals."""
    outputs=[]
    for p in plan.devices:
        if p.definition.id in sources: result=sources[p.definition.id]
        else:
            inputs={}
            for link in p.inputs:
                values=outputs[link.source_index][link.source_port]
                destination=inputs.setdefault(link.target_port,np.zeros(p.output_frames))
                destination[:len(values)]+=values*link.gain.as_dsp_float()
            result=factories.factory_for(p.definition).create(p.definition).process(p.notes,inputs,p.output_frames).outputs
        require(all(len(x)==p.output_frames and np.isfinite(x).all() for x in result.values()),'Invalid routed output')
        outputs.append(result)
    return outputs[plan.master_index][plan.master_port]

def extended_plan(plan,source_lengths):
    devices=[]
    for p in plan.devices:
        length=source_lengths.get(p.definition.id,p.output_frames)
        if p.inputs:length=max(length,max(devices[l.source_index].output_frames for l in p.inputs)+p.definition.tail_frames)
        devices.append(replace(p,output_frames=length))
    return replace(plan,devices=tuple(devices),output_frames=devices[plan.master_index].output_frames)

def render(out,batch,solid,bass_gain=None):
    require(bass_gain is None or math.isfinite(bass_gain) and 0<=bass_gain<=32,
            "Bass audition gain must be finite and between 0 and 32")
    require(not out.exists(),'Preserve existing comparison');out.mkdir(parents=True)
    sources_paths=[ROOT/'examples/performance/session-ensemble.song.json',ROOT/'studios/session-ensemble.equipment.json',ROOT/'examples/performance/session-ensemble.binding.json',solid]
    models={};completion=read(batch/'complete.json')
    for target in ('solid-wood-bass',*SHELLS):
        folder=batch/target;audit_target(folder)
        require(pin(folder/'complete.json')==completion['targets'][target],'Changed batch completion')
        path=folder/'frozen.json';sources_paths.append(path)
        models[target]=BatchTrialModel.parse(canonical_json(read(path)['models']['scratch-fit']))
    hashes={str(p):pin(p) for p in sources_paths}
    write_new(out/'started.json',dict(inputs=hashes,scope='Hybrid scratch audition: native cymbals/hat controls, native ghost snare hits, accepted Cedar lead retained.'))
    try:
        song=MusicalSong.load(sources_paths[0]);studio=EquipmentStudioDefinition.load(sources_paths[1]);binding=PerformanceBinding.load(sources_paths[2])
        session=EquipmentStudio(studio).session(song,binding);plan=session.plan;factories=session.renderer.factories
        by_id={p.definition.id:p for p in plan.devices};compiler=get_injector(BatchConfig()).inject(GuitarPhysicsCompiler)
        trial=get_injector(BatchConfig()).inject(BatchTrialRenderer)
        guitar=GuitarPhysicsModel.parse(read(solid)['model']);bass=replace(GuitarPhysicsModel.parse(models['solid-wood-bass'].baseline),**models['solid-wood-bass'].parameters)
        # Preflight before native DSP. Exact score voices/gates, finite-support full tails.
        lengths={id_:max(p.output_frames,max(n.end_frame for n in p.notes)+m.release_frames+127) for id_,m in (('rhythm',guitar),('bass',bass)) for p in (by_id[id_],)}
        for id_,m,tuning in (('rhythm',guitar,guitar.tuning),('bass',bass,BASS_TUNING)):
            string_state(m,by_id[id_].notes,lengths[id_],tuning,compiler)
        drums=by_id['drums'];events=drums.notes;support={}
        for target in SHELLS:
            p=models[target].parameters
            # T60 is an amplitude -60dB point, not the isolated fitting-window end.
            support[target]=math.ceil(max(p['t60'],p['noise_t60'])*2*RATE) # -120dB
            require(128<=support[target]<=120000,'Unsupported full percussion support')
        lengths['drums']=max(drums.output_frames,max(e.frame+support[e.piece] for e in events if isinstance(e,DrumStrike) and e.piece in SHELLS))
        newplan=extended_plan(plan,lengths)
        print('Rendering native baseline',flush=True)
        native={}
        with session.export(out/'native-exact.wav') as result:
            for p in plan.devices:
                if p.inputs:continue
                native[p.definition.id]={ref.port:reader[:] for ref,reader in result.signals.items() if ref.path==(p.definition.id,)}
            master=result.signals[SignalRef((plan.devices[plan.master_index].definition.id,),plan.master_port)][:]
            native_pcm=np.frombuffer(result.pcm.tobytes(),dtype='<i2');native_id=result.render_id
        replay=route(plan,factories,native)
        require(np.array_equal(np.rint(replay*32767).astype('<i2'),native_pcm),'Native routing replay PCM differs')
        print('Native routing replay: exact PCM',flush=True)
        def pad_sources(s):return {id_:{port:np.pad(x,(0,next(p.output_frames for p in newplan.devices if p.definition.id==id_)-len(x))) for port,x in ports.items()} for id_,ports in s.items()}
        before_sources=pad_sources(native);after_sources=pad_sources(native)
        for id_,m,tuning in (('rhythm',guitar,guitar.tuning),('bass',bass,BASS_TUNING)):
            print('Rendering physical',id_,flush=True)
            audio=render_strings(m,by_id[id_].notes,lengths[id_],tuning,compiler)
            # Different block partition must produce identical samples.
            check=render_strings(m,by_id[id_].notes,lengths[id_],tuning,compiler,65536)
            require(np.array_equal(audio,check),'String block partition changed samples')
            after_sources[id_]['out']=audio
        print('Rendering physical shells; retaining native ghosts and cymbals',flush=True)
        ghost_events=tuple(e for e in events if isinstance(e,DrumStrike) and e.piece=='snare' and e.articulation is DrumArticulation.GHOST)
        ghost_audio=factories.factory_for(drums.definition).create(drums.definition).process(ghost_events,{},lengths['drums']).outputs['snare']
        for target in SHELLS:
            audio=np.zeros(lengths['drums']);piece=next(p for p in drums.definition.pieces if p.id==target)
            for e in events:
                if not isinstance(e,DrumStrike) or e.piece!=target or e.articulation is DrumArticulation.GHOST:continue
                require(e.articulation is DrumArticulation.NORMAL,'Unsupported shell articulation')
                if e.velocity==0:continue
                seed=int.from_bytes(sha256(f'{drums.definition.seed}:{target}:{e.id}'.encode()).digest()[:4],'little')%(2**31)
                kernel=trial.render(models[target],None,support[target],seed,e.velocity)
                require(np.array_equal(kernel,trial.render(models[target],None,support[target],seed,e.velocity)),'Nondeterministic hit')
                # Fade only the last 5ms of the -120dB support.
                kernel[-120:]*=np.linspace(1,0,120)
                audio[e.frame:e.frame+len(kernel)]+=kernel*piece.level.as_dsp_float()*drums.definition.level.as_dsp_float()
            if target=='snare':audio+=ghost_audio
            after_sources['drums'][target]=audio
        after_sources['drums']['out']=sum(after_sources['drums'][p.id] for p in drums.definition.pieces)
        gains={};balanced={id_:{port:x.copy() for port,x in ports.items()} for id_,ports in after_sources.items()}
        for id_,port in (('rhythm','out'),('bass','out'),*(('drums',p) for p in SHELLS)):
            before=before_sources[id_][port];after=after_sources[id_][port]
            gain=rms(before[:song.duration_frames])/max(rms(after[:song.duration_frames]),1e-12)
            if id_=='bass' and bass_gain is not None:gain=bass_gain
            gains[id_+'/'+port]=gain;balanced[id_][port]*=gain
            wav_file(out/(id_+'-'+port+'-raw.wav'),after,4)
        balanced['drums']['out']=sum(balanced['drums'][p.id] for p in drums.definition.pieces)
        masters={'before':route(newplan,factories,before_sources),'physical-fixed-gains':route(newplan,factories,after_sources),'physical-balanced':route(newplan,factories,balanced)}
        attenuation=min(1,.9/max(float(np.max(abs(x))) for x in masters.values()))
        for name,x in masters.items():wav_file(out/(name+'.wav'),x*attenuation,4)
        require(hashes=={str(p):pin(p) for p in sources_paths},'Inputs changed during audition')
        report=dict(format='submediant.rock-physics-audition',version=1,inputs=hashes,native_render_id=native_id,native_replay_pcm_exact=True,
            frames=newplan.output_frames,seconds=newplan.output_frames/RATE,authored_seconds=song.duration_frames/RATE,
            replacements=['rhythm: simple-electric-guitar -> solid-body scratch-fit','bass: solid-wood scratch-fit',*SHELLS],
            retained=['physical Cedar lead','native crash/ride and open/closed hi-hat with zones and closure',f'{len(ghost_events)} native ghost-snare hits'],
            event_counts={p.definition.id:len(p.notes) for p in plan.devices if p.notes},
            balancing='One gain per replaced source, full authored-score RMS before amps unless an explicit bass gain overrides it; listening mix only, not corpus fitting or equal perceived loudness.',source_gains=gains,bass_gain_override=bass_gain,common_attenuation=attenuation,
            levels={name:dict(raw_peak=float(max(abs(x))),delivered_rms_dbfs=20*math.log10(max(rms(x*attenuation),1e-12))) for name,x in masters.items()},
            checks=['native routing exact PCM','deterministic per-event kernels','string block-partition equality','complete propagated tails','frozen input hashes unchanged'],
            limitations=['Hybrid audition, not native integration or universal model acceptance.','Scratch shells calibrated only to isolated normal hits; ghost timbre deliberately native.','Cymbal/hat scratch models lack calibrated zones and state transitions and are not used.','No new corpus access, fitting or inferred physical dimensions.'])
        write_new(out/'report.json',report);write_new(out/'complete.json',{p.name:pin(p) for p in out.iterdir() if p.is_file()})
        print(out/'report.json',flush=True)
    except BaseException as error:write_new(out/'failed.json',dict(error=str(error)));raise

def main(argv):
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='action',required=True)
    r=sub.add_parser('render');r.add_argument('output',type=Path);r.add_argument('--batch',type=Path,default=ROOT/'build/physics-batch-v2');r.add_argument('--solid',type=Path,default=ROOT/'build/solid-guitar-v1/scratch-fit/candidate.json')
    r.add_argument('--bass-gain',type=float,help='Override the balanced bass source gain; 1 removes its RMS-matching boost.')
    a=p.parse_args(argv);render(a.output.resolve(),a.batch.resolve(),a.solid.resolve(),a.bass_gain)
