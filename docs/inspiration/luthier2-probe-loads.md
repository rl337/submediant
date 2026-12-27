# REF07, WIND06 and XA31 · What a narrow-bore probe can establish

## Frozen at 441a7f0

A microphone pair sees a different pressure ratio when the sensor gains
or the measurement plane change. Before attempting acoustic calibration,
test a numerical prerequisite. Can three known impedances identify the
map from complex microphone ratio to inlet impedance at a single
frequency? Can a fourth independent load detect a gain change? No
empirical WIND06 study until REF07 qualifies measured data.

The [Eddy poster and prior limitations](luthier2-double-probes.md)
motivate a 4 mm diameter probe with more standards than fit parameters.
These dimensions and loads are illustrative. This is a two-microphone
control, distinct from Eddy's four-microphone apparatus.

Use exp(+iωt), density 1.2 kg/m³, c = 344 m/s, unit characteristic
impedance Z₀ = ρc/S in Pa s/m³. Fit independently at 250, 710, 1490,
2730 and 3980 Hz. Drive toward the inlet plane. For each target z = Z/Z₀
launch a unit wave and a return of amplitude (z−1)/(z+1). Read their
sum at distances 13 and 43 mm upstream, first divided by second, with
relative complex gain 1.13 exp(0.21i). Use known standards z = 0.25,
1 and 4. Reserve z = 1.6 + 0.3i as a check. Inject a 1% gain increase
only on this fourth reading as a negative control. Preserve the naive
matched-load calibration that simply divides the ratio by its value at
z = 1 before multiplying by Z₀.

Independently generate two loads using the existing exponential bore
solution, 0.43 m long, 2 mm inlet radius, area slopes 4 and 7 per metre.
Reserve the second slope until the estimator is fixed. Hold pressure
release at the outlet. At each slope cross series resistance 0 and
0.08 Z₀ at the reference plane. This is a prescribed small-signal
resistance. No inference of staple dimensions or nonlinear flow.

Require absolute complex error below 1e−9 Z₀ per reading, including
the fourth standard, absolute error under 1e−9 Z₀ in recovered series
increments and a lower worst-case error than matched calibration at
each slope. Reject changed check loads at a 1e−6 Z₀ tolerance and
degenerate standards. Freeze the forward calculations separately from
the inverse. No noise or uncertainty beyond the specified gain error.

For the development slope the unchanged single-standard conversion
gave these absolute errors in Z₀ units.

| Hz | Fourth standard | No series load | With series load |
|---:|---:|---:|---:|
|250|.65318658|3.82248403|3.80359681|
|710|.58083501|2.79212103|2.66315580|
|1490|.28433343|1.74509962|1.60943548|
|2730|.89854337|.72282316|.71686969|
|3980|.98656074|3.93728286|3.67888240|
