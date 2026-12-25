# WIND05, P67a, P67b and RE01 — separate jet clocks before predicting attacks

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

[RE04](luthier2-envelope.md) used fixed excitation, offset probes and fresh external pressure measurements. Its group medians improved while 6 mm error increased. The RE01 verdict stands.

## Frozen questions

**RE01.** Keep [AIR02](luthier2-jet.md) refuted. Its six reversed edge pairs under two hiss settings informed the design. Use the unchanged 20 ms, 8 mm calibration. Before measuring fresh 12, 35 and 65 ms ramps × 6 and 10 mm × hiss 4 and 0, predict that a pressure-driven growth clock plus AIR02 transit reduces median absolute onset error by more than one 1 ms bin versus AIR02 transit alone in each hiss group, reverses all observed longer-edge-earlier pairs correctly, and adds no half-octave register misses. Count silence or missing attacks as inconclusive. Preserve all misses. Include the original ramps separately as development. Stop after one candidate.

Assume log-amplitude growth per millisecond proportional to normalized commanded pressure times edge distance divided by 8 mm, a proxy for greater jet amplification across a longer gap. Integrate from command start to a threshold fixed by calibration onset less transit. Add the unchanged measured half-ramp transit to that crossing. Predict the calibration peak for both clocks. This is a reduced growth hypothesis with prescribed pressure and speed, without acoustic register prediction.

**WIND05, P67a/b.** Use a separate impulse diagnostic at 48 kHz with jet delays 13 and 21 frames, passive round trips 37 and 53 frames, and normalized perturbations 0.2 and 0.8. Require measured first jet and passive return indices to follow their respective delays exactly regardless of perturbation. Require a pressure bypass echo immediately at the return and a through-drive echo one jet transit later. After normalization by returning pressure, bypass gain must stay within 1e−10 across levels while nonlinear gain changes by over 0.01. An observation-only membrane must change the output but leave internal pressure identical. Feeding the same membrane velocity back must change pressure and preserve the first arrival. Require peak differences above 1e−4 for both changes. Require each gate in every applicable cell. These are structural controls separate from the Pajupilli timing comparison.

## Decisions

**P67a and P67b verified.** In all eight cells the first pressure sample arrived after the prescribed jet delay. The bypass repeated after one bore round trip with gain 0.45, implying passive repetition frequencies of 1297.30 or 905.66 Hz. Feeding the return through the delayed hyperbolic tangent moved the echo by exactly the jet delay. Normalized gain fell from 0.44882 to 0.43707 across levels. These are impulse latencies and open-loop period estimates. They do not identify a playing register.

**WIND05 verified in the reduced model.** A unit-mass damped mode with stiffness 0.04 and damping 0.12 per normalized timestep added 0.1 times its velocity to the output. Returning negative 0.1 times its previous velocity to the pressure update changed peak pressure differences from zero to 0.01974 or 0.06640 without moving first arrival. Moving the output alone changed the observation by the same peak amounts. This isolates routing, without identifying a real dimo or establishing passivity. The injected bypass and observation-only control failed both feedback tests, leaving timing interpretation inconclusive under that substitution.

**RE01 refuted.** The new clock recovered the direction in all five non-tied validation pairs, but failed both accuracy gates. Both clocks predicted 1310 Hz and neither missed a register under the broad AIR02 tolerance. All 26 external attacks, including two calibration runs, yielded onsets. The 12 ms tie remains visible. The biggest discrepancy was the 65 ms attack, where the measured 10 mm edge led by 23 ms against 8.73 ms predicted. The two hiss conditions share the same geometry and are controls, not independent replicates.

| Ramps | Hiss | Transit median error (ms) | Growth median error (ms) | Observed longer-edge leads (ms) | Predicted leads (ms) |
|---|---|---|---|---|---|
| 5, 25, 50 development | 4 and 0 | 7.201 | 7.481 | 1, 3, 10 | 3.63, 4.97, 7.49 |
| 12, 35, 65 validation | 4 | 6.248 | 6.654 | 0, 4, 23 | 4.47, 6.03, 8.73 |
| 12, 35, 65 validation | 0 | 6.248 | 5.654 | 1, 6, 23 | 4.47, 6.03, 8.73 |

The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_jet_growth_study.py) reuses the AIR02 measured half-ramp speed, 0.175 convection fraction and 500 Pa command. The [trial](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_jet_growth_trial.py) uses no envelope extracted from the validation targets. The impulse diagnostic establishes available signal paths only. The timing clock does not solve those paths during attacks. A future test needs measured growth trajectories, repeatable turbulence seeds and a calibrated edge offset before collecting new ramps.

## Sources and replay

[Pajupilli at 066976b](https://github.com/jyrkialakuijala/pajupilli/tree/066976b4340ef19eb4c53dccdb098b36f41644bf) supplied the external scalar observations under the [AIR02 measurement procedure](luthier2-jet.md#reference-and-replay), including its 1 ms and 10 Hz bins. [Flute_DigitalWaveguide](luthier2-sources.md#flute_digitalwaveguide) motivated the two feedback paths and [Dizi Modeler](luthier2-sources.md#dizi-modeler) the output-only membrane control. Independent Submediant diagnostic equations only. No upstream solver is required at runtime. To regenerate the data on Linux with GCC 14.2 set PJ to the pinned checkout and run from the repository root.

```sh
mkdir -p build/luthier2/RE01
sed 's/{20, 5, 25, 50}/{20, 5, 25, 50, 12, 35, 65}/' scripts/luthier2_jet_reference.cc > build/luthier2/RE01/probe.cc
g++ -std=c++17 -O2 -ffunction-sections -fdata-sections -I"$PJ/src" build/luthier2/RE01/probe.cc "$PJ"/src/{flute,tube,bore,designs,instruments}.cc -Wl,--gc-sections -o build/luthier2/RE01/probe
env -i build/luthier2/RE01/probe | sha256sum
```

The CSV SHA-256 was `1a1bfa137799be1998b2c938823860c6324bf4a614e13f01471cf30a66e2343a`. Luthier reconstructs this fixture and verifies its digest before measurement.

```sh
python scripts/instrument_study.py luthier jet-growth-study --output build/luthier2/RE01/before.json
python scripts/instrument_study.py luthier jet-growth-study --baseline build/luthier2/RE01/before.json --output build/luthier2/RE01/after.json
```

Linux baseline SHA-256 `f2a140053767cd241fe904a87ef55442724249d9d060e5971783990ace69e98d`. Paired SHA-256 `a90afa60a1900c37ef90d307e3b1cccdac77454db923612f18d8e128f0d5aa79`. Replay paired reports within one environment.
