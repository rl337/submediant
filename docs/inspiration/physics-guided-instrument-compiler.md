# Physics-guided instrument compiler: IDL and xylophone vertical slice

**Status:** Inspiration and Codex implementation handoff, 2026-11-21. Non-normative design proposal; do not treat as accepted requirements or claim an implemented compiler.

**Branch:** `research/physical-instrument-compiler`
**Scope:** New opt-in tooling and a playable concert xylophone; no changes to legacy render behavior.

## Intent

Make oscillator architecture discovery a repeatable, evidence-driven process. An agent describes an instrument in physical terms; a deterministic, unit-aware Instrument Description Language (IDL) validator checks the description; a physics-guided candidate generator proposes viable synthesis structures; an offline optimizer fits those structures to matched recordings; a compiler emits a versioned, deterministic Submediant-compatible graph. The product is a reusable family model, a corpus-calibrated profile, and concrete playable instances, **not** a sample player or an expensive physics solver required at playback.

Physics proposes constraints and structure; recordings calibrate; optimization selects/compresses; Submediant performs.

## Repository integration and boundaries

1. Read `AGENTS.md`, `.cursor/rules/`, `docs/requirements/`, and the current source tree before implementing. This handoff deliberately lives in `docs/inspiration/`; it does **not** amend normative requirements. If implementation adds normative requirements, update `docs/requirements/` and the corresponding `.cursor/skills/` in the same change.
2. Inventory actual existing waveform/graph primitives, serializers, equipment factories, typed performance events, routing and rendering constraints. Record verified capabilities and gaps; **do not assume** arbitrary resonators, graph loops, sample rates, stereo outputs, or a general-purpose graph compiler are already supported.
3. Keep legacy Wiggle interoperability, Pocket/Rock kits, guitars, existing string instruments, published audio hashes and current arrangements unchanged. New instruments are opt-in, versioned and independently testable. Do not interfere with Dotty's ongoing violin/viola/cello study or the drum-kit integration.
4. Do not commit third-party reference recordings, proprietary data, training cache, or generated audition WAVs unless rights and repository policy explicitly permit it. Keep fitting input and runtime model artifacts separate.

## Four distinct artifacts

- **Physical specification (IDL):** what physically exists, connections, exciters and playable controls; every scalar has units, source classification and uncertainty where applicable. No executable expressions or arbitrary DSP code.
- **Family graph architecture:** reusable synthesis structure, supported primitive choices and parameter ranges. May include a shared bar/exciter/body topology and stateful coupling where supported.
- **Calibrated profile:** corpus-specific coefficients, calibration conditions, source provenance, held-out scores and known extrapolation limits. Do not conflate a recording's microphone/room with intrinsic bar physics.
- **Concrete instrument instance:** range, bars, mallets, tuning, selected profile, level/routing and serialized performance interface.

## IDL v0.1 proposal

A strict, versioned declarative schema (JSON initially, no arbitrary Python). The vocabulary should support:

- Objects: tuned elastic bars, strings, membranes, plates, shells, cavities, resonator tubes, supports, bridges, mallets/picks/bows and acoustic radiators.
- Geometry: dimensions, cross-sections or thickness profiles, support/contact positions and orientation with explicit units.
- Materials: density, elastic modulus, Poisson ratio and loss parameters, with temperature/measurement context where relevant.
- Relations: attached, supported, struck, coupled, damped, shared resonator and grouping/course relationships; referential integrity and bounded multiplicity.
- Performance interface: stable target IDs, strike position and strength, mallet selection, sustain/damping/choke; future fretting, string choice, pluck position, pick traversal and bow gestures.
- Evidence: measured / manufacturer-specified / literature-derived / inferred / unknown; citations, source pins, uncertainty intervals, unknown-null fields. Unknown physical constants are not fabricated defaults.

Example **illustrative syntax only**, not validated measured dimensions:

```json
{
  "idlVersion": "0.1-proposal",
  "family": "tuned-bar-percussion",
  "instrumentId": "concert-xylophone-study",
  "units": {"length": "mm", "density": "kg/m3", "modulus": "GPa"},
  "components": [
    {
      "id": "bar-C5",
      "kind": "elastic-bar",
      "geometry": {
        "length": {"value": null, "provenance": "unknown"},
        "width": {"value": null, "provenance": "unknown"},
        "thicknessProfile": {"value": null, "provenance": "unknown"}
      },
      "material": {"species": null, "density": null, "elasticModulus": null},
      "supports": [{"positionFraction": 0.224, "provenance": "literature-derived", "note": "illustrative near-node prior, not a measurement"}]
    }
  ],
  "performances": [{"kind": "strike", "target": "bar-C5", "controls": ["strength", "position", "malletId"]}]
}
```

The schema must distinguish **measured** physical values from learned **effective** coefficients. Parameter ranges are constraints, not measured truth. Include schema validation, canonical serialization, unknown-key rejection, unit conversion tests and a non-executable safe parse path. Composition/templates are preferable to hardcoded inheritance.

## Offline compilation pipeline

1. **Corpus gate.** Require identifiable recording and instrument, licensing, pitch coverage, articulations, capture metadata and physical-dimension match. Separate: (A) same-instrument geometry + audio, (B) audio-only calibration, (C) physics-only priors. Never present B+C as verified A.
2. **Physical candidate generation.** For a wooden bar, begin with beam bending-mode predictions (simple Euler–Bernoulli prior, refine with Timoshenko/shear and nonuniform undercut where justified). Predict relative mode frequency/shape, excitation by strike location, damping and optional resonator coupling. Identify assumptions and their uncertainty.
3. **Primitive mapping.** Match physical behaviors to *verified* Submediant capabilities: damped modal oscillators, envelopes, transient/noise excitation, filters, mixers and persistent coupling if available. Unsupported behavior must be reported and either explicitly approximated or scoped out.
4. **Architecture search.** Start sparse. Fit coefficients, inspect residuals, propose additions/removals (mode, noise band, resonator, state), and select using held-out acoustic loss plus complexity and CPU/memory penalties. Avoid choosing solely on training fit. Track deterministic seeds and repeatability.
5. **Measurement.** Onset-align, normalize deliberately, compare relative band/harmonic energy, attack, decay, partial trajectories and velocity-dependent timbre. Score absolute level separately. Distinguish actual waveform render measurements from analytic physics predictions. Include noise floors, capture chain and multiple seeds/takes.
6. **Compile.** Emit a typed versioned graph, model/profile manifest, source pins, uncertainty and a validation report. The runtime must not need reference WAVs, optimization libraries, network access or physics simulation.
7. **Audition.** Render isolated soft/medium/hard hits over multiple pitches, chromatic scale, repeated-note rolls, arpeggio and short melody. Compare to recorded equivalents when licensed and genuinely matched; otherwise report the unmatched comparison clearly.

## Dataset investigation, no false equivalence

- **ReSoXy / AfricaMuseum xylophone collection:** promising physical-instrument documentation and recordings; verify downloadable same-object bar dimensions, note coverage, access and redistribution/analysis terms before using as a matched benchmark. https://resoxy.africamuseum.be/en/xylophone-collection
- **University of Iowa xylophone:** useful multi-pitch, mallet/dynamic and phrase-relevant reference audio; the exact bar dimensions of the sampled instrument have **not** been established. Treat as an **audio-only** calibration benchmark, not a validated physics-to-audio matched specimen. https://theremin.music.uiowa.edu/MISxylophone.html
- **Ringtrue:** beam/bar physics and fitting reference; inspect code and license/version before borrowing implementations. https://reihooneh.github.io/ringtrue/index.html

Document rights per individual recording and source file. Open access does not mean public domain. If no dataset meets the full same-object requirement, deliver an explicitly labeled exploratory xylophone and keep the matched-corpus gate open rather than invent dimensions.

## First vertical slice and acceptance

- A parser validates an IDL xylophone specification and produces actionable errors for unknown dimensions/units, invalid relationships and impossible geometry.
- A deterministic offline generator proposes bar modes and maps them to *existing* compatible synthesis primitives, recording any approximations.
- An optimizer can choose/prune modes and fit parameters against a real xylophone corpus, keeping train/test splits by entire pitch or instrument where feasible; report held-out acoustic error and render budget against a simple hand-authored baseline.
- A playable concert xylophone instance and a short musical audition can be rendered from the compiled model; per-note dynamics, timbral register variation, headroom and stable routing are checked.
- Fixed seeds yield identical audio on the pinned environment. Legacy fixtures remain bit-identical. Serialized round trips, finite/bounded output, performance controls and invalid-input rejection are tested.
- Publish a report stating which parameters are measured, inferred, fitted, unknown or extrapolated; show failures and limitations as well as improvements.
- **No production-default change** and no claim of authentic physical identification from a single corpus.

## Transfer and language coverage gates

**Xylophone → marimba:** Reuse the tuned-bar vocabulary, change bar geometry/material, undercut, mallet and resonator configuration, then recalibrate. Measure whether architecture transfer beats rebuilding from scratch and identify missing physics. Marimba is a *future test*, not part of the first implementation.

**Ukulele → mandolin:** Ensure the schema can *express* fretted strings, a shared bridge/body, pluck position, and paired mandolin courses with slightly different strings and sequential pick contact. These are IDL expressibility fixtures, not immediate DSP implementation requirements. Later compare against existing guitar and bowed-family models without rewriting them.

## Codex execution plan

1. Audit repo, requirements, skills and primitive capabilities; write a short compatibility/gap map.
2. Confirm candidate data availability, matching and licensing. Keep unresolved gaps visible.
3. Propose minimal IDL schema, family graph/profile/instance boundaries, and tests. Request architectural review before broad implementation.
4. Implement the smallest end-to-end xylophone slice on this branch, with tests and reproducible audition commands.
5. Report evidence, audio artifact locations, CPU cost, residual errors, transfer blockers and a proposed next PR. Do not merge or modify defaults without explicit approval.

**Definition of done for this handoff:** Codex can begin from this document, identify exact repository integration points, make the first independently testable implementation plan, and avoid mistaking research assumptions for established constraints.
