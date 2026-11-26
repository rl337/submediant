# Geometry and spatial-radiation study

`luthier dimensions` searches a bounded, five-dimensional geometry grid while preserving the reference-derived pitch and amplitude performance, excitation, material constants, damping law, soundpost stiffness and pressure calibration. It is an offline research adapter. Accepted instruments and the native VM's modal limits remain unchanged.

## Measured context

The versioned catalogue in `examples/instruments/violin-dimension-references.json` contains seven documented instruments: five Metropolitan Museum records and the Betts Stradivari and Kreisler Guarneri examined by Roger Hargrave. Source-locator corrections are retained separately in `examples/instruments/violin-dimension-reference-errata.json` so registered catalogue hashes remain reproducible. Reported body lengths span 342–362 mm; reported lower-bout widths span 189–210.5 mm; the available rib measurements span 28–32 mm.

Sources are the [Metropolitan Museum catalogue](https://libmma.contentdm.oclc.org/digital/api/collection/p16028coll12/id/14132/download), [Betts examination](https://www.roger-hargrave.de/PDF/Artikel/Strad/Artikel_1989_05_Stradivari_Antonio_Betts_PDF.pdf) and [Kreisler examination](https://roger-hargrave.de/PDF/Artikel/Strad/Artikel_1988_05_Del_Gesu_Guarneri_Kreisler_PDF.pdf). The Kreisler measurement table is PDF page 5 (printed page 43); the first catalogue's page-4 locator requires that correction, but its numerical measurements are unchanged.

These are partial geometric anchors, not observed points on an acoustic-quality surface. No paired recordings or quality measurements are available for them in this study. Price is not a fitting label or weight. A museum collection is also not a representative sample of inexpensive contemporary instruments.

Over-arch and unspecified-path body lengths are retained with their conventions. Lower-bout width is not substituted for equivalent rectangular width. Published edge thickness is not uniform plate thickness. Missing thickness, arching and other measurements remain null rather than being imputed as measured values.

## Search and selection

The grid has three values for each of five axes:

- Body length: 340, 355, 370 mm, bracketing the documented lengths with allowance for conventions.
- Equivalent rectangular width: 140, 160, 180 mm, an authored model hypothesis.
- Uniform top thickness: 2.2, 2.8, 3.4 mm, an authored model hypothesis.
- Uniform back thickness: 2.8, 3.5, 4.2 mm, an authored model hypothesis.
- Rib depth: 28, 30, 32 mm, covering the reported rib heights.

This produces 243 geometries. Each combines inherited-body coefficient zero or one with physical-body gain 0.125 or 0.5, through the same aligned 700 Hz low-pass. Each assembly is evaluated at front, back, side and oblique receivers at one metre. Selection averages squared error equally across those four fixed scenarios; it does not choose a favorable microphone or claim a uniform solid-angle average. Compact radiation is an additional report-only observer. With incumbent and direct-only controls, there are 4,862 scored assemblies per partition.

Fourteen training notes select the candidate before ten development notes are evaluated. These notes come from one previously examined URMP violin performance; they are not fresh validation. The objective remains the frozen reference-only energy-percentile partition and complete DC–Nyquist spectral discrepancy used by the parent landscape study. Power, shape, missing/excess energy and per-note losses are retained. No per-geometry level fitting is allowed.

Candidates must satisfy waveform bounds, a refined full-band complete-transfer cap of eight at every spatial receiver, and finalist reduction/mesh/patch checks. At most three distinct geometries receive finalist checks; the remainder of the grid is exploratory, not numerically certified. The incumbent and direct-only controls remain eligible. Nothing is automatically promoted.

## Physics and numerical scope

The top is a flat rectangular cut plate, the back a single sine mode, joined by the existing energy-derived soundpost and cavity network. Length, width and thickness change stiffness, mass and integrated volume motion; depth changes cavity volume and surface separation. Finite-wall aperture conductivity follows top thickness. F-hole contour, absolute placement, material and post parameters remain fixed. Real arching, outline, ribs, bassbar, bridge flexibility and string/body feedback are absent.

Spatial radiation uses sixteen integrated top patches, sixteen back patches and two aperture point volumes. Their free-space spherical Green functions carry inverse-distance amplitude and retarded phase. This is a point-volume quadrature approximation, not a boundary-element solution: baffling, scattering and acoustic loading feedback are omitted. A common 64-frame causal delay supports relative positive and negative flight times and is removed consistently after rendering. A normalized 129-tap Kaiser-windowed sinc implements each fractional delay.

The first pilot (`build/luthier-dimensions-v1`) failed because the old six/eight-level reduction did not converge at these larger geometries. Its artifacts are preserved. The second pilot uses an isolated offline reduction with twelve/sixteen levels, up to 48 top states plus back and air states. It does not relax the native compiler limit. Mesh spacings are 1.8 and 1.35 mm; actual discretization and cut areas are recorded. All eleven nominal/one-axis-extreme cases must pass before fitting.

In v2 the worst regional reduction discrepancy is 0.481%, spatial mesh discrepancy 6.040%, and sixteen/sixty-four-patch discrepancy 1.390%, over 30–900 Hz. These are transfer-convergence checks, not uncertainty intervals for recording error. Close rankings remain unresolved when numerical/model sensitivity could be comparable. Physics fidelity above that mechanical check band is not established, even though full-band output error and transfer bounds are retained.

## Reproduction and artifacts

```sh
python3 scripts/instrument_study.py luthier dimensions register build/luthier-landscape-v1 build/luthier-dimensions-new
OPENBLAS_NUM_THREADS=1 python3 scripts/instrument_study.py luthier dimensions run build/luthier-dimensions-new
python3 scripts/instrument_study.py luthier dimensions audit build/luthier-dimensions-new
```

`pilot`, `fit`, `evaluate`, `deliver` and `report` are also available separately. Always use a new output directory. Source archives, input/control hashes, attempt markers, frozen selection and completion manifests preserve the lifecycle. Avoid changing pinned source files during a run.

`matrix.csv` contains all 972 geometry/mix rows with scenario-mean training/development errors, worst-direction error, direction spread and paired compact scores. The HTML report contains dimensional anchors and error profiles. `selected-details.json` contains shared percentile reports for every selected note/direction. Listening clips share one headroom gain, and `comparison.wav` plays reference, incumbent, selected front and selected side. `flat-front.wav` is the nonexpressive counterfactual. Direct convolution versus FFT and two identical native renders check numerical/deterministic execution.

For independent report-only decomposition and shared timbre diagnostics, using the project's Python environment:

```sh
OPENBLAS_NUM_THREADS=1 python scripts/luthier_dimension_findings.py build/luthier-dimensions-new build/luthier-dimension-findings-new
```

The sidecar pins its inputs and copies its source. It separates changed mechanics/regional motion from changed propagation positions at nominal and one-axis extremes. Those hybrids are diagnostic interventions, not constructed violins; changes are relative complex-transfer differences, not additive recording errors. It also reports the training-only near-optimal region at a fixed assembly, per-note development changes, fractional-delay accuracy against ideal propagation, and the shared onset brightness/attack/harmonic-band diagnostics. Sustained or re-excited note clips do not establish free body decay or T60.

## Unresolved evidence

The reference instrument's dimensions, maker, bow force, microphone position, room and recording chain are unknown. Supported reference pitch/AM controls are frozen; inferred geometry remains a hypothesis. URMP license metadata is inherited, but the local archive has not been byte-authenticated against the published distribution. Museum measurements do not identify the recorded instrument. A low-error region here is conditional on the simplified model and this recording, not a universal violin-maker optimum.

## Completed experiment and amended goal: 2026-11-25

The completed `build/luthier-dimensions-v2` study selected geometry 159: length 355 mm, equivalent width 180 mm, uniform top 3.4 mm, back 4.2 mm and depth 28 mm. It retained the inherited body and added physical gain 0.125. Training error fell from 41.0486 to 40.6081, but development error rose from 46.3161 to 47.0570. Four development notes improved and six regressed. This does not support promotion.

At that fixed assembly, 124 of 243 geometries fall within 5% relative squared training loss of the winner. The neighborhood spans every axis's full search range, and the winner reaches width/thickness boundaries. This is a broad, poorly identifying region, not evidence of a narrow violin-maker solution surface. Mechanics/regional volume changes dominate propagation-position changes at the one-axis pilot extremes; these transfer comparisons are separate from recording error.

The independent `build/luthier-dimensions-findings-v2` report checks all realized propagation delays plus a quarter-sample grid. Maximum sampled complex error against ideal delay over 0–900 Hz is 5.789e-6 (0.000579%). For the frozen hybrid, coarse/fine mesh training scores are 40.6058/40.6081 and development scores 47.0586/47.0570. That specific score comparison is much less sensitive than the transfer norm differences; it is not a global confidence interval. The sidecar also contains shared onset, attack-energy and harmonic-band diagnostics for all 24 selected notes and four receiver scenarios.

The user then clarified that physical parameterization should succeed without mixing in the old body. A separate, archived amendment preserves the original experiment and selects only the no-inherited-body candidates using training data. The rule was frozen before opening development scores, although the original all-grid development computation had completed. This is an explicitly amended scientific goal, not the original preregistered primary result.

```sh
python scripts/luthier_dimensions_replacement.py register build/luthier-dimensions-v2 build/luthier-dimensions-replacement-new
OPENBLAS_NUM_THREADS=1 python scripts/luthier_dimensions_replacement.py fit build/luthier-dimensions-replacement-new
OPENBLAS_NUM_THREADS=1 python scripts/luthier_dimensions_replacement.py deliver build/luthier-dimensions-replacement-new
python scripts/luthier_dimensions_replacement.py audit build/luthier-dimensions-replacement-new
```

Use the project Python environment. The parent must have completed delivery before the supplement's delivery. The completed amendment is `build/luthier-dimensions-replacement-v1`.

Its frozen winner is geometry 160, the same dimensions except 30 mm depth, physical gain 0.5 and inherited-body coefficient zero. Training error is 43.0463; development error is 51.2258, compared with 46.3161 for the incumbent and 47.9493 for direct-only. All ten development notes regress against the incumbent. The four directional errors are 51.7253, 51.3800, 50.4346 and 51.3545. The candidate passed the original numerical gates and independently reproduced the cached spectral scores; FFT/direct render differences are below 5.9e-16, and two native renders match exactly.

The replacement winner's own coupled-network gates were recomputed, including its changed cavity depth: reduction discrepancy 0.000922%, mesh 2.907% and patch quadrature 0.972%, with refined complete-transfer peaks below 1.55. At fixed physical gain 0.5, twelve no-inherited-body geometries are within 5% squared training loss of that slice's best, compared with thirteen when the inherited body is retained. At gain 0.125 those counts are 102 and 124 respectively. Thus low physical gain strongly reduces geometric discrimination; the 124-to-12 contrast between selected assemblies must not be attributed solely to removing the inherited body. The twelve replacement configurations all use width 180 mm and top thickness 3.4 mm, at the bounds of this coarse search; they do not establish an interior optimum or acoustically successful instruments.

The replacement signal path is still `direct excitation + 0.5 * alignedLowpass700(physical radiation)`. It removes the inherited body but does not make all output physically radiated. Two bounded diagnostic stems additionally remove direct output, using nominal and frozen-winner geometry without fitting. The selected isolated radiation has full-band development error 88.5745 and 0–700 Hz error 81.1768; nominal gives 82.6994 and 72.2671. These are fixed-calibration diagnostics. Missing upper bandwidth is deliberate, and the low-band discrepancy still conflates level and spectral shape; these figures do not identify a uniquely wrong physical component.

The supplement's common-gain comparison plays reference, incumbent, direct-only, no-inherited-body front, then isolated selected radiation. It includes all four directions, the nominal isolated stem, a flat counterfactual and per-note percentile reports. No listening gain is added to isolated radiation. No accepted instrument changes.

`scripts/luthier_dimensions_summary.py ORIGINAL REPLACEMENT OUTPUT` generates pinned, report-only no-inherited-body profiles and level/shape summaries. The completed `build/luthier-dimensions-summary-v1` uses archived powers and squared magnitude discrepancy to derive the exact full-FFT Hellinger shape distance, with no gain fitted to audio. Development median power ratios are 0.995 for the incumbent, 1.035 for replacement front and 0.0400 for selected isolated radiation. Corresponding equal-note RMS shape distances are 32.49, 34.78 and 53.33. The isolated output's error includes both low power and spectral mismatch; its shape score still includes deliberately missing upper bandwidth. This full-FFT shape metric is not the historical harmonic-share benchmark.

## Adequacy relative to real instruments

The intended success criterion is a physically meaningful signal path whose mismatch is comparable with real-performance variability, without persistent feature defects. A tiny advantage for a hybrid does not establish successful physical replacement. Real-versus-real differences are a benchmark distribution, not an irreducible universal floor; they depend on register, dynamics, specimen, player, performance preparation and recording chain.

The earlier [matched-reference analysis](bowed-resonance-diagnostics.md#reference-to-reference-control) found a median harmonic-share Hellinger distance of 43.33 across 41 exact pitch/string/ff Iowa–TinySOL violin pairs. That is a different metric from this study's reference-normalized full-spectrum magnitude error. It cannot serve as a numerical 43.33% acceptance threshold here. A compatible, stratified real-versus-real benchmark remains outstanding. Within an established variability envelope, prioritize systematic excess/deficit bands, missing resonances, dynamic response and audible artifacts rather than chasing the aggregate minimum toward zero.

Next work should establish that compatible benchmark and improve the supported physical radiation path, including its bandwidth and omitted structure, before another broad geometry search. Keep the dry and inherited-body branches explicit diagnostics rather than treating their contribution as proof that the physical body succeeds.
