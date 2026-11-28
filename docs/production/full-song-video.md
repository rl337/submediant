# Render a song and its full-length video

Use one verified execution of the serialized song for both outputs. Add
`--studio studios/wiggle.studio.json` to choose the shared reusable
[studio environment](../architecture/studio-execution.md):

```sh
python -m submediant audio path/to/sequence.json song.wav --video song.mp4
```

Choose the other skin with `--skin led-city`:

```sh
python -m submediant audio path/to/sequence.json song.wav --video song-led-city.mp4 --skin led-city
```

The opt-in video is a 1680 × 720 cabinet at 24 fps (Atomcore by default), H.264 video with
**lossless ALAC audio**. The decoded mono, 16-bit, 24 kHz audio matches the WAV
sample for sample. This is an offline Submediant visualization, not a Wiggle
video interchange format. No AAC conversion is performed.

Without `--video`, audio execution and dependencies are unchanged. The existing
`video` command retains its 12-second excerpts, `--start`, `--duration`, `--rig`,
`--view`, `--cover`, `--focus`, and LED City / Atomcore skin options. Full-song
exports use the new shared cabinet. Both commands accept `--skin`; the other
excerpt flags belong to `video`. On `audio`, `--skin` requires `--video`.

## Fresh-checkout setup

The current setup runs Python and FFmpeg locally, in the same host environment.
The repository does not provide a Dockerfile, Compose service, or container
launcher. The video extra installs Pillow; FFmpeg is a separate executable that
must be available as `ffmpeg` on PATH to the Python process.

Use Python 3.10 or newer in a virtual environment. On macOS, install Python and
FFmpeg with Homebrew; on Debian/Ubuntu Linux, install the distribution packages:

```sh
# macOS
brew install python ffmpeg

# Debian/Ubuntu Linux
sudo apt-get update
sudo apt-get install python3 python3-venv ffmpeg fonts-dejavu-core

# Both platforms, from the repository root
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[video]'
python -c "import shutil; print(shutil.which('ffmpeg'))"
ffmpeg -hide_banner -encoders
```

FFmpeg must include `libx264` and `alac`. NumPy and SciPy are installed for audio;
SciPy supplies the calibrated percussion filters. Pillow is installed by the
video extra. DejaVu Sans and DejaVu Sans Mono make typography
more consistent; install the same fonts on macOS if matching Linux reference
frames matters. Pillow otherwise uses its fallback font. Audio parity is
checked against the sequence's pinned hash. MP4 byte parity across systems is
not guaranteed: fonts, Pillow, and FFmpeg versions affect video output.

If the Python check prints `None`, FFmpeg is not available to the renderer.
An FFmpeg binary bundled by `imageio-ffmpeg` is not automatically discovered;
expose it as `ffmpeg` on PATH or install FFmpeg separately. The historical
macOS validation below used that bundled binary, rather than a Docker container.

The two complete singles can be rendered from the root with:

```sh
mkdir -p build/singles
python -m submediant audio songs/nikolai-rimsky-korsakov/flight-of-the-bumblebee/arrangements/tumble-of-the-bumblebee/sequence.json build/singles/tumble.wav --video build/singles/tumble.mp4
python -m submediant audio songs/edvard-grieg/in-the-hall-of-the-mountain-king/arrangements/violin-harmony/sequence.json build/singles/mountain.wav --video build/singles/mountain.mp4
```

Keep generated media, proof frames, and caches under the ignored `build/`
directory. No prerecorded master or meter cache is needed.

## Cabinet data and artwork

The full renderer discovers `full-video.json` beside the sequence. Override it
with `--video-config path/to/full-video.json`. This is a separate, versioned
contract from the existing excerpt `visualRig` / `--rig` metadata.

Without a full-video config, devices are grouped by source bus and asset bundle,
with no instrument-name guesses. Each bus supports five groups; larger graphs
show the first four bundles in sorted order and collect the rest in a labeled
**Other sources** group. The fixed music, dry drum, wet return, master, and scope
panels stay in place even when one source bus is silent. Legacy PCM and nested
Soundscape assets work without recipe controls.

The adjacent `cover.png` is decoded before playback. It must be square, at most
4096 pixels per side. It appears in the reserved jewel case at the right of the
cabinet. With no cover, the jewel case carries the song title on masking tape.
An invalid cover produces an error rather than silently substituting an image.

A config describes presentation only; it cannot change synthesis, event gains,
trims, routing, or PCM. Its version-1 fields are:

- `version`: integer `1`.
- `title`, `credit`: displayed text; credit may be empty.
- `groups`: one to five groups for each populated source bus, up to ten total.
  Each has a unique `id`, `bus` (`music` or `drums`), `label`, optional `caption`,
  and nonempty `sources`. Each source names an exact `bus`, `bundle`, and `root`.
  Every placed source must belong to exactly one group. Unplaced or duplicated
  memberships are errors. Group IDs cannot use the reserved panel names below.
- Optional group `representative`: `bundle`, `root`, and `nodes` (up to two exact
  recipe node IDs). The asset must belong to that group. Displayed control
  values come directly from its verified graph. A representative is a fixed
  example of that instrument's settings, not an automation trace of every note.
- Optional `panels`: label/caption objects for `music`, `kit`, `room`, `output`,
  and `scope`. Common cabinet geometry and cable routing live in the package.
- Optional `roomNodes`: up to two exact room-recipe node IDs for fixed controls.
- Optional `chapters`: ordered `{ "frame": 0, "name": "Opening" }` objects.
  Frames are integer audio samples, unique, within `outputFrames`, starting at
  zero. Omission produces a single Performance chapter.

Both checked-in singles supply complete examples. The original
`render-patchboard.py` scripts remain comparison references; normal execution
does not import or run them.

## Signal clock and output safety

The observer receives the exact rounded, gained event contribution that enters
the timeline bus. It accumulates source groups without running their assets
again. The voice mixer, dry drum cable, wet-return meter, master meter, and scope
read the actual buffers produced by playback. Individual drum-lane displays are
post drum gain; rounding those lanes independently can differ slightly from the
actual summed drum bus. The kit cable always uses the real bus.

Frame `i` uses sample interval `[floor(i * 24000 / fps), floor((i+1) * 24000 / fps))`,
clipped to the output length. Both skins show the master through that interval's
end; chapters change at the interval's start. Meter ballistics and moving cable
lights are display effects. The final frame includes the final audio sample.
There are `ceil(outputFrames * fps / 24000)` frames, so video may extend less than
one frame past the audio. Full exports use neither `-shortest` nor an audio
truncation option.

Dependencies, cover, config, encoder availability, and path aliases are checked
before synthesis. Inputs and outputs must be different files, including symlink
and hard-link aliases. WAV and MP4 are staged beside their destinations, then
published after the encoder succeeds. Playback, drawing, or encoder failure
leaves existing destinations intact and removes temporary output. Each final
replacement is atomic; the pair of replacements is not a filesystem transaction.
RGB frames stream one at a time. Source arrays are bounded by the supported
240-second song length, reduced to meter levels, and released before encoding.

## Verification

The CI-equivalent command includes fast full-song regressions and existing
excerpt/audio tests:

```sh
python -m unittest discover -s tests -v
```

For the slower complete acceptance check:

```sh
python scripts/check_full_song_video.py
```

It executes both canonical singles using the normal CLI, verifies their pinned
WAV digests, decodes each MP4's audio and compares every sample and sample count,
checks video frame counts and first/12s/120s/final timestamps, then runs both
unmodified reference scripts end to end from copies under `build/`. It checks
the reference movies' decoded audio too, saves proof PNGs, compares their case, source, rhythm, scope, and chapter
regions, and writes `build/full-song-verification/verification.json`. Inspect the
proofs for panel stability, artwork, chapter text, and scope synchronization.
`--reuse` can reuse already exported new movies while rebuilding the references.

The default Atomcore cabinet retains the reference device positions, cables, controls,
meter mapping, scope, and artwork. It normalizes the title/footer placement and
font size across songs and uses readable group labels in the voice mixer. Small
meter differences from the reference's float32 RMS are possible because energy
reduction uses float64. The audio remains exact. LED City uses the same device groups, cover, chapters,
meters, and sample clock, with a tiled floor, dark chassis, segmented LED levels,
and an electronic waveform/spectrum monitor. The sample-derived final
partial frame and ALAC track preserve the full tail.

The full acceptance run on November 19, 2026 used a fresh branch checkout on
macOS arm64, Python 3.13.18, NumPy 2.5.5, Pillow 13.0.0, and FFmpeg 9.0 (the local
FFmpeg binary was supplied by imageio-ffmpeg, outside the project dependencies).
All 62 automated tests passed. Both full exports and both independently encoded
reference movies decoded to exactly the approved samples:

- Tumble: WAV SHA-256 `c77a8bf02fd96282373f8a2991033fa216a2dd60c69341b49f720906bd3690f7`;
  5,747,764 audio samples (239.4901667 seconds), 5,748 video frames (239.5 seconds).
- Mountain King: WAV SHA-256 `b1790da284484e887a185c4e061c0e82026ae3543fdfac589adafe69a54fda61`;
  5,703,437 audio samples (237.6432083 seconds), 5,704 video frames (237.6666667 seconds).

First, 12-second, 120-second, and final proofs showed stable groups and complete
cover placement. Mountain King's scope, rhythm, and chapter regions matched the reference pixels
at all four times. Tumble's corresponding regions differed by less than 1.0 on
average per RGB channel, with matching timing and displayed content. Source-panel differences averaged less than 0.08 per RGB
channel on the 0–255 scale; the largest case-region difference averaged less
than 0.001. Differences outside those regions are the normalized title/footer
and readable mixer labels described above. Linux setup is documented but was
not executed in this macOS validation run.
