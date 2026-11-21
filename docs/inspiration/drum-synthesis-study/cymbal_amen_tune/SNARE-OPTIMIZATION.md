# Accent and ghost fitting before the next listen

The approved dry third take and the prior manual snare were the
comparators. AudioLabs-separated first two bars supply four accented
and six ghost targets; last two bars supply three accented and six ghost
targets not used in fitting. This is a held-out part of the same recording,
not a different room/kit. Separation leakage and the small number of hits
mean the result should inform the next audition, not be treated as ground
truth or exact transcription.

For each hit, find the first meaningful 4 ms high-passed attack near the
published event, then use 104 ms of decay. Remove scale and compare
ten spectral bands and seven time-energy segments. The reported
distance is .63 weighted log-band MAE + .37 weighted log-segment MAE.
No phase or sample-wise similarity enters the objective. Two fixed noise
seeds contribute to the fit; three different seeds contribute to the
holdout. Seven bounded mechanism controls are optimized separately
per articulation via 560 evaluations each, with light log-parameter
regularization. Ghost amplitude shape and contact tick remain intact.

| Voice | Partition | Approved | Hand tune | Bounded optimizer |
|---|---|---:|---:|---:|
| Accent | Fit | 3.211 | 3.055 | 2.033 |
| Accent | Held | 3.748 | 3.495 | 2.454 |
| Ghost | Fit | 3.731 | 3.806 | 3.020 |
| Ghost | Held | 4.572 | 4.656 | 3.598 |

Held accent spectral MAE improves 4.923 → 2.828 dB, while its envelope
MAE worsens slightly 1.748 → 1.817 dB versus the approved version.
Held ghost spectral/envelope improve 5.718 → 4.272 / 2.620 → 2.451 dB.
Results are not listening scores.

Sanity checks with the same groove/synthesis seeds: 160–300 Hz share
6.85 → 15.88% (stock was 89.7%; separated estimate is 33.12%); 1–3 kHz
40.69 → 23.77%; 3–7 kHz 3.58 → 4.75% (separated 4.39%). The dominant
low tone is stronger than the approved third take but stays well below
stock's narrow resonance. A single isolated accent's E90 changes about
.04 ms. The optimized ghost is about −15.75 dB relative to backbeat on
the 40 ms attack (approved −16.30 dB). Shared gain is essential; do not
normalize ghosts individually.

`python optimize_snare.py` generates the report from source-separated
analysis inputs; `python check_optimized.py` renders stand-alone one-shots
and checks full-stem spectral balance. `snare_optimized.synthesize` is the
same signature as the previous callback and needs no comparison audio.
For a matched audition use the same approved stems and multiply the new
snare by the common approved-to-new 40 ms accent factor ×1.20768.
