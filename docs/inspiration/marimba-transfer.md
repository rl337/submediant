# Marimba transfer: first experimental slice

Status: development in an isolated worktree, 2026-11-22. Not a native instrument
release or a physical-identification claim. Existing xylophone profiles remain
frozen. This starts the roadmap: struck bars (xylophone/marimba), ukulele,
existing string models, then paired-course mandolin.

## Evidence and gaps

[Beaton and Scavone, ISMA 2019](https://pub.dega-akustik.de/ISMA2019/data/articles/000040.pdf)
describe undercut tuning of the first three vertical flexural modes near 1:4:10
and investigate variation between measured bars. This supports a modal-ratio
prior, not a reconstruction of the sampled instrument's shape or material.
[Soares et al., 2023](https://doi.org/10.1016/j.jsv.2022.117528) treat bar–resonator
interaction as coupled dynamics. An output EQ or a fitted bar decay is not an
implementation or identification of that interaction.

[Iowa's marimba page](https://theremin.music.uiowa.edu/Mismarimba.html) lists
yarn, cord and rubber mallets with dynamics and separate rolls/dead strokes.
Its instrument model is unspecified. The first trial uses yarn/mf only:
C4–B4 for development and C3–B3 for a reserved lower-register evaluation.
The development source quality gate found all 12 expected notes; the file
actually decodes as 96 kHz stereo PCM24, despite the page's 44.1 kHz listing.
Conversion is arithmetic stereo mean followed by explicit polyphase resampling
to 24 kHz, without normalization. This mono analysis may discard spatial detail.

[Iowa's terms](https://theremin.music.uiowa.edu/MIS.html), checked 2026-11-22,
state that the recordings can be downloaded and used for projects without
restrictions. They are not a standard SPDX license. Preserve that qualification;
do not describe the recordings as public domain. Only procedural outputs and
code belong in the repository. Original recordings remain under ignored `.env/`.

Missing: measured bar dimensions/undercut/material, mallet mass/contact force,
strike and microphone positions relative to each bar, isolated tube/bar outputs,
and independent takes/instruments. Mode gains and T60 are effective acoustic
parameters of the combined recorded system. No tube geometry or coupling
coefficient should be inferred from this first single-condition fit.

## Primitive audit

The offline xylophone graph already has impulse/contact filtering, parallel
finite modal responses, summing and component observations. The VM has an
opt-in deterministic modal operation with coefficient lowering and bounded
work. Native equipment has a prepared-response adapter, but its packaged
xylophone identity and supported domain are intentionally specific.

The first transfer should therefore reuse the contact → parallel modes → sum
structure, allowing ratios and effective amplitudes to be explicit data.
It need not introduce a new VM primitive, generalized physical solver or
native equipment class before the transfer experiment is understood.
Geometry-based undercut modeling and explicit bar–tube energy exchange remain
future hypotheses, not features implied by the name “marimba.”

## Reproduction

`python3 scripts/instrument_study.py marimba fetch` downloads the two named
files with verified TLS and records raw-byte hashes without decoding them.
`marimba develop` checks only C4–B4 note segmentation, pitch labels and format.
Fit/evaluate commands preserve a versioned protocol and source/code pins,
freeze all candidates before the first reserved-recording decode, and retain
failed quality gates rather than changing the protocol after evaluation.

The implementation now uses `StruckBarResponse`/`StruckBarRenderer` with explicit
ordered frequencies, signed effective amplitudes, finite T60 and contact time.
The candidate generator owns the ratio priors. An adapter reproduces the old
xylophone response exactly across all three candidate branches, both mallets,
high-register pruning and full tails; it does not replace historical code.

The two-second measurement retains the early six energy windows and adds
0.5–1 and 1–2 seconds. Spectral features use eleven absolute bands and eleven
note-relative bands spanning 0.5–12 times the independently measured fundamental.
Power outside that interval is reported separately. Each of temporal shares,
absolute shares, relative shares and RMS receives one quarter of objective
weight. The different window/band protocol means old xylophone losses are not
numerically comparable. See the complete
[registered protocol](marimba-transfer-v1.protocol.json).

```sh
python3 scripts/instrument_study.py marimba fetch
python3 scripts/instrument_study.py marimba develop
python3 scripts/instrument_study.py marimba fit
python3 scripts/report_marimba_transfer.py archive build/marimba-transfer-v1
python3 scripts/instrument_study.py marimba evaluate
python3 scripts/instrument_study.py marimba audition
python3 scripts/report_marimba_transfer.py summary build/marimba-transfer-v1
```

Fit, archive and evaluation refuse to overwrite their evidence. `develop` is
closed after freeze; `evaluate` claims exclusive access before opening C3 audio.
All source-module hashes, protocol, source-byte hashes and numerical environment
are checked again before evaluation. Do not edit frozen code to change a result;
a new protocol and untouched cohort are needed for another prospective test.
Generated reports, source archive and synthetic auditions remain under `build/`.

The initial development fit converged for both candidates. Validation selected
uniform-beam (0.401110) over tuned-marimba (0.407251), although tuned-marimba had
lower training loss (0.379836 versus 0.435409). Uniform-beam's upper-mode decays
and contact time reached their lower bounds. This is a warning about model and
objective adequacy, not evidence that real marimba bars follow a uniform beam.
The selection is frozen before reserved-register evaluation. No native marimba
registration or VM-equivalence claim is made by this study.

## Frozen lower-register result

All twelve C3–B3 slots passed the unchanged quality gate. Freeze identity:
`8b72223627cf90d186f8b6e43260b676fac2ccbd283a3d363ef4d2ff4c406bb1`.
The validation-selected uniform candidate's primary prediction loss was
0.685475. The retained tuned candidate scored 0.552045 (about 19.5% lower),
with a lower loss on each of the twelve paired pitches. Neither candidate was
refitted or reselected after access. These correlated notes from one instrument
are not twelve independent instruments or evidence of population significance.

The improvement is mainly in log spectral-share errors: absolute contributions
were 0.217442 versus 0.151299, and relative contributions 0.339920 versus 0.271797
(uniform versus tuned). Temporal contributions were nearly equal, 0.063537 versus
0.062730. Raw share L1 errors were also close: absolute 1.192 versus 1.212
percentage points, relative 1.566 versus 1.587. Thus the log objective rewards
differences in weak bands even while the large energy distribution is similar.
Do not turn this objective improvement into a perceptual-authenticity claim.
Mean RMS errors remained +2.194 and +2.243 dB. The common training tuning predicted
held-out fundamentals within roughly −1.57 to +4.89 cents; this additional pitch
diagnostic was derived after evaluation and did not change fitting or selection.

Both candidates have generated, unnormalized synthetic arpeggio/roll/dyad
auditions in `build/marimba-transfer-v1/`. The tuned rendition is an experimental
comparison, not a promoted replacement for the validation-selected candidate.
The exact 102 source/protocol files are retained in `frozen-source.zip`; raw
reference recordings are excluded. Summary JSON retains complete fitted
coefficients, bounds, paired losses and pitch diagnostics.

This establishes shared graph reuse and yields a useful register-transfer
observation. Next, investigate weak-partial/noise-floor sensitivity and
register-dependent decay on development data, then register a new trial with
untouched evidence. Explicit resonator coupling needs additional evidence; a
generalized VM bridge needs its own longer-response equivalence validation.
Do not reuse C3 as a new untouched test. Full suite: 467 tests ran successfully,
four skipped; both native xylophone ensemble pins remained unchanged.
