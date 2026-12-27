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

## Results

[Control revision](https://github.com/rl337/submediant/tree/2fd2eb6470c68c524f86e6b0628f2626c6a09a5c/scripts/ranks)
holds the original collectors. Replay all comparisons from the saved
observations with `PYTHONPATH=src:tests python -m unittest test_pipe_ranks`.
The reduced models have no empirical calibration or human timing uncertainty
estimate. These tests qualify specific observables for offline use.

* **XA11 verified.** The calibration gave identical first noise frames.
  At 15 and 85 ms the ideal noise starts were 3.595 and 11.434 ms
  for the flue, 7.190 and 22.867 ms for the reed. The fixed burst began
  at 6.676 or 13.352 ms before sampling. Minimum held lead errors for
  fixed timing were 3.09 and 6.14 ms respectively. Time-stepping
  pressure under a linear feed reduced the worst lead error to 0.779
  frames or less. These are logged pitch and separated noise channels.
* **XA12 verified.** The odd series started at 172, 516 and 860 Hz.
  At fixed fundamental, modes two and three fell to 489.34 and 811.77,
  430.49 and 702.95, then 375.69 and 594.55 Hz. Maximum error against
  independent roots was below 1.5e-10 Hz. During control construction
  a fixed bracket included two roots at .2 opening and integer sampling
  missed an exact zero. The frozen control scans half-integer endpoints
  and keeps the first three roots before any candidate comparison.
* **P04d verified.** Opening the hole reduced normalized input reactance
  from .901 to .426. Extending the tract from 13 to 16 cm raised it
  from .514 to .662. Lip displacement added .2 L/s to 1 L/s. Doubling
  clearance from 50 µm doubled slot area from 1.1 mm². Sharing the chest
  dropped pressure 9.502 Pa at 10 ms. Alternating ±150 µs around 5 ms
  raised period spread from zero to .03. Reference scales were unit
  normalized load, 1 L/s, 1.1 mm², 10 Pa and unit period variation.
  No unrelated row changed. Maximum scaled error was below 1.4e-10.
* **IR26 verified.** Both keys reached terminal 13, the measured peak
  was 65 Hz at 1 Hz resolution in all cases and gain was 1 or .625.
  Relative to each key at full drawbar, the native and reference RMS
  ratios differed by less than 1.64e-8. Without foldback the ideal
  peak missed by 49.7%. Native equal temperament does not reproduce
  the difference in full RMS (.02190 versus .01562) due to key-dependent
  rendering. The comparison is restricted to routing and relative gain.

## Direct engine reproduction

Use [setBfree tonegen](https://github.com/pantherb/setBfree/blob/39a2106444ed253912ccae10ee0e2ec1476f5863/src/tonegen.c#L623-L690)
under its GPL v2 or later terms. No upstream source or binary is included.
The GitHub tar.gz SHA-256 was
`16181e7c4fd8902be4d90b50a0612308d9c74fd5ec95956930f476af6d9bc1d3`.
With the archived host and collector in a private build directory, set
`s` to the extracted repository root and run on little-endian Linux.

```sh
gcc -O2 -ffunction-sections -fdata-sections -Wl,--gc-sections \
  -I$s/src -I$s/b_overdrive -I$s/b_whirl -I$s/b_reverb \
  wheel_host.c $s/src/vibrato.c -lm -o host
python capture.py
```

The host uses the live tone generator at 48 kHz with seed 11, no MIDI
callbacks, default variant and one manual bus. No effects or recordings
are used. Two fresh processes agreed byte-for-byte per setting. The
[fixture](../../tests/fixtures/ranks/upper_manual.json) records terminal,
gain, peak, RMS and SHA-256 of the float32 fragments for each run.
