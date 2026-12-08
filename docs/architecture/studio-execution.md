# Perform song data in reusable studios

Use a studio capability descriptor with any compatible serialized song:

```sh
python -m submediant audio path/to/sequence.json build/song.wav --studio studios/wiggle.studio.json
python -m submediant audio path/to/sequence.json build/song.wav --video build/song.mp4 --studio studios/wiggle.studio.json
python scripts/instrument_study.py vm legacy-check
python -m submediant album build/wiggle-modal/legacy-album/album.json --studio studios/wiggle.studio.json
```

The same `studios/wiggle.studio.json` performs both checked-in singles and the
Harbor After Hours album. Omitting `--studio` selects the compatible default
Wiggle studio. Existing files and pins are unchanged; the reference
`render-patchboard.py` files are comparison artifacts, not required song code.

Install with `python -m pip install -e '.[video]'` for video, or `-e .` for audio.
The runtime adds pyiv 1.1.1 or later within major version 1. See the
[video setup guide](../production/full-song-video.md) for platform dependencies.

For note-driven instruments, concrete equipment and acoustic spaces, see
[the equipment profile](equipment-studios.md). It uses the same normal `audio`
command with a separate versioned song/studio/binding format.

For opt-in impulse-driven modal recipe graphs, select
[`studios/modal.studio.json`](../../studios/modal.studio.json) and see the
[modal extension guide](wiggle-modal-extension.md). The default Wiggle studio
retains its original engine and operation capabilities.

## Model and service boundaries

- `SongData` contains immutable asset bundles, placed events, gain variants,
  room routing, musical patches, and the expected output identity.
- The asset hierarchy has `GraphAsset`, `PcmAsset`, `CompositeAsset`, and
  `FilterAsset`. Graphs contain typed oscillator, noise, envelope, filter,
  transport, mix, tuning, input, and other node variants. They have actual
  typed fields, not a `params` dictionary wrapped in a class.
- `AlbumData`, `AlbumTrack`, and `AlbumSide` represent sequencing separately
  from any executable environment.
- `VideoDefinition`, `DeviceGroup`, `SourceRef`, `Panel`, and `Chapter` provide
  typed full-song presentation. Display groups describe patch sources; a
  display label such as violin is not a newly inferred executable instrument.
- `StudioDefinition` declares sample format, versioned semantics, available
  instrument kinds, engines, operations, and music/drum routes.
- `GraphInstrument`, `PcmInstrument`, and `CompositeInstrument` execute the
  appropriate patch variants. `GraphEffect` executes filter patches.
  `SequenceMixer` owns the imported mix/rounding rules. `SequenceRenderer`
  combines those injected components into one verified performance.
- `StudioSession` binds one song to its injected services. Video rendering,
  board creation, and encoding are separate injectable boundaries too.

A recipe's baked pitches and durations are musical content, so the recipes stay
in song data. Extracting them into inferred presets would rewrite an imported
performance. A studio supports their processing contracts without cataloging
the patch IDs of particular songs.

## Compatibility has three stages

First, the loader verifies versions, canonical graph structure, hashes, pins,
source roles, lineage, trims, and input contracts. Domain constructors preserve
immutability and consistency with imported provenance even for programmatic
callers. Unknown authoring metadata and original sequence bytes are retained.

Next, the studio derives requirements from those objects and checks its sample
format, semantic profile, instrument kinds, engines, operations, and routes.
Failures identify the patch/node or capability that cannot be performed. An
untrusted declaration in a song cannot replace the derived check.

Finally, the performance must match the approved WAV hash. Declaring a custom
instrument compatible does not authorize it to produce different approved PCM.
The existing gain multiplication/division order, drum quantization, room
preroll/windows, and master rounding remain authoritative.

The versioned profile is `submediant.wiggle-sequence-v1`: mono 24 kHz signed
16-bit signals, music and dry-drum buses, one named room input, and the existing
Wiggle DSP semantics. A patch-local input name such as `dry` is not a global
studio device name. The descriptor currently supports this one execution
profile; it is not a plugin importer.

## Dependency injection and reuse

The reusable environment is a `Studio` holding an immutable definition and a
trusted `StudioConfig` class. Each call to `session()` constructs a new Config
instance, then a new pyiv injector. Reusing an already configured Config is
unsafe here: its scope objects may contain cached instances. Session-local
caches also reset on each execution of an existing session.

```python
from pathlib import Path
from submediant import SongData, Studio, StudioConfig, StudioDefinition
from submediant.studio_instruments import GraphInstrument
from submediant.studio_video import VideoOptions

class MyGraphInstrument(GraphInstrument):
    # Preserve the interface and approved PCM semantics, or verification fails.
    pass

class MyStudioConfig(StudioConfig):
    def get_graph_instrument_class(self):
        return MyGraphInstrument

studio = Studio(
    definition=StudioDefinition.load('studios/wiggle.studio.json'),
    config_type=MyStudioConfig,
)
source = Path('path/to/sequence.json')
song = SongData.from_json(source.read_bytes())
session = studio.session(song)
session.render_video(
    Path('build/song.wav'), Path('build/song.mp4'),
    VideoOptions(sequence_path=source, skin='led-city'),
)
```

For audio only, `session.render_audio()` returns the verified WAV bytes.
`main(argv, studio=studio)` allows an embedding application to supply the same
studio through the normal CLI execution path. Config hooks cover the recipe
renderer, graph/PCM/composite instruments, effects, mixer, sequence renderer,
video renderer, board factory, encoder, and session. Extending `configure()`
requires `super().configure()`; owner-specific frozen option objects can be bound
there. Runtime services receive typed dependencies through constructors and
never receive an injector.

Albums load and preflight every selected track before the first execution,
then give each track a fresh session. Current album execution selects one
reusable studio for the selected sides.

## Studio skins

`StudioDefinition.default_skin` owns a frozen `SkinDefinition` with display
identity, `MaterialStyle`, `ExcerptPalette`, and `FullSongPalette`. Colors are
validated `#RRGGBB` strings. Excerpt palettes have four signal colors; full-song
source palettes can have any nonzero length. Both palettes defensively copy
source colors. Skin data imports neither Pillow nor the DI framework.

Descriptors can select a builtin with `"skin": "led-city"` (or `"atomcore"`).
Without the field they keep Atomcore. Custom palettes are programmatic today:

```python
from dataclasses import replace
from submediant import Studio, StudioDefinition
from submediant.skin_model import LED_CITY

skin = replace(LED_CITY, id='my-studio', name='MY STUDIO',
               full_song=replace(LED_CITY.full_song, music='#cc55ff',
                                 source_colors=('#cc55ff', '#55ddff')))
studio = Studio(replace(StudioDefinition(), default_skin=skin))
```

`VideoOptions(skin=...)` accepts a typed skin or legacy builtin name. Omitted
skin means the studio default; an override applies only to that render. The
resolved object reaches the injected renderer and board factory without a
name lookup. Both painters consume its palette and material properties.
`--skin` remains an explicit builtin override. The historical
`vacuum-tube-core` selector still means Atomcore.

Standalone `render_video()` excerpts without a studio keep LED City. Explicitly
passing `studio=Studio()` selects that studio's Atomcore instead. Full exports
always use the selected/default studio's skin when no override is supplied.

The legacy profile retains its analog/digital material families and cabinet
geometry. The equipment profile adds explicit skin renderer families and
[per-device guitar overrides](equipment-studios.md#device-skin-rendering). A genuinely different layout belongs in a
`SongBoardFactory` replacement through StudioConfig, rather than a branch on a
skin name. Custom JSON palettes and additional material renderers are future
extensions.

## Compatibility adapters and remaining migration

`replay`, `render_asset`, `render_recipe`, and `validate_config` retain their
serialized public interfaces. `Bundle` is a legacy facade over typed assets;
its detached wire index is not the runtime asset store. Recipe planning and DSP
execution now use typed nodes and plans. JSON decoding and canonical validation
remain at the interchange boundary.

Full-song painting reads typed presentation objects. Legacy excerpt geometry
and component-face helpers still consume detached serialized trace/rig records.
Migrating those helpers remains explicit work, rather than a claim that every
old dictionary access has disappeared. This does not change the musical data
or introduce a per-song Python execution program.

## Verification

```sh
python -m unittest discover -s tests -v
python scripts/check_full_song_video.py --studio studios/wiggle.studio.json --output-dir build/studio-verification
python scripts/instrument_study.py vm legacy-check
python -m submediant album build/wiggle-modal/legacy-album/album.json --studio studios/wiggle.studio.json
```

Tests exercise real injected overrides and independent service instances, not
only mocks of compatibility wrappers. Full acceptance preserves the canonical
single WAVs, compares decoded ALAC sample for sample, checks full frame counts,
and compares reference proof frames. Platform/font/encoder differences still
preclude a general MP4-byte-parity claim.

Requirements: [STD-01 through STD-08](../requirements/studio-execution.md).
