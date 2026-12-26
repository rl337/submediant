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

## Reference preparation

[Isolated capture programs](https://github.com/rl337/submediant/tree/b3f7dbaf848fbbd4636dbe9171c665c3b211ca77/scripts/duct)
predate the product changes. Run hosts.py at that revision from the
root with the following pinned files in build/luthier2/duct17.
The script checks hashes before compiling or evaluating numerical
functions. Two runs on Linux with Python 3.13 and g++ in C++20 mode
gave byte-identical [controls](../../tests/fixtures/duct/controls.json)
(SHA-256 c27ae1462ed1d4747b8bfb9a0b7e529bb9ea7eddd762bdf3b9f2943db2ae085a).
Compare numerical values with the declared tolerances across platforms.
No upstream implementation or audio is distributed here.

| Upstream and role | SHA-256 |
|---|---|
| [Yvhann internal_field](https://github.com/Yvhann/bassoon-clarinet-acoustics/blob/7e579adbf5c55b74067926f7f6b4572d0fec7568/src/tmm_simulation.py#L399-L468), MIT, numerical functions only | ad6b85e8170c52de2e5e5c9c9cd69aaca70c857081b2cbc7e32a790725c6fc10 |
| [ModernFlute.xml](https://github.com/buha/flute-thesis/blob/7294fe5410f024338d95dc97f23a7d2efdbf633b/xml/ModernFlute.xml), selected dimensions, terms unresolved | 0abca6dd91145c7c2b37707dfdf4e7e9db8e42e027fa85ee396a53a363fa5496 |
| [Dickens XML reader](https://github.com/buha/flute-thesis/blob/7294fe5410f024338d95dc97f23a7d2efdbf633b/ParseXML.c#L283-L285), independent check of the 0.001 multiplier | 39e3571a01b75a6d2eab2629b03cfa535c1ed33ea420c111b56cf71dabeca925 |
| [Planton patch](https://github.com/mplanton/pm_sax/blob/a9218f6fa32fb5da94d25c74f219ededcc8d3ed8/abs/sax/dsp_B~.pd#L17-L36), parameter ideas only, terms unresolved | 25f285a4f6132668a9d968c03bdd1143ed9dd99c3d33d8d2bf0c0d7291d6e504 |
| [Dizi Instrument.cpp](https://github.com/wrisyours/Dizi-Modeler/blob/39400601cd541fb054b9a73a6c362593c2b104c4/Source/Instrument.cpp#L125-L193), isolated solver, redistribution rights unconfirmed | aed3c6bc551c936b02ba661c3586de0be3ed0a3f98868871c7bf34ea80e3b9f2 |
| [Dizi Instrument.h](https://github.com/wrisyours/Dizi-Modeler/blob/39400601cd541fb054b9a73a6c362593c2b104c4/Source/Instrument.h), static settings | fbcbed4dc4e4aa906be78ed0d4876fa51d318bd42f554958e480b57e00a25471 |

## Results

**NF76 and P76a verified.** For each of 12 cases propagate radius
times pressure as a sinusoid, then differentiate the pressure to get
volume flow. Compare with the externally generated field starting
at the same radiation pressure. Both quantities agreed within
1.74e−15 relative L2. With 32 midpoint cylinders worst pressure
error was 0.007303. With 256 it was 0.0001173 and all refinements
improved both lengths. Worst spacing error dropped from 0.4 to
0.1 Hz, one grid step. This is a test of lossless segmentation.

**P42a and P42b verified.** Missing cone volume agreed with the
geometric calculation. At matched fundamental the largest upper
difference was 2.963%. For the separate digital loop, analytical.py
records the fixed-delay residual of 0.01035 to 0.28553 rad. Using
the phase delay at the actual tone and corner reduced all six errors
below 4e−16 rad on this host. These results use a specified one-pole
filter, independent of Pure Data implementation details.

**P25a verified for the isolated geometry.** Four sections totaled
200.7 mm. Chimney mass agreed within 3e−16 relative. With 128 linear
elements per section and lumped mass, the finite element peaks with
the chimney were 416.78, 1195.92, 2024.99 and 2829.19 Hz. Removing it
gave 442.32, 1271.93, 2137.97 and 2989.28 Hz. The transfer solver
agreed within 0.0061% and both upper resonances shifted by at least
113 Hz. This discretization check does not cover cross-fingerings.

**P40a and P40b verified for the two separate controls.** Use constant
controls in place of the JUCE smoothing wrapper and a dry identity hall
at zero wet mix. Observe the bore before tuning feedback, the membrane
tap and the left output. The original noise term inside the membrane
branch remains active. The table uses zero-based ticks at 48 kHz.

| Breath | Peak membrane | Bore crossing | Membrane crossing | Output off / on |
|---:|---:|---:|---:|---:|
| 0.12 | 0.0005761 | 160 | missed | 168 / 168 |
| 0.40 | 0.011136 | 157 | 2784 | 162 / 163 |
| 0.80 | 0.37347 | 156 | 1021 | 160 / 160 |

Bore differences were exactly zero. At the two lower drives the dry
440 Hz line was below 1e−6 amplitude. Only the high drive resolved
a sustained comparison. Its harmonic power ratio changed by 0.07419.
In the synthetic system the one-way control changed the bore by less
than 2.21e−8 absolute. With reaction, the steady waveform difference
was at least 1.389 relative RMS, which includes accumulated phase drift.
Linear onset moved from 0.4 to 0.4050876842, within 2e−16 of the
independent characteristic root. Crossing lag was at least 1.178
normalized time units. The weakest second harmonic ratio was 0.00278
or higher using a Hann window. The synthetic coupling does not
estimate the construction or stiffness of an actual dimo.

Run the [five current stages](../../tests/fixtures/acceptance/duct)
with the acceptance harness. They retain the numerical controls and
adverse checks without depending on external tools at test time.
