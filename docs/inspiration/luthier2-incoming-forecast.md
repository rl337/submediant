# RE29 and RE30 · Can the incoming flute wave predict attack time?

## Preregistration

Follow [RE25 and RE26](luthier2-joint-forecast.md) exactly, retaining
each control, error threshold, training group, fitting method, clock
and decision rule. Replace net pressure only in the intervention by
the incoming pressure at the footward face from the causal curvature
separator in [RE32](luthier2-wave-retry.md), with the matched
measurement interval qualified by RE39. Require the new median 10%
absolute error to beat net pressure strictly as an additional gate.
Rotate within ramp, aim and experiment. Freeze the previous predictors
on these same observations before computing the new forecasts.
The project is [Pajupilli 066976b](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/flute.cc#L788-L813)
(Apache-2.0). Preserve the sign toward the player as incoming.

* RE29 uses log incoming amplitude growth. Fresh seeds 1701–1764
  at 18.875 ms plus 8 ms times 0 through 4. Compare both aims.
* RE30 uses return phase relative to jet turbulence. Fresh seeds
  1801–1864 at 16.375 ms plus 8 ms times 0 through 5. Compare
  both aims fresh and pooled with XA22, RE12, RE13, RE14, RE15
  and RE19. Exclude RE18, RE25, RE26 and RE29 from this pool.

Keep the same 3530 historical attacks. Recapture exactly their first
288 ticks, using the immutable historical targets, and all 1408 new
300 ms attacks. Require identical process repeats. Check dry and hiss
pairs and compare a direct incoming projection with the six-window
fit, preserving the 1e−10 physical, 1e−8 phase and scaled growth
limits, 1e−12 floors, 1e−6 swapped-jet separation and positive
margins. Compare the C++ four-tap calculation against the injected
separator on every captured raw prefix to 1e−10 Pa before reducing.
Any invalid capture stops scoring. Only complete RE30 success can
release RE11.
