# V2b–d implementation review

Date: 2026-11-30. Scope: durable observation fragments, bounded independent readers,
qualified numerical analysis/cache, normal recording/mastering adapters and retained
V1 equipment views. The primary agent owns implementation and validation.

## Architectural consultation

The recording architecture advisor reviewed the proposed design before implementation.
Its recommendations were adopted: additive schema, explicit closed codecs, actual
stage/parent identities, private verified copies before mapping, typed descriptive
render adapter, synchronous copies of borrowed master observations and real
fresh-process proof. The existing mastering callbacks and spooled declared signals
were sufficient; no DSP algorithm or legacy runtime guard was replaced.

## Independent implementation reviews

A storage reviewer examined the codec, snapshots, bundle model/service and shared
publication helper. Findings fixed and confirmed by re-review:

- Imported stage must exactly match selected target acquisitions, preventing an
  incomplete sealed stage from masquerading as complete.
- Copy bounded verified bytes privately before decoding/mapping, closing the gap
  between original header/hash validation and reopening an externally changed file.
- Validate graph-level routes, master outputs, configuration and external endpoints.
- Stage imports using unique ordinal files; distinct safe paths sharing a basename
  must not overwrite an already published hardlink. Import copy is size bounded.

The reviewer reran a valid same-basename import reproduction and confirmed successful
verified reopening with all payload hashes preserved. No remaining storage findings.

A separate implementation reviewer examined numerical analysis, acquisition,
provenance, caches and retained views. Findings fixed and confirmed by re-review:

- Skip unselected stages rather than attempting to publish an empty editorial stage
  under scratch-only retention.
- Bind source revision to actual performance/binding/resolved notes and interpretation;
  unchanged equipment and shapes must not admit another performed pitch's fragment.
  Stage revisions also bind actual owning factory implementation identities.
- Reject level statistics whose power contradicts the retained extrema, including
  singleton inconsistency; reject nonzero singleton centered correlation statistics.
- Allow explicit completed-stage view provenance while the selected final master
  remains pending, without claiming delivered final completion.

No outstanding findings remained in either review. Reviews were read-only.

## Validation boundary

Focused tests exercise schema/lineage/path/integrity/lifetime/failure behavior and
numerical definitions, plus actual booth recording, mastering and alternate recipe
reuse. The fresh-process proof executes the actual booth once and master once,
then analyzes and renders twice with session/audio execution trapped. Its second
process proves persistent cache hits with FFT trapped. It rejects scratch-only
promotion, preserves original hashes and reports video qualification as false.

Run commands and scope are in the [implementation guide](observation-bundles-v2.md).
This review does not qualify broader acquisition adapters, arbitrary cross-runtime
migration or V3's final all-mode release video. Full-suite and documentation-check
results are reported with delivery rather than inferred from review alone.


Validation on the implementation: full regression suite **1035 tests run, 4 skipped**
passed; the actual FFmpeg-backed master fixture ran successfully. Documentation
build/check passed. The final implementation-identity strengthening was additionally
checked with the focused acquisition suite and refreshed fresh-process proof.
Generated proof manifests and SVGs are disposable build outputs, not committed
recordings. Visual inspection confirmed readable numeric, meter, polar and expanded
internal graph examples at intentional unscaled component footprints.
