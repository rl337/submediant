# Cedar: native calibration and independent guitar physics

This first pass compares the actual native Cedar recipe with an independent
normalized string/velocity-pickup hypothesis. Both produce immutable, unparented
Submediant candidate objects through the unified physical modeler. Neither changes
the current Cedar instrument or registers a replacement.

## Reference and split

The source is [Karoryfer Shinyguitar](https://shop.karoryfer.com/pages/free-shinyguitar),
an archtop with separately recorded pickup and microphone views. This experiment
uses only raw pickup WAVs, pinned to repository commit
`57243cca85277dbcc120ce17c6178032f93c80f3`. The pinned repository LICENSE and the
[creator's free-library declaration](https://shop.karoryfer.com/pages/free-samples)
identify CC0. Exact instrument dimensions, pickup construction, source string/fret
assignments and recording processing remain unknown. An archtop is a useful nearby
reference, not proof of Cedar's specified semi-hollow construction.

The protocol was registered before audio decoding: layer 3, round robins 1 and 2;
training MIDI 40,45,51,57,63,69,75; evaluation 42,54,66; reserved 48,60,72. Whole pitch
groups are disjoint. Fourteen training and six evaluation files passed the same
header, finite-signal, onset and independent pitch checks. Six reserved files,
other layers/takes, microphone views and other instruments remain unopened.

## Methods and frozen results

The shared objective uses five windows of eleven absolute and eleven note-relative
energy bands plus seven temporal energy shares. Pitch and output level are reported
separately. Both candidates were frozen before downloading evaluation recordings.

- Native Cedar: nine actual quantized voicing controls; 76 candidate evaluations,
  1,078 training renders. Mean training loss 0.04609788 → 0.02649341; mean evaluation
  loss 0.05503994 → 0.03329966, a 39.5% reduction on unseen pitches.
- Independent guitar: six normalized string/pickup/electrical coefficients;
  58 candidate evaluations, 826 training renders. Mean training loss
  0.01629774 → 0.00792133; evaluation 0.01809449 → 0.00625967, a 65.4% reduction.

Both improve every evaluation clip. The independent fit's evaluation feature loss
is 81.2% below fitted Cedar. This is an objective-specific comparison across three
pitch groups of one specimen, not a perceptual score or statistical evidence across
guitar models. Both searches completed their declared greedy schedule; neither
claims a global optimum. The parameter counts and actual computational costs differ.

The independent fit reduces mean early/late brightness-centroid errors to
−0.978/−0.585 multiples of f0, compared with fitted Cedar's −4.330/−3.123. It remains
somewhat dark by this diagnostic. Reliable paired partial-band decay estimates are
available for 42/72 independent-model comparisons and 16/72 Cedar comparisons;
unavailable bands retain reasons. The 900 ms observations do not validate full tails.

The independent fit's pluck fraction is 0.064, pickup fraction 0.2997, full aperture
width 0.01486, fundamental T60 coefficient 3.697 s, damping slope 0.0208 and electrical
time constant 14.9 µs. Positions are fractions of **each note's speaking length**,
not recovered fixed hardware coordinates. This is a normalized velocity observation
with finite aperture and a simple electrical response; no semi-hollow body coupling,
wood effects or dimensional inversion has been identified.

## Reproduce and listen

Use `python3 scripts/instrument_study.py cedar-study` subcommands, in order:
`register`, `fetch train`, `prepare train`, `fit cedar`, `fit scratch`, `freeze`,
`fetch evaluation`, `prepare evaluation`, `evaluate`, `audition`, `report`.
Source metadata acquisition is a separate `guitar_reference_sources.py catalog`
command. Existing experiment directories are preserved; do not overwrite a frozen
run. See the [modeler guide](physical-modeler.md) for generic seeds and overrides.

Generated evidence lives in ignored `build/cedar-two-path-v1`: pinned protocol,
source-archived fit directories, executable candidates, frozen selection,
per-recording evaluation diagnostics, summary, and auditions. The fixed-gain files
preserve relative output levels. Separate listening files use one frozen median
training-RMS gain per candidate. Scratch native output remains about 14.65 dB below
the evaluation recordings; listening gain does not alter the candidate.

The identical original phrase demonstrates arpeggios, alternating strums and a
single-note line. It has no corresponding recorded-performance target and does not
validate expressive techniques. Existing Cedar parity, analytic pickup math,
block/full determinism, preparation bounds, grid/cancellation accounting and
fresh-process research-free playback are covered by `test_guitar_candidate.py`.

A useful next experiment is prospective external validation against the untouched
Black and Green hollowbody recordings, after documenting their pickup chain and
registering a new split. Do not tune further against this evaluation set and call
it fresh validation. Native equipment integration and acceptance remain separate.

## Validation and level qualification

The full regression suite ran 586 tests successfully, with four skips. After the
independent review added a pickup-aperture domain guard, all six focused guitar
and thirteen unified-modeler tests passed. Every frozen search trial already
satisfied that guard. Both exported fitted candidates reproduce the phrase WAVs
byte-for-byte under the current runtime without reading any corpus audio.

`cedar-study diagnostics` adds per-pitch attack, brightness, qualified decay pairs,
nominal/reference pitch differences and gain residuals. The scratch listening gain
is 5.6601 (+15.0565 dB), fixed from training; mean evaluation RMS residual after that
gain is +0.4058 dB. Fitted Cedar uses 0.98657 (−0.1174 dB), leaving +0.4444 dB.
These are playback gains, not newly identified excitation strength.

Every scratch mode's velocity is divided by its note's fundamental angular
frequency, preserving high-mode velocity weighting but imposing an authored
cross-register level convention. Independent finite-difference tests cover modes
1, 3 and 7. The unnormalized 128-tap electrical response has DC gain
`1 − alpha^128`; omitted mass is at most 0.00002331 over the supported time constants.
Synthetic pitch diagnostics currently report the nominal anchor discrepancy, not
detected or perceived pitch; Cedar retains its original pressure and subharmonics.
