# Source versus body with a frozen correction

This four-way listening comparison uses the same 22.080-second Spring violin performance and frozen pitch/amplitude controls:

1. Source excitation alone, S.
2. Source through the exported physical body, B.
3. Source through the frozen correction, cT(S).
4. Body output through that identical correction, cT(B).

```sh
python3 scripts/instrument_study.py luthier source-body-phrase register build/luthier-phrase-combo-v1 build/luthier-source-body-phrase-v1
python3 scripts/instrument_study.py luthier source-body-phrase run build/luthier-source-body-phrase-v1
python3 scripts/instrument_study.py luthier source-body-phrase audit build/luthier-source-body-phrase-v1
```

Registration pins the original phrase, receiver arrays, reference and controls, and archives implementation. Use a new output directory. The injected capture adapter records final interpolated log-gain fields from the existing body-conditioned correction, including reliable masks, clipping and note gates. These fields assemble into one full STFT bank with checked exclusive note ownership. Applying that bank independently to the saved body must reproduce the previous corrected body exactly, using the original body energy scalar. The bank and scalar are saved and hashed before processing the source-only signal.

The native pitched source is then rerendered continuously with the same 70 expressive note controls. An independent 137-frame replay must match exactly. Convolution with the same exported kernel must reproduce all four saved body receivers exactly. No new alignment, source-specific gain estimation, mask, processing normalization or parameter fit is permitted. The same sample rate, STFT window, hop, frame origin, boundary padding, inverse and crop apply to each corrected arm.

The page supplies the reference and four players. Playback uses one active-RMS gain per file and one common four-times-oversampled-peak headroom factor, with identical excerpt-edge fades. These constant gains remove overall level differences for listening. Raw arrays, float WAVs and reference-percentile diagnostics preserve original levels; raw float source peaks may exceed unity and should not be used as normalized listening files.

The first study passed exact source replay, source-to-body reconstruction, previous corrected-body reconstruction, and frozen-bank hash checks. Unity reconstruction errors are below 7e-16. The shared processing energy scalar is 1.0253371. Listening files need no additional common headroom attenuation; their largest four-times-oversampled peak estimate is 0.16731.

Whole-phrase normalized spectral-shape distances are 31.47 source, 34.70 body, 29.14 corrected source and 27.39 corrected body. These are descriptive cross-pitch measurements, not watery-quality scores or a physical-model verdict. The source is a stylized excitation, not an isolated-string recording. A body-derived correction is not the optimal correction for the source. This experiment identifies audible differences and interactions within this pipeline; it cannot alone establish which physical law is wrong. Existing source licensing, geometry, recording and high-frequency body limitations remain.
