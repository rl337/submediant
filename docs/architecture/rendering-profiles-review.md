# Historical standard recording presentation specification review

This review records the earlier proposal. Its mandatory rig and purpose/size
pairings are superseded by RPF-01–10. Current independent review is recorded in
[the visualization review](../inspiration/studio-visualization-review.md).

Baseline: `0068dc66c356ccad7df7e1c055a1adfa5712d83e`.
Status: reviewed product/design contract, ready for prototype planning. No renderer
implementation, visual qualification or target playback acceptance is claimed.

## Independent input manifest

A fresh read-only reviewer received no drafting conversation or prior advisor
findings. The supplied files were:

- `docs/requirements/rendering-profiles.md`.
- `docs/architecture/rendering-profiles.md`.
- `docs/requirements/stories/standard-recording-presentations.md`.
- The modified MST-07 in `docs/requirements/mastering-station.md`.
- `.cursor/skills/equipment-studio-development/SKILL.md`.
- Supporting requirements: recording capture, retained performances, studio
  execution and Wiggle interoperability.
- Supporting source: `studio_video.py`, `performance_video.py`, `mastering_view.py`.

Public task context identified the three flat purpose defaults, the independent
360° target and the common room/microphone/stereo-console/mastering rig. No external
sources were necessary for this contract review. The target ledger became an
explicit linked dependency in the resolution below.

## Findings and resolutions

1. **P2: unnamed spatial target gates — accepted/fixed.** The original draft
   preserved target qualification without linking its owner. RPF-05 and the story
   now name YouTube360, link the target ledger and explicitly leave actual upload,
   orientation and supported-client listening pending. Local viewport/metadata
   checks cannot satisfy that gate.
2. **P3: ambiguous MST-07 scope — accepted/fixed.** Technical-only card geometry
   and lossless PCM24 movie checks could be read as applying to new 480p/lossy
   presentations. The technical projection is now named throughout; new profiles
   inherit actual-signal/timing/provenance guarantees while their own layouts and
   explicitly selected codecs follow RPF. Existing six-stage tests/exports remain
   authoritative. Associated procedure/story scope is explicit.
3. **Clarification: unavailable measurements.** Missing source observations fail
   complete-profile preflight; a defined observation with mathematically undefined
   correlation during silence remains explicitly unavailable. These are distinct.
4. **Clarification: audio identity.** Presentation-only edits preserve PCM and
   identities for an unchanged selected audio branch. Explicitly choosing a
   separately authored spatial soundtrack is an audio choice, not a layout edit.

No findings were rejected. The reviewer rechecked both requested fixes and found
no remaining issue. Exact readable content, dwell and angular budgets remain
prototype qualification decisions, not falsely settled implementation constraints.

Validation: documentation checks and local relative-link checks; no audio/runtime
code changed. Existing technical mastering and recording tests remain implementation
regression anchors for the future profile work.
