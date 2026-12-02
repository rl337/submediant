# Static plate implementation review

Date: 2026-11-30. Baseline commit: `0068dc66c356ccad7df7e1c055a1adfa5712d83e`.
Review target: current uncommitted static-plate files rather than only baseline code.

## Consultation and independent input manifest

The recording architecture advisor reviewed the proposed timing/tool/publication
boundaries before implementation. It recommended exact interval coverage, explicit
intro policy, complete decoded PCM verification, deliberate final-frame handling,
actual room/audio ancestry, injected rasterization, bounded image caches and owned
same-filesystem publication. These recommendations were adopted.

A separate fresh reviewer received no author conversation or prior findings. Its
manifest named `static-presentation-plates.md`, RPF-07, `static_plate_model.py`,
`static_plate_artwork.py`, `static_plate_tools.py`, `static_plate_export.py`, the
RoomScene decoder extraction, static plate tests and the proof script. The review
expanded explicitly to `static_plate_pcm.py` when the portable decoder was added.
It read the current workspace and fresh-context-review skill in a read-only context;
no edits or delegation were permitted. Tests/docs were completed by the primary
agent while findings were resolved.

## Findings and resolutions

- P2, nonconsuming encoder: blocking stdin writes could bypass the later wait timeout.
  Accepted: a bounded writer thread, cancellation event and kill/wait cleanup cover
  frame delivery as well as process termination; a nonconsuming child regression
  verifies timeout and complete staging cleanup.
- P2, PCM24 portability: Python 3.10/3.11's wave reader cannot open FFmpeg's PCM-
  extensible WAV. Accepted: a bounded explicit packed-integer RIFF reader validates
  classic/extensible PCM, GUID, precision, channel masks, chunks and extents without
  depending on that host reader. Actual PCM24 mastering output verifies successfully.
- P2, terminal odd mono24: older stdlib writers omit a final data padding byte.
  Accepted: narrowly allow terminal unpadded data only; handcrafted odd classic and
  extensible cases run with stdlib wave reading trapped.
- P2, resource accounting: intro duration was not reflected in initial disk estimates,
  and actual assets were not capped. Accepted: calculate scheduled soundtrack and
  verification copies, include decoded boundary images in preflight and check actual
  aggregate asset bytes. A long intro with low free disk fails before drawing.
- P2, Pillow memory: five temporary 4K image buffers exceeded the original estimate.
  Accepted: remove redundant RGB conversions, conservatively budget 24 bytes/pixel
  plus 16 MiB for Python work and expose a 256 MiB owning service default. A 128 MiB
  configured limit rejects 4K before artwork. External rasterizer scope is explicit.

The reviewer confirmed all findings resolved and found no further concrete issue.
No findings were rejected or silently deferred as complete.

## Execution qualification

The focused tests exercise exact/partial clocks and explicit intro placement,
repeated holds, validation failures, native geometry lineage, actual PCM16/24
encoding/decoding, portable RIFF, resource limits and failure/timeout cleanup.
The fresh-process proof traps session creation, instrument execution, recapture,
mastering and room compilation, checks unchanged parents, and produces real paused
routing, room and listening plates. Cut frames are decoded and compared with their
expected source images. A separate PCM24 silent-intro proof uses the actual master.

Rasterizer qualification is Node/Sharp with recorded version and installed Menlo;
the default configurable resvg boundary is not independently qualified here. Image
matching uses a bounded prototype RGB RMS/nearest-source check, not a broad release
perceptual-quality claim. Every export explicitly records partial static-flat scope
and `releaseVideoQualified=false`; no eight-mode or spherical claim is made.

Full-suite, documentation, proof and native-image results are recorded with final
delivery. Generated recordings/plates/videos remain under ignored build directories.

Final validation: **1051 tests run, 4 skipped**, full suite passing; all nine
focused static-plate tests passed, and documentation checks passed. The 1080p
during-audio proof produced 185 frames from three unique images; the PCM24
silent-intro proof produced 179 frames. Every decoded audio sample and scheduled
cut check passed, and parents remained unchanged. Native room/routing/decoded
frames were inspected. The MP4 chapter starts were independently confirmed at
0, 5 and 10 seconds. The separate reusable example setup reproduced the same
source WAV hash. These are actual local proofs, not inferred from metadata alone.


## Trailing-context revision

The user selected context plates after the full performance. Architectural advice
and a narrow independent review approved a picture-only outro: the original audio
ends naturally, and video continues without PCM padding. The explicit mode/duration
requires a hold boundary at the rounded-up audio end; rounding and authored outro
frames are separate metadata. No concrete issue was found; the reviewer requested
that all three timeline modes and the new default be documented, which is resolved.
Ten focused tests passed, including exact/fractional outro boundaries and actual
PCM16/24 muxed exports with no extra soundtrack samples. The refreshed 1080p proof
has 305 decoded frames, starts context at frame 185, preserves the original audio
and verifies every cut. The previous full suite result above predates this narrow
revision; focused tests and documentation checks validate the revision.
