---
name: studio-development
description: Modify Submediant's typed song or album models, reusable studio capability contracts, pyiv instrument/effect bindings, or performance-session lifecycle.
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
