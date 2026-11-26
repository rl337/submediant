# Body assembly and percentile feature diagnostics

Luthier's `assembly` study holds physical components fixed while testing how
their outputs become an audible whole. It separates crossover phase from two
relative observation weights, then measures each contribution under shared
reference-energy percentile bands. Accepted instruments are unchanged.

```sh
python3 scripts/instrument_study.py luthier assembly --help
python3 scripts/instrument_study.py luthier assembly register \
  build/luthier-cut-body-v1 build/assembly-new
python3 scripts/instrument_study.py luthier assembly run build/assembly-new
python3 scripts/instrument_study.py luthier assembly audit build/assembly-new
python3 scripts/instrument_study.py luthier assembly report \
  build/assembly-new build/assembly-report-new
```

`fit` and `evaluate` can also run separately. The immutable registration pins
the physical snapshot, corpus, performance controls, calibration, search grid,
new objective version, gates, render budget and source archive. All candidates
are frozen before the already-examined development notes are evaluated. Reports
and fixed observation-removal auditions do not change that selection.

## Parameters and boundaries

The physical network is reconstructed from the archived cut-plate stiffness and
bridge/volume/post ports. The adapter supports the existing v1 flat-coupon/back/
cavity network; unit-weight output must reproduce the archived pressure transfer
before any experiment proceeds. No FEM, geometry, damping, soundpost, cavity
loading or drive is refitted. Top, back and aperture contributions share the same
coupled poles and retain their signed modal residues.

`combine_radiation` exposes back and aperture observation weights in [0,2], with
top fixed at one. The registered grid is 0, 0.5, 1 and 2 for each relative weight.
These are observation proxies for missing radiation direction, recording geometry
or model inadequacy. In the compact-monopole model the physical unit-weight sum
is prescribed; fitting different weights does not discover a physical radiation
law. Setting an output weight to zero does not remove the corresponding plate,
air volume, inertia or mechanical coupling.

The body mixture stays at 0.5 and retains the prior single training-derived
pressure/audio scale. There is no per-candidate or per-note fitted gain. The
complete hybrid transfer must remain below 8, and each weighted physical branch
is bounded to twice its nominal branch maximum. Branch peaks are retained even
when coherent cancellation makes the total much smaller.

## Assembly and phase

The exact prior assembly is `old + mix*L*(physical-old)`, where `L` is a
fourth-order Butterworth low-pass at 700 Hz. At that cutoff, `L = -0.7071`:
with mix 0.5 the old-path coefficient is 1.3536 and the physical coefficient is
−0.3536. It is a valid complementary transfer, but not an amplitude halfway
blend. Phase can make inherited and new resonances reinforce or oppose each other.

The alternative is a symmetric 513-tap FIR designed to approximate the IIR's
magnitude. Both paths have the same causal delay of 256 frames (10.667 ms).
Offline comparison removes exactly that declared delay, applies no fitted time
alignment, and preserves the reference support and continuous phrase/tail state.
This is not a zero-latency native implementation. The compensated FIR can pre-ring;
its finite magnitude approximation is an additional measured confound.

`BodyAssembler` owns the crossover options. Existing native IIR instruments are
unchanged; native IIR controls and winners are checked against cached stem sums
and exact 137-frame studio replay. FIR candidates remain explicitly offline.

## Feature accounting

The injected `FeatureContributionAnalyzer` is reusable beyond this study. It
accepts a bounded reference waveform and named, equal-support feature waveforms.
For the body experiment these are:

- Direct source after its complementary crossover contribution.
- Inherited body response after its complementary crossover contribution.
- Coupled top, back and aperture pressure contributions.

Every feature sum must reconstruct the actual assembled waveform. One schema,
fitted only from the whole reference phrase, is frozen across all conditions and
ablations. Requested eleven quantile bands may merge when FFT resolution cannot
support them; the first run resolves nine. All DC–Nyquist bins remain included,
including excess energy in reference-quiet regions.

Reports retain individual feature powers and standalone comparisons, but do not
call them ownership of the mixed error. For every feature they compute the
combined error after muting that output. The signed removal delta is
`E(without feature) - E(full)`, per band and over all bands, normalized to full
reference power. Negative values mean that removal helps this particular assembly;
positive values mean it hurts. These deltas cannot be added as causal shares.

Pair cross-power is `P(i+j)-P(i)-P(j)`. Full mixed power must equal the sum of
individual powers plus all pair cross-powers, within numerical tolerance. The
conditional error interaction `E(full)-E(without i)-E(without j)+E(without i,j)`
is also retained. Missing and excess magnitude discrepancy are reported separately.
Feature muting keeps the coupled mechanics active; it does not simulate removing
a soundpost, plate or aperture from the instrument.

Whole-phrase feature analysis mixes previously examined training and evaluation
material and is diagnostic only. Its weighting and boundary treatment differ from
the equal-note evaluation metric; their percentages must not be interchanged.
The search never uses the whole-phrase feature findings to change frozen winners.

## First results

`build/luthier-assembly-v1` and its report-only sidecar
`build/luthier-assembly-report-v2` are complete. The earlier report remains intact;
v2 adds the training-selected incumbent to the main audition without rescoring.

The current IIR assembly concentrates about **83% of its whole-phrase squared
error in 381–533 Hz**, almost entirely excess energy. The inherited body and
aperture output reinforce each other in those bands. Whole-phrase error is 94.18%
for that assembly; muting the inherited body reduces it to 53.47%, and muting
the aperture output reduces it to 63.48%. These are overlapping conditional
effects, not two independently attributable error percentages.

The phase-aligned default reduces whole-phrase magnitude error to 53.05%. In
that assembly, muting the inherited body changes it only to 52.92%, whereas
muting aperture output gives 44.43%. This makes aperture observation and overlap
with the inherited response useful next hypotheses. It does not establish that
the aperture's airflow model is wrong, or justify choosing a model using these
mixed-development diagnostics.

On the separately reported ten equal-weight development notes, percentile error
changes from 64.96% (IIR) to 56.73% (aligned), while the unchanged incumbent is
46.32%. Normalized shape error worsens from 34.00 to 38.82 under phase alignment;
the incumbent is 30.71. Reduced level-sensitive error therefore does not establish
better timbre. Neither 16-point observation grid beats the incumbent on training.
Both searches retain it. The best physical trial uses aligned assembly, back
weight 2 and aperture weight 0, but its training loss 0.17704 remains worse than
the incumbent's 0.15433. No model is promoted.

The approximately magnitude-matched crossover differs by at most 0.00516 in
linear magnitude over the full audio band. Default physical decomposition matches
the archived transfer to 4.45e-15. The full suite passes 855 tests with four skips,
including feature cancellation, excess-frequency accounting, physical observation
reconstruction and known-delay checks. The run uses 17 native executions against
its budget of 24, including 12 preparation/oracle executions.

The main audition is reference → contact-free incumbent → original IIR assembly
→ phase-aligned assembly,
with identical performance controls and common generated gain. The report's
observation-removal audition is reference → aligned default → without inherited
body output → without aperture output. Both are diagnostics, not selected models.
RMS-matched files are explicitly supplemental and do not affect scoring.

All original geometry, instrument identity, recording-chain and corpus-provenance
uncertainties remain. The physical model is still an authored flat coupon with a
simplified back and cavity, and the source/upper response remains inherited.
