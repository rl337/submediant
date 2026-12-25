# MOVE15 — Holding, substituting and moving the fretting hand

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Verified for 11 declared schedules.** All passed [native string validation](../../src/submediant/guitar_candidate.py#L121-L134). Five conflicted with the synthetic hand. Two arrangements using different strings preserved the same pitches and both worked. This diagnostic leaves gates, string assignments and playback unchanged.

## Frozen comparison

Follow [technique 15](luthier2-technique.md#technique-comparisons). The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_fretting_study.py) freezes hand-counted conflict sets and observables before adding the [interval sweep](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_fretting_trial.py). Native events have no finger verdict. All assumptions are local fixtures.

* At 24 kHz hold identical paired targets during frames [0,2400) and [3600,6000). On strings 2 and 3 use fret 5. The alternate positions use fret 10 on strings 1 and 2. Mixing the lower alternate with the higher original puts the points 123.097 mm apart.
* Measure longitudinal position from the nut on a 648 mm scale with 12 equal divisions per octave. Lateral spacing is 9 mm from string 1. Allow 95 mm total straight-line span. A single finger can cover 12 mm at one fret. Divide its declared force equally among contacts of 40 mm². Require at least 25 kPa on every active string. Assume prepared fingers at the start and score explicit assignments only.
* Require the exact conflict set, peak occupied fingers, minimum pressure and substitution overlap. Allow 1e−7 m error in span and travel. Preserve gates, voices, metrics and conflicts across partitions of 127, 512 and 6000 frames. Include every gate, contact and partition boundary in the interval sweep.

## Results

| Cases | Observations |
|---|---|
| Held and alternate | Two fingers at 30 kPa with 9 mm span in both positions. Mixed positions exceeded span. |
| Barre | One finger at 2.4 N met both pressure demands. At 1.2 N each string received only 15 kPa. A diagonal barre failed reach and same-fret requirements. |
| Substitution | A 120-frame overlap required three fingers at peak. Exact transfer needed two. A 120-frame gap lost pressure for 5 ms. |
| Shift | Both fingers crossed 122.106 mm during a 50 ms gap. At 1.5 m/s only 75 mm was available. At 3 m/s 150 mm was available. |

All partitions agreed. Collapsing longitudinal distance through an injected control failed. Test simultaneous shifts of loaded barres, acceleration and finger collision after obtaining synchronized finger trajectories and measured force thresholds. No human feasibility claim follows from these authored limits.

## Replay

```sh
python scripts/instrument_study.py luthier fretting-study --output build/luthier2/MOVE15/before.json
python scripts/instrument_study.py luthier fretting-study --baseline build/luthier2/MOVE15/before.json --output build/luthier2/MOVE15/after.json
```

Before SHA-256 `71e63bd698782e42568d7c4b4021dded99557ac928f44bd6bc63e5d487569180`. After SHA-256 `f47accb443971ca4b6204ae60bb13e811d2a6c319a23b82d83b4bae2b5e7b9f6`.
