"""Test composition root. Each story owns fresh product and observation services."""
from pyiv import get_injector

from submediant.luthier_family_config import FamilyCandidateConfig
from submediant.luthier_panel import FiniteWidthBridge
from submediant.luthier_sparse_bridge import MomentBridge
from submediant.luthier_equipment import PerformanceRoomConfig
from submediant.luthier_room import GroupedRoom
from submediant.percussion_config import PercussionConfig
from submediant.physical_modeler import CorpusReader
from submediant.signal_spool import SpoolOptions
from submediant.rim_contact import RimContactConfig
from submediant.stick_motion import StickMotionConfig
from submediant.tonewheel import TonewheelConfig
from submediant.mallet_contact import MalletConfig
from submediant.harp_motion import HarpConfig
from submediant.ukulele_selection import UkuleleSelectionConfig
from submediant.wind_excitation import WindExcitationConfig
from submediant.wire_mechanics import WireConfig
from submediant.string_contact import StringContactConfig
from submediant.reed_motion import ReedMotionConfig
from submediant.bow_motion import BowMotionConfig
from submediant.pedal_motion import PedalConfig
from submediant.damper_motion import DamperConfig
from submediant.pluck_motion import PluckConfig
from submediant.string_response import ResponseConfig
from submediant.instrument_timbre import TimbreAnalysisConfig
from submediant.ribbon_shear import ShearConfig
from submediant.wind_motion import WindMotionConfig
from submediant.percussion_transfer import TransferConfig
from submediant.limb_motion import LimbMotionConfig
from submediant.flute_boundary import BoundaryConfig
from submediant.filter_transfer import FilterTransferConfig
from submediant.reference_outlet import OutletConfig
from submediant.reference_provenance import ProvenanceConfig
from submediant.jet_quality import JetQualityConfig
from submediant.modal_ports import ModalPortsConfig
from submediant.spectral_distance import SpectralDistanceConfig
from submediant.circuit_response import CircuitConfig
from submediant.contact_history import ContactHistoryConfig
from submediant.dispersion_meter import DispersionConfig
from submediant.saddle_control import SaddleConfig
from submediant.bore_geometry import BoreGeometryConfig
from submediant.vent_response import VentConfig
from submediant.brass_color import BrassColorConfig
from submediant.pressure_analysis import PressureConfig
from submediant.register_tracks import RegisterTracksConfig
from submediant.duct_response import DuctConfig
from submediant.hole_network import HoleNetworkConfig
from submediant.piano_support import PianoSupportConfig
from submediant.unison_work import UnisonWorkConfig
from submediant.array_ports import ArrayPortsConfig
from submediant.partial_drift import PartialDriftConfig
from submediant.pluck_transfer import PluckTransferConfig
from submediant.tine_response import TineResponseConfig
from submediant.pickup_observation import PickupObservationConfig
from submediant.string_ports import StringPortsConfig
from submediant.bow_recovery import BowRecoveryConfig
from submediant.bow_return import BowReturnConfig
from submediant.cello_motion import CelloMotionConfig
from submediant.bow_spatial import BowSpatialConfig
from submediant.loop_phase import LoopPhaseConfig
from submediant.course_motion import CourseMotionConfig
from submediant.bridge_loading import BridgeLoadingConfig
from submediant.string_feedback import StringFeedbackConfig
from submediant.bar_impact import BarImpactConfig
from submediant.box_response import BoxResponseConfig
from submediant.gong_motion import GongMotionConfig
from submediant.bar_bending import BarBendingConfig
from submediant.head_waves import HeadWaveConfig
from submediant.staple_motion import StapleMotionConfig
from submediant.bassoon_bell import BassoonBellConfig
from submediant.pipe_reentry import PipeReentryConfig
from submediant.apex_motion import ApexMotionConfig
from submediant.flute_loop import FluteLoopConfig
from submediant.bow_update import BowUpdateConfig
from submediant.pipe_ranks import PipeRankConfig
from submediant.choir_source import ChoirSourceConfig
from submediant.tract_motion import TractMotionConfig
from submediant.wind_paths import WindPathConfig
from submediant.grip_cavity import GripCavityConfig
from submediant.reed_ports import ReedPortsConfig
from submediant.grain_motion import GrainMotionConfig
from submediant.cymbal_motion import CymbalMotionConfig
from submediant.drum_drive import DrumDriveConfig
from submediant.palm_motion import PalmMotionConfig
from submediant.kick_motion import KickConfig
from .wire import WireActions
from .landing import LandingActions
from .reed import ReedActions
from .slip import SlipActions
from .pedal import PedalActions
from .kick import KickActions
from .damper import DamperActions
from .reload import ReloadActions
from .pluck import PluckActions
from .response import ResponseActions
from .fidelity import FidelityActions, StudioBench
from .shear import ShearActions
from .supply import SupplyActions
from .slide import SlideActions
from .transfer import TransferActions
from .limb import LimbActions
from .aperture import ApertureActions
from .filters import FiltersActions
from .outlet import OutletActions
from .provenance import CelloWindow, ProvenanceActions
from .junction import JunctionActions
from .joint import JointActions
from .ports import PortsActions
from .bandwidth import BandwidthActions
from .circuits import CircuitsActions
from .history import HistoryActions
from .stages import StageBench, StageSessions, StagesActions
from .dispersion import DispersionActions
from .saddle import SaddleActions
from .bores import BoresActions
from .vents import VentsActions
from .starts import StartsActions
from .returnflow import ReturnflowActions
from .pressure import PressureActions
from .face_clock import FaceClockActions
from .tracks import TracksActions
from .duct import DuctActions
from .holes import HolesActions
from .support import SupportActions
from .unison import UnisonActions
from .felt import FeltActions
from .partials import PartialsActions
from .transfers import TransfersActions
from .tines import TinesActions
from .pickups import PickupsActions
from .releases import ReleasesActions
from .recovery import RecoveryActions
from .returns import ReturnsActions
from .cellos import CellosActions
from .spatial import SpatialActions
from .loops import LoopsActions
from .courses import CoursesActions
from .loading import LoadingActions
from .grazing import GrazingActions
from .impacts import ImpactsActions
from .boxes import BoxesActions
from .gongs import GongsActions
from .bending import BendingActions
from .headwaves import HeadwavesActions
from .jettiming import JettimingActions
from .portenergy import PortenergyActions
from .stringports import StringportsActions
from .probeloads import ProbeloadsActions
from .arrayports import ArrayportsActions
from .bowspeed import BowspeedActions
from .jetsearch import JetsearchActions
from .pianoports import PianoportsActions
from .brasscolor import BrasscolorActions
from .bladeflow import BladeflowActions
from .branches import BranchesActions
from .holesweeps import HolesweepsActions
from .jetgrowth import JetgrowthActions
from .jetquality import JetqualityActions
from .bowmaterial import BowmaterialActions
from .drift import DriftActions
from .staples import StaplesActions
from .bassoons import BassoonsActions
from .reentry import ReentryActions
from .extrema import ExtremaActions
from .apices import ApicesActions
from .fluteloops import FluteloopsActions
from .ventsweep import VentsweepActions
from .bowupdates import BowupdatesActions
from .ranks import RanksActions
from .choirs import ChoirsActions
from .tracts import TractsActions
from .airpaths import AirpathsActions
from .gripcavity import GripCavityActions
from .reedports import ReedportsActions
from .grains import GrainsActions
from .carriers import CarriersActions
from .cymbals import CymbalsActions
from .drives import DrivesActions
from .palms import PalmsActions
from .radiation import RadiationActions
from .impact import ImpactActions
from .excitation import ExcitationActions
from .feedback import FeedbackActions
from .hats import HatsActions
from .stick import StickActions
from .wheel import WheelActions
from .turbulence import TurbulenceActions
from .dry import DryActions
from .phase import PhaseActions
from .phase_capture import PhaseCapture
from .forecast import ForecastActions
from .hiss import HissActions
from .transit import TransitActions
from .envelope import EnvelopeActions
from .locking import LockingActions
from .lag import LagActions
from .attack import AttackActions
from .pipe import PipeActions
from .contact import ContactActions
from .corpus import CorpusActions
from .keyboard import KeyboardActions
from .body import BodyActions
from .gesture import GestureActions
from .percussion import PercussionActions
from .export import ExportActions, ExportSessions
from .air import AirActions
from .hammer import HammerActions, HammerSessions
from .reference import ReferenceActions, ReferenceSessions
from .room import RoomActions
from .strings import StringActions, StringSessions
from .bow import BowActions, BowSessions
from .guitar import GuitarActions
from .mechanical import MechanicalActions
from .playback import PlaybackActions, PlaybackSessions
from .player import PlayerActions
from .runner import Runner
from .wind import WindActions


class AcceptanceConfig(WindMotionConfig, FamilyCandidateConfig,
                       WireConfig, StringContactConfig, ReedMotionConfig, BowMotionConfig,
                       PedalConfig, KickConfig, DamperConfig, UkuleleSelectionConfig,
                       PluckConfig, ResponseConfig, TimbreAnalysisConfig, ShearConfig,
                       ReedPortsConfig, TransferConfig, LimbMotionConfig,
                       BoundaryConfig, FilterTransferConfig, OutletConfig, ProvenanceConfig,
                       JetQualityConfig,
                       ModalPortsConfig,
                       SpectralDistanceConfig,
                       CircuitConfig,
                       ContactHistoryConfig,
                       DispersionConfig,
                       SaddleConfig,
                       BoreGeometryConfig,
                       VentConfig,
                       BrassColorConfig,
                       PressureConfig,
                       RegisterTracksConfig,
                       DuctConfig,
                       HoleNetworkConfig,
                       PianoSupportConfig,
                       UnisonWorkConfig,
                       ArrayPortsConfig,
                       PartialDriftConfig,
                       PluckTransferConfig,
                       TineResponseConfig,
                       PickupObservationConfig,
                       StringPortsConfig,
                       BowRecoveryConfig,
                       BowReturnConfig,
                       CelloMotionConfig,
                       BowSpatialConfig,
                       LoopPhaseConfig,
                       CourseMotionConfig,
                       BridgeLoadingConfig,
                       StringFeedbackConfig,
                       BarImpactConfig,
                       BoxResponseConfig,
                       GongMotionConfig,
                       BarBendingConfig,
                       HeadWaveConfig,
                       StapleMotionConfig,
                       BassoonBellConfig,
                       PipeReentryConfig,
                       ApexMotionConfig,
                       FluteLoopConfig,
                       BowUpdateConfig,
                       PipeRankConfig,
                       ChoirSourceConfig,
                       TractMotionConfig,
                       WindPathConfig,
                       GripCavityConfig,
                       GrainMotionConfig,
                       CymbalMotionConfig,
                       DrumDriveConfig,
                       PalmMotionConfig,
                       MalletConfig, HarpConfig, WindExcitationConfig,
                       StickMotionConfig, RimContactConfig, TonewheelConfig,
                       PerformanceRoomConfig, PercussionConfig):
    def get_spool_options(self): return SpoolOptions()
    def get_wire_actions_class(self): return WireActions
    def get_landing_actions_class(self): return LandingActions
    def get_reed_actions_class(self): return ReedActions
    def get_slip_actions_class(self): return SlipActions
    def get_pedal_actions_class(self): return PedalActions
    def get_kick_actions_class(self): return KickActions
    def get_damper_actions_class(self): return DamperActions
    def get_reload_actions_class(self): return ReloadActions
    def get_pluck_actions_class(self): return PluckActions
    def get_response_actions_class(self): return ResponseActions
    def get_studio_bench_class(self): return StudioBench
    def get_fidelity_actions_class(self): return FidelityActions
    def get_shear_actions_class(self): return ShearActions
    def get_supply_actions_class(self): return SupplyActions
    def get_slide_actions_class(self): return SlideActions
    def get_transfer_actions_class(self): return TransferActions
    def get_limb_actions_class(self): return LimbActions
    def get_aperture_actions_class(self): return ApertureActions
    def get_filters_actions_class(self): return FiltersActions
    def get_outlet_actions_class(self): return OutletActions
    def get_cello_window_class(self): return CelloWindow
    def get_provenance_actions_class(self): return ProvenanceActions
    def get_junction_actions_class(self): return JunctionActions
    def get_joint_actions_class(self): return JointActions
    def get_ports_actions_class(self): return PortsActions
    def get_bandwidth_actions_class(self): return BandwidthActions
    def get_circuits_actions_class(self): return CircuitsActions
    def get_history_actions_class(self): return HistoryActions
    def get_stage_sessions_class(self): return StageSessions
    def get_stage_bench_class(self): return StageBench
    def get_stages_actions_class(self): return StagesActions
    def get_dispersion_actions_class(self): return DispersionActions
    def get_saddle_actions_class(self): return SaddleActions
    def get_bores_actions_class(self): return BoresActions
    def get_vents_actions_class(self): return VentsActions
    def get_starts_actions_class(self): return StartsActions
    def get_returnflow_actions_class(self): return ReturnflowActions
    def get_pressure_actions_class(self): return PressureActions
    def get_face_clock_actions_class(self): return FaceClockActions
    def get_tracks_actions_class(self): return TracksActions
    def get_duct_actions_class(self): return DuctActions
    def get_holes_actions_class(self): return HolesActions
    def get_support_actions_class(self): return SupportActions
    def get_unison_actions_class(self): return UnisonActions
    def get_felt_actions_class(self): return FeltActions
    def get_partials_actions_class(self): return PartialsActions
    def get_transfers_actions_class(self): return TransfersActions
    def get_tines_actions_class(self): return TinesActions
    def get_pickups_actions_class(self): return PickupsActions
    def get_releases_actions_class(self): return ReleasesActions
    def get_recovery_actions_class(self): return RecoveryActions
    def get_returns_actions_class(self): return ReturnsActions
    def get_cellos_actions_class(self): return CellosActions
    def get_spatial_actions_class(self): return SpatialActions
    def get_loops_actions_class(self): return LoopsActions
    def get_courses_actions_class(self): return CoursesActions
    def get_loading_actions_class(self): return LoadingActions
    def get_grazing_actions_class(self): return GrazingActions
    def get_impacts_actions_class(self): return ImpactsActions
    def get_boxes_actions_class(self): return BoxesActions
    def get_gongs_actions_class(self): return GongsActions
    def get_bending_actions_class(self): return BendingActions
    def get_headwaves_actions_class(self): return HeadwavesActions
    def get_jettiming_actions_class(self): return JettimingActions
    def get_portenergy_actions_class(self): return PortenergyActions
    def get_stringports_actions_class(self): return StringportsActions
    def get_probeloads_actions_class(self): return ProbeloadsActions
    def get_arrayports_actions_class(self): return ArrayportsActions
    def get_bowspeed_actions_class(self): return BowspeedActions
    def get_jetsearch_actions_class(self): return JetsearchActions
    def get_pianoports_actions_class(self): return PianoportsActions
    def get_brasscolor_actions_class(self): return BrasscolorActions
    def get_bladeflow_actions_class(self): return BladeflowActions
    def get_branches_actions_class(self): return BranchesActions
    def get_holesweeps_actions_class(self): return HolesweepsActions
    def get_jetgrowth_actions_class(self): return JetgrowthActions
    def get_jetquality_actions_class(self): return JetqualityActions
    def get_bowmaterial_actions_class(self): return BowmaterialActions
    def get_drift_actions_class(self): return DriftActions
    def get_staples_actions_class(self): return StaplesActions
    def get_bassoons_actions_class(self): return BassoonsActions
    def get_reentry_actions_class(self): return ReentryActions
    def get_extrema_actions_class(self): return ExtremaActions
    def get_apices_actions_class(self): return ApicesActions
    def get_fluteloops_actions_class(self): return FluteloopsActions
    def get_ventsweep_actions_class(self): return VentsweepActions
    def get_bowupdates_actions_class(self): return BowupdatesActions
    def get_ranks_actions_class(self): return RanksActions
    def get_choirs_actions_class(self): return ChoirsActions
    def get_tracts_actions_class(self): return TractsActions
    def get_airpaths_actions_class(self): return AirpathsActions
    def get_gripcavity_actions_class(self): return GripCavityActions
    def get_reedports_actions_class(self): return ReedportsActions
    def get_grains_actions_class(self): return GrainsActions
    def get_carriers_actions_class(self): return CarriersActions
    def get_cymbals_actions_class(self): return CymbalsActions
    def get_drives_actions_class(self): return DrivesActions
    def get_palms_actions_class(self): return PalmsActions
    def get_radiation_actions_class(self): return RadiationActions
    def get_impact_actions_class(self): return ImpactActions
    def get_excitation_actions_class(self): return ExcitationActions
    def get_stick_actions_class(self): return StickActions
    def get_hats_actions_class(self): return HatsActions
    def get_wheel_actions_class(self): return WheelActions
    def get_feedback_actions_class(self): return FeedbackActions
    def get_turbulence_actions_class(self): return TurbulenceActions
    def get_dry_actions_class(self): return DryActions
    def get_phase_actions_class(self): return PhaseActions
    def get_phase_capture_class(self): return PhaseCapture
    def get_forecast_actions_class(self): return ForecastActions
    def get_hiss_actions_class(self): return HissActions
    def get_transit_actions_class(self): return TransitActions
    def get_envelope_actions_class(self): return EnvelopeActions
    def get_locking_actions_class(self): return LockingActions
    def get_lag_actions_class(self): return LagActions
    def get_attack_actions_class(self): return AttackActions
    def get_pipe_actions_class(self): return PipeActions
    def get_contact_actions_class(self): return ContactActions
    def get_corpus_actions_class(self): return CorpusActions
    def get_corpus_reader_class(self): return CorpusReader
    def get_keyboard_actions_class(self): return KeyboardActions
    def get_body_actions_class(self): return BodyActions
    def get_gesture_actions_class(self): return GestureActions
    def get_percussion_actions_class(self): return PercussionActions
    def get_export_actions_class(self): return ExportActions
    def get_export_sessions_class(self): return ExportSessions
    def get_air_actions_class(self): return AirActions
    def get_hammer_actions_class(self): return HammerActions
    def get_hammer_sessions_class(self): return HammerSessions
    def get_reference_actions_class(self): return ReferenceActions
    def get_reference_sessions_class(self): return ReferenceSessions
    def get_grouped_room_class(self): return GroupedRoom
    def get_room_actions_class(self): return RoomActions
    def get_string_actions_class(self): return StringActions
    def get_string_sessions_class(self): return StringSessions
    def get_bow_actions_class(self): return BowActions
    def get_bow_sessions_class(self): return BowSessions
    def get_guitar_actions_class(self): return GuitarActions
    def get_mechanical_actions_class(self): return MechanicalActions
    def get_finite_width_bridge_class(self): return FiniteWidthBridge
    def get_moment_bridge_class(self): return MomentBridge
    def get_playback_sessions_class(self): return PlaybackSessions
    def get_playback_actions_class(self): return PlaybackActions
    def get_player_actions_class(self): return PlayerActions
    def get_wind_actions_class(self): return WindActions
    def get_runner_class(self): return Runner

    def configure(self):
        super().configure()
        self.register_instance(SpoolOptions, self.get_spool_options())
        self.register(WireActions, self.get_wire_actions_class(), singleton=True)
        self.register(LandingActions, self.get_landing_actions_class(), singleton=True)
        self.register(ReedActions, self.get_reed_actions_class(), singleton=True)
        self.register(SlipActions, self.get_slip_actions_class(), singleton=True)
        self.register(PedalActions, self.get_pedal_actions_class(), singleton=True)
        self.register(KickActions, self.get_kick_actions_class(), singleton=True)
        self.register(DamperActions, self.get_damper_actions_class(), singleton=True)
        self.register(ReloadActions, self.get_reload_actions_class(), singleton=True)
        self.register(PluckActions, self.get_pluck_actions_class(), singleton=True)
        self.register(ResponseActions, self.get_response_actions_class(), singleton=True)
        self.register(StudioBench, self.get_studio_bench_class(), singleton=True)
        self.register(FidelityActions, self.get_fidelity_actions_class(), singleton=True)
        self.register(ShearActions, self.get_shear_actions_class(), singleton=True)
        self.register(SupplyActions, self.get_supply_actions_class(), singleton=True)
        self.register(SlideActions, self.get_slide_actions_class(), singleton=True)
        self.register(TransferActions, self.get_transfer_actions_class(), singleton=True)
        self.register(LimbActions, self.get_limb_actions_class(), singleton=True)
        self.register(ApertureActions, self.get_aperture_actions_class(), singleton=True)
        self.register(FiltersActions, self.get_filters_actions_class(), singleton=True)
        self.register(OutletActions, self.get_outlet_actions_class(), singleton=True)
        self.register(CelloWindow, self.get_cello_window_class(), singleton=True)
        self.register(ProvenanceActions, self.get_provenance_actions_class(), singleton=True)
        self.register(JunctionActions, self.get_junction_actions_class(), singleton=True)
        self.register(JointActions, self.get_joint_actions_class(), singleton=True)
        self.register(PortsActions, self.get_ports_actions_class(), singleton=True)
        self.register(BandwidthActions, self.get_bandwidth_actions_class(), singleton=True)
        self.register(CircuitsActions, self.get_circuits_actions_class(), singleton=True)
        self.register(HistoryActions, self.get_history_actions_class(), singleton=True)
        self.register(StageSessions, self.get_stage_sessions_class(), singleton=True)
        self.register(StageBench, self.get_stage_bench_class(), singleton=True)
        self.register(StagesActions, self.get_stages_actions_class(), singleton=True)
        self.register(DispersionActions, self.get_dispersion_actions_class(), singleton=True)
        self.register(SaddleActions, self.get_saddle_actions_class(), singleton=True)
        self.register(BoresActions, self.get_bores_actions_class(), singleton=True)
        self.register(VentsActions, self.get_vents_actions_class(), singleton=True)
        self.register(StartsActions, self.get_starts_actions_class(), singleton=True)
        self.register(ReturnflowActions, self.get_returnflow_actions_class(), singleton=True)
        self.register(PressureActions, self.get_pressure_actions_class(), singleton=True)
        self.register(FaceClockActions, self.get_face_clock_actions_class(), singleton=True)
        self.register(TracksActions, self.get_tracks_actions_class(), singleton=True)
        self.register(DuctActions, self.get_duct_actions_class(), singleton=True)
        self.register(HolesActions, self.get_holes_actions_class(), singleton=True)
        self.register(SupportActions, self.get_support_actions_class(), singleton=True)
        self.register(UnisonActions, self.get_unison_actions_class(), singleton=True)
        self.register(FeltActions, self.get_felt_actions_class(), singleton=True)
        self.register(PartialsActions, self.get_partials_actions_class(), singleton=True)
        self.register(TransfersActions, self.get_transfers_actions_class(), singleton=True)
        self.register(TinesActions, self.get_tines_actions_class(), singleton=True)
        self.register(PickupsActions, self.get_pickups_actions_class(), singleton=True)
        self.register(ReleasesActions, self.get_releases_actions_class(), singleton=True)
        self.register(RecoveryActions, self.get_recovery_actions_class(), singleton=True)
        self.register(ReturnsActions, self.get_returns_actions_class(), singleton=True)
        self.register(CellosActions, self.get_cellos_actions_class(), singleton=True)
        self.register(SpatialActions, self.get_spatial_actions_class(), singleton=True)
        self.register(LoopsActions, self.get_loops_actions_class(), singleton=True)
        self.register(CoursesActions, self.get_courses_actions_class(), singleton=True)
        self.register(LoadingActions, self.get_loading_actions_class(), singleton=True)
        self.register(GrazingActions, self.get_grazing_actions_class(), singleton=True)
        self.register(ImpactsActions, self.get_impacts_actions_class(), singleton=True)
        self.register(BoxesActions, self.get_boxes_actions_class(), singleton=True)
        self.register(GongsActions, self.get_gongs_actions_class(), singleton=True)
        self.register(BendingActions, self.get_bending_actions_class(), singleton=True)
        self.register(HeadwavesActions, self.get_headwaves_actions_class(), singleton=True)
        self.register(JettimingActions, self.get_jettiming_actions_class(), singleton=True)
        self.register(PortenergyActions, self.get_portenergy_actions_class(), singleton=True)
        self.register(StringportsActions, self.get_stringports_actions_class(), singleton=True)
        self.register(ProbeloadsActions, self.get_probeloads_actions_class(), singleton=True)
        self.register(ArrayportsActions, self.get_arrayports_actions_class(), singleton=True)
        self.register(BowspeedActions, self.get_bowspeed_actions_class(), singleton=True)
        self.register(JetsearchActions, self.get_jetsearch_actions_class(), singleton=True)
        self.register(PianoportsActions, self.get_pianoports_actions_class(), singleton=True)
        self.register(BrasscolorActions, self.get_brasscolor_actions_class(), singleton=True)
        self.register(BladeflowActions, self.get_bladeflow_actions_class(), singleton=True)
        self.register(BranchesActions, self.get_branches_actions_class(), singleton=True)
        self.register(HolesweepsActions, self.get_holesweeps_actions_class(), singleton=True)
        self.register(JetgrowthActions, self.get_jetgrowth_actions_class(), singleton=True)
        self.register(JetqualityActions, self.get_jetquality_actions_class(), singleton=True)
        self.register(BowmaterialActions, self.get_bowmaterial_actions_class(), singleton=True)
        self.register(DriftActions, self.get_drift_actions_class(), singleton=True)
        self.register(StaplesActions, self.get_staples_actions_class(), singleton=True)
        self.register(BassoonsActions, self.get_bassoons_actions_class(), singleton=True)
        self.register(ReentryActions, self.get_reentry_actions_class(), singleton=True)
        self.register(ExtremaActions, self.get_extrema_actions_class(), singleton=True)
        self.register(ApicesActions, self.get_apices_actions_class(), singleton=True)
        self.register(FluteloopsActions, self.get_fluteloops_actions_class(), singleton=True)
        self.register(VentsweepActions, self.get_ventsweep_actions_class(), singleton=True)
        self.register(BowupdatesActions, self.get_bowupdates_actions_class(), singleton=True)
        self.register(RanksActions, self.get_ranks_actions_class(), singleton=True)
        self.register(ChoirsActions, self.get_choirs_actions_class(), singleton=True)
        self.register(TractsActions, self.get_tracts_actions_class(), singleton=True)
        self.register(AirpathsActions, self.get_airpaths_actions_class(), singleton=True)
        self.register(GripCavityActions, self.get_gripcavity_actions_class(), singleton=True)
        self.register(ReedportsActions, self.get_reedports_actions_class(), singleton=True)
        self.register(GrainsActions, self.get_grains_actions_class(), singleton=True)
        self.register(CarriersActions, self.get_carriers_actions_class(), singleton=True)
        self.register(CymbalsActions, self.get_cymbals_actions_class(), singleton=True)
        self.register(DrivesActions, self.get_drives_actions_class(), singleton=True)
        self.register(PalmsActions, self.get_palms_actions_class(), singleton=True)
        self.register(RadiationActions, self.get_radiation_actions_class(), singleton=True)
        self.register(ImpactActions, self.get_impact_actions_class(), singleton=True)
        self.register(ExcitationActions, self.get_excitation_actions_class(), singleton=True)
        self.register(StickActions, self.get_stick_actions_class(), singleton=True)
        self.register(HatsActions, self.get_hats_actions_class(), singleton=True)
        self.register(WheelActions, self.get_wheel_actions_class(), singleton=True)
        self.register(FeedbackActions, self.get_feedback_actions_class(), singleton=True)
        self.register(TurbulenceActions, self.get_turbulence_actions_class(), singleton=True)
        self.register(DryActions, self.get_dry_actions_class(), singleton=True)
        self.register(PhaseActions, self.get_phase_actions_class(), singleton=True)
        self.register(PhaseCapture, self.get_phase_capture_class(), singleton=True)
        self.register(ForecastActions, self.get_forecast_actions_class(), singleton=True)
        self.register(HissActions, self.get_hiss_actions_class(), singleton=True)
        self.register(TransitActions, self.get_transit_actions_class(), singleton=True)
        self.register(EnvelopeActions, self.get_envelope_actions_class(), singleton=True)
        self.register(LockingActions, self.get_locking_actions_class(), singleton=True)
        self.register(LagActions, self.get_lag_actions_class(), singleton=True)
        self.register(AttackActions, self.get_attack_actions_class(), singleton=True)
        self.register(PipeActions, self.get_pipe_actions_class(), singleton=True)
        self.register(ContactActions, self.get_contact_actions_class(), singleton=True)
        self.register(CorpusActions, self.get_corpus_actions_class(), singleton=True)
        self.register(CorpusReader, self.get_corpus_reader_class(), singleton=True)
        self.register(KeyboardActions, self.get_keyboard_actions_class(), singleton=True)
        self.register(BodyActions, self.get_body_actions_class(), singleton=True)
        self.register(GestureActions, self.get_gesture_actions_class(), singleton=True)
        self.register(PercussionActions, self.get_percussion_actions_class(), singleton=True)
        self.register(ExportActions, self.get_export_actions_class(), singleton=True)
        self.register(ExportSessions, self.get_export_sessions_class(), singleton=True)
        self.register(AirActions, self.get_air_actions_class(), singleton=True)
        self.register(HammerActions, self.get_hammer_actions_class(), singleton=True)
        self.register(HammerSessions, self.get_hammer_sessions_class(), singleton=True)
        self.register(ReferenceActions, self.get_reference_actions_class(), singleton=True)
        self.register(ReferenceSessions, self.get_reference_sessions_class(), singleton=True)
        self.register(GroupedRoom, self.get_grouped_room_class(), singleton=True)
        self.register(RoomActions, self.get_room_actions_class(), singleton=True)
        self.register(StringActions, self.get_string_actions_class(), singleton=True)
        self.register(StringSessions, self.get_string_sessions_class(), singleton=True)
        self.register(BowActions, self.get_bow_actions_class(), singleton=True)
        self.register(BowSessions, self.get_bow_sessions_class(), singleton=True)
        self.register(GuitarActions, self.get_guitar_actions_class(), singleton=True)
        self.register(MechanicalActions, self.get_mechanical_actions_class(), singleton=True)
        self.register(FiniteWidthBridge, self.get_finite_width_bridge_class(), singleton=True)
        self.register(MomentBridge, self.get_moment_bridge_class(), singleton=True)
        self.register(PlaybackSessions, self.get_playback_sessions_class(), singleton=True)
        self.register(PlaybackActions, self.get_playback_actions_class(), singleton=True)
        self.register(PlayerActions, self.get_player_actions_class(), singleton=True)
        self.register(WindActions, self.get_wind_actions_class(), singleton=True)
        self.register(Runner, self.get_runner_class(), singleton=True)


def new_runner(config=AcceptanceConfig):
    return get_injector(config()).inject(Runner)
