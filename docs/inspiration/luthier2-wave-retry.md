# RE32 · Compensate staggered pressure sampling

Retain all [XA26 controls](luthier2-bore-waves.md) and add unseen
Gaussian widths 4, 8 and 12 samples. Use the same 288 ticks with
zero prior pressure and no lookahead beyond the measured step.
Test a causal curvature correction of the spatially averaged pressure.
Use the lossless wave equation to estimate the joint space and time
bias from the previous three pressure pairs and the current one.
Require every maximum pressure error ≤0.005 Pa, no shift of nonzero
peaks, reversed-flow errors above 0.5 Pa, and lower worst error than
the existing separator for each width. Stop on failure.

If those gates pass, observe intact 0 and 100 µm attacks at the footward
face using the [XA25 conditions](luthier2-bore-return.md), excluding
any diagnostic boundary edits. Require two identical external captures,
reproduced onset brackets, positive time margins, reconstructed local
pressure and flow terms within 1e−10 Pa and direction confirmed by the
sign of net pressure-flow work, within 1e−9 relative of the pressure
wave energy difference. Check an independent low-frequency phase
measurement of incoming versus outgoing motion by projecting the
staggered pressure and flow separately at 1310 Hz. Require agreement
within 0.05 rad between the corrected return and uncorrected narrowband
return for every attack. A disagreement leaves RE29 and RE30 blocked.
Only the synthetic controls can establish accuracy with known waves.
