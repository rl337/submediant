# Shaker and scraper contact timing

Batch 24 uses independent analytic simulations. [Pajupilli grains](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/shaker.h)
and [STK stochastic collisions](https://github.com/thestk/stk/blob/6aacd357d76250bb7da2b1ddf675651828784bbc/src/Shakers.cpp#L6)
motivate XK27. [Pajupilli scrapers](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/scrapers.h)
motivate XK28. These are original reduced mechanisms, with no upstream code,
recordings, claim of engine agreement or comparison of sound quality.

## XK27

After one sharp shake, a packet of independent grains should give longer
bursts and a different interval distribution than independent random
contacts at the very same count. In a 50 mm tube launch 24 point particles
rightward. For each PCG64 seed 410 through 417 draw independent positions
uniformly over 1–3 mm and then speeds over 0.99–1.01 m/s. Use wall restitution
0.95 and observe through 0.51 s. No air, rotation or mutual contact.
Reference contact n+1 at (width − start + width times the geometric sum
of inverse restitution powers 1 through n) divided by launch speed.
Continue the same random stream for the conditioned Poisson control,
sorting as many uniform times over that window as reference contacts.

Require every seed to match the ordered reference in count and to 1 ns.
Compare consecutive gaps with the two-sample maximum absolute empirical
CDF difference. Require distance above 0.2 and mean impacts per burst above
twice the stochastic mean. Gaps over 2 ms split bursts. The distance is
descriptive because these observations are dependent.

## XK28

At constant travel speed, doubling speed should double the ridge rate
without transposing the shell. Spring releases and rebounding pins should
have separately identifiable times. Run 0.2 and 0.4 m/s for 0.201 s.
First ridge at 2 mm then every 2 mm. Reset a 100 N/m tangential spring
whenever it reaches 0.31 N. Launch a vertical pin at 0.012 m/s per ridge
under 10 m/s², halving velocity magnitude after each impact until below
0.002 m/s. Compare with exact distance multiples of 2 and 3.1 mm and
pin offsets of 2.4, 3.6 and 4.2 ms after each tooth, clipped at the end.
Each stream must match counts and times within 1 ns, and at least half
of each secondary stream must miss the ridge clock by over 0.1 ms.
Require ridge rates within 0.001 Hz of 100 and 200 Hz. Measure a 713 Hz
mode with loss 8/s from its free tail at 48 kHz after nearest-frame
unit impulses, both ridges alone and all contacts. Recover the undamped
frequency from the fitted second-order recurrence within 0.01 Hz.
Time tolerances allow floating point arithmetic. The tail comparison is
independent of excitation rounding. Verify only when all gates pass.

## Frozen reference

At base `0a53a02` the analytic trains through the interval and tail
measurements above gave the following. Each seed has 192 collisions in
eight bursts of 24. Store the control as integer burst count and maximum
CDF count difference out of 191 gaps.

| seed | random bursts | gap count difference |
|---|---:|---:|
| 410 | 88 | 129 |
| 411 | 89 | 126 |
| 412 | 87 | 138 |
| 413 | 90 | 129 |
| 414 | 93 | 130 |
| 415 | 86 | 135 |
| 416 | 87 | 138 |
| 417 | 93 | 140 |

Slow and fast ridge, slip, pin counts were (20, 12, 57) and (40, 25, 117).
All four analytic trains drove the existing GestureResponse with absolute
tail error below 1e-9 Hz. The final 2000 frames of 12000 exclude forcing.

## Results

Frozen protocol and measurement revision `8594263`. Run
`python -m unittest test_grain_motion` with `PYTHONPATH=src:tests`
to replay the two acceptance stages and their negative controls.

* **XK27 verified.** Every row matched both frozen counts exactly.
  Maximum wall arrival error was 5.0e-16 s. The smallest distribution
  distance was 0.65968 and the smallest burst length ratio was 10.75.
  A narrow launch packet preserves travel history here. This does not
  exclude a stochastic model with a changing rate or correlated taps.
* **XK28 verified.** Both speeds reproduced all three counts exactly.
  Timing error stayed below 6e-17 s and ridge rate error below 3e-14 Hz.
  At least 96% of each secondary train missed the ridge clock. Fitted
  tail error stayed below 7e-11 Hz across all four renders. This isolates
  contact timing on a fixed linear resonator. It leaves impact strength,
  friction during sliding and feedback from the resonator uncalibrated.
