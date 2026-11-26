# Phrase window and movement comparison

Compare the same 22.080-second expressive violin phrase at 2048, 1024 and 512 analysis samples (85.3, 42.7 and 21.3 ms at 24 kHz), with balance-only and combined balance/movement arms at each size. This is a six-condition listening study prompted by a watery quality in the combined render; no condition is automatically selected.

```sh
python3 scripts/instrument_study.py luthier phrase-windows register build/luthier-phrase-combo-v1 build/luthier-phrase-windows-v1
python3 scripts/instrument_study.py luthier phrase-windows run build/luthier-phrase-windows-v1
python3 scripts/instrument_study.py luthier phrase-windows audit build/luthier-phrase-windows-v1
```

The saved four-receiver baseline and reference are reused without native rerendering. All variants retain a 256-sample hop, the same frozen pitch/amplitude controls, 2048-sample eligibility boundaries, minimum eight reliable windows, 25 ms edge gates and one-frame log-gain smoothing. Actual FFT and inverse sizes change; note support does not expand with the shorter window. All six have the same 61 supported notes, frame counts and gate counts. Harmonic-cell reliability can still differ, and its counts are recorded.

Balance-only omits reference-derived harmonic-movement factors. It still follows each note's pitch and edge taper and is not globally time-invariant EQ. The shared gain bounds, energy normalization and reference-conditioned targets remain unchanged. Shorter windows alter both estimation and synthesis: improved timing resolution trades against broader spectral leakage and poorer harmonic separation. At 512 samples, FFT spacing is 46.875 Hz and Hann effective resolution is broader. This is not a pure causal test of temporal smearing.

Each actual STFT/inverse path performs a unity round trip before energy normalization, including phrase boundaries. The direct strength-zero bypass is tested separately. First-run maximum unity errors are approximately 8.3e-17 to 1.1e-16. The 2048/both output exactly matches the previous saved receiver arrays; each arm rerenders exactly. All source/artifact audits pass.

Playback uses one active-RMS scalar per arm and shared four-times-oversampled-peak headroom across all players. These playback factors are distinct from four-receiver processing energy compensation; unnormalized arrays remain available. No limiter or time-dependent listening gain is used. The page contains the reference and all six variants, labeled by window duration and correction type.

In the first run, whole-phrase normalized spectral-shape distances for combined processing are 27.386 (2048), 27.384 (1024) and 27.607 (512). Balance-only distances are 27.587, 27.634 and 27.872. These nearly tied descriptive scores do not measure watery perception or establish improvement. Combined RMS-envelope drift rises from 0.351 to 0.373 and 0.387 dB as windows shorten; balance-only drift is about 0.233–0.242 dB. Clipping and weak-harmonic limits remain visible in per-note diagnostics.

The historical default `PhraseComboOptions` still uses 2048 samples and combined processing. Explicit configuration enables this diagnostic; accepted instruments and historical artifacts are not changed. The experiment still borrows target harmonic amplitudes and does not establish a general physical violin model.
