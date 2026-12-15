# Submediant

A Python audio project for verified Wiggle playback and note-driven performances in reusable equipment studios.

## Luthier

[Luthier](docs/guides/luthier.md) is Submediant's physical modeling and analysis
pipeline: physical descriptions, optional reference corpora, performance-matched
studies and reference-energy percentile diagnostics.
Start with `luthier list --json` after installation, or
`python3 scripts/instrument_study.py luthier --help` from a checkout.
See the [extension guide](docs/guides/luthier-extension.md) for command and Config contracts.

## Foley production

[*Riverbed Resonance*](docs/guides/foley-riverbed-production.md) turns drips,
wind-driven bottles, tins and wet-sand rain into a 3:36 riverbed film score.
The [reproducible example](examples/foley/riverbed/README.md) includes the original
composition and camera-following stereo mix as part of our ongoing Foley work.
[Production cards](https://rl337.org/submediant/production-cards/index.html) collect
notes, experiments, short audio examples and permanent video-credit links.

## Run

Python 3.10+; installation includes NumPy, SciPy, and pyiv for audio. The current setup uses a local Python virtual environment; the repository does not provide a Dockerfile or Compose service. Install the optional video extra and FFmpeg separately to render MP4. See the [runtime setup guide](https://rl337.org/submediant/runtime-setup.html).

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e .
submediant audio sequence.json track.wav
submediant audio sequence.json track.wav --studio studios/wiggle.studio.json
submediant album album.json
submediant album album.json --out-dir renders

python -m pip install '.[video]'
submediant audio sequence.json track.wav --video track.mp4
submediant audio sequence.json track.wav --video track-led-city.mp4 --skin led-city
submediant video sequence.json led-city.mp4 --skin led-city --duration 8
submediant video sequence.json atomcore.mp4 --skin atomcore --duration 8
submediant video sequence.json circuit.mp4 --view circuit --duration 8
```

The original [Zigzag Fill](tests/fixtures/zigzag-fill.sequence.json) conformance
score exercises grouped drum and lead signals. It contains no sampled audio.
Keep ongoing musical work in [`local-music/`](local-music/README.md), which is
Git-ignored apart from its guide. Deliberately shared original music belongs in
`examples/` or `tests/fixtures/`; disposable test renders belong in `build/`.

Opt in to a complete movie with `audio ... --video song.mp4`; its lossless audio comes from the same execution as the WAV. See [full-song video setup and verification](docs/production/full-song-video.md). The `video` command renders excerpts up to 12 seconds. `--start` selects an excerpt in track seconds. The CLI defaults to an instrument view derived from the sequence. Use `--rig` to supply a [visual rig definition](docs/architecture/visual-rig.md) with named channels and housings. Choose `--view circuit` for the room circuit, or `--focus BUNDLE ASSET` for another graph. Both skins use the same 24 kHz render clock and signals. They lay out Wiggle components as physical gear, with quarter-inch-style cables and a separate scope fed by the master output. Parallel delay taps can share a chassis without merging their DSP. This is an offline video view, not a clone of the Wiggle editor or a new native Wiggle video format.

A [reusable studio](docs/architecture/studio-execution.md) supplies injectable instruments and effects for compatible song or album data. Studio descriptors select capabilities; song files do not import Python code.

The opt-in [modal recipe extension](docs/architecture/wiggle-modal-extension.md)
adds deterministic impulse-driven resonators through `studios/modal.studio.json`.
Generate an authored audition with `python3 scripts/instrument_study.py vm demo`.


A [musical equipment studio](docs/architecture/equipment-studios.md) performs note
data with configured instruments, amp/cabinet chains, room acoustics and skins.
Try the clean electric solo (bends, hand/string squeaks and quiet finger-lift
resonance) with:

```sh
python -m submediant audio examples/performance/slide-study.song.json build/solo.wav --studio studios/cedar-room.equipment.json --binding examples/performance/cedar.binding.json --video build/solo.mp4 --fps 12
```

## Report charts

Six research report paths use [Unchartable](https://rl337.org/unchartable/) for
shared PNG/SVG chart layout. Install `python -m pip install -e '.[charts]'`
on Python 3.11+; the `research`, `video`, and `skins` extras also include it.
Default retained equipment views use its symbols and vector drawing for meters
and signal plots. The visual extras pin published Unchartable `0.4.0`, including external SVG
skin packs and discovery. The nine equipment appearances are packaged, discoverable resources, with
shared widgets replacing their local material/control painters. Audio-only installation
continues to support Python 3.10. See the [adoption assessment](docs/architecture/unchartable-adoption.md)
for migrated reports, examples and equipment-rendering gaps.

## Verify

The [native fitted xylophone](docs/architecture/xylophone-equipment.md) performs
alongside bass and drums with live per-bar meters and normal audio/video export.
Run `python3 scripts/instrument_study.py equipment video` for both mallet demos.

An opt-in [physical instrument compiler study](docs/architecture/physical-instrument-compiler-study.md)
provides an experimental xylophone IDL, offline fitting and a reproducible
procedural audition. Reference AIFF analysis uses the optional `research` extra;
it does not require FFmpeg or change existing instruments.

```sh
python -m unittest discover -s tests -v
```

The [sequence format](docs/architecture/sequence-format.md) specifies PCM and timing semantics. [Interoperability requirements](docs/requirements/wiggle-interop.md) define the scope; [AGENTS.md](AGENTS.md) describes the inherited project workflow.

## API documentation

[Generate PCM from Python](https://rl337.org/submediant/python-api.html), browse the [public API reference](https://rl337.org/submediant/api.html), explore the [component rendering and widget gallery](https://rl337.org/submediant/component-rendering.html), or see the [CLI commands and examples](https://rl337.org/submediant/cli.html). [Stable citation links](https://rl337.org/submediant/documentation-links.html) are available for blog posts. Sphinx documentation is deployed by GitHub Actions after pushes to `main`. To build and verify locally with Python 3.12:

```sh
python -m pip install -e '.[docs]'
python scripts/check_documentation.py
```

## License

Submediant code is licensed under the [MIT License](LICENSE). Materials with their own license or attribution notices retain those terms.
