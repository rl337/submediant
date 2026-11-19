# Submediant

A Python reboot of the ChucK-inspired audio project. This first compatibility lane plays serialized Wiggle graphs and song timelines; it does not replace the native Wiggle assets, or define the later composition workflow.

## Run

Python 3.10+ and NumPy for audio. Install the optional video extra and make FFmpeg available on PATH to render MP4.

```sh
python -m pip install .
submediant audio sequence.json track.wav
submediant album album.json
submediant album album.json --out-dir renders

python -m pip install '.[video]'
submediant video sequence.json led-city.mp4 --skin led-city --duration 8
submediant video sequence.json tubes.mp4 --skin vacuum-tube-core --duration 8
submediant video sequence.json circuit.mp4 --view circuit --duration 8
```

A compressed, graph-only *Black Canal* input is at `tests/fixtures/black-canal.sequence.json.gz`. Decompress with `gzip -dc tests/fixtures/black-canal.sequence.json.gz > black-canal.json`. The 11-track Harbor After Hours sequence archive in ChatGPT Library is the full album fixture. No prerecorded audio is needed for either input.

Experimental video currently renders excerpts up to 12 seconds. `--start` selects an excerpt in track seconds. The CLI defaults to an instrument view derived from the sequence. Use `--rig` to supply a [visual rig definition](docs/architecture/visual-rig.md) with named channels and housings. Choose `--view circuit` for the room circuit, or `--focus BUNDLE ASSET` for another graph. Both skins use the same 24 kHz render clock and signals. They lay out Wiggle components as physical gear, with quarter-inch-style cables and a separate scope fed by the master output. Parallel delay taps can share a chassis without merging their DSP. This is an offline video view, not a clone of the Wiggle editor or a new native Wiggle video format.

## Verify

```sh
python -m unittest discover -s tests -v
```

The [sequence format](docs/architecture/sequence-format.md) specifies PCM and timing semantics. [Interoperability requirements](docs/requirements/wiggle-interop.md) define the scope; [AGENTS.md](AGENTS.md) describes the inherited project workflow.
