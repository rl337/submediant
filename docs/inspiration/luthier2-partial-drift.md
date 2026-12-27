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
