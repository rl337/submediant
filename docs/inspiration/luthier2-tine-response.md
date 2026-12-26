# Tine motion, pickup and feedback timing

## Frozen protocol

Use external numerical observations where no equivalent isolated stage exists at
[c5b915d](https://github.com/rl337/submediant/tree/c5b915d0dbf86f029cd52c6ef3107be2ff6bcb71).
No playback defaults change. Hold geometry, stroke, sample clock and readout fixed
within each comparison. Two identical captures must hash alike.

* XK08. A one-way tonebar should leave both intrinsic axes unchanged yet
  alter the apparent beat depth and decay seen by a pickup. Exercise isolated
  [Pajupilli rotations and bar drive](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/tinepiano.cc#L715)
  at 220 and 440 Hz, second axis +2 Hz, bar −3 Hz, 24 kHz for two seconds.
  Project vertical + sideways + bar before any flux curve. Measure peak-to-trough
  50 ms RMS dB in the first half second and first vs last half-second RMS
  loss in dB. Disconnect drive as baseline. Require axis residual below 1e-9,
  both changes above 0.02 dB per case, and all four readings per case within
  1e-6 dB of the host.
* P36a. Given calibrated sinusoidal displacement, nonlinear flux geometry
  should predict held harmonics where a velocity pickup fails. Borrow the
  [global gain separation](luthier2-sources.md#jstolberg-rhodes) and use
  Pajupilli's isolated pickup on synthetic cycles with two geometries.
  Train on displacements 0.8 and 0.3 mm, reserve 0.5 mm. Fit log magnitudes
  H1–5 with a common gain. Require worst held error below 0.1 dB,
  linear control above 10 dB and geometry within 2 percent.
* P36b. A free key trim can conceal the wrong strike law. With calibrated
  pickup geometry and two unknown sensitivities, set each trim using only
  strength 0.6. Compare fundamental at 0.25 and 1 against a linear strike
  control, using the [hammer stage idea](luthier2-sources.md#jstolberg-rhodes).
  Both laws must fit the anchor within 1e-6 dB. Each held linear error must
  exceed 0.5 dB and each calibrated power-law error must stay below 0.05 dB.
* P37a. In a reduced [Tines-style feedback path](luthier2-sources.md#tines)
  adjacent taps have nonlinear phase and attenuation. Solving phase with
  the feedback pole included should improve on plain period tuning. At
  24 and 44.1 kHz, sweep periods 10 plus 0, 0.25, 0.5 and 0.75 samples,
  with and without a 0.55 pole. Independently project a settled tone after
  one pass. Require full-loop phase closure within 0.001 cent equivalent,
  uncompensated filtered error above 50 cents per case, and predictions
  within 1e-7 sample and 1e-7 dB of both measured stage responses.
  Report fractional loss separately from filter loss. This tests phase
  closure at the target frequency, excluding transient pole settling and
  any inference about a physical tine.
