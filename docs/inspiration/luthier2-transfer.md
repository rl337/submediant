# STR03 — signed transfer between guitar partials

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Verified for a three-coordinate mechanical study.** Increasing the damping of the receiving string changed the driving string’s complex mobility by 18.84% of its original peak. Flipping the receiver’s attachment sign reversed the cross response and preserved both local responses. The [native guitar](../../src/submediant/guitar_candidate.py) and [existing overlay](../../src/submediant/luthier_strings.py) retain their previous behavior. This study does not replace either playback path.

## Frozen comparison

[Strings trial 3](luthier2-review-strings.md#ranked-experiments) asks whether one bridge can explain both loading and transmission. [Pajupilli’s directional return](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/guitar.cc#L1407-L1446) and [PMS bridge scattering](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/bowed_string.rs#L650-L681) motivated this independent Submediant implementation.

The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_transfer_study.py) froze the third partial of open string 2 and first partial of open string 6 from G01. Use the 330 Hz, 90 g, Q 14 body mode from G02 with signed ordinates −0.4 and +0.7. Drive each modal coordinate in turn and observe both velocities from 320 through 340 Hz at 0.25 Hz intervals. These are idealized modal ports in m/s/N. We use the compiled frequencies as natural frequencies for both mechanical comparators and interpret amplitude decay rate as half the mass-normalized viscous coefficient.

* The G02 comparator uses the [compiler’s loaded rates](../../src/submediant/guitar_scale.py#L95) in two independent oscillators. Its off-diagonal mobility is zero.
* The separate overlay leaves these dry coordinates unchanged. A diagnostic drove its actual six-string network at string 2 with velocity control 0.4 and a silent receiver. The gated string 6 response peaked at 1.3241e-10 in native output units for either sign. The overlay has its own board, fundamental coordinates, impulse scale and release gate. Its output cannot be added to the dry mobility as if it were a calibrated force response.
* For each partial, modal mass is half the speaking mass. The attachment coefficient is signed saddle participation times end shear per displacement, `(T + EI k²) k`. The independent reference eliminates both string displacements analytically. With free string receptances D, coupling vector g and body dynamic stiffness Z, the loaded body denominator is `Z − gᵀDg`. Feed the body displacement back to each string and differentiate to obtain velocity.

Only after freezing the baseline did the [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_transfer_trial.py) assemble a full symmetric stiffness matrix with off-diagonal entries −g. It uses intrinsic string loss alone to avoid counting board dissipation twice. [MechanicalSystem](../../src/submediant/luthier_bridge.py) checks positive stiffness and solves the coupled equations. The separate decay test applies 1 N at port one for a single 24 kHz frame and tracks total energy over 1,200 subsequent unforced frames.

## Decision and results

Normalize each path’s maximum complex error by its own reference peak, using the global peak for zero paths. Require all below 1% and lower worst error than G02 in each connected case. Limit reciprocity and sign-reversal errors to 1e-6 relative, maximum stepwise energy increase to 1e-12 of starting energy and final energy to at most its initial value. Require at least 1e-4 relative driving-point change when muted. In the weak isolated case require agreement with G02 added damping within 1%.

| Case | G02 driver error | G02 cross error | Coupled worst error |
|---|---:|---:|---:|
| Original | 0.20208 | 1 | 2.66e-14 |
| Reverse receiver sign | 0.20208 | 1 | 2.66e-14 |
| Add 75/s receiver damping | 0.01938 | 1 | 1.40e-14 |
| Driver participation ×0.01, receiver detached | 1.50e-6 | 0 | 2.43e-14 |

Worst reciprocity error was 1.92e-16 or less. Reversal error and maximum energy increase were zero. In the normal case energy dropped from 6.154e-7 to 4.185e-7 J. The weak case gave 0.000163874/s added damping for both methods, measured from the real input impedance at the unloaded string frequency. That checks local resistance rather than a fitted decay pole. An [unsigned control](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/tests/test_luthier_transfer.py) failed the reversal test. The numerical agreement covers one polarization and one retained partial per string. Real saddle mobility, broadband transfer and radiation remain uncalibrated.

## Reproduce

Use fresh paths for both files.

```sh
python scripts/instrument_study.py luthier transfer-study --output build/luthier2/STR03/before.json
python scripts/instrument_study.py luthier transfer-study --baseline build/luthier2/STR03/before.json --output build/luthier2/STR03/after.json
```

| Report | SHA-256 |
|---|---|
| Frozen baseline | `4daee386805191ebc70c9f21129f4b224866171bd5cc395b8658e59dc1f35015` |
| Paired result | `a507ab4f25f7a65854d0a182fb9f6703ee5f1c0d5fcb90977455bce658d43b25` |
