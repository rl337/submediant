# Compile and calibrate a physical instrument hypothesis

The experimental auto-modeler accepts a JSON description of a normalized,
free-free undercut bar and emits a playable exact-pitch sonic model. It can
compile explicit acoustic priors without recordings, or fit those coefficients
against local single-note WAVs. It does not yet discover arbitrary topologies,
infer dimensions, model strings/tubes, or register native equipment.

## Try a description without recordings

The tracked example contains an effective marimba shape, two authored pitch
anchors, unknown dimensional/material values and explicit acoustic priors:

```sh
python3 scripts/instrument_study.py auto-modeler validate examples/instruments/effective-marimba.model-request.json
python3 scripts/instrument_study.py auto-modeler compile examples/instruments/effective-marimba.model-request.json build/my-bar-prior
python3 scripts/instrument_study.py auto-modeler render build/my-bar-prior/model.json build/my-bar-prior/demo.wav
```

Use a new output directory for each run. Compilation and WAV export refuse to
overwrite evidence. The renderer reloads the model and plays its explicit pitches
in order, every 0.75 seconds at strength 0.8, without normalization.

## Request contract

`submediant.bar-model-request`, version 1, accepts only `undercut-elastic-bar`
with `free-free` boundaries. Shape fields are `depth_fraction`, `span_fraction`
and `flat_fraction`, bounded respectively to [0,0.8], [0.2,0.9] and [0,0.7].
Depth is relative to outer thickness, span to full bar length, and flat fraction
to the undercut span. Evidence declares fraction units and whether the shape is
inferred-effective, an authored prior, or measured. Measured shape ratios still
do not supply absolute material or dimensional scale.

`scalePolicy: declared-fundamental` anchors each bar to `fundamentalHz` with its
own evidence statement. Length, width, outer thickness, density and elastic
modulus remain explicit nulls in this version. Supplying dimensional constants
fails rather than silently ignoring them. The existing xylophone IDL is unchanged;
this request is a separate experimental contract, not an IDL-compatible document.

There are 1–24 unique MIDI targets and fundamental anchors of 100–600 Hz. The
compiler solves three modes at 64 and 128 elements, requires ratio convergence
within 3 cents, then rejects out-of-band frequencies. It does not prune modes.
The normalized model does not predict absolute pitch from unknown dimensions.

`initialAcoustics` declares three gains (first gain fixed at 1), three T60 values
in seconds, contact time in seconds and level. These are effective coefficients,
not geometry or material damping. Bounds are gains 0.001–1, T60 0.06–3 seconds,
contact 10–1000 microseconds and level 0.005–0.3. Their maximum combined amplitude
is conservatively below unit strike headroom. Strength is linear amplitude only;
no velocity-dependent timbral law is claimed.

## Calibrate with reference notes

Replace each note's null `reference` with an object containing `path`, `sha256`,
`source`, `license` and `processing`. Paths resolve relative to the original
request file; files must be two-second, 24 kHz, mono PCM16 or PCM32 WAVs, at most
200,000 bytes each. References must already be onset-aligned. No normalization,
onset detection or implicit resampling is performed by the generic fitter.
Declare source hashes, conversion and crop details in provenance.

```sh
python3 scripts/instrument_study.py auto-modeler fit path/to/request.json build/my-bar-fit
python3 scripts/report_auto_modeler.py build/my-bar-fit
python3 scripts/instrument_study.py auto-modeler render build/my-bar-fit/prior.json build/my-bar-fit/prior.wav
python3 scripts/instrument_study.py auto-modeler render build/my-bar-fit/model.json build/my-bar-fit/fitted.wav
```

The fitter holds requested geometry and fundamentals fixed, then fits contact,
gain and decay separately for each pitch using three deterministic starts. The
objective equally weights eight temporal-energy bins, eleven absolute bands,
eleven note-relative bands and RMS level. Each start has at most 40 optimizer
evaluations; a separate 24,000-call budget counts actual residual renders,
including finite-difference Jacobians, across the whole request. Two diagnostic
renders per note are reported separately. Cancellation is checked on each call.
Only converged improvements replace the prior; fallback and budget exhaustion
remain explicit. Contact and participation are confounded, so their fitted values
do not identify the original mallet or strike mechanics.

## Outputs and use in Submediant

`model.json` contains only concrete struck-bar responses and provenance identity,
not samples. `prior.json` provides the same physical frequencies before fitting.
`report.json` contains the request, geometry checks, baseline/fitted diagnostics,
optimizer trials, source-code hashes and environment. `source.zip` preserves the
implementation. `complete.json` binds model/report hashes without circular hashing.
A failure leaves an incomplete run and error record, never a completion marker.
The copied request retains original relative reference paths; `request_origin`
in new reports identifies their original base. Use the original request and local
references for refitting; runtime playback needs only `model.json`.

Python callers load `SonicModel.parse(...)`, inject `SonicModelRenderer` through
`SonicModelConfig`, then call `render(model, pitch, strength)`. Rendering uses
Submediant's contact-filter → finite modal filters → sum component graph. It
requires neither the beam solver nor reference access or optimization execution.
The existing Submediant package still depends on SciPy and transitively imports
its optimization module during package bootstrap; this work does not remove that
dependency. A fresh-process test blocks the new research modules and decoder,
disables optimization calls, and checks identical playback with no corpus present.

This is a reusable component-graph model, not yet a native equipment definition
or Wiggle VM recipe package. Unsupported pitches are rejected. Native promotion
will need its own performance binding, panel, preparation limits and compatibility
proof, following the xylophone integration precedent.

## First marimba calibration result

The dataset adapter is deliberately separate from the generic modeler:

```sh
python3 scripts/instrument_study.py auto-modeler prepare-marimba .env/data/marimba-auto-modeler-v1
python3 scripts/instrument_study.py auto-modeler fit .env/data/marimba-auto-modeler-v1/request.json build/marimba-auto-modeler-v1
```

The completed run used the shared geometry from the preceding experiment and
the same seven qualified notes. All 17 previously unqualified notes remain
excluded with their status recorded. Original-source hashes, conversion settings,
crop offsets and PCM32 clip hashes are retained locally. Iowa terms and missing
physical measurements remain unresolved as described in
[the transfer study](../inspiration/marimba-transfer.md); no reference clips enter
the runtime artifact or tracked example.

Mean combined loss fell from 0.570009 to 0.132380 (76.8%) across seven in-sample
notes, with 3,018 actual residual renders. All seven selected fits converged and
improved the combined objective. Level and decay account for substantial gains;
absolute and relative band-share errors improve more modestly, and some worsen
slightly. Every pitch has bound contacts in its fitting trials. Long decay and
contact limits indicate unresolved model flexibility or recording effects, not
recovered material properties. Two-second references do not validate tails out
to the three-second parameter limit. The baseline uses the same shared geometry
and pitch anchors, so this comparison isolates acoustic-coefficient calibration.

The fitted audition SHA-256 is
`b41f1628dc22344f32d5f8d087533086c63d3099a9058090ea9afb9885451b08`.
It is a controlled same-score comparison, with fitted level preserved and no
post-render normalization. No held-out claim follows from this run.

The next discriminating experiment should test an unfitted higher mode or new
recordings, and compare a constrained cross-pitch decay/contact law against these
per-note fits. Those tests can distinguish reusable physics from sample-specific
calibration before adding further topology or instrument families.

That bounded follow-up is now available in
[the cross-pitch and Bach study](../inspiration/marimba-cross-pitch.md). It compares
constant and register-dependent shared decay laws, retains all fourth-mode search
outcomes, and emits explicit C3–B4 sonic banks. `SonicScoreRenderer` can perform
those banks from one-part plain-note `MusicalSong` data with complete natural tails,
two-attack limits and preflight resource checks. The existing seven-note artifact
and its evidence remain unchanged.
