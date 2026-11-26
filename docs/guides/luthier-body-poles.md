# Lower body modes and high-frequency compensation

This nine-condition study tests the listener's lower-body-resonance hypothesis independently of high-frequency attenuation, using the same expressive Spring violin phrase, source, frozen correction and correction scalar.

```sh
python3 scripts/instrument_study.py luthier body-poles register build/luthier-source-body-phrase-v1 build/luthier-body-poles-v2
python3 scripts/instrument_study.py luthier body-poles run build/luthier-body-poles-v2
python3 scripts/instrument_study.py luthier body-poles audit build/luthier-body-poles-v2
```

The grid crosses all-mode frequency scales 1.00, 0.85 and 0.70 with high shelves of 0, +6 and +12 dB. The fixed shelf pole is 2500 Hz, inherited from the prior crispness protocol; it is not a gain-independent midpoint. All nine cells remain available, with no optimizer or promotion.

Frequency scaling replaces squared modal frequencies by s² times their original values and damping coefficients by s times their original values. This preserves each mode's damping ratio. Force coefficients, observation matrices, spatial positions and residues remain unchanged. It changes all modes and their resulting response gain; it is neither a pure peak translation nor an identified geometry change. The lowest mode changes from about 121 Hz to 103 or 85 Hz.

The high shelf is explicit spectral compensation, applied causally to the continuous body prefix before the frozen time-frequency correction. It is deliberately not a modal damping change: changing high-frequency damping would also alter resonance widths and decay. No variant-specific processing normalization is used. Listening files receive one constant active-RMS gain per variant and shared oversampled-peak headroom; raw arrays and transfer gains remain available.

Each body bank is validated for positive mechanics, stable digital poles and consistent reconstructed coefficients. Four-receiver impulse kernels use the existing 192 kHz internal renderer with onset and tail checks. Their convolution is checked against native rendering on an impulse-plus-tone probe. Response plots use the complete kernel padded to 262144 samples, with a length guard and the actual digital shelf response. Modal parameters are retained separately so sampled response plots do not substitute for pole evidence. Full-band listening remains exploratory above the previously checked 3.6 kHz band.

The completed run reproduces the frozen source exactly and the neutral body/corrected output within the declared tolerance. Maximum native/cache relative error is below 2.5e-13; captured kernel tail peaks relative to total peak are below 7e-17. Corrections rerender exactly. Source, score, timing, performance controls, spatial observations and final frozen correction are unchanged across the grid.

Whole-phrase normalized spectral-shape distances are 27.39 for the current body; 25.35 for 15% lower modes alone; 25.15 for +6 dB shelf alone; and 23.94 for their combination. Thirty-percent lower modes score 36.50 without a shelf, 33.24 with +6 dB and 29.70 with +12 dB. These are descriptive same-reference diagnostics, not perceptual judgments or evidence of recovered violin dimensions. Listening must establish whether any variant reduces the reported muffling/watery quality.

The incomplete v1 attempt is preserved with a failure record: decimal filenames collided in a helper that replaces suffixes. V2 encodes decimal bank filenames safely and adds an explicit FFT no-truncation guard. Sound parameters are unchanged. No accepted instrument or hierarchy entry is modified.
