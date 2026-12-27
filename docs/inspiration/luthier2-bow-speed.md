# REF21 · Can bow travel isolate speed from normal load?

## Registration at 367c907

Before comparing stopped pitches, ask whether a shared speed axis can
leave bow pressure and gain independent. No stopped pitches, transfer
filters or previous scoring cases enter this test. The dry native
[stroke](../../src/submediant/luthier_reference_voices.py) currently
exposes velocity and pressure. Inspect where each goes. Do not rename
note velocity as bow speed or assume a physical conversion from wave units.

Test the manual position route in [PMS](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/bowed_string.rs#L2231-L2239)
(MIT or Apache 2.0). Predict that doubling ramp slope doubles mean bow
speed within 5% while mean effective normal load stays within 5% of its
original value at each pressure. Require the mean speed to stay within
5% of its command and vary by at most 5% across pressures. Require both
seeds, unchanged output energy after observation, bitwise repeatability
and positive finite means. Any failed bound disqualifies the route.
A pass would still need a documented scale and an independent native
control. No fitting and no physical speed claim.

Run fresh single cello voices at 48 kHz, MIDI 50, velocity .82, no vibrato
or ambience, defaults otherwise. Fix output gain. Set manual position
at frame i to .5 + speed × i / (48000 × .05), using .04 and .08 in
engine wave units, pressures .35 and .65 and seeds 37 and 61. Read
actual velocity and [capped normal load](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/bowed_string.rs#L2470-L2486)
after the second oversampled tick of frames 7200 through 11999. Use
arithmetic means over the same 100 ms interval for both channels.

## Result

**Manual travel refuted as an isolated control. REF21 remains open.**
All eight runs were finite. Instrumentation left the original summed
squared output unchanged, and the repeated traces matched exactly.
Mean speed tracked within 0.668% and doubled within 1e−12 relative
error with no change across pressure settings. Load rose in every pair.

| Seed | Pressure | Mean speed slow → fast | Effective load slow → fast | Load change |
|---:|---:|---:|---:|---:|
| 37 | .35 | .039795 → .079591 | .37285 → .71469 | +91.7% |
| 37 | .65 | .039795 → .079591 | .53330 → 1.09156 | +104.7% |
| 61 | .35 | .039733 → .079466 | .27576 → .59471 | +115.7% |
| 61 | .65 | .039733 → .079466 | .46352 → .94739 | +104.4% |

The [force target](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/bowed_string.rs#L2323)
depends on absolute target velocity. On the native side,
[HarmonicStringSource](../../src/submediant/bowed_dsp.py) uses velocity
for both spectral weights and amplitude. A matched speed study needs
an independent speed input and calibrated load at both contact points.
Keep RE23 blocked. No native playback or transfer correction changed.

## Replay

Run `PYTHONPATH=src:tests python -m acceptance run taloneth_bow_load`.
[BowIsolation](../../src/submediant/bow_return.py) measures the
[paired observations](../../tests/fixtures/bowspeed/means.jsonl) stored
as seed, pressure, speed command, mean velocity and mean load.
The [frozen capture](https://github.com/rl337/submediant/tree/66691d9/scripts/bowspeed)
uses Rust 1.85.1 and NumPy. Run `bash capture.sh DIR` with an expendable
clean export of the pinned PMS src directory under DIR. The script adds
two readouts after building the unchanged engine. Run
`python reduce.py DIR/probe.txt` to compare means. The original trace SHA-256
is `228e016d960eef981f2afa8566da58c97c5bdddd5f45430f397473421f0e64e9`.
