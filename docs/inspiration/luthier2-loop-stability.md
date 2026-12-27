# XA35 · Growth and failure time in a reflected flute jet

## Registration at 5cf6bce

[IR66](luthier2-flute-loop.md) matched an attack at half voiced gain.
At unity gain preliminary host checks encountered overflow. Hypothesis:
a diagnostic read of our existing loop will reproduce the reference
attack growth, first overload and first nonfinite **output** sample,
including an unstable unity case and no failed half-gain outputs.
A voice held at half gain must miss at least one unity failure.
This is external agreement, with no change to feedback, clipping or
stabilization. Keep normal rendering strict on unstable input.

Use the MIT subset of [Brochec's notebook](https://github.com/nbrochec/flute-physical-modelling/blob/d0fbe3c1f94357483367db5eca5dc0fa8d461049/python/main_valimaki93.ipynb)
at SHA-256 `d9ff0b6fae9ef05a3921c7e87e7b4aedc7f288656905f081da5aa3a7b5d718e4`.
At 44100 Hz retain all 4410 raw samples of each run before normalization.
Set jet delay to 20, 27 and 31 frames, tube length 80 and input gain .1.
Cross voiced gains .5, .75 and 1 with NumPy RandomState seeds 13, 26 and
47 for each delay. Reserve 47 for validation. Require two independent
fresh host runs per setting with identical metrics. Use double precision
without alignment, filtering, rescaling or fitting.

Measure 20 log10 of RMS in frames [768,1024) divided by RMS in [0,256).
Require both windows finite and nonzero, growth error under 1e-6 dB
and exact zero-based frame agreement on first absolute value above 1
and first nonfinite output (absent means censored at 4410). Check every
case separately. Preserve exact render parity on finite trials, existing
IR66 tests and rejection on any failed render. The overload threshold
is a diagnostic scale, with no claim of audibility or physical pressure.

## Frozen external comparator

[Reference rows](../../tests/fixtures/jetgrowth/growth.json) contain seed,
delay, gain, growth in dB, first overload and first nonfinite frame.
SHA-256 `86a6bc327f3f15f1b78e446ddc188e74bfbb5021a61898cde2dc17bcf02ee722`.
Each pair of notebook runs matched exactly. Compute reference RMS by
accurate summation of squares and check the Euclidean norm observer
within 1e-12 dB. Only scalar summaries are retained.

Before adding direct observation, binary search over strict render
lengths at 5cf6bce reproduced each failure frame. Eight of nine unity
runs failed within the horizon. Neither lower gain failed. Thus a
single-pass diagnostic should expose evidence already in the loop.
