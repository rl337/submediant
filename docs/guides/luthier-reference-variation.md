# Reference variation before timbre fitting

Run the descriptive diagnostic through Luthier:

```sh
python3 scripts/instrument_study.py luthier reference-variation run build/luthier-source-preparation-v1 build/luthier-reference-variation-v2
python3 scripts/instrument_study.py luthier reference-variation audit build/luthier-reference-variation-v2
```

Choose a new output directory for each run. Inputs are verified against the
completed preparation manifest. The report pins inputs, copies its orchestration
script and hashes outputs. It reuses the preparation's performance-matched dry
signals and measured reference pitch bounds without modifying controls. The
injected shared analysis implementations remain covered by their existing tests.

## Observations

The November 25 diagnostic uses 27 exact pitch/string/ff pairs (54 violin
recordings) already exposed to earlier studies. No parameters are fitted and no
accepted instruments are changed.

Primary full-range percentile shape distance, using the frozen pooled training
reference partition, has median 33.59 between Iowa and TinySOL. For the same pitch
played on different strings within a collection, the median is 25.99 for Iowa
and 19.43 for TinySOL (16 contrasts each).

The complementary harmonic-order analysis gives medians 36.47 across collections,
28.52 across Iowa strings, and 27.08 across TinySOL strings. Harmonic masks use
joint measured pitch bounds and retain all unassigned DC–Nyquist energy as a
complement. These are 0–100 Hellinger distances, not physical-error percentages.
Raw percentile powers and magnitude discrepancies retain level differences;
shape distances normalize total power explicitly.

Five overlapping sustained windows have median distance to their own recording's
mean spectrum of 4.25 (Iowa) and 3.90 (TinySOL), summarized first per recording.
This is descriptive local variation, not an independent-repeat noise floor:
windows overlap and participate in the mean against which they are compared.
Cross-string contrasts also share recordings and are not independent replicates.

## Implications for parameterization

The frozen common excitation uses bow fraction 0.1172, rolloff 1.6, contact width
0.00856 and damping 0.00026. Both stopped-string position and width scaling are
disabled; coupling mix and dynamic slope are zero. It therefore has no explicit
string-dependent contact-shape variation in this experiment. The substantial
same-pitch string contrasts warrant a separate string/contact/loading study.
They do not prove that bow contact alone caused the differences.

Keep three explanations separate in the next experiment:

1. String-dependent excitation and bridge loading, tested with same-pitch string
   contrasts and a common body.
2. Instrument-dependent body response, fixed across its strings and notes rather
   than reselected independently for each note.
3. Recording-source coloration and gain, treated as nuisance parameters rather
   than inferred wood or geometry.

A common frequency tilt cannot distinguish body from excitation: after removing
per-note level, log frequency equals log harmonic order plus a removed constant.
Any later explanatory regression needs matched complexity, training-only fitting,
pitch-grouped sensitivity and explicit design-space alias checks. This diagnostic
does not perform that fit or establish a uniquely identifiable physical model.

The source/preparation records retain licensing and provenance. No recordings
are redistributed. Specimen dimensions, maker identity, microphone response,
room response and actual bow pressure remain unknown. The existing reference
pitch estimates are retained, not independently remeasured; generated-control
tracking fallbacks are reported separately. No fresh-validation claim is made.

Artifacts: `summary.json`, `cross-source.json`, `within-source-strings.json`,
`temporal.json`, `reference-variation.png`, and the input/output audit manifest.
