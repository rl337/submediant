# Separating head motion, tuning and spatial resolution

## Frozen comparisons on 2d637c9

All observations are isolated numerical controls. Require every bound on
every designated case. Use no fitted envelopes or recordings.

* **XK18**. Can uneven lug tension split a directional pair independently
  of axisymmetric cavity splitting and can stretching explain a pitch fall
  at fixed air load? Use two equal 10 g heads with dry 150 Hz piston
  coordinates joined by 0 or 800 N/m and a 240 Hz directional pair
  with ±0 or 3% stiffness contrast rotated by 0.37 radians. Add 0 or
  2 g per coordinate. Require poles within 1e-8 Hz of the closed forms,
  only the targeted split to change with each switch, directional
  separation above 5 Hz and cavity separation above 10 Hz when enabled.
  For the in-phase mode compare 0.2 and 8 mJ launches at each mass,
  with and without 1e9 N/m³ stiffening and 8/s amplitude loss.
  Compare periods 1–3 and 16–18 between upward zeros. Require strong
  nonlinear fall above 5 cents and five times the weak fall, linear
  fall below 0.02 cent absolute and all pitches within 0.1 cent of
  adaptive integration. Repeat at 48 and 96 kHz.
* **XK24**. Preserve ringing phase through a pitch sweep from 100 to
  157 Hz over 0.137 s then down to 119 Hz over 0.091 s. At 24 kHz
  compare the first three pitched modes with ideal circular ratios
  and with prescribed kettle ratios 1, 1.50, 1.98. Include a second
  trajectory for a kettle thump at 65 Hz plus 0.46 times head pitch.
  Require complex samples within 1e-9 absolute of integrated phase,
  including a split 17 samples before the turn. Reset at the turn
  must cost over 0.1 peak and changing ratios must alter upper modes
  by over 0.1 without changing the fundamental.
* **XK29**. Isolate dispersion on a 0.30 × 0.24 m supported membrane
  at 50 m/s. For (1,1), (3,1), (2,4), refine 15 × 12 intervals to
  30 × 24 and 60 × 48 at the two-dimensional stability limit. Require
  agreement within 1e-6 Hz with a nodal stencil recurrence and worst
  relative continuum error reduction above 90%. Separately use the
  same shapes on a bending plate with 1.8 kg/m² and 5 N m rigidity.
  Include ideal evanescent fluid inertia on both faces at 1.2 kg/m³.
  Require dry and loaded frequencies within 1e-6 relative of energy
  quadrature and a downward fundamental shift above 1%.
* **P50a**. For a 0.30 × 0.24 m plate at 900 kg/m³, double thickness
  from 1 to 2 mm. Cross zero or 900 N/m tension with zero or 6 GPa
  modulus, excluding a limp surface. Fix Poisson ratio 0.3. Test
  12 and 24 kHz with a strict 45% sample-rate cutoff. Require exact
  retained indices against independent 256 and 512 per-axis sweeps,
  relative frequency error below 1e-10, pure-case scaling within
  1e-10 of 1/√2 or 2 and more modes at the higher rate.

### P50a control qualification, before candidate code

The first reference extent was insufficient in the 2 mm tension-only
case at 24 kHz. Index 256 still passes the cutoff. Truncating there
retains 50,098 modes versus 52,504 at both 512 and 1024. The maximum
indices are (289, 231) on separate axes. Preserve the comparison on
the original 256 square and require exactly 2,406 additional modes
in this case alone. Require identical complete sets at 512 and 1024
and compare the full candidate to both. No tolerance changes.

### Other reference readings

Adaptive DOP853 upward crossings at 10 and 12 g respectively give
2.23734 and 2.28481 cents of fall on the light strike with stretching,
75.67302 and 77.83314 cents on the strong strike and less than 1e-8
cent in linear controls. The (2,4) dry stencil predicts 442.20751,
447.18521 and 448.37275 Hz at successive resolutions. The integrated
pitch target reaches 17.6045 cycles at the turn, away from zero phase.
