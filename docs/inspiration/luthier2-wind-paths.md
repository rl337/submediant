# Chanter, bellows and acoustic return

## Frozen comparisons

Base [66cdc32](https://github.com/rl337/submediant/tree/66cdc32). The
[chanter and reed examples](luthier2-review-air.md#clarinet-saxophone-oboe-bassoon-and-bagpipes)
from PMS and the [free-reed references](luthier2-clearance.md) from PMS
and Pajupilli motivate these reduced synthetic tests. Use SI units,
binary64 and all cases. The measurements concern internal signals.

* **XA06** At steady bag pressure, a finger cut should approach continuous
  playing as its duration goes to zero. A full restart should take longer
  to recover and lose the incoming phase. Normalize the sustained amplitude
  to one. A 440 Hz mode switches to 550 Hz with zero drive for 0, .5, 2
  or 4 ms, then resumes. Assume an 8 ms amplitude time constant at 24 and
  48 kHz. Compare two incoming phases (.4 and 1.2 rad) to integrated cycles
  and exponential relaxation. Require absolute complex error below 1e-9,
  residual phase error below 1e-8 rad and recovery within one frame of
  the continuous time to 95% amplitude. Require exact zero-cut continuity
  within 1e-9, residual angle magnitude increasing with duration and at least
  5 ms advantage over a zero-state retrigger after every cut.
* **XA10** The polarity of a regulated bellows ramp should change first
  positive growth and beat rate even before shared pressure sag. Reverse
  through zero in both directions in 10 Pa steps from 1400 Pa, using the
  [AIR06](luthier2-clearance.md) 50 µm pair and then a second rank detuned
  +3 Hz blow and +5 Hz draw. Use full passive participation. Require
  identical start bins to independent polynomial roots, at least one step
  directional contrast on each rank, and beat errors below 1e-5 Hz at
  1400 Pa. The two beat rates must differ by over .5 Hz. Finally add
  300 mL/s for 120 ms at steady full pressure using the [AIR05](luthier2-supply.md)
  bellows. Require sag above 100 Pa, beat change above .001 Hz on both
  directions and agreement with adaptive pressure and polynomial poles
  within 1e-5 Hz. Single rank has no beating. This is a quasistatic
  instability indicator, not a prediction of audible start time.
* **P03e** With a finite expression pulse, only modulation inside a
  returning wave path should leave a changed tail. Use linearized jet
  transit, reed reflection, parallel valve return, drone loop and parallel
  oral/nasal paths. Freeze signed pressure gains and delays in the test.
  Compare with the closed-loop impulse response convolved with drive.
  Require every internal and radiated trace within 1e-10 normalized units,
  post-pulse output-only error below 1e-10 and tail contrast over .001
  in each case. Disconnect all returns to require equivalence within 1e-10.
  These tests isolate routing. They do not validate family-specific source laws.

## Before implementation

At both rates the analytical retrigger took 23.966 ms to recover, versus
0 to 16.504 ms with retained motion. A reset assigns phase zero at reopening.
AIR06 characteristic roots gave 80 Pa blow and 90 Pa draw for both ranks.
The ideal regulator's beat rates were 2.668426 and 4.319505 Hz. Shared
reference rates were 2.637166 and 4.261825 Hz. For a 320 Hz cosine at
24 kHz with 0.7 expression on samples [80,160), the output-only comparator
had no tail change. The five reference contrasts were .271742, .161486,
.205359, .171104 and .114224. These comparisons extend the earlier
stationary reed and supply solvers. No recorded performances are used.

## Results

[Controls](https://github.com/rl337/submediant/tree/1be4186/tests/acceptance/airpaths.py)
precede the [injected paths](../../src/submediant/wind_paths.py). Run
`PYTHONPATH=src:tests python -m unittest test_wind_paths` to check the
three stories and the reset, rectified and leaky substitutes.

* **XA06 verified** · `taloneth_chanter_cut`. Recovery stayed within
  .977 frame, motion error below 4.3e-14 and phase error below 2.3e-15
  radians. The smallest angle increment was .34557 rad. A cut saved
  at least 7.458 ms over restarting. This assumes the ringing phase
  survives a fingering change, with pitch assigned directly.
* **XA10 verified** · `taloneth_bellows_turn`. Both starts matched the
  controls on the 10 Pa grid. Engaging the second rank at regulated
  pressure left first-rank tuning unchanged. Beat rates matched within
  1.2e-12 Hz. Sag of 187.265 Pa reduced the rates by .03126 and .05768 Hz
  under shared demand. No nonlinear synchronization is inferred.
* **P03e verified** · `taloneth_pressure_expression`. Maximum error was
  below 4.5e-16, including the unchanged output-only tail. Every drive
  intervention changed the tail by at least .11422. Disconnecting the
  returns eliminated the difference. Keep expression and drive separate
  when estimating feedback from an output recording.
