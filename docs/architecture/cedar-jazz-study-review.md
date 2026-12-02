# Cedar instrument-study implementation review

Date: 2026-11-30. Baseline: `0068dc66c356ccad7df7e1c055a1adfa5712d83e`;
reviewed current uncommitted workspace changes.

## Scope and architectural consultation

User scope: a roughly thirty-second Cedar guitar arpeggiated jazz solo, an
instrument-focused study view, and graph/room context after the full performance.
The recording architect advised using the accepted native physical Cedar, proving
its actual retained signal profile before claiming support, preflighting measured
retention and staging optional video until observation publication succeeds.
It recommended reuse of the existing board before adding a new renderer and
video-only concatenation with exact preservation of the original audio.

The complete legacy board measured 2210×1178, while Cedar's own hardware face was
688×296. A focused board therefore reuses the native guitar painter at original
pixel dimensions, adds data-driven harmony and actual-signal diagnostics, and keeps
the capture chain in the separate trailing views. The Cedar physical model is not
retuned. The output stays 1080p without reducing the legacy board below readability.

A second architectural consultation approved explicit real-port subsets for static
boundary views: preserve declaration order, validate every port and routed endpoint,
record omissions and keep audio/observations unchanged. This avoids crowding the
recording diagram with Cedar's dry/sympathetic/per-string diagnostic ports.

## Independent fresh review manifest

A new read-only reviewer received no author history or prior verdicts. Its input
manifest included `equipment_observations.py`, representation model/renderer,
`render_cedar_jazz.py`, static proof CLI, all Cedar-jazz JSON inputs, the native Cedar
qualification tests, port-scope tests and the complete-score fixture. It inspected
workspace files and reported concrete findings. No edits/delegation were permitted.

## Findings and resolutions

- P1, staged final-video alias: checking only the temporary movie inside session
  export bypassed the original final path's input protection. Accepted: reject final
  aliases of song, studio, binding, option sequence/cover and adjacent cover before
  bundle creation and again before replacement. Tests preserve authored input bytes
  and prove rejection before execution.
- P2, pending master: optional recording video could publish when selected future
  master observations were still pending. Accepted: this bounded video API now
  supports unmastered plans only, including scratch retention, and rejects a master
  recipe/catalogue stage before execution. Master videos require a separate completed
  mastering presentation rather than a misleading pre-master movie.

The reviewer confirmed both findings resolved and found no further concrete issue
in that scope. It verified the score's 144 explicit attacks, sixteen-bar/thirty-second
clock, 2:1 swing and string ranges. Primary validation additionally covers direct
versus retained PCM, all six native string signals, fresh sessions/reopened views,
observation-copy failure with prior-video preservation, port omissions/route integrity
and actual final media decoding.

## Qualification boundaries

The optional movie is staged on its destination filesystem and only publishes after
all requested normal-stage observation fragments succeed. Audio publication remains
independent; an observation failure preserves published audio and prior video.
The accepted Cedar engine and other instrument families are unchanged. Only the
native Cedar recording profile is added; no unrelated physical model is qualified.

The study's explicitly injected 12-million-record allowance follows measured
11,710,801-record preflight; no global limit is raised. Main-view diagnostics consume
this execution's actual arrays; after recording, static context and composition use
retained files without another Cedar execution. The final source PCM, decoded video
frame count, context cut images and AAC playback levels/clock/extent are checked.
The final lossless/audio and browser derivative have distinct roles in `study.json`.
Full-suite and documentation results are recorded at delivery, not inferred by review.

Final validation: full regression suite **1057 tests run, 4 skipped**, all passing;
Cedar-focused/profile tests and port-scope tests passed, documentation checks passed.
The actual study rendered once with 30 seconds of score, 32.544958 seconds of
preserved audio and 511 frames / 42.583333 seconds of final video. The final lossless
PCM matched completely, both context cuts matched the recording's plate images,
and the AAC derivative decoded with valid rate/channel/extent and non-silent,
unclipped levels. Native-size study and context frames were inspected. All derived
presentation finishing used the already recorded performance and observations.
