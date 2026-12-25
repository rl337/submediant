# HIT07 — Can a tom excite neighboring snare wires?

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Verified for a unilateral wire contact and a passive link.** With only the tom struck, both wire settings began to contact the head after 1.146 ms. Removing the link left the wire exactly at rest. The independent solution and the fixed-step model agreed on every sampled onset and duty fraction.

[Pajupilli](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/snare.h) motivated separate wire motion. [PMS](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/drums.rs#L807) motivated sympathetic buzz and one-sided force. Inputs and algorithms are local. This tests mechanical contact only. The prepared kit layers do not expose a comparable wire force.

## Frozen design

The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_snare_study.py) represents each head by a single effective coordinate. Start at rest except for 0.6 m/s on one head. The tom is 40 g at 140 Hz, the snare head 30 g at 180 Hz and the wire 2 g at 230 or 350 Hz. All have a velocity loss coefficient per unit mass of 24 per second. The wire begins 25 µm clear. When the head overtakes the wire by more than this amount, apply 4000 N/m times the excess to the wire and the opposite force to the head. Test a direct strike in isolation, an isolated tom strike and a tom strike with a 6000 N/m spring between heads.

Freeze an isolated control and independent adaptive DOP853 reference with maximum steps of 200 and 100 µs. Reject reference changes above 50 µs in first positive contact or 0.002 in contact fraction. Observe both at 96 kHz for 40 ms. Integrate absolute wire power to avoid hiding a work exchange by cancellation. The [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_snare_trial.py) uses fixed-step centered differences at 96 kHz. Require every active onset within 1 ms, contact fraction within 0.05 and positive absolute work. A disconnected tom must produce zero wire motion, work and contact.

| Wire (Hz) | Drive | Onset (ms) | Contact fraction | Absolute work (mJ) |
|---|---|---|---|---|
| 230 | Direct | 0.052 | 0.3646 | 1.293 |
| 230 | Isolated tom | None | 0 | 0 |
| 230 | Connected tom | 1.146 | 0.3000 | 0.143 |
| 350 | Direct | 0.052 | 0.5388 | 5.384 |
| 350 | Isolated tom | None | 0 | 0 |
| 350 | Connected tom | 1.146 | 0.4685 | 0.534 |

The injected open-link control failed both connected cases. Revisit once shell and air paths are separately measurable and a distributed wire bed can resolve spatial contact. Use a matched tom impulse and mute each path independently. Rim and brush excitation, velocity sweeps and real wire measurements remain open.

## Replay

```sh
python scripts/instrument_study.py luthier snare-study --output build/luthier2/HIT07/before.json
python scripts/instrument_study.py luthier snare-study --baseline build/luthier2/HIT07/before.json --output build/luthier2/HIT07/after.json
```

Baseline SHA-256 `6bbdfcf59f05931c0a781bac27a0d5055eea3bb18f80f1ff75205aec53770de9`. Paired SHA-256 `afb1063a6ab5d7b4f0c468f9d665d4e4ecd875a133add30941ccacb93521f82f`.
