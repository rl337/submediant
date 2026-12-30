# Batch 35 · Lip geometry and autonomous brass filter controls

## Registration at 61827a2

### RE61 · Does opening geometry select a different sustained note?

A player can reach a final tension from above or below. The fixed-width
slit in [RE54](luthier2-brass-continuation.md) converged to a single note
where both paths survived. An opening between curved lips gets wider as
it opens further. Predict that a parabolic opening, matched to the same
rest area, enables two distinct sustained notes at one fixed vent, final
tension and pressure. This is a numerical geometry test. No measured
human lip opening or empirical hysteresis is available.

Freeze RE54 first. Keep its 2.8 m stepped guide, vents, supplies, 50 and
145 Hz starts, all final tunings, clocks and continued states. Verify
the passive load with the independent RE51 pressure and flow chain
including all original limits. Additionally require all impedance maxima
above twice the characteristic impedance and their adjacent spacings to
match the independent chain within .1 Hz on the same .1 Hz grid.

At normalized gap g, integrate the positive part of the height
.3 mm × (g − (x/9 mm)²). Test gaps 0, .25, 1, 2 and 3, both positive
and reverse pressure differences of 2400, 4600 and 7800 Pa. Check the
signed pressure due to volume flow against independent width integration
and a scalar pressure balance root, within 1e−7 Pa, including closure.
Compare the old rectangular law at rest. Then keep the same oscillator
and replace only the area law. Retain the four synthetic controls, two
reed pairs, level, stability, shortest-period checks on both windows,
prefix checks and ≥700 cent matched pair rule from RE54. A failed
calibration stops scoring. No switch trial.

### XA38 · Can native control inputs recover the attack brightness?

A synthesized brass attack should brighten with the player's gesture.
[RE58](luthier2-brass-continuation.md) used the host's changing filter
frequency. Predict the schedule using only the public gesture, filter
and envelope settings. Preserve 48 kHz, 48 samples per block and all
seven RE58 drives. Add .42 and .60 without tuning. Reserve two separate
trajectory controls changing key and velocity together to (54, .4) and
(67, .95), both at drive .5. These isolate pitch and velocity effects.
Freeze plain and tapped host output twice, retain byte-identical original
seven, and require native control error below 1 Hz maximum on all eleven
schedules. Compare against fixed 3800 Hz and a one-block lag, both
required to miss by over 1 Hz on every schedule.

For the nine matched MIDI 60 attacks require the original gates on
every row. Keep the native hybrid excitation, bell shelf, resonance,
low and band mixture and onset and register tests. Predict from local
inputs alone. Require ≤10 ms onset error, ≤.05 absolute fraction error
above 2 kHz, at least four of five early labels, no consecutive early
octave or twelfth errors and five correct late windows. Check isolated
filter output on measured input separately at the old relative L2
limit of 1e−5 with the observed cutoff and require the fixed filter to
miss by over .01. Report predicted versus observed cutoff filter errors.
No host amplitude, frequency sequence or waveform enters the autonomous
candidate. Evidence of cutoff agreement alone cannot pass the attack test.
