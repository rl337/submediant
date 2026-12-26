# XA29 · Align pressure and flow observations

Preserve the [RE32 failure](luthier2-wave-retry.md). Freeze the
comparison on 3f4f4af. At 48 kHz and 1310 Hz use the same 288
flow samples and 289 spatial pressure pairs at half ticks, Courant
0.975. Superpose traveling cosines of unit outgoing and 0.3 returning
peak at the end, phases 0 and 0.4, 1.8 or −1.2 radians. Multiply
each by an exponential in its own traveling time with growth 0, 200
or 600 per second and reserve 350 and 900. Compare the independent
projection of pressure minus impedance-scaled flow with the true
finite-window incoming projection. Test temporal midpoint averaging
with the exact carrier correction for both spatial and temporal
averages. Require maximum angular error below 0.05 rad on every rate,
stationary below 1e−10 and lower worst error on the growing holdout
than the old unequal support. No fitted attack data.

If qualified, RE39 preserves every RE32 pulse and intact limit. Also
reserve seeds 37 and 43 at 12, 28 and 52 ms at both aims. Capture
twice. Use the same unaltered separator, independent matched reference
and original endpoints. Require all old onset scans identical,
positive lead, positive net work, pressure and flow reconstruction
within 1e−10 Pa and work balance within 1e−9 relative. Both incoming
phase and phase relative to outgoing must agree within 0.05 rad on
all attacks. No retuning. A miss keeps RE29 and RE30 blocked.

## XA29 verified for the specified carrier

The [pre-intervention programs and capture keys](https://github.com/rl337/submediant/tree/b3f7dbaf848fbbd4636dbe9171c665c3b211ca77/scripts/duct)
preserve the old projection in return_clock.py and its readings in old.
Worst errors on the two held growth rates were 0.008117 and 0.017304
radians. CarrierPressure averages each pair in space and then the
pressure observations on either side of each flow tick. Divide by
cos(π f / fs) cos(π f / (fs C)) with C the Courant number. The
correction is exact for the lossless stationary carrier. Growth still
introduces bias. Across 15 trials the stationary error stayed below
2e−15 rad and the worst held error was 0.003525 rad. Only use this
reference in a resolved band away from either interpolation null.

## RE39 verified on 32 intact attacks

Reuse the frozen [RE32 host](luthier2-wave-retry.md) with the same
[Apache-2.0 source](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/flute.cc#L788-L813)
and checksums. At the archive revision set PJ to that checkout and
run bash scripts/duct/probe.sh with an unused output directory then
scripts/duct/keys as arguments. Two processes reproduced
[the twelve fresh rows](../../tests/fixtures/wind/re39-pajupilli.json)
with SHA-256 fe8fc517bddb87b0af2866aaa7c7e2638075702d6cc12263714abe9191f15d9c.
Only the independent measurement changed. All 20 old scan triples
matched, every pulse passed, minimum lead was 96 ticks, all work was
footward and relative work error was below 3e−16. Maximum pressure
or scaled flow imbalance was below 9e−16 Pa.

| Maximum error in radians | Incoming | Relative to outgoing |
|---|---:|---:|
| Original reference on old attacks | 0.11312 | 0.09456 |
| Matched reference on old attacks | 0.00576 | 0.00479 |
| Matched reference on new attacks | 0.00975 | 0.00975 |

These rounded upper bounds show agreement between two measurements,
not ground truth on an instrument. The [two acceptance stages](../../tests/fixtures/acceptance/face_clock)
preserve the known-wave and intact controls. The result permits
[forecast trials](luthier2-incoming-forecast.md) without guaranteeing
that the return predicts when a player will sound a note.
