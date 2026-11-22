# Cello implementation review and evidence

The implementation input was main 97056d4 plus the bowed-family research branch
at the commit pinned in `src/submediant/data/bowed/cello-v1.json`. An architectural
advisor reviewed the proposal before implementation and the final design after
implementation. Its final advice was explicitly advisory rather than a source
inspection. A separate fresh-context reviewer independently read the source and
ran focused tests; it had no author chat and made no edits.

The source-review manifest included BOW-01–04, the cello design, bowed equipment,
performance, DSP and phrase modules, shared equipment/studio/planning/score
integration, the profile asset, study song/binding/studio and focused tests.
The research inputs were the two bowed-family handoffs and the family/voice/bow
control examples on the research branch. Final media acceptance was performed
by the primary agent separately.

All findings were accepted and resolved:

- **P2 invalid frequency knots:** negative/infinite knots could reach logarithms
  and produce NaN audio. Profile knots now require finite positive bounded values.
- **P2 mutable evidence:** nested source-pin lists remained mutable inside a
  frozen profile. Inner pairs are now defensively frozen; paths/digest syntax and
  source-commit syntax are validated.
- **P2 frame-empty phrase:** positive beat spans could quantize to zero frames.
  Validation now rejects empty spans after absolute clock conversion.
- **P2 outgoing controls:** incoming velocity/envelope was applied to the old
  side of a 9 ms handoff. Each side now evaluates its own excitation; authored
  outgoing endpoint pitch/color/envelope survive the handoff.
- **P2 editorial-scope leak:** holding interpreted controls could extend an old
  phrase into the handoff. Editorial contributions are now re-evaluated at current
  absolute frames, separately from authored endpoint controls. A color-only
  boundary regression is bitwise equal to the no-phrase signal after the boundary.
- **Local partition edge:** the floating residual of cos(pi/2) left tiny outgoing
  contributions after the handoff. The finite weights now terminate exactly.

Independent follow-up found no further material issues; all 17 focused tests
passed. The primary agent added a modulated handoff/pizzicato partition regression;
all 18 focused tests and the full 290-test suite pass. The focused tests cover one-frame, odd and
default partitions; held-note scopes; explicit bend/vibrato precedence; crossings,
slurs and quiet incoming notes; double-stop constraints; deep freezing and invalid
profiles; real Config options reaching audio/identity; identical audio/video
resolution; unsupported guitar directions preserving WAV; and maximum 16-mode,
.65-second-T60 body cutoff below half a 16-bit PCM quantum for a unit impulse.

Complete CLI acceptance produced 1,487,260 samples (61.969167 seconds including
release/room), 744 frames at 12 fps and 28 actual signal observations. Decoded ALAC
is sample exact against the WAV. Master peak is .5203; the final 10 ms peak is
9.6e-16. AAC-LC playback is finite and non-silent. Nine timed proofs cover all
sections and final decay; visual inspection confirms the inherited wood skin,
parent/child groups, real connections and masking-tape title in the jewel case.
The final WAV SHA-256 is
`739a4562336fc6dfe8cea14b7e5de48f4cb0c4931d8ef7440feaf0df7cc96304`.

Fresh-process 8/60-second exports peaked at 118.8/122.4 MiB on macOS, separate from
the encoder. Each uses the fixed 8 MB signal cache; source scratch is bounded by
processing spans and state comprises phase/RNG, handoff snapshots and persistent
filter delays. These are observed process peaks including Python/SciPy, not hard
total-process ceilings. All rendered signals remain archived on disk as needed.

Cedar and Neon fixture WAV, configuration and render identities match source
commit 97056d4 exactly. Original Tumble/Mountain WAV pins and all 11 imported album
tracks pass. No generated recording, master or cache is checked in.

The [recording comparison](cello-reference-fit.json) supports only a modest
spectral-color adjustment: training harmonic MAE 6.583→6.150 dB and a separate
passage 7.007→6.754 dB, with the setting frozen before evaluation. New synthesis
seeds assess stochastic sensitivity, not independent recorded performers. This
is not a blinded perceptual evaluation, physical parameter identification, or
proof that editorial Awkward/GOAT interpretations match the reference player.


## Generic spectral-share analysis review

A separate fresh-context reviewer inspected `spectral_energy.py`,
`analyze_band_shares.py`, `test_spectral_energy.py`, SPC-01–04, and the integration
in `check_bowed_amplitude.py`, against main 97056d4 plus the uncommitted analysis
implementation. No recording-specific source or author chat was provided.

Both findings were accepted: P2 centered-window tail omission at large permitted
hops was resolved by limiting hops to half a window and testing a final-sample
impulse at the largest valid hop; P2 missing display aggregation metadata was
resolved with requested/effective duration, window count and final-bin count.
Additional tests cover unequal-energy weighting, interval extraction, truncated
PCM input and the feature-record limit. The tool remains independent of recorded
performances; source-specific inspection data remains under ignored build paths.

The independent reviewer inspected both fixes and reported no remaining findings.
Final validation ran 307 tests successfully (four skipped), including eleven
spectral tests. The explicit original-composition amplitude check reproduced the
pre-amplitude WAV pin and wrote both spectral reports. The comparison view's data
and geometry were checked offline; source, band and time controls were exercised
with a DOM test double. Browser appearance was not independently inspected.


## Original bowed-layer probe review

The source-review manifest was `scripts/check_bowed_layer_balance.py`,
`tests/test_bowed_layer_balance.py`, the runtime bowed DSP/equipment graph,
`docs/architecture/bowed-layer-balance.md`, and the generated 21-probe report and
matrix files. The independent reviewer had no author chat for this task and made
no edits. It recomputed all 21 phase summaries and checked waveform/spectral
reconstruction, gain placement, dry gain counterfactual scope and the actual
changed-gain rerender. No substantive correctness findings remained. Two minor
suggestions were accepted: exact requested/actual phase centers are now recorded,
and aggregation documentation distinguishes mean-square powers from summed
window values. Final follow-up confirmed both fixes and the documented values.

The full suite ran 311 tests successfully, with four skipped. Four new targeted
regressions cover cancellation/reinforcement, direct sample-mix gain predictions,
silence/below-gate ratios and tails, common gain invariance and actual probe
planning. Sample reconstruction error is at most 1.12e-16; spectral reconstruction
error at most 8.7e-18. Predicted dry powers match the doubled-layer-gain rerender
exactly. All 21 WAV hashes and current tool/source digests were verified. Generated
media and features remain ignored; no synthesis defaults or DSP were changed.

## Composed hierarchy implementation

The architectural advisor reviewed the plan before implementation and the
expanded tabletop-row fix separately. The source-review manifest included bowed
controls/plan/performance/equipment/DSP modules, shared audio lifecycle and port
contracts, Config wiring, composite/spooled execution, tabletop layout, the new
hierarchy/layout tests and compact oracle. No author chat was supplied with that
manifest and reviewers made no edits.

All three P2 findings were accepted and resolved: orphan crossings/dangling links
and mutable contours now fail validation; per-string execution sorts events
canonically; and physical occupancy checks include pizzicato and mixed excitation.
Regressions cover each reproduction. Final independent review found no remaining
material correctness issues. Minor documentation corrections distinguish adapter
articulation from the StringEvent record and fixed blend laws from transition
schedules. The example's escaped unsupported title separator was corrected in its
JSON before the final video was rebuilt and inspected.

The full suite runs 325 tests successfully (four skipped), including 12 hierarchy/
state and two tabletop-row tests. These cover the pre-extraction float64 oracle,
shared gestures with distinct double-stop pitches, value-based copied plans,
invalid controls/plans, independent color/contact effects, outgoing contact once,
1/127/4093-frame partitions, actual injected sources, single state advancement,
repeat-export isolation and disposal, plus FLOW/GRID/COLUMN/nested/hidden geometry.

The complete original minute reproduces WAV SHA-256
`55029d0c9312025e5e9cc0103652d29a93afde0f7d3823e5737498d45f7c283a`
and all 28 previous float64 signal hashes exactly; the graph now observes 40
signals. Flat amplitude still reproduces its historical full-minute WAV pin.
Full video acceptance confirms 1,487,260 samples, 744 frames, exact decoded ALAC,
real signals and finite/audible AAC playback with preserved tail. The original
control study has 239,260 samples (9.969167 seconds with tail), 120 video frames,
exact ALAC PCM and verified AAC playback. Its darkening note moves master 180 Hz
share from 28.90% early to 43.49% late, while 720 Hz moves 21.31% to 12.85%; these
are authored mixed-spectrum changes, not fitted physical bow parameters.

Commands: `python -m unittest discover -s tests`,
`python scripts/check_bowed_amplitude.py`, and
`python scripts/check_cello_study.py --output-dir build/bowed-hierarchy/full-study`.
The serialized control-study render command is in the implemented architecture
note. All generated media, proofs, hashes of full stems and caches remain ignored.

## Four automatic performance modes

The architectural advisor reviewed default-mode versus authored-direction
precedence before implementation. The user explicitly chose to preserve authored
controls in non-expressive mode. The implementation keeps PerformanceMode separate
from DirectionProfile and resolves mode behavior into numeric compiler data.

Independent source review covered phrase/mode definitions, bowed options/compiler
and DSP, session Config/CLI/identity propagation, mode tests and the original
comparison script/score. It found no substantive correctness issues. Suggested
partial-intensity and audio/video parity coverage was added, and final review
confirmed documentation and BOW-07 agree with the implementation.

The full suite runs 335 tests successfully with four skipped. Ten mode-specific
tests cover neutral fallback suppression, retained authored curves/velocity/
pressure/bends/vibrato, zero/partial/full phrase blending and ramp continuity,
shared clocks, 1/127/2048-frame partitions, Config calibration, mode identity,
real CLI rejection/selection and unsupported-family audio/traces. A final focused
rerun after CLI compatibility cleanup passes all ten tests.

`python scripts/check_performance_modes.py --video` renders identical original,
unmarked music in all four modes: each is 205,660 samples (8.569167 seconds with
tail), with 103 frames. All four have distinct WAVs, audio-only and video WAVs
match, decoded lossless audio is sample exact, and AAC playback is finite and
audible with matching duration. Normal matches an invocation with no mode flag;
the historical flat and current shaped full-minute WAV pins remain exact.
A non-expressive proof frame was visually inspected. Media/reports remain ignored.
