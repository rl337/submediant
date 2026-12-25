"""Injected, report-only comparison of explicitly prepared clips (LUT-07)."""
from dataclasses import dataclass, asdict
from hashlib import sha256
from pathlib import Path
import inspect
import io
import os
import stat
import wave
import numpy as np
from .component_model import integer
from .guitar_candidate import GuitarPhysicsCompiler
from .luthier_family_measurement import FamilyMeasurement
from .luthier_family_config import FamilyBindings
from .luthier_family_trial import FamilyTrial
from .luthier_restrike_trial import MovingWireContact, RestrikeTrial
from .luthier_head_trial import HeadProjection, HeadTrial
from .luthier_head_study import HeadMeasurement
from .luthier_restrike_study import CrossingReference, RestrikeMeasurement
from .luthier_bore_study import BoreStudyConfig
from .luthier_hand_study import HandStudyConfig
from .luthier_limb_study import LimbStudyConfig
from .luthier_holes_study import HolesStudyConfig
from .luthier_reach_study import ReachStudyConfig
from .luthier_transfer_study import TransferStudyConfig
from .luthier_slip_study import SlipStudyConfig
from .luthier_landing_study import LandingStudyConfig
from .luthier_mallet_study import MalletStudyConfig
from .luthier_jet_trial import JetStudyConfig
from .luthier_onset_trial import OnsetStudyConfig
from .luthier_reed_study import ReedStudyConfig
from .luthier_valve_study import ValveStudyConfig
from .luthier_harp_study import HarpStudyConfig
from .luthier_tract_study import TractStudyConfig
from .luthier_pedal_study import PedalStudyConfig
from .luthier_wheel_study import WheelStudyConfig
from .luthier_hats_study import HatsStudyConfig
from .luthier_clearance_study import ClearanceStudyConfig
from .luthier_feedback_study import FeedbackStudyConfig
from .luthier_supply_study import SupplyStudyConfig
from .luthier_tracking_trial import TrackingStudyConfig
from .luthier_aperture_trial import ApertureStudyConfig
from .luthier_defect_study import DefectStudyConfig
from .luthier_direction_study import DirectionStudyConfig
from .luthier_collision_study import CollisionStudyConfig
from .luthier_peak_trial import PeakStudyConfig
from .luthier_resonator_study import ResonatorStudyConfig
from .luthier_unison_study import UnisonStudyConfig
from .luthier_shear_study import ShearStudyConfig
from .luthier_damper_study import DamperStudyConfig
from .luthier_rebound_study import ReboundStudyConfig
from .luthier_preview_trial import PreviewStudyConfig
from .luthier_sticking_trial import StickingStudyConfig
from .luthier_crash_study import CrashStudyConfig
from .luthier_fretting_study import FrettingStudyConfig
from .luthier_fade_study import FadeStudyConfig
from .luthier_snare_study import SnareStudyConfig
from .luthier_jet_growth_study import JetGrowthStudyConfig
from .luthier_vent_study import VentStudyConfig
from .luthier_slide_study import SlideStudyConfig
from .luthier_reed_resolution_study import ReedResolutionStudyConfig
from .luthier_excitation_study import ExcitationStudyConfig
from .luthier_offset_study import OffsetStudyConfig
from .luthier_trombone_study import TromboneStudyConfig
from .luthier_envelope_study import EnvelopeStudyConfig
from .luthier_kick_study import KickStudyConfig
from .luthier_locking_study import LockingStudyConfig
from .luthier_coordination_study import CoordinationStudyConfig
from .luthier_bow_travel_study import BowTravelStudyConfig
from .luthier_strum_study import StrumStudyConfig
from .luthier_curvature_study import CurvatureStudyConfig
from .luthier_minimax_study import MinimaxStudyConfig
from .luthier_lag_study import LagStudyConfig
from .luthier_stroke_study import StrokeStudyConfig
from .luthier_wind_gesture_study import WindGestureStudyConfig
from .luthier_keyboard_refinement import KeyboardRefinementConfig
from .luthier_keyboard_study import KeyboardStudyConfig
from .luthier_lag_curve_study import LagCurveStudyConfig
from .luthier_residual_study import ResidualStudyConfig
from .luthier_legato_study import LegatoStudyConfig
from .luthier_bell_resolution import BellResolutionConfig
from .luthier_bell_load_study import BellLoadStudyConfig
from .luthier_recovery_study import RecoveryStudyConfig
from .luthier_hiss_study import HissStudyConfig
from .luthier_turbulence_study import TurbulenceStudyConfig
from .luthier_jet_forecast_study import JetForecastStudyConfig
from .luthier_reed_geometry_study import ReedGeometryStudyConfig
from .luthier_reference_archive import ReferenceArchiveConfig
from .luthier_dry_replication_study import DryReplicationStudyConfig
from .luthier_seed_clock_study import SeedClockStudyConfig
from .luthier_piano_scale_study import PianoScaleStudyConfig
from .luthier_grip_study import GripStudyConfig
from .luthier_polarization_study import PolarizationStudyConfig
from .luthier_dry_onset_study import DryOnsetStudyConfig
from .luthier_cold_study import ColdStudyConfig
from .luthier_hammer_study import HammerStudy
from .luthier_hammer_trial import HammerTrial
from .luthier_rosin_study import RosinMeasurement
from .luthier_rosin_grid import RosinGrid
from .luthier_rosin_trial import RosinDesign, RosinTrial
from .luthier_equipment import RibbonCompliance, RibbonLoad
from .luthier_ribbon_trial import FlexibleRibbon, RibbonTrial
from .luthier_ribbon_study import RibbonMeasurement
from .luthier_panel_trial import FiniteWidthBridge, PanelTrial
from .luthier_panel_study import PanelMeasurement
from .luthier_fault_trial import FaultTrial, SmoothSwitch
from .luthier_fault_study import FaultEndpoints, FaultMeasurement
from .guitar_candidate import GuitarCandidateOptions
from .luthier_equipment import PerformanceRoom
from .room_capture import RoomCaptureCompiler
from .luthier_room_trial import GroupedRoom, RoomTrial
from .luthier_room_study import RoomMeasurement
from .guitar_scale import BridgeLoad, GuitarScale
from .luthier_scale_trial import ScaleTrial, study_scale
from .luthier_scale_study import ScaleMeasurement
from .luthier_loading_trial import LoadingTrial, study_load
from .luthier_loading_study import LoadingMeasurement
from .reference_energy_bands import ReferenceBandAnalyzer, ReferenceBandConfig


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


@dataclass(frozen=True)
class ComparisonOptions:
    """Input-size budget for prepared-clip comparison, measured in audio frames.

    Input bytes and candidate count are bounded before allocation. The format
    remains mono PCM16 at 24 kHz; changing these budgets does not change
    the FFT or fitting objective. ``max_frames`` is an integer from 1 to 240000.

    Examples:
        >>> ComparisonOptions(max_frames=24000).max_frames
        24000
        >>> ComparisonOptions(max_frames=0)
        Traceback (most recent call last):
        ...
        ValueError: Invalid comparison frame budget
    """
    max_frames: int = 240000
    max_input_bytes: int = 2_000_000
    max_candidates: int = 32
    def __post_init__(self):
        integer(self.max_frames, 1, 240000, 'comparison frame budget')
        integer(self.max_input_bytes, 44, 8_000_000, 'comparison input byte budget')
        integer(self.max_candidates, 1, 64, 'comparison candidate budget')


@dataclass(frozen=True)
class ComparisonRequest:
    """Immutable input paths and preparation declaration for one comparison.

    ``reference`` defines the percentile edges; every candidate uses those same
    edges. Paths are converted to Path and candidates defensively copied to a tuple.
    ``performance`` declares matched, flat-counterfactual, percussive-decay, or
    unmatched-diagnostic preparation; it does not prove matching provenance.
    ``legacy`` adds historical absolute-band views without changing the primary score.

    Examples:
        >>> request = ComparisonRequest('reference.wav', ['candidate.wav'], 'matched')
        >>> request.reference.name, request.candidates[0].name, request.legacy
        ('reference.wav', 'candidate.wav', False)
    """
    reference: Path
    candidates: tuple[Path, ...]
    performance: str
    legacy: bool = False
    def __post_init__(self):
        object.__setattr__(self, 'reference', Path(self.reference))
        object.__setattr__(self, 'candidates', tuple(Path(p) for p in self.candidates))
        if type(self.legacy) is not bool:
            raise ValueError('Expected boolean legacy reporting option')


class LuthierComparison:
    """Compare prepared recordings through an injected spectral analyzer.

    The analyzer owns FFT and percentile settings; options own only the frame
    budget. ``run`` validates equal support and returns a JSON-ready report without
    alignment, loudness normalization, fitting, printing or file publication.
    Use LuthierConfig at the composition boundary; this service never resolves an
    injector. A silent reference is invalid; silent-candidate shape is unavailable.
    Magnitude error is level-sensitive and unbounded, not a probability of failure.
    """
    def __init__(self, analyzer: ReferenceBandAnalyzer, options: ComparisonOptions):
        self.analyzer, self.options = analyzer, options

    def implementation_pins(self):
        # Include concrete overrides as well as the inherited implementations.
        classes=(LuthierComparison, type(self), ReferenceBandAnalyzer,
                 type(self.analyzer), type(self.analyzer.energy))
        return {cls.__module__+'.'+cls.__qualname__: digest(Path(inspect.getfile(cls)))
                for cls in classes}

    def run(self, request: ComparisonRequest):
        """Return a JSON-ready report; never print, publish, fit or normalize."""
        if not isinstance(request, ComparisonRequest):
            raise ValueError('Expected typed ComparisonRequest')
        reference, candidates = request.reference, request.candidates
        performance, legacy = request.performance, request.legacy
        if performance not in ('matched','flat-counterfactual','percussive-decay','unmatched-diagnostic'):
            raise ValueError('Unknown performance preparation')
        if not candidates or len(candidates)>self.options.max_candidates:
            raise ValueError('Comparison requires a bounded candidate inventory')
        if len(set(p.resolve() for p in candidates)) != len(candidates):
            raise ValueError('Duplicate candidates')
        paths=[reference, *candidates]
        raw=[]
        for path in paths:
            with path.open('rb') as stream:
                info=os.fstat(stream.fileno())
                if not stat.S_ISREG(info.st_mode) or info.st_size>self.options.max_input_bytes:
                    raise ValueError('Comparison input byte budget exceeded')
                # Verify headers before allocating the complete file or PCM array.
                with wave.open(stream,'rb') as audio:
                    if (audio.getframerate(),audio.getnchannels(),audio.getsampwidth())!=(24000,1,2) or not 0<audio.getnframes()<=self.options.max_frames:
                        raise ValueError('Expected bounded 24 kHz mono PCM16 WAV')
                stream.seek(0)
                data=stream.read(self.options.max_input_bytes+1)
                if len(data)>self.options.max_input_bytes:
                    raise ValueError('Comparison input grew beyond byte budget')
                raw.append(data)
        pins={str(p.resolve()):sha256(data).hexdigest() for p,data in zip(paths,raw)}
        analyzer=self.analyzer
        clips=[]
        for data in raw:
            with wave.open(io.BytesIO(data),'rb') as source:
                if source.getframerate()!=24000 or source.getnchannels()!=1 or source.getsampwidth()!=2 or not 0<source.getnframes()<=self.options.max_frames:
                    raise ValueError(f'Expected 24 kHz mono PCM16 WAV within {self.options.max_frames} frames')
                frames=source.getnframes();samples=source.readframes(frames)
                if len(samples)!=frames*2:
                    raise ValueError('Truncated WAV')
            clips.append(np.frombuffer(samples,dtype='<i2').astype(float)/32768)
        observations=[analyzer.energy.analyze_samples(clip,sample_rate=24000) for clip in clips]
        lengths=[len(clip) for clip in clips]
        if len(set(lengths)) != 1:
            raise ValueError('Equal observation lengths required; align clips explicitly')
        schema=analyzer.fit(observations[0])
        rows=[]
        for path, observation in zip(candidates,observations[1:]):
            report=analyzer.compare_analyses(observations[0],observation,schema)
            error=sum(b['squaredDiscrepancy'] for b in report['bands'])
            report['fullSpectrumMagnitudeErrorPercent']=float(100*np.sqrt(error/report['reference']['totalPower']))
            ref_power=observations[0].mean_power_spectrum
            pred_power=observation.mean_power_spectrum
            report['normalizedShapeErrorPercent']=float(100*np.sqrt(.5*np.sum((np.sqrt(ref_power/ref_power.sum())-np.sqrt(pred_power/pred_power.sum()))**2))) if pred_power.sum()>1e-30 else None
            row=dict(path=str(path.resolve()),percentile=report)
            if legacy:
                row['legacyAbsolute']=observation.report()
            rows.append(row)
        for path, pin in pins.items():
            with Path(path).open('rb') as stream:
                info=os.fstat(stream.fileno())
                if not stat.S_ISREG(info.st_mode) or info.st_size>self.options.max_input_bytes:
                    raise ValueError('Input changed during analysis: '+path)
                current=stream.read(self.options.max_input_bytes+1)
            if len(current)>self.options.max_input_bytes or sha256(current).hexdigest()!=pin:
                raise ValueError('Input changed during analysis: '+path)
        result=dict(format='submediant.luthier-comparison',version=1,
            performancePreparation=dict(declared=performance,source='caller',provenanceVerified=False), inputs=pins,
            implementationSha256=self.implementation_pins(),
            execution=dict(comparison=type(self).__module__+'.'+type(self).__qualname__,analyzer=type(analyzer).__module__+'.'+type(analyzer).__qualname__,options=asdict(self.options)),
            schema=schema.to_json(),candidates=rows,
            metrics=dict(fullSpectrumMagnitudeErrorPercent='100 sqrt(sum((sqrt(Pref)-sqrt(Pcandidate))^2)/sum(Pref)); level-sensitive, unbounded',normalizedShapeErrorPercent='100 sqrt(0.5 sum((sqrt(Pref/sum(Pref))-sqrt(Pcandidate/sum(Pcandidate)))^2)); Hellinger distance scaled 0-100, unavailable for silent candidate'),
            qualification='Report-only supplied clips; performance declaration is caller supplied, not verified control provenance. No fitting, alignment, gain matching or promotion. Static spectra do not prove temporal agreement.')
        if legacy:
            result['legacyAbsoluteReference']=observations[0].report()
        return result


class LuthierConfig(
    JetGrowthStudyConfig,
    VentStudyConfig,
    SlideStudyConfig,
    ReedResolutionStudyConfig,
    ExcitationStudyConfig,
    OffsetStudyConfig,
    TromboneStudyConfig,
    EnvelopeStudyConfig,
    KickStudyConfig,
    LockingStudyConfig,
    CoordinationStudyConfig,
    BowTravelStudyConfig,
    StrumStudyConfig,
    CurvatureStudyConfig,
    MinimaxStudyConfig,
    LagStudyConfig,
    StrokeStudyConfig,
    WindGestureStudyConfig,
    KeyboardStudyConfig,
    KeyboardRefinementConfig,
    LagCurveStudyConfig,
    ResidualStudyConfig,
    LegatoStudyConfig,
    BellLoadStudyConfig,
    BellResolutionConfig,
    RecoveryStudyConfig,
    HissStudyConfig,
    TurbulenceStudyConfig,
    JetForecastStudyConfig,
    ReedGeometryStudyConfig,
    ReferenceArchiveConfig,
    DryReplicationStudyConfig,
    SeedClockStudyConfig,
    PianoScaleStudyConfig,
    GripStudyConfig,
    PolarizationStudyConfig,
    DryOnsetStudyConfig,
    ColdStudyConfig, SnareStudyConfig, FadeStudyConfig, FrettingStudyConfig,
    CrashStudyConfig, StickingStudyConfig, PreviewStudyConfig, ReboundStudyConfig,
    DamperStudyConfig, ShearStudyConfig, UnisonStudyConfig, ResonatorStudyConfig,
    PeakStudyConfig, CollisionStudyConfig,
    DirectionStudyConfig, DefectStudyConfig, ApertureStudyConfig, TrackingStudyConfig,
    SupplyStudyConfig, FeedbackStudyConfig, ClearanceStudyConfig, HatsStudyConfig,
    WheelStudyConfig, PedalStudyConfig, TractStudyConfig,
    HarpStudyConfig, ValveStudyConfig, ReedStudyConfig, OnsetStudyConfig,
    JetStudyConfig, MalletStudyConfig, LandingStudyConfig, SlipStudyConfig,
    TransferStudyConfig, ReachStudyConfig, HolesStudyConfig, LimbStudyConfig,
    HandStudyConfig, BoreStudyConfig, FamilyBindings, ReferenceBandConfig,
):
    """Compose injected, report-only comparison of explicitly prepared clips (lut-07).

    Subclass the owning get_* hooks to replace implementations or options.
    Create a fresh Config instance for each independent execution; reuse its class,
    not configured scope caches. Additional bindings belong in configure(), which
    must call super().configure(). Scientific services receive typed constructor
    dependencies, not this Config or its injector.

    Extension hooks and default providers:
        * ``get_hammer_study_class()`` and ``get_hammer_trial_class()`` own L2-H01.
        * ``get_comparison_class()``: ``LuthierComparison``.
        * ``get_comparison_options()``: ``ComparisonOptions()``.

    Examples:
        >>> config = LuthierConfig()
        >>> type(config.get_comparison_options()).__name__
        'ComparisonOptions'
    """
    def get_ribbon_trial_class(self): return RibbonTrial
    def get_ribbon_load_class(self): return FlexibleRibbon
    def get_ribbon_compliance(self): return RibbonCompliance()
    def get_ribbon_measurement_class(self): return RibbonMeasurement
    def get_panel_trial_class(self): return PanelTrial
    def get_finite_width_bridge_class(self): return FiniteWidthBridge
    def get_panel_measurement_class(self): return PanelMeasurement
    def get_fault_endpoints_class(self): return FaultEndpoints
    def get_fault_options(self): return GuitarCandidateOptions()
    def get_fault_trial_class(self): return FaultTrial
    def get_fault_switch_class(self): return SmoothSwitch
    def get_fault_measurement_class(self): return FaultMeasurement
    def get_performance_room_class(self): return PerformanceRoom
    def get_room_compiler_class(self): return RoomCaptureCompiler
    def get_room_trial_class(self): return RoomTrial
    def get_grouped_room_class(self): return GroupedRoom
    def get_room_measurement_class(self): return RoomMeasurement
    def get_scale_trial_class(self): return ScaleTrial
    def get_study_scale(self): return study_scale()
    def get_scale_measurement_class(self): return ScaleMeasurement
    def get_loading_trial_class(self): return LoadingTrial
    def get_study_load(self): return study_load()
    def get_loading_measurement_class(self): return LoadingMeasurement
    def get_rosin_trial_class(self): return RosinTrial
    def get_rosin_design_class(self): return RosinDesign
    def get_rosin_measurement_class(self): return RosinGrid
    def get_family_trial_class(self): return FamilyTrial
    def get_family_measurement_class(self): return FamilyMeasurement
    def get_measurement_compiler_class(self): return GuitarPhysicsCompiler
    def get_moving_wire_contact_class(self): return MovingWireContact
    def get_restrike_trial_class(self): return RestrikeTrial
    def get_head_projection_class(self): return HeadProjection
    def get_head_trial_class(self): return HeadTrial
    def get_head_measurement_class(self): return HeadMeasurement
    def get_crossing_reference_class(self): return CrossingReference
    def get_restrike_measurement_class(self): return RestrikeMeasurement
    def get_hammer_trial_class(self): return HammerTrial
    def get_hammer_study_class(self): return HammerStudy
    def get_comparison_class(self): return LuthierComparison
    def get_comparison_options(self): return ComparisonOptions()
    def configure(self):
        super().configure()
        self.configure_jet_growth()
        self.configure_vent()
        self.configure_slide()
        self.configure_reed_resolution()
        self.configure_excitation()
        self.configure_offset()
        self.configure_trombone()
        self.configure_envelope()
        self.configure_kick()
        self.configure_locking()
        self.configure_coordination()
        self.configure_bow_travel()
        self.configure_strum()
        self.configure_curvature()
        self.configure_minimax()
        self.configure_lag()
        self.configure_stroke()
        self.configure_wind_gesture()
        self.configure_keyboard()
        self.configure_keyboard_refinement()
        self.configure_lag_curve()
        self.configure_residual()
        self.configure_legato()
        self.configure_bell_load()
        self.configure_bell_resolution()
        self.configure_recovery()
        self.configure_hiss()
        self.configure_turbulence()
        self.configure_jet_forecast()
        self.configure_reed_geometry()
        self.configure_reference_archive()
        self.configure_dry_replication()
        self.configure_seed_clock()
        self.configure_piano_scale()
        self.configure_grip()
        self.configure_polarization()
        self.configure_dry_onset()
        self.configure_cold()
        self.configure_snare()
        self.configure_fade()
        self.configure_fretting()
        self.configure_crash()
        self.configure_sticking()
        self.configure_preview()
        self.configure_rebound()
        self.configure_damper()
        self.configure_shear()
        self.configure_unison()
        self.configure_resonator()
        self.configure_peak()
        self.configure_collision()
        self.configure_direction()
        self.configure_defect()
        self.configure_aperture()
        self.configure_tracking()
        self.configure_supply()
        self.configure_feedback()
        self.configure_clearance()
        self.configure_hats()
        self.configure_wheel()
        self.configure_pedal()
        self.configure_tract()
        self.configure_harp()
        self.configure_valve()
        self.configure_reed()
        self.configure_onset()
        self.configure_jet()
        self.configure_mallet()
        self.configure_landing()
        self.configure_slip()
        self.configure_transfer()
        self.configure_reach()
        self.configure_holes()
        self.configure_limb()
        self.configure_hand()
        self.configure_bore()
        self.register_instance(ComparisonOptions, self.get_comparison_options())
        self.register(LuthierComparison, self.get_comparison_class(), singleton=True)
        self.register(GuitarPhysicsCompiler, self.get_measurement_compiler_class(), singleton=True)
        self.register(FamilyMeasurement, self.get_family_measurement_class(), singleton=True)
        self.register_instance(RibbonCompliance,self.get_ribbon_compliance())
        self.register(RibbonLoad,self.get_ribbon_load_class(),singleton=True)
        self.register(RibbonTrial,self.get_ribbon_trial_class(),singleton=True)
        self.register(RibbonMeasurement,self.get_ribbon_measurement_class(),singleton=True)
        self.register(FiniteWidthBridge,self.get_finite_width_bridge_class(),singleton=True)
        self.register(PanelTrial,self.get_panel_trial_class(),singleton=True)
        self.register(PanelMeasurement,self.get_panel_measurement_class(),singleton=True)
        self.register_instance(GuitarCandidateOptions,self.get_fault_options())
        self.register(FaultEndpoints,self.get_fault_endpoints_class(),singleton=True)
        self.register(SmoothSwitch,self.get_fault_switch_class(),singleton=True)
        self.register(FaultTrial,self.get_fault_trial_class(),singleton=True)
        self.register(FaultMeasurement,self.get_fault_measurement_class(),singleton=True)
        self.register(RoomCaptureCompiler,self.get_room_compiler_class(),singleton=True)
        self.register(PerformanceRoom,self.get_performance_room_class(),singleton=True)
        self.register(GroupedRoom,self.get_grouped_room_class(),singleton=True)
        self.register(RoomTrial,self.get_room_trial_class(),singleton=True)
        self.register(RoomMeasurement,self.get_room_measurement_class(),singleton=True)
        self.register_instance(GuitarScale,self.get_study_scale())
        self.register(ScaleTrial,self.get_scale_trial_class(),singleton=True)
        self.register(ScaleMeasurement,self.get_scale_measurement_class(),singleton=True)
        self.register_instance(BridgeLoad,self.get_study_load())
        self.register(LoadingTrial,self.get_loading_trial_class(),singleton=True)
        self.register(LoadingMeasurement,self.get_loading_measurement_class(),singleton=True)
        self.register(RosinDesign,self.get_rosin_design_class(),singleton=True)
        self.register(RosinTrial,self.get_rosin_trial_class(),singleton=True)
        self.register(RosinMeasurement,self.get_rosin_measurement_class(),singleton=True)
        self.register(FamilyTrial, self.get_family_trial_class(), singleton=True)
        self.register(MovingWireContact, self.get_moving_wire_contact_class(), singleton=True)
        self.register(RestrikeTrial, self.get_restrike_trial_class(), singleton=True)
        self.register(HeadProjection, self.get_head_projection_class(), singleton=True)
        self.register(HeadTrial, self.get_head_trial_class(), singleton=True)
        self.register(HeadMeasurement, self.get_head_measurement_class(), singleton=True)
        self.register(CrossingReference, self.get_crossing_reference_class(), singleton=True)
        self.register(RestrikeMeasurement, self.get_restrike_measurement_class(), singleton=True)
        self.register(HammerStudy, self.get_hammer_study_class(), singleton=True)
        self.register(HammerTrial, self.get_hammer_trial_class(), singleton=True)
