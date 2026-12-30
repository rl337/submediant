# RE60 · Separating a returning pulse from jet feedback

## Registration on 61827a2

A flute designer trying to predict the start of a note needs to know
when a wave actually returns toward the player. A peak in the response
to disturbing the jet may include the jet's own delay, reflected energy
and a new round of feedback. Use a known outgoing pressure pulse to time
the propagation alone before evaluating freely playing attacks.

* Reproduce [RE53](luthier2-jet-return.md) from the pinned development
  captures at both faces. Preserve the original unperturbed trace and
  both signs of the jet perturbation at frames 48 and 176. Require matching
  digests and original decisions. Keep 12 clear controls and 60 adverse
  controls with their specific warnings. No forecast attacks.
* Run Pajupilli's actual staggered bore step at 48 kHz on closed, uniform
  18 mm cylinders of 20 and 28 cells. Use unit Courant and disable only
  viscothermal loss in these cylinders. Apply a signed 1 Pa raised cosine
  over 12 frame intervals with peak at frame 6. Use a first-order absorbing
  source boundary with prescribed incident pressure. No jet. At faces
  +4 and +6 require outgoing and first same-sign reflection peaks
  within one sample and 5% of the analytically translated pulse for both
  signs. Require less than 5% leakage into the returning wave during launch
  and less than 5% after the first pulse has returned. A sign reversal or a
  delay error of four frames must fail.
* Repeat the pulse on copies of the actual loaded bore at frames 48
  and 176, including open holes, losses and each attack's coefficients.
  Clear only the copy's acoustic state and hold coefficients fixed, with
  no further jet input or feedback. Match outgoing time within one frame
  of propagation at .975 Courant and magnitude within 10%. Check both
  polarities. Require the strongest absolute return after launch to be a
  unique interior peak inside both 96 and 192 lag brackets from pulse
  center, stable within a frame at each face across signs, times and
  brackets. Require face +6 to precede +4 by one to three ticks.
* Restore live feedback on the original eight attacks. Require identical
  unperturbed taps. Count a reading only if frozen and active return
  times and measured lag at +6 agree within one frame and are strictly
  inside 0–32. Preserve every RE53 gate including the two directional
  tests, 288-frame support, .70 correlation, .05 lag margin and .20
  energy margin. Predict at least one usable reading per aim and ramp.
  Failure of a known lossless control makes the comparison inconclusive.
  Failure of timing or coverage after sound controls refutes usability.

## Results

**RE60 refuted for usable causal timing.** A matched pulse isolated a
repeatable return with the jet disabled. Its dominant peak at +6 occurred
56 frames after launch center (1.167 ms). The decision window ends at
32 frames (.667 ms). With free feedback, none of the eight development
attacks passed. Keep RE43 and RE44 behind a separately demonstrated timing
control. No held attack was read and no playback default changed.

### Lossless checks

For a tube of N cells the hard stop lies N−½ cells from the center of
pressure cell zero. Face +f sits f+½ cells away. The flow sample has
a half-tick offset. At unit Courant this puts the outgoing peak at frame
6+f+1 and the reflected peak at 6+2N−f−1. The 20 and 28 cell lengths
are 145.625 and 203.875 mm, at 349.5 m/s. All measured frame indices
agreed exactly for both pressure signs.

| Cells | Face | Outgoing frame | Return frame | Delay from launch center |
|---:|---:|---:|---:|---:|
| 20 | +4 | 11 | 41 | 35 |
| 20 | +6 | 13 | 39 | 33 |
| 28 | +4 | 11 | 57 | 51 |
| 28 | +6 | 13 | 55 | 49 |

All 16 peaks were within .000972 Pa of the expected signed ±1 Pa. The
largest opposite-direction signal during launch was .003065 Pa. The
largest post-return residual was .002094 Pa. Reversing polarity or
shifting by four frames failed the prescribed check at every peak.

### Loaded comparison

Snapshot the host coefficients at frame 48 or 176. The copy starts with
zero pressure, flow and loss history. It retains geometry, open tone holes
and instantaneous loss coefficients. The pressure source adds the prescribed
incident wave to an absorbing boundary for the residual. Advance the copy
with the host's bore step. The live host receives no change. Separate
incoming and outgoing pressure with the injected
[CurvatureSeparator](../../src/submediant/pressure_analysis.py) on both
the copy and the uninterrupted attack. The copy is a linearized propagation
control. It cannot model the jet's response to the returned disturbance.

At .975 Courant the worst outgoing peak magnitude error was 5.296%.
The launch ends at frame 12 at the source. Allowing for its passage
through face +6, search from frame 20 through 96 and 192 ticks after
the launch center. Across both signs, both times, all eight attacks and
both brackets, the peak stayed at lag 59 on +4 and 56 on +6. The wave
passed the distal face first as required. In an exploratory amplitude
check the largest +6 incoming signal after launch through lag 32 was
.01705 Pa versus .43849 Pa at the later peak. This comparison cannot
exclude an earlier weak reflection or separate it from local leakage.

The table shows lags in ticks on +6. The active columns use the original
signed jet perturbations, which include excitation as well as propagation.
The early slow-ramp value at 192 is censored. The fitted lag is the
correlation choice on the undisturbed attack. Each row covers both seeds,
17 and 29.

| Aim µm | Ramp ms | Frozen early / late | Active early / late | Fitted lag | Best absolute correlation | Accepted |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 8 | 56 / 56 | 141 / 63 | 0 | .29751 | 0/2 |
| 0 | 32 | 56 / 56 | 192 / 67 | 0 | .32020 | 0/2 |
| 100 | 8 | 56 / 56 | 141 / 63 | 0 | .29732 | 0/2 |
| 100 | 32 | 56 / 56 | 192 / 67 | 0 | .32016 | 0/2 |

The original unperturbed pressure, flow and jet samples matched exactly.
All clear delays were exact and the worst carrier error was 6 Hz. All
60 adverse cases retained their required warnings. No ambiguity, energy
or timing rule changed. Before using a weaker first reflection, test a
known early junction against otherwise identical uniform and loaded tubes
and require discrimination from the outgoing pulse itself.

## Replay

[Registration](https://github.com/rl337/submediant/commit/6cd14f4)
precedes the new measurements. Check out the
[replay revision e020b21](https://github.com/rl337/submediant/blob/e020b21/scripts/b35_jet.py)
and set PJ to the absolute path of the
[Apache-2.0 Pajupilli checkout](https://github.com/jyrkialakuijala/pajupilli/tree/066976b4340ef19eb4c53dccdb098b36f41644bf).
The replay verifies the Git blobs before instrumenting a temporary
[flute](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/flute.cc#L790-L815)
and using the original
[bore step](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/bore.cc#L256-L311).
Run on Linux x86-64 with GCC 14.2.0, Python 3.13.18 and the CI dependencies.
Use full history. An absent baseline directory regenerates all RE53
development captures. A new trial directory compiles and runs the probe
twice, checking byte identity. Repeating with those directories audits
both frozen records. The original source and pressure traces stay local.

```sh
export PYTHONPATH=src:tests OPENBLAS_NUM_THREADS=1
d=build/luthier2/jet35-replay
python scripts/b35_jet.py "$d/base" "$d/paired"
python -m unittest test_jet_timing test_jet_quality test_jet_search test_pressure_analysis test_wind_feedback
```

The three previous captures matched the [RE53 pins](luthier2-jet-return.md#replay).
All 12 focused tests passed. Local SHA-256 values follow.

| File | SHA-256 |
|---|---|
| bore.cc | `c0127ce28f617115b261f360cb6948851d14f682b9e65bd14a3885e0da0eae70` |
| flute.cc | `818f2a8ebf65de6202f2678851bc17ac6ec47b4c63455baf83ce4e67697e5c20` |
| Prior control and gate log | `2f1e4fafd0755952b8e3408e7e70f37e8edc7c354f302bd9d9147638afe36d88` |
| Signed pulse and live taps | `671c23c61203fb25a7072d74e3d592efbd525ddf51cbd4cb69ad3a167da68cd6` |
