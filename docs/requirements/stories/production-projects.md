# Production project acceptance stories

## PJP-STORY-01: Keep working sources private

A composer wants listeners to preview a study without publishing unfinished
takes or private working notes. To check what will leave the studio, the
composer creates a study, pins original sources and prepares a card preview.
Review selects only distributable files. Applying the exact snapshot plan retains
the private original and excludes unselected notes from the public descriptor.
Validation: `test_production_projects` card/snapshot, reverse-copy and stale-plan cases.

## PJP-STORY-02: Coordinate a score, film and spatial mix

A composer needs a spatial mix that follows the camera in a film. If the film
and music teams use different score revisions, sounds may move at the wrong
moment. To keep the handoff traceable, an audio author exports an immutable score edition. A film author returns camera
and scene editions consuming that score. Audio consumes those exports and records
a spatial mix. The team can verify the chain of editions even though ownership returns to the
first project. Copied receipts validate without the foreign checkout; corrupt
payload bytes fail and intact older editions remain valid.
Validation: `test_production_handoff` and the score-to-scene-to-mix service case.

## PJP-STORY-03: Recover without erasing manual work

A producer returning to a failed export needs to know which files are safe
to recreate. A collaborator may have edited the destination since the failure,
so blindly starting over could erase their work. An interrupted snapshot has no committed descriptor. Recovery checks its marker
and plan and rejects unrelated or changed destination contents. Sources remain
intact. Validation: interrupted-snapshot and source/destination race cases.

## PJP-STORY-04: Preserve the released Riverbed card

A publisher wants to bring the existing Riverbed listening page into the
project catalog without breaking bookmarks or changing the musical passages
that listeners have shared. The publisher registers Riverbed in place. The project declaration generates its card using
the existing clip-timing specification. The published URL, section anchors and
verified nine audio excerpts remain available. Validation: documentation gate,
public project validation and the committed Riverbed adapter case.
