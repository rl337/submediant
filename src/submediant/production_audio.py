"""Bounded durable capture and named-bus mix execution using existing strip DSP."""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import platform
import sys
import numpy as np
from .component_model import RATE, identity, canonical, require, SignalRef
from .production_model import CaptureTrack, MixRevision
from .audio_component import AudioBlock, SampleHistory, BlockOptions
from .equipment_dsp import MixerChannelAudio
from .equipment_model import EquipmentStudioDefinition
from .equipment_studio import EquipmentStudio
from .performance_model import MusicalSong, PerformanceBinding
from .microphone_model import MicrophoneDefinition
from .room_capture_model import RoomMicrophoneDefinition


def file_hash(path):
    h=sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()


def runtime_identity():
    """Pin package source/data bytes and numerical runtime; editable installs included."""
    root=Path(__file__).parent
    files=tuple((str(p.relative_to(root)),file_hash(p)) for p in sorted(root.rglob('*'))
        if p.is_file() and '__pycache__' not in p.parts and p.suffix not in ('.pyc','.pyo'))
    import scipy
    return identity((files,platform.python_implementation(),platform.python_version(),np.__version__,scipy.__version__,sys.byteorder))


@dataclass(frozen=True)
class CapturePreparation:
    session: object
    capture_id: str
    tracks: tuple[CaptureTrack,...]
    resolved_studio: object
    timing: object


class ProductionCapture:
    implementation_id='submediant.durable-microphone-capture-v1'
    def get_studio_config(self):
        from .equipment_studio import EquipmentStudioConfig
        return EquipmentStudioConfig
    def prepare(self,song_path,studio_path,binding_path):
        studio=EquipmentStudioDefinition.load(studio_path)
        # This profile accepts self-contained equipment JSON, not imported media,
        # alternate asset-bearing engines or descriptors with undeclared dependencies.
        from .recording_model import RecordingStudioDefinition
        supported={'simple-electric-guitar','cedar-electric-guitar','solid-wood-bass','rock-drum-kit',
            'guitar-amp','bass-amp','microphone','room-microphone','stereo-mixer'}
        require(isinstance(studio,RecordingStudioDefinition) and all(d.KIND in supported for d in studio.devices),
            'Production snapshot supports the self-contained rock recording profile only')
        session=EquipmentStudio(studio,self.get_studio_config()).session(MusicalSong.load(song_path),PerformanceBinding.load(binding_path))
        tracks=tuple(CaptureTrack(d.definition.id,d.definition.id,'out',d.output_frames,
            d.output_frames-session.song.duration_frames) for d in session.plan.devices
            if isinstance(d.definition,(MicrophoneDefinition,RoomMicrophoneDefinition)))
        implementations=session.renderer.factories.implementation_ids(tuple(d.definition for d in session.plan.devices))
        capture_id=identity((self.implementation_id,session.plan.configuration_id,canonical(session.plan.effective_studio),
            implementations,session.renderer.implementation_id,session.renderer.parameters.implementation_id))
        return CapturePreparation(session,capture_id,tracks,canonical(session.plan.effective_studio),
            dict(format='submediant.capture-timing',version=1,convention='Stored frame zero; preserve common algorithmic latency',
                tracks=[dict(id=t.id,algorithmicLatencyFrames=next(d.definition.processing_latency_frames for d in session.plan.devices if d.definition.id==t.id),
                    modelVersion=next(d.definition.model_version for d in session.plan.devices if d.definition.id==t.id)) for t in tracks]))
    def render(self,prepared,directory):
        """Copy exact float64 observations before their owning session closes."""
        result_paths={}
        with prepared.session.export(directory/'capture-check.wav') as result:
            for track in prepared.tracks:
                path=directory/(track.id+'.npy')
                samples=np.lib.format.open_memmap(path,mode='w+',dtype='<f8',shape=(track.frames,))
                source=result.signals[SignalRef((track.source_device,),track.source_port)]
                require(len(source)==track.frames,'Capture extent changed')
                for start in range(0,track.frames,4096):samples[start:start+4096]=source[start:start+4096]
                samples.flush();del samples;result_paths[track.id]=path
            render_id=result.render_id
        (directory/'capture-check.wav').unlink()
        return result_paths,render_id


def open_audio(path,frames,channels,*,mono=False):
    samples=np.load(path,mmap_mode='r',allow_pickle=False)
    require(isinstance(samples,np.memmap) and samples.dtype==np.dtype('<f8') and samples.shape==((frames,) if mono else (frames,channels)),
        'Invalid retained float audio shape/dtype')
    return samples


class ProductionStripFactory:
    implementation_id='submediant.retained-existing-mono-strip-v1'
    def create(self,settings):return MixerChannelAudio(settings)


class ProductionMixer:
    implementation_id='submediant.named-float-bus-v1'
    def __init__(self,strips: ProductionStripFactory,blocks: BlockOptions):self.strips,self.blocks=strips,blocks
    def render(self,mix: MixRevision,inputs,path):
        frames=max(a.frames for a,_ in inputs.values())+max(s.settings.tail_frames for s in mix.strips)
        require(frames<=RATE*244,'Mix allocation limit exceeded')
        out=np.lib.format.open_memmap(path,mode='w+',dtype='<f8',shape=(frames,len(mix.layout.channels)))
        out[:]=0
        for strip in mix.strips:
            artifact,source_path=inputs[strip.capture]
            source=open_audio(source_path,artifact.frames,1,mono=True)
            processor=self.strips.create(strip.settings);processor.validate_blocks()
            history=SampleHistory(source,max((h.frames for h in processor.input_history()),default=0))
            state=processor.block_state((),frames)
            try:
                for start in range(0,frames,self.blocks.frames):
                    block=AudioBlock(start,min(self.blocks.frames,frames-start),frames)
                    mono=processor.process_block((),{'in':history.open_block(block)},block,state).outputs['out']
                    require(np.isfinite(mono).all(),'Nonfinite strip output')
                    for channel,gain in enumerate(strip.sends):out[start:block.end,channel]+=mono*gain
            finally:history.close();processor.release_block_state(state)
            del source
        for start in range(0,frames,self.blocks.frames):
            end=min(frames,start+self.blocks.frames)
            out[start:end]=out[start:end]*mix.gain*np.asarray(mix.levels)
            require(np.isfinite(out[start:end]).all(),'Nonfinite bus output')
        out.flush();del out
        return frames
