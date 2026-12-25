# MOVE01 — Can the drummer meet each contact?

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Verified for twelve synthetic layouts and event sequences.** Six were feasible,
five had conflicts and one lacked reach information. All twelve passed Rock v2
event validation. Playback has no limb verdict. The study leaves authored events
and playback untouched.

## Hypothesis and frozen controls

Following the [technique proposal](luthier2-technique.md) and
[LUT-10](../requirements/luthier.md#lut-10--luthier2-experiments), we asked
whether holding limbs through recovery detects otherwise valid conflicts and
preserves an alternative missed by right-first greedy assignment.

Before implementing the planner, [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_limb_study.py)
froze native MusicalPart ordering and RockDrumKitDefinition validation, then a
greedy allocation and an independent exhaustive reference. Each fixture names
reachable limbs per event, any compulsory limb and the interval occupied.
RH and LH mean right and left hand, RF and LF mean right and left foot.
P2-RH belongs to an additional prepared player. The authored interval starts
at the event's 24 kHz frame and excludes the free frame. It includes any hold,
transfer and recovery. Natural voice tails do not consume limbs.

The reference enumerates the Cartesian product for each ordered prefix and
tests interval overlap on every pair sharing a limb. A conflict identifies
the event at which the prefix first has no valid assignment. Missing reach
information yields unknown. The greedy control takes the first available
eligible limb in declared order, right before left.

**Decision frozen before intervention.** Require exact agreement on every
assignment, explicit constraint, first conflict and unknown, with no event
changes across block widths 1, 127, 512 and 4096 frames. Require at least one
event-valid conflict and recovery of the greedy miss on the restricted snare.

## Intervention and results

The [planner](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_limb_trial.py) keeps every viable
prefix with its own limb availability map. It discards a prefix as soon as
the next event cannot extend it. Availability persists across absolute-frame
blocks. The study stops if the frontier exceeds 4096 allocations.

| Fixture | Greedy | Planner and exhaustive reference |
|---|---|---|
| Snare, ride, kick and hat closure together | Feasible | Two possible hand orders |
| Add floor tom | Conflict | Conflict on tom |
| Also permit a second player's prepared hand | Feasible | Two allocations |
| Hold crash choke while ride and snare arrive at frame 2399 | Conflict | Snare blocked |
| Move that pair to frame 2400 | Feasible | Left hand free exactly at contact |
| Snare followed by right-only ride at frame 1000 | Conflict | Left snare, right ride |
| Pin that snare to right hand | Conflict | Ride blocked until frame 2880 |
| Pin that snare to left hand | Feasible | Pin preserved |
| Left foot maintaining hat closure and needed for second kick | Conflict | Second pedal blocked |
| Locking clutch frees foot by frame 960 | Feasible | Transfer completes at second kick |
| Pin tom to unreachable left hand | Conflict | Pin preserved, no repair |
| Tom layout missing | Unknown | Unknown |

All 48 comparisons matched. Greedy missed one of six feasible cases. The
planner recovered that case without moving a strike. The 2880-frame interval
is an input here. Geometry, acceleration, grip, rebound, timing variability
and measured human performance remain untested. This is an opt-in assignment
diagnostic using authored Submediant cases and no external data.

## Replay

Use fresh output paths. Reports record source hashes, inputs, ordered event
IDs, occupied intervals, assignments and per-case changes. A baseline replay
mismatch stops the trial as inconclusive.

```sh
luthier limb-study --output build/luthier2/MOVE01/baseline.json
luthier limb-study --baseline build/luthier2/MOVE01/baseline.json --output build/luthier2/MOVE01/trial.json
```

| Report | SHA-256 |
|---|---|
| Baseline | `11bbd983b491bc660d6dec1f47bd96926fe3f7633ecf25d69ca37341ba955398` |
| Trial | `cb1844b5de446f9646be643c2fabc5f6e67bd978350cbc7b6ac8c56d8ed6faee` |

[Tests](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/tests/test_luthier_limb.py) cover the native command, an injected
first-fit failure, release boundaries, compulsory limbs and tampered evidence.
