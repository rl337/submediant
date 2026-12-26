# Separating motion from observation

Frozen on c5b915d before candidate work. Require every bound below on the worst case, finite results and a discriminating adverse control. These are offline probes. No instrument presets change.

* **XK09**. Narrowing a reed slot should increase second/fundamental current at fixed motion by at least 20%. Use 200 and 350 Hz, 0.12 mm amplitude, 1 and 0.5 mm widths, offset one quarter width, asymmetry 0.1. Compare both together at 48 kHz over 100 ms against central differences of the capacitance curve with a 1 ns time step and convolution with the 680 kΩ, 240 pF node impulse response. Require relative L2 errors below 1e-5 in current and voltage, dropping a key must cost over 20%, and separately filtered voices must sum to within 1e-10. A shared linear node does not imply intermodulation.
* **P80a**. In a hypothetical noncontact short grand pickup, clearance should change second harmonic voltage independently of axial exchange. Cross 2 and 4 mm with 20 and 80 kN/m axial springs on a 0.35 m, 2 g, 200 Hz wire launched at 1 m/s with a 10 g support. Observe reciprocal clearance relative to rest, 50 ms at 48 kHz. Require over 2× second harmonic per spring on narrowing, identical mechanics across gaps, peak axial energies differing by over 20%, energy drift under 1e-6 of launch and under 1% second harmonic change on doubling integration from two to four substeps. Linear sensing must yield less than 10% of near second harmonic.
* **P23a**. Separate electrical channel phase and moving path delay. Cross all 14 captured scanner positions with four circular source angles at 0.12 m radius and ±1 m microphones. At 600 Hz and 343 m/s require complex pressure within 1e-5 absolute of the captured tap mixture propagated by direct distances. Copying left taps to right or parking the rotor must each miss by over 0.1 peak. Equal tap inputs must eliminate scanner variation to 1e-10 at fixed angle.
* **XS02**. Check identifiability before attempting physical calibration. Fit effective core from weighed linear density and six open frequencies, material loss independently from open mode 4 decay. Withhold frets 5 and 12, modes 1–8. Require maximum pitch error below 0.1 cent and bending decay error below 1%. Treating winding as solid steel must miss by over 1 cent and zero material loss by over 50%. First use a numerical balance and independent 4096-interval pinned finite-difference dispersion. Keep real validation open pending paired weighing, spectra and isolated decay observations on the same courses.

## Comparisons and replay

Use the [protocol](https://github.com/rl337/submediant/commit/f952c93d2fed8d11cd7fcf60c3259a5958fb78ad)
and [controls before implementation](https://github.com/rl337/submediant/commit/3b1cc1f5b4716c72857a5a0372a8be17e9da3dea).
The [story index](../requirements/stories/luthier2-experiments.md) pins the integrated runner.
Run each story with `PYTHONPATH=src:tests python -m acceptance run` and its ID.
These tests compare isolated components with reference values. They make no claim of an audible improvement.

### XK09 verified · taloneth_reed_bar

Credit [Pajupilli's reed bar](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/reedpiano.cc#L257-L277).
We used its rational slot profile and exponential leakage, with a common effective
charge scale of 0.8 nC and unit sensitivity. Width represents clearance, with
relative offset fixed. Differentiating charge numerically gave H2/H1 of
0.13569 and 0.28254 per key. ElectricPickup's analytic derivative gave
2.08222× growth. Relative current and node voltage errors were at most
3.18e-9 and 3.08e-9. Omitting the higher key lost 86.8% by relative norm.
Summing after filtering differed by only 1.96e-16 or less. This linear
node cannot by itself explain new combination tones.

### P80a verified on a hypothetical pickup · taloneth_grand_clearance

[The forte comparison](luthier2-piano-partials.md) concerns a bridge piezo.
Here we tested a separate one-volt inverse-gap observation of transverse
motion in [the existing wire solver](../../src/submediant/wire_mechanics.py).
The original solver returned peak axial energies of 0.42650 and 12.35637 µJ.
Exposing displacement preserved their 28.97× ratio. At each stiffness,
halving clearance increased the 400 Hz component at least 4.55×, with
zero change in displacement, reaction and stored energy traces. Relative
drift stayed below 5.06e-10, refinement below 8.43e-10 and linear leakage
below 0.43%. This sensor has no mechanical feedback. IR80 remains open.

### P23a verified on snapshots · taloneth_scanner_orbit

Use the [isolated BYOD channel table](luthier2-circuits.md) with adjacent
tap inputs spaced 0.63 radians. The captured mixture and direct complex
distances supplied the reference. TapScanner and CircularRadiation matched
within 3.27e-7 peak. Duplicating the left channel cost 1.339, parking
the source 1.966. Equal signals removed all scanner variation. The moving
path is our free-field extension. This does not test Doppler shift,
motor acceleration or the full BYOD processor.

### XS02 open · taloneth_course_fit

Following the [core and winding distinction](luthier2-modeler.md), use
0.65 m steel courses with 0.30 and 0.40 mm cores, 65 and 85 N tension,
0 and 4 g/m wrap, and loss tangents 0.002 and 0.004. These are simulated
inputs. CourseFit regresses squared phase speed against squared wave
number, then uses the supplied modulus and one open decay to recover
effective diameter and bending loss. The independent lattice uses the
discrete Laplacian eigenvalues. The solid-wire assumption missed by
306.53 cents on the wound course and lossless prediction missed all
bending decay. The fitted model missed by at most 0.00808 cent and
9.37e-6 relative decay on the 32 held modes. Neither the numerical
balance nor the fitted open loss separates real support and air losses.
Obtain identified plain and wound samples with mass, vibrating length,
open spectra, independent loss controls and stopped recordings before
closing this row.

PickupObservationConfig owns ElectricPickup and CircularRadiation.
PluckConfig owns CourseFit. WireConfig and CircuitConfig supply the
unchanged integration and scanner algorithms. See
[provider rejection tests](../../tests/test_pickup_observation.py).
