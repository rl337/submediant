# Fit unknown bow position without treating it as measured metadata

`bowed-position` treats each recording's bow position as a bounded latent
performance parameter. It recomputes the best tested position for every candidate
shared model during training, then freezes all three shared models before any
validation-position inference. This extends the [contact-law experiment](bowed-contact-laws.md)
and preserves its [metadata audit](bowed-corpus-metadata.md).

## Registered method

Each family starts from the preceding matched00 fit. Its body, default position,
color, contact-noise amount and pizzicato branch remain fixed. Only shared rolloff,
contact footprint and harmonic damping are optimized, with the same declared
bounds as before. Four complete coordinate sweeps (.20,.06,.015,.005) permit25
unique shared-objective evaluations per family. Each objective is the weighted
mean of recording-specific **profiled** losses on the same31 qualified Iowa arco
training recordings.

For each recording and shared candidate, search nine uniformly spaced effective
contact fractions from .04 to .16 plus the unchanged default if distinct. The
fraction is of the current sounding-string length; both pitch-scaling switches
are off. Evaluate the default first and replace it only on strict improvement.
The maximum is10 positions per recording and7,750 training probe renders for the
whole experiment. Cache keys include complete model identity, recording identity,
audio hash, measured F0, onset alignment, window length and observation policy.
Changing shared parameters triggers a new profile; positions are not frozen from
an initial guess and then mistaken for supervised labels.

Preserve the complete position/loss curves, selected values, boundary hits and
all tested positions within `minimum_loss + .02*default_loss` (floor1e-15 on the
default). This near-optimal set measures ambiguity on the declared grid, not a
physical confidence interval. It may be disconnected. The result is a best tested
grid position, not a continuous minimum or a measurement of actual bow placement.

## Three validation scores

For both the parent and newly fitted shared model, report separately:

1. **Fixed-position full-clip loss:** no recording-specific position inference.
2. **Full-clip profiled loss:** choose position using that same recording's entire
   one-second observation. This is conditional reconstruction and cannot exceed
   the fixed loss because the default is included. Improvement alone is not
   evidence that the instrument generalizes better.
3. **Temporal transfer:** choose position on frames0–12,000 and score frames
   12,000–24,000, compared with the same model's fixed-position second-half loss.
   Both halves retain the actual continuous probe waveform; no source/attack
   clock restarts at the midpoint. The candidate grid is fixed independently of
   either half, so late audio cannot affect early-position selection.

Onset and F0 qualification still use the original full clip. The halves share
instrument, performer and recording chain. Temporal transfer is therefore not
independent-recording or completely untouched validation. Full-clip timbre reports
retain the real onset; no second-half samples are mislabeled as a new attack.

Pizzicato is position-invariant and is explicitly not profiled. Render it once
per shared model, assign no optimal bow position, and verify parent/fitted PCM
parity. Reserved files remain unopened. All previously examined data remains
retrospective. Validation cannot update shared coefficients or choose a different
shared candidate. Saved runtime models retain their original default position;
recording-specific estimates live only in analysis artifacts.

A profiled position may compensate for inaccurate body/source behavior, dynamics,
string differences or the recording chain. Do not convert it into a measured
physical distance. The useful test is whether profiled training also improves
fixed-position or temporal-transfer validation, rather than merely lowering the
same-clip conditional score.

## Commands and evidence

```sh
python3 scripts/instrument_study.py bowed-position register build/bowed-contact-v1 build/bowed-position-v1
python3 scripts/instrument_study.py bowed-position fit build/bowed-position-v1
python3 scripts/instrument_study.py bowed-position evaluate build/bowed-position-v1
python3 scripts/instrument_study.py bowed-position summary build/bowed-position-v1
python3 scripts/instrument_study.py bowed-position audition build/bowed-position-v1 build/georgia-bowed-position-v1
```

Use fresh directories. Registration pins prior completions, inventories, metadata
and current source; each training trace includes all shared candidates and position
curves. All families freeze before profiling validation. Historical fixed losses,
common training weights, budget caps, hashes and freeze boundaries are audited.
Per-source/dynamic/string/register diagnostics remain available. The default-position
Georgia audition is separate from target-conditioned reconstruction: it uses the
shared model's unchanged default and no positions inferred from the song's audio.

`tests/test_bowed_position_fit.py` checks ties/fallback, ambiguity, cache invalidation,
role guards, immutable defaults/body, objective budgets, injected substitution,
pizzicato non-applicability and independence of early selection from late targets.
Native instruments and hierarchy placement remain unchanged.

## Note-dependent contact position

A fixed fraction is already a note-dependent absolute-distance rule. If a note is
`n` semitones above the selected open string, its idealized sounding length is
`L_open * 2**(-n/12)`, and this model's contact distance is that length times
`bow_fraction`. Thus an unchanged fraction moves the bow toward the bridge as the
finger stops higher notes on the same string. Pitch alone is insufficient: the
same pitch can be played on different strings, with different sounding lengths.

The preceding contact-law study compared this with a fixed absolute distance.
Neither establishes a universal performer policy. Bow-to-bridge distance is also
distinct from the arm angle used to reach a string or position along the bow from
frog to tip. The present corpus has string identity but no measured bow trajectory.

Inspect the inferred training positions against string and semitones above that
string's open pitch. Keep all near-optimal grid positions visible: a selected
minimum can hide substantial ambiguity. An aggregate slope can also mix string
and register effects. These31 Iowa training recordings are all ff, so they cannot
identify a dynamics-dependent rule. The separate pp/mf/ff evaluation breakdowns
are diagnostic, not additional training data for this registered run.

A later predictive-policy experiment can fit a compact contact rule using only
training evidence, freeze it, then select validation positions using score
metadata alone. That would test generalization beyond target-conditioned position
search. Neither a descriptive correlation nor a lower same-clip minimum proves
we recovered the musician's actual gesture.

Historical technique literature explicitly relates the sounding point to string
thickness and stopping higher up the string: see Courvoisier,
[The Technics of Violin Playing](https://s9.imslp.org/files/imglnks/usimg/1/1c/IMSLP407370-PMLP593895-Courv_technicsofviolin_ed.pdf),
“Position of the Bow on the String.” This motivates testing a conditional policy;
it does not supply measured positions for either corpus or determine a unique
numerical law for Submediant.

## Completed first profiling run

`build/bowed-position-v1` completed5,710 training renders and15,570 evaluation
renders. The same846 recordings qualified and146 were rejected. All three shared
models froze before evaluation; historical parent losses replayed, and all75
pizzicato parent/fitted comparisons were exactly equal. The source/input/diagnostic
hash audit passed. Full automated checks passed696 tests with4 skips; all6 saved
models also passed independent deterministic replay without filesystem/offline
compilation and exact expressive137-frame block parity.

The principal result is position adaptation, rather than broad improvement of
shared instrument coefficients. On evaluation arco recordings, selecting position
from the first half reduces the **parent model's second-half error** versus its
fixed position by13.10%/25.18% for violin,25.95%/25.41% for viola, and31.22%/24.79%
for cello (Iowa/TinySOL respectively). These are identical-window comparisons.
Full-clip position profiling reduces parent error by16.32–28.81%, but that result
fits position to the same target being scored and therefore improves by construction.
The temporal result is stronger evidence of stable recording-specific structure,
subject to the full-clip F0/onset and shared-recording qualifications above.

Shared retuning after profiling changes **fixed full-clip error** by−1.45%/−2.51%
for violin,+0.18%/+0.43% for viola, and+0.72%/+0.97% for cello (Iowa/TinySOL;
negative means lower error). It changes **early-selected late-window error** by
−1.73%/−4.34%,−0.72%/−0.10%, and+1.73%/+1.07%, respectively. These small mixed
changes do not justify wholesale replacement of the current defaults.

The training estimates hit a grid boundary for22/31 recordings. Fitted evaluation
positions hit one for215/341 evaluation arco recordings. This is evidence of an
unresolved search-range/model-identifiability issue, not proof that real players
bow at those extremes. The bounds were not expanded after looking at evaluation.
For the cello A string alone, the three training notes select distances normalized
to open-string length of .040,.042,.040 at0,15,24 semitones above open. That suggests
a nearly fixed absolute distance for those three observations; other strings do
not establish the same rule. With only1–3 examples per string and no dynamic
variation in training, no universal performance law is claimed.

Keep existing playable defaults. A separate registered experiment should compare
simple training-only note/string contact policies, inspect boundary sensitivity,
and evaluate position prediction from score metadata without target-audio search.
Body/source error and recording-chain differences remain alternative explanations.
Detailed reproducible results are in `comparison-summary.json`, generated by
`build/bowed-position-v1/comparison_report.py`; all individual curves remain in the
frozen training trace and per-recording diagnostics. No measured geometry or corpus
licensing gap has been resolved by this numerical fit.

The Georgia comparison is complete at `build/georgia-bowed-position-v1`:
`parent.wav` versus `fitted.wav`, both using unchanged default bow fractions and
no inferred song-specific positions. All1,101 resolved notes, GOAT expression and
mixer gains are identical. The original and parent WAV hashes exactly replay the
prior audition; fitted peak is .2971964 versus parent .3037557, with no normalization
or clipping and complete zero-ended tails. The comparison is237.117875 seconds.
`build/bowed-position-v1/audit_audition.py` verifies completion/input/WAV hashes and
prior replay. This listening artifact does not change the no-promotion conclusion.
