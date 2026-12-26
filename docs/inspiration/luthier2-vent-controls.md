# Isolated piston, register and grid controls

Before trials at 88c1144. All drives are original and isolated. Compare with
independent controls before considering any instrument integration. Two clean
processes must agree sample for sample at 48 kHz. Keep traces private.

* IR54. Against [Chimera Brass](https://github.com/Alchemist-Aloha/Chimera-Brass/tree/bae38435424bce955c88c377db1a4185c93597cd)
  PistonBore alone (MIT code, no assets), test whether keeping a sealed loop alive
  predicts both outgoing waves after piston 3 returns. Release at frame 0,
  half-sine at 375–424, peak 1 and −0.3 Pa on opposing ports, re-engage at
  864 and independently 981 (holdout). Compare per-port signed sums, square
  sums and absolute peaks from 0–863 and 864–2047 within 1e-8 absolute.
  Clearing at seal must lose a return above 1e-6 Pa.
* IR65. Against [Trombolese](https://github.com/KallumS/Trombolese/tree/f57b50fae1978e51c3e68b4cbf617171c89c1fdd)
  (GPLv3, external process only), test whether a lumped delay cylinder with
  outward lip at 85 Hz follows the dominant register across shut, half and
  fully open vent at 1800 and 4800 Pa, then held 3300 Pa. Use the last
  8192 of 16384 frames, remove mean, Hann, 65536 point FFT, strongest
  bin from 20–300 Hz. Require within 100 cents on every probe and a
  register change across 60 Hz in the host pressure sweep at fixed vent.
  No transition means no evidence of transition pressure prediction.
* P65a. Same 2.8 m cylindrical pipe of radius 6.95 mm without cup, vent
  radius 4 mm, height 6 mm at one third length. Compare with plain pipe.
  Track a local maximum in 75–105 Hz from shut through 1, 2, 4, 8,
  12.5, 25, 50, 75 and 100 percent area on a 0.05 Hz grid. Require
  reciprocal shunt (unit determinant within 1e-12), shut peaks within
  10 cents, upper drift below 60 cents throughout and upper peak loss
  below 3 dB. At full opening require >6 dB reduction of the maximum in
  20–50 Hz, and native upper track within 10 cents of external.
* P12a. [cppBrass](https://github.com/SilvinWillemsen/cppBrass/tree/40be9586d73fa2655d402f982980bbaf09830c6b)
  motivates the question only. No license assumed, no execution or code use.
  Move a probe one cell across a manufactured unit 440 Hz pressure wave
  with staggered particle velocity. Require linear remap pressure and
  impedance-scaled velocity errors below .001, nearest-cell jump above
  .01 and recovery of a superposed 0.2 Pa lip impulse within 1e-12.

## Before the native trial

The 85 Hz host never changed registers. An exploratory sweep of lip frequency,
pressure and vent (archived probe.py) found a spectral crossover at 40 Hz,
one eighth opening, between 4800 and 7000 Pa. Reserve fresh 5000, 5500,
6000 and 6500 Pa as an additional blind panel. Require agreement across
60 Hz on all four and a first crossing in the same 500 Pa bracket.
This is an output spectral test, with no assumption of stable oscillation.
The host impedance sweep also showed a second peak entering the upper
window. Record the strongest-bin alternative separately. For identity,
select the local peak nearest the previous frequency starting at 90 Hz.
