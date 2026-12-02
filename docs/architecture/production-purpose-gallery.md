# Production purpose visualization gallery

The gallery supplies concrete study previews for all six purposes in
[the production video plan](production-video-purposes.md). Its recordings are
reusable observations; changing the visualization does not regenerate audio.
These are scratch presentations of release-oriented material, **not complete
RPF eight-view release presentations or 360° exports**.

## Musical examples and presentation choices

- **Instrument experiment:** Cedar Changes, one accepted physical Cedar guitar.
  The existing 1080p jazz study remains available. A new 854×480 derivative
  alternates its unscaled native instrument face and retained output analysis
  every five seconds. It preserves the full original performance and decay.
- **Solo:** the complete 40-second Lanterns by the Shore ukulele performance,
  captured in an authored treated room; complete native board at 4K, 12 fps.
- **Small ensemble:** the complete Wood, Wire and Time xylophone/bass/pocket-drums
  trio; complete native board at 4K, 12 fps.
- **Environment/mastering experiment:** the same retained trio mix feeds two
  child masters. A bypasses compression; B uses linked 2:1 compression at
  −32 dBFS. Both have EQ bypassed, the same limiter and 24 kHz PCM24 delivery,
  no target loudness adjustment and no audition gain. A then B repeat the
  entire source passage, including each master's full flush. This is explicitly
  **not loudness matched**. The main view shows actual compressor input/output
  samples and the measured window RMS change, rather than a nominal curve;
  1080p, 12 fps.
- **Medium performance:** the opening of After the Count-in, with its original
  rhythm guitar, physical Cedar lead, bass and rock kit; 4K, 8 fps.
- **Large performance:** a six-role arrangement of the same opening, adding
  independently authored ukulele offbeat responses and marimba roots/fifths;
  4K, 8 fps. The kit counts as one participant.

The two Count-in examples are authored opening previews, not extracts from a
previously executed full performance. Only events starting before 20 seconds
are selected; their original durations and releases remain intact. Subsequent
initiations are omitted and all instrument/capture tails remain. The original
80-second quartet score is unchanged. The sextet's extra parts follow its
96 BPM C–G–Am–F changes.

Sizes and frame rates are choices in the gallery's injected presentation data,
not properties of the musical performances or the six purpose presets.

## Views and observations

Viewer-facing solo, trio, quartet and sextet performances use the complete native
hardware board: every instrument remains visible and animated together, with
amplifiers, compact microphone receiver faces, the horizontal stereo console and
the existing six-component mastering row across the bottom. The four performance
examples use 3840×2160 to preserve native widget dimensions. The experiments retain
their focused diagnostic views. This follows RPF-14.

The microphone projection preserves every original field ID, signal reference,
port, child and internal connection. It presents concise direct-path text and a
true mono LED meter; complete reflected paths remain in retained/context data.
Existing native measurement, packing, socket allocation and cable validation are
reused. An explicit render-only packing order fits the sextet; the default packing
behavior remains unchanged. The viewer board omits diagnostic musical-input cards
and moves its verbose routing legend to the trailing context. Its shorter header
leaves room for actual hardware; no equipment, acoustic paths or audio cables are
cropped. Every widget remains at native size.

The four performance mixes remain untouched. Separate `presentation-master`
observation bundles and `master.wav` files derive from those verified floating
mixes. EQ and compression are explicitly bypassed to preserve their dynamics;
protective limiting and qualified 48 kHz PCM24 conversion/dither are actual stages.
No loudness gain is requested. The mastering row uses native-clock retained stage
samples and the real mastering report, including fixed whole-track measurements.
Later visual revisions trap source execution and mastering entry points.

The experimental comparison shows actual compressor input/output samples, window
RMS change, delivered waveform/spectrum, stereo levels and centered correlation.
Its A/B timeline maps presentation samples to each branch independently. Undefined
correlation remains undefined. Native visual geometry is preflighted against the
retained configuration; obsolete-runtime native-face replay is not promised.

Every movie trails the entire performance/tail with five seconds of recording
routing and five seconds of room positions. The ensemble routing overview groups
acoustic relationships into a clearly labeled physical field, **not an electrical
bus**. Every microphone hears every emitter: nine separate trio relations or
36 sextet relations. `visuals/routing-paths.json` preserves every underlying
source/target endpoint, gain and compiled capture description. Source/amp chains
and microphone-to-console cables remain electrical. The existing retained room
painter shows actual positions, capsule directions and effective materials.
The compact Cedar derivative uses separately authored readable 480p context cards.

The recorder now qualifies the concrete ukulele, xylophone, marimba, pocket-kit
and current version-2 rock-kit profiles. Short fixture tests compare direct and
retained PCM, every visible hardware observation, reopening and zero-DSP replay.
Legacy version-1 rock-kit retention is not qualified. Native musical models and
their sound parameters are unchanged.

## Reproduce and inspect

From the checkout, using the project environment and an explicitly available
FFmpeg with libx264, ALAC and AAC:

```sh
PYTHONPATH=src .venv/bin/python scripts/render_purpose_gallery.py \
  --record --faces --master --render --ffmpeg build/recording-tools/ffmpeg

# Requires the existing Cedar study; build it with render_cedar_jazz.py if absent.
PYTHONPATH=src .venv/bin/python scripts/render_compact_cedar.py \
  --ffmpeg build/recording-tools/ffmpeg

# Refresh the gallery index, or select one case with --case small.
PYTHONPATH=src .venv/bin/python scripts/render_purpose_gallery.py
```

The gallery defaults to ignored `build/purpose-gallery/`. `index.html` presents
all six movies; `gallery.json` identifies their purpose, participant count,
size and artifact role. Each case retains `recording.json`, observations,
original mix and separate master WAVs, lossless ALAC movies, labeled AAC playback derivatives,
`study.json`, exposure/provenance and native/decoded proof frames. Comparison
masters remain separately reusable. Inputs live under
`examples/performance/purpose-gallery/`; generated media is not source material.

Visual revisions use `--render` without `--record` or `--master`. Geometry preparation uses
`--faces`; it creates no audio. The code checks full decoded lossless PCM,
complete video frame counts, first/last context cut images and decoded AAC
clock/extent/nonzero headroom, decoded/source similarity and copied video
stream identity. It also proves the comparison audition is the
unchanged concatenation of the original master PCM streams. `--verify` repeats
media checks without either audio or video rendering.

Future work includes broader reference-comparison policies, audio-only creative
approval, complete eight-mode release scheduling and orientation-aware 360°
video. These example previews do not qualify those capabilities.

[Independent implementation review](production-purpose-gallery-review.md) records
findings, fixes and validation scope.

## Historical mastering-clock correction

Earlier retained master offers mixed native-clock latency/tail counts with an
output-clock timeline. The current producer converts each quantity exactly into
production frames, separately for each stage extent. The gallery's new
`*-clock-v2` bundles reuse every original snapshot/sample payload and execution
provenance; all payload and audio hashes match. Old bundles remain untouched.
`observation-corrections.json` selects roles explicitly and binds external
correction provenance. The four performance child masters and the two experimental
masters have corrected metadata. Reconstructed complete native proof frames match
the already encoded pictures pixel-for-pixel, so no audio or video regeneration
is needed for the correction.

For an existing historical gallery, run `render_purpose_gallery.py --correct-clocks`
with the same output/tool configuration before visual replay. Fresh recordings
already use the correct units. The correction traps source and mastering execution.
Unrepresentable integer clock conversions fail rather than silently round.
