# RE03 — Can the peak detector explain AIR04's endpoint failure?

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Verified for the measurement change.** The [original valve study](luthier2-valve.md) remains refuted under its exact-bin rule. All 101 complex response hashes matched the original paired report. No geometry, junction or frequency sample changed. The earlier shifted-grid check was exploratory, so this is a diagnostic on development data.

## Frozen question

The [new baseline](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_peak_study.py) saves the original strict local maxima on both the scattering and nodal responses. At each endpoint only one path remains. With a real negative foot reflection its first three impedance maxima occur at odd multiples of 344/(4L) Hz. This independent target avoids relying on which adjacent sample happened to round higher. At intermediate openings only compare solvers, since agreement cannot establish absolute frequency accuracy there.

Require lower worst error at each endpoint and error below 0.005 Hz, less than 0.001 Hz difference between the two methods at all openings, unchanged response bytes, relative complex L2 error at most 1e−8 and normalized power residual at most 1e−9. Require detection of a deliberate 0.02 Hz offset. This is a new hypothesis under a new baseline.

## Intervention

The [estimator](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_peak_trial.py) retains a flat maximum once, then fits a parabola through the center magnitude and its two neighbors. It does not snap to the target frequencies. With a bypass length of 1 m, the old strict test dropped tied peaks and returned 257.75, 601.75 and 774.25 Hz. The new method recovered 86, 258 and 430 Hz to within 1e−12 Hz. On the 1.2 m slide the worst error fell from 0.25 to 0.000531 Hz or less. Across 303 comparisons the largest solver difference was 2.28e−13 Hz or less. The offset failed the bound as required. Power and complex-response tests still passed.

Use this evidence for isolated, resolved peaks. Overlapping resonances, moving valves and real instrument data remain outside scope. This result qualifies a measurement technique and gives no additional evidence for valve realism.

## Replay

```sh
python scripts/instrument_study.py luthier peak-study --output build/luthier2/RE03/before.json
python scripts/instrument_study.py luthier peak-study --baseline build/luthier2/RE03/before.json --output build/luthier2/RE03/after.json
```

Baseline SHA-256 `eb0ee632cbada5eb2292c5ebf23d375791952d3ea3fa10d8e815886a2e219ef1`. Paired SHA-256 `031505cfca90ea730a09eca5c900f9dd569126823c768f4e0f22f2429af6409c`.
