# Batch 33 · Cost of the piano board and bridge pins

## Protocol frozen at 98f2b5b

A player editing a strike needs to hear the full release after each edit.
Truncation would hide precisely the differences being evaluated. A modeler
moving strings on the same board should also be able to keep the same
physical receiver comparison while avoiding repeated geometry work.
These are two separate numerical studies. Use one BLAS thread and a single
CPU. Freeze the current WAV, float outputs, mechanical systems and transfer
sweeps before implementing either alternative. Keep timings out of CI gates.

### CORE15

Repeat [CORE13](luthier2-history.md) on 60 and 67, .45 velocity, 4,800
frames plus all natural release, .009 damping, 18 slots. Predict kernel
construction costs more than convolution on each observed baseline. Reuse
the equal sine integrals for repeated panel mode orders within each block.
Keep frequency grid, delays, modal order, decay, FFT and fade unchanged.
Require shorter median kernel time and lower build plus render time on
both plain pairs per key. Require the exact kernel, individual direct and
sympathetic paths, device and master floats, PCM and WAV on every measured
pair where available. Check full support and a nonzero release.
Retain positive nested stages, excluding hammer from wire time. For each
key run plain A, observed A, observed B, plain B then reverse. Each run
uses a fresh session. Report instrumented minus plain render overhead and
leave clocks uncorrected. A is native and B uses repeated-order reuse.
RE35 owns the separate two-second and edit tests.

### RE33

Repeat [CORE02](luthier2-ports.md) with the same [Resonant Grand
inspiration](https://github.com/cyrcule/ResonantGand/tree/1f0ba8f7daed7e1bf708101642479e5c3047859d).
Keep 64 linear and nine cubic pins uncached as controls. Cache only
immutable board geometry and mass factors for the nine-pin candidate,
rebuilding the string matrices every call. Predict the repeated assembly
beats dense on median process CPU and peak traced allocation in **each**
register while retaining exact cubic matrices and less than 2% complex
relative L2 error against dense. Separately apply the same gates to cold
assembly. Count retained cache storage for both. Use the full simultaneous
complex receiver sweeps, nine alternating pairs after warmup, separate
tracemalloc runs including returned systems and one sweep cost per case.
A pass on repeated calls alone supports repeated board use only.

## CORE15 · Verified on both keys

Most of the board cost was computing the impulse response. The two
convolutions together took at most 5.65 ms on the measured native runs.
The fitted panel has many pairs of mode orders that share an order along
one axis. [GroupedPanelTransfer](../../src/submediant/piano_panel_radiation.py)
computes each distinct integral per axis and gathers it back in the original
order before multiplying and summing modes. It keeps all modes. The injected
experiment factory selected it for B only. Native playback is unchanged.

All 16 sessions reproduced the original WAV, gesture, device, master and
rounded 16/20/24-bit values for the corresponding pitch. Each had 67,199
frames, with signal after the held 4,800. The eight instrumented runs also
matched the frozen kernel, direct and sympathetic float64 arrays exactly.
Median kernel time fell from 3,324.76 to 650.29 ms at 60 and from 3,386.75
to 550.95 ms at 67. The plain build and render pairs were all faster. Deltas use unrounded clocks.

| MIDI | Plain A → B ms, first pair | Δ ms | Plain A → B ms, reverse pair | Δ ms |
|---:|---:|---:|---:|---:|
| 60 | 3339.04 → 638.12 | −2700.91 | 3414.69 → 669.09 | −2745.61 |
| 67 | 3417.00 → 623.22 | −2793.77 | 2798.83 → 671.16 | −2127.67 |

Instrumented stages in execution order, milliseconds. Overhead compares
the render clock to the adjacent plain take of the same implementation.

| MIDI | Path | Hammer | Wire | Sympathy | Kernel | Convolution | Render | Overhead |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 60 | A | .193 | 31.488 | 6.503 | 3321.292 | 1.494 | 3378.11 | +52.28 |
| 60 | B | .157 | 25.996 | 5.056 | 614.009 | 2.113 | 663.98 | +37.08 |
| 60 | B | .676 | 28.876 | 4.529 | 686.571 | 1.527 | 734.71 | +77.61 |
| 60 | A | .444 | 48.262 | 7.519 | 3328.236 | 1.408 | 3401.08 | +2.14 |
| 67 | A | .182 | 28.245 | 7.529 | 3334.502 | 5.646 | 3389.59 | −16.77 |
| 67 | B | .457 | 27.490 | 8.554 | 558.559 | 4.551 | 613.78 | +.04 |
| 67 | B | .164 | 30.151 | 8.835 | 543.339 | 5.375 | 599.72 | −60.68 |
| 67 | A | .320 | 29.853 | 7.305 | 3438.993 | 5.313 | 3496.06 | +713.39 |

The overhead spread limits any estimate of the instrumentation penalty.
The two-key result qualifies the algorithm for RE35. It does not establish
an interactive budget across held gestures or a production speed guarantee.

## RE33 · Refuted for assembly CPU

[PreparedMomentBridge](../../src/submediant/luthier_sparse_bridge.py) holds
one immutable pair of pin shapes and masses per injected assembler. The
key includes the frozen board, mode indices and coordinate count. String
locations, angles, springs, modes and ports are assembled anew. The
[session test](../../tests/test_luthier_sparse_bridge.py) interleaves two
injected instances and varies board mass and axial mode count independently.

The dense and uncached cubic matrix and sweep digests matched the frozen
controls. Both prepared paths reproduced uncached cubic exactly. Errors
were 0.212%, 0.645% and 1.167% in ascending register order. Median peak
allocation beat dense throughout, including retained storage on reuse.
Repeated calls took 33.0% more CPU for the low register, failing the
all-register gate. Cold calls failed in the middle and high registers.
Each cell pairs a fresh dense measurement with its nine-pin comparator.
Cold starts with a new assembler. CPU excludes injector creation.

| Lowest Hz | Nine pins | Assembly µs | Peak bytes | One sweep ms |
|---:|---|---:|---:|---:|
| 82 | Uncached | 1022.7 → 995.2 | 32977 → 21833 | 5.359 → 3.633 |
| 82 | Cold | 595.4 → 519.0 | 32977 → 22107 | 3.796 → 3.091 |
| 82 | Repeated | 639.1 → 850.0 | 32977 → 22539 | 2.199 → 2.399 |
| 330 | Uncached | 1135.8 → 1159.7 | 32977 → 21833 | 7.788 → 8.865 |
| 330 | Cold | 672.2 → 823.3 | 32977 → 22107 | 8.397 → 9.121 |
| 330 | Repeated | 493.0 → 297.8 | 32977 → 22539 | 8.755 → 8.350 |
| 1320 | Uncached | 454.9 → 511.3 | 32977 → 21833 | 55.254 → 60.866 |
| 1320 | Cold | 760.3 → 875.2 | 32977 → 22107 | 47.687 → 45.824 |
| 1320 | Repeated | 641.0 → 373.4 | 33109 → 22627 | 47.020 → 39.058 |

### Exploratory timing sensitivity

The dense low-register medians varied substantially even for identical
code. After seeing the above results, repeat with nine alternating pairs
of 100-call windows on the same CPU. Use distinct assemblers for all 100
cold calls. The table gives median CPU µs per call. Shared cgroup throttling
was observed in ten periods during the original paired run and none during
these windows. That observation cannot attribute an individual outlier.

| Lowest Hz | Dense → uncached | Dense → cold | Dense → repeated |
|---:|---:|---:|---:|
| 82 | 606.5 → 628.7 | 611.9 → 697.7 | 639.1 → 390.6 |
| 330 | 659.5 → 674.5 | 585.0 → 706.6 | 635.4 → 355.2 |
| 1320 | 584.6 → 698.3 | 585.4 → 640.0 | 570.7 → 406.3 |

This motivates an independent, preregistered amortization study across
board edits and string changes. The longer windows do not replace the
original result. The prepared assembler remains opt-in.

## Replay and limitations

Use [691681d](https://github.com/rl337/submediant/commit/691681d732e3573cd0d0c4426cf0a1d906b5a702)
with Python 3.13.18, NumPy 2.5.5 and SciPy 1.18.1. The run used Linux
x86-64 on a shared Xeon Platinum 8573C, affinity CPU 4. Adapt the CPU
index for the replay host. Times are local measurements. The
[baseline at 8421bbf](https://github.com/rl337/submediant/blob/8421bbf/scripts/b33_cost_frozen.json)
preserves the pre-intervention measurements from 98f2b5b. Its SHA-256 is
`c4aa1460a56501373fbf88399970906dfeaf0e73dc666c1b62d9bb83c9a0990a`.
The paired run checks the frozen digests. A host mismatch requires a
separate baseline on the original implementation.

```sh
export OPENBLAS_NUM_THREADS=1 PYTHONPATH=src:tests
taskset -c 4 python scripts/b33_cost.py paired scripts/b33_cost_frozen.json
taskset -c 4 python scripts/b33_cost.py sensitivity scripts/b33_cost_frozen.json
```
