# RE32 · Compensate staggered pressure sampling

Retain all [XA26 controls](luthier2-bore-waves.md) and add unseen
Gaussian widths 4, 8 and 12 samples. Use the same 288 ticks with
zero prior pressure and no lookahead beyond the measured step.
Test a causal curvature correction of the spatially averaged pressure.
Use the lossless wave equation to estimate the joint space and time
bias from the previous three pressure pairs and the current one.
Require every maximum pressure error ≤0.005 Pa, no shift of nonzero
peaks, reversed-flow errors above 0.5 Pa, and lower worst error than
the existing separator for each width. Stop on failure.

If those gates pass, observe intact 0 and 100 µm attacks at the footward
face using the [XA25 conditions](luthier2-bore-return.md), excluding
any diagnostic boundary edits. Require two identical external captures,
reproduced onset brackets, positive time margins, reconstructed local
pressure and flow terms within 1e−10 Pa and direction confirmed by the
sign of net pressure-flow work, within 1e−9 relative of the pressure
wave energy difference. Check an independent low-frequency phase
measurement of incoming versus outgoing motion by projecting the
staggered pressure and flow separately at 1310 Hz. Require agreement
within 0.05 rad between the corrected return and uncorrected narrowband
return for every attack. A disagreement leaves RE29 and RE30 blocked.
Only the synthetic controls can establish accuracy with known waves.

## Synthetic result

All pulse gates passed. [Saved controls](https://github.com/rl337/submediant/blob/5a442373067075cb14f00066aad478c59d0a4cf0/scripts/pressure/before.json)
and corrected maximum absolute errors in Pa are paired below.
The sign denotes reflected amplitude. Each cell shows baseline → corrected.
Every peak stayed on the same sample and reversed flow missed by at least
0.914 Pa.

| Width | Matched | +0.75 | −1 | Incoming alone |
|---:|---:|---:|---:|---:|
| 5 | .00507759 → .00014624 | .00507759 → .00014624 | .00507759 → .00014624 | .00507759 → .00014624 |
| 20 | .00032041 → .00044980 | .00022525 → .00044984 | .00045338 → .00044975 | .00032041 → .00000059 |
| 4 | .00788830 → .00035043 | .00788830 → .00035043 | .00788830 → .00035043 | .00788830 → .00035043 |
| 8 | .00199584 → .00002277 | .00199570 → .00002278 | .00199602 → .00002276 | .00199584 → .00002277 |
| 12 | .00088901 → .00000453 | .00086281 → .00000479 | .00092395 → .00000418 | .00088901 → .00000453 |

The worst error at width 20 improved by only 0.00000354 Pa. Two individual
rows worsened. The correction assumes rest before the prefix and the broad
outgoing Gaussian already has a small nonzero tail at the left boundary.

## Intact result · Refuted

The [archived host](https://github.com/rl337/submediant/blob/05a61e713b86a150b6aab982c4c73284395d77e4/scripts/face/probe.sh)
samples [Pajupilli](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/flute.cc#L811)
under Apache 2.0. Set PJ to that checkout. Pass a fresh output folder and
a keys file, one space-separated row per combination in table order with
aim, seed, ramp and 1. Two Linux processes reproduced the same
[numerical observations](../../tests/fixtures/wind/re32-pajupilli.json)
with SHA-256 `6850649f9a5013d89d1095ff9f02c64ae74fcee5fe1f6cb3174ed1f27930a506`.
Each row includes face area in m², 288 left and right pressures in Pa
with flow in m³/s, followed by pressure, dry and wet onset scans.

All 20 scans matched XA20, with at least 96 ticks of margin. Using
Z = 1.18 × 349.5 / area, pressure and impedance-scaled flow recombined
within 9e−16 Pa. Net work pointed footward for every row and agreed with
the wave energy difference within 3e−16 relative on the capture host.

Fit separate cosine and sine coefficients by least squares without
trimming. The 289 spatial mean pressures start at tick −0.5 with an
initial zero pair. The 288 flows and corrected return start at zero.
Subtract impedance-scaled flow from pressure for the independent incoming
phasor. Absolute wrapped differences from the corrected return in radians
follow.

| Aim µm | Seed | 8 ms | 18 ms | 32 ms | 46 ms | 60 ms |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 17 | .01130 | .02151 | .06818 | .09533 | .11312 |
| 0 | 29 | .03122 | .02192 | .01304 | .01586 | .02088 |
| 100 | 17 | .01129 | .02143 | .06809 | .09530 | .11311 |
| 100 | 29 | .03146 | .02199 | .01311 | .01591 | .02091 |

Six failures remain at seed 17. Even referenced to the outgoing wave,
the maximum phase error is 0.09455 rad. This disagreement cannot isolate
the error source. The two projections have different endpoint support
during a growing transient. Before fitting RE29 or RE30, independently
calibrate finite-window phase on known growing waves, including the
staggered endpoints. Keep the original intact gate.

Replay with `PYTHONPATH=src:tests python -m acceptance run` followed by
`taloneth_pulse_curvature` or `taloneth_return_phase`.
