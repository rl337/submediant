# Batch 30 · Piano contact and observation ports

## Frozen at 367c907

### XK31 · Prescribed loading

A wider hammer can change the force history and the spatial overlap
separately. Hold the former fixed. Measure the native [moving port](../../src/submediant/felt_contact.py)
force at 192 kHz for 6 ms with an 8 g hammer at 1.5 m/s, power 2.3,
stiffness 2e9, rate term 50 µs, mobility 1/60, three substeps, no echo
and one departure. Treat samples as constant forces over their frames.
The load is synthetic. No coupled contact retry.

Drive undamped one-metre sine strings of modal mass .004 kg, center
.13 m, at fundamentals 82 and 131 Hz, the latter reserved. For each
pitch test 0, 20 and 40 mm uniform widths at 48, 96 and 192 modes.
Use integer harmonic frequencies and the same measured pulse each
time. Independently advance displacement and velocity under each
held force with spatial weights from 48-point Gauss integration.
Compare to a frequency-domain work calculation. Require every
energy vector within 1e−9 relative L1 and energy at and above
2 kHz positive. Require total work and upper work to change by
less than 0.1% between 96 and 192 modes. Predict less upper work
at 40 mm than with point loading at both pitches, by over 1 dB at
192 modes. Deliberately ignoring width must miss that contrast.
Stop after these 18 cases. No matched-work or feedback claim.

### REF22 · Simultaneous taps

Measure a [Resonant Grand board](https://github.com/cyrcule/ResonantGand/blob/1f0ba8f7daed7e1bf708101642479e5c3047859d/src/board.cpp#L309-L342)
(MIT) independently of the strings at 48 kHz. Use full pins, no
room, near pair, lower microphone mix .20. At each key 40, 64 and
reserved 82 apply a .001 N s impulse to that bridge alone. Capture
velocity, both pressure channels and both microphone outputs together.
Repeat with treble 1 and .45 from rest. After 8192 samples set pressure
to zero and flush only the microphone for 256 more samples. Keep tap
sums at 187.5, 375, 750, 1500 and 3000 Hz including phase.

Predict that dividing the output by the simultaneous pre-microphone
pressure will recover the microphone transfer independent of bridge key.
Output divided by drive alone cannot distinguish a changing mechanical
response. Require identical velocity and pre-microphone taps across
treble settings, a greater than 1 dB spread across keys in both velocity
and neutral left output at one or more frequencies each, and complex
microphone transfer error under 1e−4 per bin and side against the
analytic one-pole shelf. Require all taps resolved above 1e−12.
Keep bridge mobility, pressure per local velocity and receiver separate.
The middle ratio includes spatial effects and finite-window truncation.
No smooth correction, holdout test or attempted RE27 here.

## Controls

Both host runs matched SHA-256
`b486a72473eff63d211e7daef7aa2f99c67cf9587f5c1679d87d7e4280f4fb45`.
The original hammer trace peaked at 29.9206223 N with .0162443352 N s
impulse. Retain the complete force, independent energy vectors and
simultaneous complex summaries in the [archive](../../tests/fixtures/pianoports/observations.npz),
SHA-256 `f440edc5d366e392f1b6b09e6904f6c53beb8fce2fc0243f098219e0e058da90`.
At unity treble the left output spread across keys was already
17.533 dB at 1500 Hz despite unchanged microphone settings. The
velocity and pressure traces were identical across treble settings.
