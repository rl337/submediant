# Cymbal contact, pressure and impact clocks

## Frozen gates on 2d637c9

Use all cases and finite signals. Each comparison concerns an isolated
mechanism. None calibrates an instrument or alters playback.

* **XK21**. A moving grip should change individual modal decay even
  when a common release matches total final energy. For normalized radii
  0.18, 0.55 and 0.9 (bell, bow, edge), average radial shapes cos(nπr)
  for n = 1–4 over uniform strike half-widths 0.01, 0.04, 0.08 and 0.06
  (tip, shoulder, brush and mallet proxies). Apply natural amplitude
  losses 2, 3, 4 and 5/s plus 40/s times local squared shape under a
  grip moving from 0.2 to 0.85 in 80 ms. Require signed launch and final
  amplitudes within 1e-6 of independent quadrature, extra losses spanning
  over 1/s and relative final modal error above 1% for each common
  release at energy mismatch below 1e-10 relative. No residual noise.
* **XK22**. Prescribe 1 mm clearance to 0.3 mm compression and back
  at 0.13 m/s. Use 0.45 mm tilt height with optional 0.22 mm wobble at
  40 Hz. At each angle use positive compression times 12 kN/m and
  optional signed squeeze force 4 Ns/m times closing speed divided by
  (1 + positive gap / 0.2 mm) squared. Average over the rim. At 48 kHz,
  1024 sectors must reproduce continuous contact fraction to 0.003
  absolute and release impulse (signed total over the opening half)
  to 0.1% relative against 16384 sectors. Removing wobble should change
  peak arc discrepancy by over 0.05 of circumference. Removing air must
  preserve the prescribed arc and alter release impulse by over 1%.
* **P05a**. At 48 kHz and 2, 8, 32 and 128 substeps compare unilateral
  motion to adaptive integration separately for a rim (50 g reduced
  mass, 2e8 N/m^1.5, 0.6 m/s), a conical stylus (0.6 mg, 17.8 µm
  radius, 3.5 GPa Hertz modulus, 0.05 m/s), and rate-sensitive felt
  (10 g, 1e9 N/m^2.5, 40 µs relaxation, 1 m/s). At the finest clock
  require impulse error below 1%, peak error below 2%, separation time
  error within two internal steps and no tensile load. Keep coarse misses.
* **IR46**. Excite the pinned Los Platos crash engine at 48 kHz,
  velocity 0.2, size 1, tone and decay 50. Apply pressure on samples
  [128,160), capture 256 samples. Predict signed modal and wash traces
  by applying separate pressure envelopes to a zero-pressure strike.
  Require relative L2 below 0.002 on each channel from 128 onward at
  0.2, 0.5, 0.9 and held 0.76. At the held pressure, using the modal
  envelope on wash must cost over 5%. This excludes the SDK, mixer,
  transient and pressure smoothing.

## Measurements and findings

[Protocol](https://github.com/rl337/submediant/commit/6ff7a9ffcb916866f3e69098349fe81b53cfd549)
and [controls](https://github.com/rl337/submediant/commit/d7eec86d3378c481294c6d43cbe928f38ab3c7cf)
precede the native [CymbalMotionConfig](../../src/submediant/cymbal_motion.py).
The [actions](../../tests/acceptance/cymbals.py) verify fixture hashes.
[Replacement tests](../../tests/test_cymbal_motion.py) reject a fixed grip,
a dry rim, half stiffness and a common pressure envelope.

### XK21 verified · taloneth_moving_grip

[Pajupilli](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/cymbal.cc#L460)
motivated the strike distinctions and
[PMS](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/drums.rs#L686)
the separate modal channel. Each launch has unit integrated radial drive.
RadialGrip uses the analytic uniform-patch average and 3840 midpoint
samples of the traveling grip. The independent control integrates
the footprint and each damping rate by adaptive quadrature. Across 12
strikes the worst signed amplitude miss was below 1.16e-8. Extra rates
spanned 10.503/s. Applying a common gain to natural decay matched final
squared amplitude sum within 3.34e-16 relative but missed the signed
modal vector by at least 20.48%. Width is a proxy only. This is an
envelope study without shell eigenmodes, bristle impulses or wash.

### XK22 verified · taloneth_seat_arc

[Pajupilli's hi-hat](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/hihat.h#L1-L20)
suggests tilt, wobble and air. AnnularContact samples angular midpoints.
Compare the contacting fraction with the circular arc given by the
arccosine of clipped center gap divided by tilt height. For air, use
the same center speed across the rim. Positive signed impulse opposes
closure. Squeeze opposes the imposed motion in both directions. The
average includes all sectors throughout the 10 ms opening stroke.

| Motion | Reference opening impulse (mN s) | Native (mN s) |
|---|---:|---:|
| Wobble and squeeze | 7.02564 | 7.02564 |
| No squeeze | 8.73545 | 8.73545 |
| No wobble | 6.78626 | 6.78626 |

Maximum arc error was 0.000976 of circumference or less. Worst relative
impulse error was below 5.36e-8. Removing wobble changed the arc by up
to 0.25195. Removing squeeze left the arc unchanged and raised impulse
by 24.34%. Prescribed trajectories isolate the reaction. This test
cannot predict the pedal motion, autonomous rocking or fluid pressure.

### P05a verified · taloneth_impact_clock

[aike's DustyTable](https://github.com/aike/DustyTable/blob/95db756f1563b50ee120641cd7686458130ffbd2/Source/dsp/VinylEngine.cpp#L171-L182)
supplies the conical stylus parameters and finer integration idea.
NormalImpact advances the existing [FeltLaw](../../src/submediant/felt_contact.py)
with fourth-order Runge–Kutta. The two dry Hertz contacts have zero
rate term. Felt clips negative forces during unloading. The reference
uses independent DOP853 equations with first descending zero of depth
and 10001 peak samples. Native peaks include substage loads. Separation
uses the first step ending outside contact. The stylus stays below the
50 µm guard without preload. No arm, groove content or cantilever is used.

| Contact | Reference duration µs | Peak N | Relative peak errors at 2, 8, 32, 128 steps |
|---|---:|---:|---|
| Rim | 514.210 | 214.645 | 7.19e-4, 4.11e-5, 1.03e-6, 1.84e-7 |
| Stylus | 22.981 | 0.004803 | 0.11916, 0.02491, 0.00147, 9.76e-5 |
| Felt | 2341.671 | 19.174 | 7.38e-5, 4.96e-6, 1.62e-7, 4.04e-8 |

The finest impulse errors were 1.17e-10, 2.32e-7 and 3.06e-11 relative
respectively. Separation errors were 0.693, 0.803 and 0.772 internal
steps. No load was tensile. Stylus peak misses at two and eight steps
explain why a clock suitable for felt is a poor default for the stylus.

### IR46 verified · taloneth_crash_pressure

[Andrew's Los Platos](https://github.com/kuttor/Disting-NT-Plugin--Los-Platos/blob/ecfc416508ec478efdd74ac7b076dc89cbc3b2e4/losPlatos.cpp#L621-L654)
supplies the direct reference. The standalone C++ host uses the original
CymbalEngine through the crash trigger, pressure and processing calls,
with seed 42 and two pre-mix observation taps. Zero and light pressure
were identical. PressureDecay multiplies separate per-tick gains for
ringing and wash. Neither earlier audio nor hidden filter state is fit.
The worst relative L2 errors over samples 128–255 were 4.29e-6 or less
for modes and 2.38e-6 or less for wash. Using modal gains for both
missed the held wash by 22.68%. This tests damping of an existing
strike, excluding wash cutoff, modal generation and the Disting SDK.

## Reproduction and rights

Use `PYTHONPATH=src:tests python -m acceptance run` and any story ID above
at the [integrated revision](../requirements/stories/luthier2-experiments.md).
For regeneration, check out the [archived programs](https://github.com/rl337/submediant/tree/d7eec86d3378c481294c6d43cbe928f38ab3c7cf/scripts/cymbals)
separately. From that root run `python scripts/cymbals/controls.py` with
NumPy and SciPy and `python scripts/cymbals/capture.py /path/to/losPlatos.cpp`
with g++ and the pinned file. The original source stays local. The
fixture contains little-endian float32 measurements, ordered by pressure
0, 0.2, 0.5, 0.9, 0.76, then time, then modal and wash. The geometry
target uses little-endian float64. Compare across systems by tolerances.

| Pinned input above | Role and terms | SHA-256 |
|---|---|---|
| cymbal.cc | Idea, Apache 2.0 | adb7463d85d03c246001e367973b297858ddee8e8fbbc4523f3092ac0306c5d0 |
| hihat.h | Idea, Apache 2.0 | 12ea4c60c7d05ecda2e7663d89f66db367012aaeb5dd42827a40f0cfab395d84 |
| drums.rs | Idea, MIT or Apache 2.0 | f15dbb0e6340ec97f01618b916efee28529b7c64425885e29a0d49c663068996 |
| VinylEngine.cpp | Mechanical facts, MIT DSP | 27753a2f0e4aa90fe6068a9b89601e240cc832a3895b6d8ef2c8e04f3369e363 |
| losPlatos.cpp | Direct host, [MIT](https://github.com/kuttor/Disting-NT-Plugin--Los-Platos/blob/ecfc416508ec478efdd74ac7b076dc89cbc3b2e4/LICENSE) | 4cb26f4747e4da59fde5694f0459630915a2d89ce3f05073a5966064833407fa |
