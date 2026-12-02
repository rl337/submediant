# V2a: logical observation acquisition and capability planning

Implemented 2026-11-30. This increment implements typed requests, producer-catalogue
validation, story/view coverage selection, bounded acquisition planning and logical
inventory capability reports. It does not implement V2b persistence or V2c byte
verification/analysis execution. [V2 design](production-observation-plan.md) and
[production stories](../requirements/stories/production-video-purposes.md) remain the
product context; later video readability/coverage remains V3. The subsequent
[V2b–d implementation](observation-bundles-v2.md) separately qualifies durable
reading, numerical analysis and actual booth/mastering replay.

## Entry points and boundaries

Import the provisional modules directly:

- [observation_plan_model.py](../../src/submediant/observation_plan_model.py): frozen
  values for objective, six preset conveniences, musical participants, producer
  stage/revision/branch/parents, subjects, clocks/channels/windows, timelines, data
  requirements, acquisition offers and claimed inventory descriptors.
- [observation_planning.py](../../src/submediant/observation_planning.py): injected
  `ObservationCompiler`, `ObservationCapabilityChecker`, `ObservationPolicy`,
  `ObservationDerivations` and owning `ObservationPlanningOptions`/Config hooks.

The input boundary is an authored catalogue of producer capabilities and view
obligations. V2a checks internal consistency, not whether an executed studio really
implements those declarations. Inventory descriptors contain claimed hashes/sizes;
the checker does not open files or verify bytes. The reports always state
`bytes_verified=False`, `analysis_executed=False` and `video_qualified=False`.
No dictionaries conceal mutable model state, no serialized class names execute,
and no audio service is a dependency of these planning services.

`ObservationCompiler.compile(brief, catalogue, baseline, views, render_mode=...,
acquisition_intent=...)` produces a logical acquisition plan. `checker.check(plan,
inventory)` reports described-retained, described-derivable or unavailable
obligations. Genuinely inapplicable views have a separate reason record.
`described_production_covered` applies only to the complete release-intent obligation
set; it is not a release-video qualification or physical artifact verification.
Scratch-only plans can cover their own obligations while this complete-production
indicator remains false.

## What the compiler selects and checks

The six presets supply story references and validate their musical scale/objective;
a preset is optional so a four-player environment study remains compositional.
Participant inventory is authored independently of DSP nodes, kit pieces and mics.
The selected output stage is explicit. No resolution or projection is attached to
these audio/data identities.

Scratch focuses on the studied question: internals/listening for instrument studies;
environment/capture/listening for room studies; mastering/listening for mastering
studies; performance/capture/mixing/listening for ordinary performances. Unused
mix/master or a declared nonphysical environment is inapplicable. Missing data
never makes a relevant mode inapplicable.

Release-intent acquisition includes every applicable view regardless of whether
the current render request is scratch or release. Missing view obligations fail;
so do placeholder obligations with the wrong semantic kind/stage. Source baseline
obligations include graph, parameters, events and initial control state. Listening
needs sample/metric evidence from the selected output branch. Comparison metadata,
reference stream requirements and dry/wet contribution provenance are explicit.

Producer offers are distinct from retained evidence. Unknown subjects, unsupported
current-stage data, stale parent references, cycles, inconsistent stream timelines,
invalid sample shapes and incompatible precision fail before audio. Required future
stages can remain pending with unknown acquisition sizes; `complete_bound=False`
and explicit unknown stage IDs prevent those costs being counted as known zero.
`stage_acquisition_planned(id)` checks a selected revision and known acquisitions,
not whether that stage has executed or storage exists.

Identical acquisitions are deduplicated while separate obligation/story references
are preserved. Request windows, fidelity and precision remain separate even when
two metrics share one wider raw stream. There is no overlapping-window optimizer
or global minimum-storage set-cover solver in this increment.

## Data and precision

Requirements are a closed typed union:

- `SnapshotRequirement`: graph/settings/events/geometry/routing/recipe/editorial/
  reference/comparison/provenance/model/summary kind and schema version. It has no
  fake sample-encoding or sample-window fields.
- `SampleRequirement`: scoped signal, half-open clock/channel window, exact float64,
  PCM16 or PCM24 fidelity and declared units. There is no implicit quantization,
  resampling, calibration or channel reinterpretation.
- `MetricRequirement`: typed method/version, explicit input stream requirements and
  output resolution. Correlation takes one stereo stream or two distinct mono
  subject/channel inputs from a common stage/window. Different encodings of one
  mono channel do not become two semantic channels.

Acquisition specifications compute sample/metric payload bytes from dimensions.
Snapshots declare producer-enforced maximum encoded bytes and record counts; V2b
must enforce them, not treat estimates as measured output. Timed records carry
production placement/origin/trim, algorithmic latency, tails and physical-timing
identity separately. Neither a display nor a planning query removes propagation.

Metadata-only derivation rules describe eligibility for sample levels, a single
power-of-two Hann-spectrum window, paired-channel correlation and exact whole-bin
level/correlation queries. They do not execute or newly qualify those algorithms.
Rules preserve input fidelity/units and clock/window/channel contracts. Partial
bins cannot claim exact interval statistics; envelope bins cannot supply waveforms,
spectra or true peaks. Aggregate offers also validate all input alignments, not
just the first channel. Gain/reduction observations require a declared gain/reduction
stream and are not reverse-engineered from ordinary audio. True-peak acquisition
format/analysis is intentionally unsupported in this slice; a future obligation
may remain pending rather than acquire a mislabeled sample-peak aggregate.

The logical window type accepts declared integer clocks up to192kHz. That is not
qualification of native source synthesis or numerical analysis at every such rate;
V2b/V2c adapters and algorithms must qualify their actual supported profiles.

Inventory matching includes exact producer revision/branch, immediate parents,
full ancestor-lineage commitment, data format and timeline, plus declared size/
record limits. Same-named ports and equal array shapes cannot substitute another
production revision. These are metadata checks; hashes are still claims until V2c.

## Observation resource accounting

Owning options cap catalogue/stage/participant/obligation counts, retained/staging
bytes, observational working-set estimates, records and acquisition/derivation
sample visits. Defaults are bounded prototype policy, not new global limits on
Submediant or measured whole-process performance guarantees.

Reports separate known acquisition observer sample visits from subsequent analysis
visits, acquired payload/overhead from derived-analysis output, and retained bytes
from temporary working/staging cost. Direct metric acquisition has observer work
and FFT workspace even though it needs no later derivation. Snapshots include a
conservative decode multiplier and per-record allowance; raw copies use bounded
blocks. Unknown future costs stay explicit. V2b/c must validate/enforce actual
writer/analysis memory behavior; these estimates do not bound instrument DSP,
video encoding or the entire Python process. No wall-time speedup is promised.

## Reproduce the realistic dry run

```sh
PYTHONPATH=src .venv/bin/python scripts/check_observation_plan.py
```

The script loads the real padded-booth guitar song/binding/studio/scene, compiles
its actual declared equipment and geometry without executing audio, and binds the
real console left/right ports to the plan. It emits planning reports only under
ignored `build/observation-v2a/`. Scratch-render and release-render requests share
one release-intent acquisition identity. The deliberately empty inventory leaves
all stages pending; it does not fabricate recorded artifacts. Mastering is honestly
inapplicable because that example selects no mastering stage.

The regression fixture matrix covers all six presets (both room and mastering
comparison variants), scratch/release and scratch-only/release-intent acquisition.
Additional cases cover optional references, solo contribution provenance, promotion
failure, source versus future-stage readiness, exact metric windows, direct observer
budgets, stale/timed/undersized descriptors, duplicate correlation channels, aggregate
timing and shared-ancestor DAGs. Config override tests change actual planning behavior.
The [implementation review](observation-planning-v2a-review.md) records findings and
resolutions; this is not evidence of implemented V2b/V2c or full video coverage.

Final validation: **1017 tests run,4 skipped**, full suite green; documentation
checks and the zero-audio booth planning proof passed. No V2b/c qualification is
implied by those results.
