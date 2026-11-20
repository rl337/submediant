# Signal-driven patchboard video

The video renderer observes the same integer PCM that the Python Wiggle runtime computes. Each frame represents a half-open interval on the sample clock. The final scope uses the corresponding master PCM; music, dry drums, room, and output panels use their respective actual buffers. Each card shows an observed directed-graph node, with cable activity derived from the feeding node's samples. A cable dot is an activity indicator, not an estimate of signal propagation delay.

The two scenes interpret Wiggle's patchboard as top-down physical gear. The style name is a CLI selector, not an on-screen title:

- **LED City**: matte-black 1990s stereo electronics on slightly tilted patterned linoleum, with handwritten masking-tape floor labels, glass readouts, segmented spectral bands, peak markers, and phosphor-style traces. The spectrum uses measured log-spaced FFT bands.
- **Atomcore**: worn, roomy hardware enclosures on textured concrete with skewed blue painter’s tape marked in black ink. Parameter settings are encoded by the positions of knobs, dials, or switches; numeric windows use seven-segment digits. Analog meter needles show each device’s output level, with no decorative vacuum-tube glow. The final CRT monitor pairs a triggered waveform with a swept spectrum trace from the same post-mix PCM.

Both kinds of tape are painted onto the floor before device shadows, cables, and enclosures, so wiring crosses over the tape. Devices are deliberately staggered like hand-placed gear rather than aligned to graph columns. Atomcore also turns enclosures a few degrees left or right, consistently per device, with the plugs and cable approaches following the new socket positions. Quarter-inch-style plugs have visible barrels and a short strain relief. Patch cables begin and end aligned with their plug barrels, follow rounded Bézier bends, and take up surplus length in loops. Rubber jacket colors vary independently of moving signal indicators. Parallel delay lines share a physical multi-tap enclosure with distinct ports; the DSP graph and tap ordering are unchanged. The scope is a separate physical unit cabled to the master output, not to the room-only return. Atomcore’s CRT uses a rolling window of up to 4,096 samples and a Hann-windowed FFT, drawn as a logarithmic sweep from 20 Hz through the renderer’s 12 kHz Nyquist limit. The time trace shows recent waveform shape, not frequency response.

The default CLI view discovers separate source devices, with an optional [visual rig definition](visual-rig.md) to give them named groups and shared enclosures. There is no implicit album-specific drum kit or voice assignment. The music devices feed a Voice Mixer, whose output is the actual music bus. Scopes for individual channels show observed component traces, not isolated post-mix stems. Selectors, knobs, and faders display serialized settings; the video does not edit them.

Existing commands that use `--skin vacuum-tube-core` select Atomcore as a compatibility alias. The same trace feeds both skins. The optional presentation never modifies the synthesis, audio output, or content identity. The two skins can be compared on the same six-second sequence excerpt:

```sh
python examples/export_harbor_rig.py sequences/B4.json black-canal.rig.json
submediant video sequences/B4.json led-city.mp4 --rig black-canal.rig.json --start 34.416 --duration 6 --skin led-city --title 'Black Canal'
submediant video sequences/B4.json atomcore.mp4 --rig black-canal.rig.json --start 34.416 --duration 6 --skin atomcore --title 'Black Canal'
```

Install the optional Pillow extra and make FFmpeg available on PATH. Video currently focuses one graph occurrence at a time, with the timeline mixer continuously visible. `--view circuit` shows the room graph; `--focus BUNDLE ASSET` picks another graph. An interval without a selected graph shows the master/mixer panel and identifies the graph view as inactive. This first version supports excerpts up to twelve seconds (default twelve or the remainder of the track). It does not lay out every occurrence in a full album on one screen. Frame encoding is H.264 in an MP4 with a lossless ALAC track containing exactly the corresponding PCM range; a final partial video frame is rounded up to one video interval, without padding or trimming the audio.

## Jewel case in the instrument view

The component view leaves the circuitry in place and adds a spot on the same
floor for a CD jewel case. It uses a square `cover.png` beside the sequence
when present. Use `--cover path/to/cover.png` to choose explicit single or album
art. Artwork is a local image, not in the sequence or its audio hash. In the
absence of cover art, the case uses tan masking tape and the track name in
black handwritten lettering above the visible disc recess and snap hub; it
never invents a cover. The whole case gets a stable, slight tilt so it sits
naturally alongside the gear. Set `--title` to the
actual track title for opaque filenames or when film credits need exact casing.

The instrument video is 1680 × 720 to fit the case without covering cables or
controls. The circuit view stays 1280 × 720 and has no jewel case.
