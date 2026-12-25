# Luthier

Luthier is the name of Submediant's physical modeling and analysis pipeline.
Its first unified command surface reuses the existing injected services.

The installed `luthier` entry point discovers pyiv command objects. Use
`luthier list --json` to distinguish native commands from checkout-only research
adapters. Existing script invocation remains supported; see the
[DI extension guide](luthier-extension.md) before adding a command.

See [Luthier2 family components](luthier2.md) for the opt-in physical models,
source credits and [experiment stories](../requirements/stories/luthier2-experiments.md).

The [riverbed Foley production](foley-riverbed-production.md) develops these
studies into an original, reproducible song and camera-following film mix.

The [bottle/liquid/fill matrix](luthier-bottle-liquids.md) adds
`luthier liquid-matrix register/run/audit`: reusable property snapshots, actual
liquid loads, separate reference and viscosity-control series, and explicitly
air-only previews. Wall loading, viscosity-dependent loss and sloshing remain
separate unimplemented mechanisms.

The [bottle-and-can cave-entrance study](../inspiration/bottles-and-cans-at-the-cave.md)
adds `luthier vessels register/run/audit`: sourced vessel forms, approximate
air-cavity responses, explicit structural priors and a separated wind/drip scene.
It is a prior-only computational and listening study, not fitted vessel physics
or native musical equipment.

`luthier can-contact register/run/audit` adds a frozen-parent four-arm comparison
after the original cans were judged wooden-sounding: contact bandwidth versus
structural-response priors, with isolated energy-matched auditions and unchanged
scene controls. See the vessel study's listening-rejection section.
`can-contact register-structure PARENT OUTPUT` follows that comparison with fixed
interaction and frequencies, isolating an upper-mode gain boost and selected
longer decays; the same `run/audit` commands consume the resolved structural arms.

The [spectral-balance study](luthier-spectral-balance.md) compares fixed-body
diagnostic corrections, native excitation coefficients and fast-modulation
controls with frozen performance matching and percentile reporting.

The [offline violin candidate workflow](luthier-violin-candidates.md) fits
source-specific coefficients with shared physics, checks numerical convergence,
and exports unparented bundles that can render new phrases without the corpus.

```sh
python3 scripts/instrument_study.py luthier --help
python3 scripts/instrument_study.py luthier compare reference.wav candidate.wav other.wav --performance matched --output build/comparison-v1.json
python3 scripts/instrument_study.py luthier matched audit build/bowed-performance-matched-v1
python3 scripts/instrument_study.py luthier model --help
python3 scripts/instrument_study.py luthier bands --help
python3 scripts/instrument_study.py luthier residual --help
python3 scripts/instrument_study.py luthier timbre --help
```

`compare` accepts onset-aligned, equal-length mono PCM16 WAV at 24 kHz, up to
10 seconds. It fits one reference percentile schema, compares every candidate
under those exact edges, records file hashes and reports full-spectrum magnitude
error plus per-band errors and absolute power ratios. It performs no automatic
alignment or gain compensation. `--performance` explicitly distinguishes matched,
flat-counterfactual, percussive-decay and unmatched-diagnostic clips. This label is
caller supplied; use the registered `matched` lifecycle for audited control
provenance. Silent references fail rather than fabricate percentile boundaries.
`--legacy-absolute` adds the old fixed-band reports; it does not change the primary
metric. Outputs are exclusive-create; existing results cannot be overwritten.

`matched` exposes the existing register, controls, fit, analyze, report and audit
stages, with their existing contracts. `model` exposes physical-description and
optional-corpus candidate generation. `bands` exposes frozen-band removal studies;
`residual` exposes frequency diagnostics. `timbre` exposes attack/decay diagnostics
and historical ukulele/mallet backfills. Those backfills are NOT automatically
current-native instrument revalidation. Existing instrument_study commands remain
available for historical reproduction.

The three-stage bowed experiment is available under `experiments`:

```sh
python3 scripts/instrument_study.py luthier experiments register build/bowed-performance-matched-v1 build/bowed-texture-v1 build/luthier-bowed-experiments-v1
python3 scripts/instrument_study.py luthier experiments run build/luthier-bowed-experiments-v1
python3 scripts/instrument_study.py luthier experiments audit build/luthier-bowed-experiments-v1
```

Use a new directory. `run` freezes all three fits before opening their evaluation
stages. Individual `local-fit/local-evaluate`, `dynamic-fit/dynamic-evaluate`, and
`texture-fit/texture-evaluate` commands expose the stages. See the
[experiment guide](luthier-bowed-experiments.md) for their distinct objectives.
Accepted-native inventory, all-family revalidation and automatic enforcement of
performance provenance for generic clips remain outstanding. These experiments
produce opt-in candidates, not changes to production instruments.

The reporting migration does not change historical fitting objectives. Percentile
partitions concentrate resolution on useful reference energy; their score scale
is not interchangeable with fixed-band scores. Fine-spectrum error and full-range
coverage protect against within-band mismatch and model-only energy in quiet tails.
See [requirements](../requirements/luthier.md) and
[reference-energy bands](reference-energy-bands.md).

The full-spectrum magnitude error is relative to reference power and can exceed
100%; it is not a bounded percentage of instrument inaccuracy. Normalized shape
error is Hellinger distance scaled to 0–100 and is unavailable for a silent
candidate. Input/analyzer hashes in generic comparisons are not a complete
registered-study provenance manifest.

The Luthier skill passes structural validation. Its comparative behavioral
before/after/no-skill evaluation remains unverified; no quality improvement from
skill text alone is claimed.

For the isolated body-excitation cutoff test, use `luthier body-feed` and follow
[the body-feed protocol](luthier-body-feed.md).

See [Reduced violin body-response experiment](luthier-body-response.md) for the three-way performance-matched comparison, standalone candidate replay, and percentile-first results.

See [Hollow-body and recording-space hypotheses](luthier-hollow-body.md) for coupled-coordinate, direct-balance and separate room controls with continuous phrase auditions.

See [Violin buzz and contact-static isolation](luthier-buzz-isolation.md) for fixed-gain component toggles, training-only contact balance and sustained harmonic diagnostics.

See [geometry-derived coupled body experiments](luthier-geometry-body.md) for the contact-free plate/cavity/aperture study.

See [f-hole airflow and cut-plate mechanics](luthier-fholes.md) for mesh-checked physical diagnostics.

See [playable cut-plate bodies](luthier-cut-body.md) for coupled f-hole audio experiments.

See [body assembly and feature diagnostics](luthier-body-assembly.md) for phase and observation-path experiments.

See [body error landscapes](luthier-error-landscape.md) for registered factorial maps and fixed-slice exploration.

See [geometry and spatial-radiation studies](luthier-dimensions.md) for measured dimensional context, bounded geometry searches and mechanics/propagation diagnostics.

See [source-separated physical body inference](luthier-source-inference.md) for independent recording-source fits, targeted boundary tests and a same-metric real-reference benchmark.

See [broad separate-source mechanism investigations](luthier-broad-search.md) for excitation/body inventories, crossed confirmation and parameter sensitivity.

See [fixed-model wideband numerical checks](luthier-wideband-checks.md) for frequency-targeted reduction, direct finite-element references, and separated digital/radiation errors.

See [shared-model numerical refinement](luthier-numerical-fixes.md) for the spectral, mesh and implemented multirate checks.

See [fixed-boundary convergence and enriched rendering](luthier-fixed-boundary.md) for the geometry-controlled follow-up and resonance attribution.

See [violin crispness diagnostics](luthier-crispness.md) for separate sustained-brightness and onset-detail trials with level-matched listening ladders.

See [sustained harmonic detail](luthier-harmonic-detail.md) for upper-harmonic placement, concentration and motion diagnostics on frozen performance-matched comparisons.

See [harmonic balance and movement combination](luthier-harmonic-combo.md) for the reference-conditioned factorial listening experiment.

See [expressive violin reference versus combined harmonics](luthier-phrase-combo.md) for the continuous 22-second, two-version performance audition.

See [phrase window and movement comparison](luthier-phrase-windows.md) for fixed-support 85/43/21 ms window and balance-only controls.

See [source versus body with a frozen correction](luthier-source-body-phrase.md) for the expressive four-way pipeline isolation audition.

See [lower body modes and high-frequency compensation](luthier-body-poles.md) for the frozen-source nine-condition body-response study.

See [the provisional violin trio](luthier-violin-trio.md) for saved lower-body/brightness settings and the expressive Thread of Dusk transfer audition.

See [detailed viola and cello body fitting](luthier-family-body.md) for family-specific numerical qualification, fitted coefficients and the complete physical trio.

## Piano

The [native grand piano studio](../../studios/grand-piano.equipment.json)
uses the C5 profile with gentler dampers and a polished ebony finish.
Bind a string-family score part with notes on `key-21` through `key-108`.
The device accepts notes and exposes one mono `out` port. Its `level`
controls the output gain.

Set `lcdRows` to 1, 2, or 3. Each column is one key from A0 through C8,
including the black keys. The bottom row shows active note gates. Each
additional row previews another 180 ms of upcoming attacks. Brightness
follows the resolved velocity of each key. The display follows the
performance clock independently of the damper and soundboard tails.

The native preset uses the packaged physical parameters. The research
candidate workflows below also support explicit pedal timelines and
diagnostic acoustic observations.

Build and audition the first struck-string keyboard candidate through the modeler.
Use fresh output paths.

```sh
mkdir -p build
python3 scripts/instrument_study.py luthier model example piano build/piano.request.json
python3 scripts/instrument_study.py luthier model build build/piano.request.json build/piano
python3 scripts/instrument_study.py luthier model audit build/piano
python3 scripts/instrument_study.py luthier model audition build/piano/candidate.json build/piano.wav
```

The piano prior spans A0 to C8. Key velocity controls strike level and effective
hammer contact time. Shorter contact excites brighter partials. Stiffness stretches
the upper partials, and additional slightly detuned strings enter as the register
rises. A broad soundboard response shapes the output. Key gates control damper
timing, and separate keys can ring together. Use MIDI pitch identity as the note
voice, for example `key-60` for middle C, and allow the profile's `release_frames`
after the last note ends.

The candidate is a standalone, corpus-free effective model. Its coefficients are
authored priors with unknown specimen dimensions. This first pass omits pedal and
sympathetic resonance, and acoustic comparison and native equipment adaptation
require separate work.

### Detailed piano candidate profiles

A piano request can opt into detailed mechanics with a `mechanics` object in
its struck-string keyboard profile. Register knots span the full key range and
interpolate tuning in cents, unison spread, hammer contact duration scale, and
strike position. This version separates the modal strike spectrum from the
attack envelope. The `contact_law` can be `gaussian` or `raised-cosine`; each
is an effective force spectrum with an independent attack envelope.

The string model supports fast and slow decay, a key-dependent damper and an
optional mechanical key-up transient. A finite, causal damped-mode soundboard
response receives the bridge signal after the damper is applied. A zero board
mix auditions the bridge signal on its own. The soundboard tail adds support
after the string source ends. Keep the board modes fixed across keys when
comparing recording views, and treat microphone response and recording gain
as observation parameters.

Both profile versions use the existing Luthier model build, audit and audition
commands. The detailed renderer has its own runtime identity. An effective
soundboard bank describes a one-way response and requires separate measurement
before it can represent the properties of a particular piano soundboard.

### Piano pedals, sympathetic strings and phrase scores

A detailed piano candidate can carry a `PianoAction` profile. The sustain
pedal opens all damped keys, while sostenuto captures keys already down when
the pedal engages. A zero-velocity key gate silently opens only that key.
Una corda picks a different strike voicing at onset, with softer effective
contact and one fewer excited unison where applicable. Pedal events use the
24 kHz score clock and binary down/up states. A same-frame pedal change
precedes the attack. A sostenuto depression captures keys held from an
earlier frame through that instant.

The sympathetic layer drives a bounded set of other-key modes whose
frequencies overlap the struck partials. Open receivers accumulate energy.
Closing the damper attenuates the existing state and stops new drive. The
model shares the existing soundboard radiation path for direct and received
energy. This is a weak feed-forward approximation with authored coupling
strengths. Continuous pedal travel, measured bridge coupling and
recording-calibrated pedal noise would require additional evidence.

```sh
python3 scripts/instrument_study.py luthier model piano-action-study DETAILED_CANDIDATE build/piano-action
python3 scripts/instrument_study.py luthier model piano-score build/piano-action/candidate.json SCORE PEDALS OUTPUT
```

The study exports matched velocities with pedal up, sustain, silent holds,
sostenuto, una corda and combined una corda and sustain. The piano score
adapter reads the normal `submediant.performance` document with one pitched
part, plus a pedal sidecar of `frame`, `pedal` and `down` events. Awkward and
GOAT use the shared plucked-attack contour at each audible onset. Silent
holds, authored timing, pitches and pedal events survive unchanged. Use
`--performance-mode non-expressive` to hear the original written velocities
with all the written pedaling. The render includes a sympathetic stem and a
per-attack velocity trace.

An action profile can also carry an experimental `hammer` object. It models
finite felt compression against two outgoing string waves. String tension,
an assumed speaking length, and the note's frequency set the wave impedance.
A normalized hammer-force pulse drives the damped modes in time. The fitted
observation gain sets level separately. This sits alongside the earlier
effective hammer envelope, which remains available for historical comparison.

The board modes can come from an equivalent orthotropic grand-size plate.
The plate approximation supplies pole frequencies and signed bridge-to-receiver
weights under assumed dimensions and boundary conditions. Its reduced modal
bank represents effective radiation. Actual rib geometry and bridge loading
would need further measurements.

See [Piano hammer, bridge, and soundboard observations](piano-physical-observations.md)
for the literature, SI-unit observation model, and fixed-gain treble comparison.
