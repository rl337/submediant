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
