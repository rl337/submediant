# Batch 15 · Pressure, frequency and time resolution

## Frozen protocol on f0ed8de

Use signed aligned synthetic signals, no clipping or fitted gains. Freeze
each comparator before its intervention. All gates apply to every relevant
case. A failed gate refutes the claim. Missing evidence is inconclusive.

### CORE03 · Does decimation preserve the late impulse?

Test HammerContact against EquirippleContact at 2, 4, 8 and 16 times
24 kHz. Use a deliberately slow contact at 55 Hz, velocity 0.2, stiffness
1e8, exponent 2.8 and 0.5 kg/s impedance. Require the unfiltered trace
to fill the 1/70 s solver budget at every rate and both filters to emit
16 extra bins. Require relative impulse error below 1e−12. Deliberately
cutting at the solver budget must lose more than 1e−4 of the impulse.
Check actual group delay against eight output frames after subtracting
the common bin-average delay, within 1e−8 frames from DC to 8 kHz at
10 Hz intervals. Retain C01's 6 dB gain above 14 kHz and 0.30 dB pass
ripple gates. Also compare the equal-delay, full-length outputs through
a linear 440 Hz mode by signed RMS difference relative to baseline.
Test numerical distinguishability at −120 dB separately. Human audibility
requires listener evidence and is outside this numerical decision.

### P38b · Does omission beat octave folding?

Use default level-only hard rubber bar kernels for MIDI 78, 91, 100
and 104. Measure before the contact pulse. Reference all four continuous
damped modes sampled at 96 kHz, projected onto frequencies strictly below
12 kHz by an ideal Fourier mask over one second and sampled at 24 kHz.
Check reference convergence at 192 kHz within 1% of reference norm.
Report removed spectral energy and relative waveform error. Compare the
current omission rule with retaining each excessive mode at successively
halved frequency, holding its amplitude and decay fixed. Require exact
parity on the lowest bar and lower relative error for omission on each
other bar. This independently implements a concept from
[synxylo](https://github.com/mosmeh/synxylo/blob/d0c3d0b73c650dbfddccd18869cbb6c3a6fca331/src/worklet.js#L102).
No execution or source reuse of the held worklet.

### P17a and NF17 · Can we locate a quiet loss?

At 24 kHz generate 2048 signed synthetic samples from each of seeds 17
and 91. Split equal attack and tail segments, scaling the latter by
1/1024. Independently average each initial sample with its predecessor
(zero before start), halve only the tail or invert the entire sign.
Record whole-event FilterTransfer shape and magnitude errors first.
P17a predicts the half-tail case scores below 1% whole-event shape error
but exceeds 0.6 natural-log error on the tail alone. Smearing must exceed
0.01 linear error on attack. Require zero error in unaffected regions,
and zero magnitude scores for polarity reversal despite relative signed
error two. Check both scales at 64, 256 and 512 samples separately.

NF17 requires all local linear and natural-log mean absolute differences
within 2e−5 of the direct float32 DDSP outputs, including seed 91 withheld
from development. Two fresh CPU processes must give identical hashes.
Never train on either seed. Measure periodic Hann transforms at quarter
hops, pad the end and replace only nonpositive magnitudes with 1e−5
before taking logs. Use identical pressure proxies without normalization.
