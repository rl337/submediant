# AIR07 — Nasal antiresonance with a fixed drive

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Verified on three ideal ducts.** Opening the side cavity moved the outlet-flow notch from roughly 261 to 657 Hz. The [PMS vocal model](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/vocal.rs#L2435-L2543) motivated isolating the junction from its parallel formants. All dimensions and solvers are local. The cavity is a lumped approximation. No anatomical data or upstream code were imported.

The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_tract_study.py) froze an analytical oral-only formant control (the resonances of a uniform tube) against a matrix solve of nodal pressures. The subsequent [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_tract_trial.py) propagated pressure and volume flow backwards, adding a side flow at the junction. Submediant's existing singer does not provide comparable inlet and outlet volume flow.

Drive all cases with unit inlet flow, 150.125–819.875 Hz in 0.25 Hz steps, no smoothing. Use 8 mm radius, air at 344 m/s and 1.2 kg/m³, outlet load one third the tube impedance Z. The 55 cm³ cavity has compliance V/(ρc²), neck resistance Z/200 and inertance ρ × 12 mm divided by velum area. Disconnect at zero area. Compare the grid minimum of outlet flow, retaining a boundary minimum as a miss. Require complex relative L2 error ≤1e−9 including the original closed control. Each open case must have an interior notch within one bin, decrease frequency error and move the notch upward with increasing area.

| Upstream + outlet (mm) | Oral minimum (Hz) | 15 mm² | 45 mm² | 95 mm² |
|---|---:|---:|---:|---:|
| 75 + 95 | 150.125 (boundary) | 261.125 | 452.125 | 656.875 |
| 75 + 430 | 340.625 | 261.125 | 452.125 | 656.625 |
| 105 + 430 | 642.875 | 260.875 | 452.125 | 656.375 |

The last two rows hold the drone bore fixed. The candidate matched all nine target bins, with worst complex error below 6.64e−15 across all twelve cases. The injected oral-only control failed every open case. Active lips, dynamic constrictions and perceptual realism remain untested.

```sh
python scripts/instrument_study.py luthier tract-study --output build/luthier2/AIR07/before.json
python scripts/instrument_study.py luthier tract-study --baseline build/luthier2/AIR07/before.json --output build/luthier2/AIR07/after.json
```

Baseline SHA-256 `6a14086d3d05aebee1cb28948a6a11a990f59d270d8c43531367f08f81a967a8`. Paired SHA-256 `bb5380b3b70bed07614ca17e0fe0bd95e002cd0b44dcb53c8b0b9e32dcd79f41`.
