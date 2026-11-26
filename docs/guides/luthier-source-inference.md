# Source-separated physical body inference

Use `luthier source-inference` to compare a bounded bank of physical body hypotheses against Iowa and TinySOL violin recordings independently, with a pooled fit and a compatible real-versus-real benchmark. Only physical radiation reaches the modeled output. The inherited body and audible dry excitation are excluded; the same fixed excitation law feeds every candidate.

This is an exploratory inverse-model study, not a reconstruction of verified violin specimens or performers. Recording-source labels do not identify a unique instrument or player. Geometry, material, excitation and recording effects can compensate for each other. The present flat-body model is numerically checked over 30–900 Hz; no full-band replacement or production promotion follows from this study.

## Commands

```sh
python3 scripts/instrument_study.py luthier source-inference --help
OPENBLAS_NUM_THREADS=1 python3 scripts/instrument_study.py luthier source-inference prepare build/bowed-performance-matched-v1 build/bowed-matched-reference-v1 build/luthier-source-preparation-new
python3 scripts/instrument_study.py luthier source-inference register build/luthier-source-preparation-new build/luthier-dimensions-v2 build/luthier-source-inference-new
OPENBLAS_NUM_THREADS=1 python3 scripts/instrument_study.py luthier source-inference run build/luthier-source-inference-new
python3 scripts/instrument_study.py luthier source-inference audit build/luthier-source-inference-new
```

Always choose new output directories. `compile`, `fit`, `evaluate` and `deliver` are available separately. Preparation freezes waveform/control/input hashes and a source archive. Registration fixes the candidate bank, objective, numerical gates, calibration, budgets and stop conditions. All three selections freeze before nontraining scoring. Failures remain artifacts; there is no automatic range expansion.

## Cohort and performance preparation

The first prepared cohort is `build/luthier-source-preparation-v1`: 27 exact violin pitch/string/ff pairs, with unprocessed TinySOL recordings and nominal pitch at most E5. This yields 54 one-second onset-aligned recordings. The existing split gives nine training pairs, seven development pairs and eleven evaluation-role pairs, with disjoint training/nontraining pitches. All have been examined in earlier studies; “evaluation” is an inherited role name, not fresh evidence.

Preparation reuses the frozen reference-derived pitch and amplitude controls. Tracking/fallback status remains attached to each pair. It renders the same baseline source law with matched and flat controls for every recording, plus an exact-repeat check: 109 native renders, bounded at 110. Only `pitched * definition.level` supplies the physical excitation. Native body/contact output is retained solely as a diagnostic incumbent.

Geometry selection requires at least two resolved harmonics, each carrying at least 1% of in-band power in both real references. This is a declared information threshold, not a measured noise floor. The first preparation retains four informative training pairs at pitches A3, C4, E-flat4 and F-sharp4, and ten informative nontraining pairs. The other seventeen pairs remain in level-response, percentile and listening diagnostics. Four training pairs cannot uniquely identify five geometric dimensions; this run compares eighteen hypotheses.

## Objective and benchmark

The versioned fitting objective is normalized harmonic-envelope Hellinger distance over 30–900 Hz. It uses the existing 8192-point symmetric Hann sustained spectrum, averaged over five complete windows inside 200–900 ms. Relative harmonic windows are defined jointly from both real references' observed F0 ranges, with a two-FFT-bin resolution margin. Windows must be non-overlapping and fully inside the checked frequency band. The same relative windows are converted to each reference's frequency scale and used for every model comparison. All remaining in-band energy is retained in a residual bucket.

Each eligible pair and each of four fixed observer scenarios receives equal weight. Iowa, TinySOL and pooled fits select independently from the same bank. Zero-energy predictions receive maximal mismatch; silent references fail explicitly. Model-derived masks or candidate-dependent note exclusions are not permitted.

Real-versus-real distances use exactly the same windows, eligibility and metric. They are a descriptive adequacy benchmark, not an irreducible floor. They still include differences in performance, specimen, recording chain and residual tracking. The historical full-band harmonic-share distance of 43.33 is not imported as a threshold. Fine-PSD comparisons remain essential to expose differences hidden inside harmonic envelopes.

Primary diagnostic reports use the shared reference-energy percentile analyzer over full DC–Nyquist, with one frozen schema derived from the normalized training-reference spectra of both sources. They retain within-band discrepancy, raw power ratios and model-only energy. They also include shared onset brightness, attack energy and harmonic-band decay diagnostics. Fixed nominal-frequency diagnostic bands do not perfectly track vibrato; one-second bowed observations do not establish free decay or body T60.

## Physical hypotheses and checks

The bank contains the previous nominal geometry and no-inherited-body boundary winner, inward controls, two upper values for width/top/back/depth, inward/outward length controls, and two combined upper corners. The outward limits are equivalent rectangular width 200 mm, uniform top thickness 4.0 mm, uniform back thickness 5.0 mm, rib depth 34 mm and body length 370 mm. These are stress tests of the reduced parameterization, not newly measured manufacturer specifications. The exact eighteen configurations are in the registered protocol.

All candidates retain the same flat cut-plate mechanics, single back mode, fixed material, damping, soundpost, aperture contour, bridge placement and four one-metre receiver scenarios. No favorable microphone direction is selected. Each candidate must pass twelve/sixteen-level reduction (5%), 1.8/1.35 mm mesh (10%) and sixteen/sixty-four-patch quadrature (5%) checks over 30–900 Hz. Failures are recorded and excluded; the nominal model must pass. These tolerances are numerical checks, not statistical uncertainty intervals.

The reusable cached renderer precomputes the exact bounded linear transfer, including fractional propagation and the common causal delay. It uses the same tail-padding rule as the spatial renderer. Tests and selected real-source renders compare the cache with both existing FFT rendering and direct causal convolution. No convolution state resets occur inside the one-second note.

## Recording-level calibration and transfer

After shape selection, each selected geometry receives one positive training-derived scalar per target recording source. It equates aggregate training in-band energy across all nine training pairs and the four receiver scenarios. The declared bounds are 0.01–100; ideal and applied values remain visible. There is no per-note, per-direction or frequency-dependent calibration.

Cross-source comparisons distinguish transferring geometry with the target source's training calibration from transferring both geometry and the original source's gain. The latter includes recording-level differences. A separate TinySOL-to-Iowa recording scalar is derived only from paired training reference powers, with raw and calibrated reference reports both retained. None of these scalars is a recovered wood property or a calibrated bow force.

All diagnostic waveforms share one final headroom factor solely to satisfy normalized-float bounds. Listening has a separate common headroom factor calculated from the actual low-passed clips, so unvalidated upper-frequency peaks do not reduce listening level. Listening clips apply the same aligned 700 Hz low-pass to reference, incumbent and every physical output. Each comparison plays reference, incumbent, independently fitted physical body, other-source geometry with target gain, then flat physical rendering. These are low-band auditions. The model's full-band output outside 900 Hz is diagnostic extrapolation, not validated radiation.

## Outputs and limitations

`source-inference-report.html` links the boundary plot, frozen parameters/calibrations, numerical gates, percentile/timbre diagnostics, protocol and listening clips. `training.npz` and `nontraining.npz` retain per-geometry, pair, source and direction scores/powers/peaks. `evaluation.json` compares independent and pooled fits with the same-metric reference benchmark and the dry-excitation/incumbent controls under that objective. It retains per-pair outcomes, not just aggregates. `cohort.json` retains harmonic counts, residual shares, in-band retained energy and tracking status. `reference-diagnostics.json` retains raw and training-level-calibrated real-reference comparisons.

The first registered attempt, `build/luthier-source-inference-v1`, stopped before fitting because the largest combined corner exceeded the solver's 120,000-degree-of-freedom budget at the fixed fine mesh. That attempt remains preserved. The corrected v2 attempt preflights the same limit and records unsupported candidates as exclusions; it does not coarsen their meshes or increase the solver's limit. Numerical-budget exclusions are not evidence that a geometry is acoustically poor.

The Iowa permission evidence and TinySOL CC BY 4.0 provenance are inherited from the existing corpus inventory; raw samples are not redistributed. Actual dimensions, wood properties, pressure, bow position, room and microphone response remain unknown. TinySOL instance metadata describes played string rather than verified specimen identity. Stereo averaging and one-second observation support follow the existing preparation and remain recording confounds. This first experiment covers ff recordings only; it does not validate dynamic response or predict an unheard performance from measured force controls.

The appropriate next decision is whether a boundary direction consistently improves both sources and survives nontraining comparison. A winner at an extreme does not automatically justify another larger grid, and a low score does not uniquely recover its dimensions. Improve unsupported physics or collect more informative observations when the bank fails to explain the residuals.

## Completed first comparison: 2026-11-25

`build/luthier-source-inference-v2` completed with seventeen numerically supported hypotheses. The eighteenth, the 370 by 200 mm combined upper corner, requires 124,200 degrees of freedom and was excluded by the existing 120,000 limit. It was not rejected as acoustically poor or physically implausible. The failed v1 attempt remains preserved.

Iowa selected the 355 by 180 mm effective rectangle with uniform top thickness 4.0 mm, back 4.2 mm and depth 30 mm. TinySOL and the pooled fit selected the nominal 355 by 160 mm rectangle, top 2.8 mm, back 3.5 mm and depth 30 mm. These are conditional reduced-model configurations, not estimated measurements established for either recorded violin.

On four informative training pairs, the real-reference distance is 24.84. Iowa's independent physical fit scores 23.62 versus dry excitation 30.83; TinySOL scores 22.27 versus dry 31.04. Both training fits fall below that descriptive reference benchmark.

On ten informative nontraining pairs, the real-reference distance is 17.47. Iowa's physical fit scores 21.73, dry 23.86 and incumbent 22.77. TinySOL's physical fit scores 27.42, dry 18.30 and incumbent 19.03. Iowa improves over dry on six of ten pairs and falls below the paired real-reference distance on five; TinySOL improves over dry on only one and falls below its paired reference distance on three. These are the new low-band harmonic-envelope distances, not percentages of physical inaccuracy or the previous full-spectrum objective.

Transferring Iowa's geometry to TinySOL scores 24.58, better than TinySOL's own training winner but still worse than dry excitation. Transferring TinySOL's geometry to Iowa scores 31.89. This does not authorize changing frozen selections after inspecting nontraining evidence. The pooled geometry is the TinySOL nominal choice and does not solve the source difference.

No calibration hit its bounds. The nominal body's recording scalars are 5.719 for Iowa and 3.250 for TinySOL; the thick-top body's scalars are 9.790 and 5.633. The training-derived TinySOL-to-Iowa reference-level scalar is 1.452. These absorb arbitrary excitation/recording scale and are not material properties. Cache-versus-existing rendering differences are below 2.5e-17, and direct-convolution differences below 2.3e-15. The final repository check ran 866 tests successfully, with four skipped.

## Stability and the shared lowest-note mismatch

Run the independent report with the project Python environment:

```sh
OPENBLAS_NUM_THREADS=1 python scripts/luthier_source_inference_report.py build/luthier-source-inference-v2 build/luthier-source-inference-summary-new
```

The completed `build/luthier-source-inference-summary-v2` preserves a post-hoc leave-one-training-pair-out rank study without altering the selected models. Iowa keeps its thick top in three of four folds; omitting E-flat4 selects width 200 mm and then performs poorly on the omitted note. TinySOL keeps nominal geometry in two folds and selects two different alternatives in the others. Four training pairs are too sparse for a broad physical inversion.

The same report analyzes G3, the lowest informative nontraining pair, with the exact frozen objective masks. In-band reference power is concentrated in H2 near 393 Hz: 74.32% for Iowa and 68.48% for TinySOL. Their H1 shares are only 0.36% and 2.96%. The common dry source instead has approximately 60.6% H1 and 22.9% H2 for both matched performances. Iowa's physical output redistributes this to roughly 31.9% H1, 23.8% H2 and 32.3% H3. TinySOL's physical output puts 86.0% in H3 near 590 Hz and only 4.3% in H2. These are shares inside 30–900 Hz, averaged over the four modeled observer scenarios, not full-band energy fractions.

This exposes a common spectral-balance mismatch rather than merely a difference between the real instruments. The body is receiving an excitation with too much fundamental relative to these observed outputs, and its transfer does not produce the required H2-dominant result. The decomposition does not uniquely determine whether the reference difference originates in bow/string excitation, body mechanics, radiation, or recording. Point-frequency transfer samples are supplementary; they do not capture the full vibrato/finite-window response.

Another broad expansion is not supported by this run. The next bounded study should examine the shared G3 harmonic imbalance and its consistency across nearby notes, separating excitation from physical transfer. More informative training pitches and better-supported physical structure are preferable to adding geometric degrees of freedom. The existing instrument remains unchanged; neither source fit has met the nontraining real-reference benchmark.
