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
