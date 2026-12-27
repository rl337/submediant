# Reed pickups and air ports

## Frozen protocol

Synthetic agreement tests. The following sources motivated topology only. No external code or measurements are inputs. No inference about absolute instrument dimensions or recorded sound. One pass, no fitting. Require every stated gate for each verdict. Keep stored independent controls at their original precision.

* **P11a** — [Moan](luthier2-sources.md#moan) suggests converting each electric piano reed before mixing. With displacements normalized to the resting gap, an ideal biased capacitor has fractional charge change x/(1−x). Use one second at 24000 Hz of two simultaneous sine displacements at 211 and 293 Hz, amplitudes (0.15, 0.1) and (0.1, 0.2). Expect each difference and sum line below 1e−10 peak fractional charge with individual conversion and above 0.005 with shared conversion. Check both fundamentals, these products and both second harmonics within 1e−10 against geometric series through degree 40 (remainder below 1e−20 for |x| ≤ 0.3). Single-tone routing must be identical.
* **P72b** — [Sheng](luthier2-sources.md#sheng-free-reed-simulator) motivates observing inlet, slot and pipe separately. Use a compact linearized pipe compliance 5e−10 m³/Pa feeding a resistive and inertive slot (2e6 Pa s/m³, 1200 kg/m⁴). At 600 Pa bias drive with one pascal complex amplitude at 140, 260, 350 and 560 Hz. Expect at least one slot volume flow to differ by over 20% of inlet magnitude, and over 20% change in pipe pressure at one frequency on doubling resistance. Check each complex inlet flow, pipe pressure and slot flow within 1e−6 relative to independent impedance division, including doubled load. Check residual flow below 1e−14 m³/s. No radiation calibration.
* **XA09** — [Pajupilli](luthier2-review-air.md#free-reeds-pipe-ranks-and-organ-wind) motivates separate inertance and compressibility. Sweep duct inertance 1800/3000 kg/m⁴ and chamber compliance 7/56 e−12 m³/Pa at fixed clearance. Pressure drop across tongue rises from 10 to 1000 Pa in 0.4 or 2 s. At 10 Pa intervals find growth per second nearest the unloaded tongue frequency. Estimate start as first grid point accumulating one e-fold by trapezoids of positive growth (noise floor maintained). Measure signed flow lag as minus the phase of supply duct flow relative to supply pressure at 240 Hz and 600 Pa. Each factor should alter lag by over 0.1° and start by at least one 10 Pa step somewhere. Faster ramp must delay start in each pair. Require agreement at every grid start and within 1e−5° of an independent characteristic-polynomial and impedance solution. Missing starts fail the hypothesis. This is a slowly varying small-signal proxy for onset, not a nonlinear attack simulation.

Air cases use [AIR06](luthier2-clearance.md) geometry, isolated 280 Hz tongue with 50 µm side clearance. At the equilibrium offset write admittance Y = G + (D + sS) S ω² / (K (s² + sω/Q + ω²)). Use the exact side area integral for the controls. For P72b, divide unit pressure between Y and the parallel pipe and slot load. For XA09, connect Y in parallel with the chamber behind a series supply duct. Clear denominators of 1 + sL(Y + sC) to find the free modes. The observable is forced flow even where a freely oscillating mode could grow.

## Results

The [independent controls](https://github.com/rl337/submediant/blob/9cd0ff04e3b528ddeb871978f4e6d984aab4cdcd/tests/fixtures/ports/freeze_ports.py) predate the intervention. Run that revision’s generator with Python and NumPy for the original JSON. Current [targets](../../tests/fixtures/reedports/targets.json) have SHA-256 `864268387b779376dfebeb7410de0c4cc3e5597be2e477f362355ecd6a41b8cc`. The [native implementation](../../src/submediant/reed_ports.py) computes charge directly and uses state matrices with the existing numerical tongue opening integral. Each [story](../../tests/fixtures/acceptance/reedports/) runs through the [measurement adapter](../../tests/acceptance/reedports.py). Tests substitute forced shared conversion, fixed slot resistance and fixed chamber compliance.

**P11a verified** (`taloneth_reed_pickups`). The shared sum and difference lines both reached 0.0157692 and 0.0216175 in the two cases. Both lines stayed below 6.57e−17 for independent conversion. All lines agreed within 2.78e−17 fractional charge, solo difference zero. A common nonlinear amplifier could still generate cross-products.

**P72b verified** (`taloneth_slot_transfer`). Peak relative error was 2.35e−15 over the 24 complex observations. Flow residual stayed below 7.49e−23 m³/s. These differences include phase. A ratio greater than unity here describes a difference of phasors, not energy gain.

| Hz | Slot vs inlet at 2e6 | Slot vs inlet at 4e6 | Pipe change from doubling resistance |
|---:|---:|---:|---:|
| 140 | 96.57% | 98.94% | 46.85% |
| 260 | 131.41% | 109.52% | 19.72% |
| 350 | 125.23% | 109.96% | 11.96% |
| 560 | 112.16% | 107.36% | 4.46% |

**XA09 verified** (`taloneth_cell_attack`). All starts matched at grid resolution and lag errors stayed below 2.85e−14°. Compare angles on the circle. The minimum fast versus slow difference was 60 Pa. Compliance did not shift every start, particularly the fast case at low mass.

| Inertance (kg/m⁴) | Compliance (10⁻¹² m³/Pa) | Signed lag (°) | Fast start (Pa) | Slow start (Pa) |
|---:|---:|---:|---:|---:|
| 1800 | 7 | 175.799 | 190 | 120 |
| 1800 | 56 | −164.177 | 190 | 130 |
| 3000 | 7 | 162.355 | 200 | 140 |
| 3000 | 56 | 173.209 | 250 | 170 |
