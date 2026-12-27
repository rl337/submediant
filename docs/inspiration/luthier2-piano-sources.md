# Batch 30 · Piano source qualification

## P81a · Which Plath archive and what does each channel measure?

**Partial, still open.** The [bBpiano citation](https://github.com/opus-arc/bBpiano/blob/3df959f310811a2c2cfcf6116568b697834ff8be/README.md#L41-L47)
points to [3271370](https://doi.org/10.5281/zenodo.3271370).
The [unsampled-piano take selector](https://github.com/mgth/unsampled-piano/blob/e1d7886ec9e357394f0749daed931e8ee9bc6109/tools/plath_set.py#L1-L9)
instead cites [3274772](https://doi.org/10.5281/zenodo.3274772).
The DOI, Zenodo record and DataCite endpoints for both numbers
returned HTTP 403 from this environment's proxy. The corresponding
concept record could not be retrieved either. No archive was imported.

A GitHub search for each number with Plath found a [preserved metadata
example](https://github.com/Alzpeta/publications-api/blob/6332c1329b22ff4f494085f042e893a8a94e33df/example/data/3271369.json)
(blob `990a654a721982245e849088bba48e8986dea34c`). It identifies Niko
Plath's *Influence of Playing on the Tonal Characteristics of a Concert
Piano – Dataset*, DOI 10.5281/zenodo.3274772, as a version of
10.5281/zenodo.3271369. The example lists CC BY 4.0. It does not
establish the grant for the bBpiano version. The example reports
461111 bytes for Data.zip, inconsistent with the 4611115433 bytes
expected by an independent reader. Do not trust that example for
file identity or assume identical contents across versions.

The archived description specifies 50000 frames/s, keys 01–88 and
takes M0000–M0004. PROD07 is before the year on stage and PROD08
after it. The description gives the following provisional ordering.
Require the original sidecar and CSV to confirm before use.

| Column | Quantity | Interpretation |
|---|---|---|
| 1 | Time, s | Check for 20 µs increments and dropped frames |
| 2 | Kistler 9722A500, N | Key against key bed, distinct from hammer or bridge load |
| 3 | PCB 352C23, m/s² | Acceleration normal to the board near the corresponding hitch pins |
| 4–5 | HSU 3.2, Pa | Separate left and right ears at player position |

Three independent analysis conventions make the clock important.

* [unsampled-piano](https://github.com/mgth/unsampled-piano/blob/e1d7886ec9e357394f0749daed931e8ee9bc6109/tools/plath_tf.py#L16-L35)
  starts its sustained window 100 ms after the ear envelope first exceeds
  10% of peak. The [algo-piano reader](https://github.com/CWBudde/algo-piano/blob/a1fe3bec922261665a15d028dd836febe9bc1f2b/internal/study/prediction/reports/plath.go#L155-L190)
  instead uses peak key force. These are different events on the same clock.
* [frankensim](https://github.com/Dicklesworthstone/frankensim/blob/d978479ba8a8111261a17706062a42da7ac0f0c0/scripts/measure_plath_bridge_pressure.py#L115-L155)
  pairs bridge and ear spectra, checks background and guards against
  duplicate member names with one or two underscores. Its
  [archive size](https://github.com/Dicklesworthstone/frankensim/blob/d978479ba8a8111261a17706062a42da7ac0f0c0/scripts/measure_plath_bridge_pressure.py#L23-L25)
  exposes the metadata conflict. Retain every take and both ears.
* [Piano-Physical-Sound](https://github.com/Mugen-Ibi/Piano-Physical-Sound/blob/539016d91a51871c3c7a217a68ff47f5385e5d92/docs/reference-d.md#L25)
  verifies selected archive members and keeps different sources
  separate. Its [reference notes](https://github.com/Mugen-Ibi/Piano-Physical-Sound/blob/539016d91a51871c3c7a217a68ff47f5385e5d92/docs/reference-d.md#L55-L59)
  led to the [ISMA paper](https://pub.dega-akustik.de/ISMA2019/data/articles/000005.pdf)
  and [dissertation](https://ediss.sub.uni-hamburg.de/bitstream/ediss/6308/1/Dissertation.pdf).
  Both returned proxy HTTP 403. Leave instrument model unassigned.

Before a joint comparison, verify original version, attribution, size,
checksums, polarity, calibration and any hardware channel delays. Measure
the difference between ear and force landmarks without shifting each
channel to its own onset. Preserve propagation time. The ear/acceleration
ratio cannot substitute for [REF22's](luthier2-piano-ports.md) separately
observed microphone response or input mobility.

## REF19 · Which piano parameters can be treated as measurements?

**Still open.** Rechecked the [five primary references](luthier2-reference-qualification.md#ref19--piano-parameters)
including the original author PDFs for Bank and Chabassier, ISMA
2016, Stulov DOI and HAL record. All returned proxy HTTP 403.
An independent GitHub search for the HAL identifier led to the
[unsampled-piano source inventory](https://github.com/mgth/unsampled-piano/blob/e1d7886ec9e357394f0749daed931e8ee9bc6109/docs/steinway_d.md#L11-L13).
Its [versioned RT-425](https://hal.inria.fr/hal-00688679v2/file/RT-425.pdf),
[Chabassier thesis](https://pastel.hal.science/pastel-00690351/file/These.pdf)
and [Vienna Talk comparison](https://viennatalk2015.mdw.ac.at/proceedings/ViennaTalk2015_submission_19.pdf)
likewise returned proxy HTTP 403. No empirical constants adopted.

The [scale notes](https://github.com/mgth/unsampled-piano/blob/e1d7886ec9e357394f0749daed931e8ee9bc6109/docs/steinway_d.md#L42-L51)
identify six candidate specimen keys, D♯1, C2, F3, C♯5, G6 and C7.
They distinguish measured lengths from smoothed density, diameter
and tension, model hammer laws and a hypothetical extended all-steel
alternative. Their tuning reference is 441 Hz. These are secondary
claims. They narrow the original-table check to the specimen rows,
wrapped versus unwrapped columns and missing keys A0–B0 and C8.
The [LumiViz credits](https://github.com/PatrikNeunteufel/LumiViz/blob/a580976aafb3228ba02e47587f273e162ac5f1e3/asset/loop/instruments/CREDITS.md#L79)
also identify derived scale fields but explicitly leave rights unchecked.

Check the six specimens against the original table and quoted
uncertainties before treating any row as independent. Estimate tension
from measured length and line mass separately from the tension column.
An A440 assumption instead of A441 changes the ideal tension at fixed
length and line mass by (440/441)² − 1, about −0.453%. Such an offset
could masquerade as a winding correction. Preserve the original tuning
and identify the measurement grant before using either table.
