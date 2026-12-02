"""Six purpose-specific study previews, rendered from durable observations.

Run --record --faces --master before --render. Native geometry is preflighted
against verified retained data; source execution and mastering are trapped during
visual replay. Performances use the complete native board and bottom mastering row.
These previews do not claim complete eight-view release qualification.
"""
from dataclasses import dataclass,replace,asdict
from pathlib import Path
from contextlib import ExitStack
from unittest.mock import patch
import argparse,json,math,subprocess,shutil,os,html
from fractions import Fraction
from types import SimpleNamespace
from submediant.signal_spool import SignalReader
import numpy as np
from pyiv import get_injector
from submediant import EquipmentStudio,EquipmentStudioDefinition,MusicalSong,PerformanceBinding
from submediant.component_model import SignalRef,require,identity
from submediant.room_capture import RoomScene,RoomCaptureConfig
from submediant.equipment_observations import EquipmentObservationConfig,EquipmentObservationRecorder
from submediant.observation_bundle import ObservationBundleService
from submediant.observation_planning import ObservationPlanningOptions
from submediant.observation_plan_model import ProductionPreset,SampleRequirement
from submediant.observation_views import RetainedEquipmentView
from submediant.production_audio import file_hash
from submediant.static_plate_tools import SvgPlateRasterizer
from submediant.static_plate_pcm import PlatePcmWave
from submediant.static_plate_export import _pcm_digest
from submediant.equipment_representation import EquipmentViewConfig,EquipmentViewRenderer,ViewTypographyOptions
from submediant.equipment_representation_model import EquipmentViewRequest,EquipmentViewOptions,RepresentationFamily,ViewSize
from submediant.static_plate_artwork import StaticPlateArtwork
from submediant.static_plate_model import RoomPlate,FlatPlateOutput
from submediant.static_plate_export import StaticPlateConfig
from submediant.master_meter import MeterOptions
from submediant.mastering_model import MasteringSettings,TonalEQ,LinkedCompressor
from check_static_plates import sharp_options
from purpose_gallery_verification import verify_movie,verify_playback,verify_concatenated_pcm
from performance_gallery_board import microphone_projection,NativePerformanceCanvas,FullPerformanceBoard

ROOT=Path(__file__).resolve().parents[1]
ASSETS=ROOT/'examples/performance/purpose-gallery'


@dataclass(frozen=True)
class GalleryCase:
    id: str
    purpose: str
    preset: ProductionPreset
    participants: int
    width: int=1920
    height: int=1080
    fps: int=12
    focus_seconds: int=4
    packing_order: tuple[str,...]=()


CASES=(GalleryCase('solo','Solo performance / contribution',ProductionPreset.SOLO,1,3840,2160),
       GalleryCase('small','Duet / trio performance',ProductionPreset.SMALL,3,3840,2160),
       GalleryCase('comparison','Environment / mastering experiment',ProductionPreset.COMPARISON,3),
       GalleryCase('medium','Quartet / quintet release preview',ProductionPreset.MEDIUM,4,3840,2160,8),
       GalleryCase('large','Large production release preview',ProductionPreset.LARGE,6,3840,2160,8,3,('bass-mic','lead-mic','drums-mic','rhythm-amp','rhythm','marimba','drums','rhythm-mic','marimba-mic','uke-mic','lead-amp','lead','uke','bass','bass-amp','mix')))


def write_json(path,value):path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')
def invoke(ffmpeg,args):subprocess.run([ffmpeg,'-nostdin','-v','error',*map(str,args)],check=True,timeout=600)


def session_for(case):
    path=ASSETS/('small' if case.id=='comparison' else case.id)
    scene=RoomScene.load(path/'room.json');studio=RoomCaptureConfig().compile(EquipmentStudioDefinition.load(path/'studio.json'),scene)
    session=EquipmentStudio(studio).session(MusicalSong.load(path/'song.json'),PerformanceBinding.load(path/'binding.json'))
    require(len(session.binding.assignments)==case.participants,'Gallery participant count differs from authored roles')
    return session,scene


def configuration(ffmpeg):
    class RecordingConfig(EquipmentObservationConfig):
        def get_options(self):return replace(ObservationPlanningOptions(),max_records=96_000_000)
        def get_meter_options(self):return MeterOptions(ffmpeg)
    return RecordingConfig


def prepare_recording(rec,session,scene,*,preset,master_settings=None):
    visible=tuple({r for p in session.plan.layout.placements for r in p.element.signal_refs})
    return rec.prepare(session,scene,preset=preset,master_settings=master_settings,extra_signals=visible)


def record(case,root,ffmpeg):
    destination=root/case.id;destination.mkdir(exist_ok=True)
    session,scene=session_for(case);injector=get_injector(configuration(ffmpeg)());rec=injector.inject(EquipmentObservationRecorder);store=injector.inject(ObservationBundleService)
    if case.id=='comparison':
        require((root/'small/observations').is_dir(),'Record the small ensemble before its mastering comparison')
        branches=[]
        for name,compressor in (('A',LinkedCompressor(enabled=False)),('B',LinkedCompressor(threshold_db=-32,ratio=2))):
            settings=MasteringSettings(eq=TonalEQ(enabled=False),compressor=compressor,output_rate=24000,target_lufs=None)
            # The retained parent is a small performance. Comparison is a presentation
            # of its two explicit child revisions, not a second source performance.
            prepared=prepare_recording(rec,session,scene,preset=ProductionPreset.SMALL,master_settings=settings)
            bundle=selected_master_bundle(destination,name)
            if not bundle.exists():
                store.create(bundle,prepared.inputs)
                for stage in ('source','capture','mix','editorial'):store.import_stage(bundle,root/'small/observations',stage)
                rec.master(prepared,bundle,destination/(name+'.wav'))
            with store.open(bundle) as reader:
                require(reader.plan.acquisition_id==store.compile(prepared.inputs).acquisition_id,'Existing master belongs to a different observation plan; use a new output directory')
                require(reader.observation_data_ready,'Master branch is incomplete')
                require(reader.fragments['master'].audio_hash==file_hash(destination/(name+'.wav')),'Master audio changed')
                summary=reader.snapshot('master-summary')
                branches.append(dict(id=name,bundle=bundle.name,audio=name+'.wav',sha256=file_hash(destination/(name+'.wav')),settings=settings.to_dict(),measurements=summary,
                                     sourceFragment=reader.fragments['source'].identity,mixFragment=reader.fragments['mix'].identity,masterFragment=reader.fragments['master'].identity))
        require(branches[0]['sourceFragment']==branches[1]['sourceFragment'] and branches[0]['mixFragment']==branches[1]['mixFragment'],'A/B requires the identical parent performance and mix')
        # Both masters already use identical clocks. Concatenate their unchanged
        # PCM24 streams. Each branch retains its processor flush and natural tail.
        with PlatePcmWave(destination/'A.wav') as a,PlatePcmWave(destination/'B.wav') as b:
            require(a.info['rate']==b.info['rate']==24000 and a.info['channels']==b.info['channels']==2,'Comparison clocks differ')
            split=a.info['frames'];total=split+b.info['frames']
        invoke(ffmpeg,['-y','-i',destination/'A.wav','-i',destination/'B.wav','-filter_complex','[0:a][1:a]concat=n=2:v=0:a=1[a]','-map','[a]','-c:a','pcm_s24le',destination/'performance.wav'])
        verify_concatenated_pcm(destination/'performance.wav',(destination/'A.wav',destination/'B.wav'))
        manifest=dict(case=asdict(case),title='Wood, Wire and Time / compression comparison',branches=branches,
                      timeline=[dict(presentationStart=0,presentationStop=split,sourceStart=0,branch='A'),dict(presentationStart=split,presentationStop=total,sourceStart=0,branch='B')],
                      auditionGainDb=0,levelMatched=False,comparison='Same entire retained trio, A compressor bypass / B linked 2:1 at -32 dBFS; EQ off, identical limiter and delivery settings.')
    else:
        prepared=prepare_recording(rec,session,scene,preset=case.preset)
        bundle=destination/'observations'
        if not bundle.exists():
            costs=rec.record(session,prepared,bundle,destination/'performance.wav').costs
        else:costs=rec.bundles.compile(prepared.inputs).costs
        with store.open(bundle) as reader:
            require(reader.plan.acquisition_id==store.compile(prepared.inputs).acquisition_id,'Existing recording belongs to a different observation plan; use a new output directory')
            require(reader.observation_data_ready and reader.fragments['mix'].audio_hash==file_hash(destination/'performance.wav'),'Incomplete or changed parent recording')
            source=reader.fragments['source'].identity;mix=reader.fragments['mix'].identity
        manifest=dict(case=asdict(case),title=session.song.title,sourceFragment=source,mixFragment=mix,costs=asdict(costs),
                      authoredInputs={str(p.relative_to(ROOT)):file_hash(p) for p in (ASSETS/case.id).glob('*.json')},
                      excerpt='Authored opening preview; original selected events and durations preserved, later initiations omitted, all releases and processing tails retained.' if case.id in ('medium','large') else 'Complete authored performance',
                      arrangement='Original quartet plus independently authored ukulele offbeat responses and marimba roots/fifths.' if case.id=='large' else 'Existing musical roles')
    # Enum values are presentation data, never executable factories.
    manifest['case']['preset']=case.preset.value;write_json(destination/'recording.json',manifest)
    print('RECORDED',case.id,flush=True)


PARENT_STAGES=('source','capture','mix','editorial')


def parent_revisions(reader):
    require(all(s in reader.fragments for s in PARENT_STAGES),'Recording is missing a required parent stage')
    return tuple((s,reader.fragments[s].identity) for s in PARENT_STAGES)


def require_parent_revisions(reader,expected):
    require(parent_revisions(reader)==expected,'Master observations belong to a different selected recording')


def selected_master_bundle(path,role='master'):
    manifest=path/'observation-corrections.json';default=role if role!='master' else 'presentation-master'
    name=json.loads(manifest.read_text()).get(role,{}).get('selectedBundle',default) if manifest.exists() else default
    require(Path(name).name==name and name not in ('.','..'),'Invalid selected observation bundle')
    return path/name


def correct_clocks(case,root,ffmpeg):
    from correct_observation_master_clocks import correct_bundle
    path=root/case.id;store=get_injector(configuration(ffmpeg)()).inject(ObservationBundleService)
    roles=('A','B') if case.id=='comparison' else ('master',);selections={}
    for role in roles:
        original=path/(role if role!='master' else 'presentation-master')
        selections[role]=correct_bundle(store,original,original.with_name(original.name+'-clock-v2'))
    write_json(path/'observation-corrections.json',selections)
    if (path/'study.json').exists():
        report=json.loads((path/'study.json').read_text());report['observationBundles']=[s['selectedBundle'] for s in selections.values()]
        report['clockCorrections']=selections;write_json(path/'study.json',report)
    if (path/'mastering.json').exists():
        report=json.loads((path/'mastering.json').read_text());selection=selections['master']
        if selection['changed']:report.update(observationBundle=selection['selectedBundle'],masterFragment=selection['correctedMasterFragment'],clockCorrection=selection)
        write_json(path/'mastering.json',report)
    print('CORRECTED CLOCK METADATA',case.id,flush=True)


def master_performance(case,root,ffmpeg):
    require(case.id!='comparison','Comparison already selects its own master branches')
    verify_authored(case,root);session,scene=session_for(case);path=root/case.id
    injector=get_injector(configuration(ffmpeg)());rec=injector.inject(EquipmentObservationRecorder);store=injector.inject(ObservationBundleService)
    settings=MasteringSettings(eq=TonalEQ(enabled=False),compressor=LinkedCompressor(enabled=False),target_lufs=None,output_rate=48000)
    with store.open(path/'observations') as parent:
        expected_parent=parent_revisions(parent)
        require(parent.fragments['mix'].audio_hash==file_hash(path/'performance.wav'),'Selected audio differs from retained original mix')
    prepared=prepare_recording(rec,session,scene,preset=case.preset,master_settings=settings);bundle=selected_master_bundle(path)
    if not bundle.exists():
        store.create(bundle,prepared.inputs)
        for stage in ('source','capture','mix','editorial'):store.import_stage(bundle,path/'observations',stage)
        rec.master(prepared,bundle,path/'master.wav')
    with store.open(bundle) as reader:
        require_parent_revisions(reader,expected_parent)
        require(reader.plan.acquisition_id==store.compile(prepared.inputs).acquisition_id and reader.observation_data_ready,'Existing performance master has a different recipe or incomplete data')
        require(reader.fragments['master'].audio_hash==file_hash(path/'master.wav'),'Performance master changed')
        write_json(path/'mastering.json',dict(settings=settings.to_dict(),sourceMixFragment=reader.fragments['mix'].identity,masterFragment=reader.fragments['master'].identity,
            audio='master.wav',audioSha256=file_hash(path/'master.wav'),observationBundle=bundle.name,processing='EQ and compressor bypass / protective limiter / qualified 48 kHz PCM24 conversion'))
    print('MASTERED',case.id,flush=True)


def rms(values):return float(np.sqrt(np.mean(values*values))) if len(values) else 0.
def db(value):return 20*math.log10(max(value,1e-9))


class StudyBoard:
    """Native-sized read-only faces plus observed activity, output and score events.

    Layout is selected for 1080p or 4K. Fonts and geometry are authored separately;
    equipment images are never resized. The same board reads one selected branch.
    """
    def __init__(self,case,title,view,participants,faces,frames,branch='',caption='',native=None,crops=None,compression=None):
        from PIL import Image,ImageFont
        self.case,self.title,self.view,self.participants,self.faces,self.frames,self.branch,self.caption=case,title,view,participants,faces,frames,branch,caption
        self.native,self.crops,self.compression=native,crops or {},compression
        self.scale=2 if case.width==3840 else 1;s=self.scale
        self.base=Image.new('RGB',(case.width,case.height),'#10171d')
        self.small=ImageFont.load_default(size=18*s);self.font=ImageFont.load_default(size=22*s);self.heading=ImageFont.load_default(size=34*s)
        self.output=('master-output' if branch else 'mix');self.rate=24000
        self.last_metadata=dict(size=[case.width,case.height],focusPeriodSeconds=case.focus_seconds,faces='Native hardware controls and live retained observations, without widget scaling',
                                activity='Instrument out RMS/peak, before microphone capture; includes earlier ringing',output=[dict(path=[self.output],port=p) for p in ('left','right')],
                                participantSignals=[dict(part=p['part'],path=[p['device']],port='out') for p in participants])
    def samples(self,ref,start,stop):
        signal=self.view.signals[ref];start=max(0,min(start,len(signal)));stop=max(start,min(stop,len(signal)))
        return np.asarray(signal[start:stop],dtype=float)
    def frame_at(self,sample):
        from PIL import ImageDraw
        image=self.base.copy();d=ImageDraw.Draw(image);s=self.scale
        def text(x,y,t,font=None,fill='#b4c9ce'):d.text((x*s,y*s),t,font=font or self.font,fill=fill)
        def rect(box,**kw):d.rectangle(tuple(v*s for v in box),**kw)
        text(48,28,self.title,self.heading,'#f1e6c9');text(48,82,self.case.purpose+' / purpose-specific study preview')
        text(48,120,self.branch+'  '+self.caption,self.small)
        focus=(sample//(self.case.focus_seconds*self.rate))%len(self.participants);p=self.participants[focus]
        end=min(self.frames,sample+self.rate//self.case.fps)
        if self.branch:
            text(48,178,'LINKED COMPRESSION / observed input and output',self.font,'#e1e9ea')
            x,y,w,h=90,240,950,390;rect((x,y,x+w,y+h),outline='#425a66')
            d.line((x*s,(y+h)*s,(x+w)*s,y*s),fill='#506472',width=s)
            before=[self.samples(SignalRef(('master-eq',),port),sample,end) for port in ('left','right')]
            after=[self.samples(SignalRef(('master-compression',),port),sample,end) for port in ('left','right')]
            input_peak=np.maximum(np.abs(before[0]),np.abs(before[1]));output_peak=np.maximum(np.abs(after[0]),np.abs(after[1]))
            for j in range(0,len(input_peak),max(1,len(input_peak)//350)):
                if input_peak[j]<1e-7:continue
                a=max(-72,min(0,db(float(input_peak[j]))));b=max(-72,min(0,db(float(output_peak[j]))))
                px=(x+(a+72)/72*w)*s;py=(y+h-(b+72)/72*h)*s;d.ellipse((px-2*s,py-2*s,px+2*s,py+2*s),fill='#a3d9c8')
            text(x,y+h+12,'-72',self.small);text(x+w/2-130,y+h+12,'INPUT dBFS (max L/R)',self.small);text(x+w-14,y+h+12,'0',self.small)
            text(x,y-28,'OUTPUT dBFS / diagonal = unity / points = actual samples',self.small)
            incoming=rms(np.concatenate(before));outgoing=rms(np.concatenate(after));change=db(outgoing/incoming) if incoming>1e-12 else None
            text(48,686,'RMS change: '+('unavailable' if change is None else f'{change:+.2f} dB')+' / identical premaster / no audition gain',self.small)
            text(48,720,'EQ bypass -> linked compressor -> true-peak limiter -> PCM24 / 24 kHz',self.small)
        else:
            text(48,178,'INSTRUMENT FOCUS / '+p['part'],self.font,'#e1e9ea')
            face=self.native.frame(Fraction(sample*self.case.fps,self.rate),self.case.fps).crop(self.crops[p['device']]) if self.native is not None else self.faces[p['device']]
            require(face.width<=1140*s and face.height<=470*s,'Intentional equipment face cannot fit study region')
            image.paste(face,(48*s,224*s));text(48,706,'Native equipment face / live retained activity',self.small)
        end=min(self.frames,sample+self.rate//self.case.fps)
        for i,p in enumerate(self.participants):
            y=754+i*42;values=self.samples(SignalRef((p['device'],),'out'),sample,end);r=rms(values);peak=float(np.max(np.abs(values))) if len(values) else 0.
            active=sum(1 for n in p['events'] if n[0]<=sample<n[1] or sample<=n[0]<end);text(48,y,p['part'],self.small,'#f0e2bb' if i==focus else '#c0d0d8')
            rect((260,y+4,800,y+24),fill='#21323d');amount=max(0,min(1,(db(r)+60)/60))
            if amount:rect((260,y+4,260+540*amount,y+24),fill='#6caf9e')
            text(825,y,f'{db(peak):5.1f} dBFS / {active} score events',self.small)
        text(48,1022,'Graph and room context follow the complete audio tail.',self.small)
        left=self.samples(SignalRef((self.output,),'left'),max(0,end-2048),end);right=self.samples(SignalRef((self.output,),'right'),max(0,end-2048),end)
        text(1200,178,'OUTPUT / delivered stereo branch',self.font,'#e1e9ea')
        x,y,w,h=1200,230,670,200;rect((x,y,x+w,y+h),outline='#425a66')
        if len(left):
            peak=max(1e-8,float(np.max(np.abs(left))),float(np.max(np.abs(right))))
            for values,color in ((right,'#7491bd'),(left,'#9de1cd')):
                groups=np.array_split(values,min(335,len(values)))
                for j,g in enumerate(groups):
                    px=(x+(j+.5)*w/len(groups))*s;d.line((px,(y+h/2-float(g.max())/peak*h*.45)*s,px,(y+h/2-float(g.min())/peak*h*.45)*s),fill=color,width=s)
            text(x,y+h+12,f'Rolling {len(left)/24:.1f} ms / +/-{peak:.4g} linear',self.small)
        text(1200,520,'PERIODIC HANN / L power spectrum',self.font,'#e1e9ea');x,y,w,h=1200,572,670,210;rect((x,y,x+w,y+h),outline='#425a66')
        if len(left)>=2:
            n=len(left);window=.5-.5*np.cos(2*np.pi*np.arange(n)/n);power=np.abs(np.fft.rfft(left*window))**2/(n*np.sum(window*window));power[1:-1 if n%2==0 else None]*=2
            points=[((x+math.log(f/40)/math.log(12000/40)*w)*s,(y-max(-100,min(0,10*math.log10(max(float(v),1e-20))))/100*h)*s) for f,v in zip(np.fft.rfftfreq(n,1/self.rate),power) if f>=40]
            if len(points)>1:d.line(points,fill='#c0d5e6',width=2*s)
        text(1200,796,'40 Hz',self.small);text(1200+math.log(1000/40)/math.log(12000/40)*670-20,796,'1 kHz',self.small);text(1808,796,'12 kHz',self.small);text(1200,828,'Power / bin, 0 to -100 dB relative to FS squared',self.small)
        for j,(label,values) in enumerate((('L',left),('R',right))):
            y=896+j*42;value=db(rms(values));text(1200,y,label,self.small);rect((1240,y+4,1720,y+23),fill='#21323d');amount=max(0,min(1,(value+60)/60))
            if amount:rect((1240,y+4,1240+480*amount,y+23),fill='#6caf9e' if j==0 else '#7491bd')
            text(1740,y,f'{value:5.1f} dB',self.small)
        corr=None
        if len(left)>1 and np.std(left)>1e-12 and np.std(right)>1e-12:corr=float(np.corrcoef(left,right)[0,1])
        text(1200,986,'Centered correlation: '+('undefined' if corr is None else f'{corr:+.3f}'),self.small)
        text(1480,1022,f'{sample/self.rate:05.2f} s',self.small)
        return image


def visual_config(args):
    class Config(StaticPlateConfig):
        def get_typography_options(self):return ViewTypographyOptions(args.font,24 if args.case_width==3840 else 16)
        def get_plate_rasterizer_options(self):return sharp_options(args.node,args.sharp)
    return Config


def verify_authored(case,root):
    parent=root/('small' if case.id=='comparison' else case.id)
    manifest=json.loads((parent/'recording.json').read_text())
    for relative,expected in manifest['authoredInputs'].items():
        require(file_hash(ROOT/relative)==expected,'Authored gallery inputs changed; use a new recording directory')


def prepare_faces(case,root,args):
    """Compile native visual geometry once; save camera crops for retained replay.

    No audio is executed. Later --render reads only these hashed assets and
    observations, so it cannot accidentally synthesize or recapture a performance.
    """
    from types import SimpleNamespace
    verify_authored(case,root)
    session,scene=session_for(case);plan=session.plan;path=root/case.id;assets=path/'visuals';assets.mkdir(exist_ok=True)
    store=get_injector(configuration(args.ffmpeg)()).inject(ObservationBundleService)
    with store.open(path/'A' if case.id=='comparison' else path/'observations') as reader:
        view=RetainedEquipmentView.from_reader(reader,rate=24000,output_stage='mix')
        require(plan.configuration_id==view.configuration_id,'Native face geometry belongs to another source configuration')
        needed={r for p in plan.layout.placements for r in p.element.signal_refs}
        signals={r:np.asarray(view.signals[r][:min(len(view.signals[r]),24000//case.fps)],dtype=float) for r in needed}
        result=SimpleNamespace(plan=plan,layout=plan.layout,signals=signals,frames=plan.output_frames,render_id=view.render_id)
        board=session.video.boards.create(result,session.song.title,plan.effective_studio,None,plan.effective_studio.skin)
        # Control faces are static; measured live activity is a separate view.
        picture=board.frame(0,case.fps);rows=[]
        for assignment in session.binding.assignments:
            pose=next(p for p in plan.layout.poses if p.key==assignment.device);x,y,w,h=pose.bounds
            crop=(max(0,math.floor(x)-8),max(0,math.floor(y)-8),min(picture.width,math.ceil(x+w)+8),min(picture.height,math.ceil(y+h)+8))
            face=picture.crop(crop);require(face.width<=1140*(case.width//1920) and face.height<=470*(case.width//1920),'Native face does not fit selected gallery layout')
            file=assets/(assignment.device+'-native.png');face.save(file);rows.append(dict(device=assignment.device,path=file.name,sha256=file_hash(file),crop=list(crop),size=list(face.size)))
        write_json(assets/'native-faces.json',dict(configurationId=plan.configuration_id,diagramId=plan.layout.diagram_identity,sourceFragment=reader.fragments['source'].identity,
            observationWindow=[0,24000//case.fps],representation='Native hardware controls; retained initial-interval meter snapshot. Live activity is shown separately.',faces=rows))
    print('PREPARED NATIVE FACES',case.id,flush=True)


class NativeObservationSignal(SignalReader):
    """Bounded SignalReader projection backed by an owned observation reader."""
    ndim=1
    def __init__(self,signal):self.signal=signal
    def __len__(self):return len(self.signal)
    def __getitem__(self,key):
        require(isinstance(key,slice) and key.step is None,'Read retained hardware observations as bounded slices')
        start=max(0,min(key.start or 0,len(self)));stop=max(start,min(len(self) if key.stop is None else key.stop,len(self)))
        return self.signal[start:stop]
    def read_slice(self,start,stop):return self[start:stop]
    def iter_chunks(self):
        for start in range(0,len(self),65536):yield self[start:min(start+65536,len(self))]


def native_board(case,view,participants,path,reader,*,complete=False):
    session,scene=session_for(case);plan=session.plan
    require(plan.configuration_id==view.configuration_id,'Native hardware plan differs from the recorded configuration')
    rows=json.loads((path/'native-faces.json').read_text())
    require(rows['sourceFragment']==reader.fragments['source'].identity,'Native camera schedule belongs to another performance')
    studio=plan.effective_studio;layout=plan.layout
    if complete:
        studio=microphone_projection(studio)
        from submediant.tabletop_layout import build_tabletop
        packing=case.packing_order or None
        layout=build_tabletop(studio,session.layout.skins,cable_policy=session.layout.cable_policy,video=True,packing_order=packing,top_padding=80)
        layout.validate_coverage(plan.display_ids);layout.validate_connections(studio,PerformanceBinding(()))
    refs={r for p in layout.placements for r in p.element.signal_refs}
    signals={r:NativeObservationSignal(view.signals[r]) for r in refs}
    result=SimpleNamespace(plan=plan,layout=layout,signals=signals,frames=plan.output_frames,render_id=view.render_id)
    return session.video.boards.create(result,session.song.title,studio,None,studio.skin),{r['device']:tuple(r['crop']) for r in rows['faces']}


def faces_for(reader,view,participants,path,args,case):
    from PIL import Image
    manifest=json.loads((path/'native-faces.json').read_text())
    require(manifest['configurationId']==view.configuration_id and manifest['sourceFragment']==reader.fragments['source'].identity,'Native faces belong to another performance')
    faces={}
    for p in participants:
        row=next(r for r in manifest['faces'] if r['device']==p['device']);file=path/row['path'];require(file_hash(file)==row['sha256'],'Native equipment face changed')
        with Image.open(file) as image:faces[p['device']]=image.convert('RGB')
    return faces


def routing_plate(reader,view,participants,case,path):
    """Explicit acoustic abstraction with complete underlying endpoint accounting."""
    from PIL import Image,ImageDraw,ImageFont
    s=case.width//1920;image=Image.new('RGB',(case.width,case.height),'white');d=ImageDraw.Draw(image);font=ImageFont.load_default(size=21*s);small=ImageFont.load_default(size=17*s)
    def text(x,y,t,f=font):d.text((x*s,y*s),t,font=f,fill='black')
    def line(a,b,dotted=False):
        if dotted:
            length=math.dist(a,b);n=max(1,int(length/9))
            for j in range(0,n,2):
                t=j/n;u=min(1,(j+1)/n);d.line(tuple(v*s for v in (a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t,a[0]+(b[0]-a[0])*u,a[1]+(b[1]-a[1])*u)),fill='black',width=2*s)
        else:d.line(tuple(v*s for v in (*a,*b)),fill='black',width=2*s)
    text(48,30,'RECORDING PATH / grouped acoustic relationships');text(48,78,'Solid = electrical audio; dotted = acoustic propagation. Shared room is not an electrical bus.',small)
    acoustic=[c for c in view.studio.routing if c.__class__.__name__=='AcousticConnection'];electrical=[c for c in view.studio.routing if c not in acoustic and not c.target.device.startswith('master-')]
    require(len(acoustic)==case.participants**2,'Gallery room must account for every emitter-to-microphone relation')
    d.rectangle((590*s,300*s,960*s,740*s),outline='black',width=2*s)
    for y,t in ((330,'SHARED ACOUSTIC SPACE'),(380,f'{case.participants} emitters / {case.participants} microphones'),(430,f'{len(acoustic)} distinct transfer relations'),(500,'Each path has its own distance,'),(535,'polar response, delay and'),(570,'first-order reflection paths.'),(650,'Paths grouped for readability.')):text(610,y,t,small)
    for i,p in enumerate(participants):
        y=155+i*125;device=p['device'];mic=device+'-mic';amp=device+'-amp';hasamp=any(x.id==amp for x in view.studio.devices)
        d.rounded_rectangle((48*s,y*s,450*s,(y+94)*s),radius=8*s,outline='black',width=2*s);text(68,y+12,p['part']);text(68,y+47,device+(' -> '+amp if hasamp else ':out'),small)
        line((450,y+47),(590,360+i*55),True);line((960,360+i*55),(1080,y+47),True)
        d.rectangle((1080*s,y*s,1395*s,(y+94)*s),outline='black',width=2*s);text(1100,y+12,mic,small);text(1100,y+47,'cardioid / mono capture',small);line((1395,y+47),(1510,y+47))
    d.rectangle((1510*s,145*s,1850*s,(180+len(participants)*125)*s),outline='black',width=2*s);text(1530,165,'STEREO CONSOLE')
    for i,p in enumerate(participants):text(1530,190+i*125,p['device']+' / L + R',small)
    text(1510,270+len(participants)*125,'Output: mix.left / mix.right',small)
    text(48,990,'Every underlying endpoint is retained in routing-paths.json. Diagnostics not used as recording sockets are omitted.',small)
    image.save(path/'routing.png')
    write_json(path/'routing-paths.json',dict(acousticAbstraction='Shared physical space, distinct per-emitter/per-microphone transfers; not a common electrical signal',
        acoustic=[dict(source=[c.source.device,c.source.port],target=[c.target.device,c.target.port],gain=c.gain.as_dsp_float()) for c in acoustic],
        electrical=[dict(source=[c.source.device,c.source.port],target=[c.target.device,c.target.port],gain=c.gain.as_dsp_float()) for c in electrical],capture=reader.snapshot('capture-routing'),sourcePlan=reader.plan.acquisition_id))
    return image


def render(case,root,args):
    from PIL import Image
    verify_authored(case,root)
    path=root/case.id;manifest=json.loads((path/'recording.json').read_text());assets=path/'visuals';assets.mkdir(exist_ok=True)
    injector=get_injector(configuration(args.ffmpeg)());store=injector.inject(ObservationBundleService)
    origin=ASSETS/('small' if case.id=='comparison' else case.id);song=json.loads((origin/'song.json').read_text());binding=json.loads((origin/'binding.json').read_text())
    # Resolved musical events come from the retained snapshot, including strums.
    experimental=case.id=='comparison';audio_rate=24000 if experimental else 48000;selected_audio=path/('performance.wav' if experimental else 'master.wav')
    if experimental:verify_concatenated_pcm(path/'performance.wav',(path/'A.wav',path/'B.wav'))
    parent_path=root/'small' if experimental else path
    with store.open(parent_path/'observations') as parent:
        require(parent.fragments['mix'].audio_hash==file_hash(parent_path/'performance.wav'),'Selected audio differs from retained original mix')
        expected_parent=parent_revisions(parent)
    with ExitStack() as stack:
        branches=('A','B') if case.id=='comparison' else ('',);boards=[];offset=0;segments=[];faces=None
        for branch in branches:
            reader=stack.enter_context(store.open(selected_master_bundle(path,branch or 'master')));require_parent_revisions(reader,expected_parent)
            from correct_observation_master_clocks import corrected_inputs
            _,clock_changes=corrected_inputs(reader);require(not clock_changes,'Master timeline units require explicit --correct-clocks before rendering')
            view=RetainedEquipmentView.from_reader(reader,rate=24000)
            audio=path/(branch+'.wav') if branch else selected_audio
            require(view.wav_sha256==file_hash(audio),'Selected audio differs from the retained observation branch')
            with PlatePcmWave(audio) as wave:frames=wave.info['frames']
            events=reader.snapshot('source-events')['events'];participants=[]
            for a in binding['assignments']:
                timeline=[]
                for event in events:
                    if event['device']!=a['device']:continue
                    e=event['event'];start=e.get('start_frame',e.get('frame',0));timeline.append((start,e.get('end_frame',start+e.get('duration_frames',1))))
                participants.append(dict(part=a['part'],device=a['device'],events=timeline))
            require(len(participants)==case.participants and all(p['events'] for p in participants),'Every musical role needs actual resolved events')
            if faces is None:faces=faces_for(reader,view,participants,assets,args,case)
            caption=('Compressor bypass' if branch=='A' else 'Linked 2:1 / threshold -32 dBFS') if branch else f'{case.participants} musical participants / source activity and stereo output'
            native,crops=native_board(case,view,participants,assets,reader,complete=not experimental)
            compression=MasteringSettings.from_dict(reader.snapshot('master-recipe')['settings']).compressor if branch else None
            board=StudyBoard(case,manifest['title'],view,participants,faces,frames,branch,caption,native,crops,compression) if experimental else FullPerformanceBoard(native,reader,case);boards.append(board);segments.append((offset,offset+frames,board));offset+=frames
        board=boards[0];routing=routing_plate(reader,view,participants,case,assets)
        args.case_width=case.width;inj=get_injector(visual_config(args)());art=inj.inject(StaticPlateArtwork);raster=inj.inject(SvgPlateRasterizer)
        room=art.render(reader,RoomPlate('room','Room / sources and microphone placement','capture-geometry','capture-routing'),FlatPlateOutput(case.width,case.height,case.fps),audio_stage='master')
        (assets/'room.svg').write_text(room.svg);write_json(assets/'room.json',room.metadata);raster.render(assets/'room.svg',assets/'room.png')
        with Image.open(assets/'room.png') as im:room_image=im.convert('RGB')
        performance=math.ceil(offset*case.fps/audio_rate);total=performance+case.fps*10
        output=path/'study-lossless.mp4';temporary=path/'.study-pending.mp4';log=path/'encoder.log'
        command=[args.ffmpeg,'-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{case.width}x{case.height}','-r',str(case.fps),'-i','pipe:0','-i',str(selected_audio),'-map','0:v:0','-map','1:a:0','-c:v','libx264','-threads','2','-preset','veryfast','-crf','20','-pix_fmt','yuv420p','-c:a','alac','-movflags','+faststart',str(temporary)]
        proof_samples={0,max(0,performance//3),max(0,performance*2//3),performance-1,performance,performance+case.fps*5,total-1}
        with log.open('wb') as errors:
            proc=subprocess.Popen(command,stdin=subprocess.PIPE,stderr=errors)
            try:
                for i in range(total):
                    if i<performance:
                        t=i*audio_rate//case.fps;start,stop,active=next((a,b,v) for a,b,v in segments if a<=t<b);image=active.frame_at(t-start)
                    else:image=routing if i<performance+case.fps*5 else room_image
                    if i in proof_samples:image.save(assets/f'proof-{i:05d}.png')
                    proc.stdin.write(image.tobytes())
                proc.stdin.close();require(proc.wait(timeout=600)==0,'Encoder failed: '+log.read_text())
            finally:
                if proc.poll() is None:proc.kill();proc.wait()
        cuts=tuple((n,assets/f'proof-{n:05d}.png') for n in (performance,performance+case.fps*5,total-1))
        verification=verify_movie(args.ffmpeg,temporary,selected_audio,total,path,cuts)
        os.replace(temporary,output)
        playback=path/'study-playback.mp4';invoke(args.ffmpeg,['-y','-i',output,'-map','0:v:0','-map','0:a:0','-c:v','copy','-c:a','aac','-profile:a','aac_low','-b:a','192k','-movflags','+faststart',playback])
        playback_check=verify_playback(args.ffmpeg,playback,selected_audio,path,output)
        write_json(path/'study.json',dict(verification=verification,playbackVerification=playback_check,status='passed',purpose=case.purpose,participants=case.participants,size=[case.width,case.height],fps=case.fps,audioFrames=offset,audioRate=audio_rate,videoFrames=total,
                   tailPreserved=True,outroSeconds=10,losslessPcmVerified=True,releaseCoverageQualified=False,zeroAudioExecutionsDuringVisualization=True,
                   sourceAudio=selected_audio.name,recording='recording.json',observationBundles=[selected_master_bundle(path,p).name for p in ('A','B')] if case.id=='comparison' else [selected_master_bundle(path).name],sourceAudioSha256=file_hash(selected_audio),losslessSha256=file_hash(output),playbackSha256=file_hash(playback),
                   branchTimeline=[dict(presentationStart=a,presentationStop=b,sourceStart=0,branch=v.branch or 'mix') for a,b,v in segments],exposure=boards[0].last_metadata,
                   output='study-playback.mp4',lossless='study-lossless.mp4',proofFrames=sorted(proof_samples)))
        print('RENDERED',case.id,case.width,case.height,total,'frames',flush=True)


def gallery_index(root):
    rows=[]
    cedar=ROOT/'build/cedar-jazz-study/cedar-changes-playback.mp4'
    compact=root/'instrument/study.json'
    if compact.exists():rows.append(dict(id='instrument',purpose='Single instrument experiment',participants=1,video='instrument/study-playback.mp4',size=[854,480],alternate1080=os.path.relpath(cedar,root)))
    elif cedar.exists():rows.append(dict(id='instrument',purpose='Single instrument experiment',participants=1,video=os.path.relpath(cedar,root),size=[1920,1080]))
    for case in CASES:
        path=root/case.id/'study.json'
        if path.exists():
            info=json.loads(path.read_text());rows.append(dict(id=case.id,purpose=case.purpose,participants=case.participants,video=case.id+'/study-playback.mp4',size=info['size']))
    write_json(root/'gallery.json',dict(title='Submediant / production purpose visualization gallery',qualification='Purpose-specific study previews, not full release presentations',examples=rows))
    cards=''.join(f'<article><h2>{html.escape(r["purpose"])}</h2><p>{r["participants"]} musical participants / {r["size"][0]}×{r["size"][1]}</p><video controls preload="metadata" src="{html.escape(r["video"],quote=True)}"></video></article>' for r in rows)
    (root/'index.html').write_text('<!doctype html><meta charset="utf-8"><title>Submediant purpose gallery</title><style>body{background:#10171d;color:#eee;font:18px system-ui;margin:32px}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(550px,1fr));gap:28px}video{width:100%}article{background:#1b2932;padding:20px;border-radius:12px}h2{font-size:24px}</style><h1>Submediant / production purposes</h1><p>Full native equipment boards for performances; focused diagnostics for experiments. Each preserves its full tail, followed by routing and room context.</p><main>'+cards+'</main>')


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,default=ROOT/'build/purpose-gallery');parser.add_argument('--case',choices=[c.id for c in CASES]);parser.add_argument('--record',action='store_true');parser.add_argument('--render',action='store_true');parser.add_argument('--faces',action='store_true');parser.add_argument('--verify',action='store_true');parser.add_argument('--master',action='store_true');parser.add_argument('--correct-clocks',action='store_true')
    parser.add_argument('--ffmpeg',default=str(ROOT/'build/recording-tools/ffmpeg'));parser.add_argument('--node',default=shutil.which('node'));parser.add_argument('--sharp',type=Path,default=Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/sharp');parser.add_argument('--font',default='/System/Library/Fonts/Menlo.ttc');args=parser.parse_args();args.output.mkdir(parents=True,exist_ok=True)
    selected=[c for c in CASES if args.case is None or c.id==args.case]
    if args.record:
        for case in selected:record(case,args.output,args.ffmpeg)
    if args.master:
        for case in selected:
            if case.id!='comparison':master_performance(case,args.output,args.ffmpeg)
    if args.correct_clocks:
        from submediant.performance_spool import SpoolingExecutor
        from submediant.mastering_dsp import MasteringEngine
        with patch.object(SpoolingExecutor,'render',side_effect=AssertionError('Clock correction executed sources')),patch.object(MasteringEngine,'render',side_effect=AssertionError('Clock correction remastered audio')):
            for case in selected:correct_clocks(case,args.output,args.ffmpeg)
    if args.faces:
        for case in selected:prepare_faces(case,args.output,args)
    if args.render:
        # Native visual geometry is preflighted against the recorded configuration;
        # actual source execution and mastering remain prohibited.
        from submediant.performance_spool import SpoolingExecutor
        from submediant.mastering_dsp import MasteringEngine
        from submediant.equipment_dsp import EquipmentFactories
        from submediant.room_capture import RoomCaptureCompiler
        with ExitStack() as traps:
            for owner,name in ((SpoolingExecutor,'render'),(MasteringEngine,'render')):traps.enter_context(patch.object(owner,name,side_effect=AssertionError('Visualization attempted audio execution')))
            for case in selected:render(case,args.output,args)
    if args.verify:
        for case in selected:
            path=args.output/case.id;report=json.loads((path/'study.json').read_text());require(file_hash(path/'study-lossless.mp4')==report['losslessSha256'] and file_hash(path/'study-playback.mp4')==report['playbackSha256'],'Published gallery movie changed');performance=report['videoFrames']-case.fps*10
            report['verification']=verify_movie(args.ffmpeg,path/'study-lossless.mp4',path/report['sourceAudio'],report['videoFrames'],path,tuple((n,path/'visuals'/f'proof-{n:05d}.png') for n in (performance,performance+case.fps*5,report['videoFrames']-1)))
            report['playbackVerification']=verify_playback(args.ffmpeg,path/'study-playback.mp4',path/report['sourceAudio'],path,path/'study-lossless.mp4')
            if case.id=='comparison':verify_concatenated_pcm(path/'performance.wav',(path/'A.wav',path/'B.wav'))
            write_json(path/'study.json',report);print('VERIFIED',case.id,flush=True)
    gallery_index(args.output)


if __name__=='__main__':main()
