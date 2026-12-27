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

## Results

**XA35 verified for these output measurements** · `taloneth_jet_growth`.
[ReflectedJet](../../src/submediant/flute_loop.py) exposes the finite
output prefix in one pass. Local overflow handling lets the delayed
bore emit remaining finite samples. Ordinary rendering still rejects
the first nonfinite output. Across all 27 cases prefix samples matched
the unchanged renderer exactly up to that frame. All 19 complete
renders matched and all eight incomplete renders raised an error.

For every [frozen row](https://github.com/rl337/submediant/blob/74d551c84910fbfdcfec1b185960547a31f66e58/tests/fixtures/jetgrowth/growth.json)
both event deltas were zero frames. Growth differed by at most
3.56e−15 dB at each gain. The table shows candidate growth in dB
rounded to three decimals followed by the first nonfinite frame.
A dash marks a complete output through frame 4409.

| Seed | Jet frames | Gain .5 | Gain .75 | Gain 1 |
|---|---:|---:|---:|---:|
| 13 | 20 | 6.132 / — | 9.711 / — | 14.522 / 3448 |
| 13 | 27 | 7.810 / — | 12.404 / — | 17.392 / — |
| 13 | 31 | 7.053 / — | 10.018 / — | 13.335 / 2590 |
| 26 | 20 | 4.700 / — | 8.946 / — | 14.775 / 2497 |
| 26 | 27 | 5.606 / — | 10.080 / — | 15.604 / 4365 |
| 26 | 31 | 6.596 / — | 11.119 / — | 15.905 / 3386 |
| 47 | 20 | 6.034 / — | 9.875 / — | 14.714 / 3735 |
| 47 | 27 | 5.498 / — | 9.304 / — | 14.362 / 4113 |
| 47 | 31 | 4.955 / — | 7.666 / — | 11.238 / 4208 |

All runs crossed unit magnitude, so using that event alone to flag
failure would misclassify 19 attacks. Replacing unity with half gain
missed every failure, including all three reserved ones. The complete
unity run had the greatest early growth. Early growth alone therefore
cannot rank failure risk reliably here. No result establishes stability
beyond 100 ms or revises the earlier half-gain comparison.

## Replay

Run `PYTHONPATH=src:tests python -m unittest test_jet_growth test_flute_loop`.
To reproduce the reference independently, verify the notebook digest
above and review cells 1 through 4 (zero-based). Use Python 3.13 on
Linux with NumPy. For each trial reset NumPy's legacy global seed and
run cells 1 through 3 in a fresh namespace containing NumPy as `np`
and the time module. Override `embochure` and `voicedGain` before cell
4. Allow floating overflow and invalid arithmetic to propagate. Read
`output` directly, ignoring the separate normalized array. Measure only
the prefix before the first nonfinite output, repeating the entire
trial for confirmation. In the native comparison generate the drive
as `(RandomState(seed).uniform(size=4410)-.5)*2*.1`. No external code,
audio or presets are needed to replay the story.
