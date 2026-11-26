# Independent bowed contact studies

Bite studies fit independent, fully resolved snapshots for each recording and
contact mechanism before considering shared parents. The first experiment is
`build/bowed-texture-v1`: violin, viola and cello, each with Gaussian noise, sparse
bipolar impulses and a fixed equal-variance mixture. There is no pooled fitted
coefficient, hierarchy insertion, runtime promotion or inferred bow identity.
These are independent **contact extensions on frozen tonal/body models**, not
complete instruments recovered from scratch.

## Reproduce and inspect

Use `python3 scripts/instrument_study.py bowed-texture` with these subcommands:

- `inventory build/urmp-expression-v2 build/bow-bite-v2`
- `register build/urmp-expression-v2 build/bow-bite-v2 build/NEW-STUDY`
- `fit build/NEW-STUDY`
- `evaluate build/NEW-STUDY`
- `audit build/NEW-STUDY`
- `summary build/NEW-STUDY`

Registration pins source, source audio/F0, controls, split, budgets and old models.
Use a new directory for every experiment. Existing output is immutable. Fit all
nine arms before opening validation audio. A failed guard is an unqualified arm;
retain failure evidence rather than silently treating its penalized loss as a
successful model. The completed v1 source archive remains authoritative: explicit
`require_qualified()` lifecycle rejection was added afterward. Independent replay
verified that every v1 selection already passes it.

`tests/runtime_bowed_texture_probe.py build/bowed-texture-v1` checks portable
fresh-process playback without corpus reads or compilation, all training guards,
and full-phrase native/cache parity on the previously unused seed. The standalone
`scripts/bowed_texture_report.py report SOURCE NEW-REPORT` command creates a
separate analysis JSON and scientific plot, retaining both incumbents, component
losses and every evaluation seed. It does not reselect models.

## Registered model and objective

Immutable `ContactTexture` has three band gains, attack and decay timing, event
contrast, carrier law, impulse rate and deterministic seed. The study fixes rate
at 240 Hz and searches three attack/decay pairs with two contrast values. Each cell
gets the same three-coordinate gain search, 25 objective requests; each arm gets
150 requests, two training seeds (337, 991). All arms use the same bounds and
protocol. This limited search is not evidence of convergence. Mixture weight is
fixed, so the mixture has no additional fitted degree of freedom.

Bands are 250–1000, 1000–3500 and 3500–9000 Hz, filtered with persistent Butterworth
state. Carriers are independent stochastic excitation hypotheses, not a solved
stick-slip law or string-phase-locked friction. Contact attack/decay and continuous
reference-derived contact drive occur inside excitation, before passive body
resonance. Existing tone/body excitation is frozen. Linked notes retain continued
attack behavior. Outgoing handoff stores a pressure-free base; live pressure and
amplitude apply once. Random draws and filter state preserve block partitioning.

Performance amplitude, pitch, timing and inferred strings are fixed across arms.
Pressure remains 0.6. Reference rise index gives a contact curve in [1,2], compressed
to at most 16 knots; raw/compression evidence is pinned. No per-event gains are
fitted. Original and newly tagged incumbents remain distinct. A single inherited
model gain is fixed for fitting. Listening uses one full-phrase active-RMS gain per
arm and shared peak headroom; these gains never enter optimization.

The separately versioned conditional objective combines 11-band log-power error
(weight .45), off-harmonic share error (.25), 10-ms envelope power error (.15), and
contiguous high-band intermittency error (.15). Hann FFT size is 2048 at 24 kHz,
hop 240. F0 masks follow published observations within each full FFT support, with
coverage, cycle and frequency-resolution checks. Intermittency uses high-band
5-ms power variation and kurtosis on snippets at least 160 ms long. Missing
reference support is explicit; weak predicted high-band energy cannot drop a
supported target term. Shared timbre diagnostics remain report-only.

Each snippet has one note and one stratum: attack, interior texture or low bite.
Whole chronological groups of four notes split into fitting and validation;
every third group is validation. Snippets can overlap within a note, so report
unique duration and note counts, not just snippet counts. The objective weights
strata equally. No padded FFT may cross the note boundary. Existing body/room tails
can still affect a window.

Guard harmonic-region error at 1.1 times tagged baseline plus .02. Guard maximum
low-bite **predicted/reference mean-square envelope power ratio** at
`max(2, 1.05 * baseline_ratio)`. Two is +3.01 dB, not raw waveform power. This is a
total-power safeguard, not proof of inaudible sustained hiss. Component and
listening evidence remain necessary. Combine actual native basis waveforms and
complex spectra before calculating power; never add powers of correlated bases.

## First experiment results

At seed 337, losses for original / tagged / Gaussian / impulses / mixture:

- Violin: .818649 / .818163 / .757162 / .762232 / .759562.
- Viola: .901414 / .903907 / .833033 / .851608 / .837988.
- Cello: .646998 / .646993 / .554893 / .579766 / .561662.

Gaussian reductions from tagged baseline are 7.5%, 7.8% and 14.2%. Every arm passes
training guards; all 27 candidate/seed validation checks pass. Seeds 337, 991 and
1237 remain visible; there is no validation-based reselection. Gaussian has the
lowest default-seed loss, but its advantage over the mixture is small. Violin
Gaussian off-harmonic error rises from .03176 to .04210 while band and
intermittency errors improve. Do not claim universal Gaussian contact physics or
successful audible bite from the combined loss.

Each family has 18 fitting snippets. Validation support is:

- Violin: 10 notes, 2.473 unique seconds (12 snippets).
- Viola: seven notes, 2.048 unique seconds (12 snippets).
- Cello: four notes, 2.060 unique seconds (11 snippets).

Cello is a particularly small within-recording check. These previously examined
recordings and target-derived controls give retrospective conditional validation,
not prediction of unseen musicians or bow styles. Bow construction, hair, rosin,
contact position, physical force and recording chain remain unmeasured. The URMP
CC0 provenance evidence and archive-transport qualification remain inherited from
`urmp-bowed-phrases.md`; no new source/license has been inferred.

`FAMILY/validation-comparison.wav` plays reference, original model, Gaussian,
impulses, mixture in that order. Individually matched tagged and candidate files
are also retained. Full phrases are available beside the validation excerpts.

All nine snapshots replay deterministically in a fresh process without fitting.
Native 137-frame studio export is bit-exact. New-seed full-phrase cache errors are
at most 1.12e-16. Full suite: 743 tests passed, four skipped; subsequently added
handoff/RNG checks and lifecycle hardening passed all 11 focused texture tests.
No instrument defaults changed.

## Finding commonality later

Keep these independent results and first obtain multiple recordings per instrument
with different players/bows when possible. Compare fitted coefficient stability,
residual spectra and temporal behavior across those recordings. Proposed shared
code may parameterize differences, but a shared numerical default needs explicit
cross-recording validation. Commonality must not erase failed arms or mix target
expression into supposedly universal physical parameters. Until then, shared
carrier infrastructure is an implementation convenience, not a discovered parent.
