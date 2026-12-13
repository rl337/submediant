# Production project acceptance stories

## PJP-STORY-01: Keep working sources private

A composer creates a study, pins original sources and prepares a card preview.
Review selects only distributable files. Applying the exact snapshot plan retains
the private original and excludes unselected notes from the public descriptor.
Validation: `test_production_projects` card/snapshot, reverse-copy and stale-plan cases.

## PJP-STORY-02: Coordinate a score, film and spatial mix

An audio author exports an immutable score edition. A film author returns camera
and scene editions consuming that score. Audio consumes those exports and records
a spatial mix. The artifact DAG validates even though ownership returns to the
first project. Copied receipts validate without the foreign checkout; corrupt
payload bytes fail and intact older editions remain valid.
Validation: `test_production_handoff` and the score-to-scene-to-mix service case.

## PJP-STORY-03: Recover without erasing manual work

An interrupted snapshot has no committed descriptor. Recovery checks its marker
and plan and rejects unrelated or changed destination contents. Sources remain
intact. Validation: interrupted-snapshot and source/destination race cases.

## PJP-STORY-04: Preserve the released Riverbed card

Riverbed is registered in place. The project declaration generates its card using
the existing clip-timing specification. The published URL, section anchors and
verified nine audio excerpts remain available. Validation: documentation gate,
public project validation and the committed Riverbed adapter case.
