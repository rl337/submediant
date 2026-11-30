# Recording-to-immersive completion ledger

The remaining work follows the recording inspiration and its reviewed milestones.
Completion has three distinct gates: implemented behavior, local qualification,
and target-client/listening verification. A generated file alone does not satisfy
a playback gate. Existing verified packages and legacy audio profiles remain intact.

## Delivery sequence

1. **Reusable takes and recapture — implemented and locally qualified.** Persist emitted/DI audio and
   full-fidelity visible observations; close the original execution, reopen the
   view and record different mic/room arrangements without synthesis. Verify
   corruption, clocks, tail alignment, bounded retention and clean/rebuild hashes.
2. **Recording arrangements — in progress.** Separate kit emitters, close/overhead
   microphones and explicit DI alignment are implemented and qualified in both
   rooms. A chamber example, pan-law convenience and mono/translation checks remain
   planned. See [recording arrangements](recording-arrangements.md).
3. **Room depth and illustration — initial schematic implemented; acoustic extensions planned.** Frequency-dependent boundaries and
   positioned treatment, qualified finite late response, and a static room view
   driven by the same physical arrangement. The first overhead schematic validates
   the complete compiled capture and embeds scene/view provenance; realistic props
   and positioned treatment remain outstanding. Panel tensions remain layout-only.
4. **Native48k production — planned.** Qualify a named source/capture subset at its
   actual synthesis clock. Current24k takes remain24k-derived; no metadata relabeling
   or global RATE mutation. Preserve original profiles and frame/clock contracts.
5. **Surround mastering/delivery — planned.** Explicit link groups and LFE policy,
   engineered5.1 plus independent stereo, channel-order/peak/codec tests and a
   local stereo/AC-3 delivery profile with real player checks.
6. **Albums and playback translation — planned.** Sequencing/gaps/tails and saved
   per-track decisions, requested44.1k/16-bit derivative, named playback diagnostics
   and listening acceptance without declaring louder better.
7. **Explorable video — planned.** Authored liner notes/credits, a procedural
   panorama with readable sectors/seams, then orientation-aware spatial audio and
   a separate YouTube360 upload profile. Verify actual target playback.

## Selected immersive target

The user selected **YouTube360**. Checked2026-11-29 against
[YouTube spatial-audio requirements](https://support.google.com/youtube/answer/6395969?hl=en)
and [spherical-video upload guidance](https://support.google.com/youtube/answer/6178631?hl=en).
The spatial upload must contain one audio stream, using48kHz AmbiX with ACN/SN3D
conventions; the basic FOA order is W,Y,Z,X. Appropriate spatial/projection metadata
is required. The local stereo/AC-3 multistream profile remains a separate output.
Codec/container details will be pinned and tested before final encoding.

A local channel/metadata validator cannot establish head-tracked YouTube playback.
The final gate requires an actual upload, completed platform processing, viewpoint
rotation and supported-client listening. That gate stays explicitly pending until
observed; it must not be silently replaced by a local file inspection.


## Qualified foundation

The fresh-process proof is `scripts/check_retained_performance.py`; choose the
ensemble or drum-close-overhead profile explicitly. Both room passes reuse one
source take with synthesis/factories blocked, retain unchanged source hashes and
rebuild exactly after cleanup. Original observation replay produces a component
image; both physical-coordinate schematics carry their own provenance. The full
suite passed996tests (4skipped), including the drum-study case. Documentation
checks and independent review passed. Both full
ensemble retained mixes were mastered through the normal station without synthesis
or recapture. The retained-performance review records scope and findings.
