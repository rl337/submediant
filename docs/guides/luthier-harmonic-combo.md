# Harmonic balance and movement combination

This listening experiment separates targeted harmonic balance, changing relative harmonic amplitudes, and their combination. It is same-reference reconstruction: recorded amplitude information supplies diagnostic targets, not a learned instrument or independent validation. No recorded waveform or phase is mixed into the model.

```sh
python3 scripts/instrument_study.py luthier harmonic-combo register build/luthier-harmonic-detail-v1 build/luthier-harmonic-combo-v2
python3 scripts/instrument_study.py luthier harmonic-combo run build/luthier-harmonic-combo-v2
python3 scripts/instrument_study.py luthier harmonic-combo audit build/luthier-harmonic-combo-v2
```

Registration archives implementation and pins input manifests. Every run needs a new output directory. It processes all 54 existing reference recordings and four receivers, preserving roles and inherited pitch-tracking status. No winner is selected. Half- and full-strength factorial arms are retained alongside baseline, flat baseline, reversed movement and flat combined controls. The same three predeclared audition notes play reference, baseline, balance, movement, then both. Playback-only RMS factors and common headroom are saved.

The transform uses a 2048-frame periodic Hann STFT, 256-frame hop, zero boundary padding and inverse overlap-add. Reference channel powers and model receiver powers are averaged separately. Frozen performance pitch curves assign harmonic cells; prior independently tracked pitch diagnostics are a sensitivity check, not exact acoustic alignment. Up to 48 complete cells cover harmonics below Nyquist. Static factors target mean harmonic-power shares over 0.15–0.9 seconds. Dynamic factors transfer relative share movement, with a fixed one-frame Gaussian smoothing and weak-energy gates. Corrections taper near excerpt boundaries.

For each strength and harmonic, a bounded scalar solve normalizes the motion factor after clipping to preserve estimated baseline cell energy. Static and motion factors are constructed independently, multiplied for the combined arm, and bounded to ±24 dB. Log gains interpolate smoothly between harmonic centers, with unity at DC and beyond the outer boundary. Interpolation and STFT reconstruction can change the achieved cell balance; reanalysis measures the actual result. Model STFT phase is retained before reconstruction, which does not guarantee identical phase after reanalysis.

One scalar preserves whole-excerpt energy across all four receivers. This does not preserve every moment's loudness. The report retains raw energy, compensation, 40 ms RMS-envelope drift, clipping occupancy, weak baseline harmonics, peak level, reference-percentile/full-spectrum errors and per-receiver harmonic motion. Reference-derived motion is information from the target; lower error does not prove generalization. A gain cannot recreate a genuinely absent harmonic and may amplify weak residual noise.

Tests cover unity/constant-gain reconstruction, exact neutral behavior, deterministic replay, proportional receivers, energy conservation and post-clipping motion normalization. Existing performance controls, accepted instruments and physics coefficients remain unchanged. Unknown geometry, recording chain, licensing and body accuracy above 3.6 kHz remain limitations. Listening success would motivate a separate physical-model experiment, not automatic promotion.

Version 2 applies the reliability mask to both movement and its normalization scalar. Unsupported cells therefore remain at unity. The reversed control reverses only reliable indices within each harmonic. The first run is retained as superseded evidence because its normalization could affect unreliable cells. Version 2 additionally reports realized per-harmonic share changes and total variation versus baseline, exposing balance drift in movement-only arms.

## Version 2 observations

In the inherited tracked subset, median full-spectrum shape distance changes from 30.50 to 7.85 with static balance and 6.87 with the combination for Iowa; TinySOL changes from 34.05 to 8.49 and 7.10. Movement alone changes those distances only to 29.97 and 32.93. These same-reference reconstruction numbers are not validation scores for a learned physical instrument.

The combined arm increases median sustained harmonic motion toward the reference: Iowa 0.00199 baseline, 0.00572 combined, 0.00910 reference; TinySOL 0.00210, 0.01261, 0.01955. These are descriptive adjacent-frame Hellinger distances, not perceived texture percentages. Median combined RMS-envelope drift is about 0.08–0.09 dB; the maximum local drift in the tracked subset reaches 0.32 dB Iowa and 0.75 dB TinySOL.

Motion-only reconstruction changes average balance despite cell-level normalization: the largest harmonic-share total variation is 0.094 Iowa and 0.030 TinySOL. Therefore it is not a perfectly isolated temporal intervention. Clipping also introduces interaction in the combined arm. Many weak upper cells hit bounds; the first TinySOL note still lacks substantial high-frequency energy after correction. A bounded gain cannot establish that a physically absent harmonic was regenerated. All conditions remain listening diagnostics.
