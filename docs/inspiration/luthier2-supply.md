# AIR05 — Does a second outlet disturb sustained airflow?

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Verified for six synthetic demand steps.** A constant supply missed pressure drops of 48–187 Pa. Sharing the reservoir and chest recovered the pressure trajectory within 0.000049 Pa and every recovery bin. Fully independent supplies left the observed outlet undisturbed even while the other circuit carried the same load.

[PMS drone synthesis](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/world_winds.rs#L320-L341) prompted an isolated control. [Pajupilli's organ wind](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/organwind.h#L1-L20) suggested separating regulated and local pressure. The model, parameters and measurements are local. Submediant had no native shared chest. These results address wind delivered to a continuously flowing outlet. They do not establish modulation of played pitch or loudness.

## Frozen test

The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_supply_study.py) saved the zero-sag fixed regulator and an adaptive DOP853 reference before the [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_supply_trial.py) implemented fourth-order explicit stepping at 0.5 ms. For each setting compare two outlet demand steps. Require lower absolute sag and recovery errors, maximum pressure discrepancy ≤0.01 Pa and recovery within one millisecond. Drive a fully separate duplicate circuit with the same step. Require exactly zero perturbation on the first circuit and identical pressure to shared operation on the second.

Pressures r and p are reservoir and chest deviations from steady loaded operation. Feed flow F = Gf(r − p). The reservoir balance is Cr r′ = −Gr r − F. The local chest balance is Cp p′ = F + U − (U + D)√(1 + p/P). P is nominal gauge pressure, U = 200 mL/s is the sustained flow and D is the extra outlet's nominal flow. Both deviations begin at zero. The extra outlet opens for 120 ms, then closes. Sample every millisecond through 920 ms. Recovery ends at the first tick after closure from which absolute deviation stays within 5% of peak sag. The fixed control's recovery is zero. Halving the reference maximum step from 4 to 2 ms changed no recovery bins and pressure by at most 1.22e−8 Pa, below the frozen 1e−6 Pa bound.

| Supply | P (Pa) | Cr, Cp (mL/Pa) | Gr, Gf (mL/s/Pa) | Sag at 100, 300 mL/s (Pa) | Recovery both steps (ms) |
|---|---:|---|---|---|---:|
| Chest | 800 | 0.08, 0.02 | 2, 4 | 61.87, 171.97 | 131 |
| Bag | 4500 | 0.30, 0.03 | 3, 3.5 | 48.05, 142.78 | 259 |
| Bellows | 1400 | 0.10, 0.06 | 1.5, 3 | 64.77, 187.27 | 306 |

At the larger step the original outlet lost 22.80, 3.20 and 13.86 mL/s respectively. The injected cross-connection failed all six isolation tests. These effective compliances and conductances represent assumed operating points. Flexible bag boundaries, bellows reversal, partially shared regulation and acoustic feedback require separate trials.

## Replay

```sh
python scripts/instrument_study.py luthier supply-study --output build/luthier2/AIR05/before.json
python scripts/instrument_study.py luthier supply-study --baseline build/luthier2/AIR05/before.json --output build/luthier2/AIR05/after.json
```

Before SHA-256 `69d77a6781298222a03ca728d8334bde241f7562c778df6947bd50a77ca6c9e2`. After SHA-256 `19fced38092b8453a0193f8b51a1f19feacb484c2bb42b0076e48120cf1183b3`.
