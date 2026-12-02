# Intentional production visualization review

Date: 2026-11-29. Baseline: `0068dc66c356ccad7df7e1c055a1adfa5712d83e`
plus the named working-tree documents/assets below. Status: independent fresh-context
review completed; ready for V0 acceptance and bounded V1 prototype planning.
No runtime, readability qualification of future renderers or platform conformance
is established by this review.

## Input manifest

The read-only reviewer received no author conversation, private reasoning or prior
advisor verdicts. The public task brief specified seven intentional representation
families, researched first-class schematics, four purposes independent from output
configuration, eight independent modes, maximal360/intentional flat subsets,
retained actual observations with no audio regeneration, and deferred Dolby/album
work. Exact supplied files:

- `docs/inspiration/recording-mastering-immersive-video.md`
- `docs/inspiration/recording-production-milestones.md`
- `docs/inspiration/studio-schematic-vocabulary.md`
- `docs/inspiration/visuals/studio-visualization/symbol-catalog.json`
- `docs/inspiration/visuals/studio-visualization/symbol-atlas.svg`
- `docs/inspiration/visuals/studio-visualization/connection-conventions.svg`
- `docs/inspiration/visuals/studio-visualization/representation-families.svg`
- `docs/inspiration/visuals/studio-visualization/flat-experiment-480.svg`
- `docs/inspiration/visuals/studio-visualization/maximal-360-plan.svg`
- `docs/architecture/production-visualization.md`
- `docs/architecture/rendering-profiles.md`
- `docs/architecture/rendering-profiles-review.md` (historical)
- `docs/architecture/production-completion.md`
- `docs/requirements/rendering-profiles.md`
- `docs/requirements/equipment-performance.md` (EQP-05/09/11/12)
- `docs/requirements/mastering-station.md` (MST-07)
- `docs/requirements/stories/production-visualization.md`
- `docs/requirements/stories/standard-recording-presentations.md`
- `.cursor/skills/equipment-studio-development/SKILL.md`
- `.cursor/skills/studio-development/SKILL.md`

Supporting source files were the implementations linked in the architecture audit:
component_model, equipment_skins, panel_arrangement, panel_visibility,
performance_layout, performance_video, tabletop_board, studio_video,
mastering_view, room_illustration and source_takes, under `src/submediant/`.
Permitted external references were the exact USITT/TSDCA partner PDF/release,
Shure FP410, Yamaha EM2820, IEC60617 and MathWorks gain/sum URLs in
[the research note](studio-schematic-vocabulary.md), plus the two official YouTube
pages in [the target ledger](../architecture/production-completion.md#selected-immersive-target).
The reviewer was asked for typed evidence-backed findings, counterexamples and
readiness, including contradictions, observation feasibility, source overclaims,
negative cases and legacy compatibility. It made no edits or further delegation.

## Findings and dispositions

No material findings were reported. The reviewer checked separation of purposes,
modes, representations and injected output configuration; bounded observation
coverage independent of original layout; zero hidden audio execution; and planned
missing-data, corruption, stale lineage, silence, overflow, temporal coverage and
legacy cases. It corroborated the audit's original-layout source observations,
10ms mastering aggregates and fixed technical geometry against the cited code.

**Source-verification limitation — recorded, not silently treated as confirmation.**
The Yamaha manufacturer URL returned HTTP403 during independent retrieval, so
that reviewer could not confirm its cited diagram page. The author had read the
manufacturer source during research; the dossier cites it as an illustrative routing
precedent, not normative authority or copied artwork. Recheck access before relying
on it for further detail. No design claim depends uniquely on that source.

The reviewer verified the official YouTube ingestion summary while leaving actual
upload/processing/rotation/listening pending. There were no rejected findings or
material revisions requiring a second fresh review. Concrete schema, footprints,
angular/dwell budgets and resource defaults remain explicitly gated by prototypes.

## Author validation and limits

- Five SVG sheets rasterized and visually inspected, including the atlas,
  connection legend, seven representations, 480p study and360planning strip.
- XML/JSON checks passed for53 unique catalogue symbols, reference integrity,
  parent/alias references, anchor bounds, monochrome vectors with no raster/script
  dependencies, seven representation examples and13 milestone-linked story IDs.
- Targeted local document paths checked, including linked source modules.
- `PYTHONPATH="$PWD/src" build/docs-venv/bin/python scripts/check_documentation.py`
  passed: warnings-as-errors Sphinx build,734 retained anchors across8 pages,
  110 root exports,25 component images and published executable examples.
- No runtime source changes were made for this dossier. Earlier997-test booth
  results belong to the preceding audio fixture work and are not evidence that
  the proposed rendering architecture is implemented.

Generated QA images/check helpers remain under ignored
`build/studio-visualization-research/`. Tracked SVGs and their catalogue are
original design artifacts, not actual signal observations or qualified renderers.
