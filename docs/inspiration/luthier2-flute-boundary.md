# XA24, XA02 and XA03 — Jet phase and flute boundaries

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

## Frozen protocol at f83f0a8

Measurement studies only. One pass per case, no fitting, exclusions, playback changes or acoustic recordings. Require all gates within each study. Invalid or incomplete observations stop the comparison.

**XA24.** Predict that rotating six local 1 ms cosine and sine projections at 1310 Hz to a common origin and solving the two-component least-squares problem preserves the phase of the 6 ms jet prefix lost to coarse averaging. Use all twenty XA20 open 6 mm attacks (0 and 100 µm, seeds 17 and 29, ramps 8, 18, 32, 46 and 60 ms to 500 Pa, 48 kHz). Stop before frame 288 and recheck all XA20 onset brackets. Compare the dry result to independent direct integration of the hiss-on velocity over those 288 samples. The baseline reconstructs each millisecond with its existing XA23 signed mean. Require maximum component error ≤1e−10 m/s, improvement on every row, and a swapped-seed error >1e−6 m/s at fixed ramp and aim. Check the recovered cosine and sine coefficients of unit sinusoids at phases 0, π/2, π and −π/3 within 1e−10. This is development evidence for a meter only.

**XA02.** Predict that a resolved blind side branch improves over lumped cork compliance. Compare admittance normalized by the bore characteristic admittance to the exact rigid-end return at 100, 750, 2000 and 3500 Hz with cavity lengths 5, 10 and 17 mm and common radius 8 mm. Require relative complex error ≤1e−10 per point and strict improvement. Independently infer foot correction from the slope of inlet reflection phase on WIND08's 22.5–497.5 Hz grid. Fit lengths in radii after subtracting the nominal 430 mm tube. Require release, unflanged and deliberately doubled unflanged corrections within 1e−9 radii of 0, 0.6133 and 1.2266 respectively and detect only the doubled case above 0.92 radii.

**XA03.** Predict that independent aperture and jet offset controls distinguish passive tuning from even-driven flow. Use a synthetic 540 mm cylindrical pipe of radius 9 mm, ideal open foot and 6 mm effective mouth length. Cross aperture areas 90 and 55 mm² with normalized offsets 0 and ±0.2. Keep P69's DC-subtracted tanh jet and drive it with 0.8 cosine deflection at 270 and 300 Hz. Compare first passive open-mode frequency and signed foot flow ratios H2/H1 and H4/H1 to independent phase closure and logistic integral controls. The baseline varies offset at fixed 90 mm². Require frequency error ≤1e−7 Hz, each ratio error ≤1e−10, strictly improved tuning for every narrower aperture, and improved maximum ratio error there for both biased offsets. Narrowing must lower the resonance by >5 cents. At fixed opening require tuning invariant within 1e−7 Hz, centered even ratios below 1e−10, biased |H2/H1| above 1e−4, and sign reversal within 1e−10 for both ratios. The idealized passive and driven probes do not establish a player's tilt trajectory.

## XA24 verified on the development attacks

The [capture](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/scripts/luthier2_jet_quadrature.cc) uses [Pajupilli's internal turbulence velocity](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/flute.cc#L706-L736), Apache-2.0. The [script](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/scripts/luthier2_jet_quadrature.sh) verifies each source file against the revision, uses the XA23 callback and repeats in a fresh process. The [packaged scalars](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/data/luthier/xa24-pajupilli.json) are aim in µm, seed, ramp in ms, six dry blocks and the wet target. Each block stores sum, sum of squares and signed cosine and sine sums relative to its first sample. The direct target uses an independent instrument with direct hiss 4 and extended precision over the full window. Source moments matched XA23 exactly. The shortest interval from the cutoff to a bracket was 95 frames.

The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_flute_boundary_study.py) projects the piecewise constant velocity. The [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_flute_boundary_trial.py) rotates each local sum by its starting phase. Both solve for coefficients of cos(ωt) and sin(ωt) over 7.86 cycles, retaining the finite-window cross term. The largest known-phase error was 6.67e−16 m/s or less. Across twenty paired observations the baseline errors ranged from 0.000649 to 0.003924 m/s. Maximum paired error fell to 1.22e−17 m/s or less. Minimum swapped error was 0.001149 m/s. These internal velocities can already contain feedback. Measurement agreement alone gives no evidence of predictive value.

## XA02 verified for the synthetic tube

[Pajupilli](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/bore.cc#L52-L115) assigns leftover cork volume to a cell and loads the foot with radiation mass. Here a stronger simplification lumps the entire cavity into normalized admittance i k L. AIR01 resolves the closed branch at the inlet. Subtract the matched main bore's unit admittance and compare to (1 − R)/(1 + R) for rigid pressure reflection R = exp(−2 i k L). Use exp(+iωt), density 1.2 kg/m³ and sound speed 344 m/s throughout. Across twelve cases the lumped relative error ranged from 0.00278% to 42.86%. The resolved branch stayed below 6.52e−15 fractional error.

The negative unwrapped inlet phase slope divided by two estimates total path length after removing pressure inversion. WIND08 supplied the loaded inlet. A second propagation delay of 0.6133 radii each way provided the fault. The estimates were 0, 0.6133 and 1.2266 radii to within 1.25e−14. Only the third triggered. This checks accounting of the prescribed low-frequency limit. No independent radiation data were acquired.

## XA03 verified for imposed displacement

[PMS](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/world_winds.rs#L1071-L1085) maps a relaxing head-tilt envelope to pitch bend. We instead ask what the isolated aperture and offset controls can explain. No PMS coefficients or recordings enter this analytical fixture. The reference solves k L + atan(k d) = π for d equal to mouth length times bore-to-aperture area ratio. It integrates the displaced logistic transfer at 2048 phases, then divides each harmonic by cos(k L) + sin(k L)/(k d). The local trial uses AIR01 pressure and flow for unit foot flow with a parallel mouth inertance. P69 drives this linear network with 256 samples per period. The reported ratios retain signs relative to the fundamental.

Narrowing lowered the first resonance from 308.8453 to 303.0598 Hz (−32.7385 cents). Across twelve cases the fixed-opening control missed tuning by up to 5.78554 Hz and ratios by 0.0066031. The trial matched tuning within 1e−7 Hz and ratios to 1.39e−16 or better. At +0.2 offset and 270 Hz, H2/H1 changed from 0.066919 to 0.064189. Reversing offset reversed the even ratios without changing tuning. These controls exclude jet feedback, loss, a moving aperture and anatomical constraints.

## Replay

Use new paths. Optional recapture on Linux with g++ 14.2 uses a local pinned checkout.

```sh
PJ=build/luthier2/REF15/pajupilli bash scripts/luthier2_jet_quadrature.sh
cmp build/luthier2/XA24/prefix/observations.json src/submediant/data/luthier/xa24-pajupilli.json
python scripts/instrument_study.py luthier flute-boundary-study --help
python scripts/instrument_study.py luthier flute-boundary-study --output build/luthier2/XA24/before.json
python scripts/instrument_study.py luthier flute-boundary-study --baseline build/luthier2/XA24/before.json --output build/luthier2/XA24/after.json
```

Linux SHA-256 baseline `7750ec9e19d40011a046d80497f434dbc474c536b5bc8c094aade010820890a3`, paired and repeat `c11bab3a7cc3ca3bbecea6d05f9a70be2d0ff017a7affcc9dab9be2e241031e2`.
