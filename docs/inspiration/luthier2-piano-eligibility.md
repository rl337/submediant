# Batch 31 · Which piano and array controls are ready?

At `441a7f0` check the missing primary inputs before opening held
keys, sessions, sensor clearances or angles. All seven eligibility
checks remain open. [Two independent calibration stages](luthier2-array-ports.md)
exercise synthetic signals only. No recorded session or recording
rights have been imported. HTTP 403 here came from the environment's
network tunnel and says nothing about the legal availability of a file.

## REF19 · Scale evidence

[Frankensim's course cards](https://github.com/Dicklesworthstone/frankensim/blob/d44713a4a61b3f1d088a9c690602b15cb2935782/crates/fs-couple/blocks/impact_strings/course_cards.rs#L1-L16)
identify section 3 and the wrapped Appendix A of INRIA RT-425. They
describe six measured strings feeding fitted model rows, preserve
the tabulated tensions, and mark A0 through B0 and C8 as extensions.
This agrees with the [earlier source review](luthier2-piano-sources.md)
on the approximate A441 tuning and the danger of using equivalent
density as copper density. The implementations can share a common
source error. Neither is independent physical evidence.

The [author copy lead](https://www.researchgate.net/publication/265569903_Physical_parameters_for_piano_modeling),
[versioned report](https://hal.inria.fr/hal-00688679v2/file/RT-425.pdf),
[Steinway stringing scales](https://www.steinwayreference.com/steinway-stringing-scales/)
and previously listed HAL, Bank, Chabassier, ISMA and Stulov primary
endpoints returned HTTP 403. Check attribution, measurement grant,
uncertainties and the original table's distinction between measured
and reconstructed entries before adopting any physical constants.

## P78a · Which keys constitute a break?

[unsampled-piano](https://github.com/mgth/unsampled-piano/blob/e1d7886ec9e357394f0749daed931e8ee9bc6109/docs/steinway_d.md#L36-L43)
reports the last wound E2 and first plain F2. Its [model control](luthier2-winding-probes.md)
uses the break at MIDI 40/41. A different construction in
[forte's acoustic piano](https://github.com/jdthaler/forte/blob/59c3e63a29113f8ea080bdcf3bf29c153c3cbcd2/native/instruments/piano/piano-model.cpp#L70-L80)
computes bare tension and adds winding mass only below 85% of a
target tension. Thus a break can follow from a threshold alone.
Just below it the mass multiplier tends to 1/.85 ≈ 1.17647, while
at the threshold it becomes one. Inferring measured density from
that discontinuity would build the assumed rule into the answer.
Before holding out adjacent keys, require independent core gauges,
speaking lengths and line masses from the same specimen under REF19.

## P79a · Where are the two winding joins?

A newer [Open Grand scale](https://github.com/o-zhu/open_grand/blob/2d3add524e2be27f0bc014bed9921f9a9246fc95/src/instrument/piano/scale.mjs#L6-L13)
still labels the 16 mm and 10 mm gaps estimates. Its [diameter
table](https://github.com/o-zhu/open_grand/blob/2d3add524e2be27f0bc014bed9921f9a9246fc95/src/instrument/piano/scale.mjs#L46-L61)
also separates measured anchors and estimated bass wire. The
[visible winding](https://github.com/o-zhu/open_grand/blob/2d3add524e2be27f0bc014bed9921f9a9246fc95/src/instrument/piano/strings.mjs#L135-L152)
places the two edges at the front gap and length less back gap.
That geometry constrains the total wound length to L − 26 mm. It
does not provide measured stiffness, motion or support reaction.
Moving both edges by the same signed amount preserves this length.
Keep [synthetic winding evidence](luthier2-piano-wire.md) separate
until dimensions, both junction motions and bridge force qualify.

## IR80 · Does an electric grand expose pickup clearance?

[forte at 59c3e63](https://github.com/jdthaler/forte/blob/59c3e63a29113f8ea080bdcf3bf29c153c3cbcd2/native/instruments/grand/grand-params.h#L97-L99)
still exposes a microphone blend, sideways sensitivity and preamp
input resistance. The [direct path](https://github.com/jdthaler/forte/blob/59c3e63a29113f8ea080bdcf3bf29c153c3cbcd2/native/instruments/grand/grand-engine.cpp#L297-L308)
and [sympathetic path](https://github.com/jdthaler/forte/blob/59c3e63a29113f8ea080bdcf3bf29c153c3cbcd2/native/instruments/grand/grand-engine.cpp#L795-L800)
both use sideways sensitivity. The [high-pass corner](https://github.com/jdthaler/forte/blob/59c3e63a29113f8ea080bdcf3bf29c153c3cbcd2/native/instruments/grand/grand-engine.cpp#L528)
uses electrical resistance and piezo capacitance. Neither represents
clearance. The [algo-piano CP80 study](https://github.com/CWBudde/algo-piano/blob/1fce58f7f1dac010288ae25684729541181bba08/docs/experiments/instruments.md#L95-L108)
describes onset correction and fitted excitation without calibrated
sensor distances. Retain the original pinned route. No holdout opened.

## P81a · A second archive size check

The [Piano-Physical-Sound reader](https://github.com/Mugen-Ibi/Piano-Physical-Sound/blob/539016d91a51871c3c7a217a68ff47f5385e5d92/tools/reference_d.py#L122-L137)
expects 4,611,115,433 bytes at record 3271370 and a SHA-256 of
`24610283e9fbb5bab8dc89d23ef32e980e71cbd71f05950c6214a8d9b5560144`
for the final 500,000 bytes. The [Frankensim reader](https://github.com/Dicklesworthstone/frankensim/blob/d44713a4a61b3f1d088a9c690602b15cb2935782/scripts/measure_plath_bridge_pressure.py#L23-L26)
expects that same total length at record 3274772. Size agreement
is stronger than a filename match but cannot resolve the [preserved
metadata discrepancy](luthier2-piano-sources.md). The ZIP payload,
Zenodo API and DataCite metadata for both versions returned HTTP 403.
Check the grant on each version and compare full checksums and
central directory entries before declaring identity.

## P87a · A channel and timing trap

The first reader requires 262144 five-column rows with a 20 µs step
for its selected PROD08 takes. It divides both pressures by 16 for
export and [uses an ear onset](https://github.com/Mugen-Ibi/Piano-Physical-Sound/blob/539016d91a51871c3c7a217a68ff47f5385e5d92/tools/reference_d.py#L106-L137)
for pitch. That gain cancels within a channel's power ratio, but
changes absolute pressure by −24.08 dB. A new onset changes the
windows even at identical gain. Preserve the [algo-piano force
landmark](https://github.com/CWBudde/algo-piano/blob/a1fe3bec922261665a15d028dd836febe9bc1f2b/internal/study/prediction/reports/plath.go#L155-L190),
verify the sensor location and distinguish acceleration from velocity.
Wait for P81a before scoring held sessions.

## P83a · Two possible sphere radii

A [second reconstruction](https://github.com/Dicklesworthstone/frankensim/blob/d44713a4a61b3f1d088a9c690602b15cb2935782/data/instruments/descriptions/flute/exterior/receivers.tsv)
records a surrogate flute pose and both candidate radii. Subtracting
each 32-row group's centroid and taking Euclidean norms gives 2.06 m
and 1.05 m to 1e−12 m. The former implies 53.33 m². This is closer
to the [reported normalization surface](luthier2-brass-evidence.md)
of 54.63 m², but the latter implies 13.85 m². The area ratio between
the candidate spheres corresponds to 5.85 dB. A closer match cannot
identify the physical microphone radius.

[LumiViz's subsequent review](https://github.com/PatrikNeunteufel/LumiViz/blob/a580976aafb3228ba02e47587f273e162ac5f1e3/projects/apps/LumiViz/docs/modellierung/gezupfte-saite/recherche/2026-11-16_S202_gitarre_fernfeld_zweite_richtung_werkbank.md#L120-L128)
points to the directivity product and an earlier recording edition.
The TU cloud, both DepositOnce editions and the arXiv paper returned
HTTP 403. Require the intended brass file's grant and its actual SOFA
position conventions, gain, phase and normalization surfaces before
withholding measured directions. No flute geometry was substituted.
