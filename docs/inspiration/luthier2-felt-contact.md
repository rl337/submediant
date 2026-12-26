# Batch 18 · Felt loading and reflected recontacts

## Protocol frozen on c4a743f

These are isolated mechanical tests. A new strike resets every coordinate.
Use SI units with positive motion into the wire. Freeze all host outputs
before adding a native provider. Require exact counts, resolved positive
impulses and every stated tolerance for verification. A failed limit
refutes that question. Missing or incompatible controls leave it open.
Reserve the specified held cases before scoring. Never tune to them.

### P34a, IR34 and P34b · Rate and escape

[Clayton Otey's qiano](https://github.com/claytonotey/qiano/blob/36513417ddbb0d5fb8d8668d4e231f80dc67e20b/src/hammer.cpp#L42-L89)
(GPLv2 text) distinguishes the derivative of powered compression from
the number of force-free frames that trigger escape. Compile the isolated
unmodified hammer at 192 and 384 kHz. Use its built-in three substeps.
Drive an 8 g hammer at 1.5 m/s into 30 kg/s one-way impedance with
stiffness 2e9 and exponent 2.3. Keep 9 ms. Prescribe a reflected velocity
at the port. An incident pulse of 7 sin²(π t / 2 ms) m/s returns inverted
from a fixed end after 3 ms. Set it to zero outside 3–5 ms. This is a
controlled input from another wave, independent of the hammer. No claim
about the number of contacts in a complete piano.

Count contiguous runs of force over 1e−4 N, each with impulse above
1e−6 N s. Count returns after the first run. For P34a test 0.25 and
5 ms of allowed silence and for IR34 hold out 2.75 ms, using zero
rate term. Require no short-policy return, at least one long-policy
return, and identical native and external counts at both rates including
the holdout. Require all first and last impulses and peak forces within
2% relative of the same-rate host, with host refinement below 1%.
Include a no-echo control at 5 ms.

For P34b hold escape fixed at 5 ms. Compare 0, 50 and 100 µs rate
terms. Require increasing first-contact work loss and decreasing
rebound magnitude versus zero rate with at least 1% change in rebound
at 100 µs. Integrate force against compression by trapezoids, retaining
the unloading branch and its zero-force end. Measure rebound by momentum
after the first pulse. Require the same force and impulse gates as above,
matching counts, loop energy within 0.05 mJ and rebound within 0.02 m/s
of the host. This tests a rate law, distinct from relaxing memory.

### P44b · A second separation rule

[Mark Pearson's Tao](https://github.com/MindBuffer/tao/blob/2b0941882bd51598a5bd6a08f02a7927f13615dc/libtao/TaoHammer.cc#L94-L128)
(GPLv2 text) counts completed impacts when the position crosses back
out of contact. Run its original update with damping 1, gravity zero,
the same mass, speed and imposed return as above, linear stiffness
80000 N/m and a prescribed displacement target with no port mobility.
Use 192, 384 and 768 kHz. Compare one allowed impact with four.
Require no return in the one-impact case, a stable positive return
count at four and no incomplete impacts. Compare both the force-run
and external separation counts. Require first and last impulses to
agree across refinements and with the host to 1% relative. This
compares only the isolated contact law with an imposed trajectory.

### XK02 · Width and memory under matched work

[Resonant Grand](https://github.com/cyrcule/ResonantGand/blob/1f0ba8f7daed7e1bf708101642479e5c3047859d/src/piano.cpp#L525)
motivates finite contact patches and a short compression history.
Test the two mechanisms independently. Use a lossless 1 m string
with 32 sine modes at multiples of 110 Hz, modal mass 4 g, struck
at 0.13 m. Average over a uniform patch and apply the same weights
to both force and measured motion. Use the 8 g nonlinear hammer
above with no instantaneous rate term. For the first contact adjust
initial speed independently in 0.1–5 m/s to leave 5 mJ in the modes.
Require absolute work error below 1 µJ and a complete first release
within 8 ms. The hammer input changes to match transferred work.

Compare a point with 40 mm width at zero memory. Predict at least
3 dB less energy in modes 17–32 for the broad patch. At 40 mm add
a relaxing branch of strength 0.5 multiplying the difference between
powered compression and its 0.25 ms exponential average. Clamp
total force to zero during separation. Require loop area to rise
by at least 0.05 mJ and rebound speed to change by over 1%.
Report upper energy fraction, work, force loop and final velocity
for all three cases. Freeze an independent DOP853 continuous
reference, verifying weights by spatial quadrature. Compare native
results at 384 and 768 kHz. Require upper fraction within 0.2 dB,
loop within 0.02 mJ and final velocity within 0.01 m/s of reference.
Widths are deliberately exaggerated to probe the spatial mechanism.

## Capture before native implementation

The two isolated hosts returned identical JSON on two process runs.
G++ 14.2.0 in C++17 mode links the qiano class unchanged with an empty
unused utils.h. Each trial begins with a fresh object. The velocity
ramp in each call has endpoints from the prescribed reflected packet.
For Tao compile the exact update method with a one-point target and
force tap. Invert position and velocity signs, scale velocities by dt
and stiffness by dt² and undo that scaling on measured force. Use
the integral of prescribed velocity by trapezoids for target motion.
Neither host includes an instrument or audio chain.

The qiano force comes from the beginning of the final third-step
and getX() observes the end of that step. Preserve those timestamps
in the comparison. That pairing produces a negative apparent loop
area even on elastic felt (−0.094 then −0.047 mJ). Report a separate
synchronous native loop to check dissipation. Use the first-contact
loop and momentum rebound for P34b as specified. Do not interpret
the asynchronous area as material energy. Tao reads both at the
start of the step.

For the string solve, the reference chooses and freezes each launch
speed at 5 mJ deposited work using 32-point Gauss–Legendre contact
averaging. Reuse those speeds unchanged in the independent native
stepping method and check actual work there. DOP853 tolerances 1e−8
and 1e−10 with maximum step 25 µs changed upper fractions by less
than 2e−10 absolute. The independent reference already contradicts
the width hypothesis. Keep the original gates.

## Findings

**P34a and IR34 verified on the imposed return.** The long window and
the withheld 2.75 ms each retained exactly one new force pulse at both
rates. A quarter millisecond admitted none, as did removing the return
at the long window. At 384 kHz the first impulse was 17.294 mN s and
the second 59.668 mN s in the native model. The external hammer gave
17.292 and 59.656 mN s. The prescribed return supplies energy. An
impulse larger than the first does not imply self excitation.

**P34b verified at fixed escape.** MovingPort eliminates the velocity
contribution of its own load algebraically in the compression rate,
then uses an explicit midpoint update. This differs from the host's
iterated slope estimate. Both observed two pulses at every rate setting.
Native first-contact readings at 384 kHz follow. Positive rebound
magnitude is speed away from the wire, estimated by impulse balance.

| Rate term µs | Aligned loop mJ | Rebound m/s | Peak N |
|---:|---:|---:|---:|
| 0 | 0.00018 | 0.662 | 34.72 |
| 50 | 1.986 | 0.531 | 29.92 |
| 100 | 3.074 | 0.435 | 27.59 |

Across the qiano comparisons, peak and impulse discrepancies were
below 0.185% and changes under refinement below 0.074%. Worst rebound
discrepancy was 0.000645 m/s or less. With the original offset between
force and compression, loop discrepancies were below 0.00154 mJ.
Interpolating native compression back to the force instant limited
first-contact apparent elastic loss to 0.000724 mJ across rates.

**P44b verified for the isolated linear collision.** One permitted
departure stopped the later collision. Allowing four yielded two
completed impacts at all three rates. At 768 kHz first and last
impulses were 24.000 and 30.134 mN s in both solvers to displayed
precision. Impulse discrepancies and refinement changes stayed
below 0.011%. No unconstrained dynamic grid participates in this test.

**XK02 refuted.** The distribution of force over a patch also changes
the motion that compresses the felt. At fixed work the upper share
rose by 0.253 dB in the native calculation, opposite the prediction.
The adaptive reference also gave an increase. The fixed-width memory
controls met their gates. The loop gained 0.232 mJ and rebound speed
rose 5.92%. The different launch speeds matter when interpreting
that increase.

| Width mm | Memory | Launch m/s | Upper share % | Loop mJ | Rebound m/s |
|---:|---:|---:|---:|---:|---:|
| 0 | 0 | 1.39884 | 1.7625 | 0.000013 | 0.84068 |
| 40 | 0 | 1.37672 | 1.8682 | 0.000013 | 0.80334 |
| 40 | 0.5 | 1.42551 | 2.0377 | 0.23227 | 0.85088 |

Values use 768 kHz. PatchImpact advances free modal motion exactly
between two half force impulses and integrates memory over the step
using mean powered compression. At both rates work error stayed
below 0.039 µJ, with the difference between hammer energy loss and
the sum of modal work and loop area below 0.053 µJ. The independent
solution agreed within 0.00094 dB, 0.000053 mJ and 0.000006 m/s.
The finite mode count and force spectrum remain possible explanations
for the failed width prediction. No retry or preset change here.

## Replay

Use the [frozen protocol](https://github.com/rl337/submediant/commit/70feae50a394522f72e6c93f8438f241848a118d)
and [capturing revision](https://github.com/rl337/submediant/tree/338651172c3da61be264412033747d788221b79c/scripts/felt).
Place the three files below in a new scratch directory. At that
revision run Python 3.13 with src and tests on PYTHONPATH and a single
OpenBLAS thread. Run scripts/felt/host.py with the directory argument
and scripts/felt/modal.py with no arguments. Compare the results with
the [frozen observations](../../tests/fixtures/felt) numerically on
other platforms. The host harness uses only numerical outputs. No
upstream source, recordings or compiled plugins are included.

| Original file | SHA-256 |
|---|---|
| [hammer.cpp](https://github.com/claytonotey/qiano/blob/36513417ddbb0d5fb8d8668d4e231f80dc67e20b/src/hammer.cpp) | cabd44fbd4ac63ed102f8a60dc9825dfce1f86a857dfdabd742f695c28c30fde |
| [hammer.h](https://github.com/claytonotey/qiano/blob/36513417ddbb0d5fb8d8668d4e231f80dc67e20b/src/hammer.h) | 856fc0473c75763a78bb893debef8f516ce68d68ea1a8072dadb82d14723015b |
| [TaoHammer.cc](https://github.com/MindBuffer/tao/blob/2b0941882bd51598a5bd6a08f02a7927f13615dc/libtao/TaoHammer.cc) | 38c010e2fce7e321faa58a8d993938707ad0d31b5c57f35dc51f4eea441fecaa |

The [current acceptance stages](../../tests/fixtures/acceptance/felt)
use the injected solvers and captured observations. Run
test_felt_contact for isolation, an analytical impulse check and
deliberately substituted providers. The full piano rendering path is
unchanged.
