# Luthier body-feed experiment

This tests whether the existing 1 kHz body-excitation low-pass underexcites the
current resonances. It does not add room reverb, alter body modes, fit decay, or
promote a new instrument.

```sh
python3 scripts/instrument_study.py luthier body-feed register build/bowed-performance-matched-v1 build/bowed-texture-v1 build/luthier-body-feed-v1
python3 scripts/instrument_study.py luthier body-feed run build/luthier-body-feed-v1
python3 scripts/instrument_study.py luthier body-feed audit build/luthier-body-feed-v1
```

The fixed arms are 1, 2, 4 and 8 kHz, filter bypass, and muted body. Source,
reference-derived pitch/amplitude controls, contact noise, body frequencies,
modal gains, T60, geometry and output gain remain fixed. The prior independent
violin/viola dynamic models and the matched-study cello model are used for TinySOL;
Iowa uses its prior source-only model. URMP uses its own independently fitted
phrase models. Results from the previous source/texture experiments are not mixed
into this intervention.

For each arm, retain the raw result and a body-energy-compensated diagnostic.
Compensation is `sqrt(weighted baseline body power / weighted variant body power)`
using training clips only. Power uses the same analysis windows and weights as
selection. The scalar affects only the body branch, preserving direct/body
interference. It matches aggregate training body energy, not per-note energy,
evaluation energy, perceived loudness or whole-output level. Baseline scalar is
exactly one; muted has no compensation. Negligible power or an out-of-bounds
scalar makes that compensated arm unavailable rather than inventing a value.

The primary winner minimizes compensated full-spectrum squared Hellinger distance
on training data; a raw winner is separately frozen as a secondary result. Baseline
wins exact ties. Muted body is diagnostic-only. All isolated and phrase fits freeze
before evaluation. The 8192-frame isolated-note analysis uses complete symmetric
Hann windows inside 200–900 ms. URMP uses its existing frozen attack, interior and
low-bite windows, with 2048-frame FFTs and 240-frame hops, equal strata then windows.
Reference-energy percentile reports accompany the fine-spectrum objective.

Cached stems are combined before Fourier analysis. Native compensated rendering
must reproduce cached waveforms within 2e-14 and scores within 1e-12. Selected and
bypass phrase renders also receive exact 137-frame native studio replay. Factory
identities and body-feed options accompany frozen candidates; model JSON alone
cannot represent an injected filter configuration.

Auditions use one common headroom gain and order reference, baseline, selected raw,
selected compensated, bypass compensated, muted. An unavailable compensated arm
is omitted and the actual order is recorded. Separate phrase-arm files make it
possible to compare any pair. Native stems retain the direct/body power evidence.

This is target-conditioned, previously examined development material. URMP note
windows share a recording and resonator state; they are not independent recordings.
The low-pass attenuates upper frequencies rather than removing them completely,
and changing cutoff changes phase as well as magnitude. No body T60 can be inferred
from artificially cropped note ends. Reference amplitude controls may already
contain body/room effects; release modeling requires genuine excitation stops and
reference tails in a separately registered experiment.

## First completed run

`build/luthier-body-feed-v1` completed and passed its artifact audit. The 667
isolated clips comprise 231 fitting and 436 nontraining clips; additional
training-role descriptive-only material from the older study is intentionally
excluded. Primary summaries retain unretuned TinySOL clips; processed cases
remain in the detailed evaluation artifacts.

Training selected compensated bypass for five family/source groups and 2 kHz for
TinySOL cello. On nontraining notes, the selected setting changes weighted
full-spectrum Hellinger by +0.094/+0.111 points for violin (Iowa/TinySOL),
−0.262/−0.137 for viola and −0.119/−0.115 for cello. These changes are small and
mixed; positive is worse. They do not support a general cutoff replacement.

All three URMP training selections retain 1 kHz in both raw and compensated
conditions. The predeclared compensated-bypass diagnostic changes phrase-window
error from 32.255 to 32.472 for violin, 38.206 to 37.874 for viola and 37.140 to
37.359 for cello. Viola's evaluation improvement does not change its frozen
training selection. No new instrument is promoted.

Baseline body/direct power ratios on the phrase evaluation windows are about
0.31%, 0.76% and 0.30%, respectively. These are branch-power ratios, not shares
of final mixed energy or evidence of inaudibility: coherent interference and
narrow resonances matter. Bypass changes phase as well as excitation magnitude.
Muted-body controls are mixed too, so they do not justify removing the body.

The narrow conclusion is that the fixed feed cutoff alone does not explain the
missing texture for the current modes, gains and recordings. Mode density,
frequency distribution, relative body contribution, decay and room response were
not searched. A bounded body-gain test could next distinguish insufficient body
contribution from an incorrect response, holding modes fixed and including
loudness-matched listening and full-spectrum guards. Decay fitting requires
qualified original recordings with genuine releases first.

The full suite ran 816 tests successfully with four skips. All 16 Luthier-focused
tests also passed after final command routing. Native 137-frame studio replay is
exact; compensated cached-stem mixes agree with native factory renders within
2e-14 and their spectral scores within 1e-12.

```sh
python3 scripts/instrument_study.py luthier body-feed-report build/luthier-body-feed-v1 build/luthier-body-feed-report-v1
```

The report produces JSON, error-change curves and three-arm auditions ordered
reference, baseline, compensated bypass. They inherit the original common
headroom; no per-arm or per-evaluation-clip gain fitting is added. Full six-arm
and separate-arm auditions remain under the original experiment's `phrases/`.
