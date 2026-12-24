# Struck instruments and percussion

Review of Submediant at `30d8696`. The [experiment log](luthier2-experiments.md)
records completed studies. The tests below are proposals. No new acoustic
measurements or third-party renders were made for this review.

**Start with what the striker feels on a second hit.** A string, a bar and
a drum head can have identical displacement and opposite velocity at the
next contact. Triggering the same response twice loses that distinction.
A second blow at a controlled phase can expose it even when the two
instruments sound nearly identical on isolated hits. Use one measurement
contract for contact force, local velocity and work, keeping the mechanics
specific to each family.

## Where state survives today

The [modeler request](../../src/submediant/physical_modeler.py#L90) and
[candidate compiler](../../src/submediant/instrument_candidate.py#L180)
cover struck bars and keyed strings here. Check the exported candidate as
well as the analysis model. The kit runs through equipment. A membrane or
plate in [batch trials](../../src/submediant/batch_trial_models.py) does
not establish a playable drum family in the modeler.

| Path | State and observable | Boundary to test |
|---|---|---|
| [Key and wires](../../src/submediant/piano_action.py#L96) | The [scale](../../src/submediant/piano_string_scale.py#L63) sets wire properties. Unisons have detuning and combined impedance. A shift can omit a wire. A shared force drives the selected wires. | Resolve separate forces on a common hammer. Keep an omitted wire available to ring through the bridge. |
| [Hammer](../../src/submediant/piano_hammer.py#L85) | Unilateral power-law compression with optional delayed reflections and fractional time offsets. Integration ends on separation with retreat or at the time limit. The [H01 study](luthier2-experiments.md#l2-h01--midpoint-hammer-contact) bounds isolated, reflection-free integration error. | The hammer needs the motion already present at the strike point. A delayed return within a blow is different from carrying the previous blow's state. |
| [Pedals and board](../../src/submediant/piano_action.py#L162) | Key and pedal intervals, selected sympathetic receivers and release envelopes shape the dry response. [Fixed-end force](../../src/submediant/piano_physical_observation.py#L13), [panel mobility and radiation](../../src/submediant/piano_panel_radiation.py#L112) provide distinct physical probes. Local mobility can change decay. | A decay adjustment cannot send another wire's velocity back into contact. Trace energy both ways through the [family bridge](../../src/submediant/luthier_bridge.py). Check the [playable piano](../../src/submediant/piano_equipment.py) separately. |
| [Bar geometry](../../src/submediant/bar_geometry.py#L38) | An undercut beam solve can yield effective modes. [Struck bar response](../../src/submediant/struck_bar_response.py#L10) uses a normalized decaying contact pulse and up to eight signed damped modes. [Xylophone shape weights](../../src/submediant/xylophone_runtime.py#L30) already encode strike position. | Preserve modal mass and shapes at contact, suspension and pickup before reducing to kernels. Effective gains alone do not determine mobility in m/s per N. |
| [Mallet performance](../../src/submediant/mallet_performance.py#L118) | [Recipe compilation](../../src/submediant/mallet_recipe_compiler.py), [xylophone](../../src/submediant/xylophone_dsp.py) and [marimba](../../src/submediant/marimba_dsp.py) provide finite response paths. [Transfer study](../../src/submediant/mallet_transfer_study.py#L24) separates fit, validation and held-out pitches for [response graphs](../../src/submediant/mallet_response_graph.py). | Retain the empirical tilt and pulse controls. Compare moving contact with the same fitted modes before spending parameters on more modes. |
| [Pocket](../../src/submediant/equipment_dsp.py#L341) | Pitch selects swept oscillation and event-seeded noise. Duration controls the tail. | Preserve exact WAV replay and the historical bow-zone mapping per [EQP-18](../requirements/equipment-performance.md#L558). |
| [Rock v1](../../src/submediant/percussion_dsp.py#L21) | Four fixed membrane ratios accompany a noise transient. A 24-sample average of absolute head motion controls wire noise on snare events. | Preserve [legacy definitions](../../src/submediant/percussion_legacy.py) and [factory dispatch](../../src/submediant/percussion_factory.py). An event-gated wire cannot buzz from an adjacent tom alone. |
| [Rock v2](../../src/submediant/percussion_models.py#L167) | Kick, snare, high, low and floor toms, hat, ride and crash have piece-specific controls. Shared hat state selects a profile. Choke or closure shortens a voice. [Preparation](../../src/submediant/percussion_preparation.py#L66) shapes dense plates with partials and band noise, toms with modes and noise, kick with multiple pitch sweeps, snare with head, wire and contact layers. | [Prepared hits](../../src/submediant/percussion_acoustics.py#L69) reproduce envelopes. A two-plate definition alone gives no relative gap or contact impulse. Keep the seeded events, zones, accents, ghost strokes and calibrated Dot outputs as comparisons. Floor-tom transposition and alternate zones are authored adaptations. |

## Piano mechanisms worth separating

* **Restoring force and felt memory.** [Resonant Grand](https://github.com/cyrcule/ResonantGand/blob/1f0ba8f7daed7e1bf708101642479e5c3047859d/src/piano.cpp#L525)
  distributes the blow over patches on each wire and retains a short
  compression history. [PMS](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/piano.rs#L633) uses rate-sensitive
  force against a moving string. A faster attack and a slower unloading
  curve can produce the same impulse. Compare force against compression
  on both branches, contact duration and rebound speed. Isolate finite
  width first by comparing the suppression of high partials at equal work.
  Then change the memory law with width fixed.
* **Unison and aftersound.** [Pajupilli](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/piano.h#L2) has two
  transverse directions per wire, a weaker sideways connection, and a
  shared board at each time step. [PMS](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/piano.rs#L1036) provides
  a cheaper comparison for fast common motion and slow aftersound,
  including duplex resonance. In [Resonant Grand's board](https://github.com/cyrcule/ResonantGand/blob/1f0ba8f7daed7e1bf708101642479e5c3047859d/src/board.cpp#L183)
  spatially distributed bridge attachments offer a test of reduced versus
  detailed coupling. Begin with two wires. Excite them in phase, in
  opposition and singly. Measure decay slopes, transfer to the silent
  wire and bridge work before introducing multiple microphones.
* **Wire construction and axial energy.** [Resonant Grand's scale](https://github.com/cyrcule/ResonantGand/blob/1f0ba8f7daed7e1bf708101642479e5c3047859d/src/piano.cpp#L38)
  separates wound inertia from core bending. Alter core radius at fixed
  total line density and retune the fundamental. Track partial stretch
  and decay separately. Its [finite-slope coupling](https://github.com/cyrcule/ResonantGand/blob/1f0ba8f7daed7e1bf708101642479e5c3047859d/src/piano.cpp#L663)
  and [PMS's transverse products](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/piano.rs#L1159) offer different
  tests of sum-frequency peaks. A quadratic output can create peaks
  without draining any transverse energy. Check the transverse energy
  change and axial bridge force alongside the spectrum. An axial coordinate
  in a [design preview](../../src/submediant/luthier_design.py) is insufficient evidence of that exchange.
* **Release and action.** [Resonant Grand](https://github.com/cyrcule/ResonantGand/blob/1f0ba8f7daed7e1bf708101642479e5c3047859d/src/piano.cpp#L771) uses
  local damper preload and felt motion. [Pajupilli](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/piano.h#L20)
  projects damping by mode and leaves the highest register undamped.
  Test a pad at a node and an antinode, fractional pedal, sostenuto capture
  and re-pedaling during release. Keep the board and other sustained keys
  ringing when stopping one key. [DustyTable's mechanism](https://github.com/aike/DustyTable/blob/95db756f1563b50ee120641cd7686458130ffbd2/Source/dsp/Mechanics.cpp#L23)
  suggests driving housing modes from stop impacts and tracking different
  press and return thresholds. Its [local substeps and filtering](https://github.com/aike/DustyTable/blob/95db756f1563b50ee120641cd7686458130ffbd2/Source/dsp/VinylEngine.cpp#L69)
  suggest a convergence check for key and pedal noise. The turntable is
  a contact analogy only.
* **Other keyboards.** [Pajupilli's tine](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/tinepiano.h) connects
  two swing directions to a lossy tonebar. Its [reed](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/reedpiano.h)
  converts gap motion into asymmetric capacitive current with a shared RC
  stage. Add these as separate resonator and pickup choices. Vary pickup
  offset at fixed vibration to distinguish transduction harmonics from
  mechanical overtones. A celesta instead needs a struck plate and box.

## Bars, plates and mallets

[Pajupilli's designs](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/bars.h#L5) separate an uncut glockenspiel
(about 1 : 2.76 : 5.40), xylophone (1 : 3) and marimba (1 : 4).
These ratios describe their designs, not targets for every maker.
Its [beam calculation](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/bars.cc#L38) motivates a thick-bar shear
and rotary inertia correction. Vary thickness at fixed pitch and check
higher bending modes against an independent mesh. A lateral strike can
also excite [torsion](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/bars.cc#L108). Opposite sides of a bar
should reverse the torsional contribution while retaining symmetric
bending. A microphone or pickup exactly on the centerline can hide it.

For the same effective modes, compare three distinct exciters.

1. Retain the current exponential response and use [STK ModalBar](https://github.com/thestk/stk/blob/6aacd357d76250bb7da2b1ddf675651828784bbc/src/ModalBar.cpp#L53)
   as a low-cost example of hardness and position controls.
2. [PMS](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/mallet.rs#L1322) shortens a prescribed sine-power pulse
   with velocity. Its tubular bell branch instead integrates a moving
   hammer at twelve substeps against a tube displacement estimate. Compare
   force bandwidth at fixed impulse separately from absolute energy.
3. [Pajupilli](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/bars.cc#L1179) carries ringing into a restrike,
   with [contact and damper dynamics](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/bars.cc#L1276). Separate the
   effect of the moving bar from hysteresis by switching one on at a time.

A tube, box or fan belongs at the resonator. [PMS](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/mallet.rs#L1400)
drives a cavity with excitation and fundamental motion and has two fan
openings per revolution. Compare that one-way response with pressure
loading the bar through the same aperture. Sweep the [tube](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/bars.cc#L93)
through tuning and look for splitting of resonances and a change in
bar decay. Modulating pickup gain alone can also create sidebands.
Keep celesta box estimates traceable to the [source's caveats](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/research/celesta.md).
For tubular bells keep perceived pitch and the lowest measured mode
separate. For steelpan or other metals, compare [PMS upper-mode growth](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/mallet.rs#L1361)
with a passive transfer using energy by mode and a disconnected control.

## From independent kit hits to interacting bodies

| Piece | Mechanism to isolate | Observable and confound |
|---|---|---|
| All toms | [Pajupilli membrane](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/membrane.h#L3) uses Bessel shapes, rotated angular pairs, added air mass and stretch-dependent tension. Its [tom](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/tom.h) couples two heads through the cavity. [PMS](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/drums.rs#L552) blends detuned pairs and a residual field. | Strike center, half radius and rim at several angles. Sum energy across each angular pair before comparing rotations. A centered circular patch suppresses non-axisymmetric modes. A point microphone can introduce additional nulls. Separate lug splitting from coupling between heads. |
| Kick and bass drum | [Pajupilli kick](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/kick.h) distinguishes rebounding and buried beaters, resonant head port and pillow. | Preserve incoming velocity and vary post-impact beater restraint. Record secondary contacts and decay of each head. Then vary vent area alone. The current programmed glides cannot establish a pressure return. |
| Snare | [Pajupilli](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/snare.h) separates wire lift and slap, brushes and cross-stick. [PMS](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/drums.rs#L807) motivates unilateral contact and sympathetic buzz. | Measure wire contact fraction, onset delay and decay against tension for ghost and accent strikes at matched velocity. With no snare event, excite a neighboring tom. Disconnect the transfer path and require silence at the wires. Retain a separate rim and shell port for cross-stick. |
| Crash and ride | [Pajupilli cymbal](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/cymbal.cc#L460) distinguishes stick tip, shoulder, bell, brush and mallet. [PMS](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/drums.rs#L686) distributes modal and residual energy with strike strength. | Sweep position across bell, bow and edge. Compare the delay of high-band growth versus low-band depletion. Hold residual noise fixed, then disable it. Check the effect of a moving choke point against the current release envelope. |
| Hi-hat | [PMS](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/drums.rs#L594) changes losses of ringing voices under pedal closure. [Pajupilli](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/hihat.h) allows lift, tilt, wobble, rim contact and squeezed air. | First test continuous damping on an open hit. Then close with no stick, reopen, and vary seat tilt and closing speed separately. Track first contact, contact arc and release impulse. A quieter open sample cannot predict a foot-only impact. |

Adjacent families can reuse the same force and velocity measurements.
[Hand drums](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/handdrum.cc#L247) need palm area, angle and lingering
contact. [Timpani](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/timpani.h) retune ringing modes and use
anchored ratios, so test continuity across pedal motion separately from
the accuracy of a kettle model. [Triangle and cowbell](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/metalperc.cc#L201)
add a moving grip or choke. [Blocks](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/woodperc.cc#L125) couple
a roof to a cavity. For [shakers](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/shaker.h) compare explicit
grains with [STK's stochastic collision process](https://github.com/thestk/stk/blob/6aacd357d76250bb7da2b1ddf675651828784bbc/src/Shakers.cpp#L6)
using distributions of inter-impact intervals over fixed seeds.
[Scrapers](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/scrapers.h) distinguish ridge crossing, stick-slip
and rattling pins. Double scrape speed at fixed tooth spacing to test
event rate independently of resonator pitch.

## Following the references

* The [PMS survey](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/docs/PHYSMOD_MATH_AND_REPOS.md#L15) points to
  NESS and STK for strings. Following those repositories into percussion
  gives [NESS PlateEmbedded](https://github.com/Edinburgh-Acoustics-and-Audio-Group/ness/blob/14c7b47e4cb32eda09bc75ad938cff90d5ff245b/src/PlateEmbedded.cpp#L9) with an
  optional nonlinear solve, its [air-grid interface](https://github.com/Edinburgh-Acoustics-and-Audio-Group/ness/blob/14c7b47e4cb32eda09bc75ad938cff90d5ff245b/src/Embedding.cpp#L15)
  and a [modal plate alternative](https://github.com/Edinburgh-Acoustics-and-Audio-Group/ness/blob/14c7b47e4cb32eda09bc75ad938cff90d5ff245b/src/ModalPlate.cpp#L10). Use the
  grid as an offline comparator for boundary and air loading. Match
  dimensions, supports, loss, force footprint and observation point before
  comparing modal frequencies. [STK Mesh2D](https://github.com/thestk/stk/blob/6aacd357d76250bb7da2b1ddf675651828784bbc/src/Mesh2D.cpp#L5)
  credits Van Duyne and Smith's waveguide mesh. Its rectangular geometry
  makes it a useful dispersion check on a rectangle. A circular tom calls
  for a different boundary.
* The [same survey](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/docs/PHYSMOD_MATH_AND_REPOS.md#L16) leads to
  [DDSP-Piano](https://github.com/lrenault/ddsp-piano/blob/e868b7ccd3fe31b39132048a72561d7fcf1b465f/README.md) and through it to [Magenta DDSP](https://github.com/magenta/ddsp/tree/676aa9d8016e9b0e962d02cb9133081439e4a435).
  [The DAFx configuration](https://github.com/lrenault/ddsp-piano/blob/e868b7ccd3fe31b39132048a72561d7fcf1b465f/ddsp_piano/configs/dafx22.gin#L46)
  uses 16 voices, 250 Hz control frames, 16 kHz audio, inharmonic partials
  and filtered noise. Use the [authors' method](https://doi.org/10.17743/jaes.2022.0102)
  to motivate a held-out decomposition into partial drift, decay and
  residual spectrum. Compare dry signals below a common Nyquist limit
  after matched filtering. A learned residual cannot identify a hammer
  law or resolve sub-millisecond contact. No weights or datasets were used.
* [Resonant Grand's bibliography](https://github.com/cyrcule/ResonantGand/blob/1f0ba8f7daed7e1bf708101642479e5c3047859d/docs/en/physics.md) connects
  [Chabassier and Duruflé](https://inria.hal.science/hal-00688679) to
  scale parameters, [Horváth and Szalai](https://past.isma-isaac.be/downloads/isma2016/papers/isma2016_0229.pdf)
  to wound stiffness, [Stulov](https://doi.org/10.1121/1.411912) to felt,
  [Bank and Sujbert](https://doi.org/10.1121/1.1868212) to longitudinal
  coupling and [Chabassier, Chaigne and Joly](https://doi.org/10.1121/1.4809649)
  to string, board and air. These are citation leads. [Pajupilli](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/research/vibraphone.md#L510)
  flags [Bork's mallet study](https://publica.fraunhofer.de/handle/publica/269354)
  as abstract-only and [bar tuning](https://doi.org/10.1016/0003-682X(95)93953-F)
  as a secondary citation. Verify the originals before adopting constants.

## Ranked experiments

Each row is a proposed first comparison, ordered by leverage and how
readily a result can be challenged. The numerical margins are provisional.
Follow [LUT-10](../requirements/luthier.md#lut-10--luthier2-experiments)
before changing the model. Freeze controls, tolerances, units and the
decision rule before seeing results. Build the measurement in Luthier.
Record the unchanged path and the reference with revisions, rights and
hashes. Change one mechanism and repeat the identical measurement. For a new observable absent from the current path,
use an independent target and label it an agreement test. Never substitute
a zero for an unobservable force. Report verified, refuted or inconclusive
with the failing cases. An independent numerical solver checks the assumed
equations. Realism claims require calibrated external observations.

| Rank | Hypothesis and comparison | Proposed decision for every case |
|---|---|---|
| 1 | Carrying wire velocity into a second hammer strike improves the second impulse relative to a fresh strike. Use equal incoming speeds, one wire at three pitches and two opposite velocity phases. Compare to a converged independent mass and modal solve. | Reduce paired absolute impulse error by ≥50% where above numerical uncertainty, stay within 2% of target impulse in N·s and preserve isolated H01 behavior. |
| 2 | Moving mallet contact predicts upper-mode suppression better than the fitted pulse. Hold bar modes fixed. Cross soft and hard tips with three velocities and two positions. Use independently measured force histories or a refined contact solution. | Reduce absolute error of the upper-to-first mode energy ratio by ≥25% in dB and keep contact duration within 5% of target. Exclude fundamental nodes in advance. |
| 3 | A circular head with spatial forcing predicts tom nodes before any shell or air fitting. Compare normalized modal projections to quadrature over a finite footprint. | At center keep angular energy below −60 dB relative to axisymmetric energy. At half radius keep each normalized pair energy within 0.01 absolute of target. |
| 4 | A shared bridge transfers motion to an unstruck unison and separates common and differential decay. Compare with a passive two-wire reference at zero and small detuning. | Match receiver energy fraction within 0.01 and both decay rates within 5%. Zero coupling gives a silent receiver. |
| 5 | Local damper loading predicts partial-specific release under fractional pedal. Hold board and attack fixed. Compare nodal and antinodal positions against an independently integrated lossy pad. | Match the first four observable decay rates within 5%. The no-pad case preserves the free decay. |
| 6 | Reciprocal tube loading changes bar mobility across tuning. Compare uncoupled, one-way and reciprocal sweeps with a two-resonator impedance solution. | Both split peaks within 1% in Hz and loaded decay within 5%, with the original response at zero coupling. |
| 7 | A wire bed responds to other shells only through a connected path. Compare isolated snare and tom-only excitation to a refined head and wire solve. | Match wire onset within 1 ms and contact duty within 0.05 absolute. No wire work on the disconnected tom-only trial. |
| 8 | Two moving hat rims predict pedal-only contact that profile changes cannot generate. Sweep closure velocity at fixed gap against a refined two-body solution. | First contact within 1 ms, impulse within 5%, zero contact when the gap stays positive. |
| 9 | Nonlinear plate transfer predicts delayed high-band energy after a strong crash. Match initial low modes to a converged NESS case and compare linear and nonlinear runs without residual noise. | Reduce high-band energy curve RMS error by ≥25% over 0–150 ms, with no growth of total mechanical energy after release beyond solver uncertainty. |

Inject an observer and contact solver through the existing `pyiv` configuration
style used by the [mallet study](../../src/submediant/mallet_transfer_study.py)
and [percussion setup](../../src/submediant/percussion_config.py). Use
immutable Submediant definitions, fresh state per trial, shared state only
within the intended assembly. Log equal and opposite force, each surface's
velocity, relative compression, integrated work and dissipation before any
gain normalization. Repeat with half the time step and require convergence
well inside the decision margin. Check event ordering, block boundaries,
seeded replay and export separately. A proposal graduates to a playable
family only after the exported instrument retains the measured behavior.
