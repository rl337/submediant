# Ukulele completion plan

Work through these gates in order. Preserve prior probes and existing instrument
behavior. New work stays on `codex/ukulele-string-probe`; no main merge is implied.

1. **Native string mechanics.** Compile signed triangular initial displacement
   into normalized endpoint-force drive, with zero initial velocity and declared
   damped pitch anchors. Support four reentrant G4/C4/E4/A4 strings and frets 0–12.
   Preserve physical string order for existing up/down `StrummedChord` expansion.
   Pass analytic coefficient, pitch, pruning and strict profile tests.
2. **Performance lifecycle.** Render current blocks from absolute sample ages.
   Note-off starts a finite release of the continuing waveform; subsequent plucks
   do not erase old releases or affect earlier samples. Count actual release-tail
   overlap before DSP, bound work and headroom, and reject unsupported gestures.
   Verify rapid retriggers, boundary cases, prefix causality and block parity.
3. **Body and native integration.** Route the actual four-string sum into a
   separately observed, persistent finite body filter. Use immutable authored
   coefficients, an explicit L1 gain bound and an alternative body for comparison.
   Wire codec, Config factories, parameters, expression and shared panel layout.
   Verify injected identities, independent instances, skin invariance and tails.
4. **Musical acceptance.** Author *Lanterns by the Shore*, an original relaxed
   Hawaiian-inspired study: fingerpicked opening, up/down strummed verse, fretted
   solo, and reprise combining melody and accompaniment. Keep it playable by one
   four-string instrument; no simultaneous conflicting frets on one string.
   Include distinct Awkward/GOAT passages, with explicit notes and no invented
   ornaments from tags. Produce a neutral comparison and alternate-body audition
   with common gain. Retain source score, section descriptions and full tails.
5. **Delivery gate.** Run tests, old xylophone/Wiggle pins, serialized CLI replay,
   spool parity, packaged-runtime check, and full native video with exact decoded
   lossless audio and inspected frames. Record audio peaks, duration, identities,
   absolute/relative-band diagnostics and remaining limitations. Deliver a browser
   playback derivative alongside the lossless evidence.

## Criteria for proceeding to a shared string model

Proceed with extracting common contracts only after all structural gates pass:
physical string ownership, pitch/fret validation, excitation, damping, observation,
body routing, deterministic streaming and expression must have clear boundaries.
Preserve the existing guitar/bass paths during any later migration. A second
string family must validate the proposed abstraction before replacing old voices.

Listening acceptance remains reviewable by the user. An authored effective body
does not establish physical authenticity. The subsequent
[recording calibration](ukulele-recording-calibration.md) uses a pinned CC0 source
and prospective splits. Measured geometry, bridge feedback/coupling and radiation
measurements remain separate evidence work.
Do not relabel synthetic diagnostics as a fitted or validated acoustic model.

The native force/body stage is separate from the original displacement probe;
its impulse/normalization and scheduling policies have independent identities.

## Implementation checkpoint

Stages 1–5 are implemented. The original 40-second performance has 204 resolved
notes and a 0.185625-second native release/body allowance. Warm, bright and
non-expressive exports differ at common gain; changing the body preserves every
string-stem hash. Warm output peaks at approximately 0.083 with no normalization.
The complete video has 483 frames at 12 fps; decoded ALAC and the separate CLI WAV
match exactly. Proof frames cover the intro, verse, solo, reprise and ending.

The full suite passed 525 tests with four optional FFmpeg tests skipped; the
dedicated full-video check above ran separately with an explicit encoder. Later
focused checks cover all frets, assembled tail support, exact block-boundary
retriggers and mixed-family isolation. Old xylophone and Wiggle single/album pins
are unchanged. The built wheel renders xylophone, marimba and ukulele with
research/Pillow imports forbidden in fresh processes.

Evidence lives in ignored `build/ukulele-performance/`: `tests.log`,
`video-verification.json`, `warm.wav`, `bright.wav`, `neutral.wav`, `warm.mp4`,
`warm-playback.mp4` and `warm-section-*.png`. Structural native-musical acceptance
is satisfied. Listening approval and physical/reference calibration remain open;
the latter is not needed to review shared scheduling/ownership abstractions.

## Subsequent generalization sequence

After listening review of this demo, propose shared contracts for string
assignment, pitch/fret validation, excitation description, release scheduling,
body routing and observation ports. Validate those contracts against both this
uke and one existing guitar without replacing either synthesis implementation.
Then migrate existing guitars/basses behind explicit model versions, retaining
their current audio as compatibility fixtures. Register reference-data terms,
training/prediction splits and objectives before any new fitted-profile claims.
Finally test mandolin courses: two independently tuned strings per course,
course-level plucking and damping, beating and an explicitly bounded coupling
model. Do not approximate courses by blindly doubling one waveform.
