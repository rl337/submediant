.. _production-projects:

Production projects
===================

Use ``submediant projects`` to maintain sources, prepare production cards and
exchange pinned artifacts between Submediant and Waxworks. Git operations,
rendering and deployment remain manual. Run from the checkout root or place
``--root /absolute/checkout`` immediately after ``projects``.

A project has one ``production-project.json`` descriptor. It is separate from
the capture/mix package called ``production.json``. Private sources default to
``local-music/productions/<id>``; reviewed snapshots to
``examples/productions/<id>``. Generated audio, cards and transfer evidence stay
under ``build/``. Creative status and directory visibility are independent.

Start or adopt sources
----------------------

Create a private scaffold::

   submediant projects init rain-study --title "Rain Study" --author "Richard" --kind study
   submediant projects list
   submediant projects show local-music/productions/rain-study
   submediant projects validate local-music/productions/rain-study

The scaffold provides source, assets, notes, scores and editions directories.
Edit its declaration to record licensing, notes, attempted experiments, media
and publication selections. Unknown licenses and unreviewed metadata block a
public snapshot. Pin changed working files with ``track``::

   submediant projects track local-music/productions/rain-study notes/README.md --role notes --license MIT

``adopt`` registers an existing directory without moving its selected files::

   submediant projects adopt examples/my-study --id my-study --title "My Study" --author "Richard" --kind study --edition draft-v1 --file score.json --role-path scores=score.json --license MIT

Only explicitly selected sources become owned files. Existing Riverbed Resonance
sources are adopted in place at ``examples/foley/riverbed``. Its published
permalink and source bytes are retained; its relocation declaration deliberately
blocks transfer until portability is reviewed.

.. _production-project-handoffs:

Score, scene, spatial mix
-------------------------

The workflow records a DAG of artifact editions: a Submediant score produces
Waxworks scene and camera exports, which become inputs to a Submediant spatial
mix. Returning to Submediant is valid. A logical key identifies application,
project, edition and artifact; it binds one hash and one set of input, clock and
space metadata. New bytes need a new edition. Intact older editions stay valid.

Record an output and export its handoff::

   submediant projects artifact local-music/productions/rain-study score scores/score.json --edition score-v1 --role score --format my-score/1
   submediant projects handoff export local-music/productions/rain-study --artifact score-v1/score --output build/rain-score-handoff.json

For timed outputs, supply ``--clock clock.json``; spatial outputs may supply
``--space space.json``. Clock metadata names a timeline and contains rational
rate/offset pairs, integer origin and half-open frame extent. The mapping is
``t = offset + (frame - origin) / rate``. Sample and picture rates may differ.
For example, this clock describes a one-second score at 48 kHz::

   {"timeline":"rain-score-v1","rate":[48000,1],"origin":0,"frames":48000,"offset":[0,1]}

This coordinate declaration preserves metre/Z-up positions::

   {"units":"metres","coordinates":"right-handed-z-up","to_canonical":[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1]}

Parents cover output duration by default; ``--coverage-policy overlap`` allows
reported partial overlap. Coordinate mappings are finite invertible row-major
affine matrices mapping column vectors to metres, right-handed Z-up.

Verify another producer's descriptor before consuming the displayed digest::

   submediant projects handoff verify --handoff /path/scene-handoff.json --producer-root /path/scene-project
   submediant projects handoff consume local-music/productions/rain-study --handoff /path/scene-handoff.json --producer-root /path/scene-project --expect-digest DIGEST

Use ``--producer-build-root`` when selected outputs explicitly live under that
producer's build root. Consuming copies selected output bytes and pins the
original descriptor. Ancestors remain metadata-only provenance. The receipt
validates without the other checkout; it never automatically adopts newer
exports. No command executes another project's scripts.

``handoff adapt-waxworks --help`` describes the explicit adapter for accepted
Riverbed camera, layout and contact exports. Adapter labels distinguish these
records from native Waxworks support for ``production.handoff/1``. The tracked
Riverbed declaration demonstrates the full score → scene → mix history, including
the original source hashes and a generated-master reference. Missing generated
masters are reported; changed available bytes fail.

.. _production-project-cards:

Prepare cards and reviewed snapshots
------------------------------------

The project owns card title, notes, experiments, labelled media and permalink.
Legacy presentation specifications may own clip timings. Prepare a draft::

   submediant projects card local-music/productions/rain-study --output build/rain-card

Incomplete private previews are labelled. ``--strict`` and ``--for-public``
require notes, experiments, short PCM16 audio examples and image media. Preparation
verifies declared media and copies them into the new output directory; it does
not render them. ``--assets-root`` selects explicitly prepared producer media
with a verification manifest. External manifests must match the project ID,
edition and permalink and bind ``sourceProjectSha256`` to the descriptor SHA-256.
The explicit legacy adapter instead checks presentation and source-artifact hashes
against its producer's ``inputs`` mapping. A file-hash list alone is insufficient.
Output includes standalone HTML, an embeddable
fragment, reStructuredText and a manifest. Website publication stays separate.

Select distributable files and review the full card, dependencies, receipt
closure and retained ancestor metadata. Mark publication and relocation reviewed
in the descriptor, then request a plan::

   submediant projects validate local-music/productions/rain-study --for-public
   submediant projects plan local-music/productions/rain-study --to public
   submediant projects transfer local-music/productions/rain-study --to public --expect-digest DIGEST

Replace ``DIGEST`` with the exact plan digest after reviewing its files, exclusions,
metadata and blockers. A snapshot retains the private original. Reverse transfer
with ``--to private`` retains the public release. Source snapshot readiness is
separate from card readiness. No command commits, changes ignore rules or
unpublishes a release.

Interrupted transfers leave an owned pending marker and evidence under
``build/project-transfers``. Inspect these before explicit
``projects recover PROJECT --discard``. Recovery removes only unchanged incomplete
owned files; unrelated work is preserved. Completed valid snapshots are retained.
Transfer staging and destination must share a filesystem; unsupported plans
are blocked before copying. A stale writer lock requires manual inspection,
not automatic removal.
