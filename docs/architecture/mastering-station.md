# Master a saved stereo mix

A mastering station works on the finished mix buses. It changes overall tone,
dynamics and delivery level while keeping the original recording available.
Individual instrument balance and placement remain mixing decisions.

## What the stages mean

**Overall tonal EQ** changes the finished recording's broad frequency balance.
A low shelf can reduce overall boom; a high shelf can add or soften brightness.
These controls affect everything in that range, so they cannot turn down just one
cymbal or bring up only the singer. This station applies identical shelf filters
to both channels. The first audition leaves both shelves flat to retain the
room/instrument character until listening identifies a reason to change it.

**Linked compression** reduces dynamic range when the detector crosses a threshold.
At2:1, a steady signal4dB above threshold emerges about2dB above it. Attack determines
how quickly reduction begins, affecting transient punch; release determines recovery.
The louder channel drives one shared gain envelope, so a left-side transient also
reduces the right by the same factor. Their instantaneous level relationship stays
intact. Independent channel compressors could move the image as they react differently.
The envelope is observed from aligned input/output samples, not invented from RMS.

**True-peak limiting** protects output headroom against reconstructed peaks between
stored samples. It is a fast final safety stage, distinct from the gentler compressor.
This implementation runs a linked sample limiter at192kHz, converts to the delivery
clock, then checks final float and decoded PCM24 using both the backend scanner and
an independent8x polyphase reference. The chain is qualified; `alimiter` by itself
is not asserted to be a certified true-peak limiter. Its internal ceiling is0.3dB
below the final ceiling, and delivered measurements must retain a0.1dB reporting
margin. The final ceiling is a maximum, not a level the master must reach.

**Measurements** describe several different properties. Integrated LUFS estimates
whole-programme loudness; maximum short-term LUFS identifies the loudest eligible
three-second window. Loudness range describes variation over the programme. Sample
peak finds the largest stored value, while true peak estimates the reconstructed
waveform's maximum. Stereo correlation describes the relationship between channels:
+1 means matching waveforms,0 means little linear relationship, and-1 means opposite
polarity, which can cancel in mono. Zero is not inherently bad and high correlation
is not proof of good stereo. Measurements inform decisions; they do not measure
musical quality or replace headphone/monitor listening.

Primary references: [ITU-R BS.1770 loudness/true-peak algorithms](https://www.itu.int/rec/R-REC-BS.1770/en)
and [FFmpeg's filter definitions](https://ffmpeg.org/ffmpeg-filters.html), including
`acompressor` channel linking and `alimiter` level/latency options.

## Initial audition settings

`MasteringSettings()` selects flat tonal EQ; linked peak compression at-24dBFS,
1.5:1,25ms attack,150ms release, linear knee2, unity makeup/input gain and fully wet
processing. Its authored loudness goal is-18LUFS, non-strict within a0.5LU reported
tolerance. Constant gain is chosen from the compressed measurement and bounded to
±24dB. The final safety ceiling is-1dBTP; the oversampled limiter uses-1.3dBFS,
5ms lookahead,50ms release, no auto-level/auto-release and compensated latency.
An unachieved non-strict loudness goal is reported without pushing harder. No
streaming-service standard or universal music target is implied.

EQ/compression remain at the source clock. Limiting uses192kHz and final delivery
uses48kHz by default. SWR settings are explicit:64-tap filter, phase_shift10,
linear_interp0, exact_rational1, cutoff0.97, Kaiser beta9, no internal dither.
The unprocessed comparison uses the same conversion path. Same-clock complete
bypass is sample-transparent. This first backend explicitly rejects surround until
LFE and link-group policies are qualified; the source layout is never guessed or
automatically downmixed.

A declared500ms zero tail is appended to both paths by default. Active shelf EQ
requires that budget; SRC/limiting requires at least100ms. A significant terminal
residual fails. Tests verify impulse position, output count and terminal flush;
lookahead/SRC scheduling is compensated. Original acoustic and capture processing
delays remain:32 frames at24kHz becomes64 frames at48kHz. Output48kHz from an existing
24kHz source adds no source bandwidth and is not native48kHz synthesis qualification.

## Initialize, render and reproduce

```sh
.venv/bin/python -m submediant.mastering init build/masters/rickshaw-stop --id rickshaw-gentle --source-package build/productions-bandlimited/rickshaw-stop --mix-id console-original --ffmpeg build/recording-tools/ffmpeg
.venv/bin/python -m submediant.mastering build build/masters/rickshaw-stop --ffmpeg build/recording-tools/ffmpeg
.venv/bin/python -m submediant.mastering verify build/masters/rickshaw-stop
```

Use an installed `ffmpeg` or an explicit executable; the build helper path above
is local, not a shipped dependency. For custom settings, save the complete object
from `MasteringSettings().to_dict()` to JSON and supply `init --settings <path>`.
Use another output directory/ID for an alternate immutable mastering revision.

```text
mastering.json       # source, settings, runtime/backend pins
manifest.json        # explicit role/path/hash/clock/layout/parent inventory
inputs/
  mix.npy            # copied exact float mix
  source-provenance.json
artifacts/
  float-master/
  pcm24-master/
  measurements/
  reference-listening/
  master-listening/
```

The source's production ID, capture ID, mix revision and artifact ID are explicit.
Only the selected float mix is needed for execution; provenance snapshots describe
its history without claiming to copy every upstream capture. Import verifies bytes
without requiring the historical source runtime. The new mastering environment
records textual Python/NumPy/SciPy and FFmpeg versions plus executable/code hashes.
Reports retain input, after-EQ, after-compression, after-gain and final float/decoded
measurements; actual compressor/limiter gain estimates and10Hz observations; constant
gain; goals/achieved values; independent peak checks; timing and quantization policy.

Float processing has no intermediate quantization. Final delivery applies seeded
non-subtractive TPDF once: difference of two U[0,1) draws in integer LSBs, +/-1LSB
support (2LSB peak-to-peak), ties-to-even rounding and signed24-bit saturation. The
real delivered master must report zero clipped samples. Its PCM24 WAV is decoded
and remeasured. Repeated builds in the pinned environment must match recorded bytes.

The two PCM16 listening copies use the same clock/extent and one common feasible
whole-track loudness target, at most -24 LUFS and limited by both recordings’
peak-safe gain. Decoded listening copies are remeasured; measurable pairs must agree
within 0.2 LU. At most three gain-only comparison adjustments use the original
float signals. If loudness is undefined, an explicitly labeled common RMS fallback
is used; silence or post-quantization gating is reported unavailable. Actual gains,
achieved levels and common-target units are recorded. They are separate audition derivatives; the lossless master keeps its
own delivery level. Listening/artistic approval remains pending.

`clean` removes only inventoried generated artifacts, preserving input/settings and
expected hashes; `build` reproduces them. The bundle reuses production locking,
confined paths, immutable file publication and manifest-last journal recovery.
Corruption requires explicit cleanup. Changed runtime/backend settings require a
new revision or the recorded environment; they do not silently overwrite old media.
No power-loss multi-file transaction, external publication, Dolby encoding or
comprehensive meter certification is claimed.

Requirements: [MST-01–06](../requirements/mastering-station.md).
Implementation: `mastering`, `mastering_model`, `mastering_dsp`; typed extension hooks
on `MasteringConfig` select the engine, meter and their owning options. Domain JSON
cannot select executable classes. `scripts/check_mastering_pass.py` renders both
rooms and checks source preservation and full delivery profiles.

## Compression vocabulary and the component view

`CompressionRatio` names UNITY (1:1), VERY_GENTLE (1.2:1), GENTLE (1.5:1),
MODERATE (2:1), FIRM (3:1), STRONG (4:1) and HEAVY (8:1). Each member carries
PyDoc describing its intended strength. These names describe slopes, not universal
mastering recipes: threshold, knee, attack and release still matter. LIMITING is a
nonnumeric vocabulary entry directing callers to `PeakLimiter`; the finite
compressor rejects it. Unity is not the same guarantee as explicit bypass.

```python
from submediant import CompressionRatio, LinkedCompressor, MasteringSettings

settings = MasteringSettings(
    compressor=LinkedCompressor(ratio=CompressionRatio.GENTLE)
)
```

Finite presets normalize to ordinary numbers at construction. The existing
1.5:1 default and its serialized settings/identity are unchanged. Custom finite
ratios from 1 to 20 remain available, matching the backend's range.

`mastering_performance.MasteringPerformanceExporter`, injected through
`MasteringConfig`, provides the live combined export. Its `export(session, audio,
settings=..., preview=..., video=..., metadata=...)` synthesizes one performance,
reads the actual floating L/R console outputs into the exact mastering input,
masters once and keeps the source observations alive through painting. This API
exports the live console mix; a retained production remix continues to use
`MasteringPackage`. It does not replay historical instruments to illustrate a
retained master.

The rendering-only projection appends six panels in a reserved bottom row:
EQ, linked compression, constant loudness gain, oversampled limiter, SRC/final
dither and an output observation panel. Separate L/R cables start at the console's
real exposed sockets. Original equipment packing is preserved. The row requires
300 pixels of remaining height and at least2520 pixels width within the3840-pixel
canvas bound; insufficient space fails explicitly.

Each stage contributes actual per-channel minimum, maximum and RMS observations
in native-clock10ms bins. Display time windows map to that clock;192k limiter
samples are never reinterpreted as24k audio. These are envelope observations,
not exact waveform reconstruction. Dynamics panels use measured shared-scalar
gain reduction at10Hz, with unobservable silence labeled unavailable. Whole-track
LUFS/LRA/true peak/correlation are fixed and labeled separately. The final meters
observe decoded PCM24, including the actual dither. Limiter/SRC scheduling is
compensated; capture propagation and microphone latency remain in the timeline.
The video retains the declared end padding and uses lossless ALAC from the exact
master WAV. Decoded movie audio must match delivered PCM24 samples before publishing.
Temporary intermediate buffers expire after encoding; no new durable-observation
schema is introduced. Output files are replaced individually after processing,
not as a multi-file transaction.

Run `scripts/check_mastering_view.py` for a full audio/PNG example or add
`--excerpt 6 --video` for a short movie and decoded-audio equality check.

The mastering row now uses stage-specific readouts. EQ reports its actual shelves
and flat/applied status; compressor and limiter show measured shared gain reduction
and a fixed0..24dB reduction history. The constant-gain panel shows the applied dB
and full-track before/after loudness. Conversion shows source/delivery clocks and
final seeded quantization policy. Only output observations show general split L/R
levels, alongside explicitly fixed whole-track statistics. No processing panel
repeats an unrelated waveform or generic level meter.

Each mastering card now uses two columns: settings on the left and the stage's
readout on the right. The output card puts fixed statistics beside its48px stereo
meter. The common strip is300px high instead of460px. Selected-font measurements
wrap text inside its column and reject overflow; numeric precision and the
188px stereo meter height are preserved. The compact header and cable lanes
remain outside the card contents.
