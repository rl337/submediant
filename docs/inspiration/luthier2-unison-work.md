# Unison contact and signed support work

## Protocol frozen on c4a743f

These are opt-in numerical piano studies. The [audition path](https://github.com/rl337/submediant/blob/c4a743f/src/submediant/piano_action.py#L96-L127)
shares a force by impedance and omits the shifted wire. Keep it unchanged.
A reduced modal experiment can carry the state of every wire even when
the hammer misses one. Use independent simulations for agreement. Compare
changes against explicit controls within this reduced problem. No claim
about recorded brightness or a particular grand.

Credit [Resonant Grand](https://github.com/cyrcule/ResonantGand/blob/1f0ba8f7daed7e1bf708101642479e5c3047859d/src/piano.cpp#L503-L532)
(MIT) for carrying motion to the hammer across impacts, local face
alignment and [distributed pins](https://github.com/cyrcule/ResonantGand/blob/1f0ba8f7daed7e1bf708101642479e5c3047859d/src/board.cpp#L151-L161).
Source SHA-256 values for piano.cpp and board.cpp are
c680c779f27a381df475d7a52b8b5cbb0844146a5dd7e2c203c56e4765ee98a2
and 5c5c8796f4271e52f66193ed73592c614feea1b5327e1fdbad5598213f0ae9ea.
The [Pajupilli and PMS review](luthier2-review-struck.md) motivates weaker
sideways motion and the rear duplex. Use original equations throughout.

Three 3 g speaking modes at nominal frequency times (0.998, 1, 1.002)
with free energy loss coefficient 3/s meet the same hammer. Attach each
to the local displacement of two 20 g board modes at 207 and 331 Hz,
loss coefficients 30 and 50/s, by 900 N/m springs. Sample the first two
sine shapes at normalized positions 0.36, 0.39 and 0.42. Pin reduction
interpolates each shape between the nearest grid points. Apply equal and
opposite forces at every spring. All contacts start at the resting wire
plane minus 1 mm with 2 m/s speed. Use PianoHammer defaults at nominal
frequency and one third of its felt stiffness per wire, offset a further
0, 15 and 30 µm from contact, compression only. End the 8 ms hammer
window only if the force has ceased and the hammer is receding.
The entire wire and board state then evolves freely.

Use a standalone adaptive DOP853 solve for the full contact equations,
linear matrix exponential for propagation between strikes, and a
repeat at tighter tolerance. Require per-wire impulses resolved within
1e−7 N s between reference runs, then agreement of candidate impulses
to 1e−6 N s and integrated hammer momentum balance to 1e−9 N s.
Any failed physical gate refutes the associated hypothesis. Missing or
unresolved controls leave the claim open.

### XK01 · Which wires received the blow?

At 220 Hz compare full and shifted hammer against the same independent
equations. Expect all intended wires to receive positive distinct impulses
(range greater than 1e−6 N s) even though equal impedances predict uniform
shares. Under shift omit contact on wire one alone. Require exactly zero
direct impulse and positive signed work above 1e−10 J from its bridge
over 8 ms. Check this work against receiver energy plus internal loss to
1e−9 J, and against zero response with support springs removed.

### P02a · Can the next blow feel the previous one?

At 110, 220 and 440 Hz strike all three wires twice. Reserve the peak
positive and negative mean speaking velocities from 60 through 90 ms at
integer 24 kHz frames in the reference. Keep timing and fresh launch
identical when carrying prior motion or resetting it. Require opposite
signs and agreement with each independent total second impulse to 2%.
Where the reset error exceeds 1e−6 N s require at least 50% improvement
and one resolved comparison per pitch. Preserve the full per-wire gates.

### XK03 · What drives the silent wire after release?

Start the 220 Hz model from rest except for 1 m/s on the middle wire.
Isolate three changes from the continuous pin reference, one at a time.
Add one lateral oscillator per wire (3 g, 1.01 times speaking frequency,
loss 2/s, spring 270 N/m), add one duplex oscillator per wire (1 g,
3.7 times speaking frequency, loss 8/s, spring 600 N/m), or interpolate
board shapes at four equal intervals, then sixteen. No hammer here.

Measure speaking energy decay as log of mean energies at 0.10–0.12
and 0.38–0.40 s divided by 0.28 s. Integrate signed bridge power on
the silent first wire to 0.40 s. Compare with a continuous-time modal
solution using a receiver energy plus loss balance. Require agreement to
1e−5/s and 1e−8 J, positive receiver work, and no total energy growth
above 1e−10 J per step. Require each attachment and coarse grid to change
both readings by more than 1e−6/s and 1e−10 J. Require the finer grid to
reduce both absolute deviations from continuous attachment. Disconnect
all support springs as a zero-transfer control.

## Reference and scope

The [frozen comparison](https://github.com/rl337/submediant/tree/9bbd7d03b3e0d7657287472e4e234e33599a8c4f/scripts/unison)
contains the standalone targets.py control. Run with NumPy, SciPy and
one BLAS thread at that revision and compare to
[the stored observations](../../tests/fixtures/unison/controls.json)
numerically. The adaptive solve limited steps to 1/96000 s and used
relative tolerances 1e−9 and 1e−11. Both runs selected the same frames
and all impulses agreed within 2.67e−10 N s. The zero-state impact is
the reset comparator for each subsequent blow. Only one speaking mode
per wire is retained. Agreement measures discretization and state
handling rather than realism.

The candidate uses classical fourth-order Runge–Kutta at 96 kHz for
the 192-frame hammer window and the injected BridgeSolver at 24 kHz
for free evolution. For a spring with relative extension e and stiffness
k, power into the wire is −k e times the wire velocity. Keep this term
signed. The control computes receiver work from stored energy plus
integrated loss on a 96 kHz grid for the longer support test.

## XK01 verified

The [shifted hammer](../../tests/fixtures/acceptance/unison/shifted_hammer.json)
changed the 220 Hz impulse vector from (13.521, 13.028, 12.541) to
(0, 18.050, 17.664) mN s. The skipped wire received 11.589 µJ of
bridge work and no contact impulse. Removing the bridge produced zero
receiver energy. Both the reference and energy balance agreed within
3.45e−13 J. Even the narrowest range of nonzero impulses was over
0.357 mN s. The maximum per-wire error was below 1.27e−9 N s.

## P02a verified

The [restrike](../../tests/fixtures/acceptance/unison/ringing_restrike.json)
tests these reference frames and total impulses in mN s. Signs refer to
mean velocity in the direction of hammer travel at the new launch.

| Hz | Reset | Positive frame | Positive impulse | Negative frame | Negative impulse |
|---:|---:|---:|---:|---:|---:|
| 110 | 43.0066 | 1472 | 37.6509 | 1737 | 41.2297 |
| 220 | 39.0901 | 1765 | 39.0633 | 1712 | 39.0195 |
| 440 | 33.2984 | 1459 | 30.9306 | 1486 | 34.2618 |

All six pairs resolved. The largest total impulse error fell to under
0.000024 times the corresponding reset error. Relative discrepancy
stayed below 1.07e−7. Per-wire errors were below 2.18e−8 N s and
hammer momentum balance in both contact studies was within 1e−16 N s.
A negative velocity at launch did not always increase impulse over
reset. Displacement and phase both evolve before the face arrives.

## XK03 verified

[Support motion](../../tests/fixtures/acceptance/unison/support_motion.json)
gives the following continuous-time reference. The rate compares two
energy windows. It can include beating and is not a modal loss factor.

| Change | Window rate per second | Net work into first wire, µJ |
|---|---:|---:|
| Continuous attachment | 3.472183 | 223.4776 |
| Sideways motion | 3.451167 | 208.6020 |
| Rear duplex | 3.502732 | 193.5229 |
| Four intervals | 3.455573 | 228.2767 |
| Sixteen intervals | 3.472131 | 224.6061 |
| Disconnected | 2.999903 | 0 |

Worst rate error was under 1.19e−11/s. Trapezoidal signed work on
the audio grid differed by up to 9.52e−9 J, close to the 1e−8 J limit.
No step gained energy. With sixteen intervals both deviations fell
below 24% of their four-interval values. The coarse grid changed
the rate nearly as much as adding the lateral oscillator. These cases
do not identify a particular piano's dominant aftersound mechanism.
