# Accepted bowed-string baseline

Accepted by listening on 2026-11-21: **Thread of Dusk**, the violin/viola/cello
trio rendered through the composed bowed hierarchy with authored bow-color and
contact development. Keep this as the musical baseline for later improvements.
Further timbre fitting is deferred while the separate physical-instrument learning
work develops. This decision accepts the current sound and implementation; it
does not establish measured physical parameters or replace every song's settings.

The [acceptance manifest](accepted-bowed-baseline.json) freezes the exact settings,
curves, source hashes, research revision, dependency versions and verification.
The implementation was uncommitted on base `97056d4` at acceptance; that base
commit alone cannot reproduce the result. This is the historical acceptance
record; the portable recipe below reproduces the sound from checked-in inputs.

## What was accepted

The existing harmonic-string, contact-noise and persistent pitched-driven body
components, typed resolved gestures/string events, authored spectral/contact
curves, selectable interpretation modes, and streamed component lifecycle form
the accepted empirical model. See the
[component design](expressive-instrument-components.md) and
[mode semantics](performance-modes.md).

For this audition, each arco gesture has color points `(0,0), (.2,-2), (.7,-8),
(1,-5)` and contact points `(0,.2), (.1,1.2), (.65,.4), (1,.15)` on its normalized
stroke clock. These are authored control values, not measured physical force.
They remain explicit performance controls; acceptance does not silently change
neutral defaults or existing songs. The current Normal interpreter applies the
score's Awkward/GOAT marks and current shaped-amplitude fallback.

Violin and viola use their research-fitted pooled-plus-family spectral responses
and excitation coefficients from the held-out A4 fold. Their extra modal body
stage is bypassed, with exact-zero observed body stems. Recorded body coloration
may already be present in the fitted spectra. Cello retains its existing body
model and studio settings. The upper voices currently use local typed definitions
in the render recipe; normal serialized equipment still exposes only the concrete
cello in this family. Production violin/viola registration remains separate work.

The source has 274 notes: 112 violin, 95 viola and 67 cello; 104 are pizzicato.
Pitches, starts, durations and velocities were checked against every source event.
There are 135 explicit and 139 inferred string assignments. Research slurs split
at actual written gaps without moving notes. Forty-two late-note pitch bounces
are sampled into authored bend points using the original onset and curve shape.
Research micro-pressure, phase, join widths and per-bank/taper controls use current
engine equivalents rather than exact research-renderer replay. Upper-voice pluck
attacks below 1 ms use the current 1 ms minimum. All adaptations are in the manifest.

## Frozen evidence and local recovery

The accepted WAV is SHA-256
`30be84787dd344a6757e6fdda36d85593e6eb833f9eabf706a2d2af0996cf330`.
It contains 1,602,910 mono samples at 24 kHz: 66.7879167 seconds including tails.
The lossless video has 802 frames at 12 fps; decoded audio matches the WAV sample
for sample. Master peak is about .606; the final 240 PCM samples are zero. All 116
signals were observed, and the AAC playback copy decoded to finite audible audio.
Twelve bowed-hierarchy regressions passed. The user accepted this listening result;
previous reference-comparison errors are not reclassified as improved by that decision.

An independent, ignored snapshot is retained locally under
`build/accepted-baselines/thread-of-dusk-v1/`: `inputs.tar.gz` contains 108 source,
data, recipe and report files, and `trio.wav` preserves the lossless listening
reference. The manifest pins the archive and WAV. Generated media and caches are
not checked in. The archive captures the uncommitted implementation and original
inputs rather than relying solely on the mutable working render directory.
These ignored files require separate backup when moving or cleaning the checkout.

The current portable recipe and score are checked in as
`scripts/check_string_trio.py` and
`examples/performance/string-trio/thread-of-dusk.song.json`. Validated audition
profiles are adjacent in `upper-string-profiles.json`. They preserve the accepted
sound without requiring the historical ignored snapshot or a research Git branch.
From a fresh checkout, install the project dependencies and provide FFmpeg on PATH:

```sh
python scripts/check_string_trio.py --video
```

Omit `--video` for an audio-only baseline hash check. The default output directory
is ignored `build/string-trio/`; `--output-dir PATH` selects another destination.
The command checks the accepted WAV hash, signal count, silent upper body stems,
full video frame clock, exact decoded ALAC and finite/audible AAC playback.
The original `inputs.tar.gz` remains an additional historical snapshot. It freezes
audio inputs and implementation, not a complete OS/font/encoder environment;
video bytes are not a portable hash promise.

## Relationship to the physical-learning worktree

Read-only inspection on 2026-11-21 found uncommitted research on
`codex/submediant-agent` in the sibling `submediant-agent` worktree. The acceptance
manifest pins the inspected files. Its relevant entry points are
`docs/architecture/physical-instrument-compiler-study.md`,
`docs/inspiration/learning-physics-guided-instrument-graphs.md`,
`instrument_description.py`, `xylophone_compiler.py` and `mallet_response_graph.py`.
The research is xylophone/mallet-specific and has no normal production equipment
registration yet. It separates physical descriptions and evidence, family
architecture, effective fitted profiles and compiled instances. Its experiments
compare mechanisms on withheld changes rather than treating lower spectral-share
error as proof of recovered physical properties. This checkout has not merged or
modified that worktree.

A future compiled mechanism can use the existing Config-selected harmonic,
contact or body factories when its semantics fit their component contracts. Give
new algorithms new implementation identities. If the physical model needs a
different causal topology, construct a different component graph; do not force a
radiated output through an additional parallel body path and double-count it.
Keep room/capture response distinct from instrument mechanisms. Preserve supported
musical gesture semantics and explicitly adapt controls whose meanings change.

Later hillclimbing can compare candidates against this frozen baseline using
matched-register eleven-band share trajectories, absolute level, partial/pitch
behavior, decay and context-dependent response, plus listening. Keep coherent
layer cross terms, persistent state and full release tails. Reserve interventions
from fitting and compare under one frozen measurement protocol. A successful
xylophone fit is evidence for that mechanism in its tested domain; transfer to
bowed strings still needs its own experiments and streamed execution validation.
