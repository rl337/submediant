# XS06, XS07 and XS10 — Can pickup cancellation mimic a loss of energy?

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

## Frozen comparison on `134cd57`

Agreement with independent synthetic targets only. On G01 course 2, prescribe two transverse fundamental components at 110 and 112 Hz. Launch 100 µJ kinetic energy at 0°, 45° or 90°. Compare amplitude decay constants 0 and 1/s over half a second at 24 kHz. Freeze the matrix exponential solution at seven instants for each axis before implementing a closed-form solver. Use the same modal mass for both axes. Assume fixed endpoints. No body feedback, pickup nonlinearity or postfilter. Stop after one candidate.

* XS06. Read two diagonal velocity pickups at 1/8 and 3/8 length, widths 1/16 and 1/8. Compare with spatial quadrature at the seven instants. A 0.01 m/s peak rigid translation at 17 Hz added to string and pickups must cancel. Move the microphone proxy from 1 to 2 m with propagation speed 343 m/s rounded to whole frames. Require exact dry identity and the expected delay and halving of the moving signal. Keep an absolute-motion pickup as a negative control.
* XS07. Predict both axes and stored energy independently. At 45° with no damping, require both axes individually active at 250 ms, a pickup null there and complete revival at 500 ms. Require constant lossless energy throughout and monotonic energy decrease with damping down to exp(−1) of launch at 500 ms for all angles.
* XS10. Use the fourth mode of two ideal strings tuned to A4 and E1 as ukulele and bass controls. Test point displacement, endpoint force and aperture velocity separately at phases 0, π/4 and π/2. Place a narrow aperture on a spatial node, a narrow one at an antinode and a wide one averaging a whole wavelength off the node. Require signed agreement with independent aperture integration and endpoint slope estimates.

Tolerance for all channels is 1e−9 absolute after normalizing by launch speed, speed divided by angular frequency, launch energy or the corresponding fourth-mode peak. Require active axes above half launch speed at the beat null. Each task passes only if all its cases meet its gates.

## Sources and measurement

The [Pajupilli moving pickup](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/guitar.cc#L1407-L1466) motivates common translation. The [PMS transverse states](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/bowed_string.rs#L650-L700) and [bass observations](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/bass.rs#L1-L20) motivate separate energy and pickup measurements. Concept credit only. No external code, recordings or numerical targets were imported. The local [G01 course](../../src/submediant/guitar_scale.py) provides the mass and the [ukulele endpoint convention](../../src/submediant/ukulele_dsp.py) motivates a normalized force.

The [reference](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_polarization_study.py) propagates each axis with a matrix exponential. For damped angular frequency ω, decay γ and modal coordinate q, use acceleration −(ω² + γ²)q − 2γv. The [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_polarization_trial.py) evaluates q as initial velocity times exp(−γt) sin(ωt)/ω, then differentiates. Sum the kinetic and potential energies with modal mass μL/2 and stiffness mass × (ω² + γ²). Compare at frames 0, 37, 333, 3000, 6000, 9001 and 12000. Check energy balance on every frame.

Pickup velocity is the mean over a rectangular aperture projected onto the unit diagonal, minus mount velocity along that direction. Compare a sine times a sinc with adaptive spatial quadrature. The auxiliary microphone reads delayed diagonal velocity scaled by inverse distance. Its fixed delay precision is half a frame per distance. It tests isolation and timing. No pressure, room response or distributed radiation is inferred.

## Results

| Task | Worst normalized discrepancy | Verdict |
|---|---:|---|
| XS06 | 2.73e−12 | Verified |
| XS07 | 8.42e−12 upper bound | Verified |
| XS10 | 2.64e−11 upper bound | Verified |

**XS06.** In all six launches, moving the microphone added 70 frames and halved its amplitude. The dry pickup pair remained identical at every frame. Rigid translation changed relative readings by at most 1.48e−16 of launch speed.

**XS07.** For lossless 45° excitation, pickup velocities started at 0.14393 and 0.34580 m/s. Both fell below 4e−17 m/s in magnitude at 250 ms and returned to their initial values at 500 ms. At the null each axis still had 70.71% of launch speed with opposite signs. Energy stayed at 100 µJ within 5.56e−16 relative. Every damped launch ended at 36.79 µJ. Fitting damping from the pickup null would count cancellation as dissipation.

**XS10.** For normalized displacement amplitude A, report displacement divided by A, force divided by tension × A/L, and velocity divided by A in s⁻¹. At one quarter length, the point and narrow aperture see a node while the endpoint force coefficient reaches 4π. At three eighths length, the point reaches −1. The aperture of width 1/16 length sees strong velocity a quarter period later. Widening to half the length cancels it. These results held at 1760 and 164.81 Hz. The largest discrepancy came from the one-sided reference slope at 1e−6 length. These are controlled mode observations. Ukulele and bass playback, modal losses, bending, gap-dependent fields and bridge loading remain untested here.

[Injected controls](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/tests/test_luthier_polarization.py) using absolute velocity, suppressing displacement or discarding endpoint force each refuted exactly one task. Neither the analytical agreement nor the controls demonstrate an improvement in production playback.

## Replay

Use fresh output paths. The command reproduced both original reports byte for byte on Linux.

```sh
python scripts/instrument_study.py luthier polarization-study --output build/luthier2/XS06/before.json
python scripts/instrument_study.py luthier polarization-study --baseline build/luthier2/XS06/before.json --output build/luthier2/XS06/after.json
```

* Baseline SHA-256 `18d7d7d5e6e94ae5930ebe86449d5cb46cb88c59c1e5de3c833b75f43efa86dc`
* Paired SHA-256 `90fafb1d4a054a52d8c0d75e1b3bf173d1c1d56efbe29de708e964bd2f6c8ab1`
