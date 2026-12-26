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
G++ 12 in C++17 mode links the qiano class unchanged with an empty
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
