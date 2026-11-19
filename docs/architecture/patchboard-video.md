# Signal-driven patchboard video

The video renderer observes the same integer PCM that the Python Wiggle runtime computes. Each frame represents a half-open interval on the sample clock. The final scope uses the corresponding master PCM; music, dry drums, room, and output panels use their respective actual buffers. Each card shows an observed directed-graph node, with cable activity derived from the feeding node's samples. A cable dot is an activity indicator, not an estimate of signal propagation delay.

The visual design carries over the modular rack, input and output jacks, port labels, and patch cables of Wiggle's appliance board. Two presentation styles are supported:

- **LED City**: segmented spectral bands, peak markers with persistence, signal traces, dark glass and fluorescent channel colors. The equalizers use measured log-spaced FFT bands, not noise or placeholder animation.
- **Vacuum Tube Core**: analog-style needles, warm chassis and tubes whose intensity responds to measured level with release smoothing. Filter and oscillator scopes remain visible.

The same trace feeds both skins. The optional presentation never modifies the synthesis, audio output, or content identity. The two skins can be compared on the same four-second sequence excerpt:

```sh
submediant video sequences/B4.json led-city.mp4 --start 94 --duration 4 --skin led-city --title 'Black Canal'
submediant video sequences/B4.json tube-core.mp4 --start 94 --duration 4 --skin vacuum-tube-core --title 'Black Canal'
```

Install the optional Pillow extra and make FFmpeg available on PATH. Video currently focuses one graph occurrence at a time, with the timeline mixer continuously visible. It defaults to the room graph; `--focus BUNDLE ASSET` picks another graph. An interval without a selected graph shows the master/mixer panel and identifies the graph view as inactive. This first version supports excerpts up to twelve seconds (default twelve or the remainder of the track). It does not lay out every occurrence in a full album on one screen. Frame encoding is H.264 in an MP4 with a lossless ALAC track containing exactly the corresponding PCM range; a final partial video frame is rounded up to one video interval, without padding or trimming the audio.
