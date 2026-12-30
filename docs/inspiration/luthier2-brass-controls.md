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

## RE61 result · Refuted

The rectangular comparator matched the archived continuation byte for
byte both before and after extracting the signed flow calculation in
`GuideBreath`. The injected trial changes the area multiplier from g to
g√g. The integrated slit and independent pressure root agreed in all 30
cases within 9.1e−13 Pa, with exact rest agreement. At 4600 Pa, flow
contributed 209.46 → 105.96 Pa at quarter opening and 1424.96 → 1868.98
Pa at twice rest. Both loads passed RE51. The two independent methods
gave identical peaks and spacings on the grid.

| Vent | Peaks in Hz | Adjacent differences in Hz |
|---|---|---|
| 0 | 36.8, 91.9, 147.5, 221.1, 275.8, 331.8, 405.3 | 55.1, 55.6, 73.6, 54.7, 56, 73.5 |
| .5 | 79.3, 92.2, 245.8, 275.9, 348.1, 421.1 | 12.9, 153.6, 30.1, 72.2, 73 |

The original RE51 sweep retained 8 → 9 lip and 18 → 18 reed cases,
zero lip pairs and two reed pairs. All four synthetic controls, prefix
checks and constant-tuning identities passed. The table counts
continuations that passed both windows, out of six per row. A dual
survival requires the **same** pressure on both approaches.

| Final tuning (Hz) | Vent | Rectangular → curved survivors | Dual survivals | Curved range across supplies (cents) |
|---|---|---|---|---|
| 50 | 0 | 0 → 0 | 0 → 0 | — |
| 50 | .5 | 0 → 0 | 0 → 0 | — |
| 95 | 0 | 4 → 5 | 2 → 2 | 58.69 |
| 95 | .5 | 4 → 6 | 2 → 3 | 146.71 |
| 145 | 0 | 3 → 5 | 1 → 2 | 63.54 |
| 145 | .5 | 0 → 2 | 0 → 1 | 0 |

More trajectories survived (11 → 18 of 36). Every dual survival
(5 → 8 of 18) still landed at zero separation at the meter resolution.
Neither geometry yielded a single 700-cent pair. Keep the rectangular
default. RE40 remains blocked. For RE65, first check independent
pressure–opening data and the possible self-sustained branches at
the same supply and resonator load before another continuation trial.

## XA38 result · Supported for held attacks

The injected `BrassCutoff` adapts the
[Brazz envelope](https://github.com/GreasyCratez/Brazz/blob/5c122f1f166f64498f68c04e12d691ee62b506aa/src/br_engine.h#L133-L160)
and [filter controls](https://github.com/GreasyCratez/Brazz/blob/5c122f1f166f64498f68c04e12d691ee62b506aa/src/br_engine.h#L539-L564)
by GreasyCratez ([MIT notice](brazz-license.txt)). A single-precision
envelope advances every sample. Each block takes its entrance value,
then applies pitch, velocity and envelope offsets in octaves to the
base frequency. The candidate uses the nominal resonance setting.
The only external measurements used for scoring are read **after**
the local predictions have been formed.

Both hosts repeated exactly, agreed with each other and retained the
seven original outputs. All 500 blocks per gesture passed. Peak
absolute errors in Hz follow.

| Key, velocity | Drives | Predicted | Fixed | One block late |
|---|---|---|---|---|
| 60, .8 | 9 | .00315 | 13448.88 | 172.79 |
| 54, .4 | 1 | .00152 | 8417.79 | 122.39 |
| 67, .95 | 1 | .00661 | 16840.00 | 225.55 |

With measured filter input the maximum relative L2 error was 9.23e−8
with observed controls and 9.50e−8 with predicted controls. The fixed
control missed by at least .262. In the complete local attack test the
fixed RE37 comparator failed all nine brightness checks. RE58 repeated
7/7 with observed trajectories. Signed errors are local minus host,
with the brightness column in fractions of energy above 2 kHz.

| Drive | Fixed RE37 | Predicted XA38 | XA38 onset (ms) |
|---|---|---|---|
| .20 | −.054672 | −.040807 | −1 |
| .28 | −.054735 | −.041502 | −1 |
| .35 | −.055034 | −.042240 | −1 |
| .42 | −.055568 | −.043124 | −1 |
| .50 | −.056438 | −.044302 | −1 |
| .60 | −.057857 | −.045971 | 0 |
| .65 | −.058653 | −.046854 | 0 |
| .71 | −.059631 | −.047923 | 0 |
| .80 | −.061085 | −.049478 | 0 |

All nine retained five early matches and passed the register checks.
They remain systematically darker, with just .000522 margin at .80.
Only MIDI 60 at velocity .8 was scored for audio. The two additional
gestures test joint changes in key and velocity only. Release, glide,
wheel, LFO, real brass and perceptual equivalence remain untested.

The [acceptance story](../../tests/fixtures/acceptance/brasscolor/predict_cutoff.json)
compares every predicted block to three unique numerical schedules.
The 6000-byte fixture contains only block frequencies in Hz, extracted
from the tapped host as little-endian float32 with
`taps.reshape(11,24000,5)[[0,9,10],::48,1]`. Rows 0 through 8 agreed
exactly. The fixture contains no audio or source code.

## Replay

Use [the archived driver at f8f5a03](https://github.com/rl337/submediant/blob/f8f5a03/scripts/b35_brass.py).
The [protocol](https://github.com/rl337/submediant/tree/6cd14f4)
and [control driver](https://github.com/rl337/submediant/tree/4302582)
precede intervention. In that replay checkout follow the
[batch 34 environment and host instructions](luthier2-brass-continuation.md#replay)
through preparation of the pinned headers, `drive33/a` and `host.cpp`.
Use the same compiler, Python and BLAS settings.

```sh
d=build/luthier2/brass35
mkdir -p build/luthier2/brass34 "$d"
git show 4a078b7:scripts/b33_drive.py > "$d/prev.py"
git show d72ebf9:scripts/b34_brass.py > "$d/prior.py"
export PYTHONPATH="src:tests:$d" OPENBLAS_NUM_THREADS=1
python scripts/b35_brass.py capture
python "$d/prior.py" continuation > "$d/lips"
python "$d/prior.py" baseline > "$d/base"
python scripts/b35_brass.py spacing
python scripts/b35_brass.py baseline > "$d/observed"
python scripts/b35_brass.py lips > "$d/trial"
python scripts/b35_brass.py attack > "$d/attack"
```

The original `lips` and `base` match the batch 34 digests.
Additional local SHA-256 values follow.

| Artifact | SHA-256 |
|---|---|
| Left output | `05d3590b9a63d1c645235ed2a94df49eef68ace7c87712c3aa09084981f49f91` |
| Taps | `9ac4b0e10faa20f2c5e580710b9b273629e4637b28704d745d39e16681c464a1` |
| observed | `a698dd18a3c1a1ae6e5eb0f2c356953b8c8282c2c0351bf6adcdf247ad497119` |
| trial | `3f9caa7dd1c3a349a3939af70ce5d9267d7384abfde148863d6ee25d883b7939` |
| attack | `b3d2c5b05e9d560b63fc10c30f0e2a0dfe6460326c90c3cc169a0a237a61854e` |
