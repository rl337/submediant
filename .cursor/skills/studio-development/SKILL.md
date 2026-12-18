---
name: studio-development
description: Modify Submediant's typed song or album models, reusable studio capability contracts, pyiv instrument/effect bindings, performance-session lifecycle, or injected production visualization and observation-coverage boundaries.
---

# Develop reusable Submediant studios

Read [STD-01 through STD-08](../../../docs/requirements/studio-execution.md) and
[the studio design](../../../docs/architecture/studio-execution.md) before
changing these boundaries. The studio is reusable execution code; a song is data.

1. Locate the relevant typed definition and injected service. Decode JSON only
   at interchange boundaries. Use frozen objects with defensively frozen nested
   collections and typed lookup maps. Preserve canonical imported identities;
   do not hide a mutable record behind a dataclass or add `__getitem__` to avoid
   migrating a consumer. Programmatic construction must not retain old pins on
   changed executable fields (STD-01).
2. Put instrument/effect behavior in the studio and musical patches, placements,
   gains, and cues in song data. Do not infer instrument implementations from
   song names, paths, or display labels (STD-02).
3. Derive compatibility from the song's actual asset variants, engines, node
   operations, signal/input contracts, and routing. Validate sound-source roles,
   dependency pins, lineage and trims before executing any album track. A
   capability match does not bypass the approved WAV digest (STD-03/STD-05).
4. Extend StudioConfig's typed implementation hooks. Call super().configure()
   for additional bindings; keep owning options out of shared Settings.
   Construct a fresh Config and injector per performance; reuse the Config
   class and immutable studio definition. Injectors stay in the composition
   root. Reset caches and observers on repeated executions (STD-04).
5. Preserve old JSON/API and excerpt adapters, both skins, optional-video
   dependency behavior, and one audio execution per full WAV/video export.
   Protect known input and output aliases, including studio descriptors and
   discovered artwork, symlinked parents and existing hard links (STD-06).
   Assert staged-export failure preservation, cleanup and encoder reaping; use
   STD-06's decoded-frame oracle for the Atomcore reference comparison.
   A JSON descriptor cannot import classes or
   contain executable song-specific wiring (STD-07).
6. For skin changes, use immutable SkinDefinition and typed palettes/materials.
   StudioDefinition owns the default; resolve render overrides once and pass the
   object through to painters. Do not look up custom IDs or attach palettes to
   songs. Preserve standalone excerpt/full-export defaults and validate colors
   without importing Pillow. Use the injected board factory for new geometry
   (STD-08); verify builtin frames and real custom palette propagation.
7. Add focused failing behavior tests before implementation: a second compatible
   song, a genuinely used injected override, an incompatible song rejected
   before execution, repeatability, isolation, and invalid input/identity cases.
   Use the existing unittest fixture/subTest conventions for parallel cases.
   Run the documented suite and, when DSP/routing changes, the complete single
   and album acceptance checks in the design guide. Keep generated files in
   build/. Report remaining legacy adapters and unverified interoperability
   scope explicitly; mathematical examples alone do not prove upstream parity.

Use `wiggle-conformance` for imported DSP semantics and `di-config-ownership`
for service-owned options. The existing template skills remain unchanged; this
project-specific workflow implements the new studio requirements.


For the planned recorded Performance boundary, also read
[PERF-01–07](../../../docs/requirements/recorded-performance-composition.md).
Do not merge MusicalSong or live PerformanceResult semantics into recorded-audio
values. Keep immutable leaf/composite values free of I/O; place verification and
bounded resolution behind owning typed injectables/Config hooks. Mastering accepts
the selected resolved bus while old package/mix adapters stay intact. Prototype
clock/trim/alignment and immutable provenance before freezing a new public schema;
do not retrofit historical package identities or imply retained multitracks from
a selected stereo mix.


For planned Logic/Music producers and consumers follow
[SIG-07–10](../../../docs/requirements/typed-signal-domains.md). Keep port direction,
payload schema and timing distinct from sampled signal domains. Preserve authored
versus resolved musical-event contracts, and keep both separate from recorded
Performance. Do not accept a declared Music output until execution actually routes
its produced events; validate explicit interpretation/merging and deterministic
state/trigger behavior without changing legacy musical-input semantics.


For planned visualization changes follow
[RPF-01–12](../../../docs/requirements/rendering-profiles.md). Put purpose policies,
view/representation plans and resolution/projection/layout on owning typed
rendering services and Config hooks, not recorded Performance or global Settings.
Reuse existing immutable graph IDs, DI and retained observations; visual instances
must not duplicate execution nodes. Preserve legacy export adapters. Preregister
bounded observation coverage independently of the first layout and prove that
recomposition executes zero audio processing. Missing data requires an explicit
allowed alternative or failure. Keep eight modes independent, complete semantic
coverage explicit and actual used equipment truthful. Prototype measured flat and
spherical content before freezing public interfaces; see the visualization design
and V0–V6 milestone acceptance.

For V2/V3 story-driven observation work read
[the six-purpose/mode stories](../../../docs/requirements/stories/production-video-purposes.md)
and [the observation plan](../../../docs/architecture/production-observation-plan.md).
Keep acquisition capability separate from render mode, purpose and size. Compile
view obligations into bounded stage-specific observation unions before each normal
audio execution; later masters are new verified children, not guessed future data.
Preserve legacy runtime guards and parent identities. Use verified immutable bundles
for a separately qualified renderer-only reader; never recreate an old DSP session
merely to decode observations. Qualify schema/analysis compatibility explicitly.
Record actual event/state, geometry, samples/aggregate precision, clocks/latency/tails,
comparison/editorial lineage and actual dynamics gain where required. Check promotion
without audio and test missing/stale/closed/corrupt data, invalid windows, resources,
parent protection and fresh-process reuse. Keep public APIs provisional until the
V2 prototype and independent review qualify them.

The implemented V2a boundary is `observation_plan_model`/`observation_planning`;
read [its guide](../../../docs/architecture/observation-planning-v2a.md). Use typed
briefs, catalogues and obligations through `ObservationPlanningConfig`. A producer
offer is not retained evidence; a descriptor hash is not byte verification. Preserve
full ancestor-lineage and every metric input's timeline. Keep semantic channel
identity independent of encoding, and DAG traversals bounded with visited nodes.
Report known/unknown costs and acquisition versus later-analysis visits separately.
Do not promote scratch-only logical coverage to complete release coverage. Run
`tests/test_observation_planning.py`, `tests/test_observation_derivations.py` and the
real-booth `scripts/check_observation_plan.py` dry run. Keep file verification,
persistence, algorithm qualification and legacy adaptation in V2b/c.


For the implemented V2b–d bounded recording profile, use
[durable observations and independent replay](../../../docs/architecture/observation-bundles-v2.md).
Prepare `EquipmentObservationRecorder` before the normal execution; declare hidden
signals independently of widgets. Retain stage-local immutable fragments and actual
parent identities. Source identity includes the authored/resolved performance, not
only gear. Use `ObservationBundleService` for verified bounded private readers and
`RetainedEquipmentView` for renderer data; never reconstruct a DSP session to view
observations. Keep the analysis cache separately owned and disposable. Preserve
normal/authored/declared provenance distinctions and actual native clocks/tails.
Run the focused observation tests and fresh-process replay proof for changes to
this boundary. Qualified release data does not qualify an all-mode release video;
unsupported instruments, legacy migration and new numerical algorithms need fixtures.


Open-space capture procedure: [REC-15 guide](../../../docs/guides/open-space-capture.md).

Saved-emission room capture procedure: [REC-16 guide](../../../docs/guides/retained-emission-room-capture.md).
