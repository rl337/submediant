# Batch 17 · Woodwind fields, delay and membrane coupling

## Frozen design on 3f4f4af

Test distinct mechanisms using exp(+iωt), SI dimensions, peak phasors,
1.2 kg/m³ and 343 m/s. All verdicts are scoped to these research
controls. Fail any limit to refute, leave missing evidence open.

### NF76 and P76a

Use [Yvhann](luthier2-sources.md#yvhann-bassoon-and-clarinet-acoustics)
as an independent solver for a cylinder of radius 8 mm and frustum of
radii 2 and 20 mm. Use 2.5 m and reserve 1.75 m. Drive unit volume
flow at the open end with the author's unflanged low-frequency load.
Compare 17 complex internal pressures including endpoints at 91, 233
and 401 Hz. Require normalized L2 below 1e−9 for exact propagation.
For the frustum replace it by 32, 64, 128 then 256 equal midpoint
cylinders. Require decreasing worst field error per length, final
below 0.01. For both lengths compare spacings of the first five
impedance maxima on a 0.1 Hz grid 10–600 Hz to exact propagation.
Require final spacing errors ≤0.2 Hz, retain coarse errors.

### P42a and P42b

[Planton](luthier2-sources.md#physical-modeling-saxophone) motivates
a third of the missing apex length and fixed 35 µs loop correction.
Use a 0.6 m cone from 4 to 16 mm with ideal release. Model the missing
volume as a shunt compliance and independently fit a bare extension to
the first resonance. Require fundamental agreement within 0.1 Hz and
a difference above 1% in at least one of resonances 2–4. Check the
compliance against the volume of the missing cone within 1e−12 relative.
For a separate one-pole low-pass at 48 kHz, poles exp(−2π fc/fs),
measure phase at 200, 450 and 900 Hz, corners 1500 and 3000 Hz.
Require residual over 0.01 rad with fixed correction and below 1e−6
with frequency-aware delay on a direct impulse transform. No Pd parity claim.

### P25a

Use [Dickens](luthier2-sources.md#flute-thesis) ModernFlute dimensions
through the first open trill hole. Isolate the downstream head section
with the hole as the sole open termination. Omit key, upstream stub
and end corrections. Treat the four downstream sections as cylinders
using midpoint radii. Compare a plane-wave transfer solution with an
independent lossless finite element pressure solve on a subdivided
duct. Require the first four closed-inlet peaks within 0.1% and the
upper two to move over 5 Hz without the 1.9 mm by 3.7 mm radius
chimney. Require total head length 200.7 mm within 1e−9 mm and
inertance within 1e−10 relative of the SI formula. This tests geometry
interpretation, not the pitch of a complete keyed flute.

### P40a and P40b

Use the [Dizi Modeler](luthier2-sources.md#dizi-modeler) isolated
render loop, 48 kHz, MIDI 69, static preset one with vibrato, noise
control and reverb off. Sweep breath 0.12, 0.4 and 0.8 with membrane
amount 0 or 1. Over one second require unchanged bore, nonzero membrane
output even below the internal 0.64 boost knee, and changed harmonic
content above it. Measure first absolute 0.001 crossing independently
of final half-second harmonic power at multiples 2–10 of 440 Hz
relative to fundamental. Unresolved steady fundamental excludes a
harmonic verdict at that drive.

For a native causal control use two coupled oscillators in normalized
time. The bore has unit frequency, growth coefficient b−0.4 and
cubic damping. The membrane has frequency 2, damping 0.3 and quadratic
restoring term 0.5. A spring of strength 0.4 drives the membrane.
Post processing omits reaction, reciprocal loading returns the opposite
force. Require post bore parity with bypass within 1e−6 absolute,
reciprocity to change the bore by over 1% relative RMS and shift the
linear threshold upward by over 0.001. At b=0.55 and 0.7 require
finite first bore crossing of 0.01 from 1e−4, later with reaction,
and nonzero second harmonic in the summed steady output. Verify
threshold independently by the imaginary-axis characteristic equation
within 1e−6. These normalized controls cannot match a player's pressure.

## Native control details before solving

For b in the stated units let bore displacement x obey
x″ = −x + (b−0.4−x²)x′ + r k(y−x) and membrane displacement
y obey y″ = −4y−0.3y′−0.5y²+k(x−y), k=0.4 and r=0 or 1.
Set k=0 for bypass. Initialize everything except x to zero. Measure
at 32 samples per nominal cycle for 200 cycles, using final 64 cycles
for steady RMS and the Fourier band around twice the strongest bore
line (±2 bins, norm above 1e−6 of fundamental). Use the real and
imaginary parts of the dynamic stiffness product minus k² to obtain
the first reciprocal onset. For the cone length comparison extend
the narrow end with inlet-radius cylinder. The compliance and the
extension are both closed at the player end.
