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
