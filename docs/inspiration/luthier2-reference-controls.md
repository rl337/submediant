# Reference controls on f83f0a8

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

## Frozen before measurements

**REF20.** A 41-bin running median with reflected edges followed by Gaussian smoothing (σ = 8 bins, reflect) of a calibration log magnitude ratio should retain stationary gain while rejecting sparse harmonics. Use 0–12000 Hz in 5 Hz bins. The oracle is zero, +6 dB or 4 cos(2πf/3000) − 2 sin(2πf/1500) dB. Add alternating ±12 dB errors within 5 Hz of positive multiples of 120, 220 or 390 Hz. Include clean identity and +6 dB. Freeze the envelope without consulting the oracle. Score RMS dB deviation from the known stationary response on the entire grid and separately at multiples of an unseen 175 Hz. Require each ≤0.25 dB, ≥80% reduction against direct log ratio on contaminated full grids, and ≤1e−10 dB on clean constants. These synthetic spectra test separation, without establishing waveform transfer or phase.

Three independent agreement tests use two fresh external processes per observation. Freeze their outputs first. No fit, no shifts, no performance claims. Raw captures stay private.

* **IR06.** Predict the STK bow bridge delay output over 2400 frames at 24 kHz, 240 Hz, position 16/128, fixed unit envelope and amplitude 0.5, CC2 = 32, 64 or 96. Reserve 96. Require relative L2 ≤1e−8 per entire trace and distinct responses. Measure upstream of the body.
* **NF56.** Recover a synthetic normalized complex mobility doublet with 400 Hz and 410 or 424 Hz, damping ratios 0.01 and 0.012, numerators 2s+400 and 1.5s−200. Sample at integer Hz from 350 through 475. Hold out the second spacing. Given exact poles, require peak frequencies (lower bin on ties) within 1 Hz and each complex pole residue within 1e−8 absolute of PeakPickingTools. This tests recovery conditional on known poles.
* **NF62.** Predict pressure reflection (Z−Z₀)/(Z+Z₀) at the exit plane under exp(+iωt), c = 344 m/s, ρ = 1.2 kg/m³, diameter 20 mm. Test NONE, PIPE and BUFFLE at 250, 1000 and held-out 2500 Hz. Require complex distance ≤1e−10 for all nine. Use the pinned calcimp-R boundary function with a local H₁ series in place of Cephes. This cannot qualify the entire solver.

## Results

**REF20 verified on synthetic spectra.** Clean constant error was at most 8.89e−16 dB. Contaminated constant responses returned to that precision. The table gives the smooth target results. The two contaminated constant targets had the same baseline errors. Even at 120 Hz spacing the median window contained enough uncontaminated bins to suppress the lines. A narrow physical resonance could also be rejected. The fresh [instrument tests](luthier2-smooth-transfer.md) retain their own gates.

| Spacing Hz | Direct RMS dB | Stationary RMS dB | Stationary at unseen harmonics dB |
|---|---:|---:|---:|
| 120 | 4.23468 | 0.04539 | 0.03466 |
| 220 | 3.11704 | 0.07226 | 0.06682 |
| 390 | 2.32331 | 0.06209 | 0.04682 |

**IR06 verified for the internal bridge wave.** [STK Bowed](https://github.com/thestk/stk/blob/6aacd357d76250bb7da2b1ddf675651828784bbc/include/Bowed.h#L104-L123) by Cook and Scavone and its [bow table](https://github.com/thestk/stk/blob/6aacd357d76250bb7da2b1ddf675651828784bbc/include/BowTable.h) motivated SplitBow. Its typed probe schedules incident waves at integer delays 12 and 84, reads the last output on the following tick and feeds back one-pole loss. All three complete traces matched exactly (relative L2 0). This internal reproduction excludes fractional delays, body radiation, speed calibration and the attack envelope. Pressure here is a controller, not newtons.

**NF56 verified with prescribed poles.** Used [Ablitzer's FindAmplitudes](https://github.com/FredericAblitzer/PeakPickingTools/blob/89485c46ae5287f5248b9983a706f129877a24b0/PeakPickingTools.m#L839-L889) with complex modes enabled. The Octave host converts the fitted numerator to a positive-frequency residue and locates each isolated modal peak on the integer grid. Our solver fits conjugate partial fractions by complex least squares. All four peak offsets were zero. Residue distances in row order were 3.94e−15, 4.44e−15, 4.82e−15 and 4.94e−15 or less. This leaves unknown-pole identification and a withheld notch for P56a.

**NF62 verified on the isolated radiation function.** [Ishizaki's rad_imp](https://github.com/Yoshinobu-Ishizaki/calcimp-R/blob/8d4b96f608fa0f7f54fd5e22381f1fccdfd2d8ae/src/zmensur.c#L1284-L1331) uses a piston response and scales resistance and reactance by 0.5 and 0.7 for PIPE. Compared the pinned C function using libm J₁ and a 21-term H₁ series to local SciPy special functions. Worst complex distances for NONE, PIPE and BUFFLE were 0, 1.12e−16 and 4.01e−16. The zero load gives −1 at all frequencies. PIPE reproduces a heuristic. [RE10](luthier2-bell-load.md) remains the independent low-frequency check. Count the R and Python implementations as related.

## Replay

[Capture script](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/scripts/luthier2_boundary_capture.sh) requires the [inventory](luthier2-comparison-inventory.md) pins and Git objects, GCC/G++ 14.2 and Octave CLI 9.4.0. The STK notice and both MIT licenses stay with their checkouts. No example data, full R package, MATLAB GUI or external audio library is required. The command extracts the pinned functions locally. Use new paths and keep outputs private. [Measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_reference_controls.py) checks paired raw hashes and controls before the [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_reference_control_trial.py) checks the entire baseline.

```sh
d=build/luthier2/REF20
mkdir -p "$d"
bash scripts/luthier2_boundary_capture.sh "$STK" "$PEAK_PICKING_TOOLS" "$CALCIMP_R" "$d/captures"
python scripts/instrument_study.py luthier reference-control-study --help
python scripts/instrument_study.py luthier reference-control-study --captures "$d/captures" --output "$d/before.json"
python scripts/instrument_study.py luthier reference-control-study --captures "$d/captures" --baseline "$d/before.json" --output "$d/after.json"
```

Baseline SHA-256 `cb1b1ae1eef3f1c22224cb04371b9c9a5214c37b54fc1fa17c1a4938fc188b79`. Paired SHA-256 `5c6ed410399e52c7c1b16c30a77385af3622172ec25c72493f69a5e502b409ca`.
