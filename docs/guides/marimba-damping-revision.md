# Marimba v2: constrained damping correction

Marimba v2 adjusts only the effective decay envelopes across C3–B4. Frequencies,
mode strengths, contact excitation, velocities and native rendering are unchanged.
The corrected model is now the sole supported marimba profile. JSON and Python
construction both use it, without a version selector. The old profile is retained
only as research evidence and in Git history; see [current marimba](current-marimba.md).

## Experiment and decision

The registered first experiment fitted four log-decay endpoint parameters:
fundamental low/high and the two upper-mode low endpoints. Sparse upper-register
evidence did not authorize moving the upper-mode high endpoints. All recordings
had already been examined: even pitches supplied fitting data and odd pitches
were a development interpolation check, not an independent holdout.

Reference quality masks and frequency neighborhoods were fixed before fitting.
The new objective compared normalized log-power trajectories, weighted equally
by note, then available band, then frame. It used full native renders and a
6,000-render ceiling. Both starts converged; 732 renders were used. Its roughly
83% check-set decay improvement came with a 32.7% increase in the original loss,
so that candidate was rejected and retained in `build/marimba-damping-v1`.

An explanatory ablation found that the fundamental correction accounted for
most of the temporal/level penalty, while upper-band corrections also increased
the spectral-distribution penalty. Those ablations were diagnostic only and did
not participate in selection.

A separately registered, explicitly post-hoc experiment tested a fixed grid of
log-space blends toward that candidate. The training-only selection chose 30%
correction; only that choice was checked on the odd pitches. The unchanged gates
required at least 10% decay improvement, no more than 5% aggregate original-loss
increase, no check note above 1.25 times its original loss (floor 0.0001), attack
centroid MAE increase at most 25 Hz, high-band-share MAE increase at most one
percentage point, and no clipping. All gates passed:

- Check decay loss: 0.05256150 → 0.03628079, **31.0% lower**.
- Original spectral/temporal/level loss: 0.34938581 → 0.35605492, **1.9% higher**.
- No previously available native frequency band disappeared in the complete
  shared diagnostic comparison.

The blend experiment used 168 native renders. This is a constrained effective
improvement with a disclosed tradeoff, not a unique physical reconstruction or
proof of perceptual equivalence. Measurements, capture conditions and reference
dataset redistribution licensing remain unresolved.

## Evidence and playback

`build/marimba-damping-blend-v1` preserves registration, source archive, all grid
results, frozen selection, evaluation and candidate model.
`build/marimba-damping-release-v2` contains package provenance, original-objective
ablation, full native diagnostics and same-gain Bach auditions. The first twelve
seconds are also supplied as cropped listening excerpts; complete performances
retain their full natural tails. V1 replay matches the historical Bach PCM
exactly, apart from permitted trailing silence.

Commands through `python3 scripts/instrument_study.py marimba-damping`:
`register`, `fit`, `evaluate`, `blend`, `package`, `breakdown`, `diagnostics`,
and `audition`. Registered fitting commands deliberately reject overwritten or
changed inputs. To reproduce historical experiments after later code changes,
use their archived source; do not replace their frozen code hashes. Packaging
checks the archived accepted chain rather than refitting at runtime.

The original promotion validated both responses and historical PCM. Current
validation covers the sole packaged profile, all 24 pins, JSON/Python equivalence,
rejection of obsolete version selectors, overlapping rings, block/spool equality
and isolated-wheel playback. Research baseline recovery uses
`python3 scripts/marimba_baseline_archive.py prepare` and verifies its Git blob
and SHA before any comparison.

## Xylophone remains unchanged

The [xylophone findings](mallet-timbre-backfill.md) remain open: lower-register
hardrubber attacks have lower spectral centroids than their recordings, while
rosewood/register differences have mixed signs. Upper-band decay has no qualifying
paired estimates under the current protocol. Investigate mallet/register balance
and spectral placement before a global brightness or damping adjustment. No
xylophone recipe, profile, pin or runtime behavior changed in this revision.
