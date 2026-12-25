# Contact studies for piano and toms

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

These two offline studies use different comparators under [LUT-10](../requirements/luthier.md#lut-10--luthier2-experiments). HIT01 measures improvement toward a numerical target. HIT03 measures agreement with an independent integration of a specified geometry. Neither changes default percussion or piano playback.

## HIT01 — second hammer impulse

**Verified in six cases.** The [piano action](../../src/submediant/piano_action.py#L98-L124) computes a fresh contact for each attack. The [earlier H01 study](luthier2-experiments.md#l2-h01--midpoint-hammer-contact) isolated integration error on a resting wire. We used that midpoint contact as the unchanged comparator to keep the numerical method fixed. [Resonant Grand](luthier2-sources.md#resonant-grand) and [qiano](luthier2-sources.md#qiano) motivate observing the velocity entering a contact.

**Hypothesis.** Accounting for free wire motion during a new impact halves absolute impulse error for both directions of motion at each pitch and stays within 2% of target. Compare only errors above 1e−8 N·s for the halving rule. At rest require exact H01 midpoint force bins. Default unshifted hammer, normalized velocity 0.6, initial speed 2.47 m/s, 96 kHz integration and 24 kHz mean force bins. Integrate to first separation or the existing contact budget. Report fields ending in `_ns` are impulses in newton seconds.

**Frozen measurement.** The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_restrike_study.py) starts the second contact at zero displacement with a synthetic residual fundamental. DOP853 integrates hammer position and momentum, free modal displacement and velocity, and displacement from the outgoing wave velocity F/(2Z). Recover impulse from hammer momentum change. Tightening relative tolerance from 1e−9 to 1e−11 changed impulse by at most 4.14e−11 N·s. The [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_restrike_trial.py) uses the analytical free velocity v₀ cos(2πft) at each midpoint and integrates relative compression. It measures impulse by summing force bins. The residual velocity evolves during contact, so its initial sign alone need not predict the impulse ordering.

| Hz | v₀ (m/s) | Fresh (N·s) | Target (N·s) | Moving (N·s) | Absolute error change (N·s) |
|---:|---:|---:|---:|---:|---:|
| 110 | -0.4 | 0.0277404191 | 0.0298358058 | 0.0298358027 | -0.00209538 |
| 110 | +0.4 | 0.0277404191 | 0.0282622303 | 0.0282622158 | -0.00052180 |
| 220 | -0.4 | 0.0243612294 | 0.0236425404 | 0.0236425266 | -0.00071868 |
| 220 | +0.4 | 0.0243612294 | 0.0248808881 | 0.0248808881 | -0.00051966 |
| 440 | -0.4 | 0.0209694073 | 0.0198879531 | 0.0198879452 | -0.00108145 |
| 440 | +0.4 | 0.0209694073 | 0.0187505543 | 0.0187505235 | -0.00221882 |

Worst relative error was 0.000165% or less. The [injected reset control](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/tests/test_luthier_restrike.py) failed all six moving cases and the stationary force traces matched all eight original H01 cases. The prior strike is represented by its crossing state. This scope excludes generating that state from a first blow, later reflected waves, unisons, repeated collisions and damper work. The incremental string response retains H01's reflection-free impedance.

## HIT03 — finite tom strike

**Verified in 18 cases.** [Pajupilli’s membrane](luthier2-review-struck.md#from-independent-kit-hits-to-interacting-bodies) and [jaxdiffmodal](luthier2-sources.md#jaxdiffmodal) suggest separating footprint from modal coupling. The native kit does not expose signed top-head projections. A synthetic reference supplies the missing observable.

**Hypothesis.** A centered circular patch puts less than 1e−6 of the axisymmetric energy into angular modes. At each location every normalized pair fraction must agree within 0.01 absolute. Require rotation drift at most 1e−12 and signed coefficient errors at most 1e−8. This guards against an incorrectly oriented basis passing an energy-only comparison.

**Frozen measurement.** Use a fixed-edge disk of unit radius and uniform areal mass density. Project a unit impulse uniformly distributed over a disk of radius 0.05 or 0.15 at distances 0, 0.5 and 0.85, each at 0, 0.7 and 1.4 radians. Include the first two radial roots of each angular order 0 through 3. The [reference](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_head_study.py) averages mass-normalized eigenfunctions across the patch. Refining radial Gauss quadrature and angular samples from 10 × 40 to 20 × 80 changed signed coefficients by at most 7.78e−16, below the 1e−10 gate. The [candidate](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_head_trial.py) evaluates the mode at the center of the patch and applies the disk averaging factor 2 J₁(ka)/(ka) for radial wavenumber k and patch radius a. Both methods share the ideal mode basis. Fractions use the sum of squared coefficients within the retained basis.

| Observable | Worst case |
|---|---:|
| Center angular to axisymmetric ratio | 0 |
| Pair energy fraction error | 3.61e−16 |
| Drift under rotation | 5.56e−17 |
| Signed projection error | 1.34e−15 |

[Reversing the sine signs](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/tests/test_luthier_head.py) preserved energy and failed the signed test. The result validates the force projection only. Head tension, nonuniform lugs, air, shell and microphone response remain outside the comparison.

## Replay

Use a fresh directory for each run. Both commands verify the saved measurement before comparing.

```sh
luthier restrike-study --output build/luthier2/HIT01/before.json
luthier restrike-study --baseline build/luthier2/HIT01/before.json --output build/luthier2/HIT01/after.json
luthier head-study --output build/luthier2/HIT03/before.json
luthier head-study --baseline build/luthier2/HIT03/before.json --output build/luthier2/HIT03/after.json
```

| Study | Baseline SHA-256 | Paired SHA-256 |
|---|---|---|
| HIT01 | `ee774a3e61912fe50fff33a53452923b5d45186ef586695062016f1edb92e9f7` | `198e13d4a58ba98b0b6f8c445920b3736da1dde67ee261420fbe5c786651ffd3` |
| HIT03 | `b0f67f4da15df1c95cd8a3c8b79b95dd593f9500a68e8001fc60225e190a3bac` | `7c65d32e03ab11d20d9c7ff6767f3e53423c5ad05794f1c90ae3caffe5a8e83c` |
