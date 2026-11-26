# Short recorded phrases for bowed-model comparison

Use `urmp-phrases` to compare a real isolated performance with the frozen parent
and fitted candidates from the bow-position study. This is a report-only external
performance pilot, not another fitting corpus or an instrument promotion.

## Sources and selection

The user supplied `/Users/richard/Dataset.tar`. Acquisition copies only 16 named
regular members (21,397,507 bytes): three isolated recordings, their note and F0
annotations, MIDI/PDF scores, and the dataset documentation. The archive remains
in place. Selected member hashes and a streaming SHA-256 of the local tar are
recorded; videos, mixtures, and unrelated recordings are not extracted.

Sources: [URMP project](https://labsites.rochester.edu/air/projects/URMP.html),
[Dryad deposit](https://doi.org/10.5061/dryad.ng3r749), and the
[official repository metadata](https://zenodo.org/api/records/5034983).
Attribution: Bochen Li, Xinzhao Liu, Karthik Dinesh, Zhiyao Duan and Gaurav Sharma,
URMP (2019). The pinned repository metadata identifies this release as CC0-1.0.
The local tar has the expected URMP contents, but its bytes cannot be checked
against the published **gzip** MD5; independent archive authenticity is not claimed.
The original metadata JSON, title, record identifier, file listing and hashes are
retained with the benchmark.

Selections are frozen before candidate listening, using only note annotations:
start 150 ms before the first note, then end at the largest annotated rest within
a 15–25 second excerpt; ties favor a duration nearest 20 seconds, then the earlier
boundary. The end includes up to 150 ms of decay, limited to half the rest before
the next onset. These are deterministic rest-bounded excerpts, not a claim of
human-verified musical phrase segmentation.

- Violin: track 2 of `08_Spring_fl_vn`, source 1.597–23.677 s, 22.080 s, 70 notes.
- Viola: track 3 of `13_Hark_vn_vn_va`, source 2.706–19.766 s, 17.060 s, 29 notes.
- Cello: track 2 of `01_Jupiter_vn_vc`, source 5.736–22.841 s, 17.105 s, 15 notes.

## Shared performance reconstruction

Reference WAVs are mono 48 kHz PCM24 and are resampled to 24 kHz with the same
polyphase filter. The recorded timeline is not shifted to improve model scores.
Onsets and offsets are rounded to the nearest 24 kHz frame. Both candidates use
identical annotation mean-frequency offsets as constant cents bends from onset;
frame-level F0 trajectories are retained as source material but are not followed.
A repeated-note test verifies that no unintended pitch glide is introduced.

The engine cannot schedule overlapping events on the same physical string. Up to
49 frames at 24 kHz (about 2.04 ms) of annotation overlap are repaired by shortening
the earlier event. This is a **compatibility adjustment**, not a proven annotation
rounding error. Original annotations, original end frames and repair counts remain
available. Larger overlaps reject the run. The violin excerpt contains four such
adjustments; viola and cello contain none. Diagnostics exclude both affected notes.

Played string is inferred as the highest playable open string, with its stopped
interval logged per note. All candidates use non-expressive détaché arco,
velocity 0.7 and pressure 0.6, without added vibrato or invented slur groups.
Actual fingering, bow direction, bow changes, position, force, speed and dynamics
remain unknown. A difference from the recording may reflect these assumptions,
room/microphone coloration or specimen differences rather than synthesis alone.

The complete prefix is rendered from time zero through the selected events plus
four seconds, then cropped at the fixed comparison boundaries. Subsequent note
onsets are excluded. Full-prefix float WAVs preserve the separately rendered tail;
the listening excerpt intentionally crops within the reference rest. Independent
137-frame compiled-studio replay must match the component waveform exactly.

## Listening and diagnostics

Each instrument folder contains:

- `comparison.wav`: reference, parent, fitted, with one-second silent gaps.
- `reference.wav`, `parent.wav`, `fitted.wav`: individual listening clips.
- `*-raw.wav`: float clips before listening gains or edge fades.
- `parent-full-prefix.wav`, `fitted-full-prefix.wav`: untrimmed model prefixes/tails.
- `*-diagnostics.json` and `report.json`: per-note analysis and reconstruction checks.

The same annotation-derived activity mask determines one RMS gain per model
relative to the reference. A common headroom gain keeps every clip below 0.9,
and identical 10 ms fades are applied at the listening edges. Gains are reported.
This controls overall level for audition; it is not perceptual loudness matching
and does not reconstruct the performer's dynamics. Raw audio drives diagnostics.

Independent central-window pitch checks on up to 12 longer notes provide a coarse
annotation/audio sanity check. They cannot establish exact onset alignment,
especially for repeated pitches. Each check retains its source time and estimate.
Per-note diagnostics require at least 60 ms of shared support; duration and
approximate cycle count are reported, since low cello notes may contain few cycles.
Windows can include preceding release or room sound. Short/unresolved attack and
decay measurements remain explicitly unavailable. No whole-phrase single-F0
metric or aggregate instrument winner is reported.

## Commands

```sh
python3 scripts/instrument_study.py urmp-phrases acquire /Users/richard/Dataset.tar build/urmp-bowed-source-v1
python3 scripts/instrument_study.py urmp-phrases inspect build/urmp-bowed-source-v1
python3 scripts/instrument_study.py urmp-phrases register build/urmp-bowed-source-v1 build/bowed-position-v1 build/urmp-bowed-phrases-v3
python3 scripts/instrument_study.py urmp-phrases render build/urmp-bowed-phrases-v3
python3 scripts/instrument_study.py urmp-phrases audit build/urmp-bowed-phrases-v3
```

Registration additionally expects the pinned `zenodo-record.json` in the source
folder. Use fresh output directories. Source snapshots, candidate payloads, source
selection, acquisition evidence and completion hashes are retained. Versions v1
and v2 are incomplete integration attempts preserved with failure records; v3 uses
the tested compiled-studio replay path. Their excerpt selections are identical.

The focused tests cover annotation units and invalid data, bounded/logged overlap
adjustments, unsupported notes, deterministic excerpt selection, extraction safety,
constant per-note pitch from onset, and component/studio block and crop parity.

## Completed pilot

The v3 artifact audit passed for all three tracks and both frozen model arms.
All six full renders match independent 137-frame compiled-studio replay exactly;
both models have identical resolved performance identities per track. Full-prefix
final 10 ms peaks are below `3e-60`, and every listening clip is unclipped. No
additional common headroom attenuation was needed. Model-to-reference active-RMS
gains are approximately 0.3024 (violin), 0.6184 (viola), and 0.5368 (cello); exact
per-arm values are in each report.

Pitch sanity checks agree within a semitone for 12/12 violin, 11/12 viola and
12/12 cello windows. Viola note index 25, centered at source 17.482 s, yields an
independent estimate of 364.764 Hz versus the annotated 182.102 Hz. This is an
unresolved octave ambiguity, not an automatic annotation correction. The source
annotation remains unchanged and the discrepancy remains in the report.

The raw diagnostic coverage is 62 violin, 29 viola and 15 cello note windows per
model. Eight violin windows are excluded because they participate in the four
logged overlap adjustments. This coverage is not a claim that every individual
attack/decay/partial estimate resolves reliably; those statuses remain per-field.
