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

## Capture and replay

The [oscillator protocol](https://github.com/rl337/submediant/commit/987825c)
predates the [TensorFlow capture](https://github.com/rl337/submediant/tree/8e5055589df27447568d812ba6fc66a5e91e8fce/scripts/partials).
The [directional protocol](https://github.com/rl337/submediant/commit/a484056)
precedes the [force probe and source manifest](https://github.com/rl337/submediant/tree/1d7b63eb5dc76f9b33f220dc1b9e2791c01db47e/scripts/partials).
All capture programs are archived at the latter revision. The
[acceptance stages](../../tests/fixtures/acceptance/partials) use only
the [numerical observations](../../tests/fixtures/partials) with
SHA-256 checks in [the adapter](../../tests/acceptance/partials.py).

For the oscillator, use Python 3.12, TensorFlow CPU 2.19.0, NumPy 2.1.3,
TF_ENABLE_ONEDNN_OPTS=0 and one OpenBLAS thread. Run capture.py with
the following two files in order and a fresh output directory. Compare
two independent runs byte for byte. Each f32 file contains 16000
little-endian mono float32 values for a single analytical test strike.
The JSON preserves strike controls, measured starting frequencies, the
naive first-partial error in cents and uncorrected relative waveform L2.

* [Magenta core.py](https://github.com/magenta/ddsp/blob/676aa9d8016e9b0e962d02cb9133081439e4a435/ddsp/core.py)
  (Apache-2.0) SHA-256 58d2e8cdb6648c72732a11eb76e325e5b9b65bd5c026637bde0fd9a896e3c385.
* [DDSP-Piano inharm_synth.py](https://github.com/lrenault/ddsp-piano/blob/e868b7ccd3fe31b39132048a72561d7fcf1b465f/ddsp_piano/modules/inharm_synth.py#L20-L84)
  (Apache-2.0) SHA-256 2b125a740dc504319a353dec45f57ea40b194d74986cec9bc5f115aadab9817f.

Execute the original frequency and cosine bank functions with Nyquist
masking and angular accumulation in 1000-tick chunks. Remove only the
gin configuration decorator on angular_cumsum. The dry host and its
naive comparator use the same inclusive clock. Native synthesis uses
float64 accumulation. Compare numerically across platforms. Float32
rounding and window bias limit these tests.

For the [MIT forte engine](https://github.com/jdthaler/forte/tree/6428c4d0b9e2f101ed0e130fa01c26da38c9302c/native/instruments/grand)
copy the five grand files listed in upstream.sha256, native/core/include/forte
as forte, and native/core/src/{tuning,fdlibm}.cpp to an empty directory.
Copy piezo.cpp, probe.sh and the manifest alongside them. Verify with
sha256sum -c upstream.sha256. Run bash probe.sh on Linux with g++ C++20,
then run reduce.py with p1 and a destination path. The process waits
for the key model before striking. Unmodified defaults except pickH.
Both captures had SHA-256 29353eef5e4235b4f63776dec20d7cac60c6d1a9f504c0600615212c8d5ab205.
The reduction checks the full mechanical traces before retaining every
sixteenth sample in key, sensitivity, time and channel order. Channels
are vertical, sideways, longitudinal and piezo force in little-endian
float64. No source library or upstream performance is included.

## Results

**P10a verified.** For n = 2 and 3, regress (fₙ / n f₁)² − 1 on n² − 1
through zero. The slope is B/(1+B). Maximum absolute error in B was
1.72e−8 or less. Anchoring partial one preserved its frequency exactly.
The maximum error on partials four through six was 0.000414 cent.

**IR10 verified for the isolated oscillator.** No weights, upstream
recordings or training data were needed. Error against the original
host fell by at least a factor of 275. Fractional RMS discrepancy was
below 1.65e−7. A learned velocity response remains untested.

| Key | Intensity | Naive pitch error, cents | Naive L2 | Corrected L2 |
|---:|---:|---:|---:|---:|
| 60 | 0.55 | 0.5192 | 0.30053 | 0.0007763 |
| 48 | 0.32 | 0.2164 | 0.06223 | 0.0002259 |
| 79 | 0.88 | 1.0381 | 1.05879 | 0.0015196 |

**XK10 refuted on decay.** An FFT peak within 0.45 nominal fundamental
spacings of each harmonic supplies a local carrier. Demodulate 128 ms
Blackman–Harris windows every 10 ms. Estimate drift from a quadratic
fit of unwrapped phase and damping from a linear log-magnitude fit.
All first-partial errors were under 0.00477 cent. Both fitted gains
on the clean control were within 3e−15 of one. The table reports
maximum errors per key and post-fit RMS in signal units.

| Key | Drift error cents/s | Decay error /s | Correct | No drift | Excess damping |
|---:|---:|---:|---:|---:|---:|
| 60 | 0.01955 | 0.00948 | 0.0002023 | 0.12073 | 0.05966 |
| 48 | 0.01286 | 0.00872 | 0.0000344 | 0.06157 | 0.03587 |
| 79 | 0.00806 | 0.37874 | 0.0006249 | 0.39979 | 0.09044 |

Both wrong models kept over 99.97% of the initial error after noise
fitting. Even the smaller error ratio exceeded 144. That separation
does not rescue the failed 0.05/s limit. Motion away from a fixed
carrier can reduce window amplitude even at constant physical energy.
Test that explanation independently before reusing this decay measure.

**P80b verified. IR80 remains unsupported.** The [pickup settings](https://github.com/jdthaler/forte/blob/6428c4d0b9e2f101ed0e130fa01c26da38c9302c/native/instruments/grand/grand-params.h#L99-L101)
control blend, sideways sensitivity and input resistance.
[The voice](https://github.com/jdthaler/forte/blob/6428c4d0b9e2f101ed0e130fa01c26da38c9302c/native/instruments/grand/grand-engine.cpp#L336-L340)
adds vertical and longitudinal contributions to scaled horizontal
force. The three force histories matched across the entire first 8192
ticks on each key. The projection reproduced every retained output
exactly. Omitting the sideways contribution missed by over 3.76%
relative L2 for both held traces. This study supplies no clearance
measurement or evidence about a nonlinear magnetic pickup.
