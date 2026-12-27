"""Compare observations from explicitly exposed domain operations."""
import inspect
import operator
import re
from math import isfinite
from numbers import Real

from . import (air, attack, body, bow, contact, corpus, export, gesture, guitar, hammer,
               turbulence, dry, forecast, hiss, keyboard, mechanical, pipe, lag, locking, envelope,
               transit, percussion, playback, player, reference, room, strings, wind,
               stick, hats, wheel, feedback, excitation, impact, radiation,
               wire, landing, reed, slip, pedal, kick)
from .wire import WireActions
from .landing import LandingActions
from .reed import ReedActions
from .slip import SlipActions
from .pedal import PedalActions
from .kick import KickActions
from . import damper
from .damper import DamperActions
from . import reload
from .reload import ReloadActions
from . import pluck
from .pluck import PluckActions
from . import response
from .response import ResponseActions
from . import fidelity
from .fidelity import FidelityActions
from . import shear
from .shear import ShearActions
from . import supply
from .supply import SupplyActions
from . import slide
from .slide import SlideActions
from . import transfer
from .transfer import TransferActions
from . import limb
from .limb import LimbActions
from . import aperture
from .aperture import ApertureActions
from . import filters
from .filters import FiltersActions
from . import outlet
from .outlet import OutletActions
from . import provenance
from .provenance import ProvenanceActions
from . import junction
from .junction import JunctionActions
from . import joint
from .joint import JointActions
from . import ports
from .ports import PortsActions
from . import bandwidth
from .bandwidth import BandwidthActions
from . import circuits
from .circuits import CircuitsActions
from . import history
from .history import HistoryActions
from . import stages
from .stages import StagesActions
from . import dispersion
from .dispersion import DispersionActions
from . import saddle
from .saddle import SaddleActions
from . import bores
from .bores import BoresActions
from . import vents
from .vents import VentsActions
from . import starts
from .starts import StartsActions
from . import returnflow
from .returnflow import ReturnflowActions
from . import pressure as pressure_studies
from .pressure import PressureActions
from . import face_clock
from .face_clock import FaceClockActions
from . import tracks
from .tracks import TracksActions
from . import duct
from .duct import DuctActions
from . import holes
from .holes import HolesActions
from . import support
from .support import SupportActions
from . import unison
from .unison import UnisonActions
from . import felt
from .felt import FeltActions
from . import partials
from .partials import PartialsActions
from . import transfers
from .transfers import TransfersActions
from . import tines
from .tines import TinesActions
from . import pickups
from .pickups import PickupsActions
from . import releases
from .releases import ReleasesActions
from . import recovery
from .recovery import RecoveryActions
from . import returns
from .returns import ReturnsActions
from . import cellos
from .cellos import CellosActions
from . import spatial
from .spatial import SpatialActions
from . import loops
from .loops import LoopsActions
from . import courses
from .courses import CoursesActions
from . import loading
from .loading import LoadingActions
from . import grazing
from .grazing import GrazingActions
from . import impacts
from .impacts import ImpactsActions
from . import boxes
from .boxes import BoxesActions
from . import gongs
from .gongs import GongsActions
from . import bending
from .bending import BendingActions
from . import headwaves
from . import jettiming
from . import portenergy
from . import stringports
from . import probeloads
from . import arrayports
from . import bowspeed
from . import jetsearch
from . import pianoports
from . import brasscolor
from . import bladeflow
from . import branches
from . import holesweeps
from . import jetgrowth
from . import jetquality
from . import bowmaterial
from . import drift
from . import staples
from . import bassoons
from . import reentry
from . import extrema
from . import apices
from . import fluteloops
from . import ventsweep
from . import bowupdates
from . import ranks
from . import choirs
from . import tracts
from . import airpaths
from . import gripcavity
from . import reedports
from . import grains
from . import carriers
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
from . import cymbals
from .cymbals import CymbalsActions
from . import drives
from .drives import DrivesActions
from . import palms
from .palms import PalmsActions
from .radiation import RadiationActions
from .excitation import ExcitationActions
from .impact import ImpactActions
from .stick import StickActions
from .hats import HatsActions
from .wheel import WheelActions
from .feedback import FeedbackActions
from .turbulence import TurbulenceActions
from .dry import DryActions
from . import phase
from .phase import PhaseActions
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
from .export import ExportActions
from .air import AirActions
from .hammer import HammerActions
from .reference import ReferenceActions
from .room import RoomActions
from .strings import StringActions
from .bow import BowActions
from .guitar import GuitarActions
from .mechanical import MechanicalActions
from .catalog import Story, Step, number
from .playback import PlaybackActions
from .player import PlayerActions
from .wind import WindActions


def matches(actual, op, target):
    if number(target):
        if not isinstance(actual, Real) or isinstance(actual, bool) or not isfinite(actual):
            return False
        compare = {"eq": operator.eq, "gt": operator.gt, "gte": operator.ge,
                   "lt": operator.lt, "lte": operator.le}
        return compare[op](actual, target)
    return type(actual) is type(target) and actual == target


class Runner:
    def __init__(self, winds: WindActions, limbs: PlayerActions, studio: PlaybackActions,
                 bridge: MechanicalActions, guitars: GuitarActions, bowing: BowActions,
                 pipes: AirActions, keys: HammerActions, voices: ReferenceActions,
                 space: RoomActions, handling: StringActions, bodies: BodyActions,
                 gestures: GestureActions, kits: PercussionActions,
                 attacks: AttackActions, ducts: PipeActions, keyboards: KeyboardActions,
                 wire_actions: WireActions,
                 landing_actions: LandingActions,
                 reed_actions: ReedActions,
                 slip_actions: SlipActions,
                 pedal_actions: PedalActions,
                 kick_actions: KickActions,
                 damper_actions: DamperActions,
                 reload_actions: ReloadActions,
                 pluck_actions: PluckActions,
                 response_actions: ResponseActions,
                 fidelity_actions: FidelityActions,
                 shear_actions: ShearActions,
                 supply_actions: SupplyActions,
                 slide_actions: SlideActions,
                 transfer_actions: TransferActions,
                 limb_actions: LimbActions,
                 aperture_actions: ApertureActions,
                 filters_actions: FiltersActions,
                 outlet_actions: OutletActions,
                 provenance_actions: ProvenanceActions,
                 junction_actions: JunctionActions,
                 joint_actions: JointActions,
                 ports_actions: PortsActions,
                 bandwidth_actions: BandwidthActions,
                 circuits_actions: CircuitsActions,
                 history_actions: HistoryActions,
                 stages_actions: StagesActions,
                 dispersion_actions: DispersionActions,
                 saddle_actions: SaddleActions,
                 bores_actions: BoresActions,
                 vents_actions: VentsActions,
                 starts_actions: StartsActions,
                 returnflow_actions: ReturnflowActions,
                 pressure_actions: PressureActions,
                 face_clock_actions: FaceClockActions,
                 tracks_actions: TracksActions,
                 duct_actions: DuctActions,
                 holes_actions: HolesActions,
                 support_actions: SupportActions,
                 unison_actions: UnisonActions,
                 felt_actions: FeltActions,
                 partials_actions: PartialsActions,
                 transfers_actions: TransfersActions,
                 tines_actions: TinesActions,
                 pickups_actions: PickupsActions,
                 releases_actions: ReleasesActions,
                 recovery_actions: RecoveryActions,
                 returns_actions: ReturnsActions,
                 cellos_actions: CellosActions,
                 spatial_actions: SpatialActions,
                 loops_actions: LoopsActions,
                 courses_actions: CoursesActions,
                 loading_actions: LoadingActions,
                 grazing_actions: GrazingActions,
                 impacts_actions: ImpactsActions,
                 boxes_actions: BoxesActions,
                 gongs_actions: GongsActions,
                 bending_actions: BendingActions,
                 headwaves_actions: HeadwavesActions,
                 jettiming_actions: JettimingActions,
                 portenergy_actions: PortenergyActions,
                 stringports_actions: StringportsActions,
                 probeloads_actions: ProbeloadsActions,
                 arrayports_actions: ArrayportsActions,
                 bowspeed_actions: BowspeedActions,
                 jetsearch_actions: JetsearchActions,
                 pianoports_actions: PianoportsActions,
                 brasscolor_actions: BrasscolorActions,
                 bladeflow_actions: BladeflowActions,
                 branches_actions: BranchesActions,
                 holesweeps_actions: HolesweepsActions,
                 jetgrowth_actions: JetgrowthActions,
                 jetquality_actions: JetqualityActions,
                 bowmaterial_actions: BowmaterialActions,
                 drift_actions: DriftActions,
                 staples_actions: StaplesActions,
                 bassoons_actions: BassoonsActions,
                 reentry_actions: ReentryActions,
                 extrema_actions: ExtremaActions,
                 apices_actions: ApicesActions,
                 fluteloops_actions: FluteloopsActions,
                 ventsweep_actions: VentsweepActions,
                 bowupdates_actions: BowupdatesActions,
                 ranks_actions: RanksActions,
                 choirs_actions: ChoirsActions,
                 tracts_actions: TractsActions,
                 airpaths_actions: AirpathsActions,
                 gripcavity_actions: GripCavityActions,
                 reedports_actions: ReedportsActions,
                 grains_actions: GrainsActions,
                 carriers_actions: CarriersActions,
                 cymbals_actions: CymbalsActions,
                 drives_actions: DrivesActions,
                 palms_actions: PalmsActions,
                 loads: RadiationActions, line: ExcitationActions, strikes: ImpactActions,
                 stick_actions: StickActions,
                 hats_actions: HatsActions,
                 wheel_actions: WheelActions,
                 feedback_actions: FeedbackActions,
                 jets: TurbulenceActions,
                 breaths: DryActions,
                 phases: PhaseActions, forecasts: ForecastActions,
                 noise: HissActions,
                 flight: TransitActions,
                 pressure: EnvelopeActions,
                 locking_loop: LockingActions,
                 timing: LagActions,
                 surfaces: ContactActions, recordings: CorpusActions, exports: ExportActions):
        self.domains = ((winds, wind.OBSERVATIONS), (limbs, player.OBSERVATIONS),
                        (studio, playback.OBSERVATIONS), (bridge, mechanical.OBSERVATIONS),
                        (guitars, guitar.OBSERVATIONS), (bowing, bow.OBSERVATIONS),
                        (pipes, air.OBSERVATIONS), (keys, hammer.OBSERVATIONS),
                        (voices, reference.OBSERVATIONS), (space, room.OBSERVATIONS),
                        (handling, strings.OBSERVATIONS), (bodies, body.OBSERVATIONS),
                        (gestures, gesture.OBSERVATIONS), (kits, percussion.OBSERVATIONS),
                        (attacks, attack.OBSERVATIONS),
                        (ducts, pipe.OBSERVATIONS),
                        (surfaces, contact.OBSERVATIONS),
                        (recordings, corpus.OBSERVATIONS),
                        (keyboards, keyboard.OBSERVATIONS),
                        (wire_actions, wire.OBSERVATIONS),
                        (landing_actions, landing.OBSERVATIONS),
                        (reed_actions, reed.OBSERVATIONS),
                        (slip_actions, slip.OBSERVATIONS),
                        (pedal_actions, pedal.OBSERVATIONS),
                        (kick_actions, kick.OBSERVATIONS),
                        (damper_actions, damper.OBSERVATIONS),
                        (reload_actions, reload.OBSERVATIONS),
                        (pluck_actions, pluck.OBSERVATIONS),
                        (response_actions, response.OBSERVATIONS),
                        (fidelity_actions, fidelity.OBSERVATIONS),
                        (shear_actions, shear.OBSERVATIONS),
                        (supply_actions, supply.OBSERVATIONS),
                        (slide_actions, slide.OBSERVATIONS),
                        (transfer_actions, transfer.OBSERVATIONS),
                        (limb_actions, limb.OBSERVATIONS),
                        (aperture_actions, aperture.OBSERVATIONS),
                        (filters_actions, filters.OBSERVATIONS),
                        (outlet_actions, outlet.OBSERVATIONS),
                        (provenance_actions, provenance.OBSERVATIONS),
                        (junction_actions, junction.OBSERVATIONS),
                        (joint_actions, joint.OBSERVATIONS),
                        (ports_actions, ports.OBSERVATIONS),
                        (bandwidth_actions, bandwidth.OBSERVATIONS),
                        (circuits_actions, circuits.OBSERVATIONS),
                        (history_actions, history.OBSERVATIONS),
                        (stages_actions, stages.OBSERVATIONS),
                        (dispersion_actions, dispersion.OBSERVATIONS),
                        (saddle_actions, saddle.OBSERVATIONS),
                        (bores_actions, bores.OBSERVATIONS),
                        (vents_actions, vents.OBSERVATIONS),
                        (starts_actions, starts.OBSERVATIONS),
                        (returnflow_actions, returnflow.OBSERVATIONS),
                        (pressure_actions, pressure_studies.OBSERVATIONS),
                        (face_clock_actions, face_clock.OBSERVATIONS),
                        (tracks_actions, tracks.OBSERVATIONS),
                        (duct_actions, duct.OBSERVATIONS),
                        (holes_actions, holes.OBSERVATIONS),
                        (support_actions, support.OBSERVATIONS),
                        (unison_actions, unison.OBSERVATIONS),
                        (felt_actions, felt.OBSERVATIONS),
                        (partials_actions, partials.OBSERVATIONS),
                        (transfers_actions, transfers.OBSERVATIONS),
                        (tines_actions, tines.OBSERVATIONS),
                        (pickups_actions, pickups.OBSERVATIONS),
                        (releases_actions, releases.OBSERVATIONS),
                        (recovery_actions, recovery.OBSERVATIONS),
                        (returns_actions, returns.OBSERVATIONS),
                        (cellos_actions, cellos.OBSERVATIONS),
                        (spatial_actions, spatial.OBSERVATIONS),
                        (loops_actions, loops.OBSERVATIONS),
                        (courses_actions, courses.OBSERVATIONS),
                        (loading_actions, loading.OBSERVATIONS),
                        (grazing_actions, grazing.OBSERVATIONS),
                        (impacts_actions, impacts.OBSERVATIONS),
                        (boxes_actions, boxes.OBSERVATIONS),
                        (gongs_actions, gongs.OBSERVATIONS),
                        (bending_actions, bending.OBSERVATIONS),
                        (headwaves_actions, headwaves.OBSERVATIONS),
                        (jettiming_actions, jettiming.OBSERVATIONS),
                        (portenergy_actions, portenergy.OBSERVATIONS),
                        (stringports_actions, stringports.OBSERVATIONS),
                        (probeloads_actions, probeloads.OBSERVATIONS),
                        (arrayports_actions, arrayports.OBSERVATIONS),
                        (bowspeed_actions, bowspeed.OBSERVATIONS),
                        (jetsearch_actions, jetsearch.OBSERVATIONS),
                        (pianoports_actions, pianoports.OBSERVATIONS),
                        (brasscolor_actions, brasscolor.OBSERVATIONS),
                        (bladeflow_actions, bladeflow.OBSERVATIONS),
                        (branches_actions, branches.OBSERVATIONS),
                        (holesweeps_actions, holesweeps.OBSERVATIONS),
                        (jetgrowth_actions, jetgrowth.OBSERVATIONS),
                        (jetquality_actions, jetquality.OBSERVATIONS),
                        (bowmaterial_actions, bowmaterial.OBSERVATIONS),
                        (drift_actions, drift.OBSERVATIONS),
                        (staples_actions, staples.OBSERVATIONS),
                        (bassoons_actions, bassoons.OBSERVATIONS),
                        (reentry_actions, reentry.OBSERVATIONS),
                        (extrema_actions, extrema.OBSERVATIONS),
                        (apices_actions, apices.OBSERVATIONS),
                        (fluteloops_actions, fluteloops.OBSERVATIONS),
                        (ventsweep_actions, ventsweep.OBSERVATIONS),
                        (bowupdates_actions, bowupdates.OBSERVATIONS),
                        (ranks_actions, ranks.OBSERVATIONS),
                        (choirs_actions, choirs.OBSERVATIONS),
                        (tracts_actions, tracts.OBSERVATIONS),
                        (airpaths_actions, airpaths.OBSERVATIONS),
                        (gripcavity_actions, gripcavity.OBSERVATIONS),
                        (reedports_actions, reedports.OBSERVATIONS),
                        (grains_actions, grains.OBSERVATIONS),
                        (carriers_actions, carriers.OBSERVATIONS),
                        (cymbals_actions, cymbals.OBSERVATIONS),
                        (drives_actions, drives.OBSERVATIONS),
                        (palms_actions, palms.OBSERVATIONS),
                        (loads, radiation.OBSERVATIONS),
                        (line, excitation.OBSERVATIONS), (strikes, impact.OBSERVATIONS),
                        (stick_actions, stick.OBSERVATIONS),
                        (hats_actions, hats.OBSERVATIONS),
                        (wheel_actions, wheel.OBSERVATIONS),
                        (feedback_actions, feedback.OBSERVATIONS),
                        (jets, turbulence.OBSERVATIONS),
                        (breaths, dry.OBSERVATIONS),
                        (phases, phase.OBSERVATIONS),
                        (forecasts, forecast.OBSERVATIONS),
                        (noise, hiss.OBSERVATIONS),
                        (flight, transit.OBSERVATIONS),
                        (pressure, envelope.OBSERVATIONS),
                        (locking_loop, locking.OBSERVATIONS),
                        (timing, lag.OBSERVATIONS),
                        (exports, export.OBSERVATIONS))

    def operation(self, step: Step):
        owners = [(domain, schema[step.verb]) for domain, schema in self.domains if step.verb in schema]
        if len(owners) != 1:
            raise ValueError(f"unknown or ambiguous operation {step.verb}")
        [(domain, metrics)] = owners
        for name in step.expectations:
            if not any(item.fullmatch(name) if isinstance(item, re.Pattern) else item == name
                       for item in metrics):
                raise ValueError(f"unknown observation {step.verb}.{name}")
        method = getattr(domain, step.verb)
        signature = inspect.signature(method)
        bound = signature.bind(**step.arguments)
        for key, value in bound.arguments.items():
            kind = signature.parameters[key].annotation
            if kind in (bool, int, str) and type(value) is not kind:
                raise ValueError(f"{key} requires {kind.__name__}")
            if kind is float and not number(value):
                raise ValueError(f"{key} requires a number")
        return method

    def run(self, story: Story):
        # Validate the entire task before an earlier step can render.
        operations = [self.operation(step) for step in story.steps]
        for index, (step, operation) in enumerate(zip(story.steps, operations), 1):
            label = f"{story.id} step {index} {step.verb}"
            try:
                result = operation(**step.arguments)
            except Exception as exc:
                raise AssertionError(f"{label}: {exc}") from exc
            for metric, rule in step.expectations.items():
                [(op, target)] = rule.items()
                if metric not in result or not matches(result[metric], op, target):
                    raise AssertionError(f"{label}: expected {metric} {op} {target!r}, "
                                         f"observed {result.get(metric, '<missing>')!r}")
