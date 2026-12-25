# Playback fidelity, quantization and equipment reconstruction

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

## Frozen on f83f0a8

Use local synthesis only at 24 kHz. Build fresh EquipmentStudio sessions and render through the mono mixer, including tails. Measure monotonic build plus render time twice per setting, require deterministic waveforms and render identities within each setting, and retain both timings. Pair by resolved gestures and complete support. Use relative L2 error against each detailed signal or the difference between settings for an edit. No shifting, fitting, peak adjustment, best-run selection or playback promotion. Report reference-only energy percentile diagnostics on full-resolution PCM playback alongside time-domain errors. Distinct held-out controls test the same fixed reduction.

* **RE20.** Predict that the [CORE08](luthier2-playback-budget.md) reduction from 19 to 16 coordinates retains the 7 to 12 mm rib edit to within 25% at both the six-channel floating bridge response and device output, despite the PCM16 failure. Require less than 5% whole-signal error and less than 25% edit error at both floating taps and strictly more PCM16 edit error than floating device error in the original case. Keep the original MIDI 45 first string at velocity 0.45 and vary just velocity to 0.2 and 0.7. Sweep master quantization at 16, 20 and 24 signed bits, nearest-even rounding, no dither. Missing quantized changes are unobservable. Keep CORE08's PCM16 verdict separate.
* **CORE10.** Predict all three reductions preserve both PCM settings within 5% and the nonzero PCM edit within 25%, with every reduced build plus render ≤2 s. Require strictly smaller state budgets as specified below, and apply each limit separately to both controls for every family.
  * Native C5 piano at MIDI 60 and held-out 67, velocity 0.45. Change partial damping from 0.009 to 0.014. Keep 16 of 18 partial slots per wire.
  * Xylophone at MIDI 69 and held-out 76, velocity 0.45. Change hard rubber to rosewood. Keep 32 instead of 64 bits per prepared kernel sample after full pinned recipe validation.
  * Rock v2 kick and ride, strike velocity 0.45 and held-out 0.7. Change ride damping from 0 to 4/s. Keep 1024 instead of 2048 frames of modal scratch per dense plate chunk. Keep all modes, full tails and unchanged seeds.
* **CORE11.** Predict the native equipment decoder reconstructs directly defined cello (body gain 0.5 and 0.7), Cedar bass (neck tone 4 and 7), and rock v2 kick (pitch 0 and +2 semitones). Require identical typed definition, render, floating signal and WAV identities for direct and decoded sessions, with changed audio and render identity after each edit. No standalone model export is implied.

## Measurement

The [meter](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_playback_fidelity_study.py) times immutable definition creation through plan completion and the render call separately. The [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_playback_fidelity_trial.py) reproduces the original untimed evidence before comparison, checks the digest of the two saved timing runs and retains all per-setting deltas. Studio plans are fresh for every repeat. All measurements include the original devices' natural release or ringing. The 4800-frame score has one onset at frame 0 except the additional ride at frame 1200. CORE11 uses a single kick, bass on MIDI 28 and cello on MIDI 57 at bow pressure 0.6, string 4. Each is at velocity 0.45.

Errors below are percentages. A per-band diagnostic takes the largest static magnitude error across all defined reference-energy bands and both settings, using PCM16 divided by 32768. Timings exclude percentile analysis, evidence hashing by the meter and file publication. These Linux observations depend on system load and the fixed full-first evaluation order. State budgets describe local work or retained storage, without asserting process memory savings.

## RE20 verified at the floating taps

[CORE01](luthier2-preview.md) supplied the shared projection. As in [CORE08](luthier2-playback-budget.md), the bridge joins an existing dry signal. A session-local observer copies the six simultaneous bridge channels before the Cedar kernel. The other taps use the source and master output ports. At velocity 0.45, all four WAVs matched the original CORE08 recordings exactly. The floating bridge and device edit errors were 9.1595% and 7.0311% respectively at every velocity. Maximum whole-signal errors at these two taps were 0.073612% and 0.000021471%. In each case the device edit changed 7326 floating samples.

| Velocity | Worst band % | PCM16 changed samples, full / reduced | PCM16 edit % | PCM20 edit % | PCM24 edit % |
|---:|---:|---:|---:|---:|---:|
| 0.45 | 0.00253 | 3 / 2 | 57.735 | 28.241 | 30.433 |
| 0.20 | 0.00327 | 0 / 1 | Undefined | 30.429 | 29.670 |
| 0.70 | 0 | 3 / 3 | 0 | 24.066 | 28.112 |

The original PCM16 failure stands. At low velocity the full edit vanished after quantization, leaving a zero denominator. At high velocity the two edits hit exactly the same three PCM16 samples. The nonmonotonic errors illustrate how quantizing two nearly identical waveforms before subtraction can dominate this measurement even at 24 bits. A successful mechanical reduction on these controls says nothing about whether listeners would hear the rib change.

## CORE10 refuted on piano latency

Each time is median / maximum in milliseconds over four builds and renders (two runs at each setting). Family rows are independent. Signal errors use the worse of the two settings.

| Case | Worst band % | Signal % | Edit % | Full ms | Preview ms | Verdict |
|---|---:|---:|---:|---:|---:|---|
| Piano 60 | 0.732 | 0.1590 | 14.726 | 2089.72 / 2209.04 | 2114.96 / 2205.94 | Fail |
| Piano 67 | 0.715 | 0.1418 | 20.659 | 2059.04 / 2080.69 | 2123.22 / 2327.27 | Fail |
| Bars 69 | 0 | 0 | 0 | 112.57 / 133.90 | 109.89 / 112.26 | Pass |
| Bars 76 | 0 | 0 | 0 | 108.07 / 153.71 | 112.07 / 119.44 | Pass |
| Kit 0.45 | 0 | 0 | 0 | 738.25 / 1041.38 | 711.15 / 800.24 | Invalid control |
| Kit 0.70 | 0 | 0 | 0 | 663.47 / 1087.57 | 662.34 / 704.42 | Invalid control |

All eight reduced piano sessions exceeded two seconds, including 2079–2317 ms for rendering alone. Construction cost at most 13 ms. The partial count concerns available slots. A frequency cutoff may already remove some. Before testing another reduction, measure hammer contact, strings, sympathetic response and radiation separately, then counterbalance full and reduced order on both keys and further held-out gestures.

Bar kernel storage halved, with a small floating difference (edit error below 0.000011%) and identical PCM16. Full preparation and pin checks still ran. The original kit timings above compare two default renders.

**Kit correction.** In dec7828 the equipment skin configuration interrupted the registration chain. The budget came from a class constant. Observing DensePlateProfile during AcousticPreparation.render showed 2048 frames on both paths. Both render IDs matched in each pair. With cooperative registration and ShortPlateConfig, the same sessions used 2048 versus 1024 frames, with different render IDs and identical WAV bytes within each pair (velocities 0.45 and 0.70 crossed with damping 0 and 4). WAV digest prefixes were `7a743be438`, `e4e787f9ea`, `a62e96f87b` and `9c67a0e982`. This checks audio equality only. Repeat timing with verified settings in RE24. Full plate preparation still uses the same number of modes and samples. The tests establish neither reduced total work nor a general speedup.

## CORE11 verified for six equipment settings

Each direct and JSON-decoded pair had identical typed definitions, render identities, floating outputs and WAVs. Definition edits changed the render IDs and changed 13,809 PCM16 samples for cello, 5,747 for bass and 5,631 for drums. The [decoder](../../src/submediant/equipment_model.py) resolves the built-in equipment profiles. This verifies these native playback paths only. It cannot establish portability of custom physical profiles, standalone modeling request support or equivalence to a real instrument.

## Reproduction

The original run used Linux x86-64, Python 3.13.18 and NumPy 2.5.5. Use new report paths. Keep the original environment for paired replay. Timing changes affect the hashes and can change the timing verdict.

```sh
export OPENBLAS_NUM_THREADS=1
python scripts/instrument_study.py luthier playback-fidelity-study --help
python scripts/instrument_study.py luthier playback-fidelity-study --output build/luthier2/RE20/before.json
python scripts/instrument_study.py luthier playback-fidelity-study --baseline build/luthier2/RE20/before.json --output build/luthier2/RE20/after.json
```

* Detailed SHA-256 `9d03f9d0f1212e59558c1ea230c587c3507ad246032c6ba1aecf365611c62c2d`
* Paired SHA-256 `625ae0432a889d21cabe66325e899695b361618e8d33c195cc6c1b7adc9d5905`
