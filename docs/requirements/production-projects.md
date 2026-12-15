# Production projects and inter-project handoffs

## Ownership

A production project is the maintained source and presentation of a creative
work. It is separate from the existing capture/mix `production.json` package,
from runtime song/album models and from generated renders. Project management
owns metadata, validation, card preparation and reviewed filesystem snapshots.
Git operations, execution of producers and website deployment remain manual.

## PJP-01: Identity, layout and visibility

The source descriptor is `production-project.json`, schema
`submediant.production-project/1`. It MUST retain a stable ID, display title,
kind, edition, author, software/artwork licensing, status, declared source paths,
owned file inventory, card specification and explicit publication selection.
Collections MUST be immutable typed values after decoding; unknown fields and
unsafe paths MUST fail. Header vocabulary SHOULD align with Waxworks projects,
without replacing either application's domain formats.

New private projects default to `local-music/productions/<id>/`; public snapshots
to `examples/productions/<id>/`. Source/assets/notes/scores/editions are the
standard directory roles. Existing projects MAY map legacy paths in place.
No command may bulk-migrate existing projects. Directory visibility MUST remain
separate from creative status and publication review. Build outputs stay under
`build/`. Git metadata and credentials are never project files.

## PJP-02: Immutable artifact editions

The logical artifact key MUST be (producer application, project ID, edition ID,
artifact ID). This key binds exactly one SHA-256 and immutable role, format,
parents, clock and space metadata. Conflicting records MUST fail, even when
their hashes differ. Relative paths locate bytes; paths are not identity. Production
history forms a DAG of artifact editions, not projects: Submediant score →
Waxworks scene/camera → Submediant spatial mix is a valid ownership round trip.
No validator may reject that sequence merely for revisiting a project owner.

## PJP-03: Portable handoff receipts

The neutral `production.handoff/1` descriptor MUST carry artifact identities,
content hashes, relative locators, consumed-parent identities and the bounded
ancestor graph needed to verify references. Import MUST verify bytes before
recording a receipt and pin the handoff descriptor hash. It MUST NOT execute
foreign code, infer an edition from a directory name, or silently update inputs.
Machine-specific producer roots are explicit command arguments, not portable
metadata. Snapshot receipts MUST copy every selected root payload and remain usable
without a sibling checkout. Ancestor records are metadata-only provenance,
not claims that ancestor bytes were independently verified. Graphs are bounded
to 128 roots, 1024 nodes and depth 64; metadata reads are bounded to 8 MB.
An intact older edition is valid; newer available editions are not corruption.
Changed pinned bytes are integrity failures. Adapter-produced Waxworks records
MUST be labelled as adapters, not native Waxworks handoff support.

## PJP-04: Clock and coordinate mappings

Timed artifacts MUST name their common timeline, rational rate, frame origin,
half-open extent and signed rational time offset. Convert with
`t = offset + (frame - origin) / rate`; different sample rates are valid.
Declared transforms MUST map spatial data to metres, right-handed Z-up, and be
finite and invertible affine row-major 4×4 matrices multiplying column vectors
[x,y,z,1]. Directions use the linear component without translation. Rational
values MUST be canonicalized. Timed parents MUST cover the output extent by
default; explicit `overlap` policy permits partial coverage and reports it, but
disjoint intervals or different timeline IDs fail. Validation checks coverage and
explicit mappings, not equality of sample and picture rates. Declared timing
is a contract; byte validation alone is not a physical or audiovisual proof.

## PJP-05: Cards from project declarations

Card preparation MUST use the project's declared identity, structured notes,
experiments/outcomes, media references, credits and stable permalink. It MUST
prepare assets and a card under `build/` without executing project scripts.
Existing presentation specifications MAY be referenced through an explicit
adapter that owns clip timing; the project owns display identity and card text.
There MUST NOT be two independently editable sources of clip timing. Private
incomplete previews MUST be labelled; strict and public preparation MUST fail
until notes, experiments, audio and visualization are available and verified.
External prepared media MUST bind its manifest to the project identity, edition
and source descriptor, or an explicit legacy adapter with pinned source inputs.
Private preview and public preparation use the same card authoring data.
PCD-01–04 continue to govern accessibility, comparisons, QR and publication.

## PJP-06: Reviewed, non-destructive transfers

Transfers MUST first produce a deterministic plan listing selected files,
digests, exclusions, destination, dependencies and blockers. Applying a plan
requires its expected digest and revalidates it before writing. Public promotion
MUST use an explicit reviewed selection and distribution terms, reject private
required dependencies and preserve the private original. Reverse transfer creates
a private working copy; it MUST NOT delete or retract an existing public release.
The public descriptor MUST project the selected file inventory, role mappings,
owned artifacts and receipts. Selected receipts require their descriptor and
root payload closure. Review MUST cover all retained card text, dependencies
and ancestor metadata, including names and locators; selection is not automatic
redaction of prose. Source snapshot eligibility is distinct from card readiness.
No command executes Git, changes ignore rules or publishes documentation.

Copying MUST reject links, traversal, special files, nested Git/secrets, source
or destination aliases and existing destinations. Stage bounded owned files,
verify their hashes, recheck source identity, then publish an exclusive snapshot.
Transfers MUST reject different staging/destination filesystems during planning.
Reserve destinations exclusively and atomically link a complete descriptor last as the logical
commit point. Writer locks MUST serialize project transfers. An interrupted
stage MUST carry an ownership marker and plan digest; explicit recovery MUST
preserve completed valid snapshots and reject changed or unrelated files and
directories. Recovery MUST NOT remove an unowned destination. No promise of transactions against arbitrary editors
is made. True source removal and published-reference rewriting are out of scope.

## Acceptance

[Acceptance stories](stories/production-projects.md) link these requirements to
workflow validation.

A source-only Riverbed project is adopted in place; an authored small fixture
proves private→public and public→private copies. The same declaration generates
private and public card previews. A three-stage score→scene→spatial-audio fixture
proves cross-owner DAG validation, rational clocks, consumed receipt pinning,
corruption rejection and valid older editions. Missing inputs, private leaks,
collisions, source changes and interrupted copies MUST have explicit outcomes.
CI MUST need no private project or Waxworks checkout.

Workflow: [project documentation](../../.cursor/skills/project-docs/SKILL.md),
[studio development](../../.cursor/skills/studio-development/SKILL.md).
