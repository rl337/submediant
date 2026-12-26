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
