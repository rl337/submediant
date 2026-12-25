# CORE08 and CORE09 — Construction changes through studio playback

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

## Frozen on 97972f5

The [original two-second target](luthier2-physical-modeling-families.md) and [CORE01](luthier2-preview.md) motivate reducing body state while preserving an audible edit. Use synthetic single events, local Submediant equipment and a default master mixer at 24 kHz. Hold the same authored and resolved event in every comparison. One trial per family, no tuning.

* **CORE08** — Cedar pluck at MIDI 45 on string 1 for 4800 frames with velocity 0.45. Raise the single rib from 7 to 12 mm. Compare 19 full mechanical coordinates against 16 shared bridge modes selected by the existing round-robin projection over the string registers.
* **CORE09** — Cello arco at MIDI 57 on string 4 for 4800 frames with velocity 0.45, default down-bow pressure 0.6 and seed 337. Shift the third body mode from 220 to 232 Hz. Compare all seven passive filters against the lowest five, preserving the longest decay and the same harmonic generator, gesture and rosin drive.

For each family predict that the reduced model completes every fresh build plus studio render in at most two seconds, keeps relative L2 error on full PCM16 output below 5% at both settings and reproduces the detailed edit vector within 25% relative L2. Require changed PCM at each fidelity, fewer retained coordinates or filters, exact control identity, support and deterministic replay. Report sub-second counts and speed change separately. No claim that fewer modes automatically make the whole session faster.

Use three independent sessions per setting in a warmed Python process. Include fixture creation, parameter application, studio layout and performance planning and rendering to complete WAV including tails. Split timing after session construction. Exclude imports, report diagnostics, disk playback and listening hardware. Retain all wall times, including slow runs. Measure detailed first and freeze the report before implementing the reduced path. Rerender controls to check evidence before trial. Times are machine-dependent. No external audio or production defaults are changed.

## Source and controls

[Resonant Grand](luthier2-sources.md#resonant-grand) motivated distinct model budgets. [CORE01](luthier2-preview.md) supplied the shared selection strategy. The local [bridge](../../src/submediant/luthier_strings.py) couples the six string pairs of transverse coordinates to the panel and air. Its response joins the calibrated dry Cedar output. The cello uses the [passive body](../../src/submediant/bowed_dsp.py) after the same harmonic source and [bristle contact](../../src/submediant/luthier_equipment.py). A shifted body mode is an effective parameter, without a claim of a corresponding measured material change.

The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_playback_budget_study.py) records SHA-256 of the complete WAV, render identity, resolved notes including bow gesture and implementation environment. Timings are monotonic nanoseconds. The report includes the native attack and partial-band diagnostics computed on PCM16 divided by 32768 outside the timing window. The fundamental and first four nominal harmonic ratios identify analysis neighborhoods only. Whole-signal and edit errors use the entire PCM vector, including release. The edit error divides the norm of the difference between preview and detailed changes by the norm of the detailed change. A response dominated by unchanged dry sound can have small whole-signal error yet fail this test.

## Results

Linux, Python 3.13.18, NumPy 2.5.5, one OpenBLAS thread. All 24 sessions finished within one second. The table shows three total times per setting and independent medians for each stage in milliseconds. Stage medians need not sum to the median total.

| Study | Setting | Model | Total times | Build median | Render median | Total median |
| --- | --- | --- | --- | ---: | ---: | ---: |
| CORE08 | 7 mm | Full | 203.3, 165.5, 156.9 | 20.1 | 145.4 | 165.5 |
| CORE08 | 12 mm | Full | 136.1, 144.7, 134.7 | 18.9 | 117.5 | 136.1 |
| CORE08 | 7 mm | Preview | 87.3, 90.7, 88.0 | 12.4 | 75.6 | 88.0 |
| CORE08 | 12 mm | Preview | 80.5, 90.8, 86.5 | 12.8 | 73.6 | 86.5 |
| CORE09 | 220 Hz | Full | 536.4, 385.7, 337.1 | 158.7 | 227.0 | 385.7 |
| CORE09 | 232 Hz | Full | 298.8, 313.1, 297.5 | 92.2 | 207.8 | 298.8 |
| CORE09 | 220 Hz | Preview | 341.1, 350.9, 314.0 | 101.9 | 212.1 | 341.1 |
| CORE09 | 232 Hz | Preview | 316.1, 328.8, 317.3 | 101.1 | 217.2 | 317.3 |

**CORE08 refuted.** Across six sessions, median time fell from 150.84 to 87.64 ms and maximum time from 203.30 to 90.76 ms. Whole-signal errors over 64,927 frames were 0.00234% and zero. The edit error reached **57.74%** against a 25% limit. A separate untimed replay found just three changed samples at full fidelity and two in preview, each moving by one PCM code. Quantization alone could dominate the comparison. Keep this failure and revisit in **RE20** when we can compare floating-point bridge and device responses with PCM sensitivity under several excitations.

**CORE09 verified for the measured gesture.** Median time fell from 325.09 to 323.03 ms and maximum time from 536.39 to 350.87 ms. Whole-signal errors over 48,960 frames were 0.2753% and 0.2976%. Edit error was **0.5487%**. The untimed replay found 15,052 changed samples in full and 15,049 in preview with a peak change of 186 codes in both. Preview took longer in three of six matched runs. The order was fixed, with no guarantee of constant system load. These measurements establish neither a general speedup nor perceptual or physical accuracy.

The combined hypothesis was refuted. The original local reports have these SHA-256 digests.

* `before.json` — `5f6f9744dce03c828f250aa7b520fc39aaa96aaf6a3a3ce102ab1157de26f7f1`
* `after.json` — `73266fc6d5ebfe5623faeb628becfbe68901b3a4cc0aa682a714517e51ae849a`

## Replay

Run a single process at a time and use fresh output files. The source checkout and installed module both support this command. Timing reports have different hashes on each invocation. The comparison validates the stored timing digest, repeats the full sessions to check deterministic evidence and retains the original wall times for comparison.

```sh
export OPENBLAS_NUM_THREADS=1
python scripts/instrument_study.py luthier playback-budget-study --help
python scripts/instrument_study.py luthier playback-budget-study --output build/luthier2/CORE08/before.json
python scripts/instrument_study.py luthier playback-budget-study --baseline build/luthier2/CORE08/before.json --output build/luthier2/CORE08/after.json
```
