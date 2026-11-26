# Ukulele reference expansion

The next study separates fixed-model transfer, new fitting, and recorded-strum
reconstruction. Existing FreePats results and the native default remain unchanged.
The new acquisition commands do not decode audio or start fitting.

```
python3 scripts/instrument_study.py ukulele-sources catalog
python3 scripts/instrument_study.py ukulele-sources metadata
python3 scripts/instrument_study.py ukulele-sources mahalo
python3 scripts/instrument_study.py ukulele-sources reserve
python3 scripts/instrument_study.py ukulele-sources import --archive /absolute/path/to/original-pack.zip
```

Originals and cached source pages live in ignored
`.env/data/ukulele-reference-expansion`. Hashed inventories and group reservations
live in `build/ukulele-reference-expansion`. The driver reuses the project Python
environment; no inline programs, credential scraping or automatic installations
are needed. Freesound originals require a signed-in download; its public preview
MP3s are not substituted for original WAV data.

## Sources and acquisition

[Sadiquecat's pack 40584](https://freesound.org/people/Sadiquecat/packs/40584/)
lists 336 files. Individual metadata records identify notes by string/fret and
describe old stock strings or new Martin M600 strings. NT5 files contain separate
microphone observations in their two channels; Zoom H5 XY files are another view.
Capture timing relationships are not assumed solely from similar filenames.
The metadata command preserves complete titles, descriptions, per-file license
links and original-download URLs, with hashes of the downloaded source pages.
No unsupported fret is promoted into the native 0–12 range.

The import command accepts an original ZIP obtained by the user, checks bounded
archive metadata, known sound IDs, duplicate/traversal/symlink cases, published
filenames and individually verified CC0 labels before writing pinned original
bytes. Partial imports explicitly list missing sound IDs. Local hashes establish
the bytes used; they are not claimed to be publisher-provided checksums.
Decompression is chunk-bounded and CRC-checked before staged files are named.
An exclusive staging directory prevents concurrent/repeated imports from
overwriting data. The admitted manifest is published atomically without overwrite;
interrupted staging is marked failed and requires explicit inspection before retry.

The separate [Mahalo Hano repository](https://github.com/NeoSoundFonts/SimonePiervergili-Ukulele)
is pinned at `6899c29945a4ef4cb01da2ab56597c58ac8f4ca2`, archive SHA256
`0043466aef52321d95116e46f865fd1f7383a2abd70647e9339a3e1ab0ed25af`.
Nine mapped pitches and the CC0 license are archived. Its phone/living-room
capture, unknown dimensions and unknown string assignments limit interpretation.
It stays undecoded for a later descriptive instrument-transfer check.

## Reserved roles and next experiment

Before waveform access, conservatively group every microphone, take and future
segment of the same string-set/string/fret together. New-string frets 0,4,8,12
form a fixed-candidate transfer audit and become development data afterward.
New-string frets 3,7,11 remain reserved; other supported new-string frets are
development groups. Old-string recordings remain a separate condition check,
not evidence that string age alone caused a difference.
These are held-out **fret groups**, not necessarily unseen pitches: a pitch can
occur on another string. Any subsequently established common source-performance
identifier must override narrower groups before decoding or fitting.

`reservations-v2.json` is the current metadata reservation. It gives the designated
open-C6 pair its own conservative calibration group and verifies that no group
spans roles. The original reservation is retained with an explicit supersession
hash; the amendment changed no roles and preceded all audio access.

Use the NT5 left channel as the primary observation, retaining the right/XY
views for separately reported microphone sensitivity. Do not stereo-average the
NT5 pair or fit an arbitrary recording filter. The source says finger/nail;
these labels do not establish a controlled pure-finger technique. Known pick
passages and separator tones require separate treatment.

First compare the three already-frozen models: authored baseline, FreePats
source-only alternative and FreePats body candidate. Do not refit them for this
initial audit. Before decoding, bind original hashes, bounded header inventory,
fixed segmentation/quality gates, analysis windows, objective, implementation
identities and actual render budgets into a complete protocol. Reservations alone
are not that protocol. Keep failed slots and reasons visible.

The designated open-C6 recordings 726819/726820 are strum reconstruction calibration
material. Their open-string pitches are G4/C4/E4/A4. A supplied event schedule
tests synthesis conditional on performance; it does not predict a player's timing.
Keep other complete strum recordings reserved, and do not infer test velocities
or flexible alignment from their mixtures while claiming independent prediction.

Only after the fixed-model audit should a new grouped fitting study choose model
complexity. Do not add per-string or body parameters merely because more files
exist. Reserve Mahalo and complete performance groups until choices are frozen.
The previously examined FreePats data is development evidence from now on.

## Access checkpoint

The public catalogue and Mahalo originals can be acquired without authentication.
The completed catalogue verified CC0 links on all 336 entries: 258 single-note,
64 chord/strum and 14 other files. Supported single-note files total 188, grouped
into 104 string-set/string/fret groups. These counts are metadata-based.
Freesound provides original-download links labeled "Login to download". Browser
access was unavailable in this session, so the user was asked for the downloaded
original ZIP path. The user supplied that archive; all 336 originals were imported
with no missing IDs. Archive SHA256:
`61ceb5e3aa0682ff8ca49d729c688da33f484577a04cb9c6023fa8b4e657ceb5`.
The archive and extracted recordings stay in ignored `.env/data` storage.

## Initial transfer audit and performance audition

The frozen `build/ukulele-reference-expansion/transfer-v1/protocol.json` was
registered before decoding. All 16 new-string NT5 notes (four strings, frets
0,4,8,12) passed the fixed pitch, onset, clipping and isolation checks in both
microphone views. The isolation gate is conservative and cannot rule out every
soft reattack. No 190 Hz correction, EQ or stereo averaging was applied.

Mean objective errors, left primary / right sensitivity:

- Authored baseline: 0.02423091 / 0.02658035.
- Frozen source-only candidate: 0.02258269 / 0.02499872 (6.8% / 6.0% lower).
- Frozen body candidate: 0.02486047 / 0.02788565 (2.6% / 4.9% higher).

This is modest descriptive transfer evidence for the source-only candidate,
not a new selection or evidence of uniquely recovered physical dimensions.
The right view shares the left onset and fundamental; it is not an independent
instrument. No parameters were fitted and the authored default is unchanged.

The designated C6 recording 726819 begins with a slow four-string sweep.
`ukulele-strum inspect` records its spectral inspection, and `ukulele-strum render`
auditions all three frozen candidates using the same approximate G/C/E/A entries
at 0, 0.29, 0.82 and 1.19 seconds, with equal assumed velocities. The plan is saved
before rendering. Four-second fixed-gain clips and separately labeled clips
matched to RMS 0.035 over the first two seconds are retained. This is in-sample
performance reconstruction, not independent prediction of timing or dynamics.
Spectral leakage and window smearing limit onset precision; no quantitative
performance score is claimed. Reserved fret groups, old-string recordings,
other strums and Mahalo remain undecoded.
The spread chord is slower than a typical strum. An additional broadband peak
near 0.925 seconds remains unexplained and unmodelled. These are cropped listening
excerpts, not full-tail renders; RMS matching controls level, not excitation force.

Commands: `ukulele-transfer headers`, `ukulele-transfer register`, and
`ukulele-transfer evaluate` through `scripts/instrument_study.py`. Registration
and evaluation preserve their frozen protocol and opening markers; do not
overwrite them to rerun a modified experiment.

Acceptance: `test_ukulele_reference_sources.py`, the source command outputs and
the root `instrument_study.py check` entrypoint. See
[recording calibration](ukulele-recording-calibration.md) and
[UKU-06](../requirements/ukulele-equipment.md).
