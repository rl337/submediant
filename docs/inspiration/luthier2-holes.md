# AIR01 · What effective length misses

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Verified on three idealized fingerings.** Explicit side tubes recovered the upper impedance peaks after a plain tube had already matched the first peak. Even three sealed holes changed the response because the air in their chimneys can still compress. This is a numerical comparison for [air study 1](luthier2-review-air.md#ranked-experiments). It makes no claim about an actual player's pitch.

## Protocol and evidence order

The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_holes_study.py) first solved for pressures at all junctions simultaneously. It assembled the nodal admittance from each segment's end flows, with a unit inward volume flow at the inlet. Removing all branches reproduced [WIND01](luthier2-bore.md) to relative tolerance 1e−10. The effective-length control used the unchanged WIND01 transfer solver. For each fingering its sole fitted parameter was length, set to 344 divided by four times the first reference peak in Hz. Reference and control hashes, all peak frequencies and errors were saved before implementing the [candidate](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_holes_trial.py).

The candidate starts at the foot and propagates pressure and volume flow upstream, adding the side flow returned by each chimney's reflected wave. It uses the specified physical length with no peak fit. Both methods assume the same one-dimensional junction physics. They offer independent numerical solutions without testing the accuracy of that physics against measurements. [ACMT](luthier2-sources.md#air-column-modeling-toolkit-acmt) and [Dickens' flute study](luthier2-sources.md#flute-thesis) motivated the controls. The inputs and solvers are local.

* Bore length 430 mm, radius 8 mm. Branches 220, 280 and 340 mm from the inlet, each 4 mm in radius and 15 mm long. Tips are ideal pressure releases or rigid caps. The foot load equals one ninth of the characteristic impedance.
* Sound speed 344 m/s and density 1.2 kg/m³. Compare inlet impedance in Pa s/m³ using exp(+iωt) on 20.125–3199.875 Hz in 0.25 Hz steps. There is no sampling clock or random input.
* Pair the first five strict magnitude maxima in frequency order. Require lower mean absolute error in cents on peaks 2–5 for every fingering, no increase on peak 1 and complex relative L2 error at most 1e−9. The two ideal no-hole controls must recover the first three resonances within 1%.

## Results

| Fingering from inlet | First peak (Hz) | Control error, peaks 2–5 (cents) | Candidate error (cents) | Change (cents) | Candidate complex relative L2 |
| --- | ---: | ---: | ---: | ---: | ---: |
| All open | 332.875 | 585.17 | 0 | −585.17 | 5.48e−14 |
| All sealed | 198.375 | 12.11 | 0 | −12.11 | 1.05e−13 |
| Open, sealed, open | 322.875 | 639.22 | 0 | −639.22 | 6.43e−14 |

First-peak error stayed zero. Equal peak bins mean agreement at the grid resolution. The nominal half-bin width is 0.125 Hz. The ordinal comparison counts extra resonances, so the large errors for open holes need not represent a shift of the same physical mode.

With the foot ideally open and branches removed, impedance maxima for a closed inlet recovered 200, 600 and 1000 Hz. Admittance maxima for an open inlet recovered 400, 800 and 1200 Hz. The control grid offsets each by +0.05 Hz to avoid sampling a pole. No external radiation coupling, pad travel, turning losses or player is present.

## Replay

Use fresh output paths. The native command rechecks the measurement and WIND01 source hashes and recomputes both traces before pairing. Changed evidence prevents a verdict.

```sh
luthier holes-study --output build/luthier2/AIR01/baseline.json
luthier holes-study --baseline build/luthier2/AIR01/baseline.json --output build/luthier2/AIR01/results.json
```

Baseline SHA-256 `4c27678263033303f303b3c7a0382e30cda48d162edd294a24d192cc8e0c335b`. Results SHA-256 `9db2a25fb5d9e8e6df10f9015e9d162e575df475d96c2a16e2dd1fbd9f2f62b3`.

In [control testing](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/tests/test_luthier_holes.py), disconnecting all three holes placed ideal peaks halfway between bins. The strict detector found too few unambiguous peaks, so that comparison was inconclusive. Disconnecting only the first branch retained enough peaks and refuted the faulty solver. Neither control changed the protocol.
