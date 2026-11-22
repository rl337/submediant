"""Per-hit procedural preparation ownership and bounded acoustic playback."""
from __future__ import annotations
from dataclasses import dataclass
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from .percussion_profiles import AcousticProfile
    from .percussion_legacy import CymbalVoiceSpan
from hashlib import sha256
from pathlib import Path
import tempfile
import shutil
import numpy as np
from .audio_component import AudioComponent,DeviceAudio
from .component_model import require,RATE
from .percussion_preparation import AcousticPreparation,PreparationOptions
from .percussion_events import DrumStrike,CymbalStrike,DrumArticulation


@dataclass(frozen=True)
class PreparedHit:
    directory: Path
    frames: int
    def read(self,part,start,stop):
        require(0<=start<=stop<=self.frames,'Invalid prepared excitation interval')
        with (self.directory/(part+'.f64')).open('rb') as source:
            source.seek(start*8);payload=source.read((stop-start)*8)
        require(len(payload)==(stop-start)*8,'Truncated prepared excitation')
        return np.frombuffer(payload,dtype='<f8')


class PreparationStore:
    def __init__(self,compiler):
        self.compiler=compiler;self.temp=tempfile.TemporaryDirectory(prefix='submediant-excitation-',dir=compiler.options.directory)
        self.directory=Path(self.temp.name);self.hits={};self.closed=False;self.serial=0
    def prepare(self,key,profile,seed,velocity,controls,ghost):
        require(not self.closed,'Preparation store is closed')
        if key in self.hits: return self.hits[key]
        pieces=self.compiler.render(profile,seed,velocity,pitch=controls.pitch.as_dsp_float(),brightness=controls.brightness.as_dsp_float(),ghost=ghost)
        # The full natural unchoked excitation sets calibration. Chokes are
        # applied only while reading playback blocks, never to normalization.
        damping=controls.damping.as_dsp_float()
        if damping: pieces.scale(np.exp(-np.arange(profile.frames)/RATE*damping))
        for part in ('contact','wash','wires'): getattr(pieces,part)[:]*=controls.noise_gain.as_dsp_float()
        pieces.wires[:]*=controls.wire_gain.as_dsp_float()
        folder=self.directory/str(self.serial);self.serial+=1;folder.mkdir()
        for part in ('contact','resonance','wash','wires'):
            values=getattr(pieces,part);require(len(values)==profile.frames and np.isfinite(values).all(),'Invalid acoustic preparation')
            with (folder/(part+'.f64')).open('wb') as output:
                payload=memoryview(values.astype('<f8',copy=False)).cast('B');position=0
                while position<len(payload):
                    count=output.write(payload[position:]);require(type(count) is int and count>0,'Short excitation write');position+=count
        hit=PreparedHit(folder,profile.frames);self.hits[key]=hit
        return hit
    def discard(self,key):
        hit=self.hits.pop(key,None)
        if hit is not None: shutil.rmtree(hit.directory)
    def close(self):
        if self.closed: return
        self.closed=True;self.hits.clear();self.temp.cleanup()


@dataclass(frozen=True)
class AcousticHitPlan:
    event: DrumStrike
    profile: AcousticProfile
    span: CymbalVoiceSpan|None


class AcousticExcitation(AudioComponent):
    def __init__(self,piece,seed,compiler): self.piece,self.seed,self.compiler=piece,seed,compiler
    def validate_blocks(self):
        super().validate_blocks();self.compiler.validate(self.piece.profile)
    def block_state(self,events,frames):
        strikes=[e.id for e in events if isinstance(e,DrumStrike) and e.piece==self.piece.id]
        require(len(set(strikes))==len(strikes),'Duplicate acoustic strike identity')
        # audio_blocks supplies one fixed complete event sequence for this state.
        # Resolve against full control context, but preserve matching hit order.
        from .percussion_models import CymbalDefinition,selected_profile,cymbal_voice_span
        p=self.piece;planned=[]
        for event in events:
            if not isinstance(event,DrumStrike) or event.piece!=p.id:continue
            natural=selected_profile(p,event,events) if isinstance(p,CymbalDefinition) else p.profile
            span=cymbal_voice_span(p,event,events) if isinstance(p,CymbalDefinition) else None
            planned.append(AcousticHitPlan(event,natural,span))
        return {'preparation':PreparationStore(self.compiler),'hits':tuple(planned)}
    def release_block_state(self,state):
        state['preparation'].close();state.clear()
    def process(self,events,inputs,frames):
        from .audio_component import BlockOptions
        outputs={p:np.zeros(frames) for p in self.parts}
        start=0
        for block in self.audio_blocks(events,{},frames,BlockOptions()):
            count=len(next(iter(block.outputs.values())))
            for p in outputs: outputs[p][start:start+count]=block.outputs[p]
            start+=count
        return DeviceAudio(outputs,{})
    @property
    def parts(self):
        from .percussion_models import part_names
        return part_names(self.piece)
    def process_block(self,events,inputs,block,state):
        p=self.piece;outputs={part:np.zeros(block.frames) for part in self.parts}
        for planned in state['hits']:
            event,natural,span=planned.event,planned.profile,planned.span
            length=span.frames if span is not None else natural.frames
            left=max(block.start,event.frame);right=min(block.end,event.frame+length)
            if right<=left or event.velocity==0 or p.level.as_dsp_float()==0: continue
            key=(event.id,natural.id,event.velocity,event.articulation)
            seed=int.from_bytes(sha256(f'{self.seed}:{p.id}:{event.id}'.encode()).digest()[:8],'little')
            hit=state['preparation'].prepare(key,natural,seed,event.velocity,p.controls,event.articulation is DrumArticulation.GHOST)
            offsets=np.arange(left-event.frame,right-event.frame)
            envelope=np.ones(len(offsets))
            if span is not None and span.choke_frame is not None:
                age=offsets-(span.choke_frame-event.frame)
                mask=age>=0;release=min(p.choke_frames,max(0,natural.frames-(span.choke_frame-event.frame)))
                envelope[mask]=.5*(1+np.cos(np.clip(age[mask],0,max(0,release-1))*np.pi/max(1,release-1)))
                envelope[age>=release]=0
            zone=next((v for v in p.zones if v.zone is event.zone),None) if isinstance(event,CymbalStrike) else None
            for part in outputs:
                values=hit.read(part,left-event.frame,right-event.frame)
                voicing=getattr(zone,part,1) if zone is not None else 1
                outputs[part][left-block.start:right-block.start]+=values*envelope*voicing*p.level.as_dsp_float()
            if block.end>=event.frame+length: state['preparation'].discard(key)
        return DeviceAudio(outputs,{})


class SnareContactSum(AudioComponent):
    def process(self,events,inputs,frames): return DeviceAudio({'out':inputs['head']+inputs['excitation'],'noise':inputs['excitation']},{})
    def process_block(self,events,inputs,block,state):
        head=inputs['head'].current();noise=inputs['excitation'].current()
        return DeviceAudio({'out':head+noise,'noise':noise},{})


class AcousticVoiceFactory:
    implementation_id='submediant-calibrated-voice-v1'
    def __init__(self,preparation: AcousticPreparation): self.preparation=preparation
    def create(self,piece,seed,component):
        from .equipment_dsp import CompositeAudioComponent,SumAudio
        from .percussion_models import SnareDefinition,part_names
        children={'excitation':AcousticExcitation(piece,seed,self.preparation)}
        if isinstance(piece,SnareDefinition): children.update(head=SumAudio(),wires=SnareContactSum())
        else: children.update({part:SumAudio() for part in (*part_names(piece),'sum')})
        return CompositeAudioComponent(component,children)
