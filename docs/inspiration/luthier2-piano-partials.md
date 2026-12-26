# Piano partial motion and residual energy

## Frozen protocol on c4a743f

Isolate the stretching law and oscillator bank from
[DDSP-Piano](luthier2-sources.md#ddsp-piano). Use sample-rate
envelopes and actual TensorFlow operations. No learned checkpoint,
recording, training set or claim of a particular instrument. A known
generator lets us distinguish frequency errors from decay and noise.
No piano default changes. Freeze all controls before implementing
the estimator. A failed limit refutes that study. Invalid observations
or unresolved bands leave it inconclusive.

Use one second of dry 16 kHz audio. Calibration key 60 at 0.55
intensity, held keys 48 at 0.32 and 79 at 0.88. Set nominal frequency
from equal temperament A440. For the three rows use stiffness
0.0006, 0.00025 and 0.0012, drift +3, −5 and +6 cents per second.
The host takes the nominal frequency before stretch. Use six partials,
amplitude v^(1+0.1(n−1))/n with exponential decay 1.1+0.08n+0.4v
per second. Apply a causal 4 ms attack by multiplying by
1−exp(−t/0.004). Use t=i/16000 for i starting at zero. Synthesize
with cosine phase accumulated through the current tick. Store the
float32 host output as numerical observations. Repeat the capture
in a second process and require exact equality.

### P10a · Distinguish the first partial from the unstretched input

Use the host frequency vector at time zero. Compare the uncorrected
import of its first partial as the unstretched frequency with
normalization by the first stretch factor. Recover stiffness without
supplying it, using only the ratios of partials two and three to one.
Withhold partials four to six. Require absolute stiffness error below
1e−6, prediction below 0.01 cent and first-partial parity within
1e−8 Hz on all keys. Require at least 0.1 cent of pitch error on
each key for the naive import.

### IR10 · Isolated engine agreement

Match the measured first partial, then apply the declared drive,
stiffness and drift to a native analytical oscillator. Compare directly
with the pinned bank on both unseen pairs and calibration. Require
relative waveform L2 below 0.05 and relative RMS error below 0.005
at identical support without time shift or fitted gain. Reject the
same calculation with the wrong stretch convention by requiring
its relative waveform error to exceed twice the corrected error.
This tests oscillator agreement under controlled strike envelopes.
The neural mapping from key velocity to controls is outside scope.

### XK10 · Does a fitted residual hide pitch and damping errors?

Use real-valued synthetic white noise seeds 37, 53 and 91, attenuate
above 2 kHz by half in amplitude and normalize to RMS 0.00015,
0.00010 and 0.00025 respectively after a common 70–6500 Hz rectangular
Fourier passband. Apply that band to every target and candidate.
Track all six partials between 100 and 900 ms from the mixture using
nominal pitch only. Require maximum absolute drift error below
0.25 cent/s, exponential decay error below 0.05/s and first-partial
frequency error below 0.15 cent. For residual fitting partition
the passband at 2 kHz. Give the fit even the correct noise phase,
but only one real least-squares coefficient per band.
With the frozen clean host as control recover both noise gains
within 1e−6. Fit each native note with correct parameters, with zero
drift and with 0.75/s additional damping. Predict that both wrong
models retain at least three times the correct model's error after
fitting and at least 95% of their pre-fit L2 error. Report absolute
errors separately. No inference from this two-band fit to unrestricted
residuals or perceptual quality.

### IR80 eligibility and P80b · Directional piezo sensitivity

Inspection of the pinned [forte electric grand](luthier2-sources.md#forte)
shows a force-sensing piezo at the bridge. There is no pickup clearance
control. Do not treat tine voicing as a CP-70 string measurement. Keep
IR80 out of the numerical verdicts.

For a separate feasible comparison, measure the pre-pan piezo signal,
vertical, horizontal and longitudinal force contributions for keys 60
and 84. Keep the electric scale, default engine settings and velocity
0.7 fixed at 48 kHz. Reserve sensitivity 0.37 after endpoints 0 and 1.
Predict unchanged force paths and a linear combination of these forces.
Require two byte-identical runs, identical force triples across all
sensitivities for the first 8192 ticks and maximum error below 1e−9 N
for the held mixture at every 16th tick. Omitting horizontal force must
miss by over 0.1% relative L2 on each key. No claim about voltage after EQ.
