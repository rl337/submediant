# Native effective ukulele

## UKU-01 — Explicit model and ownership

The native `ukulele` kind MUST own four reentrant strings in physical G4/C4/E4/A4
order and support frets 0–12. It MUST remain separate from the legacy guitar
pickup/voicing hierarchy until a later explicitly validated generalization.
Musical notes and up/down strums MUST remain ordinary score data. Physical string
order MUST NOT be sorted by pitch. Unsupported bows, slides, missing voices and
out-of-range frets MUST fail before synthesis. Authored per-note bends MAY use
semitone-linear control points inside the string's supported pitch range. They
MUST retain onset modal coefficients, damping and inventory, use absolute-age
discrete phase, place pitch motion before note-off and hold the final pitch
through release. A bend moving any retained mode outside existing safe frequency
support MUST fail before synthesis; future bend maxima MUST NOT prune earlier
audio. This is a phase-following approximation, not changing-tension physics.
Unbent audio MUST remain exact. Bend work MUST count toward the existing budget.

The packaged immutable JSON profile MUST keep length, tension and linear density
unknown and distinguish authored effective coefficients from measurements.
Bridge drive MUST derive from the triangular initial-displacement coefficients
without an observation-position multiplier, using the x=0 endpoint derivative.
The unknown tension/length factor MUST remain a fixed declared scale. Fretting
MUST use explicit equal-tempered damped-frequency anchors; normalized pluck
position is relative to the speaking length, not a fixed measured hand position.
Spatial smoothing, modal damping, pruning and finite tail tapers MUST be explicit.

## UKU-02 — Causal release and bounded streaming

Authored same-string notes MUST NOT overlap. Note-off MUST start a finite release
of the continuing waveform. A new pluck MUST NOT silently discard earlier release
tails or change samples preceding its onset. At most eight active/releasing notes
per string are allowed; actual lifetimes MUST be counted with half-open edges.
Work and conservative summed headroom MUST be checked before audio execution.
Limits MUST fail explicitly rather than steal voices or normalize the output.

Normal execution MUST generate current blocks from absolute sample ages, preserve
mode/note/string summation order and maintain independent per-execution state.
No whole-note kernels or corpus access are allowed in the native generator.
Body state MUST persist across note-offs and retriggers. Export support MUST cover
the last string release plus the full body convolution tail. Skin, layout and
visibility MUST NOT affect audio. Expression MUST alter authored velocity once,
preserving pitch, string, onset and duration.

## UKU-03 — One-way body approximation

The body MUST be a separate observed finite response with an explicit L1 gain
bound no greater than one. Its modal kernels MAY use fixed L1 weight allocation;
this MUST NOT become per-note or per-file normalization. Alternative authored body
responses MUST use the same string inputs and master gain. No coupled bridge,
sympathetic vibration, measured radiation or physical-authenticity claim follows
from this one-way approximation.

## UKU-04 — Integration and validation

Config MUST own the string compiler, options, body factory and equipment factory.
Effective render identities MUST include their actual implementations and profile
data. Codec, typed ownership, per-string meters and body observations MUST work
through ordinary studio execution. Release state and signal storage MUST be
cleaned on failure/cancellation. Tests MUST cover independent instances, real
injection, density/headroom failure, causality, physical strum ordering, frets,
body tails and exact WAV parity across tested block sizes. Float signal comparison
through the existing convolution path MAY use 2e-12 absolute tolerance and zero
relative tolerance; the analytic string outputs MUST remain exact.

## UKU-05 — Musical acceptance and evidence

The original *Lanterns by the Shore* study MUST include fingerpicking, up/down
strumming, fretted soloing and a combined reprise, with explicit nonconflicting
string ownership. Its Hawaiian-inspired description MUST NOT imply a traditional
source or cultural-authenticity validation. Editorial direction comparisons MUST
retain the authored notes. Native video MUST use actual signals and preserve the
complete lossless WAV, with a separate browser playback derivative.

Whole-song eleven-band diagnostics and isolated-string relative-band coverage
MUST state their windows and limits. Synthetic diagnostics MUST NOT be called
reference fitting. Reference calibration MUST be separately qualified from the
authored baseline. Generalization readiness MUST distinguish structural integration from
listening approval and physical authenticity.

## UKU-06 — Prospective recording calibration

Offline calibration MUST snapshot the baseline profile, implementation and musical
audition before decoding references. It MUST pin source bytes and terms, freeze
training/validation/test splits, preprocessing, quality gates, objective, actual
render budgets and selection rules before fitting. Failed reference slots MUST
remain visible. Held-out access MUST use an exclusive marker after selection;
test results MUST NOT select or retune a candidate. Non-converged or insufficiently
improved candidates MUST retain the baseline.

Analysis MUST include eleven absolute and eleven note-relative bands, coverage,
and early temporal/decay diagnostics. Source recording processing MUST remain an
explicit observation approximation outside native synthesis. Unknown filter phase
MUST receive a predeclared sensitivity check without refitting. Gain-normalized
references MUST NOT calibrate native output gain. The fixed body-weight budget
MUST remove the overall body-scale ambiguity. Effective coefficients MUST NOT be
described as recovered dimensions or a unique physical decomposition.

The calibration renderer MUST reproduce the native isolated-note response and
prove that unknown reference string assignment does not affect the compared
response. Musical comparisons MUST use the same score, expression and master gain;
any additional level-matched excerpt MUST be labeled separately. Fitted profiles
MUST remain opt-in until separately accepted. Research dependencies and reference
audio MUST NOT become runtime dependencies.

Acceptance: `test_ukulele_equipment.py`, `test_plucked_string_model.py`,
the private production prepare/check/video workflow, wheel isolation, existing suite and legacy
audio pins. Calibration: `test_ukulele_calibration.py` and
`ukulele-fit fetch/register/fit/evaluate/audition`. See
[recording calibration](../guides/ukulele-recording-calibration.md),
[completion plan](../guides/ukulele-implementation-plan.md),
[production ownership](../guides/ukulele-recording-calibration.md#production-ownership) and
[equipment workflow](../../.cursor/skills/equipment-studio-development/SKILL.md).
