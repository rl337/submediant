# Luthier extension boundaries

Luthier coordinates physical modeling, measurements and evidence. Submediant
renders instruments and performances. Both use constructor injection and owning
pyiv Config hooks. This decision prepares agents to extend current mechanisms;
it does not implement a new instrument family. Existing native piano support
remains separate from the future extension scenarios below.

## What is implemented

The installed `luthier` entry point discovers separate pyiv CLICommand objects in
`submediant.luthier_commands`. `compare` resolves `LuthierComparison` through
`LuthierConfig`, which extends `ReferenceBandConfig`. Analysis options stay with
their analyzer. Comparison options own the input frame, byte and candidate-count budgets. Requests
are immutable per-call values; reports are JSON-ready interchange data, with
concrete implementation hashes and the effective measurement schema.

`list --json` reports command migration and checkout availability. Existing
scientific scripts are lazy, explicitly labeled legacy adapters. Their presence
in discovery does not mean their inner workflows have been migrated to services
or that their corpora and fitted artifacts are installed. Neither discovery nor
root help imports those research scripts. The normal wheel includes native
comparison and discovery, not the research-script directory.

The composition root uses pyiv discovery and CLICommand execution. It locally
checks duplicate/missing discoveries and constructs the injector explicitly:
pyiv 1.1.1's generic runner suppresses configuration exceptions and calls cleanup
again after CLICommand already owns that lifecycle. This bounded compatibility
handling is tested; it is not an alternative DI framework.

`PhysicalModeler`, `CandidateFactory` and their Config classes already provide
injected compilers/renderers, but their request unions and family dispatch are
closed. The detailed bowed bundles are not yet variants of InstrumentCandidate.
Portable bowed candidate rendering and extraction of current family adapters
remain required migrations before claiming a general end-to-end modeling API.

## Where an extension belongs

Physical model types own units, bounds, parameter meanings and strict schemas.
Performance types own authored intent and resolved, time-varying controls.
Compilers own discretization and numerical qualification. Renderers own evolving
state, coupling, deterministic scheduling and tails. Observation services own
pickup/microphone mappings and recording assumptions. Fitters own objectives,
budgets and training selection. Analyzers own measurement protocols; reports
present evidence without choosing a new winner. Config classes compose these
services. Commands parse requests and present results.

Use the smallest existing owning interface that fits the mechanism. A command
object is a composition boundary and may resolve a service from its supplied
injector; that service receives concrete typed dependencies, never the injector.
Do not add a universal adapter with unused hooks for hypothetical future models.
Extract a new boundary by migrating an existing implementation and demonstrating
parity. Decoder dispatch may enumerate supported schemas; orchestration must not
accumulate knowledge of each family's internals.

Keep standalone instrument behavior separate from benchmark reconstruction.
Performance-matched pitch/amplitude controls may condition a study; a correction
computed from its reference recording cannot silently become a portable model.
Likewise a recording gain is not a measured instrument efficiency. Retain these
qualifications in candidate provenance and reports.

## Future design checks, not implementations

Mandolin challenges fixed string counts and independent-note assumptions through
paired courses, detuning, coupling, pick direction and repeated tremolo attacks.
Its particular mechanisms and parameters must be established in its own study.

Expressive piano challenges stateless note rendering through hammer excitation,
velocity-dependent timbre, multiple strings, dampers, pedals and shared resonance
that continues across note-offs. Do not reduce future dynamics to a master gain.

A doo-wop voice challenges a fixed source-plus-convolution design through
voiced/unvoiced excitation, time-varying tract resonances, syllable transitions,
pitch movement and breath. Voice controls need not masquerade as string or bow
controls. These are candidate requirements to investigate when authorized, not
a chosen vocal synthesis algorithm or permission to collect voice recordings.

The common contract is reproducible typed inputs, explicit capabilities, injected
mechanisms, observable outputs and frozen replay—not a single physical equation.
