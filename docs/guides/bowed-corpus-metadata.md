# Bowed corpus metadata: what can constrain the model

The authoritative audit is `build/bowed-metadata-audit-v5/metadata.json`, produced
by `bowed-contact metadata`. It covers all14 TinySOL CSV columns for884 selected
violin/viola/cello records, all571 Iowa catalog records, their archived session
pages, collection-level fields and992 previously opened file headers/annotation
chunks. It does not open reserved audio or decode sample payloads. Value domains,
counts, missingness, units, classifications and source hashes are preserved.

## Performance and instrument information

- **Pitch / Pitch ID / note:** named note and MIDI pitch. Already controls the
  oscillator and nominal stopped length. Independent measured F0 qualifies the
  recording; the label is not substituted for a measurement.
- **String ID / sulC,G,D,A,E:** the played string. Already controls tuning and valid
  register; TinySOL1 is highest and runtime1 is lowest. `sulG` does not specify
  bow-to-bridge distance. Per-string material/gauge/damping remains unmeasured,
  and the current fitted spectral coefficients remain family-wide.
- **Dynamics / Dynamics ID:** TinySOL pp295, mf295, ff294 records, with IDs0,2,4.
  These are categories, not measured force. Current probes map them to authored
  velocity proxies; a fitted dynamic-dependent source-timbre law is missing.
  The Iowa individual-file catalog used here is ff-only.
- **Technique (abbreviation/full) / articulation:** all884 selected TinySOL rows
  are `ord`/`ordinario`; Iowa labels arco and pizzicato. These select excitation.
  They do not provide quantitative bow force, speed, direction, position or width.
- **Family and instrument (abbreviation/full):** instrument family/tuning is known;
  TinySOL specimen makers, dimensions and string setup are not supplied here.
- **Iowa Instrument / Model:** violin Nicolai Tambovsky1998, viola Anton Krutz2001,
  cello Charles Quenoil1923. The archived pages link directly to the cataloged
  filenames, giving session attribution rather than measured geometry. Comparable
  maker dimensions remain hypotheses.

No numerical contact position, contact footprint, bow speed/force, hair tension,
or string gauge/material/tension field was found in these published records.
Absence here is not proof that the original researchers could never supply it.

## Recording and processing information

Iowa records performer, date, location, recording personnel (Technician,
Technicians or Engineers), microphone distance, microphone, interface and format,
plus distribution notes. The three archived sessions specify an anechoic chamber,
5-foot microphone distance, Earthworks QTC40, Metric Halo and24-bit/44.1kHz stereo
files. **The5feet is microphone distance, not bow distance.** Personnel/date are
session provenance, not latent instrument controls.

The already-opened files confirm396 Iowa stereoPCM24 AIFF and596 TinySOL monoPCM16
WAV, all44.1kHz. Actual headers also record frame counts and duration. Existing
analysis averages stereo channels, resamples to24kHz, onset-aligns and examines one
second. Room/microphone/radiation differences are plausible observation effects;
metadata alone does not identify a frequency-response correction. Alternative
channel treatment belongs in a separate registered comparison.

All396 Iowa files have empty ANNO text chunks. Additional `minf`, `elm1`, `regn`
and `umid` chunks are preserved as bounded raw bytes/printable strings, explicitly
uninterpreted. No physical meaning is guessed for these application/identifier
chunks. TinySOL's opened files have ordinary `fmt ` and `data` chunks. No sample
payload is decoded by the chunk scanner; byte hashes verify already-opened files.

TinySOL's **Needed digital retuning** flag is true for204 of884 selected metadata
records. It is retained separately from the filename-derived resampled-derivative
flag;11 resampled derivatives were excluded by the established protocol. Neither
flag describes instrument physics. Unknown processing details cannot be reversed
merely from a boolean label.

## Grouping, identity and release information

- **Instance ID:** values0–3 are exactly String ID minus1 in all884 selected rows.
  Do not interpret these as four independent specimens or repeated performances.
- **Fold:** official five-fold IDs0–4 are retained. Existing experiments use a
  separately declared whole-family/pitch split; fold is not an audio control.
- **Path / id / URL:** file identity and retrieval/provenance, not timbre features.
- **Catalog format/version, archive URL/checksum/size, metadata/page hashes,
  acquisition/decode status:** reproducibility and bounded ingestion information.
- **License/attribution/permission:** preserve TinySOL CC BY4.0 attribution and
  Iowa's publisher permission statement. No new license or measured geometry is
  inferred from these fields.

The audit reports every field's modeling category instead of silently dropping
unmapped metadata. The new contact experiment adds per-dynamic, per-string,
per-register, retuning, instance and fold diagnostics. The most actionable next
model extensions are dynamic-dependent timbre and per-string variation; both need
registered fitting/evaluation designs. Session/recording controls should remain
separate from the portable unparented instrument.

Sources: [archived Iowa violin page](https://theremin.music.uiowa.edu/MIS-Pitches-2012/MISViolin2012.html),
[TinySOL release and CSV](https://zenodo.org/records/3685367),
and [the loader's documented field definitions](https://mirdata.readthedocs.io/en/stable/_modules/mirdata/datasets/tinysol.html).
The raw publisher CSV remains authoritative where convenience loaders conflate
retuning and resampling labels.

Earlier audit v1 misaligned a multiline personnel cell; v2 corrected the table,
v3 added file annotations, and v4 added raw private-chunk retention, units and the
observed instance/string relationship. v5 tightened chunk-boundary/padding checks. Only v5 is registered as evidence for the
contact-law experiment; earlier artifacts remain for provenance.

The [completed contact analysis](bowed-contact-laws.md) now reports errors by all
recorded dynamics, played string, stopped register, retuning flag, instance label
and official fold. It shows why metadata must inform diagnosis: the violin's
position-law penalty is concentrated in higher stopped registers, while TinySOL
viola penalties grow from pp to ff. These findings do not yet implement a learned
dynamic timbre law or separate string coefficients; those gaps remain explicit.
