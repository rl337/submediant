# Snare-only refinement from the approved dry Rock take

Use `snare_tuned.synthesize(seed=338, velocity=.9, ghost=False)` in place of
the prior `snare_wire.synthesize`. Keep score, round robin seeds, room, and
other instrument stems fixed. Match the 40 ms RMS on accents once and apply
that gain also to the ghost notes. Compared directly to the previous
already-approved snare, the raw new snare needs ×1.06533 (+0.55 dB).

The only changes are shorter-lived 1.15–2.75 kHz wire excitation and lighter
damping at 2.45–5.3 kHz; the initial contact tick and all head modes are the
same. Attenuation ramps in over 6–7 ms, so it is not a blanket sound-bus EQ.
The ghost wire gets lighter damping than accents to remain audible.

| First four bars / accent check | Approved | Tuned | AudioLabs separated estimate |
|---|---:|---:|---:|
| 1–3 kHz snare power share | 40.69% | 33.66% | 17.53% |
| 160–300 Hz snare power share | 6.85% | 7.80% | 33.12% |
| Snare centroid | 1176 Hz | 1054 Hz | 818 Hz |
| Strong hit E90, one fixed seed | 42.25 ms | 42.13 ms | ~42–52 ms |
| Ghost-to-accent attack power | −16.30 dB | −15.80 dB | Not scored |

The reference is a spectral-separation estimate, not clean microphone
isolation. The other available source transfer has a brighter whole-mix
balance, so the measured difference guides a conservative experiment only.
Do not maximize the table score by cutting all treble or restoring the
stock rock snare's dominant low head tone. Use the contextual A/B to decide.

Reproduction: `OPENBLAS_NUM_THREADS=1 python check_snare.py` regenerates
`snare-refinement.json`, `snare-approved.wav` and `snare-tuned.wav`. The
isolated pair gives each file one full accent then one quiet ghost under a
shared level per file, with no source audio in either. `snare_tuned.py` is
independent of original recordings and the comparison files.
