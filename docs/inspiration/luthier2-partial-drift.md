# XK32 · Separating amplitude decay from frequency drift

## Registration at df806c6

[Partial motion](luthier2-piano-partials.md) raised a measurement question.
When a partial slides away from a fixed analysis frequency, a windowed
amplitude may fall even without damping. This standalone calibration uses
new analytic tones only. No piano keys, archived engine observations or
prior experiment verdicts enter the comparison.

Predict that following the phase slope estimated from the signal will
reduce worst amplitude bias in every moving case. Freeze the existing
[PartialTracker](../../src/submediant/partial_motion.py) log-amplitude
decay and use its same FFT-selected carrier for a companion fixed-window
amplitude trace. Normalize each Blackman–Harris projection by the coherent
gain of a real sinusoid. Measure maximum relative amplitude error against
the **instantaneous** envelope at window centers, and absolute error in
the fitted negative log-amplitude slope against prescribed damping.

Use one second at 16 kHz. Let the drive be
0.7 exp(−dt) cos(2π(950t + st²/2) + 0.37). Cross slopes s = 0, +24 and
−24 Hz/s with d = 0 and 1.5 per second. Window centers are .10 to .74 s
inclusive every .01 s. Use 64 and 128 ms symmetric windows with endpoints.
Freeze the longer width for validation after developing on the shorter.
Only the signal, nominal 950 Hz search center, clock and windows go to
the candidate. The chirp has constant envelope at d = 0. This does not
imply constant mechanical energy for a changing physical oscillator.

Require all twelve rows. Moving analysis must recover amplitude within
.1% and damping within .005/s. For each chirp require fixed amplitude
error above 2% and at least 20 times the moving error. Require fixed
and moving amplitude errors below .1% on stationary controls. Verify
the independently computed fixed trace reproduces the existing decay
estimate within 1e−9/s. Report even the cases where drift biases the
amplitude more than it biases the fitted decay.

## Result

**XK32 verified** · `taloneth_partial_drift`. The
[controls](https://github.com/rl337/submediant/tree/9387324/tests/acceptance/drift.py)
precede the [injected measurement](../../src/submediant/partial_drift.py).
PartialEnvelope converts the existing tracker's cents rate back to Hz/s
at the mean center time. For each window it integrates the fitted
frequency over local sample offsets before complex projection. Its input
does not include the amplitude, programmed drift or decay. The original
tracker and its fixed-carrier output remain unchanged.

The following upper bounds round the maximum error up. Moving rows pool
the two directions. Amplitude columns give worst relative errors over all
centers. Damping columns give absolute slope errors.

| Width (ms) | Motion (Hz/s) | Damping (/s) | Fixed amplitude | Moving amplitude | Fixed slope (/s) | Moving slope (/s) |
|---|---:|---:|---:|---:|---:|---:|
| 64 | 0 | 0 | .000025% | .000025% | 1e−13 | 1e−13 |
| 64 | 0 | 1.5 | .00882% | .00882% | 1e−13 | 1e−13 |
| 64 | ±24 | 0 | 13.397% | .000044% | .14369 | 9.74e−8 |
| 64 | ±24 | 1.5 | 8.939% | .00889% | .00580 | 1.25e−7 |
| 128 | 0 | 0 | .000014% | .000014% | 1e−13 | 1e−13 |
| 128 | 0 | 1.5 | .03536% | .03536% | 1e−13 | 1e−13 |
| 128 | ±24 | 0 | 44.320% | .000255% | .58314 | 2.69e−6 |
| 128 | ±24 | 1.5 | 31.477% | .03539% | .02108 | 7.25e−6 |

The fixed trace reproduced the previous estimator's decay to within
5e−15/s. The 128 ms constant-envelope sweeps actually produced apparent
**growth** of about .583/s in this interval as they approached the
selected carrier. With damping, the fixed analysis overestimated the
loss by .0211/s or less. A symmetric window also averages the curved
exponential envelope, explaining the residual bias even without motion.

These exact synthetic controls do not establish behavior on overlapping
partials, attacks, nonlinear drift or recorded piano audio. The earlier
[DDSP-Piano study](luthier2-sources.md#ddsp-piano) motivated the
question. No host output or external code is used. XK10 remains unchanged
and its retry stays behind ARCH01. Replay with
`PYTHONPATH=src:tests python -m unittest test_partial_drift test_partial_motion`.
