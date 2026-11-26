# Broad separate-source mechanism investigations

This experimental Luthier workflow treats Iowa and TinySOL as separate provisional
instrument/recording hypotheses. It compares excitation changes, body changes,
and crossed combinations without modifying accepted instrument definitions.
Dataset identity does not identify a particular specimen, player, or microphone.

Use the existing prepared performance controls and converged nominal body:

```sh
OPENBLAS_NUM_THREADS=1 python3 scripts/instrument_study.py luthier broad-search register build/luthier-source-preparation-v1 build/luthier-source-inference-v2 build/bowed-performance-matched-v1 build/luthier-broad-search-v2
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 python3 scripts/instrument_study.py luthier broad-search run build/luthier-broad-search-v2
python3 scripts/instrument_study.py luthier broad-search audit build/luthier-broad-search-v2
```

Choose a new output directory for a new registration. Keep redirected live logs
outside the artifact directory. Completed results are hash-sealed; resumption
verifies completed shards and their dependencies. An interrupted unsealed shard
fails explicitly rather than silently becoming trusted. Code changes require a
new registration. The failed first pilot remains in `build/luthier-broad-search-v1`.

Individual stages are `tracks`, `cross`, `joint-sensitivity`, and `evaluate`.
The `run` command executes them in that order. It does not commit or promote models.

## Registered inventories

- Excitation: unchanged baseline plus 64 deterministic Sobol points for each of
  four independent stopped-length scaling switches: 257 candidates. Contact
  fraction 0.04–0.16, width fraction 0.002–0.018, rolloff 0.5–2, damping 0–0.008.
- Body: nominal top geometry and eight length/width/thickness corners, each with
  three back thicknesses, three rib depths, five post stiffnesses and five damping
  ratios: 2,025 configurations. Top lengths 340/370 mm, equivalent widths 150/180 mm,
  thicknesses 2.4/4 mm; nominal 355/160/2.8 mm. Back 2.5/3.5/5 mm; depth 25/30/35 mm;
  post stiffness 0/15k/60k/150k/300k N/m; damping ratios .01/.025/.04/.08/.15.
- Crossed confirmation: union of independent Iowa, TinySOL and pooled shortlists,
  with baseline retained; at most 25 excitation × 25 body combinations.

The first four ranked candidates are retained, followed by deterministic maximin
parameter-space diversity within an absolute +0.05 squared-Hellinger loss allowance,
up to eight per fit. This allowance is not a relative 5% improvement criterion.
All selections are frozen before nontraining scoring. The dataset split is by
pitch, with equal pitch weight and equal string weight within pitch.

## Controls and limitations

The first stage uses 27 previously examined exact pitch/string/ff pairs. Only four
training pairs and ten nontraining pairs have sufficient harmonic support inside
the current checked 30–900 Hz domain. They are not fresh validation. This broad
parameter inventory does not make sparse measurements uniquely identifying.

All candidates retain frozen reference-derived pitch/amplitude movement. Final
selected source laws also receive newly rendered flat counterfactuals. There are
no per-note fitted parameters or unrestricted source-specific EQ. Source spectra
remain prescribed modal excitation, not a solved friction model. The contact
scaling law assumes inverse speaking length with pitch, using recorded string
identity; physical bow distances have not been measured.

Body output consists solely of physical radiation. No inherited-body or audible
dry branch is mixed in. The model is a flat cut rectangular top, a single back
mode, coupled aperture/cavity/post, and point-volume free-field radiation. Arching,
complete bridge behavior, multiple back modes, boundary scattering and room/mic
response remain absent. Dimensions are effective hypotheses, not recovered facts.

Every body configuration is checked for reduction, mesh and quadrature agreement
in 30–900 Hz. The tolerances are 5%, 10%, and 5%, respectively. Full complex responses
at four fixed observers are checked; different patch counts are compared through
integrated top, back and aperture responses. Failures are preserved and stratified
by geometry, post stiffness and damping. Numerical exclusion is not acoustic
rejection. Nominal checks through 1,800 and 3,600 Hz are diagnostic only; convergence
cannot validate missing physical mechanisms at those frequencies.

The first mechanical group measures peak worker memory before choosing up to four
solver processes under a 64 GiB aggregate budget. BLAS threads remain one per worker.
Native source rendering and exact-for-the-reduced-model finite waveform convolution
are cached. Frozen final arms are checked against direct causal filtering.

## Reading the outputs

`frozen-tracks.json` records source-only/body-only fits, alternative shortlists,
contact-law sensitivity and numerical exclusions. `frozen-cross.json` records joint
fits before any nontraining score. `evaluation.json` compares baseline, independent
tracks and crossed fits on both target sources, with matched and flat performance.

Primary detailed reports in `diagnostics.json` use the frozen training-reference
percentile partition and shared attack/partial diagnostics. Full-band values above
900 Hz remain extrapolation diagnostics and do not influence model selection.
No recording-gain calibration is fitted: raw powers and magnitude discrepancies
are uncalibrated. Shared PCM headroom preserves the relative reference/model gain.

`training-sensitivity.json` and `joint-sensitivity.json` report local feature
derivatives, singular values and column correlations. The joint audit covers four
excitation parameters plus back thickness, rib depth, post stiffness and body
damping at nominal and frozen winners. Top geometry remains a discrete alternative.
The relative rank threshold 0.001 is descriptive, not statistical confidence;
perturbed audit bodies are not independently accepted/converged candidates.

Licensing, corpus provenance and unknown measurement/recording conditions are
retained in the registered protocol. No corpus recordings are redistributed.

## First completed run: broad-search-v2

The run admitted 1,418 body configurations and preserved 607 numerical exclusions.
The shortlist union produced 600 crossed combinations. It used 2,648 native source
renders, about 508 MiB of study artifacts, and four mechanical workers after a
1.86 GB pilot peak-memory measurement. All artifact hashes passed; maximum
cached/direct waveform difference across final-arm checks was 3.061e-14.

In the registered 30–900 Hz objective, the pooled crossed fit reduced nontraining
distance from 34.15 to 22.36 on Iowa and 31.71 to 17.85 on TinySOL. It improved six
of ten paired observations for each source. The comparable real-reference distance
was 17.25; this is a benchmark, not a universal error floor. The pooled body-only
fit scored 23.04 / 16.94, so added excitation flexibility did not uniformly improve
generalization. The Iowa-only crossed winner scored 13.16 on its training set but
35.76 on nontraining Iowa, slightly worse than baseline. The TinySOL-only crossed
winner scored 19.55 on nontraining TinySOL and transferred to Iowa at 28.26.

Full-range percentile shape diagnostics for the pooled crossed fit were 30.29 on
Iowa and 41.65 on TinySOL. These use a different partition/domain from the fitting
objective and are not directly comparable to those scores. They do not establish
full-band improvement over baseline; high-frequency body behavior remains
unsupported. Output levels were not calibrated.

The eight-parameter conditional sensitivity audit had numerical rank six at the
declared relative 0.001 threshold for both sources at all four audited settings.
Baseline contact-width and excitation-damping effect vectors had cosine similarity
above 0.9999997. Several parameters remain at or near inventory boundaries; local
probes there are clipped/asymmetric or one-sided, not centered uncertainty estimates.
These fits do not identify individual physical properties.

Nominal numerical extensions failed the existing gates: at 1,800 Hz reduction
error was 10.53% and patch error 8.40%; at 3,600 Hz those were 16.56% and 21.41%.
Higher harmonics could distinguish contact parameters, but the physical response
needs further numerical and structural work before those harmonics guide body
fitting. Retain the separate-source hypotheses and the pooled control; the data
do not support discarding either approach.

The report command preserves the completed study and writes separate artifacts:

```sh
OPENBLAS_NUM_THREADS=1 /Users/richard/dev/submediant/.venv/bin/python scripts/luthier_broad_report.py run build/luthier-broad-search-v2 build/luthier-broad-search-report-v4
```

The final repository check passed 870 tests with four skips. No accepted instrument
was changed, committed, or promoted by this experiment.

The final report also repeats G3 with eight supplementary native source renders,
without changing the frozen candidates. The TinySOL-trained crossed fit reduces
G3 low-band distance from 59.67 to 8.73 on Iowa and 66.76 to 14.90 on TinySOL.
Its second-harmonic share is about 79.4% for both performances, compared with
74.3% / 68.5% in the references and 4.8% / 4.3% in the nominal body baseline.
The motivating low-band imbalance is substantially improved, but the overshoot,
remaining partial differences and unsupported higher band prevent a claim of
complete timbre recovery. This diagnostic does not select a different winner.
