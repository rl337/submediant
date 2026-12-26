# Batch 17 · Tone-hole interaction and propagation

## Frozen design from 3f4f4af

Use numerical reference agreement, positive downstream volume flow and
exp(+iωt). Keep the continuous [AIR01](luthier2-holes.md) BoreSolver
as the unchanged Submediant solver. No playback changes. A missing or
unresolved control leaves its investigation open. Failing a limit
refutes the corresponding claim.

### REF04 · Import qualifications

Check the [registered hashes](luthier2-sources.md#woodwind-geometry-controls-and-reed-references)
and inspect both [ACMT releases](luthier2-sources.md#air-column-modeling-toolkit-acmt)
and [5aola's clarinet](luthier2-sources.md#clarinetmodelling).
Require independent array counts and dimensions, actual hole state
consumption, area and pressure call sites and pitch indexing. Distinguish
assigned frequencies from sounding pitch. Reject unsubstantiated mappings.
Treat the earlier three-bin Octave execution as a compatibility pilot.

### XA01 · Moving the junction across a grid boundary

Can a subcell junction follow a moving hole without a discontinuity?
Use a 430 mm by 8 mm radius cylinder, a 15 mm by 4 mm radius side bore,
344 m/s and 1.2 kg/m³, the characteristic impedance divided by nine
at the foot. Sweep 17 equally spaced locations over 215 through 225 mm.
Use 0.5, 1 and 1.5 mm pad lifts, with effective open fraction given
by annular curtain area divided by throat area, ignoring fringing.
Compare the first two strict impedance maxima between 80 and 1200 Hz,
quadratic fit of log magnitudes at 0.5 Hz spacing. Use the continuous
SplitPort result and a nearest-site control on a 10 mm grid.
With cells of 10, 5 and 2.5 mm and the actual junction coordinate,
require each lift's worst peak error to shrink by a factor above three
per refinement, final error below 0.1 Hz and maximum fine-grid step
below twice the continuous maximum step. Snapping must exceed three
times the continuous step. This tests frequency-domain spatial sampling
only, without changing boundary state during a tick.

### P70a · Exterior pressures

Use the same main tube and foot ratio at 20 °C, 50% RH and 0.042% CO₂,
with two fully open unpadded holes of that radius and height, zero
protrusion, no wall losses. Place them at 220 and 250 mm or 220 and
340 mm. Withhold 220 and 290 mm. Use normalized inlet impedances from
the pinned ACMT tmmi function on 40.25–2450.25 Hz at 1 Hz spacing.
Solve for port flows independently with the host's isolated shunt,
series and upstream junction factors. Match its directed end convention,
then check reciprocal sensitivity separately. Require relative complex
L2 below 1e−8 per spacing, less than 1e−10 maximum change without
side holes, and a larger mutual impedance modulus at 30 than 120 mm
in the ratio four within 1e−10. Removing off-diagonal loads must
miss at least 1e−3 relative L2 per pair.

### P70b · Retuning the entrance

Give the disconnected network an entrance length offset chosen for
each pair by minimizing inverse magnitude at the host's first strict
peak over ±20 mm. Require the retuned first peak within two bins.
Predict that over 500–2450 Hz for each pair, RMS circular phase error,
mean absolute frequency error of the first two strict peaks there and
mean absolute depth error of the first two strict minima there all
decrease with the unretuned coupled network. Require phase below
1e−7 rad, frequency within one bin and depth within 1e−6 dB. Preserve
the 70 mm result separately. No physical accuracy claim.

### XA04 · Atmospheric and wall contributions

Cross 15 and 30 °C with 25% and 75% RH at 101325 Pa and 0.042% CO₂.
Use ACMT's tabulated thermodynamic factors and air absorption as inputs,
then independently predict a wide circular tube's wall correction.
Same tube and foot, no holes, 140–260 Hz with 0.1 Hz steps. Compare
ACMT loss type 1 with a separate transfer through the same air,
retaining atmospheric absorption but turning off wall losses.
Measure linearly interpolated half-power width and phase at 210 Hz.
Require widths within 0.01 Hz and circular phase within 1e−6 rad
for each state, at least 1 Hz broadening and phase change above
0.001 rad with walls. Check the old area call separately. ACMT
type 0 also removes gas absorption and cannot isolate wall loss.

### XA01 measurement repair before intervention

The original control produced no snapped step. Round-to-even sent
both ties (215 and 225 mm) to the 220 mm site. The sampled range
lay wholly inside that site's cell, leaving the adverse control
unresolved. Preserve the first result in history. Rerun before
implementing the trial with nearest-site ties toward the foot so
the final position changes site. Keep every input and limit and
the original continuous comparator.

## Evidence and replay

The [frozen host and comparator](https://github.com/rl337/submediant/tree/e4f865b54d7e5de8aef6717fb6e003923dec1bc0/scripts/holes)
precede the new providers. The [initial control](https://github.com/rl337/submediant/tree/81866219d53ad59530181ae71aa992acedf3dd91/scripts/holes)
preserves the uninformative nearest-site result. In that later archive
run observe.m under GNU Octave 9.4.0 with each ACMT revision in a
directory named for its full SHA and the two clarinet functions in
the working directory. Run the archived measure.py from the project
root with src and tests on PYTHONPATH. Two host runs yielded identical
[observations](../../tests/fixtures/holes). The [stage adapter](../../tests/acceptance/holes.py)
checks their SHA-256 before replay. Neither project has a confirmed
project-wide license in this review. Keep source code and original
instrument files outside the repository. The retained arrays measure
our synthetic cylinder and gas conditions only.

The ports file stores real then imaginary parts of seven columns by
frequency. They are normalized series B, shunt 1/C, dimensionless
upstream D, three pair responses and the bare pipe. The climates
file has one row per temperature and RH combination, giving °C,
percent, speed, density, heat ratio, viscous length and Prandtl number,
then five 1201-element vectors for gas attenuation in Np/m and real
and imaginary normalized inlet impedances without then with wall losses.
The stages replay generated double-precision responses. No physical
pressure or tuning uncertainty follows from numerical agreement.

### REF04 verified for interpreting the inputs

[Scavone at 1224538](https://github.com/garyscavone/acmt/tree/1224538478969a7bbeef4eaecedde9d5e517f770)
and [2a12c94](https://github.com/garyscavone/acmt/tree/2a12c94ebde6e71737bea5469ec938abe68b187d)
give the same sevenCylinders bytes. Seven 100 mm advances alternate
with six zero advances. The empty hole table's comment uses row 4
for state, but both actual [solvers](https://github.com/garyscavone/acmt/blob/1224538478969a7bbeef4eaecedde9d5e517f770/tmmi.m#L110-L123)
read protrusion there, then 1=open or 0=shut in row 5.
The [area argument](luthier2-sources.md#woodwind-geometry-controls-and-reed-references)
in the old tmm call becomes atmospheric pressure, while S defaults
to circular area. For a cylinder that leaves characteristic area
correct but corrupts air absorption. The later call supplies [] for
pressure, permits ten arguments and resolves the pressure default.
The identical tmmi files call sectionLosses with eight arguments
for the interacting sections used here.

[5aola's exporter](https://github.com/5aola/ClarinetModelling/blob/77c634017adbe9672aa712fada831639f0147c2c/clarinet_parameters/exporting_clarinet_impedances.m#L24-L63)
consumes width as wall width and X as closed, O as open in axial
order. Do not infer protrusion from wall width. The geometry and
configuration hashes match the [register](luthier2-sources.md#woodwind-geometry-controls-and-reed-references).
Octave counted 63 bore and 24 hole records, 677.8 mm accumulated
length, first and last holes at 166 and 552.4 mm and 46 fingerings,
each with 24 codes. The first written E3 has a D♯3 comment but the
[one-based frequency slice](https://github.com/5aola/ClarinetModelling/blob/77c634017adbe9672aa712fada831639f0147c2c/clarinet_parameters/get_clarinet_configurations.m#L61-L77)
starts at index 15, D3 at 146.8 Hz. This is consistent with B♭
transposition. The exporter indexes by fingering. A table entry is
insufficient evidence of actual sounding pitch.

### XA01 verified for dispersion with fixed positions

GridJunction uses the second spatial difference relation
sin(k′h/2) = kh/2 and applies its effective frequency to the continuous
solver, keeping the two physical tube lengths and split branch.
Nearest-site versus continuous maximum step in Hz was 4.387 versus
0.282 at 0.5 mm lift, 8.693 versus 0.556 at 1 mm and 12.329 versus
0.781 at 1.5 mm. Minimum error reduction was 3.998 per halving.
Worst final error was 0.02647 Hz with maximum step ratio 0.99987.
This is an interpolation comparison below the 0.5 Hz sample spacing.
A live time-domain grid would also need a state exchange test.

### P70a verified and P70b refuted

The [ACMT shunt model](https://github.com/garyscavone/acmt/blob/1224538478969a7bbeef4eaecedde9d5e517f770/tmmTonehole.m)
is an input. ExteriorNetwork enforces pressure continuity and flow
conservation backwards from the foot and solves the resulting linear
equations for outward flows. ACMT instead forms a nodal admittance.
Its [end row](https://github.com/garyscavone/acmt/blob/1224538478969a7bbeef4eaecedde9d5e517f770/tmmi.m#L258-L280)
includes hole-to-foot terms at half the hole-to-hole coefficient.
The reverse column stays zero. Reciprocal coupling is the local default.
Match the host direction only for this comparison.

| Spacing mm | Independent L2 | Matched direction L2 | Reciprocal L2 | Retune mm | Retuned phase rad | Peak Hz | Depth dB |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 30 | 0.33750 | 5.14e−14 | 0.01102 | +0.1943 | 0.02397 | 1.0 | 0.4793 |
| 120 | 0.07806 | 3.74e−14 | 0.01345 | −0.2536 | 0.02579 | 0.0 | 0.5712 |
| 70 held | 0.16069 | 2.36e−14 | 0.01259 | +0.4922 | 0.04322 | 0.5 | 0.6402 |

L2 errors are relative. Bare tube mismatch was below 4.74e−13 with
coupling enabled or disabled. The mutual ratio differed from four
by less than 2e−15. Retuning recovered all first peak bins. Matched
coupling recovered every upper peak bin and stayed below 1.18e−14 rad
and 9.17e−15 dB. But the retuned 120 mm case already hit both upper
bins. Two wins out of three refute strict improvement. Revisit with
a finer grid, sub-bin peak estimates and another spacing. No ranking
of real instrument accuracy follows from matching the host convention.

### XA04 verified with conditioned gas inputs

WallPropagation adds a complex boundary correction proportional to
viscous thickness divided by tube radius with the thermal term scaled
by inverse square root of Prandtl number. The gas state and absorption
come from ACMT. The four comparisons check propagation, leaving those
input laws unvalidated. Positive broadening occurred at every setting.

| °C | RH % | Gas width Hz | With walls Hz | Gas phase rad | With walls rad | Old vs new relative L2 |
|---:|---:|---:|---:|---:|---:|---:|
| 15 | 25 | 27.921 | 33.096 | −0.69692 | −0.70816 | 0.0002922 |
| 15 | 75 | 27.954 | 33.134 | −0.68555 | −0.69904 | 0.0001996 |
| 30 | 25 | 28.669 | 34.152 | −0.42803 | −0.49925 | 0.0003391 |
| 30 | 75 | 28.754 | 34.251 | −0.38851 | −0.46900 | 0.0001392 |

Maximum errors against the corrected reference were 2.85e−14 Hz and
1.12e−16 rad. Widths use power interpolation over identical sampled
curves. The old/new column compares the two direct wall-loss runs.

### Additional source hashes

Both ACMT revisions unless indicated, with instrument control files
already listed in the source register.

| File | SHA-256 |
|---|---|
| tmm.m 1224538 | 28e33e78250401c26b29bc4f7b50df70ac464b4e416fbf279c3692280ac00970 |
| tmm.m 2a12c94 | fb96442743ca92700f2e7bfc271710ba24c382d7ab23d570ecae2bb3158e7af8 |
| sectionLosses.m 1224538 | 7145d175be6a2f93cbe81ba2dea41594584d2c159ddc94615b9762b36405d57b |
| sectionLosses.m 2a12c94 | d6302a28f19e40f022ffbd1626409589277b939ad370e3c56d6e31ceecf52ba7 |
| tmmi.m | fdf4cef6911de46314a30a336d58135b60f98eec12ce5b3719b48a886cac0925 |
| tmmTonehole.m 1224538 | 9f9767dc99e5d63fb4408a1f5d36462a97a7b62cc0e5937871bbb41c72b01b26 |
| tmmCylCone.m | 73c656cfbc76be3ac51d09d5ffb32cafdd51ae815a8498ec9367fdfd105750aa |
| thermoConstants.m | 0f3dae0e3b1736c4afe5a1faea8e388bb2e2cb8085878b955cb9c263c9629360 |
| airLosses.m | 9d391ff4965a346d3f3ffa1097767df9b928c287365e2fbaac098ee7d0486ead |
| exporting_clarinet_impedances.m 77c6340 | eda9122e897d403af235dbb0927df3c28b0c288cac5cba386e32dbe87704e3ff |
