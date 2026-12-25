# REF12 — Historical evidence eligibility

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

## Audit policy on f83f0a8

Preserve the checked-in partitions and checksums. Verify disjointness within each original experiment, keep earlier inconclusive trials visible and require exact consistency between the registered controls and stored results. Distinguish same-take channels and cross-protocol reuse from independent evidence. Reject source drift. Use only checked-in measurements and metadata. No external audio, retuning, corpus decoding, new holdout selection or changes to prior reports.

For cello only, rescore the stored twelve-band vectors with the current isolated probe and original flat amplitude shape. Use both frozen colors (0 and 7), all candidate windows, seed 337 for training and 991–993 for temporal evaluation. Compare each original mean absolute harmonic error to current within 1e−6 dB. Also report whether both current differences still favor the archived choice. A failure of exact replay preserves the historical observation and precludes claiming equivalent renderer behavior.

## Cello — spectral replay qualified

The [Fopseh study](cello-reference-fit.json) identifies its CC0 recording by SHA-256. The archived vectors permit replay without downloading the source. The [original probe](../../scripts/fit_cello_reference.py) generated isolated synthetic responses. Both partitions contain 31 complete 2048-frame windows at 24 kHz. Each window and seed combination has equal weight.

| Time and seeds | Color 0 MAE dB | Color 7 MAE dB | Reduction dB |
|---|---:|---:|---:|
| 0–32 s, 337 | 6.582833 | 6.150128 | 0.432705 |
| 70–102 s, 991–993 | 7.007223 | 6.754247 | 0.252976 |

All four means reproduced within 2.7e−15 dB. This verifies the stored harmonic comparison for one performer and recording. It does not revalidate the original decoding, extraction, contact physics, bow forces or independent-instrument performance.

## Percussion — frozen scores and assignments qualified

The [Virtuosity manifest](drum-synthesis-study/reference-files.json) contains 158 distinct paths, destinations and blob IDs for [one CC0 revision](https://github.com/sfzinstruments/virtuosity_drums/blob/9f04cf9a734527edfbb0a4eee1f674e45bbf71bc/LICENSE). The [cymbal profiles](drum-synthesis-study/validated_cymbals/selection-frozen.json) selected before RR4 match the [test report](drum-synthesis-study/validated_cymbals/test-report.json). Preserve mid-mic RR1–3 on layers 1–3 for development, RR4 on each layer for testing, and the same RR4 strikes at the overhead mic for sensitivity. The [center tom study](drum-synthesis-study/validated_toms/validation.json) reserved even layers 2 through 14, training on all odd layers and 16. There are 32 high and 80 low tom entries, of which 16 per tom are center strikes. The 16 snare entries are outside these comparisons.

| Stored test | Fixed shape MAE dB | Selected shape MAE dB |
|---|---:|---:|
| Crash mid | 2.587 | 2.255 |
| Crash overhead | 2.635 | 2.168 |
| Ride mid | 1.613 | 1.293 |
| Ride overhead | 4.786 | 4.773 |
| High tom | 2.008 | 1.787 |
| Low tom | 2.515 | 2.023 |

The ride advantage fell to 0.013 dB overhead. Restrict comparisons to the same row. Tom and cymbal windows differ. These are archived results with no independent redecoding or refitting. Check source blobs before future reuse.

## Violin — geometry qualified with locator correction

Apply the [erratum](../../examples/instruments/violin-dimension-reference-errata.json) on read. The Kreisler 1733 record points to PDF page 5 (printed 43), replacing page 4. The [catalogue](../../examples/instruments/violin-dimension-references.json) remains unchanged. Keep the 358 mm back and 357 mm belly over-arch lengths separate. Among seven records, two specify back over arch and five leave the measurement path unspecified. None supplies a verified projected plate length or acoustic target. The source correction changes no search bounds.

## Bars — partitions qualified with historical limits

* [Marimba transfer](marimba-transfer-v1.protocol.json) reserved MIDI 48–59 after training on 60, 62, 64, 65, 67 and 69 and validating on the other six in 60–71. The [published summary](marimba-transfer.md#frozen-lower-register-result) reports loss 0.685475 for the validation-selected uniform model and 0.552045 for the retained tuned model. Preserve the original selection. The [later diagnostic](marimba-validation-v1.protocol.json) used the same two source digests and reassigned those twelve test pitches to six training and six prediction slots by parity. All were previously examined.
* [Xylophone v1](xylophone-mallet-transfer-v1.protocol.json) trained on 72, 74, 76, 77, 79 and 81, validated on the other six in 72–83 and reserved 84–95. Its rosewood quality gate failed at 92. Preserve the inconclusive outcome without scores. [V2](xylophone-mallet-transfer-v2.protocol.json) retained development controls, changed the quality check and reserved 65–71 for both mallets. Its local freeze was absent. The [packaged empirical profile](../../src/submediant/data/xylophone/effective-tilt-v2.json) establishes a synthetic recipe identity only. No independent acoustic score can be recovered from it. Preserve the exclusive-access record and frozen code before any new reuse.
* Iowa redistribution terms remain unverified for this audit. Keep original data local. No historical test cohort is fresh for selecting another candidate.

## Reproduce

From a checkout with research dependencies installed, use a fresh output path.

```sh
mkdir -p build/luthier2/REF12
PYTHONPATH=src OPENBLAS_NUM_THREADS=1 python scripts/luthier2_legacy_evidence.py >build/luthier2/REF12/replay.json
```

The [audit](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/scripts/luthier2_legacy_evidence.py) emits all eleven source digests and rejects changes against the manifest at `f83f0a8`. SHA-256 over the sorted path-to-digest JSON mapping with Python default spacing was `31975cb935952f609d88a1680395d544ff33f7cc5de55e5c9c4851638d8d7454`. Two Linux runs matched byte for byte with report SHA-256 `6f0e762e3405b93b644d992ef4df2174a6ea053f0429e7f4b2d27d283f5e5440`. Judge numerical replay on other platforms by the stated tolerance.
