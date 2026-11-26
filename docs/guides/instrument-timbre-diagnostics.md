# Instrument attack and decay diagnostics

New model comparison reports include `timbre` beside their existing losses.
The same analyzer is used by the bar auto-modeler (including register-law
evaluation), marimba comparison, xylophone mallet comparison and ukulele fitting
reports. The ukulele transfer command produces a separate diagnostic sidecar after
its frozen evaluation. Optimizer residuals, scores and runtime audio are unchanged.

For another instrument, use the shared command with onset-aligned, equal-length,
24 kHz mono PCM16 clips of at most ten seconds:

```sh
python3 scripts/instrument_study.py timbre compare reference.wav model.wav --f0 440 --partials 1 2 3 4 5 6 7 8 --anchor-source "measured reference anchor; declared harmonic hypothesis" --output build/timbre/comparison.json
```

Supply inharmonic ratios for bars or other nonharmonic modes. Omit `--partials`
for broadband-only analysis; omit `--f0` when there is no defensible frequency
anchor. The command does not detect onset, resample, select stereo channels or
normalize gain. Those are explicit caller preprocessing decisions. It refuses
to overwrite reports. `InstrumentTimbreAnalyzer` is constructor-injected through
`TimbreAnalysisConfig`, with options and implementation override hooks.

## What the report measures

- **Brightness:** spectral centroid in Hz and relative to the anchor, plus energy
  share above four times the anchor, in complete 0–40 and 40–150 ms intervals.
- **Attack timing:** the center of the strongest 5 ms RMS bin in the available
  first 150 ms. RMS is retained separately from spectral shape.
- **Declared-band trajectories:** full 40 ms Hann windows every 10 ms, without
  padding. Each neighborhood spans ±max(50 Hz, 3% of target frequency). Overlapping
  neighborhoods, DC/Nyquist crossings and short clips remain unavailable.
- **Decay:** power-dB slope over the contiguous interval from the band maximum to
  the first threshold crossing. The cutoff is the larger of −30 dB from that
  band's peak and −60 dB from peak total spectral power. At least six frames,
  80 ms, 3 dB decrease, R² ≥0.8 and no rise >3 dB from the running minimum are
  required. A slope difference above zero means the model decays more slowly
  when both slopes are available. No T60 extrapolation is made.

Minimum span is checked in integer sample frames. A renewed above-cutoff signal
after the fitted segment is flagged separately; it does not extend that segment.
The rise check refers only to the fitted segment. The selected global peak and
interval are explicit, so a late maximum is not called the original attack.

All spectra use per-window mean removal, symmetric Hann weighting and one-sided
Parseval power. Centroids integrate all spectral bins. Band presence requires
peak band power at least −50 dB relative to peak total spectral power; this is a
declared energy gate, **not a measured noise floor or proof of a partial**. Raw
band powers, relative dB trajectories, timestamps, fit support, unavailable reasons,
input hashes and complete options are retained. Stored analysis is immutable;
JSON reports are independent copies. Defaults bound work to 240,000 mono samples,
24 targets and at most 2,000 trajectory frames (at minimum configurable hop).

Onset mistakes, repeated excitation, tuning, noise, microphone placement and room
response can affect these diagnostics. A later global peak can indicate another
excitation; it is not silently recast as the original attack. Correlated FFT
windows make R² descriptive, not statistical confidence. Short-window brightness
does not resolve closely spaced modes. These measurements locate differences;
they do not uniquely identify the physical parameters that caused them.

## Existing ukulele evidence

```sh
python3 scripts/instrument_study.py timbre audit-ukulele
```

This reads only accepted notes already opened in the frozen 16-note audit and
renders its three existing candidates. The new `timbre-sidecar-v2.json` binds the
old results/protocol hashes and current analyzer source hash. It is explicitly
post-hoc development analysis, not a new holdout or part of the original freeze.
The original results, candidate selection, source code checks and reserved
recordings stay intact. Physical measurements remain unknown.

To extend a new family, inject this service into its report builder and use
`compare()` on equal observation intervals. `compare_render()` may zero-pad only
the known end of a complete finite native render and records cropping/padding.
Keep the diagnostic call outside optimizer iterations. Test analytical decays,
equal-RMS spectral changes, declared inharmonic ratios and actual Config overrides.

## Backfill the native mallet instruments

`python3 scripts/instrument_study.py timbre audit-mallets` compares the packaged,
pin-verified xylophone and marimba kernels against their previously examined
recordings. It preserves frozen studies and creates a new exclusive output
directory, default `build/mallet-timbre-v4`. Use `--output build/another-run` for
an explicit new run. See [findings and follow-up](mallet-timbre-backfill.md).

## Local energy context

New reports also include compact `energyContext` measurements from the shared
`PerformanceEnergyAnalyzer`, including spot-vs-moving-mean energy, activity and
support qualifications. This applies to subsequent non-percussion modeling as
well as other instrument reports. Annotated phrase comparisons can request dense
trajectories and per-note observations; short isolated samples do not establish
phrase-scale expression. See [energy context and expressive reconstruction](performance-energy-expression.md).
