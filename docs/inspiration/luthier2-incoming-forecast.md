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

## Results

**RE29 and RE30 both refuted.** Median absolute errors at 10% dry
onset in ms are below. The last column subtracts the displayed net
pressure median from the return median. Rotation assigns the next
seed's return feature within the same grid, aim and ramp.

| Trial | Aim µm | Set | n | Output | Matched | Lag | Ramp | Broadband jet | Modal jet | Net | Rotated | Return | Delta |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| RE29 | 0 | fresh | 320 | 1.5796 | 1.5226 | 1.6730 | 1.2709 | 1.2168 | 1.2456 | 1.2439 | 1.2332 | 1.2671 | +0.0232 |
| RE29 | 100 | fresh | 320 | 1.5056 | 1.4823 | 1.5984 | 1.2418 | 1.2261 | 1.2334 | 1.3006 | 1.2659 | 1.2271 | −0.0735 |
| RE30 | 0 | fresh | 384 | 1.4279 | 1.4279 | 1.3932 | 1.5911 | 1.7664 | 1.6444 | 1.6034 | 1.6232 | 1.8173 | +0.2139 |
| RE30 | 0 | pool | 1774 | 1.5388 | 1.5388 | 1.5696 | 1.6829 | 1.7850 | 1.7315 | 1.6822 | 1.9799 | 1.9326 | +0.2504 |
| RE30 | 100 | fresh | 384 | 1.3442 | 1.3442 | 1.3541 | 1.5665 | 1.7108 | 1.6330 | 1.5555 | 1.6418 | 1.7047 | +0.1492 |
| RE30 | 100 | pool | 1774 | 1.4784 | 1.4784 | 1.4956 | 1.6214 | 1.7568 | 1.6986 | 1.6249 | 1.9629 | 1.9653 | +0.3404 |

Growth improved the net control at 100 µm only. At that aim it narrowly
beat the rotated estimate, but by just 1.86 frames. Neither aim met the
two-frame improvements over rotation and the ramp or beat broadband
jet energy. Both growth secondary checks passed. Phase lost to lag,
net pressure, modal jet and output everywhere. The pooled 100 µm
secondary error also exceeded output by more than two frames
(1.6593 vs 1.5757 ms). The [executable comparisons](../../tests/fixtures/acceptance/incoming)
preserve every primary and secondary median, failure list, net test
and signed error digest. An independent least-squares solve on the
continuous projection targets with explicit ridge rows reproduced all
six return medians to 0.0001 ms. It tests arithmetic on the same data.

Keep RE11 blocked. A directional pressure measurement can agree with
its independent phase control and still provide a poor timing cue.
Before further forecasts, test how travel time and changes in carrier
frequency affect the measured lead using existing development attacks.
No scheduling or synthesis defaults changed.

## Replay

[Preregistration](https://github.com/rl337/submediant/commit/01f511ccdcf62a7c32c80f6007e2f711b8bc3ce7)
preceded the [paired controls](https://github.com/rl337/submediant/tree/06027db601fbe0a38377d38e3c6337121648ea0c/scripts/incoming)
and [intervention](https://github.com/rl337/submediant/tree/d4690141f51ac3be95c9d1baa4e8f551fcb035f8/scripts/incoming).
At the intervention revision with the [RE25 environment](luthier2-joint-forecast.md#replay)
and PJ set to the pinned Pajupilli checkout, use a fresh output directory.

```sh
export PYTHONPATH=src:tests OPENBLAS_NUM_THREADS=1
root=build/luthier2/incoming17
mkdir -p "$root"
python scripts/incoming/keys.py >"$root/keys"
bash scripts/incoming/probe.sh "$root/host" "$root/keys"
python scripts/incoming/reduce.py "$root"
cmp "$root/re29-re30-pajupilli.json" tests/fixtures/wind/re29-re30-pajupilli.json
python scripts/incoming/after.py
python scripts/incoming/verify.py
```

Both raw host files had SHA-256
`2953659a64cea6352236cbd5ff0d1b4e49a1184659587ee0220936803b5689e3`.
The reduced observations have SHA-256
`7a001f756681e6301dfddd0ac904248df80bbf9ee4ee9636839e76572098da4f`.
Maximum raw return discrepancy was 2.23e−16 Pa, pressure balance
error below 1.12e−15 Pa, physical projection error below 7.64e−16 in
each channel's units and phase and scaled growth errors below 4e−14.
Minimum swapped separation exceeded 4.83e−5 m/s. Margins were at least
196 frames on fresh data and 76 overall. The two stories replay from
reduced moments without executing external code. The pinned host is
required to repeat the raw separator comparison.
