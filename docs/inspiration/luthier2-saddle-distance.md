# Does a fixed hand position rescue the guitar observation filter?

## Frozen on 5f5a441

**REF23.** A pluck distance measured from the saddle should map to the
same location across stopped courses after conversion to speaking-length
fraction. At 48 kHz, instrument the pinned Pajupilli classical guitar at
the fret and pluck calls. Record actual length and pluck coordinate for
courses 1 through 6 at frets 0, 6 and 12, first 130 mm then a separate
91 mm. Test 130 mm at fret 18 as a rejection case. Require two identical
external captures. Verify low-to-high tuning within 0.01 Hz, distances
and lengths within 1e−10 m. Detect over 10 mm clamp error on every
unreachable case. The old constant 0.2 fraction must miss by over 60 mm
at fret 12 for a 130 mm request.

Check native placement at both open lengths. Use the dimensional model's
648 mm scale and saddle anchor. For the normalized R01 model explicitly
assign the external nominal 650 mm length for position conversion only.
Recover position independently by inverting the ratio of the first two
compiled mode coefficients after removing pickup, damping and frequency
factors. Require agreement within 1e−10 m at both scales. This verifies a
coordinate convention, never a physical scale measurement of R01.

**RE28, only after REF23 passes.** Preserve [RE22](luthier2-smooth-transfer.md)
and [REF14](luthier2-holdouts.md), including the private archive and all
calibration hash checks on open A2. Use MIDI 53 on courses 1 and 3,
56 on 2 and 4, 60 on 3 and 5, 66 on 4 and 6. These are new pitch and
course pairs. Keep Pajupilli at 130 mm, 1 mm depth, angle 1 and nail 0.3.
Confirm each effective distance, fret and length at capture. Each
one-second source must repeat exactly across processes. Keep native
velocity 0.6 and record dry, fixed R01 and smooth errors on unchanged
0.2 before substituting the normalized fraction for 130 mm. Change
nothing else. No fitting or target alignment.

Require normalized spectral shape error of the corrected smooth
render at most 85% of its matched dry error and no higher than both
matched R01 and the unchanged smooth error **on every event**.
Report full magnitude separately. A single miss refutes the hypothesis.
Invalid captures, a missed calibration control or duplicate inputs
invalidate the comparison. Keep source WAVs, raw signals and taps private.

## Results

**REF23 verified.** Across 42 external controls, stopped lengths agreed
within 5.56e−17 m and nominal open frequencies within 0.00312 Hz. On
the 36 reachable positions, the native normalized and dimensional
placements recovered from the mode gains agreed within 1.39e−16 m and
1.81e−16 m respectively. A triangle's second displacement coefficient
divided by the first is half the cosine of π times the pluck fraction.
This lets us recover the applied position without consulting the
model's pluck getter. The unchanged 0.2 fraction at fret 12 gave
65 mm instead of 130 mm. At fret 18 the external model limited a
130 mm request to 114.905 mm. The native normalized range rejected
it. Exclude that fret from transfer claims.

**RE28 refuted.** All eight smooth shape scores improved compared with
the unchanged smooth observation. Only 53 on course 3 and 56 on course 4
passed all controls. Four missed the relative dry improvement, five
lost to the matched unsmoothed filter and neither string pair at 60 or
66 had a passing member. No pitch passed on both strings. The smooth
full magnitude error increased on three events. Correcting the hand
position alone cannot establish a common observation filter.

Shape and magnitude errors in percent. The first three columns after
the fret use the original 0.2 fraction, the next three use 130 mm.
The signed change in smooth shape uses unrounded percentage points.
The final two columns show full magnitude error for the smooth renders.

| MIDI | Course | Fret | Dry | R01 | Smooth | Dry at 130 | R01 at 130 | Smooth at 130 | Change | Magnitude | Magnitude at 130 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 53 | 1 | 13 | 37.450 | 26.131 | 21.018 | 16.785 | 8.024 | 12.322 | −8.696 | 32.414 | 19.741 |
| 53 | 3 | 3 | 54.305 | 41.238 | 40.065 | 49.081 | 33.617 | 30.806 | −9.258 | 54.339 | 42.534 |
| 56 | 2 | 11 | 46.296 | 8.175 | 16.423 | 28.553 | 6.031 | 9.567 | −6.856 | 26.339 | 36.214 |
| 56 | 4 | 1 | 64.967 | 67.678 | 56.427 | 63.353 | 65.138 | 53.645 | −2.782 | 77.386 | 73.539 |
| 60 | 3 | 10 | 44.405 | 38.621 | 46.786 | 31.232 | 26.899 | 32.098 | −14.688 | 107.653 | 102.892 |
| 60 | 5 | 1 | 47.670 | 43.828 | 52.778 | 46.958 | 43.730 | 52.584 | −0.193 | 119.009 | 124.764 |
| 66 | 4 | 11 | 43.626 | 48.791 | 51.482 | 40.840 | 43.764 | 40.076 | −11.406 | 88.087 | 70.328 |
| 66 | 6 | 2 | 42.683 | 43.955 | 52.376 | 43.611 | 40.715 | 51.774 | −0.602 | 72.873 | 84.863 |

The open A anchor was identical in both runs. Its dry, R01 and smooth
shape errors were 35.656%, 6.815% and 17.300%. The [unchanged](../../tests/fixtures/filters/saddle_before.json)
and [paired](../../tests/fixtures/filters/saddle_after.json) records
include full magnitude for every arm, source and PCM digests, and the
spectral moments. Direct vector distances agreed with reconstructed
moment scores within 1.75e−13 percentage points.

## Replay and provenance

Use the [geometry baseline](https://github.com/rl337/submediant/commit/8a5b8d7992ca353b0664886e37598a1d5b61e9fe)
and [transfer baseline and host](https://github.com/rl337/submediant/tree/17d2f3d5aae90c43cbc633ccd37b1019933d05db/scripts/saddle).
The host builds [Pajupilli](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/guitar.cc#L898)
under Apache-2.0 with GCC 14.2, C++20 and O2. Only the access modifier
on the guitar header changes to read internal state. Both builds yielded
probe SHA-256 `10da43a060cff26593bc06c4b563cdfebc7987501d98480390b330a83e98bdb3`.
Run at the transfer baseline using a pinned checkout under PJ and the
[qualified private archive](luthier2-archive.md) under build/luthier2.

```sh
mkdir -p build/luthier2/saddle
for phase in geometry transfer
do
    bash scripts/saddle/capture.sh "$PJ" "build/luthier2/saddle/$phase" "$phase"
done
PYTHONPATH=src:tests OPENBLAS_NUM_THREADS=1 python scripts/saddle/baseline.py
```

Both fresh processes matched for all sources. The observed coordinates
hash to `e3f53952df0e4d8ebc32279fec4817327e01a3839f92d54dda1bd044c47412dd`
for geometry and `6968647e3dd5e5690cbfbdfb8b9a3c5897c03ba82fad6411e78071f8d66754e5`
for transfer. Preparation retains the [REF14](luthier2-holdouts.md)
24 kHz polyphase, independent peak scaling and signed PCM16 protocol.
The R01 normalized voice retains its pickup model, tuning, damping,
gains and output. This comparison isolates the nominal picking hand
position. It cannot identify actual string material or bridge radiation.

Run the [stories](../../tests/fixtures/acceptance/saddle) with
`PYTHONPATH=src:tests python -m acceptance run taloneth_saddle_coordinate`
and `PYTHONPATH=src:tests python -m acceptance run taloneth_saddle_transfer`.
The public transfer replay checks the calibrated coordinates, native dry
power and frozen moments. Set `SUBMEDIANT_REFERENCE_ROOT=build/luthier2`
for full private remeasurement against both repeated sources and all
waveform digests. No fitted taps or sound files are distributed.
