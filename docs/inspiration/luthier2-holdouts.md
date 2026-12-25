# REF14 and REF16 — Do the original observation filters transfer?

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

## Frozen before capture on 97972f5

The [R01 archive](luthier2-archive.md) pins four private observation profiles. Keep all taps and matched development controls unchanged. Require byte identity of each rebuilt development source, prepared audio and filtered calibration replay. Reject missing, duplicate or changed captures. Run two independent upstream processes per control. No fit, selection, alignment, tuning, added room or substitution. One report per instrument. Judge every held-out case separately and require all in a family to pass.

| Case | R01 control | Held-out controls | Hypothesis |
|---|---|---|---|
| piano | MIDI 60, velocity 76/127 | MIDI 55 and 67 at 76, then MIDI 60 at 48 and 104 | Frozen correction reduces normalized shape error by at least 15% relative on every case |
| pluck | Open A2, string 2 | Open MIDI 40, 50, 55, 59 and 64, respective strings 1, 3, 4, 5 and 6 | Same 15% gate |
| bow | MIDI 50, string 3 | MIDI 51, 52, 53 and 54 on string 3 | Same 15% gate |
| surface | 33⅓ rpm | 45 rpm at fixed 40 particles per metre | The corrected groove stays at or below 25% absolute error. Report the dry change too |

Keep R01's first second, 48 kHz mono or first stereo channel, polyphase resampling to 24 kHz, independent 0.75 peak scaling and PCM16 quantization. Compare the native dry and corrected renders separately against each target with Luthier normalized spectral shape error in percent. Save full-spectrum magnitude error alongside. The original absolute groove gate tests agreement only. Measure the dry baseline on the unchanged R01 native instruments before enabling the frozen observation layer. All cases remain private development and held-out diagnostics. This cannot establish mechanical equivalence, acoustic level or generalization beyond the named probes.

## REF14 refuted across families

IR02–05 reproduced the four calibration cases exactly. Five of fourteen held-out controls passed. Negative drops indicate increased error. Calibration rows are excluded from the transfer count.

| Capture | Role | Dry shape % | Filtered shape % | Relative drop % | Dry magnitude % | Filtered magnitude % | Gate |
|---|---|---:|---:|---:|---:|---:|---|
| piano-60-76 | Calibration | 35.0484 | 8.2648 | 76.42 | 48.1118 | 16.0302 | Pass |
| piano-55-76 | Held out | 23.8445 | 28.9171 | -21.27 | 41.2280 | 40.0317 | Fail |
| piano-67-76 | Held out | 53.7997 | 18.8818 | 64.90 | 72.1912 | 37.8771 | Pass |
| piano-60-48 | Held out | 31.4746 | 8.4977 | 73.00 | 45.7808 | 23.6432 | Pass |
| piano-60-104 | Held out | 37.9440 | 12.4311 | 67.24 | 51.7042 | 22.9615 | Pass |
| pluck-2 | Calibration | 35.6562 | 6.8146 | 80.89 | 52.7907 | 9.6290 | Pass |
| pluck-1 | Held out | 19.3166 | 18.4126 | 4.68 | 40.7025 | 48.6059 | Fail |
| pluck-3 | Held out | 36.9967 | 56.6896 | -53.23 | 50.7498 | 73.4532 | Fail |
| pluck-4 | Held out | 66.9162 | 59.4286 | 11.19 | 90.7263 | 79.2603 | Fail |
| pluck-5 | Held out | 43.1182 | 25.6388 | 40.54 | 85.8677 | 41.2027 | Pass |
| pluck-6 | Held out | 46.6461 | 52.5394 | -12.63 | 105.3741 | 74.6276 | Fail |
| bow-50 | Calibration | 38.4154 | 9.4207 | 75.48 | 80.5515 | 49.9190 | Pass |
| bow-51 | Held out | 16.7979 | 52.4039 | -211.97 | 47.1537 | 96.3708 | Fail |
| bow-52 | Held out | 12.0020 | 38.6547 | -222.07 | 36.6247 | 68.9703 | Fail |
| bow-53 | Held out | 17.2885 | 43.6603 | -152.54 | 29.7161 | 71.2072 | Fail |
| bow-54 | Held out | 24.8087 | 39.4062 | -58.84 | 42.1946 | 65.9525 | Fail |
| surface-0 | Calibration | 27.8820 | 4.2270 | 84.84 | 143.8927 | 138.6480 | Pass |
| surface-1 | Held out | 27.5883 | 7.4782 | 72.89 | 239.4518 | 253.8542 | Pass |

* Resonant Grand passed both new velocities and the higher key. The lower key regressed. Test pitch and velocity independently again in RE21.
* Pajupilli passed only on course 5. Pitch changed with course, so RE22 needs the same pitch on several strings.
* PMS regressed on all four stopped pitches. RE23 should test whether the correction learned individual harmonics. REF20 first checks that a method can separate these from stationary coloration.
* DustyTable passed at 45 rpm. One additional speed and one fixed seed cannot establish general transfer.

## Private replay

The [inventory](luthier2-comparison-inventory.md) credits the pinned projects and records reuse constraints. The [capture host](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/scripts/luthier2_holdout.cc) calls upstream APIs. The [native voices](../../src/submediant/luthier_reference_voices.py) reproduce the private R01 controls using Submediant types. The [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_holdout_trial.py) applies the original 2049 taps downstream with 1024 samples of delay compensation. Only source digests, code and measurements belong in Git. Keep all 54 target, dry and filtered WAVs private.

Start with the [verified archive and REF15 builds](luthier2-archive.md), including the generated piano table, g++ 14.2.0 and rustc 1.85.1. Run from the repository root with fresh destinations.

```sh
set -eu
root=build/luthier2/REF15
out=build/luthier2/REF14
mkdir -p "$out"
GRAND_TABLE="$root/num2" bash scripts/luthier2_holdout.sh "$root" "$out/capture"
for i in piano pluck bow surface
do
  set -- --instrument "$i" --archive build/luthier2/Luthier2-private-R01.zip --captures "$out/capture"
  python scripts/instrument_study.py luthier reference-holdout "$@" --output "$out/$i-before.json"
  python scripts/instrument_study.py luthier reference-holdout "$@" --baseline "$out/$i-before.json" --samples "$out/$i-private" --output "$out/$i-after.json"
done
```

| Voice | Dry SHA-256 | Paired SHA-256 |
|---|---|---|
| piano | `64fe9064cc7431cb6b05d3bb840b94afd71efb304d078e8f497f7276c958853b` | `c802bd3443168101a6d5e9fb789696357722c3cd83a2d2c28457f8105953d4a5` |
| pluck | `6e361f29e04804b70090abd2b0ecc2c03276d22d9ae2f64681fa354ccab04413` | `69b8b4ae61bbef7099ab2583b34fc77ed2fe279eeec72c232ec8b603708937c0` |
| bow | `d541b33bd312d593c9c62a5cb500ffd8b02e6d0a52d4b1707376a6885ae7a885` | `ca86cd55aad05efb62c59ab53f790e8a846d4a42dc6cd48eca8382103ef793e8` |
| surface | `305e3a33f48a5403d6c0fb020ef35c758408df552b6e5407d76f7f5149de3652` | `c8aa40f78f34d675a77a6e07fabac01ac54b40412c2ce64a3b2e1fc1ffd353cc` |
