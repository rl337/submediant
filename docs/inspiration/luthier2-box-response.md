# Struck resonators, modulation and pitch

## Frozen trials on a4ece8c

Each threshold applies to every specified case. Use a unit carrier and
complex amplitudes in its rotating frame. These reduced, linear controls
test isolated observations. They cannot validate a complete instrument.

* **XK14**. A changing aperture should affect the bar even if an output
  tremolo matches both first sidebands. Drive a bar on resonance with unit
  envelope per second. Let x and y be energy-normalized bar and tube
  amplitudes with y phase-rotated by a quarter cycle. Use
  x′ = 1 − 6x − g y and y′ = g x − 70y in seconds. Set g to
  10(1 + 0.6 cos(4πrt)) per second at shaft rates r = 2 and 5 Hz.
  Compare a 12-order harmonic balance solution against adaptive integration
  from rest, observing the fourth second at 512 Hz. Require relative
  waveform error below 1e-5 per channel. Fit real sinusoidal observation
  gain at twice shaft speed to match the carrier and both first sidebands
  within 1e-8 relative to carrier. Require bar RMS difference over 0.5%
  relative to the unmodulated bar and a second sideband over 1e-5 of
  carrier that gain alone misses.
* **XK15**. Detuning the box at fixed plate supports should raise plate
  mobility and slow the late radiated tail. Use the separately documented
  [Pajupilli C4 design estimates](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/research/celesta.md#L211-L224)
  of 6 cm² mouth, 20 mm neck and 0.64 L volume. Keep the mouth and neck
  unchanged at 0.50 and 0.80 L. At each volume test intrinsic plate losses
  0.2 and 0.8/s. Set f = 261.6256 Hz, plate modal mass 20 g, g = 0.006πf,
  tube loss 0.02 times box angular frequency, and sound speed 343 m/s.
  Add i times angular detuning to the tube pole. Measure plate velocity
  per newton at f and log amplitude loss per second of the radiating
  air mode from 0.5 to 1.5 s after unit plate launch. Compare to scalar
  impedance elimination and two exponential residues. Require relative
  errors below 1e-7, mobility increase over 25% and loss reduction over
  0.25/s for each detuning. These are design calculations. No measured
  cabinet dimensions are inferred.
* **XK16**. Does upper spacing recover imposed labels more closely than
  the lowest pole? Test only identifiability on controlled spectra at
  260, 390 and 520 Hz, with lowest ratios 0.21, 0.22 and 0.23. Use
  consecutive orders two through five shifted by (0.01, −0.02, 0.03,
  −0.01) times the label, reversing shifts in the middle case. Require
  spacing error under 15 cents and lowest-pole error over 2000 cents.
  Keep the investigation open for independently labeled tubes.
* **P47a**. At fixed sum of squared amplitudes, rotating the weights
  should change depth while keeping beat spacing. Center a pair at
  880 Hz with separation 2 or 4 Hz, angles π/4 and π/6, common decay
  0.5/s. Observe two seconds at 8 kHz. After removing common decay
  require minimum spacing within one frame of the reciprocal separation,
  minimum/maximum ratio within 1e-8 of the analytical value, equal
  weights below 1e-8, unequal weights above 0.25 and squared-weight
  error below 1e-12. A separate unsplit 1320 Hz control must remain
  unchanged within 1e-10.

## Independent controls before intervention

The fourth-second DOP853 envelope (relative tolerance 1e-11, absolute
1e-13) differs from static bar motion by 5.31763% and 2.52089% RMS at
2 and 5 turns/s. A sinusoidal gain fitted to the air observation misses
second sidebands at 0.00979242 and 0.00198748 relative to carrier.

| Volume L | Air Hz | Plate loss /s | Plate mobility m/s/N | Air loss /s |
|---:|---:|---:|---:|---:|
| 0.50 | 296.312 | 0.2 | 102.48255 | 0.218404 |
| 0.64 | 261.905 | 0.2 | 26.66206 | 0.958698 |
| 0.80 | 234.255 | 0.2 | 95.28601 | 0.223314 |
| 0.50 | 296.312 | 0.8 | 30.27829 | 0.818122 |
| 0.64 | 261.905 | 0.8 | 16.26186 | 1.573480 |
| 0.80 | 234.255 | 0.8 | 29.94369 | 0.822861 |

Mobility is normalized to the specified small force in a rotating
velocity model. The scalar impedance includes the factor 1/(2m).
The transient reference uses the difference of two exponential residues.

Imposed lowest poles miss by 2701.85, 2621.31 and 2544.35 cents.
For a doublet the aligned peak is the sum of the positive weights and
the opposing minimum is their absolute difference. Their ratios are
zero and 0.26794919. The target spacings are 0.5 and 0.25 seconds.
