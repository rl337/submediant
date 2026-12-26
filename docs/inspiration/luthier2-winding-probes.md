# IR78 and IR79 · Independent piano hosts

## Preregistration

These are direct instrument checks on new keyboard controls. The earlier
P78a and P79a material and support questions are outside this trial.
Retain the rights and physical calibration limits in [the inventory](luthier2-comparison-inventory.md).
Use fresh 48 kHz stereo 1 s events from zero, velocity 80, key held through
the end. Require nonzero finite samples and bit-identical pairs of fresh
processes. Archive hashes and numerical observations only. Render neither
a score nor third-party audio. No assertion of a calibrated physical piano.

**IR78.** [unsampled-piano](https://github.com/mgth/unsampled-piano/tree/e1d7886ec9e357394f0749daed931e8ee9bc6109)
(GPLv3). Use the Rust piano-core default full engine with only the
[Concert grand scale](https://github.com/mgth/unsampled-piano/blob/e1d7886ec9e357394f0749daed931e8ee9bc6109/presets/instruments/Concert%20grand/concert_grand.toml#L175-L185)
overrides. The model's scale law has a piecewise winding curve below
MIDI 41, and a power law from 41 up. Probe 38, 39, 42 and 43, withholding
the break pair 40 and 41. Require the jump between 40 and 41 to exceed
0.25 m, and a local scale implementation to recover all six lengths
within 1e−10 m, mass from tension and unstretched modal clock f0
within 1e−9 relative and the first 16 nominal stiff frequencies within
0.001 cent. Use original f0, tension and B as inputs. The host uses
f0 before the stiff shift. As a counterexample, smoothly interpolating
length across 39 and 42 must miss by at least 0.1 m on the reserved pair.

**IR79.** [Open Grand](https://github.com/o-zhu/open_grand/tree/f1e77c0a900c6841f443ee666dc9ec5cda4cb781)
(MIT, separate third-party notices). Use the shipping physical module
and default model, hall and mechanical noise off. Probe MIDI 29, 33
and 37 with the nominal 16 and 10 mm front and rear setbacks, then
hold out 24 and 14 mm. Use the host jacket mass and rigidity ratios,
string length, measured modeling anchor B and tuned fundamental as
inputs. Test an independent sine basis of 160 terms with distributed
mass and bending to recover its normalized partials. Match the 16th
to the declared B ratio using a scalar bending solve for each new
geometry as the host does. Check partials 2, 4, 8, 12, 20 and 24
independently to within 0.3 cents and require change above 0.001 cent
on at least one partial per key. A uniform wire must miss at least one
held partial by 0.01 cent. Preserve tension and geometry as simulation
controls only. A direct bass sample is not evidence for an actual setback.

**Common sounding check.** Using the left channel, apply a Hann window
to [0.05, 1) seconds with no onset alignment or gain fit. Record the
strongest bin in ±35 cents around each nominal mode, padding to 480000
points. Accept only interior peaks above −65 dB relative to the strongest
spectral line. On each event require at least four resolved modes of the
first eight and median error below 12 cents against the local model,
including all held cases. These limits allow coupled unison and
soundboard shifts. A miss refutes the affected instrument comparison.
Unusable captures leave the probe open.

## Replay and attribution

At the [paired capture revision](https://github.com/rl337/submediant/tree/345bafa18a28871ad753be632e4ba1645172be2b/scripts/winding)
copy scale.rs, setback.mjs and check.py into a private working directory.
Extract the pinned GitHub tarballs with one leading directory stripped
into u and g. SHA-256 pins follow.

| Source | SHA-256 |
|---|---|
| mgth/unsampled-piano complete archive | fcc3c5b97e5c413bdb143eedac43029b00cdaecf9cda50aafd18293e34688bba |
| [Rust scale parameters](https://github.com/mgth/unsampled-piano/blob/e1d7886ec9e357394f0749daed931e8ee9bc6109/crates/piano-core/src/params.rs#L1539-L1587) | 42d428b4316fd2becc344f1b8c8a22597a2162956cd21ba348a0434683397725 |
| Concert grand preset | 500e7878a8ff9b8727187bf1f11a052949be9b927408a6069d4702329224e17a |
| o-zhu/open_grand complete archive | 9dba97d712fe195e31143768de0e2dccdeababa85421e57c2121e61a382f26d3 |
| [WebAssembly physical module](https://github.com/o-zhu/open_grand/blob/f1e77c0a900c6841f443ee666dc9ec5cda4cb781/src/audio/physical.wasm) | 936c8ac8de92a2fbae18b017f2132a0273c6ee7243dc9afb863b3f4aae2a4815 |
| [Wound section matcher](https://github.com/o-zhu/open_grand/blob/f1e77c0a900c6841f443ee666dc9ec5cda4cb781/src/audio/winding.mjs#L33-L75) | 39ed2d88ad49886575969a40d4e943d408112db6e94371592a102046610ec531 |

Build piano-core alone with optional serde disabled. On Linux x86-64
the available Rust 1.85.1 needed the following language and library
feature gates for unmodified upstream code. No plugin, audio driver,
sample bank or downloaded performance is required. Use Node 24.22.3
and Three.js 0.181.2 (MIT) for geometry, matching the package-lock
integrity field. Only its package metadata and src are needed.

```sh
RUSTC_BOOTSTRAP=piano_core rustc --edition=2024 --crate-type rlib --crate-name piano_core -Z'crate-attr=feature(let_chains,slice_as_chunks,stdarch_x86_avx512,unsigned_is_multiple_of,avx512_target_feature,target_feature_11)' -O u/crates/piano-core/src/lib.rs
rustc --edition=2024 -O --extern piano_core=libpiano_core.rlib scale.rs
./scale >scale.txt
node setback.mjs >setback.txt
OPENBLAS_NUM_THREADS=1 python check.py >first
```

Repeat the last three commands writing second and compare. Both processes
per instrument matched exactly, including all twelve raw SHA-256 values
in [the observation rows](../../tests/fixtures/unison/hosts.json).
The prepared JSON SHA-256 was
9b1b371e1b776a7e0302be1a39eb0bd2e405896b5312293950d5d8ed239f392f.
Store PCM locally only. The file uses 48,000 interleaved little-endian
float32 stereo frames per take. The Rust host uses one thread, full
quality and 128-frame calls. Node uses one rendering call per event.
The reduced file retains modal targets, inputs and left peak locations
in Hz. The bin spacing is 0.1 Hz. Zero padding does not improve the
0.95 s observation duration. This is an internal frequency comparison
and cannot establish matching levels, transient response or radiation.

## IR78 verified on the specified hybrid settings

[PianoModel::note](https://github.com/mgth/unsampled-piano/blob/e1d7886ec9e357394f0749daed931e8ee9bc6109/crates/piano-core/src/params.rs#L2167)
uses the flexible frequency when deriving line mass. The
[local scale study](../../tests/fixtures/acceptance/unison/winding_transition.json)
used tension divided by squared twice-length times frequency, and
applied bending after setting the flexible period. Agreement was
within 1e−12 for lengths in metres and relative masses and 1e−10
cent for nominal frequencies. The held jump was 0.453597 m.
Interpolation missed both reserved keys by at least 0.156 m. All eight
lines resolved on all six notes. Worst median error was 0.347 cent or
less. The model combines default tuning and losses with the concert
scale. No inferred core diameter or measured copper gauge follows.

## IR79 verified on three paired setbacks

The source retains the bending and shear matching conditions at each
join, solves for interval phases and tunes effective bending at the
16th partial. The [local comparison](../../tests/fixtures/acceptance/unison/winding_setback.json)
integrates sine products over each bare length, forms mass and bending
matrices with the corresponding material ratios, and solves a generalized
eigenproblem. Fitting the anchor excludes it from the modal score.
Maximum discrepancy was below 0.000471 cent. The smallest per-key
maximum shift exceeded 0.485 cent while the largest miss of the
uniform alternative was 0.796 cent. All eight lines resolved on each
event. Worst median error was below 1.439 cents. The sounding check
cannot distinguish every change this small. It is the direct modal
comparison that resolves the shift.
