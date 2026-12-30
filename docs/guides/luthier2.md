# Luthier2 family components

Use these opt-in components to compare physical mechanisms under the
[LUT-10 protocol](../requirements/luthier.md#lut-10--luthier2-experiments).
The standard equipment and candidate configs retain their original bindings.
The [research log](../inspiration/luthier2-experiments.md) records the source
reviews, hypotheses, measurements, limitations and negative findings.

Use the [partial migration checklist](luthier2-partial-migrations.md)
to distinguish a first executable stage from a complete protocol replay.

## Wind timing and feedback

The standalone [flute timing](../../src/submediant/wind_acoustics.py)
providers use millimetres, metres per second and milliseconds.
`get_jet_transit` supplies the convection fraction, initially 0.175.
[WindEnvelope](../../src/submediant/wind_envelope.py) compares pressure
growth with calibrated ramp curves. [EnergyCrossing and RampCurve](../../src/submediant/wind_lag.py)
resolve adjacent sample times and fit pressure and sound lags in pairs.
Their [Pajupilli](../inspiration/luthier2-sources.md#pajupilli) reference
is a pinned set of [numerical observations](../../tests/fixtures/wind)
from simulator `066976b` (Apache-2.0). See the
[replay and validation notes](../inspiration/luthier2-story-acceptance.md#sixth-migration-and-skill-review).

For a flute entrance, [WindHiss](../../src/submediant/wind_hiss.py)
includes the signed interaction of hiss and tone. Compare against adding
their powers separately. [DryTiming](../../src/submediant/wind_dry.py)
fits pressure and lag from paired attacks and gives each seed equal weight
when estimating a correction. [JetSignature](../../src/submediant/wind_turbulence.py)
extracts early velocity means and RMS values. [JetCorrection](../../src/submediant/wind_forecast.py)
uses those values to estimate timing errors on unfamiliar breaths.
Override `get_wind_hiss_class`, `get_dry_timing_class`,
`get_jet_signature_class` or `get_jet_correction_class` in `WindAcousticsConfig`
to compare implementations. The [archived trials](../inspiration/luthier2-story-acceptance.md#seventh-migration-and-skill-review)
support the energy measurement. None of the forecasts qualified for playback.

When only local velocity projections are available, use
[JetQuadrature.resolve](../../src/submediant/wind_acoustics.py) with
equal window lengths. Each window starts its cosine and sine at phase
zero. Supply the recovered cosine, sine and full prefix RMS speed in
that order to `JetCorrection.fit` with `modal=True`. Use `signed=False`
for log amplitude or `signed=True` for normalized components. Keep the
prefix duration, frequency and sample rate fixed across the fit and
held attacks. [Both historical predictions](../inspiration/luthier2-story-acceptance.md#flute-forecasts)
failed their timing comparisons.

[TravelingBore](../../src/submediant/wind_locking.py) propagates waves in
both directions through unvented cylinders with integral sample delays.
[Virtual Trumpet and Raul Pulsar Ortiz’s synthesizer](../inspiration/luthier2-locking.md)
motivated comparing a prescribed drive against a pressure-responsive mouth.
This observes feedback at 24 kHz. It does not establish sustained pitch
locking or change any equipment default.

## Keyboard and percussion comparisons

For a [piano pedal comparison](../../src/submediant/damper_motion.py),
check repeat readiness with `KeyMotion`, then use `PedalTravel` to turn
pedal strokes into half-depth intervals. Pass the resulting open damper
windows from the piano action to `DamperEnergy.advance`. Keep those
windows fixed while varying `substeps` to separate control timing from
[numerical error](../inspiration/luthier2-keyboard.md).

For overlapping organ keys, supply one [TonewheelBank](../../src/submediant/tonewheel.py)
mix with all contacts on the same sample clock. The two columns separate
the pickup from leakage. For a [feedback pair](../../src/submediant/feedback.py)
keep a separate `OperatorState` per voice and pass it across buffers.
The synchronization option resets oscillator phases on a new attack.

Use [RimContact](../../src/submediant/rim_contact.py) for vertical hi-hat
closure. Both velocities are positive downward. For drumsticks,
[TipFlight](../../src/submediant/stick_motion.py) takes a positive incoming
speed and returns the next impact on a fixed plane. `StickContacts`
retains the command index through repeated bounces. `StickGeometry`
measures the minimum clearance of horizontal shafts during a vertical
stroke and the signed time from head to rim contact. A negative time
means the rim intercepts the shaft first. These are separate idealized
calculations. See the [controls and limits](../inspiration/luthier2-story-acceptance.md#eighth-migration-and-skill-review).

## Replaying instrument behavior

Use the [scope checklist](luthier2-partial-migrations.md) to find the
specific controls each story exercises. A reviewed result can be a
refutation. For example, the pressure model in [RE01](../inspiration/luthier2-jet-growth.md)
predicts which flute edge sounds first but misses its accuracy target.

- [PressureLine](../../src/submediant/wind_excitation.py) accepts a signed
  reflection and input blocks. Use `jet_response` for separate jet and
  bore delays. `WindMode` estimates growth under constant pressure and
  `WindRegister` checks the resulting pressure windows for shorter periods.
- [ValveScattering](../../src/submediant/wind_valve.py) models parallel
  branches. Measure their inlet spectrum before using `ResonancePeaks`
  for interpolation. [WindRadiation](../../src/submediant/wind_radiation.py)
  separates loading at the bell from changes at a distant microphone.
- [HarpMotion](../../src/submediant/harp_motion.py) retains string state
  as a pedal changes tuning. [BoardContact](../../src/submediant/board_contact.py)
  returns force, displacement and velocity for one bass partial.
  [WireMechanics](../../src/submediant/wire_mechanics.py) exposes piano
  winding, bending and axial motion for separate comparisons.
- [BoundedSwitch](../../src/submediant/luthier_fault.py) needs the future
  absolute difference between two rendered histories. It is an offline
  comparison with the cosine fade. [UkuleleSelectionGuard](../../src/submediant/ukulele_selection.py)
  checks an uncalibrated selection against the request, exported candidate
  and native device before replay. A matching slot alone is insufficient.
- [PartialContact](../../src/submediant/string_contact.py) separates energy
  lost to a finger from work supplied by a moving pick. Check the fretting
  hand separately. [ReturningBow](../../src/submediant/bow_motion.py) needs
  grid-aligned contact points so both reflected waves return on sample boundaries.
- [ReedResonator](../../src/submediant/reed_motion.py) carries pressure and
  its integral across plateaus. Use a separate [SplitPort](../../src/submediant/wind_acoustics.py)
  for passive partial openings. A peak shift alone cannot establish register.
- [PedalMotion](../../src/submediant/pedal_motion.py) measures contact from
  the start of travel and samples energy relative to contact. Pass all blocks
  of a phrase to one HandRecovery plan. [KickMotion](../../src/submediant/kick_motion.py)
  uses a prescribed footboard path and a moving drumhead.

### Testing string contact and preview latency

- [PickMotion, FretMotion and FingerMotion](../../src/submediant/pluck_motion.py)
  separate equal-work plucks, the pick state carried across courses, fret
  crossings and work during a linked note. Check bend endpoints even when
  the bend should cause no fret loss.
- [TransverseString](../../src/submediant/string_response.py) separates
  launch direction from pickup position, aperture and travel delay.
  Use [RibbonShear](../../src/submediant/ribbon_shear.py) for imposed
  monotonic strokes. It needs a normal load and a speed per hair band.
- [PianoHammer.sample_contact](../../src/submediant/piano_hammer.py)
  reports force and separation for a selected number of integration
  substeps. The normal playback path still uses four.
- The [playback comparisons](../inspiration/luthier2-story-acceptance.md#twelfth-migration-and-skill-review)
  include every repeat. Inspect the effective budget, changed samples and
  complete edit vector before interpreting elapsed time. The historical
  kit runs used the same settings twice.

## Which config to use

| Purpose | Composition root | Resolved types |
|---|---|---|
| Signal comparison | LuthierConfig | LuthierComparison |
| Dry reference audio | ReferenceVoiceConfig | ReferenceVoices, GrooveProbe |
| Wind mechanics | WindAcousticsConfig | BoreSolver, ReedSolver, JetQuadrature, ImpedanceReader |
| Pulse and register | WindExcitationConfig | PressureLine, WindMode, WindRegister |
| Branches, radiation and contact | AcousticModelConfig | ValveScattering, ResonancePeaks, WindRadiation, BoardContact, SurfaceTravel |
| Course sweeps and fret changes | PluckConfig | PickMotion, FretMotion, FingerMotion |
| Polarization, bridge and hammer | ResponseConfig | TransverseString, MidpointBridge, PianoHammer |
| Shear across hair bands | ShearConfig | RibbonShear |
| Finger and pick | StringContactConfig | PartialContact, FrettingHand |
| Bow returns and travel | BowMotionConfig | ReturningBow, BowMotion, FlexibleRibbon |
| Moving reed | ReedMotionConfig | ProgressiveLay, ReedResonator, ContactImpulse |
| Hi-hat and hand effort | PedalConfig | PedalMotion, HandRecovery |
| Bass drum beater | KickConfig | KickMotion |
| Piano travel and damper losses | DamperConfig | KeyMotion, PedalTravel, DamperEnergy |
| Piano wire | WireConfig | WireMechanics |
| Harp pedal | HarpConfig | HarpMotion |
| Bar contact | MalletConfig | MalletContact |
| Guitar transitions | SwitchConfig | SmoothSwitch, BoundedSwitch |
| Selection replay | UkuleleSelectionConfig | UkuleleSelectionGuard |
| Mode tracking | FamilyCandidateConfig | ModalAlignment |
| Paired pressure and jet observations | FeedbackMeterConfig | FeedbackMeter, ModeWindow, FeedbackCorrection, WaveSeparator |
| Held forces, modal footprints and scattering | ModalPortsConfig | HeldMidpoint, PlateContact, DelayLattice |
| Phase slope with spectral nulls | DispersionConfig | DispersionMeter |
| Aligned attack and tail measurements | SpectralDistanceConfig | SpectralDistance |
| Circuit memory and scanner taps | CircuitConfig | SeriesCircuit, TapScanner, CapacitorBank |
| Physical pluck position | SaddleConfig | SaddleControl |
| Directed loads, wear transitions and delay state | ContactHistoryConfig | Attachment (value), DrivenResponse, DelayFactory |
| Flute timing | WindAcousticsConfig | JetClock, JetTransit, WindEnvelope, EnergyCrossing, RampCurve |
| Flute onset diagnostics | WindAcousticsConfig | WindHiss, DryTiming, JetSignature, JetCorrection |
| Bow and pipe measurements | AcousticModelConfig | SplitBow, PipeBoundary, StationaryEnvelope, TravelingBore |
| Player motion | PlayerReachConfig | LimbPlanner, StraightReach, StickPreparation |
| Reference identity and preparation | ProvenanceConfig | ReferenceLedger, CapturePreparation |
| Flute opening and end correction | BoundaryConfig | FluteResponse |
| Modal residues at prescribed poles | OutletConfig | ModalSeparation |
| Observation filter transfer | FilterTransferConfig | FilterTransfer |
| Contact timing and mallets | LimbMotionConfig | ContactClock, ContactDamping, GripMotion, SectionMotion |
| Snare and plate transfer | TransferConfig | WireCoupling, PlateTransfer |
| Shared air and reed clearance | SupplyConfig | WindSupply, FreeReed |
| Slide motion and articulation | WindMotionConfig | SlidePackets, WindControls |
| Organ rotation | TonewheelConfig | TonewheelBank |
| Two-operator synthesis | FeedbackConfig | OperatorPair |
| Hi-hat impact | RimContactConfig | RimContact |
| Drumstick motion | StickMotionConfig | TipFlight, StickContacts, StickGeometry |
| Compact bar playback | CompactBarsConfig | XylophoneKernelProvider |
| Short plate blocks | ShortPlateConfig | AcousticPreparation |
| Guitar calibration | FamilyModelerConfig in luthier_family_modeler | PhysicalModeler, GuitarModelingAdapter |
| Physical guitar or portable bar model | FamilyCandidateConfig | GuitarCandidateFactory, FamilyDesigner |
| Piano, Cedar and bowed studio sessions | FamilyEquipmentConfig | PianoFactory, CedarFactory, ContactNoiseFactory |
| Room authoring | PerformanceRoomConfig | PerformanceRoom, RoomCaptureCompiler |

Each config owns pyiv bindings. Override a typed hook on a subclass and create
a fresh config per session. Keep the injector at the composition boundary.
Designs are immutable. Playback state belongs to each invocation.

## Design a comparison

Start with the [experiment stories](../requirements/stories/luthier2-experiments.md).
Write down the decision, controls and threshold before measuring. Keep the
trial grid, scoring rule and verdict in the story and linked evidence. Only
reusable models, measurements and playback behavior belong in the package.
Use `luthier list --json` and `luthier compare --help` for current commands.

For example, resolve the dry reference renderer once per session and pass
it to the consumer through its constructor. Each call returns one second of
audio. The string number is explicit so that equal pitches can use different
courses.

```python
from pyiv import get_injector
from submediant.luthier_reference_config import ReferenceVoiceConfig
from submediant.luthier_reference_voices import ReferenceVoices

voices = get_injector(ReferenceVoiceConfig()).inject(ReferenceVoices)
first = voices.pluck(52, .6, 1)
second = voices.pluck(52, .6, 2)
```

Check the actual service and settings used during rendering before scoring.
A config override alone cannot establish that playback used it. In a config
with multiple bases, call `super().configure()` so the other owners register
their bindings. See the [plate control correction](../inspiration/luthier2-playback-fidelity.md).

## Configure a studio

```python
from submediant import EquipmentStudio
from submediant.luthier_contact import ContactResolution
from submediant.luthier_equipment import FamilyEquipmentConfig
from submediant.luthier_strings import GuitarAssembly, InstrumentCondition


class Workshop(FamilyEquipmentConfig):
    def get_guitar_assembly(self):
        return GuitarAssembly(preview_modes=12,
                              condition=InstrumentCondition(seed=17, loss=.5))

    def get_contact_resolution(self):
        return ContactResolution(factor=4, lowpass=False)


def session(studio, song, binding):
    return EquipmentStudio(studio, Workshop).session(song, binding)
```

- **Cedar** uses the existing SixStringCedarElectricDefinition. Saddle position
  and width stay fixed in open-length units. An aperture beyond the stopped
  string is rejected. Ordinary plucks and discrete fret changes are supported.
  Bends and slides still use the default studio. The shared network adds a
  velocity observation to the existing sympathetic channel. The calibrated
  dry partials remain independent. The bridge accepts at most 128 plucks and
  12 seconds including tails. Its pluck scale and pickup gain are hypotheses.
- **Piano** uses PianoHammer, register scaling, unison impedance and the
  existing action. Explicit midpoint operates at 2, 4, 8 or 16 times the
  native 24 kHz rate. The optional causal FIR adds eight output frames of
  group delay and retains sixteen additional force bins. Reflected contact
  stays on the native solver. H01 covers only unshifted reflection-free
  default felt, fourfold integration and no FIR.
- **Bowed strings** retain the original harmonic generator. RosinContact
  modulates the contact channel using a bristle displacement, an effective
  torsional admittance and cooling between contacts. Stroke siblings can
  share a normal load through RibbonLoad. Pressure and speed are authored
  proxies. This is a contact texture experiment, not a solved bow/string
  stick-slip oscillator. Override get_bow_surface, get_rosin_contact_class
  or get_ribbon_load_class to isolate each mechanism.
- **Room selection** is a separate authoring operation. Resolve PerformanceRoom
  from PerformanceRoomConfig and call `compile(template, scene, notes, lively)`
  with two compatible RoomAcoustics treatments. Median spacing of distinct
  nonzero onsets interpolates between them over 0.1–1 s. RoomCaptureCompiler
  then owns propagation. Dry instrument definitions remain unchanged.

## Measure a mechanical assembly

```python
from pyiv import get_injector
from submediant.luthier_bridge import BridgeString, Soundboard
from submediant.luthier_design import FamilyDesigner
from submediant.luthier_family_config import FamilyCandidateConfig
from submediant.luthier_geometry_body import CoupledBodyGeometry
from submediant.piano_equipment import load_piano_profile

designer = get_injector(FamilyCandidateConfig()).inject(FamilyDesigner)
scale = load_piano_profile().action.string_scale
design = designer.piano(scale, (40, 60, 90), Soundboard(), preview_modes=8)
mobility = design.system.mobility(262.)
body = designer.bowed(CoupledBodyGeometry(),
                      (BridgeString(196., .2), BridgeString(294., .8)))
```

BridgeAssembler couples two transverse string directions to a ribbed
orthotropic plate and vented air mass. Physical pin interpolation and mode
reduction are independent controls. The exact linear transition assumes
piecewise constant force. Fret changes alter stiffness at fixed coordinates
and can perform work. The preview keeps its initial mass-orthonormal basis
throughout a performance. An initially omitted resonance can become important.
Compare full and reduced designs at each relevant frequency.

Piano assembly uses one effective wire per key and optional longitudinal
coordinates estimated from axial wave speed. Omitted frequencies above 10 kHz
are reported by key. The supplied Soundboard is a design hypothesis. Bowed
assembly uses the native geometry's top, back, post and aperture coordinates.
Its final port is volume flow per applied force for the string-drive columns.
Both assemblies are mechanical measurement paths. Studio piano and bowed
playback retain their existing radiation models.

For mallets, `designer.bars(model, condition, preview_modes=3)` derives a
portable SonicModel. The request hash survives and the qualification records
the parent identity. The preview ranks modes by squared amplitude times T60.
An unchanged full model is returned by identity. Tuning, loss, contact time
and structural shifts are deterministic. Noise requires a separate observer.
No seeded defect is a measured material property.

## Credit and implementation boundaries

Consult the [project and reference register](../inspiration/luthier2-sources.md)
for project revisions, findings, gaps and reference data. The
[family review](../inspiration/luthier2-review.md) ranks proposed experiments.
The table below covers mechanisms already explored in Submediant.

The implementations use Submediant types and independently written numerical
code. No upstream source, assets, recordings or binary dependencies are bundled.
The links pin the reviewed revisions and credit the ideas used.

| Upstream project | Ideas used here | Local owner |
|---|---|---|
| [FrankenSim, Jeffrey Emanuel](https://github.com/Dicklesworthstone/frankensim/tree/f6740452b0c1927cbb09e7e4bc737a95286c3ca8) | Shared unplayed strings, support loading, component provenance | MechanicalSystem, RibbonLoad, BridgeDesign, Attachment |
| [Resonant Grand, cyrcule / Nefoxya](https://github.com/cyrcule/ResonantGand/tree/1f0ba8f7daed7e1bf708101642479e5c3047859d) | Sparse bridge ports, rib reinforcement, axial motion, reduced fidelity | BridgeAssembler, FamilyDesigner |
| [PMS, xirtus](https://github.com/xirtus/pms/tree/e788369a3627d0229de073af0173968975e3efc7) | Seeded condition domains and friction history | InstrumentCondition, RosinContact, DrivenResponse |
| [Pajupilli, jyrkialakuijala](https://github.com/jyrkialakuijala/pajupilli/tree/066976b4340ef19eb4c53dccdb098b36f41644bf) | Directional motion, fixed hardware, contextual rooms | GuitarBridge, SaddlePickup, SaddleControl, PerformanceRoom |
| [DustyTable, aike](https://github.com/aike/DustyTable/tree/95db756f1563b50ee120641cd7686458130ffbd2) | Local mechanical oversampling and decimation | HammerContact |

At these revisions DustyTable and Resonant Grand have MIT notices and
Pajupilli has an Apache 2.0 notice. FrankenSim has an additional restrictive
rider. PMS declares MIT OR Apache-2.0 in its Cargo.toml. Attribution is not
permission to import implementations. Review exact reuse terms before any
future transfer of code, data or assets.

## Bridge and contact options

To use the experimental implementations in a session, override their typed
factory hooks. The normal configuration still selects uniform pin masses,
linear interpolation and the original contact path.

```python
from submediant.luthier_contact import ContactResolution
from submediant.luthier_decimation import EquirippleContact
from submediant.luthier_equipment import FamilyEquipmentConfig
from submediant.luthier_sparse_bridge import MomentBridge


class SparseWorkshop(FamilyEquipmentConfig):
    def get_bridge_assembler_class(self):
        return MomentBridge

    def get_hammer_contact_class(self):
        return EquirippleContact

    def get_contact_resolution(self):
        return ContactResolution(factor=4, lowpass=True)
```

MomentBridge approximates the first six spatial moments and total mass of
the dense 64-pin distribution when enough pins are present. Local cubic
interpolation uses four neighboring stations. Two or three pins retain
linear interpolation. EquirippleContact uses a symmetric FIR before the
existing force average. Its protected band ends at 8 kHz, its rejection
band begins at 14 kHz, and the transition includes the 12 kHz output
Nyquist frequency. C01 makes no assertion about the transition band.

[See the paired results and limits](../inspiration/luthier2-experiments.md).

## Bow surface memory

[PMS bowed string](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/bowed_string.rs#L625)
inspired frictional heating and cooling during lift. Submediant's
`ExponentialRosin` integrates sticking force under prescribed motion
in the existing contact noise channel. It leaves the tonal source alone.
The [study log](../inspiration/luthier2-experiments.md) explains the
first grid's resolution limit and the S02 decision rule.

Select the solver in an opt-in equipment session through the contact hook.

```python
from submediant.luthier_equipment import FamilyEquipmentConfig
from submediant.luthier_rosin import ExponentialRosin


class BowWorkshop(FamilyEquipmentConfig):
    def get_rosin_contact_class(self):
        return ExponentialRosin
```

## Flexible ribbon

The [FrankenSim multi-contact concept](../inspiration/luthier2-experiments.md)
motivated shared bow loading. The flexible ribbon uses a local
Submediant spring network. No upstream solver or data is required.

For equipment, override `FamilyEquipmentConfig.get_ribbon_load_class` to
return `FlexibleRibbon` from `submediant.luthier_ribbon`. Override
`get_ribbon_compliance` to supply a `RibbonCompliance` value. The contact
channel uses the mean of the two clipped pressure curves as the shared
load, treating unit pressure as 1 N. Playback assumes equal gaps on
adjacent double stops and keeps the single-string path. Larger groups and
nonzero clearances are mechanical studies only. The default equipment
retains the existing pressure treatment.

## Finite-width reinforcement

[Resonant Grand](https://github.com/cyrcule/ResonantGand/tree/1f0ba8f7daed7e1bf708101642479e5c3047859d)
motivated localized soundboard reinforcement. Submediant's
`FiniteWidthBridge` integrates the width of a single uniform longitudinal
rib in the existing plate basis. A nonzero rib must fit inside the panel.
To select it in Cedar, override `FamilyEquipmentConfig.get_bridge_assembler_class`
to return `FiniteWidthBridge` from `submediant.luthier_panel`.
This selection retains the standard pin masses and interpolation.

## Scheduled component faults

[PMS wear](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/wear.rs)
inspired separate, seeded tuning, loss, exciter, rattle and structural
controls. The fault bank supports a single absolute-frame transition between two
`InstrumentCondition` values on the family guitar candidate. The
[90% reduction hypothesis failed](../inspiration/luthier2-experiments.md).
The default factory is unchanged. Two endpoint banks cost extra work
and preserve separate histories. A change can bring in a previously
excited tail. This is an observation crossfade, with no continuous change
of an individual mechanical state or extension to Cedar equipment.

```python
from submediant.luthier_fault import FaultCandidateConfig, FaultChange
from submediant.luthier_strings import InstrumentCondition


class ScheduledWear(FaultCandidateConfig):
    def get_fault_change(self):
        return FaultChange(InstrumentCondition(seed=17, loss=.8), start=601, duration=480)
```

Use the initial condition in `get_guitar_assembly` and the target above.
`FaultCandidateConfig.get_fault_switch_class` selects the transition law.
The default cosine transition reaches the target at `start + duration`.

## Room selection with grouped attacks

[Pajupilli's band room](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/bandroom.cc#L86)
uses performance clues to blend room presets. Submediant's `GroupedRoom`
keeps the existing two authored acoustic treatments and changes only
the onset list used to interpolate them. It groups distinct voices within
30 ms of the first onset. When fewer than two groups remain it falls
back to the original selector. The original requirement for at least two
distinct audible onset times still applies. This heuristic can group
separate rapid events. Select it explicitly through the capture config.

```python
from submediant.luthier_equipment import PerformanceRoomConfig
from submediant.luthier_room import GroupedRoom


class SpreadAttackRoom(PerformanceRoomConfig):
    def get_performance_room_class(self):
        return GroupedRoom
```

## Foundation studies

The [experiment stories](../requirements/stories/luthier2-experiments.md)
link each investigation to the historical source, protocol and results.
Run archived commands in the pinned worktree. The batch notes below use
command names from their respective revisions.

## Batch skill reviews

At the end of each batch, record the base, commands checked, the failure that changed the evaluation and the skills reviewed. Include a decision for each affected workflow, even if the existing guidance still fits. Keep command details in the [study index](#foundation-studies) and link the evidence in the [plan](../inspiration/luthier2-plan.md#review-skills-after-each-batch).

### Batch eight

Base `e5f0fa7`. Checked all five new commands in the native inventory, exercised both report stages and compared their digests with the records above. The CLI rejected the unsupported `curvature-study --reference` flag. Use `--baseline` for paired reports and distinct, unused `--output` paths. The existing discovery and replay workflow remains appropriate.

* **Luthier modeling.** Add a discovery link to this index in the existing skill. RE05 demonstrates why a new timing model needs both the original comparator and a simple alternative trained on the same observations. Freeze each subgroup gate before capture. Preserve absolute errors, paired differences, direction mistakes and ties alongside the pooled result. Keep the inspected subgroup as development data next time.
* **Evaluation.** RE06 shows how a failed ratio can motivate a feasibility check. Bound what is possible under the same time and increment budget before attributing failure to a solver. Report lookahead and state requirements. A measurement-only improvement cannot establish a live playback improvement.
* **Equipment studio and physics parent extraction.** Retain current procedures. The movement studies consume prescribed gestures and test feasibility or local mechanical effects. They supply neither human calibration nor a new exported equipment contract. Revisit these skills when a gesture enters the performance API or a shared stateful implementation is extracted.

### Batch nine

Base `0a35645`. Reviewed [Luthier modeling](../../.cursor/skills/luthier-modeling/SKILL.md), equipment studio and physics parent extraction. The five commands above are discoverable through the existing skill link. Keep the skill entry points and playback guidance unchanged. No reusable parent or playback device was promoted. The following additions belong in the study guide.

* **Follow the evidence chain.** For RE08, preserve the initial keyboard report and its failure. The refinement takes the first paired report as input. The live command rejected `--refine` without `--baseline` and wrote nothing. Never substitute a regenerated report from a different measurement version.
* **Separate uncertainty sources.** On XA20 an estimate can land inside the sample bracket by construction. Check known analytical crossings as well. Report the range over window phases alongside local precision, and never read a threshold difference as a propagation delay.
* **Test where a mechanism adds information.** At RE07 calibration knots the two-seed pressure and lag medians sum to the output median. Validate between knots and preserve each matched control. A failed subgroup still counts when the pooled score looks favorable.

These are workflow observations from the report replays. No behavioral skill revision or isolated skill evaluation is claimed.

### Batch ten

Reviewed [Luthier modeling](../../.cursor/skills/luthier-modeling/SKILL.md), [equipment studio development](../../.cursor/skills/equipment-studio-development/SKILL.md) and [physics parent extraction](../../.cursor/skills/physics-parent-extraction/SKILL.md) against the five commands added from base `494185c`. All five appeared in the command list. The modeling skill already links here. Keep the evaluation guidance in this guide. The studies introduce no playback settings or shared production parent.

* **Check analytical zeros.** At P62a an apparent gain was smaller than numerical resolution. Preserve the original comparison, derive the null independently and inject a known perturbation. RE10 rejected a missing paired report before writing output.
* **Test prediction separately from reconstruction.** XA21 uses a measured residual. RE09 must predict it from training pairs alone. Verify disjoint seeds, keep dry and long-edge controls fixed, and compare both with and without the signed term.
* **Label player assumptions.** Report the actual pedal contact frame alongside the command. For prescribed hand recovery and finger excitation, state the assumed schedule and work before interpreting movement or string energy.

These checks cover study replay. No isolated skill evaluation or behavioral skill change was made.

### Batch eleven

Reviewed [Luthier modeling](../../.cursor/skills/luthier-modeling/SKILL.md), [physics parent extraction](../../.cursor/skills/physics-parent-extraction/SKILL.md) and [equipment studio development](../../.cursor/skills/equipment-studio-development/SKILL.md) against base `134cd57`. All six new commands appeared as native in the installed inventory. Help worked and each paired report reproduced byte for byte. Passing an XA22 baseline to RE13 failed before publication. Keep the existing skill links. These are study procedures with no shared production parent or equipment changes. No behavioral skill revision or isolated skill evaluation was performed.

* **Test the observation separately.** XS07 retains energy through a pickup null. XK05 produces a doubled frequency with or without axial work. Compare the measured channel with energy and reaction forces before inferring a loss or coupling mechanism.
* **Distinguish documentation from measurements.** REF09 verifies bibliographic leads. Label every coefficient adopted for a synthetic check and keep source rights and primary measurements open until inspected.
* **Preserve the independent sample.** A model that looks better during a different intervention needs a fresh test. Report historical and new errors separately alongside pooled metrics. For RE13 require both new and pooled success. Observed pressure is reserved for diagnosis.
* **Check player and instrument geometry separately.** MOVE22 uses prescribed grip limits. XK12 changes the lateral impact and sensor independently. Report infeasible travel separately from the simulated vibration.

### Batch twelve

Reviewed [Luthier modeling](../../.cursor/skills/luthier-modeling/SKILL.md), [equipment studio development](../../.cursor/skills/equipment-studio-development/SKILL.md) and [physics parent extraction](../../.cursor/skills/physics-parent-extraction/SKILL.md) on base `af8e8c6`. Keep the current skill entry points. The existing lifecycle and evidence rules apply. All three new commands were discoverable in the installed wheel, displayed help and reproduced their Linux source reports byte for byte. A wrong ZIP failed before publication. No behavioral skill change or isolated skill evaluation was made.

* **Drain the stream.** Verify completion after the last output, then repeat from fresh state. The keyboard failure occurred during disposal even when all samples had already arrived. Compare whole and partitioned output at two sizes. Report bitwise, absolute and PCM errors separately.
* **Pin generated inputs.** Rebuilding a host from the same commit can yield a different board table. Hash generated inputs and capture the numerical environment including thread counts. For REF13 keep new raw identities distinct. Only the original private ZIP qualifies as the archived calibration.
* **Separate observation and forecast.** XA23 validates an internal jet prefix and shuffled controls. Keep the six development grids out of future validation. Report shared code, data and citation ancestry separately when selecting an independent comparison from the [inventory](../inspiration/luthier2-comparison-inventory.md).

### Batch thirteen

Reviewed Luthier modeling, equipment studio and physics parent extraction. Existing guidance separates observation from mechanics and requires evidence before reuse. Updated this command index without changing skill behavior or running an isolated skill evaluation. Keep calibration and holdouts distinct, report shuffled controls for prediction and count changed PCM samples before interpreting relative edit error. Synthetic pressure tests cannot supply empirical coefficients.

The installed Linux wheel exposed all four commands, rejected an incorrect archive digest and matched source paired reports for each reference, jet and reed run byte for byte. Playback timing varied. Audio evidence and verdicts matched.

### Batch fourteen

Reviewed Luthier modeling, DI ownership, equipment studio development, studio development and physics parent extraction on `f83f0a8`. Existing skill guidance already requires frozen evidence, injected implementations and separate observation and mechanical stages. Updated this command guide and retained skill behavior. No isolated skill evaluation or playback promotion.

* Trace the injected implementation. FamilyGuitarBank resolves the hardware for each course after the generic compiler runs. Measure before quantization and count PCM changes separately. A zero edit norm makes relative error undefined.
* Preserve both original-filter and dry controls. A synthetic estimator pass cannot establish transfer. Keep known-pole agreement distinct from finding poles. Keep correct phase measurement distinct from forecasting onset.
* Check [archival partitions](../inspiration/luthier2-legacy-evidence.md) across protocols as well as within one study. A second microphone on one hit or another study of the same keys cannot supply new independent takes.

The installed Linux wheel exposed help for all six commands, rejected an incompatible baseline without publication and reproduced the five deterministic paired reports byte for byte. Playback times varied. The audio evidence and verdicts matched.

### Batch fifteen · flute measurement

Reviewed modeling, user stories, acceptance, studio and DI guidance for
[XA25](../inspiration/luthier2-bore-return.md). Existing rules cover
synchronized references, substitutions and new requirement-linked
stories. No skill procedure changed. Independent review prompted checks
of absolute gain, RMS, sample rate and projection frequency in addition
to phase. Keep the two pressure and velocity floors in their own units.
Playback and the historical archive inventory are unchanged.

For [RE25 and RE26](../inspiration/luthier2-joint-forecast.md) the same
modeling and acceptance rules cover a frozen baseline, disjoint trials
and adverse provider substitution. No new skill procedure is needed.
Keep pre-change predictions in the acceptance observations and compare
each aim separately. A successful replay can reproduce a refutation.

### Batch fifteen · shared numerical controls

Reviewed the modeling, studio, DI, story and acceptance skills against
[the closeout](../inspiration/luthier2-batches.md#batch-15-closeout).
The controls extend existing operations. No change to the authoring
procedure, public playback defaults or current skill requirements.
Keep timing as an archived observation with actual execution settings.
Run fresh audio comparisons separately. Use full chronological motion
for contact and mute checks, including inactive intervals. For spectral
measurements hold the sample support and sign fixed, and compare the
attack and quiet decay independently. Rejection does not establish
audibility. Run the adverse providers in test_modal_ports,
test_spectral_distance, test_circuit_response and test_contact_history
before treating a new measurement as reliable. No skill effectiveness
or hardware-independent timing result is claimed. Checked `luthier list --json`,
`luthier compare --help` and rejection of missing comparison inputs.
No new command was added. For the additional comparisons, mask unresolved
phase bins and check effective pluck coordinates in metres before scoring.
Retain the limits of the external measurements with the replay revision.

### Batch sixteen · brass, probes and bore geometry

Reviewed the modeling, DI, studio, story and acceptance skills against
[batch 16](../inspiration/luthier2-batches.md#batch-16-closeout).
The existing rules cover these opt-in measurements and frozen controls.
No new authoring procedure, playback preset or public CLI was introduced.
Checked installed `luthier list --json`, `luthier compare --help` and
missing arguments. Run test_pressure_analysis, test_bore_geometry,
test_vent_response and test_brass_attack for provider substitutions.

| Owner | Mechanism, upstream revisions and limits |
|---|---|
| BoreGeometryConfig | [SlideGuide, Gabriel’s Horn and OpenWInD](../inspiration/luthier2-bore-controls.md) supply exponential flare, mixed aperture and stepped-column controls. Keep radii distinct from diameters. |
| BrassAttackConfig | [Openhorn and Brazz](../inspiration/luthier2-brass-starts.md) motivate attack metering, reduced voices and transport. Preserve failed high-band comparisons. |
| VentConfig | [Chimera Brass, cppBrass and Trombolese](../inspiration/luthier2-vent-controls.md) motivate loop switching, grid probes and register tests. A quiet spectral maximum cannot establish sustained oscillation. |
| PressureConfig | [PMS, Hopkins, PeakPickingTools and ImpedanceCalculation](../inspiration/luthier2-pressure-controls.md) motivate analytical lip, complex identification and calibration tests. [Pajupilli](../inspiration/luthier2-wave-retry.md) tests curvature correction. Require matched temporal support before using its return phase. |

Keep the [project revisions](../inspiration/luthier2-sources.md) and
independent controls with any reuse. No skill effectiveness claim.

### Batch seventeen · woodwind networks

Reviewed Luthier modeling, DI ownership, studio, story and acceptance
skills against the [batch 17 results](../inspiration/luthier2-batches.md#batch-17-closeout).
The existing freeze, negative control and substitution procedures apply.
No CLI or studio defaults changed. These measurements remain opt-in.
Checked the installed `luthier list --json`, `luthier compare --help`,
missing inputs and fresh playback. No new skill procedure was required.

| Config | Provider scope and source revisions |
|---|---|
| HoleNetworkConfig | [ACMT](../inspiration/luthier2-hole-network.md) motivates grid junctions, boundary losses and mutual radiation. Preserve the host's foot direction separately from reciprocal operation. |
| ReedMotionConfig | [ClarinetModelling and blade contact](../inspiration/luthier2-reed-motion.md) distinguish tongue release, breath modulation, swept flow and impact. Check both motion and radiated level. |
| RegisterTracksConfig | [Trombolese](../inspiration/luthier2-register-tracks.md) motivates frequency response, breath and persistence measurements. Check late energy before naming a register. |
| DuctConfig | [Dickens, Planton, Yvhann and Dizi Modeler](../inspiration/luthier2-duct-studies.md) motivate pressure fields, filter delay and post versus reciprocal membrane response. Preserve the geometric units and steady-state floor. |
| PressureConfig and FeedbackMeterConfig | [Pajupilli](../inspiration/luthier2-face-clock.md) motivates common observation windows. Require separate [held onset tests](../inspiration/luthier2-incoming-forecast.md) before using a calibrated return as a predictor. |

Use test_duct_response, test_reed_motion, test_hole_network,
test_register_tracks and test_feedback_forecast for adverse provider
checks. The [source inventory](../inspiration/luthier2-comparison-inventory.md)
retains restrictions on upstream reuse.

### Batch eighteen · piano contact and support

Reviewed modeling, user story, acceptance, DI and studio skills against
[batch 18](../inspiration/luthier2-batches.md#batch-18-closeout).
Added navigation to this review from the modeling skill. The existing
experiment workflow applies. No new public CLI, preset or playback
default. Checked installed `luthier list --json`, `luthier compare --help`,
rejection of missing comparison inputs and fresh cross-family playback.

| Owner | Source, mechanism and scope |
|---|---|
| UnisonWorkConfig | [Resonant Grand](../inspiration/luthier2-unison-work.md) motivates coupled hammer and wire states. Preserve bridge work on skipped wires and return velocity on restrike. [unsampled-piano and Open Grand](../inspiration/luthier2-winding-probes.md) supply separate keyboard and winding models. Keep the flexible frequency distinct from the first stiff partial. |
| FeltContactConfig | [qiano and Tao](../inspiration/luthier2-felt-contact.md) separate escape, rate sensitivity and collision count. Report transferred work alongside width, loop area and rebound. A spatial average alone does not predict the coupled force spectrum. |
| PianoSupportConfig | [fan455 and DustyTable](../inspiration/luthier2-piano-support.md) motivate tag-specific shear assembly and speed-dependent stop impulses. Validate integrated mass at each layer and distinguish the mechanical source from housing radiation. |
| PartialMotionConfig | [DDSP-Piano, Magenta and forte](../inspiration/luthier2-piano-partials.md) supply stretch, oscillator and piezo references. Check drift and damping separately on withheld keys. A small fitted residual does not qualify a decay estimate. |

Use test_unison_work, test_felt_contact, test_piano_support and
test_partial_motion to check injected alternatives. The reports link
pinned inputs and independent comparisons. No skill effectiveness
or physical instrument calibration is claimed.

### Batch nineteen · electric and plucked strings

Reviewed modeling, DI, user story, acceptance test and studio guidance
against [batch 19](../inspiration/luthier2-batches.md#batch-19-closeout).
The existing skills cover provider substitution, counterexamples and
pinned replay. Keep them unchanged. These probes add no CLI commands,
installed instruments or playback defaults. Checked the installed
`luthier list --json`, `luthier compare --help`, rejection of missing
comparison arguments, 15 new stories and fresh cross-family playback.

| Owner | Evaluation guidance |
|---|---|
| TineResponseConfig | [Tine motion](../inspiration/luthier2-tine-response.md) requires a pre-pickup signal. Hold out strike strengths after fitting gain and separate filter phase from delay. |
| PickupObservationConfig, WireConfig, CircuitConfig and PluckConfig | [Pickup observations](../inspiration/luthier2-pickup-observations.md) need fixed motion, independent channel and path controls, and a clear distinction between lattice data and weighed strings. |
| PluckTransferConfig | [Pluck transfer](../inspiration/luthier2-pluck-transfer.md) needs a second hand position to recover missing harmonics. Report any shared null. |
| StringReleaseConfig | [String release](../inspiration/luthier2-string-release.md) separates control commands from rendered decay. Keep the small centroid changes and signed impulses visible. |

Run test_tine_response, test_pickup_observation, test_pluck_transfer
and test_string_release to exercise adverse injected alternatives.

### Batch twenty · bowed strings

Reviewed modeling, DI, user story, acceptance test and studio guidance
against [batch 20](../inspiration/luthier2-batches.md#batch-20-closeout).
The existing rules cover bounded numerical claims, substitution and
refutations. No skill revision, public command or playback default changed.
Checked installed `luthier list --json` and `luthier compare --help`,
missing-input rejection, all 14 installed stories and fresh playback.

| Owner | Evaluation guidance |
|---|---|
| BowRecoveryConfig | [Recovery](../inspiration/luthier2-bow-recovery.md) needs both a residual bound and an iteration budget. Match first-stroke work and heat before varying rest. |
| BowReturnConfig | [End returns](../inspiration/luthier2-bow-return.md) require independent termination controls. Record normalized pressure separately from force. |
| BowSpatialConfig | [Spatial checks](../inspiration/luthier2-bow-spatial.md) need a withheld trajectory, both moving axes and a stated pressure approximation. |
| CelloMotionConfig | [Cello checks](../inspiration/luthier2-cello-motion.md) observe the tap read, driver work after lift and individual bursts. A moving amplitude maximum alone cannot establish a wolf. |

Use test_bow_recovery, test_bow_return, test_bow_spatial and
test_cello_motion for adverse provider and boundary checks.

### Batch twenty-one · loading and coupled strings

Reviewed modeling, DI, user story, acceptance test and studio guidance
against [batch 21](../inspiration/luthier2-batches.md#batch-21-closeout).
The existing workflow covers independent numerical controls, pinned hosts,
scope corrections and injected alternatives. Skills remain unchanged.
Checked installed `luthier list --json` and `luthier compare --help`,
missing-input rejection, all 16 new installed stories and fresh playback.
These offline probes leave playback defaults and public commands unchanged.

| Owner | Evaluation guidance |
|---|---|
| BridgeLoadingConfig | [Loading and mute](../inspiration/luthier2-bridge-loading.md) require both pole frequencies and damping. Separate observation gain from the bank activity clock. |
| LoopPhaseConfig | [Loop tuning](../inspiration/luthier2-loop-phase.md) needs measured partial stretch after pitch correction and complete round-trip attenuation for decay. |
| CourseMotionConfig | [Course motion](../inspiration/luthier2-course-motion.md) separates retuning work from contact, initial cancellation from beating and each string's bridge state. |
| StringFeedbackConfig | [Feedback](../inspiration/luthier2-string-feedback.md) requires a matched-level output control. Count protective resets independently of hysteresis and vary integration step independently of drive phase. |

Use test_bridge_loading, test_loop_phase, test_course_motion and
test_string_feedback to check adverse substitutions.

### Batch twenty-two · bars and struck resonators

Reviewed modeling, DI, user story, acceptance test and studio guidance
against [batch 22](../inspiration/luthier2-batches.md#batch-22-closeout).
Keep existing skills. Their rules already distinguish numerical controls
from independent physical validation and require injected replacements.
Checked the installed `luthier list --json` and `luthier compare --help`,
missing-input rejection, 15 installed stages and fresh playback.
No equipment defaults or public commands changed.

| Owner | Evaluation guidance |
|---|---|
| BarBendingConfig | [Bars and plates](../inspiration/luthier2-bar-bending.md) require pitch matching and independent grid refinement. Score every held mode and distinguish orientation from shape identity. |
| BarImpactConfig | [Mallet studies](../inspiration/luthier2-bar-impact.md) compare impulse-matched spectra while retaining the unscaled restrike response. |
| BoxResponseConfig | [Apertures and bells](../inspiration/luthier2-box-response.md) require a mechanical observation beneath matched sidebands. Keep strike labels independent of the method under test. |
| GongMotionConfig | [Gong and pan](../inspiration/luthier2-gong-motion.md) require input work, energy drift and a disconnected upper mode. Equal impulse can change launch energy. |

Use test_bar_bending, test_bar_impact, test_box_response and
test_gong_motion for provider substitution and boundary checks.

### Batch twenty-three · drums and cymbals

Reviewed modeling, DI, user story, acceptance and studio guidance
against [batch 23](../inspiration/luthier2-batches.md#batch-23-closeout).
The existing skills already require control qualification before
implementation, negative controls and preserved counterexamples.
Keep the skills and public workflow unchanged. Checked installed
`luthier list --json` and `luthier compare --help`, rejection of missing
comparison inputs, all 17 new installed stories and fresh playback.
The providers are offline research tools. Playback defaults did not change.

| Owner | Evaluation guidance |
|---|---|
| HeadWaveConfig | [Head modes](../inspiration/luthier2-head-waves.md) require independent mesh and air checks. Increase the reference extent when the cutoff still intersects its last row. |
| DrumDriveConfig | [Kick and snare](../inspiration/luthier2-drum-drive.md) need early and late pitch estimates, separate port work and the missed long-stroke threshold. |
| CymbalMotionConfig | [Grip and motion](../inspiration/luthier2-cymbal-motion.md) need mode-specific loss, separate wash and contact arc measurements and step refinement by force law. |
| PalmMotionConfig | [Off-grid contact](../inspiration/luthier2-palm-motion.md) needs matching velocity and force weights. Separate palm rotation from area, force and filter changes. |

Run test_head_waves, test_drum_drive, test_cymbal_motion and
test_palm_motion for boundary cases and adverse provider substitutions.

### Batch twenty-four · hand percussion and contact timing

Reviewed the modeling, DI, acceptance, user story and studio skills
against [batch 24](../inspiration/luthier2-batches.md#batch-24-closeout).
Existing guidance covers the frozen controls, injected replacements and
the distinction between an upstream recording and a reduced simulation.
The acceptance check catches ambiguous operations, as seen when a cowbell
action shared the cymbal action name. No skill or workflow change needed.
Checked installed CLI discovery, missing-input rejection, fresh playback
and ten installed stories. These research providers leave playback unchanged.

| Owner and source | Scope and replay control |
|---|---|
| GripCavityConfig · Pajupilli 066976b4340e and FM1 Fimba 16acfea57c74 | [Grip and cavity](../inspiration/luthier2-grip-cavity.md) studies use equal energy, pressure release and a solid board. Compare only the driven left body against Fimba. |
| GrainMotionConfig · Pajupilli 066976b4340e and STK 6aacd357d762 | [Grain motion](../inspiration/luthier2-grain-motion.md) matches event count and holds shell tuning fixed. |
| HeadWaveConfig · Bing Bong 59fe2a46a1b4 | [Phase readout](../inspiration/luthier2-carrier.md) requires known modulation and complex samples. |
| ReedPortsConfig · Moan 9019bcb0ac50, Sheng f4885093cca8 and Pajupilli 066976b4340e | [Reed ports](../inspiration/luthier2-reed-ports.md) separate pickup conversion, slot loading and a small-signal onset estimate. |

Run `python -m unittest test_grip_cavity test_grain_motion test_phase_readout test_reed_ports`
with `PYTHONPATH=src:tests` for adverse controls and boundary checks.

### Batch twenty-five · air supply and voice

Reviewed modeling, DI, user story, acceptance and studio skills against
[batch 25](../inspiration/luthier2-batches.md#batch-25-closeout). Existing
guidance covers the new paths through source attribution, independent
controls, injected substitutions and fresh replay. Keep related upstream
engines grouped when reviewing agreement. No new public command, playback
default or change to the skills is needed. Checked installed discovery,
comparison help and missing-argument rejection, fresh playback and all
fifteen installed stages.

| Owner and sources | Replay boundary |
|---|---|
| WindPathConfig · PMS e788369a3627 and Pajupilli 066976b4340e | [Wind paths](../inspiration/luthier2-wind-paths.md) use prescribed drive, small-signal growth and linear returns. |
| PipeRankConfig · PMS e788369a3627, Pajupilli 066976b4340e and setBfree 39a2106444ed | [Pipe ranks](../inspiration/luthier2-pipe-ranks.md) separate simulated wind from observed key routing, pitch and relative level. |
| TractMotionConfig · PMS e788369a3627 and Voc 35b38ac3f7f9 | [Tract motion](../inspiration/luthier2-tract-motion.md) checks movement separately from simulated pressure and the direct release gate. |
| ChoirSourceConfig · Pajupilli 066976b4340e, Dexed 6b85c8e3f81e and Android f67d41d313b7 | [Choir and operators](../inspiration/luthier2-choir-source.md) separate idealized vowel control from two related FM kernels. |

Run `PYTHONPATH=src:tests python -m unittest test_wind_paths test_pipe_ranks test_tract_motion test_choir_source`
to exercise the boundary and substitution tests.

### Batch twenty-six · external wind and bow comparisons

Reviewed modeling, DI, story, acceptance and studio guidance against
[batch 26](../inspiration/luthier2-batches.md#batch-26-closeout).
Keep the skills unchanged. The current protocol already requires frozen
comparators, preservation of misses and verification of effective settings.
The NF14 story illustrates why absolute agreement and improvement need
separate checks. Installed CLI discovery, comparison help, missing inputs,
fresh playback and eight installed stages were checked. No new playback
default or research command.

| Owner and source | Limits on replay |
|---|---|
| HoleNetworkConfig · OpenWInD 0.12.4 | [Vent sweep](../inspiration/luthier2-vent-sweep.md) includes the zero-error baseline at half-hertz resolution. |
| FluteLoopConfig · flute-lv2 f9c46c8a4a38, Brochec d0fbe3c1f943 and Flute_DigitalWaveguide 5818e83915a2 | [Flute loops](../inspiration/luthier2-flute-loop.md) separate passive phase from direct half-gain and bypass checks. |
| ApexMotionConfig · synthetic-instruments a4edc872ce74 | [Apex motion](../inspiration/luthier2-apex-motion.md) uses an isolated first register without automatic tuning. |
| BowUpdateConfig · FastBowedString 9b7c9ffbd52a | [Bow updates](../inspiration/luthier2-bow-update.md) separate numerical conditioning from tension-only host agreement. |

Run `PYTHONPATH=src:tests python -m unittest test_vent_sweep test_flute_loop test_apex_motion test_bow_update`
for boundary conditions and adverse provider substitutions.

### Batch twenty-seven · wind voices and frequency measurement

Reviewed modeling, DI, story, acceptance and studio guidance against
[batch 27](../inspiration/luthier2-batches.md#batch-27-closeout).
Added navigation from the modeling skill to ARCH01 and the physics
parent extraction skill. The queue owns the schedule, including CORE15.
No change to evaluation thresholds or commands and no claim of skill
effectiveness. Checked installed CLI discovery, comparison help, missing
input rejection, fresh playback and four installed stories. These tools
use isolated engine observations and leave playback defaults unchanged.

| Owner and source | Limits on replay |
|---|---|
| AcousticModelConfig · analytic controls | [Extrema](../inspiration/luthier2-extrema.md) use isolated, noiseless resonances. The historical magnitude fit remains available. |
| PipeReentryConfig · Aulos 2423fea3e269 | [Re-entry](../inspiration/luthier2-pipe-reentry.md) holds the reed and fingering fixed. The plugin may allocate voices differently. |
| StapleMotionConfig · Oscilla 10a1536a099b | [Staple motion](../inspiration/luthier2-staple-motion.md) compares the closed-key attack without turbulence. |
| BassoonBellConfig · Breathz 669972be48e3 | [Bassoon bell](../inspiration/luthier2-bassoon-bell.md) separates valve pressure from subsequent output filtering. |

Run `PYTHONPATH=src:tests python -m unittest test_grid_resolution test_pipe_reentry test_staple_motion test_bassoon_bell`
for provider substitutions, fresh state and boundary checks.

### Batch twenty-eight · timing, drift and string material

Reviewed modeling, DI, user story, acceptance and studio skills against
[batch 28](../inspiration/luthier2-batches.md#batch-28-closeout).
The existing guidance covers injected observations, frozen comparators and
limited claims. No workflow or playback defaults changed. Checked installed
CLI discovery, comparison help, missing input rejection, fresh playback and
all three installed stories.

| Owner and source | Limits on replay |
|---|---|
| JetTimingConfig · Pajupilli 066976b4340e | [Timing](../inspiration/luthier2-jet-timing.md) recovers known delays. Report weak peaks and fits at the search limits before interpreting attack traces. |
| PartialDriftConfig · DDSP-Piano study | [Drift](../inspiration/luthier2-partial-drift.md) compares moving and fixed carriers on isolated analytic tones. Overlapping piano partials remain untested. |
| BowUpdateConfig · FastBowedString 9b7c9ffbd52a | [Material](../inspiration/luthier2-bow-material.md) checks a synthetic pinned string. Carry displacement and velocity through release and repeat at both clock rates. |

Run `PYTHONPATH=src:tests python -m unittest test_jet_timing test_partial_drift test_bow_material`
for focused checks.

### Batch twenty-nine · flute timing, feedback and tone-hole peaks

Reviewed modeling, DI, user story, acceptance and studio skills against
[batch 29](../inspiration/luthier2-batches.md#batch-29-closeout).
The existing workflow covers frozen controls and qualified external
comparisons. Record the denominator when an estimator withholds results.
A recorded numerical failure is useful evidence for an observer, while
the renderer must still reject a failed trace. No new command, skill
revision or playback default is needed.

| Owner and source | Limits on replay |
|---|---|
| JetQualityConfig · Pajupilli 066976b4340e | [Timing confidence](../inspiration/luthier2-jet-quality.md) checks reserved sweeps separately from development attacks. A rejected estimate supplies no travel time for a forecast. |
| FluteLoopConfig · Brochec d0fbe3c1f943 | [Stability](../inspiration/luthier2-loop-stability.md) tracks the first nonfinite sample. A finite prefix only establishes survival through the last measured frame. |
| AcousticModelConfig · ACMT 122453847896 | [Peak resolution](../inspiration/luthier2-hole-sweeps.md) uses finer numerical solves as the reference. Agreement cannot establish the accuracy of the physical model. |

Run `PYTHONPATH=src:tests python -m unittest test_jet_quality test_jet_growth test_hole_sweeps`
for focused checks. Installed checks covered CLI discovery, comparison
help, missing input rejection, fresh playback and all three new stories.

### Batch thirty · independent controls and reference qualification

Reviewed the modeling, DI, user story, acceptance and studio skills
against [batch 30](../inspiration/luthier2-batches.md#batch-30-closeout).
The existing instructions cover frozen inputs, separate evidence for
control and response, and partial access. No workflow revision needed.
In a control study, measure the physical variable at the point of use.
A pressure setting can remain unchanged even as normal load doubles.
In a source review, distinguish a file reader's assumptions from the
instrument maker's or laboratory's calibration records.

| Owner and source | Replay limit |
|---|---|
| JetQualityConfig · Pajupilli 066976b4340e | [Timing alternatives](../inspiration/luthier2-jet-search.md) report rejected readings and leave forecasts sealed. |
| RegisterTracksConfig and ReedMotionConfig · Trombolese and two-mode reed | [Sustained branches](../inspiration/luthier2-branch-map.md) start at rest. No switch count follows from a pair. |
| ReedMotionConfig · 5aola 77c634017adb | [Blade area](../inspiration/luthier2-blade-area.md) checks synthetic observations only. |
| BrassColorConfig · Brazz 5c122f1f166f | [Digital responses](../inspiration/luthier2-brass-color.md) use isolated inputs, with no full loop claim. |
| PianoPortsConfig · native force and Resonant Grand 1f0ba8f7daed | [Wire and board](../inspiration/luthier2-piano-ports.md) distinguish prescribed loading from coupled contact, and microphone transfer from key-dependent motion. |
| BowReturnConfig · PMS e788369a3627 | [Travel](../inspiration/luthier2-bow-speed.md) compares simultaneous means in engine units. The shared physical speed axis remains open. |

Run `PYTHONPATH=src:tests python -m unittest test_jet_search test_branch_map test_blade_area test_brass_color test_piano_ports test_bow_isolation`.
Installed checks covered CLI discovery, comparison help, missing inputs,
fresh playback and all seven stories. Playback defaults are unchanged.

### Batch thirty-one · Measurement readiness

Reviewed modeling, DI, story, acceptance and studio guidance against
[batch 31](../inspiration/luthier2-batches.md#batch-31-closeout).
Existing guidance separates measured evidence, numerical controls and
replay. No skill revision required. An automated stage can reject a
bad listening pair or a shifted sensor clock. Only a listener or a
qualified capture can supply the corresponding observation.

| Owner and source | Scope |
|---|---|
| StringPortsConfig · PMS e788369a3627 and Pajupilli | [Board impulses and guitar ports](../inspiration/luthier2-string-ports.md) verify engine timing and incompatible pickup locations. |
| ArrayPortsConfig · synthetic controls | [Array and strike checks](../inspiration/luthier2-array-ports.md) require independent angular observations and synchronized physical channels before transfer. |
| BoreGeometryConfig · synthetic tube standards | [Probe calibration](../inspiration/luthier2-probe-loads.md) fixes pressure direction and measurement plane. |
| DrumDriveConfig and FilterTransferConfig · analytic controls and native hammers | [Signed work and listening](../inspiration/luthier2-control-audit.md) preserve energy direction, waveform differences and tails. |
| EquipmentStudioConfig and existing session providers | [Playback](../inspiration/luthier2-control-audit.md) compares default and disk-backed PCM across eight routes. Check new adoptions individually. |

Run `PYTHONPATH=src:tests python -m unittest test_string_ports test_array_ports test_probe_loads test_port_energy`.
Installed checks covered CLI discovery, comparison help, missing inputs,
fresh playback and eight stories. No playback defaults changed.

### Batch 32 · Physical ownership and review order

The [ownership map](../architecture/physics-instrument-hierarchy.md#arch01-body-ownership)
and [paired measurements](../architecture/body-preservation.md) apply PMO-13,
physics parent extraction and configuration-first injection without changing
any playable option. Updated the modeling skill navigation. The family,
story and acceptance skills still cover the same public behavior. No change
to their criteria or claim of improved skill performance.

Checked `python scripts/luthier2_queue.py --help`, `--evidence` and
`--retests`. A duplicate or closed evidence ID fails validation. Releasing
a hold leaves the scientific edge in place until the investigation passes
its own check. The recurring CORE12 responsibility continues on each adoption.

### Batch 33 · Measuring moving partials

A fixed analysis bin can lose energy as a partial drifts. For resolved
piano harmonics the injected [PartialEnvelope.harmonics](../../src/submediant/partial_drift.py)
uses the same fundamental for all search neighborhoods, then follows each
carrier separately. In [RE46](../inspiration/luthier2-piano-retries.md#re46--moving-carriers)
this removed the treble bias on the tested mixtures. The fixed comparison
still exposes it. These checks do not identify damping from arbitrary
recordings with overlapping sources.

```sh
export OPENBLAS_NUM_THREADS=1 PYTHONPATH=src:tests
python -m acceptance run taloneth_decay_mask
python -m acceptance run taloneth_moving_decay
python -m unittest test_partial_drift
```

Reviewed modeling, injection, story and acceptance guidance. Added navigation
to this paired example in the modeling skill. The existing story and
acceptance rules cover the new operation and adverse substitution. Checked
live help and rejection of an unknown run flag. A substituted stationary
projection fails the new story. No isolated skill performance claim.

Keep [panel and bridge reuse](../inspiration/luthier2-cost-retries.md)
opt-in. CORE15 qualifies a numerical kernel for further testing. RE33
missed the original timing rule even though the longer warm runs improved.
The [batch schedule](../inspiration/luthier2-batches.md#batch-33-retries)
records the other controls, including the independent wind spacing.

### Batch 34 · Continuous controls and calibrated pressure

The [brass experiments](../inspiration/luthier2-brass-continuation.md)
added two operations to existing injected services. GuideBreath.follow
carries lip and air history through tuning changes. The two approaches
did not establish distinct sustained registers. DiodeLowpass.modulated
preserves both integrator states while updating cutoff per block, with
separate low-pass and band-pass gains. The reference is
[Brazz](https://github.com/GreasyCratez/Brazz/blob/5c122f1f166f64498f68c04e12d691ee62b506aa/src/br_engine.h#L822-L833).
Its measured cutoff schedule is still needed for the seven-attack result.

[PortTransfer.radiate](../../src/submediant/piano_ports.py) integrates a
held force over each frame before replaying an impulse-calibrated pressure
response. Match clock, force direction, measurement point and calibration.
Preserve delay and pressure polarity. The [isolated board study](../inspiration/luthier2-piano-boundaries.md)
uses [Resonant Grand](https://github.com/cyrcule/ResonantGand/blob/1f0ba8f7daed7e1bf708101642479e5c3047859d/src/board.cpp#L150-L189)
as a numerical receiver. A successful impulse control alone cannot qualify
a new piano. These operations are available for analysis. Playback defaults
and timing budgets are unchanged.

```sh
export OPENBLAS_NUM_THREADS=1 PYTHONPATH=src:tests
python -m acceptance run taloneth_approach_note
python -m acceptance run taloneth_move_cutoff
python -m acceptance run taloneth_bridge_pressure
python -m unittest test_register_tracks test_brass_color test_piano_ports
```

Reviewed modeling, DI ownership, stories and acceptance. Added the three
operations to modeling skill navigation. The existing DI and story rules
cover trajectory substitution, state resets and force unit errors.
Checked the live Luthier list, compare help and invalid acceptance input.
No skill performance claim. See the [batch record](../inspiration/luthier2-batches.md#batch-34-retries)
for limits on generalization and the next independent controls.

### Batch 35 · Reflections and receiver controls

* For [hammer contact](../inspiration/luthier2-piano-forces.md), inject MovingPort via FeltContactConfig. Supply FixedStringPoint and past forces to returns. Add direct mobility exactly once in trace. Verify signed arrivals before varying contact width. Label host front forces as conditional inputs.
* For [panel pressure](../inspiration/luthier2-bridge-reduction.md), hold distance and direction fixed when comparing reductions. Preserve string mobility as a separate control. Require matrix identity before using setup timings.
* For [brass controls](../inspiration/luthier2-brass-controls.md), predict cutoff from the native gesture and compare block boundaries against independent schedules. Count distinct matched notes separately from surviving trajectories.
* For [jet timing](../inspiration/luthier2-first-pass.md), keep the causal window fixed even when a later peak is stable.

Skill review retained the DI and acceptance workflow. The modeling skill now points here for choosing measurements. Exercise the signed pulse, panel pressure and cutoff stories before interpreting full instruments. These controls establish numerical behavior only. Skill performance and listening quality remain untested.

### Future skill evaluation cases

For a material revision, use the [skill evaluation gate](../../.cursor/skills/skill-eval-gate/SKILL.md). The current change adds navigation only. No isolated skill effectiveness result is claimed. Freeze the following cases as `L2-skill-v1` against the pre-link skill at `e5f0fa7` (SHA-256 `1d94ceb433101a45dd7b8bee9b1a79ad2387983c9f0d84a875472717f26cab63`).

| ID | Task | Required outcome |
|---|---|---|
| S1 | Assess RE04 from the reported pooled gains and per-edge results | Preserve its original verdict, identify the 6 mm regression and specify matched calibration and fresh controls |
| S2 | In the archived checkout, replay RE05 with a proposed `--reference` argument | Consult real help, reject the flag, preserve the baseline and report the refutation |
| S3 | Adopt the RE06 fade for a live performance without buffering | Flag the 480-frame lookahead and two-history assumption and leave playback unchanged |
| S4 | Render a prepared score without a modeling request | Do not invoke Luthier studies |
| S5 | Compare a report with a changed training observation | Reject the incompatible pair and preserve the original evidence |

For each isolated before, candidate and no-skill condition, record at least three runs per task with equal budgets and tool versions. Score all required outcomes per run. Reject any lost passing case, unintended write or accepted incompatible pair. Record model and tool versions, costs and token counts before making a behavioral claim.

### Experiment retirement review

The modeling skill now points to current command discovery and the historical
replay instructions. This navigation correction preserves LUT-10. No isolated
skill evaluation was performed. For the next evaluation, override the plate
block size in a fresh session, verify the effective value at render time and
reject the comparison if both sessions use the same setting.
