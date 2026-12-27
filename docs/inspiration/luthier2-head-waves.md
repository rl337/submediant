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

## Evidence and scope

[Protocol](https://github.com/rl337/submediant/commit/31939a45b65eeecdcdc8597e4b4ba8d72f28144d)
and [control revision](https://github.com/rl337/submediant/commit/4464b9caa6d71ccd0db73c49cc477c82e73ee23b)
precede the intervention. These are numerical comparisons on synthetic
materials. No upstream renderer, recordings or equipment presets enter
these four trials. [HeadWaveConfig](../../src/submediant/head_waves.py)
provides HeadResponse, RingingModes and SurfaceSpectrum. LoopPhaseConfig
provides the unchanged WaveObservation junction dispersion relation.

### XK18 verified · taloneth_tom_split

[Pajupilli toms](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/tom.h)
and [membranes](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/membrane.h)
motivate axisymmetric pressure coupling, angular splitting and stretching.
The cavity acts on relative piston displacement. The rotated tension
contrast acts on the two orthogonal directional modes. This reduced
block structure imposes independence. It cannot exclude cross-coupling
in an asymmetric shell. Worst pole error was 5.69e-14 Hz. Directional
splitting reached at least 6.573 Hz, cavity splitting at least 11.822 Hz
when enabled, and the disabled pairs were degenerate.

For equal head motion the cavity spring is relaxed. Each head starts
with velocity √(2E/m). Compare cubic restoring force plus linear drag
by fixed-step RK4 against the archived adaptive crossings. No velocity
dependent pitch envelope is added. The smallest strong fall was 75.6729
cents, at least 33.82 times the weak fall. The maximum linear drift
was 0.000111 cent. Pitch discrepancies were under 0.000079 cent.
Air mass changes the underlying frequency even with no stretch.

### XK24 verified · taloneth_kettle_pedal

The [Pajupilli timpani description](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/timpani.h)
supplies the imposed ratios and thump law. Ideal membrane ratios use
the first positive Bessel zeros of orders 1, 2 and 3 relative to order 1.
Each complex coordinate advances by the trapezoidal integral of its
frequency over one sample. Against analytic phase, maximum error was
1.36e-13. Partitioning preserved every value while resetting cost over
1.91 peak. Both upper-mode contrasts exceeded 1.99 while the fundamental
was identical. This tests phase continuity, without claiming that a
particular physical kettle will produce these ratios.

### XK29 verified · taloneth_air_mesh

Following [STK and NESS](luthier2-review-struck.md#following-the-references),
keep two comparisons separate. At the square-grid stability limit a
direct zero-velocity first update and the cosine dispersion relation
agreed within 2.14e-12 Hz. The finest worst error was 5.964% of the
coarsest. For a plate with transverse wavenumber k, ideal incompressible
flow decays as exp(−kz) away from the surface. Kinetic energy quadrature
agreed with added mass per area 2ρ/k to within 2.23e-16 relative in
frequency. The fundamental fell 3.7544%. This is an ideal two-sided
inertia check, excluding acoustic loss and a finite enclosure.

### P50a verified · taloneth_sheet_cutoff

[PercPhysicalModel](https://github.com/fgkouv/PercPhysicalModel/blob/95f75f29182558f908e5ffa1ee3525ed715a12f5/Source/PhysicalModel.h#L166-L198)
motivated the independent thickness and cutoff tests. No top-level
license was identified. This is a concept-only comparison. Solve
D k⁴ + T k² = μω² for the limiting squared wavenumber, then enumerate
positive index pairs in the resulting ellipse and apply the strict
frequency cutoff. Count both members of a repeated pair.

| Thickness mm | Tension 12 / 24 kHz | Bending 12 / 24 kHz | Both 12 / 24 kHz |
|---|---:|---:|---:|
| 1 | 6505 / 26195 | 230 / 472 | 228 / 466 |
| 2 | 13057 / 52504 | 112 / 230 | 110 / 230 |

No missing or extra indices on the tested domains. Worst relative
frequency error was below 4.45e-16 and limiting scale error below
2.23e-16. The retained count rose by at least 118. A thickness change
at fixed tension can reverse the direction of the count change between
limits. This is an offline census, with no real-time budget claim.

## Replay

Use `PYTHONPATH=src:tests python -m acceptance run` with the individual
story IDs at the [integrated revision](../requirements/stories/luthier2-experiments.md).
The [substitution tests](../../tests/test_head_waves.py) reject linear
motion, phase restart, missing air mass and fixed truncation. Rebuild
the crossing control by running `python scripts/head23/glide.py` at
4464b9c with the research environment. Compare frequencies by the stated
tolerance across machines. The [actions](../../tests/acceptance/headwaves.py)
pin the saved JSON by SHA-256 and rebuild the other controls directly.

| Source reviewed | SHA-256 |
|---|---|
| Pajupilli tom.h (Apache 2.0) | 2f8c38e9ce4e862a118acfbd50388fc3527cf32e1a35ecb2b3a3227f8ccdfa63 |
| Pajupilli membrane.h | fd84d5dcb4e2f019a715814e84c262b81aa28a90bf022d7f8e461c720bf7670b |
| Pajupilli timpani.h | 64bf94656632e1496a00e5f51b8f724cf62c17493783cf3ee6fff6c904e8c07a |
| PercPhysicalModel PhysicalModel.h | a9dd4525b269f11f1c3b6678d4d41f7489d20501e3749909b909801dd5773d60 |
