# XS01, XK30 and CORE12 — Which controls reach playback?

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

## Frozen on af8e8c6

This is an export and state-isolation test using local synthetic probes at 24 kHz. No fitting or external audio. Take one unchanged render per case before implementing interventions. Validate its replay against fresh instances, one whole call and a 1021-frame partition, including complete tails. After each intervention repeat that test, then replay the original on another fresh component. Require exact sample agreement for each partition and replay, finite nonzero output and unchanged snapshots for untouched models. Use SHA-256 of little-endian float64 samples. A changed response must differ by more than 1e−8 in peak absolute sample difference. No gain correction or timing alignment. Stop after one intervention per case.

* **XS01.** Change relative pluck position from 0.20 to 0.32 separately on the normalized physical guitar and reentrant ukulele. Both portable candidates must change after serializing and reloading. Require unchanged audio on the Cedar recipe candidate, native Cedar, simple electric, Cedar bass and solid wood bass. Use first-string notes with velocity 0.3 and duration 480 frames. Test the named factories individually.
* **XK30.** Test what a stored bar response can distinguish. Assume a dimensionless signed coefficient proportional to pickup weight divided by modal mass. Doubling mass at fixed weight must halve the one-mode response within 1e−12 absolute error. Doubling both must produce the same exported mode and samples. For the keyboard increase the one-way board mix from 0.2 to 0.4 without changing pole or wire data. Require changed playback and retained board settings. For Rock v2, author a hat closure at the second strike, exactly on a block boundary. Swapping the authored control and strike must preserve samples. Delaying the closure by one frame must preserve the earlier prefix and alter the response. Require the same tie priority on Rock v1 and preserve Pocket and Rock v1 audio exactly.
* **CORE12.** Check fresh creation, partitioning, deterministic replay and injection on these paths only. Require a substituted no-change implementation to fail both sensitivity checks. Keep the broader adoption audit open.

## Initial results and frozen follow-up

Both strict hypotheses were **refuted** on Linux. Whole and block outputs disagreed by up to 4.01e−18 on the ukulele, simple electric, solid wood bass and Rock v1. All comparisons rounded to identical PCM16 samples. Keyboard output was bit-identical but the iterator raised `Expected typed component state or legacy dictionary` after the final block. The original measurement recorded this completed-stream failure explicitly. Incomplete streams are invalid.

Original pre-fix SHA-256 values

* Unchanged `6310dbdef3efa9105f8f97f0db319c9b6683f11afbd62eb66deb699a3fc94fb1`
* Paired `067a8c52d70973f20264149ade92439f71d287481bd8f991dc18ec827003ee8f`

**RE16 and RE17.** Keep every original stimulus, sensitivity threshold and legacy replay check. RE16 revisits XK30 by explicitly owning the portable keyboard's render state. Require successful end-of-stream cleanup and exact preservation of original whole-signal and block hashes before and after the lifecycle fix. Also check cleanup and full playback on the basic, coupled and pedal variants. For RE16 and RE17 (XS01) repeat the partition test at 509 frames in addition to 1021. Require an absolute sample difference at most 1e−12 and identical nearest-integer PCM16 codes against the whole stream for every comparison at both sizes. The tolerance is a numerical guard well below half a PCM step and is independent of observed perceptual quality. Preserve strict results and test an injected broken intervention. No further retries.

## Results

**RE16 and RE17 verified on the declared probes.** The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_playback_coverage_study.py) resolves typed portable candidates after a JSON round trip. Equipment paths independently serialize, decode and resolve native device settings. Every whole render, fresh replay and partition uses newly constructed audio components. Composite devices use the same block graph executor as spooled equipment. The [intervention](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_playback_coverage_trial.py) exercises each isolated control. The [injected substitute](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/tests/test_luthier_playback_coverage.py) removed pluck, board and timing changes and refuted both refined hypotheses.

| Probe | Resolved path | Peak sample change |
|---|---|---:|
| Guitar, MIDI 40 | GuitarCandidateFactory → GuitarPhysicsBank | 0.00762315 |
| Reentrant ukulele, MIDI 67 | UkuleleFactory → string bank and body | 0.01063294 |
| Cedar recipe and simple electric, MIDI 40 | GuitarFactory → GuitarInstrument | 0 |
| Native Cedar, MIDI 41 | PhysicalCedarFactory → NativeCedar | 0 |
| Cedar bass and solid wood bass, MIDI 28 | GuitarFactory → GuitarInstrument | 0 |
| One-mode bar, MIDI 69, doubled mass | CandidateBarBank | 0.02486708 |
| Bar with matching pickup change | CandidateBarBank | 0 |
| Keyboard, MIDI 60 | CoupledStruckStringKeyboard | 0.00641237 |
| Pocket | DrumKitFactory → DrumKitInstrument | 0 |
| Rock v1 and v2 with swapped same-frame input | PercussionKitFactory → legacy or calibrated graph | 0 |
| Rock v2 with delayed closure | PercussionKitFactory → calibrated hat | 0.00530577 |

These [string controls](luthier2-review-strings.md#which-string-actually-plays) isolate a portable pluck setting. The Cedar release has its own profile. A project-wide change to the shared guitar compiler could still affect Cedar. The bar at 440 Hz uses one 60 ms decay and 0.2 ms contact. Its dimensionless weight changes from 0.2 to 0.1. The compensated case restores exactly the same snapshot. [The export](../../src/submediant/sonic_model.py) retains the reduced response only. Physical mass and mobility cannot be inferred from that response. The keyboard mixes a 240 Hz board mode with a 40 ms decay. The mix survives export. This is one-way radiation, with no evidence of a reciprocal reaction on the wire.

The kit controls use three Pocket voices and open and closed hi-hat strikes at frames 0 and 1021. Both versions placed the same-frame closure before the second strike regardless of input order. Delaying Rock v2 closure to 1022 preserved the prefix through frame 1020. Coverage concerns this hat gesture, without a claim about all pieces.

[Portable keyboards](../../src/submediant/struck_string_keyboard.py) and [pedal action](../../src/submediant/piano_action.py) now return an owned keyboard state that releases references to events or channels. Before the change all three [regression cases](../../tests/test_struck_string_keyboard_mechanics.py) raised after the final block. After the change all three completed with exact whole-output parity. All 12 original probes and 14 intervention rows retained their whole and 1021-frame hashes across the fix. Across both tested partitions the peak numerical error remained below 4.01e−18, and all nearest-integer PCM16 codes matched. The original strict verdicts remain in the paired report. Exact bit parity can depend on the numerical implementation.

## Replay

Use fresh paths. The native command replays the strict comparison on the corrected runtime and scores the refinements separately. The initial cleanup failure predates the state change and is recorded above. Old inputs and post-fix inputs have distinct measurement hashes.

```sh
python scripts/instrument_study.py luthier playback-coverage-study --help
python scripts/instrument_study.py luthier playback-coverage-study --output build/luthier2/XS01/final/before.json
python scripts/instrument_study.py luthier playback-coverage-study --baseline build/luthier2/XS01/final/before.json --output build/luthier2/XS01/final/after.json
```

Linux SHA-256

* Baseline `12a2da24daddedcf13ebbdd339393c5a184180f1b6f6dab1bf724814a18e0edb`
* Paired `0185cda743c1ea0642beac2d048d889f35011873bb67a0077ed3f9c045c1b355`
