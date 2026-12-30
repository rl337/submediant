# Batch 35 · Piano impact and board forces

## Registration on 61827a2

Keep the [batch 34 comparisons](luthier2-piano-boundaries.md), including
their negative results. These are two independent numerical questions.

### RE63 · Missing inputs to the soundboard

A piano builder needs to know whether adding an action model could explain
the weak transfer of a key-specific board response. Preserve the ten RE55
targets and dry, R01 and direct-only baselines. Reserve keys 52 and 69 at
strikes 44 and 101 before adding any path. Use the same one-second host
settings. Check the ten output hashes and compare tapped and untapped
renders of the four new combinations. Stop on disagreement.

At the pinned Resonant Grand board record the played bridge impulse,
its local velocity and the three front support impulses. Accumulate
bearing exchange separately from the rail reaction, friction and
smoothed keybed contribution. Check that their sum reconstructs the
three front inputs within 1e−5 relative L2. Measure each front transfer
independently with a .001 N s impulse. Require response to a separate
signed excitation to agree within .001 relative L2. Use both groups of
front impulses as a **host-conditioned diagnostic**. Keep the native
bridge force, gain, sympathetic path and delay. Neither host output nor
host bridge force may enter the candidate. Compare bearing alone, rail
alone and both. Predict both together beat direct on every event with
at least 15% shape improvement over dry and no regression against R01.
Report full magnitude as well. No fitting or licensing change.

### RE62 · Point limit

A modeler comparing hammer footprints needs a point comparator that
cannot change with an arbitrary number of retained modes. Reproduce the
192–512 mode controls at 82 and 131 Hz, then compare a lossless fixed-end
traveling wave at .13 of a one-metre string with .008 kg/m linear density.
Use the direct characteristic impedance and signed returns from both ends.
Keep the 40 mm patches at 512 modes with and without memory. Match 5 mJ
signed work within 1 µJ. Require release by 8 ms, mechanical work balance
within 1 µJ and agreement of the point upper fraction within .1% between
384 and 768 kHz and against an independent continuous delay solve.
Retain the 3 dB reduction in modes 17–32, .05 mJ loop increase and 1%
rebound change. Report finite-basis deviations separately. No retuning.
