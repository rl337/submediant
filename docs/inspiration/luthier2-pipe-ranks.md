# Wind attacks, chimney tuning and tonewheel routing

## Frozen studies

Start at `66cdc32`. Keep four verdicts separate, require every stated bound
and retain any misses. These are synthetic stimuli and no settings are fitted
to the holdouts. See the [wind review](luthier2-review-air.md#free-reeds-pipe-ranks-and-organ-wind)
for the pinned PMS edge noise and Pajupilli flue, reed and chest mechanisms.

* **XA11** Compare a fixed additive chiff anchored on a 40 ms linear
  pressure rise with turbulence between two pressure thresholds. Use 15
  and 85 ms as held ramps. Pressure follows the feed with 3 ms flue or
  6 ms reed lag. Noise starts at 10% or 20% of nominal pressure. Pitch
  starts flat by 12% or 20% and settles linearly with pressure. Measure
  the first nonzero noise sample relative to entry within 1% of target
  frequency. Against the exact exponential convolution require each
  pressure-driven lead within two frames at 24 kHz, fixed noise error
  above 2 ms on both holdouts for each pipe and agreement at calibration.
* **XA12** Launch from a pressure node into a uniform bore with a 65 mm
  chimney at the far end, speed 344 m/s. At area fractions 0, .02,
  .08 and .2 retune the main length to a 172 Hz lowest mode.
  Require modes 1–3 within 1e-6 Hz of an independent pressure and
  flow determinant, zero opening within 1e-6 Hz of the odd series and
  both higher modes more than 5 Hz away at each positive opening.
* **P04d** Isolate controls in six separate synthetic probes inspired by
  [Pajupilli](luthier2-sources.md#pajupilli). Toggle a hole, moving lip
  volume, upstream tract length, tongue clearance, chest sharing and
  singer cycle variation one at a time. Compare pressure or flow, load
  or period against independent circuit or kinematic controls. Require
  every normalized change above 1%, unrelated changes below 1e-9
  and relative reference error below 1e-6. No common instrument implied.
* **IR26** Use the [setBfree](luthier2-sources.md#setbfree) upper manual.
  Compare 16-foot key 12, setting 8, with held key 0, setting 5,
  and crossed controls. Require exact terminal and gain, peak error
  below 1% and relative RMS ratios at each key within .01 of 5/8.
  Compare only the interval from one to two seconds of a single key. Wheel
  tuning uses equal temperament from 32.70319566 Hz at terminal 1.
  Suppressing low foldback must miss the pitch by over 40%. No
  assertion of absolute gain, taper, percussion, leakage or attack.
