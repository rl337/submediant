# Bowed source response experiments

The opt-in `bowed-source-response` command tests source coupling and dynamic spectral response independently for violin, viola and cello. Existing instrument defaults remain unchanged. These are diagnostic laws, not a solved bow-friction model or measured bow pressure.

## Why keep the FFT fixed?

The preceding study increased sustained analysis from 2,048 to 8,192 samples at 24 kHz (2.93 Hz bin spacing). That already resolves the harmonic dips implicated by the source formula. Finer frequency sampling alone cannot identify whether a dip originates in source coupling or body response. These experiments intervene in the source while holding the body fixed.

## The two interventions

**Coupling:** replace the magnitude of `sin(pi*h*bow_fraction)` with `sqrt((1-a)*sin²+a)`, retaining its sign and using positive phase at exact zero. This fills source notches progressively, but also changes other harmonics after normalization. It is a broad amplitude-notch ablation, not a continuously varying physical bow-position law. Test `a = 0, .25, .5, 1`.

**Dynamics:** replace spectral rolloff with `r0-k*(velocity-.6)`. Louder notes then contain relatively more upper-harmonic energy. Test `k = 0, .5, 1, 1.5, 2`, validating the exponent across velocity 0–1. Velocity is a performance proxy, not calibrated pressure; this does not model within-note pressure changes. At velocity .6 the dynamic term vanishes, but nonzero coupling remains active.

## Registered experiment

`build/bowed-source-response-v1` selected candidates using 231 clips: 75 Iowa ff clips and 156 TinySOL clips forming 52 complete unprocessed pp/mf/ff triplets. Iowa tests coupling only. TinySOL tests the full 20-cell factorial on identical rows and weights. Family/source selections were frozen before evaluating 436 other clips, including 388 primary unprocessed clips and 48 processed secondary clips. Pitch groups are disjoint from selection, but these are previously examined recordings, not a pristine new holdout.

Training used 3,420 native renders; evaluation used 1,148. Baselines reproduced parent cached spectra within absolute tolerance 1e-22. The objective is RMS harmonic-share Hellinger distance, scaled 0–100; lower is better. This is not percent physical error. Harmonic windows and their complementary bins partition the entire spectrum, so generated energy outside reference harmonics still counts. Fine-spectrum, level and envelope diagnostics remain outside selection.

Models share historical Iowa-trained seeds. Source-specific selections do not establish independently recovered instrument geometries. Keep unknown instrument dimensions, bow position/force, recording chains and corpus provenance explicit. Existing corpus licensing restrictions continue to apply; local experiment outputs do not grant redistribution rights.

## Findings

**Coupling helped cello:** the selected mix .25 reduced nontraining Iowa distance from 29.2309 to 27.0770 and TinySOL from 41.4673 to 39.4919. Median fine-spectrum error also improved, from 46.059 to 39.795 on Iowa and 70.029 to 61.581 on TinySOL. Violin and viola selected unchanged coupling. This broad intervention changes lower harmonics as well as the suspect notches; its failure on upper strings does not disprove a more localized source-law defect.

**Dynamics helped only partially:** all families selected slope .5. On matched nontraining triplets, reference ff-minus-pp energy above 4.5 times the fundamental increased by 8.932, 7.724 and 7.300 percentage points for violin, viola and cello. Baselines were nearly unchanged; joint candidates increased by 2.502, 1.956 and 3.320 points.

The median absolute per-triplet contrast error worsened for violin (10.209 → 10.663 points), improved for viola (7.709 → 5.703), and improved for cello (7.385 → 5.092). Cello's dynamic-only candidate did better on this contrast metric (3.638) than the joint candidate. A better overall spectrum objective is therefore not equivalent to better dynamic contrast.

Overall TinySOL distance changed negligibly for violin (45.20956 → 45.20600), very little for viola (40.66634 → 40.61767), and from 41.46730 to 39.46844 for joint cello. Cello coupling-only had slightly better fine-spectrum error than joint (61.581 versus 61.974).

No candidates were promoted. The next useful experiments are a localized notch intervention and a separately registered matched-dynamic contrast objective, rather than another FFT resolution increase.

## Reproduce and inspect

Run from the repository root, using a fresh output directory:

```sh
python3 scripts/instrument_study.py bowed-source-response register build/bowed-resonance-many-v1 build/bowed-source-response-new
python3 scripts/instrument_study.py bowed-source-response fit build/bowed-source-response-new
python3 scripts/instrument_study.py bowed-source-response evaluate build/bowed-source-response-new
python3 scripts/instrument_study.py bowed-source-response audit build/bowed-source-response-new
python3 scripts/instrument_study.py bowed-source-response report build/bowed-source-response-new build/bowed-source-response-report-new
```

Completed runs retain hashed inputs, source snapshots, frozen selections, per-record results and audits. Source changes after registration require a new run; archived code documents the original experiment.

The existing report is `build/bowed-source-response-report-v1/`, containing outcome and factorial plots plus structured summaries. Auditions are `build/bowed-source-response-v1/auditions/{violin,viola,cello}.wav`. Each plays reference, baseline, coupling-only, then joint; each group plays pp, mf, ff. Candidate groups share one baseline-mf-derived gain and common headroom. Violin/viola baseline and coupling-only groups are intentionally identical. References contain one observed second; native clips include another half second of release. The exported last 10 ms are zero for violin/viola and at most -138.47 dBFS for cello (24-bit PCM quantization level); supplemental endpoint measurements are in the report directory.

Validation: 789 tests passed with four skips; five focused tests passed again after adding the review-requested MF coupling assertion. Neutral and pizzicato behavior, contact noise, slur/block continuity, JSON reload and 137-frame studio exports preserve exact parity in the tested cases. Parent and completed-experiment artifact audits passed. An independent architectural review checked interpretation and the MF branch.

See [the preceding resonance diagnostics](bowed-resonance-diagnostics.md) for cross-corpus comparisons and the narrower FFT evidence.

Follow-up: [independent dynamic layers](bowed-dynamic-layers.md) compares separately fitted pp/mf/ff models with a pooled fit and RMS-matched auditions.
