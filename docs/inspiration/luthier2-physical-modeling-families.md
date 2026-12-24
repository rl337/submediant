# Luthier2: physically modeled instrument families

**Status:** Inspiration and spike handoff, 2026-12-23. Non-normative research note; do not treat as accepted requirements or claim implemented families.

**Scope:** Guidance for producing playable, modular instrument *families* (bowed, plucked/guitar, piano/struck-string, bar/mallet, and shared body systems) on top of the existing Luthier analysis pipeline. Complements the earlier [physics-guided instrument compiler](physics-guided-instrument-compiler.md) work.

Continue with the [project and reference register](luthier2-sources.md) and
[ranked family studies](luthier2-review.md).

## Intent

Move from offline candidate generation and reference-matching toward reusable instrument families that can be:

- Assembled from physical components (string, plate/body, air, excitation, contact)
- Tuned from geometry, materials and construction parameters
- Evaluated with the existing Luthier diagnostics
- Played or previewed at dual fidelity (lightweight real-time or near-real-time path + higher-fidelity offline path)
- Used inside Submediant equipment studios and performance data

Physics describes the instrument; Luthier calibrates and scores it; a family engine makes it playable.

## Repository integration and boundaries

1. This document lives in `docs/inspiration/` and does **not** amend normative requirements. If implementation adds requirements, update `docs/requirements/` and the corresponding skills in the same change.
2. Inventory the current Luthier modules (`luthier_*`, `bowed_*`, `guitar_*`, `piano_*`, `bar_*` / `marimba_*`, `physical_modeler.py`, modal synthesis extension, body assembly and coupling code) before designing new interfaces. Record verified capabilities and gaps.
3. Keep legacy Wiggle interoperability, published audio hashes, and existing instrument studies unchanged. New family engines are opt-in, versioned and independently testable.
4. Do not commit third-party reference recordings or generated audition audio unless rights and repository policy explicitly permit it. Keep fitting inputs and runtime model artifacts separate.
5. Prefer composition of reusable components over new hard-coded instrument engines.

## Source projects and how to use them

### FrankenSim — component systems, provenance, biomechanics

**Repo:** [Dicklesworthstone/frankensim](https://github.com/Dicklesworthstone/frankensim)  
**What it is:** Certified simulation and design kernel (Rust) with geometry, meshing, physics solvers, optimization and rendering under a contract-backed workspace. Includes WASM browser demos and component-style instrument descriptions.

**How to use it for Luthier2:**
- Study the component and contract style for describing instruments as assemblies of geometry, materials and solvers rather than monolithic engines. Map this onto Luthier’s existing body, string and excitation modules so families become compositions.
- Borrow the evidence/provenance ledger idea so each family version records the physical parameters, calibration sources and diagnostic scores that produced it. This pairs well with Luthier’s existing reference-energy and error-landscape tools.
- Examine the biomechanical modeling (hand/finger skin, tendons, muscles in guitar simulation) for fretting and bowing interaction. A first-class player-contact component would let family models respond to fretting position, bow force/speed and contact point as physical inputs rather than abstract controls.
- Use the WASM/demo approach as a reference for how a reduced-order family model could be exported for quick design feedback, while the high-fidelity path remains in the offline Python pipeline.

### Resonant Grand — specialized high-fidelity coupling

**Repo:** [cyrcule/ResonantGand](https://github.com/cyrcule/ResonantGand)  
**What it is:** Real-time physical modeling grand piano (C++ / VST3 / CLAP / AU) with no samples. Models hammer/felt contact, transverse + longitudinal string modes, orthotropic soundboard + ribs, air cavity and string–body coupling. Offers dual fidelity modes and transparent parameter effects.

**How to use it for Luthier2:**
- Treat the piano family as the closest existing Luthier target. Deepen string–soundboard–air coupling and add longitudinal modes using the same clear, equation-level style. Keep the dual-fidelity pattern (fast preview vs higher-resolution offline).
- Apply the same specialized-coupling approach to other families: orthotropic top-plate + brace + air models for guitars, and plate + air + f-hole radiation for bowed instruments. Make thickness, brace height, bridge mass and material moduli have inspectable, documented effects on modes and radiation.
- Use the transparent documentation style so advanced users (and future Luthier calibration) can see which assumptions are active.

### PMS (xirtus) — efficient family coverage and wear

**Repo:** [xirtus/pms](https://github.com/xirtus/pms)  
**What it is:** Pure-Rust, zero-external-crate physical modeling synthesis toolkit covering many instruments. Tiny WASM binary, real-time capable, with physical wear/aging parameters across domains.

**How to use it for Luthier2:**
- Provide each family with a lightweight real-time or near-real-time preview path that can update while the user changes geometry or materials. The high-fidelity offline model remains available for reference matching.
- Add physical aging or wear parameters (string age, felt compression, wood moisture or surface wear) as first-class, controllable dimensions rather than one-off hacks.
- Study the zero-dependency efficiency techniques when considering export of a family model to a lighter runtime (WASM, plugin, or Submediant studio instrument).

### Pajupilli — broad GM-style physical models and room coupling

**Repo:** [jyrkialakuijala/pajupilli](https://github.com/jyrkialakuijala/pajupilli)  
**What it is:** C++ physical modeling suite covering a wide range of instruments with room models. Practical, playable models rather than research-only solvers.

**How to use it for Luthier2:**
- Reference for how a family engine can remain practical and playable while still being physics-based. Useful when deciding which effects (room, sympathetic resonance, body radiation) belong in the family model versus the surrounding Submediant equipment/studio chain.
- Look at how multiple instruments share infrastructure (string models, body responses, room) so Luthier families do not each reinvent coupling and radiation.

### DustyTable — high-rate contact mechanics

**Repo:** [aike/DustyTable](https://github.com/aike/DustyTable)  
**What it is:** VST3 / standalone plugin that generates vinyl record noise by physical modeling. Emphasizes high-rate contact mechanics (stylus, cantilever, tonearm) with substantial oversampling on the mechanical stages.

**How to use it for Luthier2:**
- Isolate contact stages (bow–string stick-slip, hammer–string, string–fret, string–nut) and experiment with higher internal rates only on those stages. The rest of the model can stay at audio rate or a moderate multiple.
- Useful for improving the existing bowed contact and piano hammer models without forcing the entire family simulation to extreme rates.

## Suggested family targets and migration notes

| Family | Current Luthier foothold | Primary techniques to apply | Dual-fidelity goal |
|--------|---------------------------|-----------------------------|--------------------|
| Bowed | `bowed_*`, `luthier_bowed`, violin candidates, bow contact | FrankenSim biomechanics + Resonant Grand body coupling + DustyTable high-rate contact | Real-time bow-gesture preview + offline high-fidelity |
| Guitar / plucked | `guitar_*`, `plucked_string_model`, shared fits | FrankenSim components + Resonant Grand top-plate coupling + interactive parameter feedback | Live brace/top-thickness preview |
| Piano / struck-string | `piano_*`, struck-string keyboard, panel radiation | Resonant Grand specialized coupling + DustyTable hammer contact + dual fidelity | Fast playable path + high-res offline |
| Bar / mallet | `bar_*`, marimba, struck-bar response, auto-modeler | FrankenSim components + PMS-style real-time modal preview + aging | Geometry-change preview + calibration path |
| Shared body / plate | `luthier_body_*`, geometry body, hollow body, f-holes, modal | FrankenSim component system + Resonant Grand orthotropic plate + air | Reduced-order + higher-resolution versions of the same description |

## Recommended spike sequence

1. **Shared component layer.** Define a small set of reusable components (string, plate/body, air cavity, excitation, contact) with clear interfaces. Instrument families become assemblies. Add a simple provenance record that works with existing Luthier diagnostics.
2. **One family end-to-end.** Pick the strongest current foothold (bowed or guitar). Produce both a high-fidelity offline model and a lightweight preview. Wire the preview into the existing studio/equipment system so it can be driven from note/performance data. Demonstrate interactive parameter changes that update the sound.
3. **Contact upgrades.** Isolate contact stages and experiment with higher internal rates (DustyTable pattern).
4. **Second and third families.** Reuse the component layer and dual-fidelity pattern.
5. **Validation.** Score the new family models with existing Luthier reference-matching and diagnostic tools so progress is measurable against the current pipeline.

## Success criteria for the spike

- Each target family has a playable or near-real-time model that can be driven from Submediant note/performance data.
- Physical parameters (geometry, materials, construction) visibly and audibly affect the sound.
- The model remains compatible with Luthier’s existing analysis and calibration pipeline.
- At least one family demonstrates interactive design feedback (change a parameter → hear the difference within a second or two).
- Provenance of physical parameters and calibration sources is recorded.

## Out of scope for this note

- Changing production defaults or legacy render behavior.
- Committing third-party audio corpora.
- Claiming that any of the cited projects should be vendored or that their exact numerical methods must be copied. The goal is architectural and technique inspiration, not code transplantation.

**Definition of done for this handoff:** A developer can begin a Luthier2 family spike from this document, identify exact integration points in the current Luthier modules, and avoid mistaking the cited external projects for normative Submediant requirements.
