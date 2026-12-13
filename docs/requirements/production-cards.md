# Production cards

## Ownership

Documentation owns the card and its durable URL. The production owns source,
experiment and edition provenance; video assembly owns credit timing and export
validation. A production card is public documentation, not the private session.

## PCD-01: Stable identity and address

Each featured production MUST have a stable identifier, canonical HTTPS page
under the published documentation base, and a card in the production index.
A display-title change MUST NOT silently move its permalink. Later editions
SHOULD remain on the same card with distinct source and render identities.
Existing published pages and anchors MUST remain resolvable under DOC-02.

## PCD-02: Notes and evidence

Cards MUST identify authorship, setting, production notes, experiments attempted
and outcomes, relevant model limits, and reproducible sources. Historical
validation MUST be distinguished from newly performed checks. Original private
sources and complete renders MUST NOT be required by the public documentation
build. Selected artwork MUST retain attribution and its applicable licence.

## PCD-03: Audio and visualizations

Cards MUST provide small, described inline audio examples and relevant labelled
visualizations. Audio MUST have controls, no autoplay, `preload="none"`, a visible
duration and a download alternative. Comparisons MUST state which parameters
and gains differ; unreported per-clip normalization MUST NOT imply a matched
experiment. Cropped performance excerpts MUST preserve state and absolute time.
Generated media MUST remain under `build/`, be prepared explicitly with verified
content caching, and be copied and checked in the published HTML artifact.

## PCD-04: QR and credits

Production QR assets MUST encode the canonical HTTPS card address and preserve
at least four quiet-zone modules. The project logo MUST appear beside the QR,
without covering modules. Credit durations belong to the production's assembly
manifest, separately from the musical timeline. QR-bearing release editions
MUST check the deployed destination and decode the code from the encoded video
at its presentation size. A local build or scan MUST NOT be described as proof
that the public page is live; unresolved destinations MUST remain explicit.

## Acceptance anchors

- `docs/sphinx/production-cards/`: curated cards and index.
- `examples/foley/riverbed/production-card.json`: first card and edition identity.
- `scripts/build_production_card_assets.py`: deterministic assets and cache.
- `scripts/check_documentation.py`: HTML/media/URL checks.
- `tests/test_production_cards.py`: identity, accessibility and QR contracts.

Workflow: [project documentation](../../.cursor/skills/project-docs/SKILL.md).
