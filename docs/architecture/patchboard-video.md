# Signal-driven patchboard video

The video renderer observes the same integer PCM that the Python Wiggle runtime computes. Each frame represents a half-open interval on the sample clock. The final scope uses the corresponding master PCM; music, dry drums, room, and output panels use their respective actual buffers. Each card shows an observed directed-graph node, with cable activity derived from the feeding node's samples. A cable dot is an activity indicator, not an estimate of signal propagation delay.

The two scenes interpret Wiggle's patchboard as top-down physical gear. The style name is a CLI selector, not an on-screen title:

- **LED City**: matte-black 1990s stereo electronics on patterned linoleum, with glass readouts, segmented spectral bands, peak markers, and phosphor-style traces. The spectrum uses measured log-spaced FFT bands.
- **Vacuum Tube Core**: worn pedals on textured concrete, with cream silkscreen, rotary controls, analog VU needles, glowing tubes, and small shadows.

Devices are deliberately staggered like hand-placed gear rather than aligned to graph columns. Quarter-inch-style plugs have visible barrels and a short strain relief. Patch cables begin and end aligned with their plug barrels, follow rounded Bézier bends, and take up surplus length in loops. Rubber jacket colors vary independently of moving signal indicators. Parallel delay lines share a physical multi-tap enclosure with distinct ports; the DSP graph and tap ordering are unchanged. The scope is a separate physical unit cabled to the master output, not to the room-only return.

The default CLI view discovers separate source devices, with an optional [visual rig definition](visual-rig.md) to give them named groups and shared enclosures. There is no implicit album-specific drum kit or voice assignment. The music devices feed a Voice Mixer, whose output is the actual music bus. Scopes for individual channels show observed component traces, not isolated post-mix stems. Selectors, knobs, and faders display serialized settings; the video does not edit them.

The same trace feeds both skins. The optional presentation never modifies the synthesis, audio output, or content identity. The two skins can be compared on the same six-second sequence excerpt:

```sh
python examples/export_harbor_rig.py sequences/B4.json black-canal.rig.json
submediant video sequences/B4.json led-city.mp4 --rig black-canal.rig.json --start 34.416 --duration 6 --skin led-city --title 'Black Canal'
submediant video sequences/B4.json tube-core.mp4 --rig black-canal.rig.json --start 34.416 --duration 6 --skin vacuum-tube-core --title 'Black Canal'
```

Install the optional Pillow extra and make FFmpeg available on PATH. Video currently focuses one graph occurrence at a time, with the timeline mixer continuously visible. `--view circuit` shows the room graph; `--focus BUNDLE ASSET` picks another graph. An interval without a selected graph shows the master/mixer panel and identifies the graph view as inactive. This first version supports excerpts up to twelve seconds (default twelve or the remainder of the track). It does not lay out every occurrence in a full album on one screen. Frame encoding is H.264 in an MP4 with a lossless ALAC track containing exactly the corresponding PCM range; a final partial video frame is rounded up to one video interval, without padding or trimming the audio.
