# AIR06 — Clearance and paired free reeds

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Verified for quasistatic stability and small-signal frequency spans.** [PMS](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/freereed.rs#L393-L478) and [Pajupilli](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/freereed.h#L1-L20) suggest separating slot flow, displaced air and duct inertance. [Pajupilli's harmonica](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/harmonica.cc#L143-L211) motivates a second tongue. These local equations and synthetic fixtures use no upstream code or data. Submediant had no through-plate player. The single-tip control is analytical.

## Frozen design

The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_clearance_study.py) froze a characteristic polynomial with exact area integration for comparison to the [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_clearance_trial.py)'s state matrix and 32-point Gauss integration.

* Use signed pressure ramps of magnitude 1–1001 Pa every 10 Pa in steps long enough for equilibrium. Positive drives the 280 Hz tongue and negative drives the 335 Hz tongue. In each tongue's local frame pressure P is positive. Both have stiffness K = 100 N/m, quality 40, effective area S = 12 mm² and static tip offset z = −250 µm + SP/K. These are mirror-mounted tongues. Reversal selects the other tongue.
* With length L = 15 mm, width W = 2.4 mm and clearance g, let h(r) = √(g² + (rz)²). Opening A equals W h(1) plus 2L times the integral of h from zero to one. The tip control omits the integral. At air density ρ = 1.2 kg/m³ let v = √(2P/ρ), G = A/(ρv) and D = v dA/dz.
* For perturbation pressure p and displacements x, y, linearized flow u = Gp + Dx + Sx′ + λSy′. The air duct sets p = −2400u′ in SI units. Each tongue obeys x″ + ωx′/40 + ω²x = ω²Sp/K with its own angular frequency. Scale passive pressure force by λ as well. λ = 0 isolates the active tongue. The passive tongue contributes displaced flow only.
* Find the positive-frequency pole nearest the active frequency. Interpolate the sole growth-rate zero between pressure samples. Require smaller single-tongue absolute onset error than tip-only at all six settings and ≤1 Pa against the same gridded target. Physical threshold resolution is still one 10 Pa bracket.
* At 600 Pa magnitude, raise participation λ from zero to one in 0.1 steps. Require a growing mode throughout. Define the bend limit here as the frequency span of that mode in cents across the eleven loads. Compared with the isolated zero span, require lower error and ≤0.001 cent error, preserving the isolated pitch at zero load within 0.001 cent.

| Direction | Gap (µm) | Tip onset (Pa) | Full onset (Pa) | Span (cents) |
|---|---:|---:|---:|---:|
| Blow | 25 | 279.66 | 66.26 | 4.513 |
| Blow | 50 | 290.72 | 74.28 | 4.177 |
| Blow | 100 | 337.89 | 100.71 | 3.405 |
| Draw | 25 | −212.13 | −73.05 | 1.314 |
| Draw | 50 | −219.85 | −81.94 | 1.944 |
| Draw | 100 | −251.99 | −111.30 | 3.173 |

The two formulations agreed within 1e−9 Pa and 1e−9 cent. The injected disconnected control failed the span test. The measured shifts only describe linear mode loading. Finite-rate attacks, finite plate thickness, nonlinear playing limits and tract-controlled harmonica bends remain untested.

## WIND07 and P72a — Static leakage

**Verified for 30 cases.** Following [Sheng free-reed simulator](luthier2-sources.md#sheng-free-reed-simulator), hold downstream pressure fixed, velocity zero and vary static tip offset −100, −10, 0, 10, 100 µm across all three gaps at ±600 Pa differential. Flow is signed A v. Require nonzero flow at the plate and relative error ≤1e−8 versus exact side integration. The worst error was 2.23e−16 or less. At 50 µm gap and zero offset the sealed beating limit is zero, tip-only magnitude is 3.795 mL/s and full magnitude is 51.23 mL/s. The two sides of a symmetric thin plate give equal magnitude for opposite offsets. Flow changes sign when pressure reverses. P72b still needs separate pipe and radiation measurements.

## Replay

```sh
python scripts/instrument_study.py luthier clearance-study --output build/luthier2/AIR06/before.json
python scripts/instrument_study.py luthier clearance-study --baseline build/luthier2/AIR06/before.json --output build/luthier2/AIR06/after.json
```

Before SHA-256 `7c308e570d290aa7df34c3e74c3407344e174e16b9853c9f67e3387fdd3e2e79`. After SHA-256 `c2d0d4bb016b3cfd31a22dd43d7e00e30e1874060466ffc1e65da3ac03d6bb5c`.
