"""Composition root for musical studios made from configured equipment."""
from dataclasses import replace
from pathlib import Path
import tempfile

from pyiv import Config,get_injector
from pyiv.errors import CreationError

from .component_model import require
from .performance_model import MusicalSong,PerformanceBinding
from .equipment_model import EquipmentStudioDefinition
from .equipment_dsp import (GuitarStringFactory,GuitarFactory,DrumKitFactory,AmplifierFactory,CabinetFactory,RoomFactory,MixerFactory,EquipmentFactories)
from .performance_layout import PerformanceLayout
from .performance_execution import PerformanceRenderer,PerformancePlanner,compile_performance
from .performance_video import PerformanceVideo,PerformanceBoardFactory
from .studio_video import VideoEncoder,VideoOptions
from .output_paths import check_output_paths
from .equipment_skin_config import EquipmentSkinConfig
from .tabletop_board import TabletopBoardFactory
from .performance_spool import SpoolingExecutor
from .signal_spool import SpoolOptions
from .audio_component import BlockOptions
from .parameter_bindings import ParameterResolver
from .percussion_factory import PercussionKitFactory
from .percussion_config import PercussionConfig


class EquipmentSession:
    def __init__(self,song: MusicalSong,studio: EquipmentStudioDefinition,binding: PerformanceBinding,
                 planner: PerformancePlanner,renderer: PerformanceRenderer,video: PerformanceVideo,layout: PerformanceLayout):
        self.layout=layout
        self.song,self.studio,self.binding,self.plan,self.renderer,self.video=song,studio,binding,planner.plan,renderer,video

    def render(self,*,expected=None):
        return self.renderer.render(self.song,self.studio,self.binding,self.plan,expected=expected)

    def render_audio(self,*,expected=None): return self.render(expected=expected).wav

    def export(self,audio,video=None,*,options=None,inputs=(),expected=None):
        options=options or VideoOptions()
        require(isinstance(options,VideoOptions),'Expected typed video options')
        options=replace(options,sequence_path=options.sequence_path or self.song.source_path)
        if options.cover is None and options.sequence_path is not None:
            adjacent=options.sequence_path.with_name('cover.png')
            if adjacent.is_file(): options=replace(options,cover=adjacent)
        options=replace(options,skin=options.skin or self.studio.skin)
        require(options.config_path is None,'Equipment panels are declared by the equipment model, not --video-config')
        check_output_paths([self.studio.source_path,self.binding.source_path,self.song.source_path,options.sequence_path,options.cover,*inputs],
                           [audio]+([video] if video is not None else []))
        if video is not None: self.video.encoder.preflight()
        plan=compile_performance(self.song,self.studio,self.binding,self.layout,default_skin=options.skin,video=True,parameters=self.renderer.parameters) if video is not None else self.plan
        result=self.renderer.render(self.song,self.studio,self.binding,plan,expected=expected,spool=True)
        try:
            if video is not None:
                self.video.render(result,audio,video,title=options.title or self.song.title,studio=plan.effective_studio,options=options)
            else:
                audio=Path(audio);audio.parent.mkdir(parents=True,exist_ok=True)
                with tempfile.TemporaryDirectory(prefix='.submediant-',dir=audio.parent) as directory:
                    staged=Path(directory)/'master.wav';result.copy_wav(staged);staged.replace(audio)
        except BaseException:
            result.close()
            raise
        return result


class EquipmentStudioConfig(EquipmentSkinConfig,PercussionConfig):
    def __init__(self,song: MusicalSong,studio: EquipmentStudioDefinition,binding: PerformanceBinding):
        self.song,self.studio,self.binding=song,studio,binding
        super().__init__()

    def get_guitar_factory_class(self): return GuitarFactory
    def get_guitar_string_factory_class(self): return GuitarStringFactory
    def get_percussion_factory_class(self): return PercussionKitFactory
    def get_drum_kit_factory_class(self): return DrumKitFactory
    def get_amp_factory_class(self): return AmplifierFactory
    def get_cabinet_factory_class(self): return CabinetFactory
    def get_room_factory_class(self): return RoomFactory
    def get_mixer_factory_class(self): return MixerFactory
    def get_layout_class(self): return PerformanceLayout
    def get_renderer_class(self): return PerformanceRenderer
    def get_spooling_executor_class(self): return SpoolingExecutor
    def get_parameter_resolver_class(self): return ParameterResolver
    def get_spool_options(self): return SpoolOptions()
    def get_block_options(self): return BlockOptions()
    def get_video_class(self): return PerformanceVideo
    def get_board_factory_class(self): return PerformanceBoardFactory
    def get_tabletop_board_factory_class(self): return TabletopBoardFactory
    def get_video_encoder_class(self): return VideoEncoder
    def get_session_class(self): return EquipmentSession

    def configure(self):
        super().configure()
        self.register_instance(SpoolOptions,self.get_spool_options())
        self.register_instance(BlockOptions,self.get_block_options())
        self.register_instance(MusicalSong,self.song)
        self.register_instance(EquipmentStudioDefinition,self.studio)
        self.register_instance(PerformanceBinding,self.binding)
        for contract,implementation in ((ParameterResolver,self.get_parameter_resolver_class()),(GuitarStringFactory,self.get_guitar_string_factory_class()),(GuitarFactory,self.get_guitar_factory_class()),(DrumKitFactory,self.get_drum_kit_factory_class()),
            (AmplifierFactory,self.get_amp_factory_class()),(CabinetFactory,self.get_cabinet_factory_class()),(RoomFactory,self.get_room_factory_class()),
            (MixerFactory,self.get_mixer_factory_class()),(SpoolingExecutor,self.get_spooling_executor_class()),(PerformanceLayout,self.get_layout_class()),(PerformanceRenderer,self.get_renderer_class()),
            (TabletopBoardFactory,self.get_tabletop_board_factory_class()),(PerformancePlanner,PerformancePlanner),(EquipmentFactories,EquipmentFactories),(PerformanceVideo,self.get_video_class()),(PerformanceBoardFactory,self.get_board_factory_class()),
            (VideoEncoder,self.get_video_encoder_class()),(EquipmentSession,self.get_session_class())):
            self.register(contract,implementation,singleton=True)


class EquipmentStudio:
    def __init__(self,definition: EquipmentStudioDefinition,config_type: type[EquipmentStudioConfig]=EquipmentStudioConfig):
        require(isinstance(definition,EquipmentStudioDefinition),'Expected typed equipment studio')
        require(isinstance(config_type,type) and issubclass(config_type,EquipmentStudioConfig),'Expected equipment Config class')
        self.definition,self.config_type=definition,config_type

    def session(self,song: MusicalSong,binding: PerformanceBinding):
        config=self.config_type(song,self.definition,binding);injector=get_injector(config)
        try:
            return injector.inject(EquipmentSession)
        except CreationError as exc:
            cause=exc
            while cause.__cause__ is not None: cause=cause.__cause__
            if isinstance(cause,ValueError): raise ValueError(str(cause)) from exc
            raise
