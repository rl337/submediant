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
