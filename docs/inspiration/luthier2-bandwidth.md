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

## Results

### CORE03 · Verified for the measured impulse and delay

All contacts reached 343 bins. Both filtered traces continued through
359 bins. The last sixteen bins matter even though the mechanical
integration has stopped. Across both filters relative impulse error
was at most 4.45e−16 and delay error at most 2.31e−14 output frames.

| Factor | Standard stop dB | Equiripple stop dB | Gain dB | Equiripple ripple dB | Cropped loss %, standard → equiripple | Motion difference dB |
|---|---:|---:|---:|---:|---:|---:|
| 2 | −60.185 | −87.672 | 27.487 | 0.01891 | 1.40350 → 1.40363 | −76.46 |
| 4 | −61.933 | −88.753 | 26.820 | 0.01214 | 1.44908 → 1.44911 | −89.83 |
| 8 | −61.608 | −88.263 | 26.655 | 0.01954 | 1.44910 → 1.44909 | −73.46 |
| 16 | −61.373 | −88.158 | 26.785 | 0.02049 | 1.46047 → 1.46045 | −71.89 |

The 440 Hz mode with a 36/s decay rate over 100 ms resolved a nonzero
change at every rate. The largest gain in stop rejection did not yield
the smallest waveform difference. Neither observation establishes
audibility. Blind, level-controlled listening remains open. This test
bounds filtering of the available force and says nothing about missing
mechanical motion after the integration budget. See the
[earlier filter design and credit](luthier2-experiments.md#l2-c01--high-rate-contact-rejection).

### P38b · Verified for modal omission on these four bars

| MIDI | Retained modes | Removed energy % | Relative error %, omission → folding | Penalty in percentage points | Reference drift % |
|---|---:|---:|---:|---:|---:|
| 78 | 4 | 0.00056 | 0.3397 → 0.3397 | 0 | 0.0130 |
| 91 | 3 | 0.42639 | 0.7395 → 6.5952 | 5.8557 | 0.0278 |
| 100 | 2 | 0.43020 | 0.9070 → 6.6187 | 5.7118 | 0.0474 |
| 104 | 2 | 0.43348 | 1.1746 → 6.6858 | 5.5112 | 0.0606 |

The analytical fold adds wrong-frequency energy. Native omission still
differs from a projected continuous transient, even on the lowest bar.
On MIDI 100 a folded resonance at 11778.19 Hz lies inside Nyquist
but exceeds the renderer's 11760 Hz safety bound. The initial attempt
to construct this mode correctly failed. Preserve it and every other
folded addition in the analytical comparator with no change to output
safety limits. The original retained modes use the same renderer for
both arms. No retuning or dropping of bars.

### P17a and NF17 · Verified for signed synthetic inputs

Whole-event shape and magnitude scores are percentages. The local scores
are mean absolute differences in raw transform magnitude or natural logs.
Their units differ, so a subtraction across columns would be misleading.

| Seed | Blurred attack shape / magnitude % | Half tail shape / magnitude % | Smallest attack linear difference | Smallest tail log difference |
|---|---:|---:|---:|---:|
| 17 | 31.84779 / 48.45403 | 0.02461 / 0.03480 | 0.46007 | 0.69315 |
| 91 | 31.21682 / 47.36221 | 0.02345 / 0.03317 | 0.45026 | 0.69315 |

The local tail score recovered ln(2) to floating precision. In both
cases the opposite interval had zero error. Reversing polarity also
gave zero local magnitude error but a signed relative difference of
two. Retain signed samples when phase or signal direction matters.
The maximum absolute local discrepancy across all 72 paired scores
was 1.77e−7, including the independent second seed. No optimizer,
instrument or playback settings changed.

## Replay and provenance

[Before intervention](https://github.com/rl337/submediant/tree/b28c9097e2c2caa0a46bde29a9cbc53668f394cf/scripts/bandwidth)
contains the probe, signal generator and per-case baseline with operator
settings in the paired [measurement](https://github.com/rl337/submediant/blob/b28c9097e2c2caa0a46bde29a9cbc53668f394cf/tests/acceptance/bandwidth.py).
Run `PYTHONPATH=src:tests OPENBLAS_NUM_THREADS=1 python scripts/bandwidth/baseline.py`
there in the repository environment. Preserve numerical tolerances
across machines. The standard filter is `submediant.midpoint-hammer-v1`,
the trial is `submediant.midpoint-equiripple-v1`, the bar is
`submediant.effective-struck-bar-graph-v1` and whole-event scoring uses
FilterTransfer on unwindowed one-sided magnitude-squared transforms.

The numerical reference uses [Magenta DDSP SpectralLoss](https://github.com/magenta/ddsp/blob/676aa9d8016e9b0e962d02cb9133081439e4a435/ddsp/losses.py#L132)
at [676aa9d](https://github.com/magenta/ddsp/tree/676aa9d8016e9b0e962d02cb9133081439e4a435)
under [Apache 2.0](https://github.com/magenta/ddsp/blob/676aa9d8016e9b0e962d02cb9133081439e4a435/LICENSE).
The host verifies the Git blob IDs of core.py, spectral_ops.py and
losses.py before executing the original named functions and classes
directly. It excludes the unrelated startup, model and dataset imports.
No weights, recordings or upstream code are bundled in the local meter.
The external run used a separate Linux x86-64 Python 3.12.14 environment
with tensorflow-cpu 2.19.0, keras 3.16.0, gin-config 0.5.0 and NumPy 2.1.3.

At the baseline revision set DDSP to the pinned source checkout,
then use that separate Python environment.

```sh
mkdir -p build/ddsp
for run in 1 2
do
    TF_ENABLE_ONEDNN_OPTS=0 python scripts/bandwidth/ddsp_host.py "$DDSP/ddsp" >"build/ddsp/$run.json"
done
cmp build/ddsp/1.json build/ddsp/2.json
sha256sum build/ddsp/1.json
```

Both processes returned SHA-256
`5996cf5f492fa70b81786f42feb7b48d5ba6c19da7071f7d5553e94080cc38c1`.
The [fixture](../../tests/fixtures/bandwidth/ddsp.json) includes the
little-endian float32 hash per seed for the stacked reference, blur,
half-tail and sign-reversed inputs. Rows alternate attack and tail for
each variant in that order, with linear then logarithmic scores for
each ascending window length. The local service is SpectralDistance
through SpectralDistanceConfig. The normal checkout runs the
[four stories](../../tests/fixtures/acceptance/bandwidth) without external
dependencies. `PYTHONPATH=src:tests python -m unittest test_spectral_distance`
checks zero handling, partial frames and injected adverse replacements.
