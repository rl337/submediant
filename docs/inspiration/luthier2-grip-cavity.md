# Moving grips and resonant openings

## Protocol before implementation

These are independent absolute agreement studies, all cases required.
No fit, registration shift or playback change. Use binary64 for the
reduced models. Equations specify ideal targets with no measurement
noise. Numerical tolerances allow roundoff. The direct firmware body
test allows additional error for float32 and approximate math.

* **XK25** A moving cowbell grip changes the energy split even at
  matched total energy. Launch three modal energies 1, .7, .4 mJ.
  Over 40 and 80 ms sweep signed participation from (1, .2, -.3)
  to (.1, .4, .9) linearly at peak amplitude loss 30/s. Compare
  the intermediate and final energy vectors to independent quadrature
  within 1e-10 mJ. An equal fade must miss by over 5 percentage
  points of energy share at both times. Keep zero grip invariant.
* **XK26** A wooden block roof and a neck plug give two moving
  resonances straddling the vented roof. Use masses .005 and .00007 kg,
  effective areas .003 and .0002 m², a 520 Hz bare roof, 141120 Pa
  bulk modulus and 200, 350 and 500 cm³. Match the independent
  quadratic roots and pressure-release roof within 1e-7 Hz.
  Require each branch to fall by over 1 Hz per volume step and clear
  the bare frequency by over 1 Hz, with zero pressure coupling
  removing the extra resonance.
* **P48a** Box aperture changes the air center and independently
  muffles the direct path. At 0, 50 and 100% hand cover require
  agreement with ideal 210 Hz square-root area tuning within 1e-7 Hz
  and prewarped analog low-pass magnitude at 5 kHz within 1e-6 dB,
  with over 100 Hz and 30 dB endpoint drops. Require a solid board to
  have no air branch and unchanged output.
* **IR48** A native box body should reproduce FM1 Fimba's left body
  output under the same analytical tine drive, even at reserved 73%
  cover. Compare 0, 50, 100 and 73% against direct host measurements.
  For each of four consecutive 512-frame windows retain RMS and
  complex mean projections at 196, 1210 and 4120 Hz. Require relative
  vector error under 0.1% per window, two identical fresh host runs
  per cover and over 10% discrepancy using open cover on the reserve.
  No other engine stages are claimed.
