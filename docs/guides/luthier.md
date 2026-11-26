# Luthier

Luthier is the name of Submediant's physical modeling and analysis pipeline.
Its first unified command surface reuses the existing injected services.

The [spectral-balance study](luthier-spectral-balance.md) compares fixed-body
diagnostic corrections, native excitation coefficients and fast-modulation
controls with frozen performance matching and percentile reporting.

The [offline violin candidate workflow](luthier-violin-candidates.md) fits
source-specific coefficients with shared physics, checks numerical convergence,
and exports unparented bundles that can render new phrases without the corpus.

```sh
python3 scripts/instrument_study.py luthier --help
python3 scripts/instrument_study.py luthier compare reference.wav candidate.wav other.wav --performance matched --output build/comparison-v1.json
python3 scripts/instrument_study.py luthier matched audit build/bowed-performance-matched-v1
python3 scripts/instrument_study.py luthier model --help
python3 scripts/instrument_study.py luthier bands --help
python3 scripts/instrument_study.py luthier residual --help
python3 scripts/instrument_study.py luthier timbre --help
```

`compare` accepts onset-aligned, equal-length mono PCM16 WAV at 24 kHz, up to
10 seconds. It fits one reference percentile schema, compares every candidate
under those exact edges, records file hashes and reports full-spectrum magnitude
error plus per-band errors and absolute power ratios. It performs no automatic
alignment or gain compensation. `--performance` explicitly distinguishes matched,
flat-counterfactual, percussive-decay and unmatched-diagnostic clips. This label is
caller supplied; use the registered `matched` lifecycle for audited control
provenance. Silent references fail rather than fabricate percentile boundaries.
`--legacy-absolute` adds the old fixed-band reports; it does not change the primary
metric. Outputs are exclusive-create; existing results cannot be overwritten.

`matched` exposes the existing register, controls, fit, analyze, report and audit
stages, with their existing contracts. `model` exposes physical-description and
optional-corpus candidate generation. `bands` exposes frozen-band removal studies;
`residual` exposes frequency diagnostics. `timbre` exposes attack/decay diagnostics
and historical ukulele/mallet backfills. Those backfills are NOT automatically
current-native instrument revalidation. Existing instrument_study commands remain
available for historical reproduction.

The three-stage bowed experiment is available under `experiments`:

```sh
python3 scripts/instrument_study.py luthier experiments register build/bowed-performance-matched-v1 build/bowed-texture-v1 build/luthier-bowed-experiments-v1
python3 scripts/instrument_study.py luthier experiments run build/luthier-bowed-experiments-v1
python3 scripts/instrument_study.py luthier experiments audit build/luthier-bowed-experiments-v1
```

Use a new directory. `run` freezes all three fits before opening their evaluation
stages. Individual `local-fit/local-evaluate`, `dynamic-fit/dynamic-evaluate`, and
`texture-fit/texture-evaluate` commands expose the stages. See the
[experiment guide](luthier-bowed-experiments.md) for their distinct objectives.
Accepted-native inventory, all-family revalidation and automatic enforcement of
performance provenance for generic clips remain outstanding. These experiments
produce opt-in candidates, not changes to production instruments.

The reporting migration does not change historical fitting objectives. Percentile
partitions concentrate resolution on useful reference energy; their score scale
is not interchangeable with fixed-band scores. Fine-spectrum error and full-range
coverage protect against within-band mismatch and model-only energy in quiet tails.
See [requirements](../requirements/luthier.md) and
[reference-energy bands](reference-energy-bands.md).

The full-spectrum magnitude error is relative to reference power and can exceed
100%; it is not a bounded percentage of instrument inaccuracy. Normalized shape
error is Hellinger distance scaled to 0–100 and is unavailable for a silent
candidate. Input/analyzer hashes in generic comparisons are not a complete
registered-study provenance manifest.

The Luthier skill passes structural validation. Its comparative behavioral
before/after/no-skill evaluation remains unverified; no quality improvement from
skill text alone is claimed.

For the isolated body-excitation cutoff test, use `luthier body-feed` and follow
[the body-feed protocol](luthier-body-feed.md).

See [Reduced violin body-response experiment](luthier-body-response.md) for the three-way performance-matched comparison, standalone candidate replay, and percentile-first results.

See [Hollow-body and recording-space hypotheses](luthier-hollow-body.md) for coupled-coordinate, direct-balance and separate room controls with continuous phrase auditions.

See [Violin buzz and contact-static isolation](luthier-buzz-isolation.md) for fixed-gain component toggles, training-only contact balance and sustained harmonic diagnostics.

See [geometry-derived coupled body experiments](luthier-geometry-body.md) for the contact-free plate/cavity/aperture study.

See [f-hole airflow and cut-plate mechanics](luthier-fholes.md) for mesh-checked physical diagnostics.

See [playable cut-plate bodies](luthier-cut-body.md) for coupled f-hole audio experiments.

See [body assembly and feature diagnostics](luthier-body-assembly.md) for phase and observation-path experiments.

See [body error landscapes](luthier-error-landscape.md) for registered factorial maps and fixed-slice exploration.

See [geometry and spatial-radiation studies](luthier-dimensions.md) for measured dimensional context, bounded geometry searches and mechanics/propagation diagnostics.

See [source-separated physical body inference](luthier-source-inference.md) for independent recording-source fits, targeted boundary tests and a same-metric real-reference benchmark.

See [broad separate-source mechanism investigations](luthier-broad-search.md) for excitation/body inventories, crossed confirmation and parameter sensitivity.

See [fixed-model wideband numerical checks](luthier-wideband-checks.md) for frequency-targeted reduction, direct finite-element references, and separated digital/radiation errors.

See [shared-model numerical refinement](luthier-numerical-fixes.md) for the spectral, mesh and implemented multirate checks.

See [fixed-boundary convergence and enriched rendering](luthier-fixed-boundary.md) for the geometry-controlled follow-up and resonance attribution.

See [violin crispness diagnostics](luthier-crispness.md) for separate sustained-brightness and onset-detail trials with level-matched listening ladders.

See [sustained harmonic detail](luthier-harmonic-detail.md) for upper-harmonic placement, concentration and motion diagnostics on frozen performance-matched comparisons.

See [harmonic balance and movement combination](luthier-harmonic-combo.md) for the reference-conditioned factorial listening experiment.

See [expressive violin reference versus combined harmonics](luthier-phrase-combo.md) for the continuous 22-second, two-version performance audition.

See [phrase window and movement comparison](luthier-phrase-windows.md) for fixed-support 85/43/21 ms window and balance-only controls.

See [source versus body with a frozen correction](luthier-source-body-phrase.md) for the expressive four-way pipeline isolation audition.

See [lower body modes and high-frequency compensation](luthier-body-poles.md) for the frozen-source nine-condition body-response study.

See [the provisional violin trio](luthier-violin-trio.md) for saved lower-body/brightness settings and the expressive Thread of Dusk transfer audition.

See [detailed viola and cello body fitting](luthier-family-body.md) for family-specific numerical qualification, fitted coefficients and the complete physical trio.
