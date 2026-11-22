# Effective marimba geometry optimization

This exploratory experiment uses recordings already examined in the first
marimba transfer trial. It is not a new held-out test. The goal is a constrained
bar shape whose resonances match selected acoustic peaks, not recovery of the
unknown sampled instrument's dimensions.

## Physical approximation

Use a free–free Euler–Bernoulli beam with rectangular local cross sections,
constant width, and a smooth symmetric central undercut. Cubic Hermite beam
elements use bending stiffness and consistent mass, following the standard
formulation in [Gavin, Structural Element Stiffness, Mass and Damping Matrices,
§3.6](https://people.duke.edu/~hpgavin/StructuralDynamics/StructuralElements.pdf).
This is an independently implemented numerical approximation; it omits shear,
rotary inertia, torsion, supports, radiation, material anisotropy and tubes.

[Beaton and Scavone's marimba measurements](https://pub.dega-akustik.de/ISMA2019/data/articles/000040.pdf)
motivate investigating undercut shape and flexural-mode ratios, while also
warning that different geometries can yield similar tuned frequencies and that
untuned modes can lie nearby. Audio peaks alone do not establish mode shape.

Shape fitting must be separated from overall frequency scaling. In this beam
approximation, scaling thickness, length or specific stiffness can compensate:
frequency scales as thickness × sqrt(E/density) / length². Width cancels for
constant-width bending. Report normalized undercut parameters first; any metric
dimensions require an explicit arbitrary reference scale, not a material estimate.

## Peak assignment

Record all qualified early and later spectral peaks, including competing peaks.
The initial inventory contains prominent components around 3, 5 and 7 times the
fundamental. They must not automatically be assigned to consecutive bending
modes. Any near-4× and near-10× assignments are conditional on the tuned-bar
hypothesis, rather than independent confirmation of it. Missing or ambiguous
peaks must remain explicit. A very small frequency-fit residual cannot validate
an assignment or establish acoustic realism by itself.

## Evidence preservation

The previous `build/marimba-transfer-v1` freeze, evaluation and source archive
remain untouched. New code and diagnostic output belong to the separate
`marimba-geometry` command. The original bounded cosine-squared experiment is
preserved in `build/marimba-geometry-v1`; the expanded contour search is in
`build/marimba-geometry-v2`. Both retain source archives. The earlier
live-source check will correctly reject changed source dependencies; its exact
archived source remains available. No production instrument, pinned response or
VM behavior changes as part of this optimization.

## Experiment and results

Seven of 24 previously examined notes (MIDI 48, 49, 50, 51, 52, 54, 55)
have persistent, sufficiently separated candidate peaks in all three prior
windows. The other 17 remain insufficient or ambiguous. Assignment windows are
within 50 cents of the fundamental, 3.6–4.4 times it, and 9–11 times it.
Peak persistence is checked in overlapping 10–150 ms and 40–300 ms windows;
these are not independent measurements. A 2 Hz minimum perturbation allowance
is heuristic, not a confidence interval.

The original cosine-squared undercut, with depth bounded to 0–0.8 of outer
thickness and span bounded to 0.2–0.9 of length, hit its upper span bound for
every note and missed selected upper ratios by 43–78 cents. This rejects that
bounded family for these assignments, not every possible cosine contour.

The expanded family adds a flat central fraction q of the undercut with smooth
cosine-squared shoulders. Search q = 0, 0.25, 0.5 and 0.7 separately, optimizing
depth and span with nine initializations per family. Fit at 32 elements, refine
up to three distinct minima at 64, then verify at 128. Integrate new-family
contour joins explicitly; retain the q = 0 numerical path for exact regression.
Refinement selects minima in increasing RMS-residual order, treating normalized
parameter coordinates within Euclidean distance 0.005 as the same minimum.
This bounded search reports minima found, not every possible solution.
All fits preserve free rigid motion without endpoint clamps.

Every nonzero-q family fits all seven notes and passes mesh checks. Maximum
verified upper-ratio residual is below 0.004 cents for q = 0.25, 0.014 cents for
q = 0.5 and 0.077 cents for q = 0.7. These tiny optimization residuals are much
smaller than measurement uncertainty and do not imply corresponding acoustic
precision. The original-family numerical results reproduce exactly.

Choose the smallest searched q with a converged, mesh-qualified fit within
10 cents as the displayed representative. This threshold is a reporting policy,
not measurement uncertainty. At q = 0.25, individual depths are 0.579–0.594 and
spans 0.629–0.654. A single shared shape has depth 0.584616 and span 0.638024,
with approximately 3.47 cents RMS and 8.25 cents maximum error across all seven
notes. This is descriptive evidence for shared shape, not held-out prediction.

All three flat fractions fit despite different depths/spans: shape is not
uniquely identified. Each family retains Jacobian singular values and step-size
sensitivity, convergence and boundary contacts, all starts and refined minima
found. The displayed family additionally records eight correlated frequency
perturbation corners and three arbitrary metric scaling examples. These are
local sensitivity probes, not exhaustive uncertainty ranges. Width, material,
actual dimensions, mode identity and tube coupling remain unidentified. Dataset
terms remain as documented in the first transfer study; no samples are packaged.

## Commands and listening artifact

Run from the worktree with the shared numerical environment selected by the
driver. `fit` refuses to overwrite an existing result:

```sh
python3 scripts/instrument_study.py marimba-geometry inspect
python3 scripts/instrument_study.py marimba-geometry fit
python3 scripts/report_marimba_geometry.py archive build/marimba-geometry-v2
python3 scripts/report_marimba_geometry.py summary build/marimba-geometry-v2
python3 scripts/report_marimba_geometry.py verify build/marimba-geometry-v2
python3 scripts/instrument_study.py marimba-geometry audition
python3 scripts/instrument_study.py check
python3 scripts/instrument_study.py equipment check
```

`geometry.wav` substitutes geometry-derived upper frequencies into the earlier
tuned response; `fixed-ratios.wav` keeps its 1:4:10 prior. They share fundamentals,
score, gain, contact and decays without normalization. This is a controlled
frequency substitution, not a waveform refit. Geometry WAV SHA-256:
`2ece0880edc39c296f9aa1f3ff5a1d621fd84d5ec2bdad9d95106f14160b4ddc`.

The next acoustic experiment can hold a selected geometry family fixed and fit
contact, participation and decay against the existing absolute/relative band
and temporal diagnostics. Additional unseen recordings would be needed for a
fresh generalization test. Strong unexplained resonances should guide additional
physics hypotheses rather than be silently relabeled as bending modes.

Validation completed: 474 tests ran successfully (four FFmpeg-dependent tests
skipped), both native xylophone WAV/render pins remained exact, and repeated
geometry auditions produced identical WAV hashes. Independent architectural
review found no blocking issue within this exploratory scope.
