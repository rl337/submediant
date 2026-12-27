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

## REF07 · Numerical calibration verified, source qualification open

The [forward calculation](https://github.com/rl337/submediant/blob/868eeb1/tests/acceptance/probeloads.py)
uses incident and reflected pressures. The [inverse](../../src/submediant/bore_geometry.py)
uses the invariance of the cross ratio of four points under a fractional
linear map. Each pressure is linear in inlet pressure and volume flow.
Dividing the two gives a fractional linear map of pressure per flow.
Three distinct standards and three distinct ratios fix this map.
The implementation rejects coincident standards and unresolved poles.
An unknown gain common to all measurements at one frequency is absorbed
by calibration. A gain change between measurements can invalidate it.

[ProbeCalibration](https://github.com/rl337/submediant/tree/051b0e8)
was fixed before scoring the second taper. These maxima include all five
frequencies. Absolute errors are divided by Z₀.

| Area slope /m | Single-standard worst | Three-standard worst ≤ | Series increment error ≤ | Gain changes detected |
|---:|---:|---:|---:|---:|
|4|3.93728|2.35e−14|2.64e−14|5/5|
|7|4.60731|4.31e−15|4.34e−15|5/5|

Replay `PYTHONPATH=src:tests python -m acceptance run taloneth_probe_loads`.
The [tests](../../tests/test_probe_loads.py) cover permutation, independent
instances, a pole, degenerate loads and a substituted scale.

A fresh inspection of the [2016 poster](https://github.com/eti-hfmdetmold/ImpedanceCalculation/blob/aeb4f10df492661f664f979a2aee26a737cca5a2/Eddy2016_poster.pdf)
identified a swept 100–5000 Hz drive and four straight lengths of 33.9,
60.2, 100 and 160.2 cm feeding a 10 m PVC coil. Treating each as an ideal
matched tube of identical characteristic impedance would give the same
load four times. The inverse above would be singular. The plotted
calibrations cannot supply three independent complex standards without the
actual frequency response and its errors. This observation does not
question the authors' own calibration method. The [previous review](luthier2-double-probes.md)
still lacks corresponding bassoon, oboe and pressure measurements.

## WIND06 · Blocked by REF07

All 30 synthetic readings qualified. A prescribed linear resistance
was identifiable across tapers. This leaves open the measurements of
staple resistance under known steady and oscillatory flow. The imposed
term is upstream of both tapers. Translating it through an adapter
would change the impedance seen by the probe. Keep measured geometry,
adapter, airflow direction and reference plane fixed before varying
staple loss. No simulated sweep was promoted to empirical calibration.

## XA31 · Check the blade kinematics before comparing flow

The [earlier control](luthier2-blade-area.md) uses a cantilever
deflection with area integral 3/8 of the planform when normalized by
tip motion. An alternative hinge profile x on the same unit interval
gives 1/2. That is 33⅓% more displaced volume at the same tip motion.
Tip photographs and planform dimensions alone cannot identify this
coefficient.

[OpenWInD 0.12.4](https://pypi.org/project/openwind/0.12.4/) (GPLv3,
source archive SHA-256
`0be63d35caa85b4d56a466d76b165f8787ecf26eaabdb2c72372e7964904267e`)
separates rest gap, width and moving area in
`openwind/temporal/treed1dof.py`, lines 106–147. Its area enters both
pressure forcing and the centered derivative of blade displacement.
Its slit term uses positive opening at the current step. Comparing
a forward displacement difference to the slit sample without correcting
the half-step offset would introduce phase error. At the prior 64 samples
per cycle this offset corresponds to 2.8125°. The release is a solver,
with no independent synchronized blade and flow record established here.
The Almeida preprint endpoint again returned HTTP 403 from the proxy.
XA31 stays open for a calibrated displacement field, tip opening,
pressure and volume flow on one common clock with usable rights.
