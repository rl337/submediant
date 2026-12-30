# Batch 34 · Piano bridge, receiver and hammer limits

## Registration at 391d71b

Keep the [batch 33 cases and gates](luthier2-piano-retries.md) and one
BLAS thread. Measure the unchanged comparators first. No tuning or promotion.

* RE59. Test whether the failed width prediction survives a better resolved
  contact. Reproduce 192 modes then use 256, 384 and 512 at 82 and 131 Hz
  with independent DOP853 launches and 128-node spatial integration.
  Require less than .1% relative change in the modes 17–32 energy fraction
  at both last steps, including point loading. Keep 384 and 768 kHz checks,
  work within 1 µJ of 5 mJ, separation by 8 ms, independent errors within
  .2 dB, .02 mJ and .01 m/s. Require a 3 dB drop at 40 mm, memory increase
  of .05 mJ and rebound change over 1%. Bound claims to the measured grids.
* RE57. Replace isolated residue ranking with greedy deletion minimizing
  complex response loss including modal cross terms. At each of three
  deletions compare all remaining choices on every fourth frequency of
  the original integer grid, always relative to the full system at that
  pin count. Keep ten modes and linear 64 and nine pins. Score the whole
  grid and report the interleaved unused bins separately. Reserve receiver
  positions .46 and .84 alongside .91, .58 and .79 in all three registers.
  Require improvement against both previous selectors at 64 pins and both
  original pruning-dominates-thinning inequalities on every full sweep.
* RE55. Replace the native direct board response with the corresponding
  Resonant Grand bridge-to-left transfer. Capture local velocity, impulse,
  pressure and microphone simultaneously on the five relevant keys. Verify
  reproducible captures and compare convolution to direct independent
  prescribed drive on each key within 0.1% relative L2. Keep native string
  forces, global gain and sympathetic path fixed. No fitting or alignment
  to attacks. Repeat six original events and the four disjoint combinations.
  Require at least 15% shape error reduction over dry and no regression
  against R01 per event. Report magnitude separately. No inference about
  a complete bidirectionally coupled piano.
