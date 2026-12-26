# Batch 15 · What survives an edit?

## Protocol at f0ed8de

Use the [project credits and pins](luthier2-sources.md) for PMS,
FrankenSim, Resonarium and Pajupilli. These are independent local
hypotheses. No performance or listening claim follows from a numerical check.

* CORE13. On both original [piano gestures](luthier2-playback-fidelity.md)
  with 18 slots and 0.009 damping, predict that wire work excluding hammer
  contact is the largest measured stage. Time nested contact separately,
  count receiver and route work as sympathy and kernel and convolution as
  radiation. Capture full release. Use fresh sessions, plain then observed
  then observed then plain. Require all four stages positive, identical WAVs,
  and wire dominance in every observed take. Report paired overhead without
  correcting the clocks. The unobserved run is the baseline.
* RE24 after profiling. Retain both original piano keys and both kit
  velocities, both edits and the CORE10 limits. Freeze full settings first.
  Repeat full, reduced, reduced, full on each setting. Require observed
  18 versus 16 and 2048 versus 1024, changed IDs, repeatable nonzero PCM
  edits, whole and edit errors under 5% and 25% respectively, exact kit
  PCM parity and every reduced build plus render within two seconds.
  Score each family independently. No general speed claim.
* CORE06. On open guitar courses 1 and 2 and bars 69 and 72, use seed 17,
  tuning, loss, exciter, structure and guitar noise separately at 0, 0.5
  and 1. Predict stable per-part responses under reversed event requests,
  distinct nonzero levels and exact mint parity against seed 19 at zero.
  Keep unsupported bar noise explicitly excluded. Compare guitar playback
  and resolved bar responses. Fail on any mismatch.
* P03b. At full severity on guitar course 1, velocity 0.45, 4800 held
  frames at 24 kHz, compare an abrupt splice at frame 720 with a 480-frame
  cosine transition. Predict lower peak switch contribution in all five
  domains. Require active signal, endpoint and partition agreement within
  1e−12. Measure changes during ringing, without claiming a sustained pick.
* P01b. A directed attachment with material and signed force history must
  round-trip and reproduce both nodal loads exactly after JSON replay.
  Use 0, 2, −1 N. Swapping endpoints must reverse loads and each change
  of direction, material or history must change the record identity.
* P51a. A muted but running delay loop must match an audible reference
  after reopening. Use a unit impulse, three-frame delay, 0.8 return,
  mute frames 2–5 and compare against freezing the loop. Reassign at
  unchanged pitch, clear stale sound, then bend to five frames over four
  ticks. Require 3.5, 4, 4.5, 5 frames with no residual on silence and
  delay and waveform error below 1e−12. A skipped reset must be detectable.

### Contact and replay controls

For P03b add a prescribed ongoing drive through both endpoints,
a constant load of 1/48 per tick applied from frame zero through
1199. Convolve each complete endpoint response before mixing. This
tests linear superposition under a maintained load. Apply the same
step gate separately and check the mix against a direct running sum.
No nonlinear feedback or instantaneous change to stored energy is implied.

Independent references for P01b assign negative force to the donor
and positive to the receiver. For P51a a linear three-tick recurrence
puts 1, 0.8 and 0.64 at ticks 3, 6 and 9 before applying the mute.
Verify that an unconsumed reset would jump to five on the first bend.

### RE31 protocol after P03b

[RE06](luthier2-minimax.md) already provides the missing offline
bounded switch. Retest P03b once on both excitations in every domain
at 720, with 721 and 911 as additional switch positions. Keep span
480, first sample unchanged, last weight one, monotone increments
bounded by 1/120 within 1e−14. Predict strictly smaller switch
contribution than the abrupt splice for every comparison and no
increase over the cosine peak above 1e−14. Require the independent
capacity bound at the measured optimum to reach one within 1e−9
and to miss at 99% of that peak. Save abrupt and cosine observations
before applying the bounded law. No claim about real-time operation.

## Results

### CORE13 · Refuted

The radiating board dominated every observed gesture on this Linux
host. Its interval includes kernel construction and both radiation calls.
Hammer time is excluded from wire time. Each row gives milliseconds.
The overhead column pairs measured minus plain total time in opposing
orders. Its changing sign shows the noise in a single comparison.

| MIDI | Hammer | Wire | Sympathy | Radiation | Render | Overhead |
|---:|---:|---:|---:|---:|---:|---:|
| 60 | 0.174 | 20.49 | 3.52 | 2073.52 | 2105.47 | −152.48 |
| 60 | 0.175 | 19.19 | 3.46 | 2037.19 | 2067.62 | +21.23 |
| 67 | 0.418 | 19.47 | 6.32 | 2245.74 | 2282.24 | +98.44 |
| 67 | 0.301 | 26.53 | 6.67 | 2404.78 | 2449.20 | −48.21 |

Both keys reproduced the plain WAV in both instrumented sessions.
Interpret the relative cost only for this backend. Isolate kernel
construction from convolution before trying another piano reduction.

### RE24 · Piano refuted, kit verified

All runs reproduced the same gesture and WAV for a given setting.
The [full baseline](../../tests/fixtures/playback/full.jsonl) also
matched the full paths. Each row shows build plus render milliseconds
in order. Deltas pair runs 2−1 and 3−4. Only the reduced times are gated.

| Instrument and edit | Full | Reduced | Reduced | Full | Δ first | Δ second |
|---|---:|---:|---:|---:|---:|---:|
| Piano 60, .009 | 2209.83 | 2085.24 | 2119.67 | 2142.42 | −124.59 | −22.75 |
| Piano 60, .014 | 2074.87 | 2100.44 | 2158.71 | 2136.74 | +25.56 | +21.97 |
| Piano 67, .009 | 2135.99 | 2163.98 | 2345.41 | 2124.93 | +27.99 | +220.48 |
| Piano 67, .014 | 2086.35 | 2102.90 | 2091.09 | 2065.39 | +16.55 | +25.69 |
| Kit .45, 0 | 551.02 | 593.67 | 619.52 | 625.02 | +42.65 | −5.50 |
| Kit .45, 4 | 525.38 | 589.84 | 588.22 | 560.11 | +64.46 | +28.10 |
| Kit .70, 0 | 527.14 | 595.35 | 704.74 | 529.12 | +68.21 | +175.63 |
| Kit .70, 4 | 530.71 | 632.75 | 616.60 | 549.89 | +102.04 | +66.71 |

Piano PCM16 errors peaked at 0.1591% over whole signals and 20.66%
over edits. All eight 16-slot runs missed two seconds. The 1024-frame
kit reduction preserved PCM16 and passed the budget on both velocities,
although seven of eight pairs were slower. The invalid historical kit
timings remain excluded. The [paired sessions](../../tests/fixtures/playback/retry.jsonl)
and [stage clocks](../../tests/fixtures/playback/profile.jsonl) include
nanosecond times and effective settings. Do not gate CI on fresh latency.

### CORE06 and P03b · Stable identity, unreliable fade

All 15 guitar and 12 bar cases preserved order independence and mint
parity. All nonzero settings were distinct. The bars compare resolved
parameters, not radiation. PMS motivates independent part damage.
For P03b the peak additional step is the absolute difference of the two
endpoint signals multiplied by the change in blend weight. Smaller is
better. The full-scale measurements below are synthetic.

| Domain | Pluck splice | Pluck fade | Maintained splice | Maintained fade |
|---|---:|---:|---:|---:|
| Tuning | 2.361e−6 | 2.590e−5 | 7.354e−5 | 3.602e−6 |
| Loss | 7.953e−7 | 8.839e−7 | 3.068e−5 | 4.259e−7 |
| Exciter | 3.174e−6 | 3.406e−6 | 1.405e−4 | 8.060e−7 |
| Structure | 1.642e−9 | 6.069e−12 | 2.947e−9 | 7.692e−12 |
| Noise | 2.351e−9 | 1.012e−11 | 1.751e−9 | 9.407e−12 |

The cosine prediction failed on tuning, loss and excitation after
a pluck. All five maintained drives improved. Maximum replay error was
below 6e−17. No conclusion about perception or nonlinear friction follows.

**RE31 verified.** Both controls replayed within 1.4e−18. The maximum
bounded-to-abrupt ratios across six trials per domain were 0.00344,
0.00353, 0.00203, 0.01914 and 0.07143 respectively, rounded up.
All 30 improved over both controls and passed the capacity test.
The known future histories are essential to this result.

### P01b and P51a · Verified in isolation

The directed history recovered both load signs exactly. Reversal,
material and reordered force samples all produced distinct identities.
FrankenSim is a conceptual reference only. No external host was used.
For the Resonarium-inspired delay, muting preserved the expected
echoes exactly. Freezing the delay missed by 1.0. Reassignment at
unchanged pitch left zero stale output and all four bend delays were
exact. Injecting an immediate jump fails the test. These are local
state checks without a host synthesizer or voice allocation policy.

## Replay

Use Python 3.13.18 and NumPy 2.5.5 on Linux x86-64 with one OpenBLAS
thread and `PYTHONPATH=src:tests`. The [measurement revision](https://github.com/rl337/submediant/tree/4143263b199e5231d2c7b73c4ec59d96f0ba8ece/scripts/history)
contains the original hosts. Start with a fresh `build/luthier2/history`
directory. Run `measure.py` then `retry.py` from that scripts directory
with the repository as working directory. Both append JSON lines.
Run `abrupt.py` for the raw wear references. The
[bounded comparison](https://github.com/rl337/submediant/tree/0d08fef3d1070ce0f9611b4703383f2c7aa13300/scripts/bounds)
preserves all 30 pre-change observations. Use the
[current stories](../../tests/fixtures/acceptance/history) for automated
replay with pinned clocks and fresh waveforms. The hosts are retired.
