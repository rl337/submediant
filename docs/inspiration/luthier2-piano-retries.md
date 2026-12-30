# Batch 33 · Piano observation, pruning, loading and decay

## Registration on 98f2b5b

* RE27. Can the independently isolated [REF22 microphone](luthier2-piano-ports.md)
  replace a fitted observation? Use pressure to left output at the reference
  engine's default treble. Check all five bins and all keys against its
  analytic response before extrapolating. Keep the .45 setting as a changed
  control only. Use the [six RE21 events](luthier2-smooth-transfer.md)
  with separate key and velocity splits, plus the Cartesian product of
  48, 72 and velocities 32, 116, disjoint from the R01 fit. Require at least
  15% shape improvement over dry and no regression against R01 for each.
  Report full error. No refit or changing the host microphone.
* RE34. At the [P02b](luthier2-ports.md) pitches, grids, drive and pin
  counts, keep linear interpolation. Move the receiving string from .91
  to .58 and .79 in separate assemblies. Compare original round robin
  with ten modes ranked by absolute modal coupling from the complex drive
  to both receiver axes, divided by the minimum damped dynamic stiffness
  at the three fundamentals. Predict lower complex error at 64 pins
  and both original pruning versus thinning inequalities everywhere.
* RE45. After reproducing [XK02](luthier2-felt-contact.md) at 110 Hz,
  32 modes, repeat at 82 and 131 Hz, 48, 96 and 192 modes. Keep
  modes 17–32 as the fixed upper band. Require less than 0.1% relative
  change in its matched-work energy from 96 to 192 for each configuration.
  Use independent DOP853 spatial quadrature to match 5 mJ. Keep every
  original width, memory, release and two-rate numerical gate.
* RE46. [XK10](luthier2-piano-partials.md) with [XK32](luthier2-partial-drift.md)
  coherent carrier amplitudes in place of fixed windows. Keep original
  three host mixtures and all six partials. Add synthetic keys 53 and 71,
  velocities .42 and .71, stiffness .0005 and .0009, drift +4 and −4
  cents/s, seeds 103 and 127 at RMS .0002. Use independent analytic phase
  sums. Preserve original pitch, drift, decay, gain and residual limits on
  each row. No key-specific settings.

## RE27 · Isolated microphone

**Refuted for the microphone alone.** The [pinned engine](https://github.com/cyrcule/ResonantGand/blob/1f0ba8f7daed7e1bf708101642479e5c3047859d/include/grand/piano.hpp#L22)
uses unity treble. The [RE21 host](https://github.com/rl337/submediant/blob/dec7828/scripts/luthier2_holdout.cc)
sets room and stretch to zero and leaves that default intact. At this setting
the analytic direct term is one and the low-pass term has zero weight.
The independent REF22 pressure-to-output ratios agreed with unity within
1.12e−16 across 15 left-channel measurements. At .45 the maximum distance
from unity was .482. Thus the matched intervention is exactly the identity,
including phase. Applying it leaves every dry sample unchanged. No event
can meet the 15% improvement requirement. A nontrivial board or string
transfer would need different input and observation points.

Errors in percent. First six repeat the earlier controls. The last four
are fresh host captures, each reproduced byte for byte. R01 is the archived
whole correction. Both the dry and candidate columns are represented by D.

| MIDI | Strike | D shape | R01 shape | D magnitude | R01 magnitude |
|---:|---:|---:|---:|---:|---:|
| 48 | 76 | 44.213 | 35.043 | 63.232 | 53.641 |
| 57 | 76 | 69.555 | 62.008 | 85.735 | 79.999 |
| 63 | 76 | 36.180 | 15.269 | 49.621 | 22.061 |
| 72 | 76 | 24.580 | 63.544 | 34.865 | 81.321 |
| 60 | 32 | 30.083 | 9.100 | 48.896 | 32.130 |
| 60 | 116 | 38.318 | 14.289 | 52.168 | 24.681 |
| 48 | 32 | 37.841 | 35.196 | 61.428 | 54.864 |
| 48 | 116 | 47.042 | 37.630 | 64.527 | 55.459 |
| 72 | 32 | 16.120 | 37.982 | 23.210 | 53.437 |
| 72 | 116 | 30.217 | 72.904 | 45.068 | 93.636 |

SHA-256 of each new one-second float32 host capture, before preparation.

| MIDI | Strike | Digest |
|---:|---:|---|
| 48 | 32 | `9e5d0a8f99aa8b1a1e1691a2586a2909051afa39f0184d28292e41aba98b9d77` |
| 48 | 116 | `cb4f31439c7afb814708ab3ec91401126a54a5f333029d146f76d3d1fa1b71ff` |
| 72 | 32 | `7886350621d746299ede4f4b43d8b639233dc0665413ac1ad61a03c77041545d` |
| 72 | 116 | `3614665cd3ec488df213c6182de8a220fbfda3d925cc273db8cd54ebf534fe54` |

## RE34 · Receiver weighting

**Refuted.** Seven of nine 64-pin reductions improved. In the lowest
register two got worse. Thinning pins alone still cost more than pruning
at every position. With both changes, the pruning penalty also stayed
smaller than the pin penalty everywhere. The last column is their signed
difference, normalized by the full dense response norm. The score ranks
isolated modal terms at the fundamentals. It does not account for phase
cancellation or off-diagonal damping across the sweep.

| First Hz | Position | Original pruning % | Weighted pruning % | Thinning % | Weighted both % | Difference pp |
|---:|---:|---:|---:|---:|---:|---:|
| 82 | .91 | .649 | .828 | 10.560 | 10.564 | −9.805 |
| 82 | .58 | 2.479 | 1.226 | 13.097 | 13.080 | −11.876 |
| 82 | .79 | .924 | 2.932 | 10.861 | 11.822 | −8.141 |
| 330 | .91 | 4.837 | .910 | 8.969 | 9.057 | −8.180 |
| 330 | .58 | 1.739 | .620 | 14.403 | 14.432 | −13.894 |
| 330 | .79 | 3.447 | .519 | 17.200 | 17.240 | −16.709 |
| 1320 | .91 | 3.974 | .314 | 15.507 | 15.507 | −15.195 |
| 1320 | .58 | 1.551 | .287 | 21.025 | 21.028 | −20.799 |
| 1320 | .79 | 3.004 | .323 | 32.659 | 32.660 | −32.352 |

## RE45 · Coupled hammer

**Refuted for the registered truncations.** The independent continuous
solve used 64 quadrature nodes, 1e−10 relative tolerance and an 80 kHz
maximum-step clock. Across 42 native releases, maximum work error was
.300 µJ and separation occurred by 6.917 ms. Against the independent
solve, upper fraction, loop and speed differed by at most .00647 dB,
.000057 mJ and .000043 m/s. The two rates agreed on the failed sign.

At 768 kHz, increasing width raised the upper fraction in every row.
Memory increased both the loop area and rebound magnitude as predicted.
The last two columns are changes from the memory-free broad impact.

| Hz | Modes | Width dB | Loop mJ | Rebound % |
|---:|---:|---:|---:|---:|
| 110 | 32 | +.253 | .232 | 5.92 |
| 82 | 48 | +3.672 | .188 | 7.66 |
| 82 | 96 | +4.090 | .188 | 7.65 |
| 82 | 192 | +4.347 | .188 | 7.65 |
| 131 | 48 | +1.216 | .262 | 4.18 |
| 131 | 96 | +2.176 | .262 | 4.16 |
| 131 | 192 | +2.617 | .262 | 4.16 |

The 96 to 192 point-contact upper fractions changed by 5.83% and 9.75%.
That fails the .1% gate. The continuum result remains unresolved. A
prescribed pulse isolates spatial averaging in XK31, whereas here the
string motion feeds back on the pulse itself.

## RE46 · Moving carriers

**Verified on five mixtures.** The same nominal-pitch search follows six
partials together. The injected [envelope](../../src/submediant/partial_drift.py)
projects onto each local chirp before fitting the log slope. The
[original story](../../tests/fixtures/acceptance/partials/decay_mask.json)
still reproduces the treble error. The [new story](../../tests/fixtures/acceptance/partials/moving_decay.json)
rejects a substituted fixed projection. No string tuning changed.

| Key | Fixed worst per second | Moving worst per second | Correct RMS | No drift RMS | Excess damping RMS |
|---:|---:|---:|---:|---:|---:|
| 60 | .009483 | .000271 | .0002023 | .12073 | .05966 |
| 48 | .008716 | .000317 | .0000344 | .06157 | .03587 |
| 79 | .378744 | .000241 | .0006249 | .39979 | .09044 |
| 53 | .012554 | .000952 | 4.87e−11 | .08525 | .04645 |
| 71 | .047340 | .000315 | 8.14e−11 | .25975 | .07507 |

Maximum pitch and drift errors stayed below .00477 cent and .01956 cent/s.
Noise gain errors stayed below 3e−15. Wrong fits retained over 99.97%
of error and exceeded the correct error by at least 144 times. Keys 53
and 71 use analytic phase sums and therefore test implementation agreement.
Only the original three use [external DDSP controls](luthier2-piano-partials.md).
No claim about unrestricted noise fits or recorded pianos follows.

## Replay

[Registration](https://github.com/rl337/submediant/tree/ee8bfb1),
[comparators](https://github.com/rl337/submediant/tree/8421bbf/scripts)
and [paired drivers](https://github.com/rl337/submediant/tree/691681d/scripts).
Use a scratch checkout at `691681d`, the CI Python dependencies and Linux
x86-64. RE27 additionally needs the authorized private R01 zip and the
[RE21 capture directory](luthier2-smooth-transfer.md#replay), including
the compiled host. Use the archive preparation, pinned hashes and rights
from those studies. No samples or external source are redistributed.

```sh
d=build/luthier2/batch33
mkdir -p "$d/old"
export OPENBLAS_NUM_THREADS=1 PYTHONPATH=src:tests
git archive dec7828 src | tar -x -C "$d/old"
PYTHONPATH="$d/old/src" python scripts/b33_receiver.py > "$d/receiver"
python scripts/b33_felt.py > "$d/launch.jsonl"
python scripts/b33_piano.py "$d/launch.jsonl" > "$d/before"
python scripts/b33_piano.py "$d/launch.jsonl" --trial > "$d/after"
```

The native baseline matched the earlier run byte for byte, as did the
repeat trial. Local SHA-256 values in the order above follow.

```text
de426776bebaa015f9d52f3219eeeb8ecfe7efcda6d1b28d88d5876e27920819
d6f2b8d78db17c3f96588857f271c425d97c244848d31ecdcdc0c847939d2734
5f28afcc5d87e3c916e18bb16946b70fc60510d6c83af1e8f388785794b3f217
d733ca6109a62d5b80153d364ca3d278d69300e93b0b0b56c9940be2be13edab
```
