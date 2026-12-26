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
