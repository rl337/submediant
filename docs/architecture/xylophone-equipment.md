# Perform with the fitted xylophone

The xylophone is native EquipmentStudio equipment: `EquipmentDefinition` →
`MalletInstrumentDefinition` → `XylophoneDefinition`. Bind an ordinary percussion
part containing pitched `Note` objects to a `kind: "xylophone"` device, using
voices `bar-65` through `bar-83` (F4–B5). Route its `out` like any other instrument.
Its settings are `level` (0–1), `mallet` (`hardrubber` or `rosewood`), `skin` and
`showComponents` (default true). Normal model version is `1`.

The original eight-bar **Wood, Wire and Time** fixture combines xylophone, solid
wood bass and Pocket drums. Its 16-second score has an explicitly authored roll
and closing dyad, plus Awkward/GOAT spans. The complete render is 17.203 seconds,
including natural tails. Both mallet studios use the same score and binding.

```sh
python3 scripts/instrument_study.py equipment check
python3 scripts/instrument_study.py equipment video
```

Video requires FFmpeg on PATH; alternatively pass `--ffmpeg /path/to/ffmpeg`.
Outputs live in `build/xylophone-equipment/`. `*-playback.mp4` uses AAC-LC for
playback; the other MP4 retains sample-exact ALAC. The verification command
decodes all audio, checks the entire frame clock and ordinary CLI equivalence,
and extracts proof frames. The ordinary installed CLI works too:

```sh
submediant audio examples/performance/xylophone-trio/song.json build/trio.wav --studio examples/performance/xylophone-trio/hardrubber.equipment.json --binding examples/performance/xylophone-trio/binding.json
submediant audio examples/performance/xylophone-trio/song.json build/trio.wav --video build/trio.mp4 --fps 12 --studio examples/performance/xylophone-trio/hardrubber.equipment.json --binding examples/performance/xylophone-trio/binding.json
```

The navy family finish takes color and hardware cues from the user's reference
photo: a dark blue enclosure, silver trim, pale labels and black rotary controls.
It uses the existing typed amp renderer and shows the actual level control and
19 observed bar meters. It does not reproduce the photographed product's logo
or imply its synthesis controls. The ensemble uses interface-only panels to
keep internal bar sockets out of the performance view; full inspection remains
available through `showComponents: true` without changing audio or signals.

## Execution and evidence

`data/xylophone/effective-tilt-v2.json` packages synthetic integer VM recipes,
not recorded samples. The native provider replays the accepted empirical-tilt
candidate from the [fitted bridge](fitted-mallet-bridge.md), checks unit-strike
WAV hashes, and retains immutable finite response kernels for the used pitches.
Native block playback adds overlapping strikes in fixed order. Its 600,000-sample
bank limit (4.8 MB float64) and 12-million VM-work limit apply per instrument;
temporary sequential preparation arrays and block scratch are additional.
This is bounded prepared-response playback, not continuous modal recurrence.

Config hooks select the kernel provider, recipe renderer, preparation options
and factory. Changed PCM requires a deliberately new pinned profile; renderer
substitution cannot silently bypass existing evidence. Factory/provider identities
participate in native render identity. Kernel ownership is per render, with no
cross-session cache. The native attack interpreter changes velocity only; the
earlier offline mallet adapter's upper-mode balance is a separate workflow.

The promoted profile retains the frozen-study digest and a separate parameter
identity. Its original held-out fitting was not rerun or redefined. Core transfer
acceptance covers pitches 65–83 and unit-strike replay; it does not establish
new physical accuracy at arbitrary velocities or extrapolated registers.
Reference dataset licensing is still unresolved (published Iowa terms are not
a standard license). Bar geometry, mallet force/contact and recording-chain
measurements remain missing. No reference recordings are shipped. These are
effective fitted timbres, not measured material or geometry identification.

To verify packaging, build the wheel, then run the smoke test with the project
Python environment; it extracts the wheel into a temporary directory, forbids
research/Pillow imports and renders both mallets using packaged resources:

```sh
uv build --wheel --out-dir build/xylophone-wheel
python scripts/check_xylophone_wheel.py check build/xylophone-wheel/submediant-0.1.0-py3-none-any.whl
```

`equipment package` is an explicit maintainer promotion command requiring the
retained frozen study and accepted bridge-v2 report. It refuses to overwrite a
different profile. `equipment score` reproduces the original demo source files.
Neither command is necessary for normal rendering. Contract:
[XYL-01–04](../requirements/xylophone-equipment.md).
