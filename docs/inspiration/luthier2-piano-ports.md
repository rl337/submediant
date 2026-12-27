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

## Results

**XK31 verified for prescribed loading** · `taloneth_force_patch`.
[PatchWork](../../src/submediant/piano_ports.py) projects each held
frame onto a complex modal sinusoid. Its integrated impulse acquires
the rectangular hold sinc in time and the patch sinc in space.
Squared magnitude divided by twice modal mass gives energy at release.
The same pulse drives each width without normalization. Relative L1
error over the 18 energy vectors stayed below 6.12e−14. The largest
96 to 192 mode change was 0.06951%, for point loading at 82 Hz.

| Fundamental Hz | Width mm | Upper µJ at 48 modes | At 96 | At 192 | Total mJ at 192 |
|---:|---:|---:|---:|---:|---:|
| 82 | 0 | 290.912 | 294.893 | 295.098 | 134.621 |
| 82 | 20 | 222.591 | 223.748 | 223.752 | 132.687 |
| 82 | 40 | 93.198 | 93.259 | 93.260 | 127.338 |
| 131 | 0 | 110.197 | 110.522 | 110.545 | 84.149 |
| 131 | 20 | 97.052 | 97.143 | 97.143 | 83.648 |
| 131 | 40 | 65.819 | 65.824 | 65.824 | 82.188 |

Increasing width from zero to 40 mm reduced upper work by 5.003 dB
and 2.252 dB respectively. Prescribing the pulse turns the drive into
an external actuator. The injected energy exceeds the original hammer's
9 mJ because the replay wire has different mobility and cannot reduce
the imposed force. These figures cannot establish the energy or
spectrum of a coupled strike. Leave [XK02](luthier2-felt-contact.md)
unchanged and repeat convergence checks for any future feedback law.

**REF22 verified on isolated board taps** · `taloneth_paired_receiver`.
[PortTransfer](../../src/submediant/piano_ports.py) uses complex ratios
with a common clock. Multiply discrete board impulse by 48000 to get
frame-average newtons. At 1500 Hz the following magnitudes show why a
single pressure correction would confound key position with radiation.

| Key | Bridge velocity / force (mm/s)/N | Left pressure / velocity Pa/(m/s) |
|---:|---:|---:|
| 40 | .657 | 17.84 |
| 64 | .256 | 344.93 |
| 82 | .633 | 108.60 |

Across all five frequencies the largest key spread was 10.651 dB
in motion and 17.533 dB in neutral left output. Motion and pressure
taps were unchanged by microphone gain. For treble g, microphone
transfer is g + (1−g)a/(1−(1−a)z⁻¹) with a = 1−exp(−2π·1080/48000).
All 60 complex observations agreed within 1.74e−7 absolute.
The three ratios reconstructed output within 1e−10 relative.
The 256-frame flush applies only to the microphone pole. The
pressure-to-velocity result is specific to location, window and
drive. A single bridge velocity cannot recover the entire board.
The full key, string and room response remains outside this test.

## Replay

Run `PYTHONPATH=src:tests python -m unittest test_piano_ports test_felt_contact`.
The [action adapter](../../tests/acceptance/pianoports.py) checks the
archive hash and compares all controls. Injecting point-only work
or treating the whole chain as microphone response fails the stories.

For regeneration use the [capture revision](https://github.com/rl337/submediant/tree/4aaac6437cd3a27216aed069da512bfd43bb1857/scripts/portcapture)
from the checkout root. Use the pinned Resonant Grand source above
and its [two-thread table](luthier2-archive.md#piano-build-control)
with SHA-256 `33ad70bf067d07240dc4f6c95b2ce9f4e33397b9d9668610b1151c35d99641cb`.
Set GRAND to the external source root and TABLE to the directory
containing instrument.inc. On Linux with GCC 14.2 and Python 3.13 run
in a scratch checkout to avoid writing over retained observations.

```sh
mkdir -p build
g++ -std=c++20 -O2 -pthread -I"$GRAND/src" -I"$TABLE" scripts/portcapture/board.cpp "$GRAND/src/board.cpp" "$GRAND/src/flight.cpp" -o build/board
build/board > build/taps
PYTHONPATH=src OPENBLAS_NUM_THREADS=1 python scripts/portcapture/freeze.py build/taps
```

The raw stream contains six little-endian float32 values per frame,
ordered impulse, local velocity, left and right raw pressure, then
left and right microphone output. Keep only the complex summaries,
the native force and independent energies. Check decoded values if
numerical libraries or ZIP writers differ.
