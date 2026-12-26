# Isolated piston, register and grid controls

Before trials at 88c1144. All drives are original and isolated. Compare with
independent controls before considering any instrument integration. Two clean
processes must agree sample for sample at 48 kHz. Keep traces private.

* IR54. Against [Chimera Brass](https://github.com/Alchemist-Aloha/Chimera-Brass/tree/bae38435424bce955c88c377db1a4185c93597cd)
  PistonBore alone (MIT code, no assets), test whether keeping a sealed loop alive
  predicts both outgoing waves after piston 3 returns. Release at frame 0,
  half-sine at 375–424, peak 1 and −0.3 Pa on opposing ports, re-engage at
  864 and independently 981 (holdout). Compare per-port signed sums, square
  sums and absolute peaks from 0–863 and 864–2047 within 1e-8 absolute.
  Clearing at seal must lose a return above 1e-6 Pa.
* IR65. Against [Trombolese](https://github.com/KallumS/Trombolese/tree/f57b50fae1978e51c3e68b4cbf617171c89c1fdd)
  (GPLv3, external process only), test whether a lumped delay cylinder with
  outward lip at 85 Hz follows the dominant register across shut, half and
  fully open vent at 1800 and 4800 Pa, then held 3300 Pa. Use the last
  8192 of 16384 frames, remove mean, Hann, 65536 point FFT, strongest
  bin from 20–300 Hz. Require within 100 cents on every probe and a
  register change across 60 Hz in the host pressure sweep at fixed vent.
  No transition means no evidence of transition pressure prediction.
* P65a. Same 2.8 m cylindrical pipe of radius 6.95 mm without cup, vent
  radius 4 mm, height 6 mm at one third length. Compare with plain pipe.
  Track a local maximum in 75–105 Hz from shut through 1, 2, 4, 8,
  12.5, 25, 50, 75 and 100 percent area on a 0.05 Hz grid. Require
  reciprocal shunt (unit determinant within 1e-12), shut peaks within
  10 cents, upper drift below 60 cents throughout and upper peak loss
  below 3 dB. At full opening require >6 dB reduction of the maximum in
  20–50 Hz, and native upper track within 10 cents of external.
* P12a. [cppBrass](https://github.com/SilvinWillemsen/cppBrass/tree/40be9586d73fa2655d402f982980bbaf09830c6b)
  motivates the question only. No license assumed, no execution or code use.
  Move a probe one cell across a manufactured unit 440 Hz pressure wave
  with staggered particle velocity. Require linear remap pressure and
  impedance-scaled velocity errors below .001, nearest-cell jump above
  .01 and recovery of a superposed 0.2 Pa lip impulse within 1e-12.

## Before the native trial

The 85 Hz host never changed registers. An exploratory sweep of lip frequency,
pressure and vent (archived probe.py) found a spectral crossover at 40 Hz,
one eighth opening, between 4800 and 7000 Pa. Reserve fresh 5000, 5500,
6000 and 6500 Pa as an additional blind panel. Require agreement across
60 Hz on all four and a first crossing in the same 500 Pa bracket.
This is an output spectral test, with no assumption of stable oscillation.
The host impedance sweep also showed a second peak entering the upper
window. Record the strongest-bin alternative separately. For identity,
select the local peak nearest the previous frequency starting at 90 Hz.

## Replay and provenance

[Capture revision](https://github.com/rl337/submediant/tree/75cdc92b45ef18ed5155850c3354751a5ccb611a/scripts/vents)
contains the probes and measurement code. At that revision, place the
pinned projects under `build/luthier2/vents/{chimera,trombolese}` with their
original source paths. Use Node 24.22.3 and Python 3.13.18 with NumPy 2.5.5
and SciPy 1.18.1. Run `scripts/vents/hosts.py` twice with the extraction
folder and respective tags `a` and `b`, placing only Trombolese's `src` on
PYTHONPATH. Run `scripts/vents/read.py` with `src:tests` on PYTHONPATH
from the repository root. The snapshots use original excitation exclusively.
No browser, package presets, recorded music, images or external implementation
files ship in the tests. Both captures matched elementwise. SHA-256 of each
C-order array before measurement, little-endian doubles (complex for spectra):

| Capture | Shape | Digest |
| --- | --- | --- |
| Chimera outgoing pressure | 2 × 2048 × 2 | `75596fe7382a43dff8aeac50bd98259b17e65557cc13dda863b118de6717ed6d` |
| Trombolese input impedance | 11 × 1701 | `5c2cafbb5cb4d75dcef5e8c7decb1f64337794f33e7a3abe32aad806dbe9449c` |
| Trombolese voice | 15 × 16384 | `e42f2b9ec6516fc318f9b880a697f4e7587f6cdd385b7b60859710208b2344cf` |

[Native reference components](../../src/submediant/vent_response.py)
are configured independently of production playback. The
[executable stories](../../tests/fixtures/acceptance/vents/) store the
measurements, in order, as step arguments. These are absolute comparisons
with simulated or manufactured targets. They cannot establish a gain over
main or authenticity against real instruments.

## Results

**IR54 verified for the isolated switch.** SlideLoop credits Chimera's
sealed slide and smooth, passive piston mixing. Both ports see imposed
incident waves immediately before each step. The native third slide has
39 cells, a 0.003 memory fraction per cell and the same 18 ms travel.
Each row stores the sum, square sum and absolute peak, mouth first, then
bell, repeated after frame 864. Worst absolute discrepancy was 4.52e−13
or smaller on each trial. Clearing the loop misses 0.00252 Pa at the first
return and 0.00239 Pa in the held-out case. Compare `taloneth_sealed_slide`.
No whole-trumpet synthesis claim follows from these port summaries.

**P65a verified for the chosen geometry.** RegisterResponse transforms the
radiation load using travelling reflections with Kirchhoff losses and a
lumped vent. The effective branch area and opening weight both scale with
the control, giving a squared opening factor on inertive admittance.
The host additionally models radiation resistance. Each reference row
records low-band maximum frequency and magnitude, tracked frequency and
magnitude, and strongest upper-bin frequency, in Hz and Pa·s/m³. The first
row is plain pipe. The largest shut shift was 2.96 cents or less. Across
both sweeps upper drift reached 9.64 cents at most, upper loss stayed below
0.0001 dB, and full opening cut the low-band maximum by at least 21.29 dB.
The native and external upper tracks agreed to the grid bin (±0.025 Hz
quantization per peak), with zero native shunt determinant residual.
At 75% opening a louder peak at 79.8 Hz competes with the tracked 90.1 Hz
peak, over 210 cents away. The apparent low peak at 50 Hz after 25% opening
is the band edge. This result concerns suppression in-band, with no claim
that the displaced mode disappears. See `taloneth_vent_track`.

**IR65 transition prediction refuted.** The independent time-domain version
uses two lumped round-trip delays, a dynamic shunt and a pressure-driven
outward spring lip. It omits distributed dispersion and reed morphing.
Dominant frequencies in Hz follow, in shut / half / open order at 85 Hz.

| Pressure (Pa) | External | Native | Largest absolute error |
| --- | --- | --- | --- |
| 1800 | 91.55 / 90.82 / 92.29 | 90.82 / 90.82 / 92.29 | 13.91 cents |
| 4800 | 93.02 / 96.68 / 98.14 | 93.02 / 93.02 / 93.75 | 79.31 cents |
| 3300 held | 92.29 / 93.02 / 93.75 | 92.29 / 93.02 / 93.75 | 0 bins |

At 40 Hz the external peak was 40.28 Hz at 4800, 5000, 5500 and 6000 Pa
then 163.33 Hz at 6500 and 7000 Pa. The native peak stayed at 40.28 Hz,
missing the held 6500 Pa case by 123.05 Hz and producing no transition.
Zero padding gives 0.7324 Hz bin spacing, with only 0.171 s of signal.
The host's quiet decays make a stable playing-register interpretation
uncertain. Revisit after separating sustained modes from decays and
modeling frequency-dependent propagation. `taloneth_pressure_break`
guards this refutation.

**P12a verified on the manufactured field.** StaggeredProbe interpolates
velocity half a cell offset from pressure. The nearest-cell step was
0.05699 Pa. Pressure and impedance-scaled velocity errors stayed below
0.000060 and 0.000072 Pa respectively. The 0.2 Pa perturbation at the
crossing survived with 2.78e−17 Pa error. See `taloneth_grid_tap`.
This isolates spatial readout. Dynamic remeshing, time staggering and lip
mechanics remain separate questions.
