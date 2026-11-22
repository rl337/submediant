# Experimental physical instrument compiler: first xylophone slice

For the next-stage research method, see
[learning physics-guided instrument graphs](../inspiration/learning-physics-guided-instrument-graphs.md),
including the executable synthetic identifiability probe and a proposed mallet-transfer experiment.

This opt-in research slice validates a small physical description, generates a
bounded modal model, fits it offline, and plays typed strikes through Submediant's
`AudioComponent` block contract. It does not register a new production equipment
type or change any existing sound. The [research handoff](../inspiration/physics-guided-instrument-compiler.md)
is a proposal, not a replacement for existing requirements.

## Audit and compatibility map

Audit base: `97056d4`. Research handoff: `d450163`. The research branch predates
the current equipment implementation; its handoff was copied into the isolated
worktree without merging or removing the newer equipment/drum work.

- `wiggle_vm.py`, `song_model.py`, `studio_instruments.RecipeRenderer`: typed,
  versioned portable recipes; sine/square/saw/triangle/noise, gain, mix, multiply,
  linear attack/release, low-pass, delay, transport and tune. Mono 24 kHz integer
  PCM, acyclic graphs, 64 nodes, bounded nesting/allocation. There is no arbitrary
  exponential envelope, modal graph node, feedback graph, stereo or variable-rate
  graph compiler. This study does not change those semantics or import notes
  from baked Wiggle graphs.
- `equipment_dsp.ModalResonator`: finite exponentially decaying cabinet kernels
  with T60 and per-frequency response-gain normalization. Its configured
  frequency range is 20–999 Hz. Cabinet gain semantics and bounds are unsuitable
  for arbitrary struck bars; widening them would risk compatibility.
- `percussion_dsp.py`, `percussion_preparation.py`: deterministic model-specific
  modal/noise synthesis and bounded natural-hit preparation, rather than a
  reusable physical graph compiler. These algorithms/profiles remain unchanged.
- `audio_component.py`: reusable bounded block lifecycle, absolute clock,
  optional input-history leases, fresh per-render state and `DeviceAudio` output.
  The new `XylophoneAudio` is a narrow modal leaf on this contract. It is a new
  capability, not a claim that modal compilation already existed.
- `performance_model.py`: immutable note/voice/bend/slide and articulated drum
  contracts. The new experimental `BarStrike` has a target, strength, position,
  mallet and frame; natural ringing is independent of note duration. It does not
  reinterpret guitar notes or drum gestures.
- `EquipmentFactories.factory_for`, `EquipmentStudioConfig`,
  `compile_performance`, `equipment_model` decoding, parameter resolution,
  component declarations and observation/panel planning are the future normal
  studio integration points. Their current instrument dispatch is explicit.
  This slice supplies its own small Config/factory/session composition root;
  ordinary `submediant audio --studio ...` does not accept the experimental model.
  No routing, panel or normal equipment-export integration is claimed.

Existing STD/EQP/WIG contracts remain authoritative. No production default,
published hash, Pocket/Rock kit, guitar or string-family implementation changed.

## Implemented boundaries

`instrument_description.py` parses `0.1-experimental` JSON into frozen physical
values, rectangular bars and explicit mallet-to-bar strike relationships.
Each physical scalar carries its unit, provenance, source and optional interval.
Unknown values remain null. Units are checked dimensionally and converted to SI;
supplied geometry is bounded and checked for impossible proportions. Duplicate
keys, unknown fields, nonfinite/boolean numbers, broken references, unsupported
relationships and oversized documents fail. No expressions, imports, fetching or
class selection are supported. This is deliberately a xylophone subset: strings,
paired courses, tubes, nonuniform undercuts, supports and shared bridges are not
yet IDL expressibility fixtures.

`xylophone_compiler.py` separates the physical specification,
`BarFamilyArchitecture`, `EffectiveBarProfile` and `CompiledXylophone` instance.
Full compiled JSON is deterministically recompiled on load; graph tampering fails.
Canonical identities cover the physical evidence, policies and executable values.
Known dimensions remain distinct from effective fitted coefficients.

The generator uses the non-rigid free-free Euler–Bernoulli roots of
`cos(beta) cosh(beta) = 1`. For a uniform rectangular beam,
`f1 = beta1²/(2*pi*L²) * sqrt(E*h²/(12*rho))`.
Width cancels in this particular approximation. Absolute beam prediction and
musical target frequency are stored separately. Missing measurements require the
explicit `pitch-anchored-prior` policy; no geometry is invented. The study's
concert range is F4–C8 (MIDI 53–108), with every physical quantity unknown.
Effective tuning and alternate modal ratios are identified as such. Uncertainty
intervals are retained, but are not propagated into frequency distributions.

`xylophone_runtime.py` implements finite damped sinusoids, an authored mallet
contact/attack approximation and squared free-free mode-shape coupling under a
colocated excitation/observation assumption. There is no undercut, shear,
support, radiator or resonator solver. Modes fade over 90–98% of Nyquist and are
pruned above it. Tails stop at the maximum active-mode T60 with a final 5% taper.
Repeated strikes overlap naturally; 32 simultaneous rings and 4096 events are
preflight bounds. Excess polyphony, tail truncation, nonfinite output and lost
headroom fail. Neither per-hit normalization nor clipping hides model errors.

The block runtime allocates current-span scratch, not whole-note waveforms.
Absolute event age and stable hit/mode summation preserve batch/block equality.
The separate batch implementation is only an offline oracle/fitting helper.
Fresh Config sessions inject the voice factory; its implementation identity is
part of the render identity. No stochastic source is used by this first model.

## Data gate, checked 2026-11-21

[Iowa's permission page](https://theremin.music.uiowa.edu/MIS.html) permits
downloading and project use without restrictions. The
[xylophone page](https://theremin.music.uiowa.edu/MISxylophone.html) provides
hard-rubber/rosewood dynamics and chromatic ranges, with capture information.
The pilot uses only `xylophone.hardrubber.mf.C5B5.aif`, SHA-256
`5c4b667c35ea9f787b3d6e4ff3c2375c19f99593f8518f00564e8215b12cf2aa`.
Exact bar dimensions and specimen model are unestablished: this is audio-only
calibration, not a same-object geometry/audio benchmark. The permission statement
is recorded without inventing an SPDX license; no source recording is tracked or
redistributed by this change.

[ReSoXy's collection](https://resoxy.africamuseum.be/en/xylophone-collection)
documents instruments and frequencies; its
[download page](https://resoxy.africamuseum.be/en/download-sounds) allows music
project use. Complete same-object downloadable bar geometry and analysis/model
redistribution terms remain unverified. Its historic archive recordings are not
assumed to share the sample-library terms. The collection also describes missing
resonators and possible historical alterations. The matched-corpus gate remains
open. [Ringtrue](https://reihooneh.github.io/ringtrue/index.html) was unavailable
to the browser; code version/license were not verified and no code was borrowed.

## Reproduction

Install the optional decoder for reference analysis:

```sh
python -m pip install '.[research]'
PYTHONPATH=src python scripts/xylophone_study.py
```

The default command needs no recordings and renders the unfitted prior. To
reproduce the audio-only pilot, obtain the pinned AIFF from the Iowa xylophone
page and retain it under `.env/data/xylophone-iowa/`, then run:

```sh
PYTHONPATH=src python scripts/xylophone_study.py --iowa-aiff .env/data/xylophone-iowa/xylophone.hardrubber.mf.C5B5.aif --max-evaluations 20
```

There is no FFmpeg conversion subprocess. `reference_audio.py` uses the optional
SoundFile/libsndfile decoder and SciPy polyphase resampling with explicit Kaiser
5.0 window and zero padding. Stereo is averaged, without level normalization.
The report records source/converted hashes, formats, versions and onset frames.
This changes preprocessing relative to FFmpeg and is not asserted sample-identical
to that decoder/resampler. Procedural playback never imports SoundFile or the
fitter and does not require recordings, network access or a physics solver.

Outputs under ignored `build/xylophone-study/` include `xylophone.idl.json`,
`xylophone.compiled.json`, `audition.wav`, `audition-repeat.wav` and `report.json`.
The staged WAV writer preserves full tails and uses ties-to-even signed-16 PCM.
The audition includes both mallets at soft/medium/hard strength over five pitches,
the complete chromatic range, repeated-hit rolls, an arpeggio and a short melody.

## Initial five-band pilot (historical)

Six bounded candidates compare uniform-beam and authored 1:4:10:16 ratio priors,
each with two, three or four active modes. Deterministic least squares fits upper
modal gains, T60 values and a global tuning correction on whole training pitches
72/74/76/77/79/81. Validation pitches 73/78/82 select the architecture using log
relative-energy MSE plus 0.002 per mode. Test pitches 75/80/83 are scored after
selection. The baseline is the unfitted authored four-mode prior. The ratios are
selected, not continuously optimized; mode-count penalty is a complexity proxy,
not a measured CPU/memory loss.

The first pilot selected three uniform-beam modes: held-out log-energy MSE
2.011 versus baseline 2.269 (about 11% lower). Absolute RMS errors for test pitches
75/80/83 were approximately -1.41/+0.05/+5.52 dB. The selected-hit render cost was
about 0.58 ms/hit for the batch oracle on this environment, including compilation;
the report also compares selected/baseline streaming leaf costs separately. These
are indicative measurements, not portable CPU budgets. The 130-hit audition rendered about
37.94 seconds of audio in 0.09 seconds, peak 0.036, with matching repeated WAV
hashes. Authoritative exact measurements and environment are in the generated
report; timing varies between runs.

These errors remain substantial. Features deliberately normalize total energy
to compare six time windows and five spectral bands over only the first 500 ms;
absolute level is separately reported. There is only one take per pitch, one
dynamic/mallet and one instrument. No independent specimen, noise-floor model,
long-tail score, perceptual evaluation or mic/room separation is established.
Other registers, soft mallets and strength-dependent timbre remain authored
extrapolations. Several candidates reached the evaluation limit. The fit is
development evidence, not an authentic physical identification or a universal
improvement over existing instruments.

## Eleven-band analysis update

The current fitter reuses the parallel agent's shared spectral analyzer rather
than inventing another eleven-band bank. The following unfinished-work snapshot
was copied from `/Users/richard/dev/submediant` into this worktree; the source
checkout was not edited or merged. Source-content SHA-256 pins before local
integration changes:

- `src/submediant/spectral_energy.py`:
  `76167d7090f6f9038a80864719556e77e2fd7ba70c5259e4910b9e266ceb4382`
- `tests/test_spectral_energy.py`:
  `6437297cc407a79bde5e2cdd855acc2f07291f5ae397dc8a557e9c00bc4aa3a1`
- `scripts/analyze_band_shares.py`:
  `70642602974f494b511c9a441a89f3efc10daf89cabbaff19c87a80c372d1f3b`
- `docs/requirements/spectral-analysis.md`:
  `4b4dd8dca58ab06895f05dd311ee18805070bde33c1892268c6bb300234533a8`

The common bank centers are 45, 90, 180, 360, 720, 1440, 2600, 4000, 5800,
8200 and 11000 Hz. Overlapping log-frequency triangular weights and endpoint
shoulders partition every one-sided FFT bin. Centered symmetric Hann windows
are 2048 frames with a 240-frame hop at 24 kHz, per-window demeaning and zero
padding at selected boundaries. Channel powers are averaged before band
aggregation. Within each note, all raw window powers are summed before one
normalization; quiet gating never removes energy from the fit. The earlier
mono-reference downmix remains an explicit conversion choice, distinct from
stereo power analysis.

The local integration adds an array entry point sharing the exact WAV FFT math.
Validation/hashing are tiled; record limits are checked before feature allocation.
Float digests declare shape, channel/rate header, little-endian IEEE754 encoding
and preservation of signed zero. Exactly decoded signed-16 samples produce exact
WAV/array band powers and spectra. One injected analyzer is reused across fitting;
its immutable window and partition are precomputed.

`xylophone-11-band-log-share-v2` retains six temporal fractions and uses eleven
spectral fractions. Its loss is `6/11 * mean(temporal log-residual²) + 5/11 *
mean(spectral log-residual²)`, with a 1e-6 fraction floor. This preserves the
previous total temporal/spectral influence rather than implicitly increasing
spectral influence just because there are more terms. The objective version is
included in profile evidence. Raw fractions and rendered-minus-reference
percentage-point differences remain available separately from the log loss.
Across-note summaries use equal note weights; they are not composition-energy
weighted averages. Per-source timelines, analysis identities, methods, band
supports, baseline shares, raw features and residuals are saved in the report.

Reproduce this update separately, preserving the original five-band artifacts:

```sh
PYTHONPATH=src python scripts/xylophone_study.py --output-dir build/xylophone-study-11-band --iowa-aiff .env/data/xylophone-iowa/xylophone.hardrubber.mf.C5B5.aif --max-evaluations 20
```

With the same frozen pitch split and evaluation budget, the new protocol selected
four uniform-beam modes. Development-evaluation loss was 0.558 versus baseline
0.980 (about 43% lower **within this new objective**). The mean per-note L1
band-share error was 5.97 percentage points versus baseline 9.20: sum absolute
residuals across eleven bands per note, then average over three evaluation notes.
Remaining signed evaluation-mean errors include -1.35 points at the 1440 Hz
center, +0.75 at 720 Hz, +0.62 at 360 Hz and +0.56 at 2600 Hz. These overlapping
bands describe spectral balance, not isolated resonances or identified causes.
Signed means can cancel across pitches; per-note and mean-absolute per-band
residuals remain in the report alongside them. The selected profile is the best
candidate found within the fixed 20-evaluation budget.

The selected third-mode gain reaches its upper bound; second/third-mode decay
values also reach bounds. No bounds were widened to conceal this. The fixed
modal architecture remains inadequate in some respects, and these coefficients
are effective fits rather than physical identification. Early/late window
smoothing, recording response and the missing noise/radiation model remain
limitations. Scores are **not directly comparable** to the earlier five-band
pilot. These evaluation pitches were already inspected under the old protocol,
so this is reused development evaluation, not an untouched final test.

The original eleven analyzer tests and four new array-path tests pass, including
exact WAV/array equivalence, stereo phase, silence/DC boundaries, aggregate
power/gain behavior and preallocation rejection. A constant-RMS 120 Hz versus
600 Hz fixture verifies a difference hidden inside the old 0–700 Hz bucket.
Runtime synthesis and production defaults are unchanged; the new fitted opt-in
profile produces a separately identified audition.

## Validation and next change

Tests cover JSON rejection, physical units and scaling, round trips/tampering,
waveform spectral peak and T60 slope, controls, natural overlap, tail/polyphony
bounds, exact batch/block samples across 1/17/257/2048 frames and real factory
injection. Conversion tests use synthetic AIFF stereo/mono signals and prohibit
external conversion processes. Fitting tests exercise actual rendered features,
the optimizer, split metadata and serializable reports.

The final full suite ran 290 tests successfully, with four FFmpeg-dependent cases
skipped. The two canonical singles and all
11 Harbor After Hours tracks were independently re-rendered through the existing
Wiggle studio and retained their approved hashes; both album side timings passed.
No frozen reference was rewritten. Fresh full-video acceptance was not run.

The next integration change should add an explicit opt-in typed equipment
definition, serialization, Config factory dispatch, musical-family/preflight
bindings, parameter ownership, real component observations/panels, routed tails
and staged normal exports. It needs independent architectural review and tests
through `EquipmentStudio`, rather than describing this harness as completed
integration. Broader IDL fixtures, matched physical data, marimba transfer and
paired-string course expressibility remain subsequent work. No merge to main is
authorized.
