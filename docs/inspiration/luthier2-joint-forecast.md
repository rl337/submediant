# RE25 and RE26 — Can the bore improve flute attack forecasts?

## Frozen design on d4a8290

Keep the [RE18 and RE19 protocol](luthier2-jet-phase.md) and
[XA25 observation plane](luthier2-bore-return.md). Use only intact
Pajupilli 066976b attacks at 48 kHz, 500 Pa, a 6 mm edge and all holes
open. Fit each aim (0 or 100 µm) independently on historical data.
Use only the first 288 frames of turbulence and net bore contribution
at 1310 Hz. No playback changes, no fitting on new targets.

* RE25 predicts that log pressure amplitude growth (last 144 frames
  divided by first 144) beats log jet amplitude. Keep RE18's within-ramp
  least squares, zero penalty and training log-ramp trend on RE07, RE09
  and XA22. Use seeds 1501–1564 at 18.75, 26.75, 34.75, 42.75 and
  50.75 ms. Removing the within-ramp correction gives the ramp-only
  RE12 clock with its original training offset.
* RE26 predicts that cosine and sine of pressure lead relative to the
  jet beat the signed jet components. Keep RE19's within-ramp ridge
  penalty one and training mean on XA20, RE07 and RE09. Use seeds
  1601–1664 at 16.25, 24.25, 32.25, 40.25, 48.25 and 56.25 ms.
  Also pool these with XA22, RE12, RE13, RE14, RE15 and RE19.
  Exclude RE18 and RE25.

Require two identical process captures. Retain all 3,530 historical
attacks and all 1,408 fresh attacks. Verify the pressure balance and
direct projections within 1e−10 in Pa and m/s, circular phase and
scaled growth within 1e−8 as in XA25. Reject unresolved inputs at
the 1e−12 amplitude floors. Require rotated jet error above 1e−6 m/s,
positive margin to every 5%, 10% and 20% pressure, dry output and
hiss-on onset bracket, and no overlap of training and held seeds
or ramp durations. Rotate paired observations by one seed within
each grid, aim and ramp. Never rotate targets.

Score each aim and required pool on unrounded absolute dry onset
errors. Require median 10% error at most 96 frames, over two frames
better than output interpolation and strictly below RE07, the
original RE14 or RE15 correction and the RE18 or RE19 replacement.
Beat unchanged and shuffled by over two frames for RE25 and strictly
for RE26. RE25 must also beat equally centered output by over two
frames. The median across pooled 5% and 20% errors may exceed output
by at most two frames. RE25 applies that guard to centered output
and unchanged too. Any failed gate refutes that study. Invalid evidence
stops scoring. One fit per aim and study. No tuning after capture.
Only full RE26 success can release RE11.

## Results

**Both refuted.** The pressure growth estimate lost to assigning the
next seed's reading at both aims. Relative phase improved on the
signed jet alone everywhere but lost to rotated observations in both
pools. Keep RE11 blocked. No playback or player timing claim follows.

Median absolute error at the 10% dry crossing in ms, lower is better.
Each row uses identical targets across columns. Broadband and modal
are the older jet predictors. The ramp column removes the correction.

| Trial | Aim µm | Set | n | Output | Matched | Lag | Ramp | Broadband | Modal | Rotated | Paired | Paired − modal |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| RE25 | 0 | Fresh | 320 | 1.4430 | 1.5132 | 1.5047 | 1.2526 | 1.2284 | 1.2397 | 1.2362 | 1.2999 | +0.0602 |
| RE25 | 100 | Fresh | 320 | 1.3911 | 1.3906 | 1.4584 | 1.2384 | 1.2695 | 1.2283 | 1.2530 | 1.2542 | +0.0259 |
| RE26 | 0 | Fresh | 384 | 1.7248 | 1.7248 | 1.7206 | 1.6256 | 1.8436 | 1.6702 | 1.6425 | 1.6307 | −0.0395 |
| RE26 | 100 | Fresh | 384 | 1.5722 | 1.5722 | 1.6271 | 1.5782 | 1.8184 | 1.6372 | 1.5719 | 1.5714 | −0.0658 |
| RE26 | 0 | Pool | 1774 | 1.6116 | 1.6116 | 1.6348 | 1.6971 | 1.7987 | 1.7451 | 1.6684 | 1.6926 | −0.0525 |
| RE26 | 100 | Pool | 1774 | 1.5150 | 1.5150 | 1.5780 | 1.6297 | 1.7862 | 1.7193 | 1.6133 | 1.6329 | −0.0864 |

Deltas use the displayed medians. The pool includes fresh attacks.
RE25 also lost to broadband at 0 µm and exceeded the secondary ramp
guard at both aims (1.4818 vs 1.3631 and 1.5014 vs 1.3691 ms).
Fresh RE26 lost to the ramp at 0 µm and missed the two-frame gain
over output at 100 µm. Both pools lost to output and lag. At 100 µm
the pool also lost to the ramp. All RE26 secondary guards passed.
A separate least squares solve using direct reference ratios and
phasors with explicit ridge rows reproduced all six paired medians
to 0.0001 ms. This checks arithmetic on the same data.

The net pressure mixes waves moving in both directions. XA26 asks
whether they can be separated reliably before onset. Only then test
incoming growth and phase on unused attacks against these controls.

## Replay

[Design](https://github.com/rl337/submediant/commit/6a1437fb8f36f5fcc4dbf73c49dafcf605d887c3)
preceded capture. The [baseline revision](https://github.com/rl337/submediant/tree/5b9ef84d59f9d2d35489c667ca322d01744a5d8a/scripts/joint)
preserves the measurement host, inputs generator and six unchanged
forecasts before the [intervention](https://github.com/rl337/submediant/commit/872af78a589814a0e584dd7bf58e907b1e18dc44).
At that baseline with PJ pointing to a clean checkout of
[Pajupilli](https://github.com/jyrkialakuijala/pajupilli/tree/066976b4340ef19eb4c53dccdb098b36f41644bf)
(Apache-2.0), use Linux and GCC with the repository Python environment.

```sh
mkdir -p build/joint
python scripts/joint/keys.py >build/joint/keys
bash scripts/joint/probe.sh build/joint/replay build/joint/keys
cmp build/joint/replay/observations.json tests/fixtures/wind/re25-re26-pajupilli.json
PYTHONPATH=src:tests OPENBLAS_NUM_THREADS=1 python scripts/joint/baseline.py
```

Two processes produced identical numerical fixtures with SHA-256
`379974abb8864cc9be73b6ab0627169e24ed3831fe807d495aaaf6f8d7bb4864`.
All historical jet moments and direct coefficients matched. Fresh
prefixes ended at least 221 frames before the earliest onset bracket.
Pressure balance error stayed below 1.2e−15 Pa. Both stories check the
pre-change medians and signed residual digests alongside the trial.
Run `PYTHONPATH=src:tests python -m unittest test_acceptance_stages test_feedback_forecast`
at the intervention revision. The external host is unnecessary for replay.
