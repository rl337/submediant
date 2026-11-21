# Acoustic model and jazz experiment review

Independent review used fresh agent context without the author chat. Input state:
base `b6baa5c` plus the uncommitted implementation. Manifest: equipment EQP-18/20;
Dot's band-probe, validated-cymbal, validated-tom, learned-kick and optimized-snare
source/profile pairs; production percussion profiles/preparation/acoustics/models/
legacy/events/factory/config, AudioComponent lifecycle and equipment composition;
packaged coefficient data; focused regression tests; ensemble studio. Follow-up
added the jazz fitting script, preset, song/binding and acceptance test. No edits
were delegated. The primary agent owns all fixes and verification.

Findings and resolutions:

- **Accepted/P2 — preparation workspace undercount.** A 120000-frame membrane
  profile passed the 32 MiB estimate but reached 44.18 MB traced allocation; the
  stock tom also exceeded a 4 MiB configured limit. Replaced the uniform 32-array
  estimate with conservative 64-array membrane/32-array other estimates. Added
  both rejection regressions and overlapping-hit disk-ownership memory coverage.
  Independent follow-up confirmed both original reproducers are rejected.
- **Accepted/P2 — jazz test used unsupported PCM slicing.** Replaced
  `result.pcm[:]` with the supported `tobytes()` reader and an explicit NumPy
  signed 16-bit view. The default/fitted same-score comparison now executes.
- **Accepted/local — cleanup before playback.** Input declaration/lease setup
  occurred after owned state creation but outside its cleanup block. Moved setup
  inside `try/finally`, creating leases incrementally. A missing-input regression
  now checks private preparation cleanup. Independent follow-up found no new
  actionable issue and all 18 focused research/jazz/history tests passed.

Architect consultation approved the bounded preparation/default-v2 approach,
explicit v1 compatibility and joint-hat observation model. Its jazz advice
emphasized mixed-attack identifiability, gain coupling and unobserved tails.
Those limits are recorded in the [procedure](../../architecture/jazz-percussion-fitting.md).
The delivered experiment retains a single training seed and continuous search
followed by quantized validation; multi-seed fitting, quantized candidate caching
and context-filtered extraction remain future experiment improvements. The
held-out result was not used to retune. It is not presented as a physical fit,
a clean-stem evaluation or long-tail validation.
