# XA36 · When is a flute timing estimate usable?

## Registration at 5cf6bce

[XA33](luthier2-jet-timing.md) always returns the strongest match, even
when there is no single credible time or pitch. Test whether a rejection
rule can separate identifiable sweeps from five confounds while leaving
every estimate intact. This is a test of selective reporting. It cannot
establish a physical propagation delay on real attacks.

Use the unchanged [timing search](../../src/submediant/jet_timing.py) on
288 frames at 48 kHz. Compare the signed correlation over 256 frames
at lags 0 to 32. Use the same 910 to 1710 Hz grid every 10 Hz for the
two 128-frame halves of the aligned pressure. The fixed clock is 1310 Hz.
Freeze the lag, correlation rounded to nine decimals and both carriers
for every case. Count each unfiltered estimate as reported.

[Controls](../../tests/acceptance/jetquality.py) use a unit cosine swept
through 1310 Hz at frame 127.5 with slope ±1.5 Hz per frame. The jet
has independent Gaussian noise of standard deviation .04. Pressure
is a delayed copy of the clean signal plus its own .04 noise, scaled
together by .3. Cross lags 4, 13 and 26 with both slopes and each seed.
Draw phase and noise from the recorded NumPy generator sequence.
Each trial has a clear sweep and five adverse variants.

| Variant | Change | Required warning |
|---|---|---|
| Weak | Pressure noise rises to 2 before scaling | Correlation below .70 |
| Periodic | 1600 Hz at lag 1 has the same clean match at 31 | Best correlation exceeds the best rival ≥4 frames away by less than .05 |
| Double | Two equal components at 1125 and 1500 Hz | Either half loses less than 20% of fitted energy at the best rival ≥200 Hz away |
| Edge | Lag 0 on falling or 32 on rising sweeps | Lag at a bound |
| Outside | Sweep center raised to 1850 Hz | Either frequency at a bound |

Flag any such warning. The separations exclude close neighbors of a
broad maximum. The margins are operational choices, with no probability
interpretation. Calibration seeds 3 and 11 gave clear correlations
above .996, lag margins above .218 and energy margins above .611.
Weak correlations stayed below .421, periodic lag margins below .001
and double energy margins below .094. Freeze all criteria before
opening seeds 7, 13 and 19. Stop after those 108 reserved pairs and
the eight existing development prefixes. Require all 18 clear sweeps
retained, exact delay and both midpoint errors below 20 Hz per clear
case. Require zero of 90 adverse cases accepted, each with its named
warning, and unchanged snapshots throughout. An edge is deliberately
excluded even when the fitted value happens to be correct.

Report coverage by aim and ramp for both development seeds independently
of the synthetic verdict. Use only the [XA33 prefixes](luthier2-jet-timing.md#replay)
from [Pajupilli 066976b](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/flute.cc#L788-L813)
(Apache-2.0, SHA-256 of stored prefixes
`99461320026561b50b0764686ab84f225733ece0fc2744fd33ad89488aa5b04b`).
Leave forecast holdouts and previous verdicts untouched.

## Result

**Verified on reserved synthetic controls** · `taloneth_jet_quality`.
The [unfiltered measurements](https://github.com/rl337/submediant/blob/f2ec3eae3f3bc55819070fece36a9f87383b249d/tests/fixtures/jetquality/readings.json)
list role, lag in frames, signed correlation and the two frequencies in Hz
in generator order, followed by development observations in XA33 order.
[JetQuality](../../src/submediant/jet_quality.py) preserved all 116 rows.
The change was entirely in which rows it reported as usable.

| Reserved role | Unfiltered | Accepted | Delta | Named warnings |
|---|---:|---:|---:|---:|
| Clear | 18 | 18 | 0 | — |
| Weak | 18 | 0 | −18 | 18 |
| Periodic | 18 | 0 | −18 | 18 |
| Double | 18 | 0 | −18 | 18 |
| Edge | 18 | 0 | −18 | 18 |
| Outside | 18 | 0 | −18 | 18 |

False acceptance fell from 90/90 to 0/90. Clear coverage stayed at
18/18, with maximum errors of 0 frames and 6 Hz before and after.
Overall coverage fell from 108/108 to 18/108. These deliberately
balanced groups do not estimate the prevalence of bad measurements.

| Aim µm | Ramp ms | Reported before | Accepted after | Weak | Pitch bound | Lag rival | Pitch rival |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 8 | 2 | 0 | 2 | 2 | 0 | 1 |
| 0 | 32 | 2 | 0 | 2 | 2 | 2 | 1 |
| 100 | 8 | 2 | 0 | 2 | 2 | 0 | 1 |
| 100 | 32 | 2 | 0 | 2 | 2 | 2 | 1 |

Warnings overlap. No development attack supplied a usable reading.
The short window and narrow frequency range may exclude valid matches.
Without independent timing truth, the rejection rate cannot measure
accuracy on these prefixes. Test alternative measurements and require
usable coverage in [XA37](luthier2-plan.md) before considering forecasts.

## Replay

Run `PYTHONPATH=src:tests python -m acceptance run taloneth_jet_quality`
and `PYTHONPATH=src:tests python -m unittest test_jet_quality test_jet_timing test_wind_feedback`.
The checks include calibration replay, an injected unconditional reporter,
independent timing controls, invalid search spans and fresh instances.
