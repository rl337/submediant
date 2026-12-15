# Ukulele recording calibration

Run the native effective ukulele against a pinned, licensed recording set without
changing the authored default. The study calls the native string bank and body
convolution; its recording correction is used only for analysis.

```
python3 scripts/instrument_study.py ukulele-fit fetch
python3 scripts/instrument_study.py ukulele-fit register --score-project /path/to/score-directory --baseline-wav /path/to/baseline.wav
python3 scripts/instrument_study.py ukulele-fit fit
python3 scripts/instrument_study.py ukulele-fit evaluate
python3 scripts/instrument_study.py ukulele-fit audition
python3 scripts/instrument_study.py ukulele-fit report
```

`--score-project` is a directory containing inline `song.json`, `binding.json`
and `warm.equipment.json`, not a codified production-project descriptor. Registration
requires it and a nonempty mono PCM16 24 kHz baseline WAV, and freezes their bytes
before publishing the protocol. Recording their pairing does not prove that the
WAV was rendered from the score. Choose a fresh registration output; existing
studies remain immutable. Audition and report use the frozen closure by default.
An explicit `--score-project` override must match its raw-file hashes. Historical
registrations that froze only a score require an explicit directory whose song
matches the original raw-file pin; auxiliary inputs remain explicitly supplied.
The complete Lanterns authoring program is in its local production source edition.

An interrupted publication retains a `.registration-pending.json` ownership record
and its staged evidence. Inspect it before `ukulele-fit recover`. Recovery removes
only unchanged inventory-listed incomplete output, preserves unrelated files and
keeps a successfully published protocol. Registration is complete only when its
protocol is present; publication is not a multi-file transaction. Failed staging
evidence remains beside the output for inspection and later audited cleanup.

The commands reuse the project interpreter. SoundFile is an offline dependency,
installed in ignored `build/research-deps` in this checkout. Source files live in
ignored `.env/data/ukulele-freepats-v1`; reports and audio live in
`build/ukulele-fit-v1`. Registration and held-out access are intentionally one-time
operations. Do not delete their markers to retune against the test set.

## Evidence and limitations

The [FreePats ukulele repository](https://github.com/freepats/ukulele1) publishes
CC0 recordings by Mateusz Dąbrowski. This experiment pins commit
`86d345f6f7b79a106ace98eca0da19b087786dba` and archive SHA256
`263f6c0ba12364eda85489ea38460ba744f642d3e63a7682c27a0cd9ab532329`.
Its documentation describes a Flight Fireball tenor but later says soprano; that
contradiction remains unresolved. Physical dimensions, strings/frets used and the
instrument/microphone/room decomposition are unknown.

The source applies a sixth-order 190 Hz high-pass, matches levels over 300 ms,
and fades the final 150 ms. Filter phase is undocumented. The primary analysis
approximates a causal high-pass on synthesized audio; a frozen zero-phase
sensitivity comparison uses the same magnitude response. Neither filter is baked
into the playable instrument. Comparison stops at 900 ms and requires at least
1050 ms after onset, assuming the published fade ends at the file ending.
Natural loudness, longer tails, articulations and multi-instrument generalization
are not validated by this corpus.

Training MIDI notes are 60,64,67,71,75,79; validation 62,69,77; held-out test
66,73,81. C6 lies outside the native fret range. Percussive samples are excluded.
All three test slots are reported even if quality gates fail. A fixed independent
autocorrelation gate checks pitch; a prior-conditioned FFT fundamental anchors
the relative bands and synthesized comparison. Auditions retain ordinary tuning.

Five temporal windows each contain eleven absolute-band and eleven relative-band
shares; the latter cover 0.5–12 times the fundamental with excluded energy reported.
Seven early/late energy shares provide attack/decay evidence. The 85.3 ms spectral
window smears the shortest intervals; temporal energy is measured directly.
The objective is amplitude independent and does not fit output force scale.

Stage A adjusts pluck position, spatial smoothing and damping. Stage B also adjusts
an ordered, bounded four-mode body response with a fixed total weight budget.
Each has two deterministic starts and a bounded count of actual residual renders.
Selection requires convergence, at least 5% mean validation improvement and no
validation-note loss above 1.25 times baseline. Otherwise the prior is retained.
Test evaluation follows frozen selection and cannot change it.

## Artifacts

`protocol.json` binds source hashes, baseline snapshots, gates, bounds and the
selection rule. `development.json` retains every fit attempt, convergence and
bound contacts. `selection.json` freezes the choice and code hashes.
`test-results.json` contains every frozen candidate under both phase assumptions.
`fitted-profile.json` is an opt-in effective profile with unknown dimensions.
It is injected into an ordinary native equipment definition for audition; the
packaged default and existing serialized instruments are unchanged.

The report command verifies the source and freeze hashes, exports every converged
candidate as `<candidate>.profile.json`, reloads those bytes, then renders through
the ordinary typed `EquipmentStudio` API. These experimental profiles are not a
new serialized CLI model version. Corrected qualifications receive new identities;
`report.json` maps them back to the original frozen candidates and verifies that
all audio parameters remain unchanged. Original selection records are preserved.

`baseline/lanterns.wav` and `lanterns-fitted.wav` use the same original score,
expression and master gain. `reference-baseline-fitted.wav` cycles those three
sounds for each validation note (D4, A4, F5), with the synthesized observation
filter and explicitly matched first-300-ms RMS. That excerpt compares timbre,
not natural instrument loudness.

## First experiment outcome

The validation-selected `body-1` candidate improved mean validation loss by 39.7%
but increased reserved-note loss by 23.4%. Under the alternate phase assumption
the increase was 24.1%. Its validation improvement therefore did not transfer to
the reserved pitches. This is consistent with overfitting, but three notes cannot
identify its cause. No fitted profile replaces the authored default.

The frozen `source-1` alternative reduced mean validation loss by 26.6% and
reserved-note loss by 12.1% (11.9% with alternate phase). It remains an exploratory
listening comparison, not a replacement winner selected using test results.
Its effective fundamental T60 rose from 1.8 to 2.04 seconds and damping slope fell
from .025 to .004, retaining upper harmonics longer. Those are model coefficients,
not measurements of a particular string.

Per-note objective losses (baseline → source-only → selected body):

- F#4: .032059 → .034563 → .029071.
- C#5: .016091 → .009983 → .018448.
- A5: .014613 → .010617 → .029914; the selected body more than doubled error.

Both source starts converged to similar results. The first body start exhausted
its 70-evaluation limit and was excluded; the second converged but failed the
reserved-pitch check. Actual residual calls were 50,35,730,307, totaling 6,732
training renders including numerical-Jacobian work. Full bounds and convergence
records remain in `selection.json`. The fitted body also substantially attenuates
the musical output at common gain; loudness was not optimized from this normalized
corpus.

Listen to `lanterns-source-1.wav` and `lanterns-baseline.wav` for the simpler
comparison, or `lanterns-body-1.wav` for the selected-body experiment. The baseline
SHA256 remains `ad3933dd39dc5d925dba2cca9ff07ef027cafabc71025118a650fd2d51956037`.
Further model selection needs a new declared experiment; these twelve recordings
must now be treated as previously examined, not fresh holdout data.
See [reference expansion](ukulele-reference-expansion.md) for the larger,
string/fret-labeled corpus inventory and acquisition status.

Acceptance: `test_ukulele_calibration.py` checks native-prefix equivalence,
string-assignment invariance, amplitude independence, energy coverage, observation
isolation and bounded reference decoding. Run the full project checks after edits.
See [UKU-06](../requirements/ukulele-equipment.md).

## Production ownership

The Lanterns by the Shore arrangement, score, equipment definitions and authoring
program live in the local-music repository, in
`productions/lanterns-by-the-shore/editions/audio-integration-v1/`. Install that
source edition and use `python -m lanterns_production.study <action>` for its
prepare/check/video workflow; the former `ukulele-native` alias is retired.
Reusable native ukulele synthesis and recording calibration remain in Submediant.
Supply calibration inputs explicitly using the registration command above.
Historical registrations and render manifests retain their original identities.
Keep generated audio and delivery bundles under the ignored `build/` directory.
