# Instrument-relative Awkward and GOAT

The same passage marking expresses intent across instruments. Bowed instruments
retain their established bow-pressure/color/contact interpretation. Guitar and
bass interpret attack velocity; drums/cymbals interpret strike velocity. Chip
arrangements with baked graph pitches use a separate placement-loudness adapter.
No interpretation adds new pitches, bends or timing jitter to those families.

The current authored dynamic choices make Awkward softer and less even at first,
then gather strength across a phrase. GOAT has firmer, more deliberate accents.
Recurring four-onset patterns provide dynamic variety without randomness. One
ordinal is shared by simultaneous attacks in a part or timeline group, preserving
relative chord/hit strengths. Guitar, bass, percussion, chip lead and sustained
chip roles have distinct validated voicings. These are musical choices, not a
claim that awkwardness has one physical cause.

`FrameDirection`, `AttackVoicing`, `FamilyExpressionOptions`, `ExpressionEvaluator`
and `AttackPerformer` separate scope, data, evaluation and native event translation.
`PerformanceInterpreter` remains the existing facade: bowed events delegate to
`BowedPerformer`; native attack events delegate to the injected `AttackPerformer`.
Resolved note/strike subclasses preserve original fields and reject reapplication.
Hat-position/choke controls remain untouched and in source order. The kit's own
preflight validates the resolved event plan, including legitimate strike subclasses.

Normal without phrases takes the existing unmodified path. Non-expressive
preserves authored events and disables derived expression. Awkward/GOAT modes
supply an unmarked attack baseline; a local phrase blends toward its own target
using intensity and frame ramps. Half-open scope applies at onset. Attack-driven
notes that cross a phrase boundary retain their selected attack; their internal
envelope, mechanical ringing and effects continue normally. Continuous held-note
bowed contours retain their separate existing behavior. Default dynamic factors
are attenuation-only; GOAT's contrast does not require peaks above the original.

## Configuration and ownership

`PerformanceOptions.mode` is the neutral authority. In `EquipmentStudioConfig`,
use `get_performance_options()` for a default mode, `get_family_expression_options()`
for immutable native voicings, `get_expression_evaluator_class()` and
`get_attack_performer_class()` for executable substitutions. Each session owns fresh
Config services. An explicit session/CLI mode updates the neutral and bowed
bindings before injection, preserving all other calibration.

`BowedInterpretationOptions.performance_mode` is retained as an optional compatibility
alias, defaulting to `None`. Standalone `BowedPerformer` resolves that to Normal;
Config resolves it against the neutral selection and rejects conflicting explicit
values. The existing `get_bowed_interpretation_options()` continues to own bowed
calibration, not guitar/drum voicings. Active identities include all selected
interpretation algorithms/options; inactive non-bowed identities remain unchanged.

Native score notation remains `tempoBpm` plus beat-scoped `phrases`. The native
constant-tempo API does not reinterpret a variable-tempo imported arrangement.

## The two imported singles

Both arrangements are pinned Wiggle timelines, not editable instrument-note songs.
Their individual music placements are short (Bumblebee median 1.0085 seconds,
maximum 2.411; Mountain King median .387, maximum 3.262), so onset-to-onset dynamic
contours are useful without adding continuous pre-mix automation.

Each arrangement now has `performance-directions.json`, with eleven/twelve authored
frame-scoped passages, explicit source-reference groups and role selections.
Exact source-file SHA-256 prevents accidentally applying one overlay to another
revision. Source names are data; the runtime has no branches for either song.
Every used source must appear exactly once in the mapping, targets must exist,
and same-group overlapping directions fail. Chapter frames define the authored
scopes; no estimated constant BPM is used. All music roles in these arrangements
are chip roles; the old sawtooth "violin" is not relabeled as a physical violin.

`TimelineDirectionCompiler` first verifies the original WAV pin through ordinary
playback. It derives new placement gains in a fresh boundary record, preserving
ratio/milli gain arithmetic and original summation order. An explicit zero-digest
draft goes only through `SequenceRenderer.render_candidate()` to calculate its
fresh WAV pin. Normal `render()` always checks the pin. Roots/caches are local to
one render, so separate drafts do not share the sentinel as a cache key. The final
serialized variant is loaded and verified again by normal full-video export.

`TimelineDirectionConfig` injects the evaluator, compiler, renderer and existing
studio instrument services. The source-record digest, original WAV pin, effective
interpretation identity, changes and trace are recorded beside generated output.
The original assets, envelope/pitch graphs, source files and approved pins remain
unchanged. Placement gain changes loudness; native velocity can additionally
change an instrument's excitation timbre. The adapter does not author new notes
or control development inside a sustained placement.

## Render and verify

Install the ordinary Python/video dependencies and FFmpeg described in the
[full-song guide](../production/full-song-video.md). Run from the checkout root:

```sh
python scripts/render_timeline_directions.py songs/nikolai-rimsky-korsakov/flight-of-the-bumblebee/arrangements/tumble-of-the-bumblebee/sequence.json songs/nikolai-rimsky-korsakov/flight-of-the-bumblebee/arrangements/tumble-of-the-bumblebee/performance-directions.json build/instrument-directions/bumblebee
python scripts/render_timeline_directions.py songs/edvard-grieg/in-the-hall-of-the-mountain-king/arrangements/violin-harmony/sequence.json songs/edvard-grieg/in-the-hall-of-the-mountain-king/arrangements/violin-harmony/performance-directions.json build/instrument-directions/mountain-king
```

Use `--reuse` to reverify existing exports. Default video rate is 12 fps. Output
includes a newly pinned `sequence.json`, `sequence.interpretation.json`, WAV,
lossless ALAC video, AAC-LC `song-playback.mp4`, proof frames and verification JSON.
The original cover/config are copied into the output directory, and chapter labels
show the chosen direction. Full-video meters/scope observe the new verified mix.
The one WAV/video export shares one execution; offline pin authoring is a separate
explicit operation.

For a standalone derivation without rendering video:

```sh
python scripts/apply_timeline_directions.py SOURCE_SEQUENCE DIRECTIONS OUTPUT_SEQUENCE
python -m submediant audio OUTPUT_SEQUENCE OUTPUT_WAV --video OUTPUT_MP4
```

That lower-level command writes the new sequence and trace; provide adjacent
cover/video metadata separately if using it instead of the complete script.
`--performance-mode non-expressive` on the authoring command suppresses the overlay
and preserves the original WAV. Direct playback of imported sequences still does
not accept the equipment CLI's mode switch.

Bumblebee retains 5,747,764 samples (239.490167 seconds), 2,874 frames and a master
peak of .8345. Its new WAV SHA-256 is
`67f4c54d2c761141aa977488b1e7ab31afa7dfbe57b34cdec7d62d8e091af2ee`.
Mountain King retains 5,703,437 samples (237.643208 seconds), 2,852 frames and peak
.8339. Its new WAV SHA-256 is
`763c7d576cd9e1edc9c4b6e5aa2be4f060ad92102a8059cc89f474cdf1f92442`.
Both decoded lossless tracks match their WAV sample for sample; AAC copies have
finite audible audio, and proof frames verify the complete timeline and covers.
These are placement-level dynamic interpretations of the original arrangements.

Contract: [PFI-01–05](../requirements/performance-interpretation.md).

Validation after implementation: all 345 tests passed with FFmpeg available and
no skips. The six native-family tests additionally pass after exercising bass and
rock-kit disk-backed export in 17-frame blocks against the independent batch WAV.
The accepted Thread of Dusk trio was rerendered through the generalized Config:
its WAV remains exactly
`30be84787dd344a6757e6fdda36d85593e6eb833f9eabf706a2d2af0996cf330`.
Architectural advisory review found no remaining material concern in the described
contracts and evidence; that review was of supplied mechanics, not a separate
source-code inspection. Generated reports retain the two variants' complete traces.
