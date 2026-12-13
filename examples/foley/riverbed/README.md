# Riverbed Foley production: Riverbed Resonance

An original 3:36 production by Richard Lee, deliberately shared as a Foley
composition example. The frozen score retains the historical title *Cave of Small Hours* from its
origin in a cave-entrance study;
the finished film takes place in an **open field along a riverbed**.

Thirty containers provide 18 struck-glass voices, four tin percussion voices,
and eight wind-driven glass voices. The resolved score contains 1,094 vessel
impacts, 5,299 wet-sand rain contacts and 78 wind envelopes. All sound is
procedural; the example contains no recorded audio samples.

From a checkout with Submediant installed, run:

```sh
python examples/foley/riverbed/render.py --validate-only
python examples/foley/riverbed/render.py --output build/music/riverbed-example/v1 --start 84 --seconds 12
```

This renders the complete performance, then crops `excerpt.wav` from the same
PCM16 samples as `listen.wav`. It preserves wind noise position, filter state,
ring-downs and camera time. `--start`/`--seconds` do not restart the performance.
Use a new output directory for each render. No sibling Waxworks checkout,
private musical workspace, existing render or network connection is required.
Byte-identical reproduction was verified in the reference runtime recorded in
`provenance.json`. The source-hash guard rejects drift; identical floating-point
output across all platforms and library versions is not guaranteed.

Outputs include a stereo 48 kHz/24-bit `master.wav`, five full-length stems,
PCM16 `listen.wav`, an optional PCM16 `excerpt.wav`, the supplied composition,
contact/camera/placement data, spatial controls, renderer ledger, timing
sidecar, validation and run provenance. Sum the five stems at unity. Dither
allows up to nine integer LSBs of difference from the separately quantized
master. Full-render and excerpt playback both begin at their own file time zero;
`validation.json` records the excerpt's offset into the original composition.
Generated files remain under ignored `build/` and are not committed.

| Song time | Gesture |
| --- | --- |
| 0:00–0:12 | Scattered sounds |
| 0:12–0:20 | A sad song emerges |
| 0:20–1:24 | Sparse minor-key glass phrases |
| 1:24–2:28 | Denser, angrier tin rhythms and dissonance |
| 2:28–3:16 | Sad melody returns |
| 3:16–3:36 | Rhythm dissolves into scarce contacts and silence |

## Camera and synchronization

`data/` contains the original score plus the final Waxworks camera, placements
and accepted contact positions. Source IDs bind sound to the visible object,
not to an arbitrary stereo track. The clock is integer 48 kHz sample frames;
picture frame 1 is sample 0 at 24 fps. There are 5,184 displayed frames and
5,185 camera boundary samples, including the 216-second endpoint.

Camera eye and target interpolate linearly at subframes, matching the film's
sampler. A normalized Z-up camera basis drives equal-power panning and softened
distance gain, with an artistic floor so off-camera music remains audible.
Per-object gains interpolate at 240 Hz throughout each sound; rain evaluates
camera position per sample. The picture lens does not control sound level.
Short, quiet outdoor reflection taps replace the earlier cave reverberation.
There is no Doppler, acoustic arrival delay, terrain occlusion or binaural HRTF.

The timing sidecar is a supplied example interchange, not a general Waxworks
importer. The original film, meshes, labels and scene-production code are not
included. The documentation still is separately credited in its asset notice.
`provenance.json` records the original film/scene hashes and source-plan identity;
those historical validation records are not a fresh verification of an absent
movie. The renderer independently verifies the distributed input hashes and
all regenerated mono source hashes before export.

## What is modeled

Vessel geometry and liquid displacement estimate air-cavity frequencies.
Struck-glass pitches, shell modes, losses and wind harmonic voicings are authored
musical choices. The glass is represented by bottle forms, not solved wide-mouth
jars. Liquid viscosity is retained as a parameter but does not change damping;
there is no liquid-loaded wall solve, slosh, jet feedback or water-surface impact
model. Wet-sand rain is a muffled filtered-noise contact hypothesis. None of
these choices claims a measured material match or calibrated sound pressure.

The reusable study models live in `submediant.luthier_vessels`,
`submediant.luthier_can_contact` and `submediant.vessel_liquids`.
The [production guide](../../../docs/guides/foley-riverbed-production.md)
connects this example to the ongoing Luthier Foley work.
