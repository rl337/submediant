# XA27 · Isolate bell coloration from diode saturation

## Registration from 367c907

The [hybrid study](luthier2-brass-starts.md) could not assign a brightness
difference to one part of the path. Test whether separate bell and diode
operators can reproduce the complex spectra of isolated
[Brazz](https://github.com/GreasyCratez/Brazz/blob/5c122f1f166f64498f68c04e12d691ee62b506aa/src/br_engine.h#L781-L832)
stages. No attacks, previous recordings, playback or IR59 retry.

Use an unchanged two-tone probe on both inputs. At 48 kHz sum sines at
FFT bins 19 and 181 with amplitudes .55 and .23, 2048 samples per cycle,
cast once to float32. Start fresh, discard one cycle, keep the second.
Feed the probe directly to the bell at flare .75 and separately to
the low-pass diode at 3800 Hz and Q 1.4, without bend, mute or other
voices. Drive .2 and .8 are development, .5 is reserved. Freeze all
outputs from two byte-identical runs of the pinned C++ sections before
implementing local operators. Require finite traces. No normalization,
alignment or fitting beyond the declared transform scale.

For each case compare the full one-sided complex FFT divided by 2048.
Require relative Euclidean error below 1e-5 and absolute change of the
power fraction above 2 kHz below 1e-5, allowing single-precision rounding.
Require the straight wire to miss each transfer by over .05 relative and
the fixed .2 drive to miss the other two by over .05. These controls
detect omission of coloration or drive dependence. Stop after one model.
A missing or nonrepeatable comparator leaves this open. Any missed
numerical bound refutes the joint spectral agreement claim.

## Frozen comparator

Header SHA-256 `dbb51dfe1b329230ede3dbba39dfe8d01c8115669ec5fdf7977058509307b316`.
[Brazz MIT notice](brazz-license.txt). The two runs with GCC 14.2.0 gave
the same [raw rows](../../tests/fixtures/brasscolor/outputs.f32) in order
bell, then diode .2, .8, .5 at SHA-256
`0d049fed2e41411a72dcedb37036b3b37f1b6e9838d5f6b6766f8113317e3904`.
Input SHA-256 `4d3be5f6ff9a335e5bfaa9a3d64c299c1fe8cc84c6b02fd2aa0e9908c019c024`.
