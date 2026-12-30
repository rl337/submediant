# Batch 34 · Preserving edits under a time budget

## Registration at 391d71b

A player auditioning a small change in damping needs the difference between
two notes to survive a faster render. Matching a single note can hide a
missing edit. A builder comparing piano bridges has a different concern.
Repeated string changes may reuse the board geometry, but changing the
board must invalidate the cached calculation. Measure those costs separately.

### RE35 · Piano edit latency

Predict that the [CORE15 repeated-order calculation](luthier2-cost-retries.md)
on the 16-slot preview clears all [RE24 gates](luthier2-history.md) without
changing the native preview samples. Compare full 18 slots to grouped 16
slots, both at .009 and .014 damping. Repeat MIDI 60 and 67 at .45 velocity
and reserve 55 at .32 and 72 at .65. Preserve [CORE10](luthier2-playback-fidelity.md)
kit controls on kick and ride at .45 and .70, damping 0 and 4/s, effective
2048 and 1024 frame chunks. Do not change kit computation.

First freeze current full and ungrouped preview renders for every setting.
Check the historical WAVs and gestures for all old cases. Then use fresh
sessions in full, reduced, reduced, full order per setting. Include studio
build and rendering in each wall clock, excluding reading and hashing
observations. Keep the entire release after a 4,800-frame gesture. Require
all reduced times ≤2 s, observed smaller budgets, stable gestures, distinct
render identities, repeatable nonzero PCM16 edits, whole relative L2 error
below 5% and edit relative L2 error below 25%. Require kit PCM16 parity and
grouped preview and ungrouped preview identity at the device, master, rounded
16/20/24-bit taps and WAV. Score families independently. No time outliers
are dropped. Keep performance thresholds off CI.

### RE56 · Amortizing the board

Keep the [CORE02 source, grids and simultaneous complex loads](luthier2-ports.md)
and [RE33 controls](luthier2-cost-retries.md). For each register compare the
standard board and a held edit changing bridge mass from .026 to .032 kg
and width from .32 to .34 m. On each board compare the original strings
and a held edit moving the middle attachment from .36 to .39 and its
spring from 120 to 132 N/m. The original pitches still determine the sweeps.
Freeze all dense 64-pin linear and uncached nine-pin cubic matrix and
mobility digests first. Require exact cubic agreement before and after
every edit and complex L2 error below 2% relative to dense per case.

Use independent nine-window batches of 100 full assemblies after warmup.
Compare dense to uncached cubic, fresh prepared cubic, alternating-board
prepared misses, and warm prepared hits separately. Alternate order by
window and alternate string sets on every call. For misses switch boards
every call, crossing each with both sets over four calls. Measure fresh
instances with injector construction outside each process CPU clock. For
hits and fresh calls measure each board separately. Report per-call medians
and scatter. Repeat nine traced allocation comparisons separately, include
the returned system and retained factors in peak memory and report retained
bytes. Time the complex mobility sweep separately.

Predict every warm median and peak beats dense with both edits and the
same accuracy gates. Score cold and board replacement separately against
the same gates. Estimate the first integer number of calls including the
initial miss where miss plus subsequent hits beats dense, and compare
to uncached cubic as well. Treat amortization as a local linear estimate.
Use one OpenBLAS thread on one CPU and record shared cgroup contention.

## RE35 · Verified on the six gestures

**The faster piano path preserved the edit signal at the tested
resolution.** Each ordinary 16-slot render took 2,986–4,045 ms. Every
grouped 16-slot preview finished within 400–1,114 ms rounded to whole
milliseconds. All its samples matched the corresponding ordinary preview
at every observed precision, including the device and master floating
outputs. The two missing slots still caused a measurable difference from
the full 18-slot piano, especially when comparing just the damping change.
The largest relative edit error was 20.66%. These are signal metrics.
A listener's ability to discriminate the edits has not been tested.

The smaller kit chunk met the memory and time budgets with identical PCM16,
though each of its eight paired previews was slower than the full render.
All clocks include the original score and tail. All six gestures retained
their identities, full and preview renders had distinct implementation or
parameter identities, and both edit settings changed the WAV reproducibly.
The piano retained 67,199 frames and the kit retained 96,000 frames.

| Gesture | Velocity | Worst whole PCM16 error % | Edit PCM16 error % |
|---|---:|---:|---:|
| MIDI 60 | .45 | .15901 | 14.7261 |
| MIDI 67 | .45 | .14183 | 20.6590 |
| MIDI 55 | .32 | .20456 | 19.1451 |
| MIDI 72 | .65 | .02265 | 10.0994 |
| Kit | .45 | 0 | 0 |
| Kit | .70 | 0 | 0 |

Build and render in milliseconds. The first preview column is frozen
before the intervention. The four middle columns give balanced order.
Deltas use the adjacent full render before rounding. Kit pitch 0 is a
placeholder for the kick and ride events.

| Source | MIDI | Velocity | Damping | Prior preview | Full | Preview | Preview | Full | Δ first | Δ second |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| piano | 60 | 0.45 | 0.009 | 3877.57 | 3651.50 | 576.44 | 658.67 | 3761.22 | -3075.06 | -3102.55 |
| piano | 60 | 0.45 | 0.014 | 3583.45 | 3434.70 | 617.79 | 759.58 | 4568.63 | -2816.91 | -3809.05 |
| piano | 67 | 0.45 | 0.009 | 3275.04 | 3455.92 | 553.35 | 995.42 | 4908.95 | -2902.57 | -3913.53 |
| piano | 67 | 0.45 | 0.014 | 3572.96 | 4114.98 | 789.06 | 1114.19 | 4120.64 | -3325.92 | -3006.45 |
| piano | 55 | 0.32 | 0.009 | 4045.00 | 2493.53 | 433.39 | 447.69 | 3084.16 | -2060.15 | -2636.47 |
| piano | 55 | 0.32 | 0.014 | 3004.38 | 2726.82 | 559.99 | 569.50 | 3213.97 | -2166.82 | -2644.46 |
| piano | 72 | 0.65 | 0.009 | 3365.52 | 2330.12 | 408.84 | 399.83 | 3081.75 | -1921.28 | -2681.92 |
| piano | 72 | 0.65 | 0.014 | 2985.65 | 2895.09 | 640.27 | 625.44 | 3438.57 | -2254.82 | -2813.14 |
| kit | 0 | 0.45 | 0 | 912.68 | 745.79 | 805.18 | 1092.48 | 909.39 | 59.39 | 183.09 |
| kit | 0 | 0.45 | 4 | 1245.60 | 765.89 | 839.40 | 849.95 | 700.89 | 73.51 | 149.06 |
| kit | 0 | 0.7 | 0 | 961.61 | 752.47 | 810.36 | 855.45 | 749.48 | 57.89 | 105.96 |
| kit | 0 | 0.7 | 4 | 980.27 | 778.77 | 901.77 | 880.39 | 765.13 | 123.00 | 115.27 |

## RE56 · Verified for repeated string edits

The [prepared bridge](../../src/submediant/luthier_sparse_bridge.py)
retains the pin shape and mass factors while assembling each new set of
strings. **Every warm comparison passed** the accuracy, median process CPU
and peak allocation limits. Repeated calls saved 33.1–38.3% of assembly
CPU versus dense. Fresh and alternating-board calls were slower than
dense in all nine comparisons even though they reduced peak bytes.
The shared factors contain 1,944 data bytes for 9 × 2 × 13 coefficients
and nine masses at eight bytes each. Switching boards replaces one entry.

The two board states and two string states exercised every combination,
then returned to the first board with the edited and original strings.
Mass, damping, stiffness, ports and complex response matched the uncached
cubic calculation exactly, including after restoring the original board.
The table gives complex relative error against the dense sweep in percent.
Each sweep measures both receiver axes. Mobility columns give the first
separate process CPU reading for the original board and strings in ms,
outside assembly timing.

| First Hz | Original | Strings edited | Board edited | Both edited | Dense ms | Cubic ms | Prepared ms |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 82 | .21195 | .21391 | .28626 | .33834 | 2.21 | 2.02 | 1.92 |
| 330 | .64512 | .62395 | .89092 | .84977 | 21.32 | 8.74 | 8.44 |
| 1320 | 1.16655 | 1.04889 | 1.23227 | 1.11398 | 33.50 | 30.96 | 34.18 |

Each CPU cell gives median and minimum–maximum µs per assembly over nine
100-call windows. A separate set of nine single-call tracemalloc readings
gives median bytes. Peak includes the returned system. Retained counts
the bytes still traced immediately before that measured call, after any
priming assembly was released. Cold runs begin with no retained factors.
The trace includes Python bookkeeping. Board 0 is the original and 1
the edit. Each miss alternates between the boards. Each cold assembly
uses a fresh assembler. Cubic means uncached. Setup of injected objects
is outside these clocks.

| First Hz | Board | Nine pins | Dense µs | Nine µs | Δ % | Dense peak | Nine peak | Dense retained | Nine retained |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|
| 82 | both | miss | 493.5 (451.6–580.9) | 569.4 (465.3–684.5) | 15.4 | 33409 | 23830 | 456 | 3374 |
| 82 | 0 | cubic | 482.1 (446.8–526.6) | 556.1 (466.2–580.0) | 15.3 | 33085 | 21897 | 0 | 0 |
| 82 | 0 | cold | 479.8 (445.8–584.5) | 532.4 (486.6–610.1) | 11.0 | 33129 | 22303 | 0 | 0 |
| 82 | 0 | warm | 489.1 (434.0–1368.3) | 321.3 (268.5–341.1) | -34.3 | 33233 | 22723 | 324 | 3242 |
| 82 | 1 | cubic | 460.7 (440.6–514.0) | 509.1 (470.4–636.5) | 10.5 | 33041 | 21897 | 0 | 0 |
| 82 | 1 | cold | 488.9 (452.6–545.5) | 564.5 (516.2–791.2) | 15.5 | 33261 | 22391 | 0 | 0 |
| 82 | 1 | warm | 481.4 (467.5–928.4) | 310.4 (284.4–384.9) | -35.5 | 33321 | 22723 | 412 | 3286 |
| 330 | both | miss | 471.3 (449.3–1501.2) | 554.6 (500.5–1424.5) | 17.7 | 33321 | 23786 | 412 | 3286 |
| 330 | 0 | cubic | 486.0 (455.3–1092.0) | 566.4 (433.5–866.3) | 16.5 | 33085 | 21985 | 0 | 0 |
| 330 | 0 | cold | 518.8 (475.5–1300.3) | 568.3 (507.9–650.9) | 9.5 | 33129 | 22215 | 0 | 0 |
| 330 | 0 | warm | 501.0 (442.9–879.7) | 309.2 (283.6–536.7) | -38.3 | 33277 | 22679 | 368 | 3242 |
| 330 | 1 | cubic | 479.3 (427.0–575.9) | 512.4 (471.7–1181.7) | 6.9 | 33261 | 22117 | 0 | 0 |
| 330 | 1 | cold | 506.4 (448.8–938.6) | 541.3 (490.6–1029.7) | 6.9 | 33261 | 22391 | 0 | 0 |
| 330 | 1 | warm | 458.5 (436.7–813.5) | 299.4 (272.0–330.1) | -34.7 | 33233 | 22723 | 324 | 3286 |
| 1320 | both | miss | 487.7 (452.7–1124.6) | 520.2 (462.4–1184.6) | 6.7 | 33321 | 23742 | 412 | 3242 |
| 1320 | 0 | cubic | 472.1 (446.5–504.7) | 498.2 (439.7–551.3) | 5.5 | 33041 | 21897 | 0 | 0 |
| 1320 | 0 | cold | 472.2 (438.5–539.6) | 523.0 (474.5–1081.7) | 10.8 | 33261 | 22391 | 0 | 0 |
| 1320 | 0 | warm | 483.5 (456.7–514.3) | 323.6 (277.7–336.8) | -33.1 | 33409 | 22679 | 412 | 3242 |
| 1320 | 1 | cubic | 495.9 (447.1–1161.4) | 537.1 (462.5–616.1) | 8.3 | 33041 | 21941 | 0 | 0 |
| 1320 | 1 | cold | 473.4 (441.4–531.0) | 520.7 (468.2–565.7) | 10.0 | 33085 | 22215 | 0 | 0 |
| 1320 | 1 | warm | 481.6 (461.1–1048.2) | 320.4 (285.5–383.0) | -33.5 | 33365 | 22723 | 456 | 3242 |

### Estimated break-even

Let M be the cold price or measured average board replacement price,
H the warm price, and C the uncached control price. Find the first n ≥ 1
with M + (n − 1) H < n C using the medians above. Against dense use the
dense median paired with the warm measurement. **Two assemblies per
board**, including the miss, beat dense in every case. Against uncached
cubic the same estimate gives one or two calls. A one-call estimate often
reflects a small difference between overlapping ranges. It provides no
reliable advantage for isolated board edits.

| First Hz | Board | Cold vs dense | Replacement vs dense | Cold vs cubic | Replacement vs cubic |
|---:|---:|---:|---:|---:|---:|
| 82 | 0 | 2 | 2 | 1 | 2 |
| 82 | 1 | 2 | 2 | 2 | 2 |
| 330 | 0 | 2 | 2 | 2 | 1 |
| 330 | 1 | 2 | 2 | 2 | 2 |
| 1320 | 0 | 2 | 2 | 2 | 2 |
| 1320 | 1 | 2 | 2 | 1 | 1 |

The repeated-call claim uses separately measured windows. RE33 remains
refuted on its original individual calls. A cold-path improvement would
need a separate comparison with setup included, for instance by deriving
the nine-pin quadrature once in normalized coordinates and testing
changing board widths and masses.

## Host load

Linux x86-64 on a shared Xeon Platinum 8573C. The cgroup reported throttling
during 382 of 691 periods for the freeze, 482 of 790 for the balanced
renders and 114 of 251 for the bridge comparisons. These counts include
other jobs in the cgroup. CPU affinity limited migration without reserving
the machine. Observed latencies and break-even estimates are specific to
these runs. No load correction was applied.

## Replay and measurement limits

Use the [registered comparisons](https://github.com/rl337/submediant/blob/31b36e8/docs/inspiration/luthier2-edit-cost.md)
and [one-off driver at e488404](https://github.com/rl337/submediant/blob/e488404/scripts/b34_cost.py).
The [control record](https://github.com/rl337/submediant/blob/e488404/scripts/b34_cost_frozen.json)
has SHA-256 `3f0a8e77fbd6532538a0f08843ef4e55e0694ffaea5d77aabb8a0e6fc0c86209`.
It contains native and ordinary preview render identities and tap digests
alongside the full and cubic bridge matrix and mobility digests. The
driver checks signals independently of timings. No external recording
or fitted parameter was added.

In that checkout, use Python 3.13.18, NumPy 2.5.5 and SciPy 1.18.1.
Choose an available CPU if affinity 4 is unavailable. Reproduce the
comparison using the retained digests first. To record a fresh baseline
separately, run `freeze` with a new filename. Keep both versions. The
historical [RE24 session pins](../../tests/fixtures/playback/retry.jsonl)
also have to match.

```sh
export PYTHONPATH=src:tests OPENBLAS_NUM_THREADS=1
mkdir -p build/luthier2/cost34
taskset -c 4 python scripts/b34_cost.py paired scripts/b34_cost_frozen.json > build/luthier2/cost34/paired.log
taskset -c 4 python scripts/b34_cost.py freeze build/luthier2/cost34/repeat.json > build/luthier2/cost34/repeat.log
```

The renders use [StudioBench](../../tests/acceptance/fidelity.py) with
[session observers](../../tests/acceptance/playback.py). Only the smaller
piano path substitutes a piano factory, using the existing Config hook.
It selects [GroupedPanelTransfer](../../src/submediant/piano_panel_radiation.py)
and extends the renderer identity. The native and ordinary preview
comparators keep their existing implementations. The bridge study selects
the three assemblers through the family Config. These timing probes stay
at the replay revision. No public workflow, default or CI time budget changes.
