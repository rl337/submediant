# Build an instrument before placing it

The unified modeler accepts a structured physical hypothesis and an optional
recording corpus. It produces `candidate.json`, an unparented instrument model,
plus `analysis.json`, a short `analysis.txt`, source archive and a completion
manifest. It does not replace a packaged instrument or choose its hierarchy.
This is the first supported implementation, not a universal physics simulator.

## Start with a hypothesis or an existing instrument

All commands run from the checkout root. Use new output paths for each experiment.

```sh
python3 scripts/instrument_study.py modeler example bar build/bar-request.json
python3 scripts/instrument_study.py modeler seed ukulele build/uke-base.json
python3 scripts/instrument_study.py modeler seed marimba build/marimba-base.json
python3 scripts/instrument_study.py modeler seed candidate build/reused-base.json --candidate build/earlier-run/candidate.json
```

`example bar` supplies illustrative normalized geometry, not measurements.
`seed` snapshots the current effective **sound profile**; it does not copy a
studio's gain, skin, placements, connections or performance state. Seeded marimba
uses its concrete modal responses and preserves unknown geometry. A physical
request is needed to change normalized geometry; a compiled sound cannot recover it.

The initial description language is strict JSON. Family schemas describe actual
implemented behavior. Labels and prose record intent but do not infer physics.
The effective ukulele still leaves length, tension and density unknown. Declaring
known dimensions in that schema fails rather than silently ignoring them.

## Derive through explicit overrides

For example, save this as `build/softer-uke-overrides.json`:

```json
{
  "id": "softer-uke",
  "hypothesis": {"profile": {"contact_width": 0.08}}
}
```

Then run:

```sh
python3 scripts/instrument_study.py modeler derive build/uke-base.json build/softer-uke-overrides.json build/softer-uke.json
python3 scripts/instrument_study.py modeler build build/softer-uke.json build/softer-uke-run
python3 scripts/instrument_study.py modeler audit build/softer-uke-run
python3 scripts/instrument_study.py modeler audition build/softer-uke-run/candidate.json build/softer-uke.wav
```

The resulting request contains the resolved fields, a hashed flattened base
snapshot and exact overrides. The original remains unchanged. Unknown fields,
invalid dependent values and direct identity overrides fail. Arrays (bar notes,
mode lists, body modes) must be replaced completely; there is no positional merge.
Notes retain their stable pitch identities. Changing concrete bar coefficients
recomputes the model identity after validating the resulting response.

Auditions use explicit note events and fixed velocity 0.7 with no normalization.
Bars retain natural tails; strings audition the four open voices with native
note-off/release/body behavior. This audition is not a matched musical performance.

## Optional corpus

Pass `--corpus path/to/corpus.json` to `modeler build`. A corpus has format
`submediant.modeling-corpus`, version `1`, and `entries`. Each entry contains
`id`, relative `path`, file `sha256`, integer `pitch`, `voice`, `fundamental_hz`,
`role`, `source`, `license`, `processing`, and `exposure`. Roles are `train`,
`evaluation`, or `reserved`; reserved paths are never opened. Previously used
data must be described as development, not renamed as a fresh holdout.

Clips must already be onset-aligned mono 24 kHz PCM16/32 WAV, exactly 48,000 frames
for bars or 21,600 frames for strings. Preprocessing is explicit in the manifest;
this interface does not resample, normalize, locate attacks or transcribe music.
Declare actual source terms or unresolved licensing, not a guessed license.
Bar voices are `bar-<pitch>`; strings require `string-1` through `string-4` in
physical G4/C4/E4/A4 order. String calibration currently covers pitches 60–81
within the declared fret range. Anchors do not retune string synthesis.

`calibration.method` selects one of:

- `none`: compile and report comparisons without fitting.
- `bar-acoustics-v1`: existing normalized-bar method, fitting seven effective
  acoustic coefficients separately for each training pitch. Untrained notes keep
  their priors; one training clip per pitch is supported.
- `effective-bar-acoustics-v1`: same bounded acoustic parameterization for a
  concrete three-mode bar seed. Frequencies remain fixed; unsupported priors
  outside that method's bounds fail rather than being clamped.
- `ukulele-source-v1`: fit shared pluck position, contact width, fundamental T60
  and damping slope. Body modes and force scale stay fixed. Multiple training
  recordings are allowed. Shared changes affect unobserved notes too.

The method must match the family. Fitting requires training entries; evaluation
entries never select candidates. Defaults allow up to 1,000 actual residual calls
per run, counting numerical-Jacobian calls, and up to 40 optimizer evaluations per
start. Config owns the actual-call budget. A string residual renders every training
clip, so the report also counts those renders. Non-converged/non-improving results
retain the exact prior. Native output gain is not fitted from normalized recordings.

Observation `identity` uses the native signal. `synth-highpass-190hz` is an explicit
string-analysis-only approximation using the existing causal filter; it does not
alter the candidate's synthesis. The same selected observation is used to compare
starting, overridden and fitted models. Unknown recording filtering remains a gap.

## Inspect the math and use the object

`analysis.json` includes the request, geometry mesh checks or concrete mode
coefficients, implemented method descriptions, starts, bounds, convergence,
call counts, inherited/overridden parameter values, final fitted parameters,
per-recording loss and detailed shared timbre diagnostics. The candidate contains
all resulting responses/profile coefficients. `source.zip` and environment hashes
identify the exact implementation. These are reproducibility evidence, not a
certificate that the physical explanation is unique or correct.

The Python runtime entry is `InstrumentCandidate.parse(...)`, then a Config-injected
`CandidateFactory.create_audio_component(candidate)`. Each call returns a fresh
Submediant `AudioComponent`, with no parent, corpus or fitter. The immutable
candidate can be reused. Native `create_equipment_definition(candidate, id, label)`
is a separate operation: current ukulele profiles are supported; bars require a
complete C3–B4 three-mode inventory and the standard renderer. Sparse bars remain
fully auditionable as standalone components. Neither operation places equipment.

Specialized body fitting, inverse geometry, shared register laws, constrained
marimba decay blending and performance-level fitting have not all migrated into
this common interface. Existing study scripts remain available and their frozen
evidence is preserved. Add new named methods with parity/recovery tests rather
than hiding different algorithms behind an existing method name.

## Two-path six-string study

`modeler seed cedar` now snapshots the accepted physical Cedar tonal, handling and
resonance profiles. The native instrument additionally supplies its explicit
calibrated gain and availability interpreter; candidate seeds remain raw-source
models. `modeler seed guitar-physics` starts an independent normalized plucked-string
/ magnetic velocity-pickup hypothesis. The historical study below preserves its
original generic recipe snapshot with `cedar-grid-v1` (nine quantized controls).
`guitar-physics-grid-v1` fits six normalized physical/electrical coefficients.
Coupled candidates currently require method `none`; remove coupling explicitly
for isolated tonal experiments, as the solid-body study does.
Both retain strictly improving training steps from a bounded coordinate schedule;
neither claims convergence. Actual candidate and render counts can differ.

The repeatable experiment is `cedar-study register`, `fetch train`, `prepare train`,
`fit cedar`, `fit scratch`, `freeze`, `fetch evaluation`, `prepare evaluation`,
`evaluate`, `audition`, through `scripts/instrument_study.py`. Acquire pinned source
metadata first using `scripts/guitar_reference_sources.py catalog`. Outputs live in
`build/cedar-two-path-v1`; source files remain under ignored `.env/data`.
Directories are exclusive: failed experiments are preserved, not silently reused.

The study uses Shinyguitar's CC0 raw pickup samples, one velocity layer, two takes
per pitch. Seven training pitches, three evaluation pitches and three unopened
reserved pitches are disjoint groups. Archtop identity is documented; dimensions,
string assignments and recording processing are unknown. Fixed-gain and separately
training-level-matched auditions distinguish tone error from output gain. The
original pick/strum/solo phrase is an execution demo, not performance fitting.
Historical Cedar recipe candidates convert to explicit generic guitar definitions.
Experimental physical candidates remain standalone. The accepted Cedar release is
now the native `cedar-electric-guitar`; see [native release](cedar-native-release.md).

Physical-guitar requests may additionally introduce a complete optional `handling`
profile through `modeler derive`. This preserves the fitted tonal coefficients and
adds an explicitly authored string-surface/contact observation layer. See
[guitar handling](guitar-string-handling.md) for controls, causal gesture rules,
construction assumptions, deterministic playback and same-gain auditions.

Optional shared `resonance` profiles describe finite weak-coupling receivers for
physical guitar, uke endpoint and concrete-bar observations. Availability controls
are separate performance data. See [sympathetic resonance](sympathetic-resonance.md)
for strict topology, muting/fretting rules, cross-family probes and the limits of
this one-way approximation. Interaction-corpus fitting is not yet supported.

## Dimensional six-string guitar

The [example request](../../examples/instruments/modeler-stiff-guitar.json)
uses the ordinary physical modeler and standalone candidate factory.
No alternative config or recording corpus is necessary.

```sh
python scripts/instrument_study.py modeler build examples/instruments/modeler-stiff-guitar.json build/steel-six
python scripts/instrument_study.py modeler audit build/steel-six
python tests/runtime_instrument_candidate_probe.py build/steel-six/candidate.json
```

Under `hypothesis.profile`, the optional `scale` supplies six courses
from low E to high E. Each has an open length in metres, total linear mass
in kg/m, effective bending core diameter in metres, Young's modulus in
pascals and a dimensionless bending loss tangent. A winding can add
moving mass independently of core stiffness. These are synthetic
parameters in the example. The compiler infers tension from open tuning.
The saddle and fret act as pinned ends. Fret 12 halves speaking length
at constant tension, increasing the relative effect of bending.

With a scale, pickup center and width are fractions of the **open**
length, measured from the saddle. They stay fixed on each physical string.
The entire aperture must fit at fret 24. Pluck location still follows the
speaking length. Without a scale, both pickup and pluck retain their
original normalized behavior. Compare `physics.courses` and
`physics.modes` in the analysis report. The modes table covers open strings.
The same injected compiler resolves fretted notes during fitting and playback.

The optional `bridge_load` describes up to 32 passive resonances. Each
has frequency in Hz, effective mass in kg, quality factor and six signed
mode-shape values at the saddles. Each contact samples its own squared
mode shape. This approximation uses average power loss. It discards
the reactive part of the response and cannot excite a neighboring string.
The modeler checks all frets and rejects added decay above 5% of angular
frequency, a conservative model bound. Removing the load isolates the
material and effective damping terms. The existing fitting grid changes
effective controls only. It does not identify geometry or estimate
bridge modes from a recording.

Use `modeler derive` to add either complete versioned extension. Replace
an entire courses or modes array to edit it. Keep evidence and qualification
consistent with the replacement. The [source comparison and G01/G02
measurements](../inspiration/luthier2-modeler.md) detail limits and credits.

## Saddle-fixed picking hand

For a dimensional guitar scale, set `pluck_anchor` to `"saddle"` and express `pluck_fraction` as a fraction of open length. Keep it below 0.25 so the pick stays inside the speaking length at fret 24. Omitting the anchor preserves the original fraction of the fretted length. See [STR01](../inspiration/luthier2-hand.md) for the predicted harmonic nulls.
