# BODY01 and P19a — Following modes across a crossing

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Verified for two symmetric panel scans.** Frequency rank assigned the wrong identity to 76 of 420 observations at a quarter width and 79 of 420 at 36% width. Tracking shapes reduced both counts to zero. These counts include persistent labeling errors after a crossing, so they are larger than the number of crossings.

## Measurement and independent labels

[VKPlate](luthier2-sources.md#vkplate) motivated the use of modal assurance. This is a local [P01](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_panel_trial.py) numerical study. Keep the first six plate coordinates and the air plug, set the bridge mass and attachment spring to zero, and vary a 22 mm high rib from 1 to 60 mm wide in 1 mm increments. The two rib stations are fractions of board width. These restrictions preserve longitudinal reflection symmetry. They exclude the asymmetric loads of a played piano.

Before adding matching, the [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_tracking_study.py) separated the even longitudinal harmonics from the odd harmonics and air. Solve each sector every 0.25 mm and retain frequency order within the sector. Initialize labels at 1 mm. Require distinct roots on the sampled grid and at least one ordering change in each scan. Compare frequency sorting at each coarse sample with the sector labels using a 1e−6 Hz tolerance. This tests crossings between symmetry sectors. It does not establish physical identity at an avoided crossing within a sector.

## Intervention and rejection

The [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_tracking_trial.py) solves the unsplit system. Each adjacent pair uses the same seven-dimensional basis. Assign the new modes one-to-one by maximizing total squared normalized overlap under the new mass matrix. Orient each eigenvector for positive signed overlap. Require fewer wrong labels, no new errors on previously correct points and no nonpositive aligned overlaps. All passed.

Measure driving-point mobility at normalized position (0.61, 0.375) with uniform modal loss 25 per second from 20 to 1800 Hz every 5 Hz. Reordering and orienting modes must change the complex response by less than 1e−10 relative L2. The maximum was 1.62e−16. For a separate synthetic doublet rotate the last panel's first two vectors by a matrix with cosine 0.6 and sine 0.8. The maximum principal angle under the mass metric was below 6.1e−16 rad, within 1e−7 rad. This checks a span, without assigning unique vectors to an exact double root. An injected frequency-order control failed.

## Replay

```sh
python scripts/instrument_study.py luthier tracking-study --output build/luthier2/BODY01/before.json
python scripts/instrument_study.py luthier tracking-study --baseline build/luthier2/BODY01/before.json --output build/luthier2/BODY01/after.json
```

Baseline SHA-256 `1c62e57de28be4e4945c8c56b8a5cfc714ccf234d57ed0b4df711c5a690e0b0b`. Paired SHA-256 `bf207a47ece7197af6eb42823a8760ad13286744b787026e945887756299b03f`.
