# HIT04 — Unison transfer through a shared loss port

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Verified for two passive coordinates.** When only one wire started moving, the initially silent wire held 22.39% of the remaining mechanical energy after 150 ms at exact unison and 21.96% with 0.7 Hz detuning. With the bridge disconnected its energy stayed exactly zero in both cases.

[Pajupilli](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/piano.h#L2) motivated shared motion and [PMS](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/piano.rs#L1036) motivated separating common decay from aftersound. All parameters and equations here are local. This is an independent numerical agreement test. The native [piano](../../src/submediant/piano_action.py) sums wire drives without an equivalent measurement of these two post-impact coordinates.

## Frozen experiment

The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_unison_study.py) compares two independent wires and an analytical passive target. Expect a shared bridge to remove energy faster from common motion and to transfer some motion to the idle wire. Require receiver fraction within 0.01 of target and closer than the independent control when connected. Require both decay rates within 5%, bridge dissipation within 0.001 of initial energy, no step gain above 1e−10 of initial energy and a silent detached receiver.

* Start at zero displacement. Each 3 g mode has free amplitude decay 1.5 per second. Tune the first to 220 Hz, the second to 220 or 220.7 Hz. Drive with initial velocities (1, 1) and (1, −1) divided by √2, then (1, 0), all in m/s. Each launch has 1.5 mJ of energy.
* A 0.024 N s/m shared resistance opposes the sum of the two velocities on each wire. Set resistance to zero for both disconnected controls. Solve the continuous system by eigenvectors in frequency-scaled displacement and physical velocity. Integrate the bridge power analytically over all pairs of complex exponents.
* Measure effective amplitude decay as −log(Efinal/Einitial)/(2 × 0.15 s) on common and opposing launches. This windowed energy measure differs slightly from a pole decay rate. Before freezing, its exact-unison unit check accepted 0.1% finite-window error. The reference common rate was 9.499776 per second against the 9.5 pole rate.

After freezing, the [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_unison_trial.py) assembled native MechanicalSystem matrices and advanced all three launches using BridgeSolver at 24 kHz. Integrate bridge power by trapezoids.

| Detuning (Hz) | Common rate (/s) | Opposing rate (/s) | Bridge loss on opposing launch (mJ) |
|---|---|---|---|
| 0 | 9.500 | 1.500 | <1e−20 |
| 0.7 | 8.813 | 1.631 | 0.04167 |

Worst bridge work discrepancy was below 2.03e−7 of input. Both rates matched within 3e−12 relative and energy decreased each step. An injected disconnected control failed both connected cases.

Retest when an instrument exposes simultaneous per-wire bridge velocities and a moving board during release. The pure resistance cannot return stored board energy or explain polarization and duplex coupling. Keep this passive limit as a separate regression.

## Replay

Use fresh paths. The native study uses LuthierConfig and leaves equipment playback unchanged.

```sh
python scripts/instrument_study.py luthier unison-study --output build/luthier2/HIT04/before.json
python scripts/instrument_study.py luthier unison-study --baseline build/luthier2/HIT04/before.json --output build/luthier2/HIT04/after.json
```

Baseline SHA-256 `333d201883668fabd0f27c5252a503b6a4534c9fc168799b7a7e3685b3538d6c`. Paired SHA-256 `4634f347744377750cb2ff3e787e59c38e892b90b5c39b92bd9f15b330017aa2`.
