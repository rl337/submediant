"""Composition root for musical studios made from configured equipment."""
from .cedar_native import PhysicalCedarFactory,CedarExecutionOptions
from .equipment_dsp import CedarFactory
from .guitar_candidate import GuitarPhysicsCompiler,GuitarCandidateOptions
from .string_handling import StringHandlingRenderer
from .sympathetic_resonance import SympatheticResonance,ResonanceOptions
from dataclasses import replace
from pathlib import Path
import tempfile

from pyiv import Config,get_injector
from pyiv.errors import CreationError

from .component_model import require
from .performance_model import MusicalSong,PerformanceBinding
from .piano_equipment import PianoFactory
from .instrument_playback import CandidatePlaybackOptions
from .equipment_model import EquipmentStudioDefinition
from .xylophone_dsp import XylophoneFactory,XylophoneKernelProvider,XylophonePreparationOptions
from .marimba_dsp import MarimbaFactory,MarimbaKernelProvider,MarimbaPreparationOptions,MarimbaResponseRenderer
from .ukulele_dsp import UkuleleFactory,UkuleleStringCompiler,UkuleleBodyFactory,UkuleleOptions
from .studio_instruments import RecipeRenderer
from .combination_splitter import CombinationSplitterFactory
from .pedal_dsp import PedalFactory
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
from .equipment_dsp import MicrophoneFactory,StereoMixerFactory,RoomMicrophoneFactory,BandlimitedMicrophoneFactory,BandlimitedRoomMicrophoneFactory,BandedRoomMicrophoneFactory
from .parameter_bindings import ParameterResolver
from .percussion_factory import PercussionKitFactory
from .percussion_config import PercussionConfig
from .bowed_dsp import BowedInstrumentFactory,HarmonicSourceFactory,ContactNoiseFactory,BowedBodyFactory
from .phrase_directions import PerformanceMode,PerformanceOptions
from .family_expression import AttackPerformer,ExpressionEvaluator,FamilyExpressionOptions
from .bowed_performance import PerformanceInterpreter,BowedPerformer,BowedInterpretationOptions


class EquipmentSession:
    """A planned musical song bound to equipment and injected services.

    Returned by EquipmentStudio.session, not re-exported at the package root.
    ``render`` computes an in-memory PerformanceResult with PCM and observations;
    ``export`` uses disk-backed storage to write WAV and optional MP4. Both are
    synchronous. Prefer a context manager around returned results so temporary
    storage is released after access."""
    def __init__(self,song: MusicalSong,studio: EquipmentStudioDefinition,binding: PerformanceBinding,
                 planner: PerformancePlanner,renderer: PerformanceRenderer,video: PerformanceVideo,layout: PerformanceLayout,interpreter: PerformanceInterpreter):
        self.layout=layout;self.interpreter=interpreter
        self.song,self.studio,self.binding,self.plan,self.renderer,self.video=song,studio,binding,planner.plan,renderer,video

    def render(self,*,expected=None):
        """Synthesize an in-memory PerformanceResult with PCM and observations.

        ``expected`` optionally supplies ``(render_id, wav_sha256)``; both must
        match. The read-only ``pcm`` array has dtype ``<i2`` at 24 kHz, shaped
        ``(frames,)`` for mono or ``(frames, 2)`` for recording-studio L/R. Output
        includes tails, so use result.frames rather than the score duration.
        Large observation sets raise ValueError; use export for disk-backed
        output. A returned result supports the context-manager protocol.
        """
        return self.renderer.render(self.song,self.studio,self.binding,self.plan,expected=expected)

    def render_audio(self,*,expected=None):
        """Return complete WAV bytes through the same batch path as render().

        This convenience method retains no observations for the caller. Its
        return value is a WAV container, not a bare PCM array or byte stream.
        """
        return self.render(expected=expected).wav

    def export(self,audio,video=None,*,options=None,inputs=(),expected=None):
        """Stage and publish WAV and optional MP4, returning an open spooled result.

        Args:
            audio: Destination WAV path; parent directories are created.
            video: Optional MP4 path; requires Pillow and FFmpeg.
            options: Optional VideoOptions from submediant.studio_video.
            inputs: Additional paths protected against output aliases.
            expected: Optional ``(render_id, wav_sha256)`` verification pair.

        Returns:
            SpooledPerformanceResult: Disk-backed observations and temporary
            WAV access. Use a context manager or close() even for audio-only
            export. Its pcm is a PCMReader, not an ndarray. Published output
            files remain after the result closes.

        Failures before publication preserve existing destinations and clean
        staging storage. Each file replacement is atomic, not a two-file
        transaction. Equipment layout comes from the model, not video-config.
        """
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
        plan=compile_performance(self.song,self.studio,self.binding,self.layout,default_skin=options.skin,video=True,parameters=self.renderer.parameters,interpreter=self.interpreter) if video is not None else self.plan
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


from .tabletop_cable_lengths import CablePolicy


class EquipmentStudioConfig(EquipmentSkinConfig,PercussionConfig):
    """Compose composition root for musical studios made from configured equipment.

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Owning replacement hooks:
        * ``get_performance_options()``.
        * ``get_family_expression_options()``.
        * ``get_expression_evaluator_class()``.
        * ``get_attack_performer_class()``.
        * ``get_bowed_interpretation_options()``.
        * ``get_bowed_factory_class()``.
        * ``get_bowed_harmonic_factory_class()``.
        * ``get_bowed_contact_factory_class()``.
        * ``get_bowed_body_factory_class()``.
        * ``get_bowed_performer_class()``.
        * ``get_performance_interpreter_class()``.
        * ``get_guitar_factory_class()``.
        * ``get_guitar_string_factory_class()``.
        * ``get_percussion_factory_class()``.
        * ``get_drum_kit_factory_class()``.
        * ``get_xylophone_factory_class()``.
        * ``get_xylophone_kernel_provider_class()``.
        * ``get_xylophone_recipe_renderer_class()``.
        * ``get_xylophone_preparation_options()``.
        * ``get_marimba_factory_class()``.
        * ``get_marimba_kernel_provider_class()``.
        * ``get_marimba_response_renderer_class()``.
        * ``get_marimba_preparation_options()``.
        * ``get_cedar_execution_options()``.
        * ``get_cedar_factory_class()``.
        * ``get_cedar_compiler_class()``.
        * ``get_cedar_handling_class()``.
        * ``get_cedar_resonance_class()``.
        * ``get_cedar_options()``.
        * ``get_cedar_resonance_options()``.
        * ``get_ukulele_factory_class()``.
        * ``get_ukulele_string_compiler_class()``.
        * ``get_ukulele_body_factory_class()``.
        * ``get_ukulele_options()``.
        * ``get_combination_splitter_factory_class()``.
        * ``get_pedal_factory_class()``.
        * ``get_amp_factory_class()``.
        * ``get_cabinet_factory_class()``.
        * ``get_room_factory_class()``.
        * ``get_mixer_factory_class()``.
        * ``get_microphone_factory_class()``.
        * ``get_room_microphone_factory_class()``.
        * ``get_bandlimited_microphone_factory_class()``.
        * ``get_bandlimited_room_microphone_factory_class()``.
        * ``get_banded_room_microphone_factory_class()``.
        * ``get_piano_factory_class()``.
        * ``get_piano_playback_options()``.
        * ``get_stereo_mixer_factory_class()``.
        * ``get_layout_class()``.
        * ``get_cable_policy()``.
        * ``get_renderer_class()``.
        * ``get_spooling_executor_class()``.
        * ``get_parameter_resolver_class()``.
        * ``get_spool_options()``.
        * ``get_block_options()``.
        * ``get_video_class()``.
        * ``get_board_factory_class()``.
        * ``get_tabletop_board_factory_class()``.
        * ``get_video_encoder_class()``.
        * ``get_session_class()``.

    See the generated declaration inventory for defaults; inherited hooks remain available."""
    def __init__(self,song: MusicalSong,studio: EquipmentStudioDefinition,binding: PerformanceBinding):
        self.song,self.studio,self.binding=song,studio,binding
        self._bowed_options_override=None
        super().__init__()

    def set_performance_mode(self,mode: PerformanceMode):
        require(isinstance(mode,PerformanceMode),'Expected typed performance mode')
        self._bowed_options_override=replace(self._bowed_options_override or self.get_bowed_interpretation_options(),performance_mode=mode)
        # Config configures eagerly; replace its typed binding before injection.
        self.register_instance(BowedInterpretationOptions,self._bowed_options_override)
        self.register_instance(PerformanceOptions,PerformanceOptions(mode))

    def get_performance_options(self):return PerformanceOptions(self._bowed_options_override.performance_mode or PerformanceMode.NORMAL)
    def get_family_expression_options(self):return FamilyExpressionOptions()
    def get_expression_evaluator_class(self):return ExpressionEvaluator
    def get_attack_performer_class(self):return AttackPerformer
    def get_bowed_interpretation_options(self): return BowedInterpretationOptions()
    def get_bowed_factory_class(self): return BowedInstrumentFactory
    def get_bowed_harmonic_factory_class(self): return HarmonicSourceFactory
    def get_bowed_contact_factory_class(self): return ContactNoiseFactory
    def get_bowed_body_factory_class(self): return BowedBodyFactory
    def get_bowed_performer_class(self): return BowedPerformer
    def get_performance_interpreter_class(self): return PerformanceInterpreter
    def get_guitar_factory_class(self): return GuitarFactory
    def get_guitar_string_factory_class(self): return GuitarStringFactory
    def get_percussion_factory_class(self): return PercussionKitFactory
    def get_drum_kit_factory_class(self): return DrumKitFactory
    def get_xylophone_factory_class(self): return XylophoneFactory
    def get_xylophone_kernel_provider_class(self): return XylophoneKernelProvider
    def get_xylophone_recipe_renderer_class(self): return RecipeRenderer
    def get_xylophone_preparation_options(self): return XylophonePreparationOptions()
    def get_marimba_factory_class(self): return MarimbaFactory
    def get_marimba_kernel_provider_class(self): return MarimbaKernelProvider
    def get_marimba_response_renderer_class(self): return MarimbaResponseRenderer
    def get_marimba_preparation_options(self): return MarimbaPreparationOptions()
    def get_cedar_execution_options(self):return CedarExecutionOptions()
    def get_cedar_factory_class(self):return PhysicalCedarFactory
    def get_cedar_compiler_class(self):return GuitarPhysicsCompiler
    def get_cedar_handling_class(self):return StringHandlingRenderer
    def get_cedar_resonance_class(self):return SympatheticResonance
    def get_cedar_options(self):return GuitarCandidateOptions()
    def get_cedar_resonance_options(self):return ResonanceOptions()
    def get_ukulele_factory_class(self):return UkuleleFactory
    def get_ukulele_string_compiler_class(self):return UkuleleStringCompiler
    def get_ukulele_body_factory_class(self):return UkuleleBodyFactory
    def get_ukulele_options(self):return UkuleleOptions()
    def get_combination_splitter_factory_class(self): return CombinationSplitterFactory
    def get_pedal_factory_class(self): return PedalFactory
    def get_amp_factory_class(self): return AmplifierFactory
    def get_cabinet_factory_class(self): return CabinetFactory
    def get_room_factory_class(self): return RoomFactory
    def get_mixer_factory_class(self): return MixerFactory
    def get_microphone_factory_class(self): return MicrophoneFactory
    def get_room_microphone_factory_class(self): return RoomMicrophoneFactory
    def get_bandlimited_microphone_factory_class(self): return BandlimitedMicrophoneFactory
    def get_bandlimited_room_microphone_factory_class(self): return BandlimitedRoomMicrophoneFactory
    def get_banded_room_microphone_factory_class(self): return BandedRoomMicrophoneFactory
    def get_piano_factory_class(self):return PianoFactory
    def get_piano_playback_options(self):
        return CandidatePlaybackOptions(max_events=4096,max_strike_work=384000000,max_frames=24000*244)
    def get_stereo_mixer_factory_class(self): return StereoMixerFactory
    def get_layout_class(self): return PerformanceLayout
    def get_cable_policy(self): return CablePolicy()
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
        self.register_instance(CedarExecutionOptions,self.get_cedar_execution_options())
        self.register_instance(GuitarCandidateOptions,self.get_cedar_options())
        self.register_instance(ResonanceOptions,self.get_cedar_resonance_options())
        self.register(GuitarPhysicsCompiler,self.get_cedar_compiler_class(),singleton=True)
        self.register(StringHandlingRenderer,self.get_cedar_handling_class(),singleton=True)
        self.register(SympatheticResonance,self.get_cedar_resonance_class(),singleton=True)
        self.register(CedarFactory,self.get_cedar_factory_class(),singleton=True)
        self.register_instance(UkuleleOptions,self.get_ukulele_options())
        self.register(UkuleleStringCompiler,self.get_ukulele_string_compiler_class(),singleton=True)
        self.register(UkuleleBodyFactory,self.get_ukulele_body_factory_class(),singleton=True)
        self.register(UkuleleFactory,self.get_ukulele_factory_class(),singleton=True)
        self.register_instance(MarimbaPreparationOptions,self.get_marimba_preparation_options())
        self.register(MarimbaResponseRenderer,self.get_marimba_response_renderer_class(),singleton=True)
        self.register(MarimbaKernelProvider,self.get_marimba_kernel_provider_class(),singleton=True)
        self.register(MarimbaFactory,self.get_marimba_factory_class(),singleton=True)
        self.register_instance(XylophonePreparationOptions,self.get_xylophone_preparation_options())
        self.register(RecipeRenderer,self.get_xylophone_recipe_renderer_class(),singleton=True)
        self.register(XylophoneKernelProvider,self.get_xylophone_kernel_provider_class(),singleton=True)
        self.register(XylophoneFactory,self.get_xylophone_factory_class(),singleton=True)
        for contract,implementation in ((HarmonicSourceFactory,self.get_bowed_harmonic_factory_class()),(ContactNoiseFactory,self.get_bowed_contact_factory_class()),(BowedBodyFactory,self.get_bowed_body_factory_class())):
            self.register(contract,implementation,singleton=True)
        self._bowed_options_override=self._bowed_options_override or self.get_bowed_interpretation_options()
        options=self.get_performance_options()
        require(isinstance(options,PerformanceOptions),'Expected typed global performance options')
        alias=self._bowed_options_override.performance_mode
        require(alias is None or alias is options.mode,'Conflicting performance modes in neutral and bowed options')
        self._bowed_options_override=replace(self._bowed_options_override,performance_mode=options.mode)
        self.register_instance(PerformanceOptions,options)
        self.register_instance(FamilyExpressionOptions,self.get_family_expression_options())
        self.register(ExpressionEvaluator,self.get_expression_evaluator_class(),singleton=True)
        self.register(AttackPerformer,self.get_attack_performer_class(),singleton=True)
        self.register_instance(BowedInterpretationOptions,self._bowed_options_override)
        self.register_instance(SpoolOptions,self.get_spool_options())
        self.register_instance(BlockOptions,self.get_block_options())
        self.register_instance(CandidatePlaybackOptions,self.get_piano_playback_options())
        self.register(PianoFactory,self.get_piano_factory_class(),singleton=True)
        self.register_instance(CablePolicy,self.get_cable_policy())
        self.register_instance(MusicalSong,self.song)
        self.register_instance(EquipmentStudioDefinition,self.studio)
        self.register_instance(PerformanceBinding,self.binding)
        for contract,implementation in ((BowedInstrumentFactory,self.get_bowed_factory_class()),(BowedPerformer,self.get_bowed_performer_class()),(PerformanceInterpreter,self.get_performance_interpreter_class()),(ParameterResolver,self.get_parameter_resolver_class()),(GuitarStringFactory,self.get_guitar_string_factory_class()),(GuitarFactory,self.get_guitar_factory_class()),(DrumKitFactory,self.get_drum_kit_factory_class()),
            (CombinationSplitterFactory,self.get_combination_splitter_factory_class()),(PedalFactory,self.get_pedal_factory_class()),(AmplifierFactory,self.get_amp_factory_class()),(CabinetFactory,self.get_cabinet_factory_class()),(RoomFactory,self.get_room_factory_class()),
            (MixerFactory,self.get_mixer_factory_class()),(MicrophoneFactory,self.get_microphone_factory_class()),(RoomMicrophoneFactory,self.get_room_microphone_factory_class()),(BandlimitedMicrophoneFactory,self.get_bandlimited_microphone_factory_class()),(BandlimitedRoomMicrophoneFactory,self.get_bandlimited_room_microphone_factory_class()),(BandedRoomMicrophoneFactory,self.get_banded_room_microphone_factory_class()),(StereoMixerFactory,self.get_stereo_mixer_factory_class()),(SpoolingExecutor,self.get_spooling_executor_class()),(PerformanceLayout,self.get_layout_class()),(PerformanceRenderer,self.get_renderer_class()),
            (TabletopBoardFactory,self.get_tabletop_board_factory_class()),(PerformancePlanner,PerformancePlanner),(EquipmentFactories,EquipmentFactories),(PerformanceVideo,self.get_video_class()),(PerformanceBoardFactory,self.get_board_factory_class()),
            (VideoEncoder,self.get_video_encoder_class()),(EquipmentSession,self.get_session_class())):
            self.register(contract,implementation,singleton=True)


class EquipmentStudio:
    """Reusable composition root for note-driven PCM synthesis.

    Args:
        definition: Immutable equipment inventory and routing.
        config_type: EquipmentStudioConfig subclass, passed as a class rather than
            a configured instance. Override its typed hooks for trusted extensions.

    Call ``session(song, binding)`` for every performance. Each call creates fresh
    configuration/injection state and validates the score against the equipment.
    Execution is synchronous and offline; this facade is not a realtime playback
    stream or a thread-safety guarantee. Audio-only use requires no video tools."""
    def __init__(self,definition: EquipmentStudioDefinition,config_type: type[EquipmentStudioConfig]=EquipmentStudioConfig):
        require(isinstance(definition,EquipmentStudioDefinition),'Expected typed equipment studio')
        require(isinstance(config_type,type) and issubclass(config_type,EquipmentStudioConfig),'Expected equipment Config class')
        self.definition,self.config_type=definition,config_type

    def session(self,song: MusicalSong,binding: PerformanceBinding,*,performance_mode: PerformanceMode|None=None):
        """Validate and plan a score, returning a fresh EquipmentSession.

        ``binding`` explicitly selects devices for musical parts. Optional
        ``performance_mode`` overrides this session's global interpretation;
        later sessions return to configured defaults. Planning raises
        ValueError for invalid bindings, unsupported notes, or routing. No
        PCM is synthesized until render/export is called.
        """
        config=self.config_type(song,self.definition,binding)
        if performance_mode is not None:config.set_performance_mode(performance_mode)
        injector=get_injector(config)
        try:
            return injector.inject(EquipmentSession)
        except CreationError as exc:
            cause=exc
            while cause.__cause__ is not None: cause=cause.__cause__
            if isinstance(cause,ValueError): raise ValueError(str(cause)) from exc
            raise
