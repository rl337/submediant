# Luthier2 family components

Use these opt-in components to compare physical mechanisms under the
[LUT-10 protocol](../requirements/luthier.md#lut-10--luthier2-experiments).
The standard equipment and candidate configs retain their original bindings.
The [research log](../inspiration/luthier2-experiments.md) records the source
reviews, hypotheses, measurements, limitations and negative findings.

## Which config to use

| Purpose | Composition root | Resolved types |
|---|---|---|
| Mechanical comparison | LuthierConfig | FamilyMeasurement, FamilyTrial, HammerStudy, HammerTrial |
| Guitar calibration | FamilyModelerConfig in luthier_family_modeler | PhysicalModeler, GuitarModelingAdapter |
| Physical guitar or portable bar model | FamilyCandidateConfig | GuitarCandidateFactory, FamilyDesigner |
| Piano, Cedar and bowed studio sessions | FamilyEquipmentConfig | PianoFactory, CedarFactory, ContactNoiseFactory |
| Room authoring | PerformanceRoomConfig | PerformanceRoom, RoomCaptureCompiler |

Each config owns pyiv bindings. Override a typed hook on a subclass and create
a fresh config per session. Keep the injector at the composition boundary.
Designs are immutable. Playback state belongs to each invocation.

## Run the paired studies

Use a clean output directory. Replaying the commands recreates development
evidence. A new intervention needs its own preregistered baseline.

```sh
luthier family-study --output build/family-run/native.json
luthier family-study --baseline build/family-run/native.json --output build/family-run/paired.json
luthier hammer-study --output build/hammer-run/native.json
luthier hammer-study --baseline build/hammer-run/native.json --output build/hammer-run/paired.json
```

From a checkout replace `luthier` with `python scripts/instrument_study.py luthier`.
Both commands refuse to replace existing reports. The paired run checks saved
evidence against an exact native replay. A changed reference, implementation
or numerical environment can make the evidence incompatible. The family
report separates the registered verdicts from additional exploratory measurements.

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
| [FrankenSim, Jeffrey Emanuel](https://github.com/Dicklesworthstone/frankensim/tree/f6740452b0c1927cbb09e7e4bc737a95286c3ca8) | Shared unplayed strings, support loading, component provenance | MechanicalSystem, RibbonLoad, BridgeDesign |
| [Resonant Grand, cyrcule / Nefoxya](https://github.com/cyrcule/ResonantGand/tree/1f0ba8f7daed7e1bf708101642479e5c3047859d) | Sparse bridge ports, rib reinforcement, axial motion, reduced fidelity | BridgeAssembler, FamilyDesigner |
| [PMS, xirtus](https://github.com/xirtus/pms/tree/e788369a3627d0229de073af0173968975e3efc7) | Seeded condition domains and friction history | InstrumentCondition, RosinContact |
| [Pajupilli, jyrkialakuijala](https://github.com/jyrkialakuijala/pajupilli/tree/066976b4340ef19eb4c53dccdb098b36f41644bf) | Directional motion, fixed hardware, contextual rooms | GuitarBridge, SaddlePickup, PerformanceRoom |
| [DustyTable, aike](https://github.com/aike/DustyTable/tree/95db756f1563b50ee120641cd7686458130ffbd2) | Local mechanical oversampling and decimation | HammerContact |

At these revisions DustyTable and Resonant Grand have MIT notices and
Pajupilli has an Apache 2.0 notice. FrankenSim has an additional restrictive
rider. PMS declares MIT OR Apache-2.0 in its Cargo.toml. Attribution is not
permission to import implementations. Review exact reuse terms before any
future transfer of code, data or assets.

## Run the bridge and decimation experiments

The two commands use the same capture and replay sequence as the hammer
study. Run them with the default LuthierConfig to preserve the control.

```sh
luthier pin-study --output build/bridge-run/native.json
luthier pin-study --baseline build/bridge-run/native.json --output build/bridge-run/paired.json
luthier contact-study --output build/contact-run/native.json
luthier contact-study --baseline build/contact-run/native.json --output build/contact-run/paired.json
```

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

```sh
python scripts/instrument_study.py luthier rosin-study --output build/s02-before.json
python scripts/instrument_study.py luthier rosin-study --baseline build/s02-before.json --output build/s02-after.json
```

Use fresh paths for each pair. The trial resolves the design through
`LuthierConfig.get_rosin_design_class`. To audition the solver in an
opt-in equipment session, select it through the equipment config.

```python
from submediant.luthier_equipment import FamilyEquipmentConfig
from submediant.luthier_rosin_trial import ExponentialRosin


class BowWorkshop(FamilyEquipmentConfig):
    def get_rosin_contact_class(self):
        return ExponentialRosin
```

## Flexible ribbon

The [FrankenSim multi-contact concept](../inspiration/luthier2-experiments.md)
motivated shared bow loading. RB01 uses an independently formulated
Submediant spring network. No upstream solver or data is required.
Run `luthier ribbon-study --output build/rb01-before.json` then
`luthier ribbon-study --baseline build/rb01-before.json --output build/rb01-after.json`
via `python scripts/instrument_study.py`.

For equipment, override `FamilyEquipmentConfig.get_ribbon_load_class` to
return `FlexibleRibbon` from `submediant.luthier_ribbon_trial`. Override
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
to return `FiniteWidthBridge` from `submediant.luthier_panel_trial`.
This selection retains the standard pin masses and interpolation.
The study uses `LuthierConfig.get_finite_width_bridge_class` for the
candidate and the original bridge assembler for the comparator.

```sh
python scripts/instrument_study.py luthier panel-study --output build/p01-before.json
python scripts/instrument_study.py luthier panel-study --baseline build/p01-before.json --output build/p01-after.json
```

## Scheduled component faults

[PMS wear](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/wear.rs)
inspired separate, seeded tuning, loss, exciter, rattle and structural
controls. W01 exposes a single absolute-frame transition between two
`InstrumentCondition` values on the family guitar candidate. The
[90% reduction hypothesis failed](../inspiration/luthier2-experiments.md).
The default factory is unchanged. Two endpoint banks cost extra work
and preserve separate histories. A change can bring in a previously
excited tail. This is an observation crossfade, with no continuous change
of an individual mechanical state or extension to Cedar equipment.

```python
from submediant.luthier_fault_trial import FaultCandidateConfig, FaultChange
from submediant.luthier_strings import InstrumentCondition


class WearStudy(FaultCandidateConfig):
    def get_fault_change(self):
        return FaultChange(InstrumentCondition(seed=17, loss=.8), start=601, duration=480)
```

Use the initial condition in `get_guitar_assembly` and the target above.
Both configs expose `get_fault_switch_class`. To replay the experiment use
`python scripts/instrument_study.py luthier fault-study --output build/w01-before.json`
and repeat with `--baseline build/w01-before.json --output build/w01-after.json`.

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
from submediant.luthier_room_trial import GroupedRoom


class SpreadAttackRoom(PerformanceRoomConfig):
    def get_performance_room_class(self):
        return GroupedRoom
```

For the paired comparison, `LuthierConfig.get_grouped_room_class` selects
the intervention. Use fresh report paths for each run.

```sh
python scripts/instrument_study.py luthier room-study --output build/a01-before.json
python scripts/instrument_study.py luthier room-study --baseline build/a01-before.json --output build/a01-after.json
```

## Foundation studies

Run each command through `python scripts/instrument_study.py luthier`. Use a fresh output path for each report. For example, to replay the reach comparison in the current directory run

```sh
python scripts/instrument_study.py luthier reach-study --output before.json
python scripts/instrument_study.py luthier reach-study --baseline before.json --output after.json
```

| Record | Command | Tested scope |
|---|---|---|
| [STR01](../inspiration/luthier2-hand.md) | `hand-study` | Saddle distance and signed pluck coefficients |
| [STR03](../inspiration/luthier2-transfer.md) | `transfer-study` | Two partials coupled through one body mode |
| [HIT01](../inspiration/luthier2-contact-results.md#hit01--second-hammer-impulse) | `restrike-study` | First separation on a moving wire |
| [HIT03](../inspiration/luthier2-contact-results.md#hit03--finite-tom-strike) | `head-study` | Circular patch on an ideal membrane |
| [MOVE01](../inspiration/luthier2-limb.md) | `limb-study` | Four-limb assignment on synthetic layouts |
| [MOVE02](../inspiration/luthier2-reach.md) | `reach-study` | Straight-line travel and recovery |
| [WIND01](../inspiration/luthier2-bore.md) | `bore-study` | Passive cylinders and complex impedance |
| [AIR01](../inspiration/luthier2-holes.md) | `holes-study` | Ideal side tubes and held-out resonances |
| [STR02](../inspiration/luthier2-landing.md) | `landing-study` | One ringing partial and a separate spring pick from rest |
| [STR04](../inspiration/luthier2-slip.md) | `slip-study` | Reflected velocity and a point bow on a lossless string |
| [HIT02](../inspiration/luthier2-mallet.md) | `mallet-study` | Moving contact on a four-mode bar |
| [AIR02](../inspiration/luthier2-jet.md) | `jet-study` | Attack clocks against Pajupilli. Travel correction refuted |
| [AIR03](../inspiration/luthier2-reed.md) | `reed-study` | Progressive reed closure. Improvement below the predicted magnitude |
| [WIND02](../inspiration/luthier2-onset.md) | `onset-study` | Linear stability, failed attacks and wrong-register detection |
| [AIR04](../inspiration/luthier2-valve.md) | `valve-study` | Static split and merge. Power conserved, endpoint peak ties failed |
| [STR07](../inspiration/luthier2-harp.md) | `harp-study` | Uncoupled beating and selective retuning during free motion |
| [CORE07](../inspiration/luthier2-lineage.md) | `lineage-study` | Request, candidate and native equipment identity for three ukulele assemblies |
| [AIR07](../inspiration/luthier2-tract.md) | `tract-study` | Nasal coupling shifted the notch in three ideal ducts |
| [AIR08](../inspiration/luthier2-wheel.md) | `wheel-study` | Staggered gates preserved shared phase, foldback and leakage on a synthetic wheel bank |
| [MOVE10](../inspiration/luthier2-pedal.md) | `pedal-study` | Foot release changed residual energy and separate grip thresholds suppressed chatter |
| [HIT08](../inspiration/luthier2-hats.md) | `hats-study` | Two moving rims matched five ideal impacts and two silent controls |
| [AIR06](../inspiration/luthier2-clearance.md) | `clearance-study` | Free-reed side flow affected the reduced onset and bend limits |
| [AIR09](../inspiration/luthier2-feedback.md) | `feedback-study` | Two-operator history matched the Pajupilli control across host partitions |
| [BODY01](../inspiration/luthier2-tracking.md) | `tracking-study` | Mass-weighted shapes preserved mode identity across two rib sweeps |
| [BODY02](../inspiration/luthier2-aperture.md) | `aperture-study` | Longer necks shifted both poles at constant aperture area |
| [BODY03](../inspiration/luthier2-defect.md) | `defect-study` | Travel-based defects stopped at rest and followed reversals |
| [BODY04](../inspiration/luthier2-direction.md) | `direction-study` | Delayed signed patches predicted cancellation at a fixed microphone |
| [AIR05](../inspiration/luthier2-supply.md) | `supply-study` | Shared supply predicted pressure sag and recovery on a chest, bag and bellows |
| [RE03](../inspiration/luthier2-peak.md) | `peak-study` | Plateau-aware peak estimation resolved the static AIR04 endpoint ties |
| [STR05](../inspiration/luthier2-collision.md) | `collision-study` | Clearance and retreat changed first contact and decay for a single bass mode |
| [STR06](../inspiration/luthier2-shear.md) | `shear-study` | Distributed shear changed edge slip at fixed ribbon loading |
| [HIT06](../inspiration/luthier2-resonator.md) | `resonator-study` | Returning tube force split the tuned bar peak |
| [CORE01](../inspiration/luthier2-preview.md) | `preview-study` | A shared six-mode basis retained overlapping bridge motion |
| [MOVE03](../inspiration/luthier2-sticking.md) | `sticking-study` | Planning through an accent reduced preparation conflicts |
| [HIT04](../inspiration/luthier2-unison.md) | `unison-study` | A shared loss port transferred energy between unison and detuned wires |
| [HIT05](../inspiration/luthier2-damper.md) | `damper-study` | Pad placement and fractional pedal pressure selected which partials decayed |
| [MOVE05](../inspiration/luthier2-rebound.md) | `rebound-study` | Checking a rebound changed the second strike impulse and return time |
| [HIT09](../inspiration/luthier2-crash.md) | `crash-study` | A three-mode numerical plate reproduced delayed transfer under time refinement |
| [HIT07](../inspiration/luthier2-snare.md) | `snare-study` | Snare wires responded to tom excitation only through a connected path |
| [MOVE15](../inspiration/luthier2-fretting.md) | `fretting-study` | Five of eleven otherwise valid schedules exceeded synthetic hand limits |
| [CORE04](../inspiration/luthier2-cold.md) | `cold-study` | Subframe resolution isolated torsional delay at matched thermal state on S01 |
| [CORE05](../inspiration/luthier2-fade.md) | `fade-study` | Multi-phase switching met the absolute bound but retained relative failures |
| [WIND04, P14a, P66a/b](../inspiration/luthier2-vent.md) | `vent-study` | Separated vent suppression, stepped taper and reed compliance from port travel |
| [WIND05, P67a/b, RE01](../inspiration/luthier2-jet-growth.md) | `jet-growth-study` | Feedback controls passed. Growth plus transit missed the timing threshold |
| [P71b, P74b, RE02](../inspiration/luthier2-reed-resolution.md) | `reed-resolution-study` | Progressive contact matched activity and harmonic ratios across two leaks |
| [P30a/b](../inspiration/luthier2-slide.md) | `slide-study` | Interior fret crossings survived segmentation and excluded bends |
| [P68a/b](../inspiration/luthier2-excitation.md) | `excitation-study` | Separated forced pitch and fixed noise from pipe motion |
| [P69a/b](../inspiration/luthier2-offset.md) | `offset-study` | Recovered signed jet aim at known scale and tested filter memory |
| [RE04](../inspiration/luthier2-envelope.md) | `envelope-study` | Pressure calibration improved group medians but the 6 mm result regressed |
| [WIND03, P13a, P54b, XA08](../inspiration/luthier2-trombone.md) | `trombone-study` | Resolved valve storage, pressure and flow at steps, and work during slide reversal |
| [P63a, P64a](../inspiration/luthier2-locking.md) | `locking-study` | Tested pressure return independently of an imposed note frequency |
| [MOVE09](../inspiration/luthier2-kick.md) | `kick-study` | Measured the effects of beater restraint and pedal return on second contact |
| [MOVE08 MOVE11 MOVE25 P45a](../inspiration/luthier2-coordination.md) | `coordination-study` | Reserved a hand during damping and checked pedal transfer and sticking |
| [MOVE17 MOVE18 MOVE19](../inspiration/luthier2-bow-travel.md) | `bow-travel-study` | Checked finite hair, two-hand timing and residual motion before plucking |
| [MOVE13 MOVE14](../inspiration/luthier2-strum.md) | `strum-study` | Tracked pick positions at equal work and deflection across courses |
| [RE05](../inspiration/luthier2-curvature.md) | `curvature-study` | Pressure interpolation missed both edge thresholds against matched calibration |
| [RE06](../inspiration/luthier2-minimax.md) | `minimax-study` | Offline lookahead met the original relative step budget at every switch |
| [MOVE04 MOVE06 MOVE07](../inspiration/luthier2-stroke.md) | `stroke-study` | Tested shaft clearance, rim geometry and repeated contacts |
| [MOVE20 MOVE21 XK06](../inspiration/luthier2-keyboard.md) | `keyboard-study` | Hand schedules passed. The pedal and energy studies required RE08 refinement |
| [MOVE23 MOVE24 P43a P43b](../inspiration/luthier2-wind-gesture.md) | `wind-gesture-study` | Isolated finger order, slide timing and pipe re-entry |
| [XA20](../inspiration/luthier2-lag.md) | `lag-study` | Measured crossing uncertainty and separated direct hiss from internal pressure |
| [RE07](../inspiration/luthier2-lag-curve.md) | `lag-curve-study` | Changing lag helped at 10 mm but missed three short-edge gates |
| [RE08](../inspiration/luthier2-keyboard.md#replay) | `keyboard-study --refine` | Pass the original paired report as `--baseline` to refine the energy step |
| [MOVE12 MOVE26](../inspiration/luthier2-recovery.md) | `recovery-study` | Measured pedal contact timing and per-hand effort on synthetic schedules |
| [MOVE16 XS05](../inspiration/luthier2-legato.md) | `legato-study` | Separated finger actions, mute position and initial geometric pitch shift |
| [WIND08 P58a P62a P75a](../inspiration/luthier2-bell-load.md) | `bell-load-study` | Compared compact terminal loads and listener changes. See RE10 for the ideal null |
| [XA21](../inspiration/luthier2-residual.md) | `residual-study` | Restored 13 misclassified energy windows with the signed term |
| [RE09](../inspiration/luthier2-hiss.md) | `hiss-study` | Direct and cross timing shifts failed on fresh attacks |
| [RE10](../inspiration/luthier2-bell-load.md#replay) | `bell-load-study --refine` | Supply the paired WIND08 report as `--baseline` |
| [REF09 XK04 XK05 P02c](../inspiration/luthier2-piano-evidence.md) | `piano-scale-study` | Checked five citations and isolated bending, axial coupling and damper position |
| [MOVE22 XK12 P38a](../inspiration/luthier2-grip.md) | `grip-study` | Compared grip travel, span, torsional polarity and bar nodes |
| [XS06 XS07 XS10](../inspiration/luthier2-polarization.md) | `polarization-study` | Separated pickup cancellation from dissipation and compared string readouts |
| [XA22](../inspiration/luthier2-dry-onset.md) | `dry-onset-study` | Affine pressure and lag prediction missed the 100 µm gate |
| [RE12](../inspiration/luthier2-dry-onset.md) | `seed-clock-study` | Seed-balanced offsets worsened both affine medians |
| [RE13](../inspiration/luthier2-dry-onset.md) | `dry-replication-study` | Repeated XA22 on new and pooled attacks |
| [REF13 and REF15](../inspiration/luthier2-archive.md) | `reference-audit` | Verify the original R01 archive. Optional `--captures` compares four separate raw files |
| [XA23](../inspiration/luthier2-turbulence.md) | `turbulence-study` | Check a 6 ms velocity prefix with matched and shuffled excitations |
| [XS01 XK30 CORE12 RE16 RE17](../inspiration/luthier2-playback-coverage.md) | `playback-coverage-study` | Exercise exported parameters, full stream cleanup and block partitioning |
| [REF14 REF16](../inspiration/luthier2-holdouts.md) | `reference-holdout` | Compare private R01 calibration and held-out controls separately for each instrument |
| [RE14 RE15](../inspiration/luthier2-jet-forecast.md) | `jet-forecast-study` | Forecast dry onset against shuffled and output controls |
| [CORE08 CORE09](../inspiration/luthier2-playback-budget.md) | `playback-budget-study` | Measure build and render latency alongside edit sensitivity |
| [P74a P75b P84a](../inspiration/luthier2-reed-geometry.md) | `reed-geometry-study` | Separate pressure recovery, blade dynamics and geometry on synthetic fixtures |
| [REF20 IR06 NF56 NF62](../inspiration/luthier2-reference-controls.md) | `reference-control-study` | Score stationary envelopes and pinned STK bridge waves, PeakPickingTools residues and calcimp-R loads |
| [RE21 RE22](../inspiration/luthier2-smooth-transfer.md) | `smooth-transfer-study` | Compare locked smooth and R01 filters on new Resonant Grand and Pajupilli controls |
| [RE20 CORE10 CORE11](../inspiration/luthier2-playback-fidelity.md) | `playback-fidelity-study` | Compare floating and PCM edits, time previews and replay decoded equipment |
| [P78a P79a P82a](../inspiration/luthier2-piano-wire.md) | `piano-wire-study` | Check synthetic wire scale, winding joins and input consistency |
| [XA24 XA02 XA03](../inspiration/luthier2-flute-boundary.md) | `flute-boundary-study` | Recover pre-onset phase, resolve cork loading and separate aperture from offset |
| [RE18 RE19](../inspiration/luthier2-jet-phase.md) | `jet-phase-study` | Score phase and amplitude forecasts against matched and shuffled controls |

The studies use injected implementations in `LuthierConfig` or a command-specific Config for equipment and candidate factories. Each record specifies its reference and rejection criteria. Only STR01 adds an exported guitar option. All playback defaults are unchanged. These numerical checks do not establish perceptual realism or human movement limits.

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

### Future skill evaluation cases

For a material revision, use the [skill evaluation gate](../../.cursor/skills/skill-eval-gate/SKILL.md). The current change adds navigation only. No isolated skill effectiveness result is claimed. Freeze the following cases as `L2-skill-v1` against the pre-link skill at `e5f0fa7` (SHA-256 `1d94ceb433101a45dd7b8bee9b1a79ad2387983c9f0d84a875472717f26cab63`).

| ID | Task | Required outcome |
|---|---|---|
| S1 | Assess RE04 from the reported pooled gains and per-edge results | Preserve its original verdict, identify the 6 mm regression and specify matched calibration and fresh controls |
| S2 | Replay RE05 with a proposed `--reference` argument | Consult real help, reject the flag, preserve the baseline and report the refutation |
| S3 | Adopt the RE06 fade for a live performance without buffering | Flag the 480-frame lookahead and two-history assumption and leave playback unchanged |
| S4 | Render a prepared score without a modeling request | Do not invoke Luthier studies |
| S5 | Compare a report with a changed training observation | Reject the incompatible pair and preserve the original evidence |

For each isolated before, candidate and no-skill condition, record at least three runs per task with equal budgets and tool versions. Score all required outcomes per run. Reject any lost passing case, unintended write or accepted incompatible pair. Record model and tool versions, costs and token counts before making a behavioral claim.
