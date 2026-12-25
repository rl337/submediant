# STR01 — a stationary picking hand

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Verified for the specified geometry.** Holding the pick 64.8 mm from the saddle moved the fifth partial at fret 12 to a node. Its normalized displacement coefficient fell from 0.0900633 to about 6.2e-18. Open strings retained identical coefficients. This tests where the hand acts on a triangular initial displacement. The question of how a player actually moves still needs independent evidence.

## Prediction and baseline

The [family review](luthier2-review.md#first-experiment-in-detail) and [string trial 1](luthier2-review-strings.md#ranked-experiments) specify two valid techniques. Our comparator keeps the same fraction of the current speaking length. The intervention keeps a constant distance from the saddle for each course. [PMS home_beta](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/plucked.rs#L1666-L1676) inspired the distinction. This is an independent geometric implementation using Submediant’s string courses.

We froze the [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_hand_study.py) on the unchanged [guitar compiler](https://github.com/rl337/submediant/blob/3093a7b63e8089b2158b2f7464dfabc3e8dba551/src/submediant/guitar_candidate.py#L158-L181) before adding the switch. The six [G01 courses](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_scale_trial.py) are 648 mm long. Test frets 0, 5, 12 and 24 with an open pluck fraction of 0.1, fixed pickup center and width of 0.18 and 0.025 open lengths, no bridge loading and the first eight modes at 24 kHz. Require all of the following.

* Reduce summed absolute displacement error over the 18 fretted cases by at least 90%.
* Keep every signed coefficient within 1e-8 absolute error, including harmonic five at fret 12 against zero.
* Preserve exact open displacement and pickup coefficients, and every tested frequency and decay rate.

The reference integrates a unit-height triangle against twice each sine mode on the normalized speaking interval. Split the integral at the point of contact. Changing Gauss–Legendre order from 32 to 64 per segment moved coefficients at most 2.40e-15, below the 1e-12 convergence gate. The native compiler exposes signed velocity coefficients before electronics. Undo the aperture and damped velocity gains to recover the signed displacement, rejecting combined gain magnitudes at or below 1e-5. This inversion uses the declared pickup law. It cannot independently validate that law. A separate trace retains the original pickup observation.

## Paired results

The [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_hand_trial.py) requires exact replay of the baseline before comparing. Each row reports the worst absolute error across six strings and eight harmonics.

| Fret | Fractional displacement | Stationary displacement | Fractional pickup | Stationary pickup |
|---:|---:|---:|---:|---:|
| 0 | 1.40e-15 | 1.40e-15 | 1.29e-16 | 1.29e-16 |
| 5 | 0.03099 | 1.13e-15 | 0.00452 | 1.22e-16 |
| 12 | 0.09006 | 1.42e-15 | 0.01041 | 2.20e-16 |
| 24 | 0.25754 | 1.38e-15 | 0.01003 | 1.47e-16 |

All 24 pairs passed. The summed fretted error fell from 9.75377948 to 1.04293e-13, a ratio of 1.07e-14. The [negative control](../../tests/test_luthier_hand.py) injected a compiler that ignored the stationary anchor. It refuted the prediction as expected.

## Replay and use

Run with fresh paths. Reports use exclusive creation.

```sh
python scripts/instrument_study.py luthier hand-study --output build/luthier2/STR01/before.json
python scripts/instrument_study.py luthier hand-study --baseline build/luthier2/STR01/before.json --output build/luthier2/STR01/after.json
```

The original JSON reports and subsequent CLI replays matched byte for byte here.

| Report | SHA-256 |
|---|---|
| Baseline | `d63df81cd65e7c0138268c254eff0c8e660ace2b84aab92f38638e45dd1cbb5c` |
| Paired | `fd86e0d5e2ca17a9931befc277932869ec9194e3620e6f6b1f4ebd7be1438fe9` |

To try the anchor, derive the [dimensional guitar example](../../examples/instruments/modeler-stiff-guitar.json) with this override. The example also includes bridge loading, which the numerical trial leaves off.

```json
{"hypothesis":{"profile":{"pluck_anchor":"saddle","pluck_fraction":0.1}}}
```

The [native model](../../src/submediant/guitar_candidate.py) interprets this fraction against each open course. At fret f, the normalized position is the open fraction times `2^(f/12)`. The fraction must be below 0.25 so the hand remains inside the speaking length at fret 24. The [modeler](../../src/submediant/guitar_modeling.py) reports per-course distances and skips unreachable fit proposals. The [wear path](../../src/submediant/luthier_strings.py) uses the same position. Omitting the anchor retains the original serialized shape, implementation identity and moving fractional hand. This switch applies to dimensional physical guitars. It leaves Cedar recipes and ukuleles unchanged.
