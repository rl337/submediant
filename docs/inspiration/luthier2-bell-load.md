# WIND08 — Changing a bell load or a listener

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

## Frozen resolution follow-up

The [P62a initial trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_bell_load_trial.py) met the literal strict rule on Linux. The ideal pressure release and the real constant WIND01 load both have zero analytical reactance. Inverting their measured inlet impedances gave residuals around 1e−14 after normalization. Calling the 5.43e−15 decrease a physical improvement would be unsound. Preserve those observations and the original rule.

Before RE10, freeze the full paired WIND08 report as baseline. Leave every candidate, fixture, frequency and 0.01 limit intact. Predict that the recovered normalized terminal impedance matches the applied one within 1e−9 after scaling real part by (ka)² and imaginary part by ka. Keep the strict decrease for every nonzero baseline error above that floor. Require an error within the floor on the analytically zero reactance control. Test the latter independently by solving the tube at zero terminal pressure with a unit volume flow, which gives i tan(kL) at the inlet after impedance normalization. Require relative complex agreement within 1e−10. Inject a reactive offset to test detection. No fitting or additional samples.

## WIND08 frozen comparison

On base `494185c`, the [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_bell_load_study.py) freezes WIND01's fixed terminal resistance Zc/9 for every condition, with no distance or coloration control. [calcimp-R](luthier2-sources.md#calcimp-r) motivated the termination choices, [Gabriel’s Horn](luthier2-sources.md#gabriels-horn) the joint power test and [Breathz](luthier2-sources.md#breathz) the output-only resonance. All equations, observations and fixtures are local. No upstream code, recordings or measured bore data were used.

For a cylinder of length L = 430 mm and radius a = 8 mm, use c = 344 m/s and density ρ = 1.2 kg/m³. Normalize impedance in Pa s/m³ by Zc = ρc/(πa²). Use positive inward volume flow at the inlet, exp(+iωt) and k = ω/c. Excite a unit Pa forward wave at each positive frequency from 22.5 to 497.5 Hz in 5 Hz steps. Use 9600-point real inverse transforms at 24 kHz with zero elsewhere and no smoothing or window. This yields periodic band-limited pulse comparisons. Evaluate every bin. Stop after one implementation per protocol.

## P62a — Low-frequency limits

The [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_bell_load_trial.py) reuses AIR01's terminal pressure and flow transfer on a tube with no side holes. Recover the normalized load from the inlet reflection by removing the full round trip. Let x = ka. Compare real part divided by x² and imaginary part divided by x to the compact radiation limits. Require both maximum errors to fall relative to WIND01 and stay within 0.01, and no reflection magnitude above 1 + 1e−12.

| Boundary | Resistance coefficient | End correction in radii | Worst resistance error | Worst reactance error |
|---|---:|---:|---:|---:|
| Pressure release | 0 | 0 | 3.44e−12 | 1.03e−14 |
| Unflanged | 0.25 | 0.6133 | 0.000498 | 0.000406 |
| Baffled piston | 0.5 | 8/(3π) | 0.000441 | 0.001196 |

For an unflanged tube use reflection −exp(−x²/2 − 2i·0.6133x). Its compact resistance agrees with a full-space monopole. The [end correction](luthier2-review-air.md#flutes-recorders-stopped-pipes-and-vessels) is an assumption, so its recovery checks implementation only. For the infinitely baffled piston use 1−J₁(2x)/x+iH₁(2x)/x with Bessel and Struve functions. Compare its leading real term to a half-space monopole and its imaginary term to the piston inertance limit. These two radiation conditions are distinguishable in the fixture. Neither fits a measured bell.

**P62a passed the literal rule on Linux.** The release null can reverse its strict verdict on another host. The [RE10 refinement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_bell_resolution.py) verified the preserved null and physical changes independently. Direct transfer inversion had maximum scaled error 1.69e−14 or less. The ideal inlet matched within 2.23e−16 relative. A [reactive substitute](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/tests/test_luthier_bell_load.py) failed both protocols.

## WIND08 and P75a — Mechanics versus observation

**Verified.** Each boundary changed inlet impedance. Require every relative L2 return change above 0.001, using the first of each pair as denominator. The release-to-unflanged, release-to-baffled and unflanged-to-baffled changes were 5.28%, 7.29% and 2.02%. Only the baffled case is used for listener tests. Compute the compact half-space microphone pressure iρfQ exp(−ikr)/r from terminal volume flow Q in m³/s. Moving the microphone from 1 to 2 m gave the predicted half amplitude and additional 1/344 s delay within 4.75e−16 relative against a 1e−10 limit. Keep the microphone at 1 m and divide its spectrum by 1−u²+iu/4, where u = f/252.5 Hz in consistent units. The span of the gain change reached 21.42 dB against a required 6 dB. Both operations preserved the entire inlet response exactly. This separates observation from load in a prescribed linear probe, without simulating a reed or listener directivity.

## P58a — Matrix check and convergence

**Verified for two compact baffled apertures.** Separate centers by D = 50a. Scale each self resistance to unity. The diagonal is 1+i16/(3πka). The mutual half-space point-source term is i exp(−ikD)/(kD). Calculate its resistance by integrating cos(kDμ)/2 over direction cosine μ from −1 to 1, retaining the analytical reactive term. Across 257 equally spaced kD values from 1 to 4, worst complex errors against the point-source expression fell from 0.484 to 0.00631 to 3.83e−9 or less at 2, 4 and 8 Gauss nodes. With eight nodes, interpolation error fell from 0.0263 to 0.00788 to 0.00219 for 8, 16 and 32 frequency intervals. Both sequences had to decrease at each step, ending below 1e−7 and 0.005 respectively.

Require complex symmetry and nonnegative minimum eigenvalue of the Hermitian part to 1e−12. All 257 matrices passed. The frozen diagonal-only test accepted all three fixtures. The joint test accepted imaginary coupling 0.4i, rejected real coupling 1.2 on the negative-power antisymmetric mode and rejected asymmetric 0.4i versus 0.1i coupling. A resolved aperture mesh and convergence across higher bell modes remain open.

## Replay

Use new output paths in one environment. The paired report is also the frozen RE10 input.

```sh
python scripts/instrument_study.py luthier bell-load-study --output build/luthier2/WIND08/before.json
python scripts/instrument_study.py luthier bell-load-study --baseline build/luthier2/WIND08/before.json --output build/luthier2/WIND08/after.json
python scripts/instrument_study.py luthier bell-load-study --refine --baseline build/luthier2/WIND08/after.json --output build/luthier2/RE10/after.json
```

* Linux baseline `542e64052b8e87a729c517e46e91e298743b36f0d5d92e566efd1fcb2a081525`
* Paired and RE10 baseline `098f234a71c76ab28b54b3ec0a0eb207db0bcc555816a10c0013c745f58f9fac`
* RE10 paired `f0bc30ec915b5ff295b65ba3bd17e205833b48562cd4fd6990dfa8e3b7e571e5`
