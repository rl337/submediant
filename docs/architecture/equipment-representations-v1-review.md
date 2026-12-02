# V1 equipment representation implementation review

Date: 2026-11-30. Baseline: `0068dc6` plus the working-tree V1 implementation.
Status: independent implementation review and resolution check passed within the
[bounded prototype scope](equipment-representations-v1.md). Later production-mode,
portable typography, observation-store and spatial-video acceptance is not claimed.

## Review package

A fresh read-only reviewer received the public implementation brief and these
files, with no author conversation or prior architect verdicts:

- `src/submediant/equipment_representation_model.py`
- `src/submediant/equipment_representation.py`
- `src/submediant/schematic_symbols.py`
- `src/submediant/data/schematic/symbols.svg` and `catalog.json`
- `pyproject.toml` package data
- `tests/test_equipment_representation.py`
- `tests/test_schematic_symbols.py`
- `scripts/check_equipment_views.py`
- RPF-01–10, the first three production-visualization stories and the
  production-visualization architecture note.

Supporting source was component_model, equipment_model, recording_model,
performance_execution, source_takes and performance_spool. A resolution check also
received the prototype guide. The review considered runtime correctness, bounds,
port scopes, missing/expired observations, provenance, resource limits, packaging
and invented controls. The reviewer made no edits or further delegation.

The primary agent also consulted the existing read-only architectural advisor
before settling the implementation. Its recommendations established explicit
inner/outer boundary occurrences, visual endpoint maps, real applicability,
configured-font qualification and a small provisional API.

## Findings and resolutions

1. **P2: meter label outside declared footprint — accepted/fixed.** Measured meter
   reserve now includes the scale label and descenders. Every family is checked
   against exact configured-font text bounds, including the meter.
2. **P2: readouts/sliders rendered as knobs — accepted/fixed.** A readout has no
   invented control glyph. Declared knobs and sliders have distinct geometry with
   positions derived from their resolved values. Regression checks actual control
   kinds and setting IDs rather than merely counting circles.
3. **P2: generic caption overlaps fourth input — accepted/fixed.** The caption now
   follows measured port rows. A synthetic four-input nested graph fixture proves
   text containment and clearance, with no claim that it is measured production
   audio.
4. **P2: expanded graphs accepted leaf nodes — accepted/fixed.** Applicability is
   checked at the actual graph entry point. Direct requests fail; only explicitly
   permitted alternatives may select a minimal representation. Both cases are
   regression fixtures.

There were no rejected findings. The reviewer rechecked the final code and ran
the new nested-boundary/control regression, confirming all four counterexamples
were resolved and reporting no remaining actionable concern in V1 scope.

## Validation

The retained-booth proof produces twelve SVG snapshots, including all seven
applicable families, a routed rig, repeated views of the same amplifier and three
meter windows. All share one audio render/WAV identity; windows have distinct
presentation identities. Synthesis, block DSP, recapture and mastering entry points
are forbidden during view generation. Before/after retained artifact hashes match.
The original source execution is closed before replay. The existing exact
recorded-runtime guard remains: this proof does not qualify older takes across
source/runtime revisions or authorize implicit rebuilding.

A wheel was built offline with the existing cached build backend. The catalogue,
SVG definitions and renderer are present, and53 symbols load directly from that
wheel, without relying on repository-relative documentation assets. Twelve native
SVGs were rasterized; family/rig, graph, face, numerical, meter and polar examples
were visually inspected in the configured Menlo environment. SVG fonts remain
unembedded; portable fallback metrics are not qualified.

Documentation checks passed, including the warnings-as-errors Sphinx build and
published executable examples. Focused representation/symbol regressions pass.
The final stable-code full suite passed: **1001 tests run,4 skipped**, in263.2s.
An initial run overlapped source edits and correctly rejected the changed retained
runtime; it is not the final qualification run. Final output is retained in
`build/equipment-views-v1/unittest-final.log`.

Generated views, reference WAV, proof metadata, wheel and logs live under ignored
`build/equipment-views-v1/`. The prototype introduces no synthesis, capture or
mastering changes and does not replace legacy technical boards.
