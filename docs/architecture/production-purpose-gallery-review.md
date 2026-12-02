# Production purpose gallery review

Independent read-only review of the six-purpose scratch study gallery, on
baseline `0068dc66c356ccad7df7e1c055a1adfa5712d83e` plus working-tree changes.
The reviewer received file paths and scope, without the authoring chat.

## Review package

- `scripts/render_purpose_gallery.py`
- `scripts/render_compact_cedar.py`
- `scripts/purpose_gallery_verification.py`
- `tests/test_purpose_gallery.py` and `tests/test_purpose_gallery_profiles.py`
- `examples/performance/purpose-gallery/`
- `docs/architecture/production-purpose-gallery.md`
- `src/submediant/equipment_observations.py` profile/symbol additions
- Existing rendering-profile requirements, production-purpose stories and
  architecture, observation views, signal spools and native hardware board.
- Generated local `build/purpose-gallery/` manifests and proof frames.

The architectural advisor was consulted before implementation. It recommended
one small reusable study renderer, preserving the existing Cedar result, real
six-role arranging, explicit A/B sample maps, bounded musical preview semantics,
concrete profile qualification and truthful grouping of shared acoustic paths.
A fresh implementation reviewer then examined the code and artifacts.

## Findings and resolutions

1. **P1: changed soundtrack could be paired with stale observations.** Render-time
   muxing did not recheck WAV hashes against the selected retained fragment.
   **Accepted and fixed:** every selected branch is checked before drawing;
   comparison additionally verifies unchanged concatenated master PCM. A real
   tiny-recording regression replaces samples without changing WAV extent and
   proves rejection before encoding.
2. **P1: stale recording reuse could relabel old audio with new inputs.** Existing
   directories were reused without comparing their newly prepared acquisition
   identity. **Accepted and fixed:** recording/master reuse compares complete
   compiled acquisition IDs before provenance writes; native geometry checks
   source configuration and authored input hashes. A changed-source fixture
   proves old metadata is not rewritten.
3. **P2: AAC verification accepted an unrelated same-duration tune.** Checks only
   covered format, extent and levels. **Accepted and fixed:** bounded decoded
   source similarity and relative RMS error, plus identical copied H.264 stream
   hashes. A same-length different-tone regression proves rejection.

The reviewer rechecked these fixes and found no remaining blocker in the
expressly limited scratch-preview scope. It independently confirmed quartet
prefix/event-duration preservation, six actual sextet roles, bounded actual
native-face observations, all N² acoustic relationships, matching authored
input hashes and readable inspected 480p/4K principal frames.

Nine gallery-specific tests pass. The complete suite ran 1,066 tests with four
skips and no failures; documentation checks passed. All six decoded AAC soundtracks have source
similarity above 0.9995 and relative RMS error below 0.031; copied video streams
match. Media checks also verify exact lossless PCM, complete video extent and
encoded context cut images. Full-suite and documentation check results are
recorded in the delivery report; generated verification logs remain in `build/`.

This review does not qualify complete eight-mode release presentation, 360°
projection/spatial audio, Dolby delivery or obsolete-runtime native-face replay.

## Viewer-facing native-board correction

A fresh read-only review examined the full native performance board, compact
microphone projection, native packing/header parameters, retained mastering meters,
RPF-14, tests and current proof frames. It confirmed all six sextet instruments
remain visible together, with six microphones, amps, console and actual mastering
row. Native cable paths fit; default tabletop behavior is unchanged.

A P2 parent-lineage join gap was accepted and fixed: reuse/rendering now compares
source, capture, mix and editorial fragment identities to the selected original
recording. A matrix regression rejects an alternate parent at each stage.
Crop bounds now include both routing waypoints and actual physical cable paths.

Review also identified mixed frame units in pre-existing mastering timeline
metadata. Architectural advice required correcting it. Exact rational conversion
now expresses latency and each stage's own tail in production frames. Separate
metadata-only corrected bundles preserve every payload hash, original execution
provenance and audio hash. The reviewer independently checked all six old/new
master pairs. Focused tests cover native24/48/192 clocks, distinct stage tails,
unrepresentable conversions, unchanged old bundles and zero producer execution.

The comparison reuse path selects corrected roles through selected_master_bundle;
a trapped-producer existing-data check verifies current acquisition identities
without synthesizing or mastering again. Complete native proof frames reconstructed
from corrected bundles are compared with the existing film's source proof frames.

Final validation: the complete suite ran 1,074 tests with four skips and no failures.
Fifteen gallery tests (including explicit physical-stroke camera bounds) and three
clock-correction tests pass. All four corrected-bundle full native frames match
their encoded source proof frames exactly using the declared camera rectangles.
All five routing/room contexts retain identical SVG artwork with corrected
provenance. Lossless PCM, full video extent/cuts, AAC soundtracks and copied video
streams verify. Final independent review found no remaining blocker in this scope.
