# Playable violin, viola and cello trials

The opt-in `bowed_physics` family provides self-contained JSON model snapshots
for violin, viola and cello. Each has scratch and extended paths, and each family
keeps its own numeric coefficients. Existing installed instruments are unchanged.
The initial musical audition uses the user's latest Georgia flowing-conversation
score, including GOAT interpretation, slurs, portamento and authored curves.

## Mechanism and scope

Scratch arco weights use a prescribed periodic modal drive:
`sin(pi*n*bow_fraction) * sinc(n*contact_width) / n**rolloff * exp(-damping*n*n)`.
The 65-mode vector is L2-normalized. This controls spectral shape; it does not
conserve measured bow work, solve stick-slip friction, or identify bow force.
The existing continuous carrier retains phase, actual frequency and coefficient
handoffs. Its instantaneous Nyquist mask is unchanged. Numeric pressure, color,
vibrato, amplitude and contact contours still come from the common interpreter.

Each scratch family has independently authored resonance frequencies and T60s,
zero empirical spectral corrections, and an explicit pizzicato envelope. The
actual persistent passive-body graph receives the pitched signal through the
existing 1 kHz low-pass and mixes with a dry path. Body coloration is not baked
into harmonic weights. Contact-noise algorithms, attack/release scheduling and
control transfer laws are shared existing primitives; scratch does not mean every
algorithm was rewritten or experimentally identified. Scratch bite starts at
.018. Pizzicato uses a triangular-displacement harmonic prior and shares the
bow-fraction position parameter: an imposed modeling assumption, not independently
calibrated pluck geometry. The first fit only calibrates arco.

Extended models freeze the complete accepted family profile, preserving its
empirical coefficients. Exact original graph-output parity is tested before
fitting color, body gain and bite. Scratch fits six parameters, extended fits
three; equal proposal caps do not establish equal representational capacity.
All models remain unparented experiments, not replacements for installed objects.

## Registered calibration

Use `python3 scripts/instrument_study.py bowed-physics register OUTPUT`, then
`python3 scripts/instrument_study.py bowed-physics fit OUTPUT`. Registration seals
complete priors, parameters, bounded search, source metadata, permission evidence
and code before reading audio. The bounded HTTPS downloader preserves certificate
verification; AIFF is decoded directly with soundfile and resampled with SciPy.
There is no shell conversion program or inline Python dependency.

The first corpus is the prior research's pinned eighteen Iowa 2012 takes:
three families × D4/G4/A4 × arco/pizzicato, ff on the D string. D4/G4 arco train;
A4 arco evaluates. All pizzicato takes are report-only. These recordings have
historical empirical-model exposure: the split is retrospective, not fresh.
The official [Iowa permission statement](https://theremin.music.uiowa.edu/MIS.html)
allows project use without restrictions; a saved page records this rather than
inventing an SPDX license. TinySOL was not used. Specimen dimensions, strings,
materials and measured bow forces remain unknown.

Audio observations are one second from a registered 5%-of-early-peak onset,
without normalization. Independent pitch qualification is fixed at 50 cents.
The shared objective uses eleven absolute bands, eleven note-relative bands and
temporal energy shares; brightness/decay diagnostics are report-only. Both prior
and fitted snapshots are retained. All six fits freeze before evaluation opens.
No evaluation scores select a replacement or cause refitting.

The first run, `build/bowed-physics-v1`, stopped during report construction when
violin pizzicato A4 failed pitch qualification. Its models were already frozen.
`bowed-physics score-frozen SOURCE NEW_OUTPUT` records qualified and unavailable
rows using those exact snapshots without changing the pitch gate or fitting.
`build/bowed-physics-v1-report` contains all nine qualified arco references and
eight of nine qualified pizzicato references. The failed source remains visible;
this is not a complete successful pizzicato validation. Previously opened
references remain exposed. Source/body parameters are not uniquely identifiable
from these sparse observations.

On the retrospective A4 arco comparison, scratch-fit error is approximately
1.1% lower than extended-fit for violin, 45.6% higher for viola and 27.0% higher
for cello. The extended violin and viola priors outperform their fitted versions
on that note. All scratch fits improve over their scratch priors there. These
are normalized feature losses, not perceptual realism or broad-register results.
The whole Georgia performance extrapolates beyond the calibrated pitches/string.

## Georgia reproduction and validation

`python3 scripts/instrument_study.py georgia-physics STUDY NEW_OUTPUT` reads the
latest local Georgia score from the sibling main checkout by default. `--source`
selects its folder explicitly. It preflights all three performances and requires
identical resolved notes and numeric interpretation. Original instrument gains
(.62/.70/.78) and master .75 remain fixed; no RMS matching or normalization is
applied. The original WAV must match the other agent's historical pin.

The output contains `before.wav`, `scratch-fit.wav`, `extended-fit.wav`, code
snapshot, model/input hashes and a completion manifest. Each graph retains its
complete declared source/body/effect tails; no terminal fade hides truncated
energy. The work guard is two billion maximum harmonic-frame operations per
performance, with a 250-second output bound; it does not describe physical
complexity. Actual source, contact, body and master observations come from normal
spooled equipment execution.

`tests/test_bowed_physics.py` covers independent family models, strict snapshots,
parameter identity and actual DSP effects, exact extended/native parity, passive
body impulse/silence/tails, held color curves, slurs/bends and partition equality.
Full session exports at 137-frame blocks must match whole-graph WAV bytes.
`tests/runtime_bowed_physics_probe.py FROZEN_JSON` replays all twelve prior/fit
snapshots with filesystem reads prohibited during DSP. Existing continuity and
performance-mode tests continue to cover physical crossings and other gestures.

## Repeated training-only refinement

Run `python3 scripts/instrument_study.py bowed-physics refine PREVIOUS_REPORT NEW_RUN`
to warm-start all six paths from frozen fits. The command registers three smaller
normalized coordinate scales (.06, .02, .006), with up to four full sweeps each.
A nonimproving sweep stops that scale. Exact repeated models use a cache; moves
are accepted strictly on the unchanged D4/G4 training objective. Maximum proposal
counts are 144 for each scratch path and 72 for each extended path. Full traces,
round checkpoints and actual graph-render counts are retained. The new `prior`
keys denote the previous fitted models, not the original independent priors.
All six paths freeze before the already-exposed evaluation references are scored.

`build/bowed-physics-v2` performed 1,030 training graph renders. Scratch violin
training loss decreased about 17.8%, scratch cello 17.6%, and scratch viola 0.6%.
Extended paths improved less: violin 0.1%, viola 0.1%, cello 4.4%. On retrospective
A4, scratch violin error decreased 5.6% and extended cello 4.8%. Scratch viola
increased 1.2%, extended viola 2.5%, scratch cello 5.8%, and extended violin 0.3%.
These mixed results indicate limited generalization from the two training pitches;
more iterations alone are not a substitute for broader register/string/dynamic
coverage. No evaluation-based winner was selected and no native profile changed.

The original failed pizzicato qualification remains explicit in the new report.
`build/georgia-bowed-physics-v2` renders both fitted paths with the same score,
resolved controls and fixed gains as the first audition. The earlier outputs
remain unchanged. `tests/test_bowed_refinement.py` verifies repeated sweeps,
strict accepted improvements, bounded proposals, caching and exact preservation
of a nonimproving parent. No synthesis arithmetic changed in this refinement.

## Expanded reference acquisition

The metadata-first `bowed-sources` commands catalog sources, register pitch
partitions, and acquire bounded files independently of optimization:

```sh
python3 scripts/instrument_study.py bowed-sources catalog build/iowa-catalog
python3 scripts/instrument_study.py bowed-sources tinysol-catalog build/tinysol-catalog
python3 scripts/instrument_study.py bowed-sources register build/iowa-catalog build/tinysol-catalog build/bowed-corpus
python3 scripts/instrument_study.py bowed-sources acquire build/bowed-corpus .env/data/bowed-expanded-v1
```

Current snapshots are `build/bowed-corpus-expansion-v1`,
`build/bowed-tinysol-catalog-v2`, and `build/bowed-expanded-acquisition-v2`.
The first TinySOL catalog accidentally omitted cello because the metadata calls
it `Cello` while archive paths say `Violoncello`; v2 corrects that omission.
Earlier manifests remain intact for provenance.

[Iowa's 2012 collection](https://theremin.music.uiowa.edu/MIS.html) contributes
571 arco/pizzicato files across all four strings: violin G3–E7 (179), viola
C3–A6 (200), and cello C2–A5 (192). All are ff. Publisher permission allows
project use without restrictions; the tool snapshots the statement rather than
inventing a standardized license identifier. Whole family/pitch groups stay
together across strings and articulations. Previously used D4/G4/A4 groups are
development material. Other pitches are partitioned by MIDI modulo three into
training, evaluation, and reserved groups. Historical exposure beyond known
examples remains unknown; these are not certified fresh holdouts.

[TinySOL v6](https://zenodo.org/records/3685367), CC BY 4.0, contributes 884
catalog entries: violin 284 (G3–E7), viola 309 (C3–C7), cello 291 (C2–C6),
with pp/mf/ff ordinary bowed notes. Credit Carmine-Emanuele Cella, Daniele Ghisi,
Vincent Lostanlen, Fabien Lévy, Joshua Fineberg, Yan Maresz;
DOI:10.5281/zenodo.3685367. Preserve its official folds, retuning flags and
11 resampled derivative flags. TinySOL string 1 is the highest string, opposite
Submediant's physical numbering. Acquisition verifies the complete archive checksum before accepting it. The
archive is now complete and verified against the publisher MD5 and a local
SHA256. The acquisition stage itself did not extract or decode its audio members. All TinySOL roles remain
unassigned pending a separate training-versus-transfer protocol.

Acquisition downloads only Iowa training/development files (223), inspects
headers without decoding waveforms, and records hashes and explicit failures.
Iowa evaluation/reserved files remain undownloaded. A completed TinySOL acquisition records
its publisher MD5 plus a local SHA256. Use `acquire ... --iowa-only` to finish
the Iowa subset; rerun without that flag to resume the archive transfer. The
partial archive is not a usable or verified corpus; the current v2 acquisition
is complete. Catalog and split hashes are checked
before acquisition. Source recordings stay under ignored `.env/data`.

Before fitting, adapt the old D-string/ff-only probe to actual string identity,
dynamics, and broad-register pitch qualification. Exclude synthetic derivatives
or keep them grouped with their originating recording. Freeze candidates before
accessing evaluation waveforms. Neither source supplies measured dimensions or
proves that recordings represent independent physical specimens. Neither covers
the trio's complete slurs, slides, crossings, or expressive performance gestures.
No native instrument changes or model fitting occur during acquisition.

## Expanded pitch/string/dynamic fitting

The `bowed-expanded` study reuses the actual injected bowed graph while keeping
corpus work offline. It starts both paths from their original independent priors;
it does not silently warm-start the previous two-pitch fits.

```sh
python3 scripts/instrument_study.py bowed-expanded benchmark
python3 scripts/instrument_study.py bowed-expanded register build/bowed-expanded-acquisition-v2 build/bowed-expanded-study-v1
python3 scripts/instrument_study.py bowed-expanded fit build/bowed-expanded-study-v1
python3 scripts/instrument_study.py bowed-expanded evaluate build/bowed-expanded-study-v1
python3 scripts/instrument_study.py bowed-expanded summary build/bowed-expanded-study-v1
```

Registration pins the acquisition inventory, corpus protocol, original model
snapshots, implementation archive, exact optimizer IDs and all qualification
rules. A complete verified archive is required. TinySOL receives the same whole
family/pitch roles as Iowa; all resampled derivatives are excluded. This is
mixed-source pitch generalization, not a test of transfer to an unseen source.
Known exposed D4/G4/A4 groups are development diagnostics, outside optimization.

The metadata-selected optimizer set has 144 recordings: 12 Iowa and 36 TinySOL
per family. Each source/dynamic/physical-string stratum supplies its lowest,
middle and highest eligible training pitch. The model's existing +24-semitone
physical-string limit excludes 18 recordings; 11 resampled derivatives are
separately excluded. These are capability/provenance exclusions, not judgments
about recording quality. All surviving source/dynamic/string groups must retain
qualified examples, and each family/string must retain at least two pitches.
Qualification attrition and exact surviving sample weights are saved.

Within each family the objective equally weights sources, then dynamics within
source, then physical strings, pitches and repeated recordings. Iowa's ff-only
coverage therefore cannot overwhelm TinySOL. TinySOL's highest-first string
numbers are explicitly reversed; Iowa's letters resolve against the actual
family tuning. Non-expressive flat-amplitude probes retain deterministic contact
and body physics. Authored pp/mf/ff velocity proxies are .35/.60/.80, not measured
bow forces. Synthetic graph benchmarks show only approximately 1e-11 normalized
feature MSE between pp and ff: the current candidate does not represent meaningful
dynamic spectral change. This study fits a compromise across dynamics, not a new
dynamics law.

References use a bounded mono mean, rational resampling to 24 kHz, the first 5%
of early peak onset, and one second of observation. Three fixed .2-second steady
windows undergo label-independent normalized-difference pitch estimation over
50–3500 Hz and independent spectral harmonic-support checks. Estimates must
agree within 35 cents and match the label within 50 cents. No octave correction
or label-constrained search is used. Failures remain unavailable in the report.

The shared eleven absolute-band analysis is joined by eleven note-relative
log-triangular bands in five temporal windows. Relative partitions are evaluated
only at actual FFT bins. Unobservable coordinates remain zero and receive no
effective weight; scaling uses the observable band count. Partially observed
upper flanks and sampled-bin support are explicit. Reference and candidate share
the qualified measured frequency anchor. No delivered PCM is normalized.

Scratch uses 36 and extended 18 coordinate proposals per family, at registered
scales .20/.06/.015, accepting strict training improvements only. Original and
fitted models for all three families freeze before any evaluation extraction.
The archive reader permits only regular requested files, rejects path traversal,
links, duplicate paths and oversized members, and leaves reserved files
unextracted. Full training diagnostics, development and evaluation follow freeze;
pizzicato remains report-only. Detailed shared timbre diagnostics are separate
hashed per-recording files to keep report memory bounded. A compact analysis
preserves their identities, qualification failures and per-source/dynamic results.
Native instruments and rendering algorithms remain unchanged.

### Expanded study v1 outcome

`build/bowed-expanded-study-v1` used 137 of the 144 selected optimizer recordings;
seven failed the registered gates without removing a required stratum. Across
all eligible diagnostics/development/evaluation recordings, 846 of 992 qualified.
The 146 unavailable observations comprise 44 short onset-aligned clips, 38 pitch
label mismatches, 29 without stable periodicity, 27 with unstable steady-window
pitch, and eight with ambiguous harmonic spacing. Detailed diagnostics are pinned
under `diagnostics/`; `analysis.json` records their hashes and compact results.

All six models froze after 6,449 actual training renders. Scratch training error
fell 21.01% (violin), 24.71% (viola), and 18.15% (cello) relative to the original
independent priors. On evaluation arco notes, scratch violin improved 19.33% on
Iowa and 8.88% on TinySOL; viola improved 22.92% and 24.20%; cello improved 35.41%
and 25.30%. These are within-source pitch evaluation results, with historical
exposure uncertainty; they do not establish unseen-instrument generalization.

Extended violin improved 0.63% in training but worsened 1.06% on Iowa evaluation
and improved 4.02% on TinySOL. Extended viola improved 1.01% in training and
0.51%/2.38% on Iowa/TinySOL evaluation. Extended cello improved 10.36% in training
and 14.65%/7.85% on the respective evaluation sources. Percentages compare each
path to its own prior; they are not direct scratch-versus-extended rankings or
comparisons with the previous two-pitch study's differently defined objective.

The acquisition and diagnostic hashes were independently checked, and reserved
files were absent from both decoded inventories. All twelve prior/fitted model
snapshots replay without corpus/filesystem reads during DSP. The full scripted
suite passed 661 tests (four skips); eight focused expanded-study tests passed,
including actual string/velocity propagation, deterministic replay and ambiguous
even-harmonic rejection. No native profile was promoted.

A direct comparison of the fitted paths, equally weighted by source then dynamic,
string and pitch on qualified evaluation arco notes, puts scratch cello error
34.94% below extended cello. Scratch violin is 2.73% above extended violin, and
scratch viola 0.89% above extended viola. Thus the larger relative improvements
of scratch violin/viola do not establish that they outperform their fitted
extensions. Whole-graph WAVs and 137-frame spooled exports matched exactly for
all twelve frozen prior/fitted snapshots.

`build/georgia-bowed-expanded-v1` contains the completed baseline, scratch-fit
and extended-fit Georgia WAVs. The original baseline SHA256 replays exactly;
all three retain the same 1,101 authored notes and resolved performance identity,
violin/viola/cello levels .62/.70/.78 and master .75. No normalization is applied.
Peaks are .4172/.3513/.3621 respectively; all final tails are zero. Scratch's
shorter declared body tail yields 237.117875 seconds versus 237.917875 seconds
for the original and extended models, without changing authored note timing.
All audition artifact hashes and reserved-file absence were verified.

For the subsequent maker-informed dimensional adapter and its mixed outcomes,
see [bowed geometry hypotheses](bowed-geometry-hypotheses.md). It preserves the
expanded-study fits and tests a body-frequency scaling approximation separately.
