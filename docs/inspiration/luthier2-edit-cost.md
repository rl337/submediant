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
