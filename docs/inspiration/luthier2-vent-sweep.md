# NF14 · OpenWInD impedance extrema

## Frozen comparison

[OpenWInD](luthier2-sources.md#openwind) 0.12.4 supplies an independent
numerical reference. At base `d70351d` BoreSolver handles ideal shunts and
a finite foot load. Hypothesis: including chimney radiation and junction
inertance will reduce worst peak and dip frequency error versus those
ideal shunts. No fitting. Gate each fingering separately on the first
three strict maxima and minima of |pressure / volume flow|. Require each
frequency within one .5 Hz bin, complex pressure/flow within 1% relative
at the reference bin and strictly smaller worst frequency error per row.
Keep failed rows even when another fingering passes.

Use a 540 mm cylindrical bore of radius 7.5 mm with holes at 280 and
395 mm from the input, radii 3 and 4 mm, chimney heights 6 and 7 mm.
Use 20 °C, uniform air, unflanged radiation, no wall losses, no matching
volume, transfer matrices. Sweep 60.125 to 2200.125 Hz by .5 Hz.
Use both shut, distal open, and both open for development. Reserve
proximal open with distal shut until after implementation. The same
terminal load and air constants apply to both native paths. No reed,
player, loss calibration or measured instrument is implied.

## Results

**Refuted for strict improvement on every fingering.** The closed
reference was already on the same bins before the change. Retain that
tie. Every complex and absolute frequency gate passed. The development
and reserved results below use the original grid without interpolation.

| Fingering | Ideal worst error (Hz) | Corrected worst error (Hz) | Largest relative complex error |
|---|---:|---:|---:|
| Shut | 0 | 0 | 4.57e-13 |
| Distal only | 49 | 0 | 8.15e-13 |
| Both open | 85.5 | 0 | 2.95e-13 |
| Proximal only, reserved | 39 | 0 | 5.58e-14 |

[The control](https://github.com/rl337/submediant/tree/0b43a03ddb2bef41a173b156654d523972227781/tests/acceptance/ventsweep.py)
preserves wavenumber and rescales characteristic impedance to the reference
density 1.1992901480965732 kg/m³ and speed 343.987773071615 m/s.
[VentedBore](../../src/submediant/hole_network.py) propagates from the
foot using the empirical Chaigne/Dubos short-junction masses in OpenWInD
`continuous/junction.py` and unflanged Padé parameters from
`continuous/physical_radiation.py`. The two series legs each take half
the antisymmetric mass. The shunt loses one quarter of that total mass.
Use the analytic closed cap admittance with no volume flow at its end.
This is independent code using the same physical assumptions. Numerical
agreement cannot establish the accuracy of those laws on a real instrument.

## Replay and limits

Use `PYTHONPATH=src:tests python -m unittest test_vent_sweep` for the
current story and adverse radiation control. For the original reference
run the archived [capture](https://github.com/rl337/submediant/blob/0b43a03ddb2bef41a173b156654d523972227781/scripts/vent26/capture.py)
in isolation with [OpenWInD 0.12.4](https://pypi.org/project/openwind/0.12.4/)
(GPLv3), Python 3.13.18, NumPy, SciPy, Matplotlib and h5py 3.16.0.
Wheel SHA-256 `a0df790803527eec7664a984f253e949bda7bfe1eab4a04257717cdeca59fe9a`.
Two independent processes produced byte-identical JSON, SHA-256
`4a0225ccf932524d9713a05bca6782b49cff7374a05639640a2a8a114e9be0d0`.
Only numeric observations ship in the test tree. Keep the original
comparison intact when testing whether finer spacing resolves the tie.
