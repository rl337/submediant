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
