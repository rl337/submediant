# XA34 · How much frequency shift can the grid hide?

## Protocol at c033115

[XA34](luthier2-plan.md) qualifies a measurement for future wind
comparisons. No previous engine observations enter this experiment.
Use synthetic linear resonators with analytic extrema and noiseless
complex samples. Preserve the existing three-point magnitude estimate,
applied to admittance for a dip. Hypothesis: fitting the reciprocal of
squared magnitude for a peak and squared magnitude for a dip will reduce
worst absolute frequency error at least fivefold in **each** direction
on each grid, with every error below .002 Hz. Require changes under
1e-8 Hz when multiplying the spectrum by a constant complex gain.
Report maximum absolute errors separately. Do not retune any playback path.

* Sample seven points about an isolated extremum. Shift its location
  by −.41, .17 or .33 bins relative to the central sample. Spacings
  are .5, .25 and .125 Hz. Use 212.73 and 937.08 Hz for the target.
* For the series resonator use normalized impedance 1 + iQ(f/f₀ − f₀/f)
  at Q = 60, 600 and 3000. The reactances cancel at f₀. Inversion
  gives the parallel peak at exactly the same frequency.
* For a uniform tube of resistive termination r = .003, .01 or .03
  relative to its characteristic load, use length c/(4f₀) for a peak
  and c/(2f₀) for a dip. The extrema follow from the quarter and
  half wave conditions for r below unity. Reserve this entire family
  until the candidate is fixed. Include both impedance and admittance
  controls for each direction. No calibration parameters.

## Result

**Verified** on all 216 synthetic cases. On the development family, the
[original fit](https://github.com/rl337/submediant/tree/25627be/tests/acceptance/extrema.py)
missed by up to .115126, .055946 and .025171 Hz respectively. For a
series resonator the squared magnitude near the minimum is a constant
plus a term approximately quadratic in frequency offset. For the parallel
peak apply that fit to admittance. Normalize each triplet before squaring.
The old magnitude estimator remains available unchanged.

| Grid (Hz) | Development peak or dip (Hz) | Held tube peak (Hz) | Held tube dip (Hz) |
|---|---:|---:|---:|
| .5 | .000537 | .000000847 | .000003386 |
| .25 | .000135 | .000000106 | .000000424 |
| .125 | .000034 | .000000014 | .000000053 |

Entries are upper bounds on observed absolute error, rounded up.
The largest ratio of new to old worst error over twelve groups was
.004661 or less. Changing complex gain moved a result by under 6e-13 Hz.
These bounds do not cover overlapping resonances, leakage, imperfect
data or interpolation of a real tone-hole spectrum. In particular this
study leaves the [NF14 tie](luthier2-vent-sweep.md) intact. RE50 remains
deferred until after ARCH01.

Use `PYTHONPATH=src:tests python -m unittest test_grid_resolution test_wind_valve`
for the story, the injected magnitude substitution and the original estimator.
