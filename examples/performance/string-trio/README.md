# Thread of Dusk — accepted string trio audition

This is the accepted 274-note violin/viola/cello arrangement with authored
Awkward/GOAT passages, bow-color/contact development and late-note pitch bounces.
The score and extracted family profiles come from the original Submediant research
fixture at `eb16c7e061943068775a5942e4defe1ffa2e06f0`, with adaptations recorded in
[the acceptance manifest](../../../docs/architecture/accepted-bowed-baseline.json).
The profile evidence pins identify that revision's `harmonic-fit.json` and
`pizz_profiles.json`; no recordings or ignored build inputs are needed for playback.

From the checkout root, with normal project dependencies and FFmpeg installed:

```sh
python scripts/check_string_trio.py --video
```

Omit `--video` to verify just the accepted WAV. Generated files stay in ignored
`build/string-trio/`; the WAV hash is checked against the acceptance manifest.
The audition helper composes typed upper-string definitions through the normal
Config-injected equipment path. It does not register production violin/viola JSON
kinds. Upper-string modal body stages remain bypassed; cello retains its body.
See [scope, exact settings and evidence](../../../docs/architecture/accepted-bowed-baseline.md).

## Wider dynamics edition

`thread-of-dusk-dynamics.song.json` is the current authored dynamics variation.
It retains all 274 notes, pitches, timing, slurs, bends and Awkward/GOAT tags.
`thread-of-dusk-dynamics.json` specifies phrase velocity contours and shared-stroke
swells: violin solo beats 8–36, viola 36–64, cello 64–92, then a fading coda.
Accompaniment is quieter. The original pinned score above remains reproducible.

With the project environment active, regenerate notation and render the frozen
physical models from the completed local research artifacts:

```sh
PYTHONPATH=src:. python -m scripts.render_trio_dynamics author
OPENBLAS_NUM_THREADS=1 PYTHONPATH=src:. python -m scripts.render_trio_dynamics render build/luthier-trio-dynamics-new
```

Rendering requires `build/luthier-family-body-v5` and
`build/luthier-violin-trio-v1`; this is an experimental offline audition, not a
production instrument promotion. The renderer checks original-score stem replay,
regenerates all three instruments with their frozen models, verifies exact source
block replay, and preserves room/mixer settings. A single common headroom gain
applies to both the new mix and the accompanying prior-mix comparison. No
per-stem or per-section normalization is used.

The v1 audition's active solo-window 10th–90th-percentile RMS spans widen from
5.75 to 9.66 dB (violin), 10.84 to 15.17 dB (viola), and 8.95 to 10.86 dB (cello).
These use 104, 118 and 109 matching 100 ms windows respectively, contained
within solo notes; short notes and rests are excluded. They are passage
statistics, not calibrated instrument dynamic limits.
