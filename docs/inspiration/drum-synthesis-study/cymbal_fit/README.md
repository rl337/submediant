# Rock kit cymbal calibration

**Current model:** Submediant snapshot `122cdc86719d0b819dd15e66b72bfa13ee4409f2`,
`songs/full-length-video-single-references`. These are the procedural rock kit voices,
not the older serialized `kit-hat-closed`/`kit-hat-open`/`kit-crash` assets or the Pocket kit.
No model was changed upstream.

## Reproduce

With the pinned checkout, original reference files in the layout below and
`numpy==2.3.5 scipy==1.17.0` installed under Python 3.12, run:

```sh
bash reproduce.sh /path/to/submediant /path/to/cymbal_refs /path/to/output
```

Use `PROBE=1` for the optional multiband synthesis trials. The loader initializes a
namespace path to the exact checkout DSP modules without importing unrelated Studio
dependencies. Existing-parameter candidates use the native `CymbalAudio` renderer
and its original parameter validation. Both hats use the same bow strike
parameterization, changing only open/closed state. Crash uses edge and ride
uses bow. Strike velocity was .8; seeds 338 and 723 are both scored. WAVs
of native one-shots are seed 338, deterministic 24 kHz mono floating-point stem
amplitude before the common kit output gain. They are not loudness normalized.
`kit-override.json` gives the actual typed parameter values. Tuning, decay,
closed decay and bottom ratio can be bound through the native parameter tree;
the per-zone excitation overrides are produced with `dataclasses.replace`,
not existing serialized parameter bindings.

### Reference selection

- Train: original Virtuosity Drums mid-mic 48 kHz recordings, `raw_wav/{hhc,hho,crash,ride}_vl2_rr{1,2,3}.wav`, three medium hits per cymbal.
- Held-out, same kit and mic: `raw_wav/{hhc,hho,crash,ride}_vl3_rr{1,2,3}.wav`, three harder hits per cymbal, not used by the optimizer.
- Held-out, independent kit and overhead mic: Alexander Holm's Salamander `salamander/{hihatClosed_OH_F_1,hihatOpen_OH_F_1,crash1_OH_FF_1,ride1_OH_MP_1}.wav`. These test transfer, not a second fitting objective.
- Supplemental mic test used only for the band probe: `raw_oh/{hhc,hho,crash,ride}_vl2_rr1.wav`, same Virtuosity physical recording as one fitting view but overhead mix. It is not independent.

All inputs were downmixed, antialias-resampled to 24 kHz and aligned by onset.
Compute 42% average log spectral-band error, 38% log time-envelope error,
20% time-varying spectral-band error, all ignoring overall level and favoring
dominant target intervals. Lower is better. The highest triangular band tapers
out at 11.9 kHz; no original content above the native Nyquist was measured.
The resulting number is a study metric, not a perceptual percentage or a blind
listening test. `E90` is the time to accumulate 90% of energy after onset, not RT60.

### Search bounds

Tuning: native integer 20–999 Hz; studied 80–999 Hz. Native decay range
.02–3 s, increments .01 s; studied .10–3 s for open/global and .05–.90 s for
closed, with closed ≤ open. Bottom plate ratio .80–1.20 in .01 increments.
Bell balance and wash .000–1.000 in .001 increments (wash search minimum .001).
Zone decay multiplier is fixed at its original .8 (bows) or 1.0 (edge), because
global decay and this multiplier are redundant for one zone. Differential
evolution uses seed 337, 27 generations, 6 members per variable. Level is not
fitted. The native fields not mentioned in the override retain defaults.

## Native result

Mean distance baseline → fitted:

| Articulation | Fit references | Same-kit held out | Other kit held out | E90: default → fitted / same-kit fit references / other kit |
|---|---:|---:|---:|---:|
| Closed hat | 11.35 → 3.10 | 11.33 → 3.19 | 10.78 → 6.20 | 12 → 91 / 68 / 51 ms |
| Open hat | 10.04 → 7.22 | 10.01 → 7.52 | 11.29 → 8.11 | 103 → 314 / 777 / 1593 ms |
| Crash | 11.31 → 9.30 | 10.30 → 9.12 | 7.56 → 7.01 | 354 → 321 / 1126 / 729 ms |
| Ride | 8.25 → 6.36 | 8.64 → 6.89 | 9.18 → 6.94 | 212 → 350 / 966 / 949 ms |

Native-only parameters are especially useful for the closed hat. Do not treat
the entire fitted override as a universal preset. All long washes hit the
native 3 s global decay ceiling. In addition to shortening the crash wash,
the optimizer made its centroid much darker than both the baseline and the
independent crash. The existing single noise color, shared taper and fixed mode
ratios trade spectral agreement for temporal behavior. Among training
references the minimum useful comparison floor (reference-to-reference mean
distance, not theoretical minimum) is about .73 / .76 / .66 / 1.44
for the closed hat / open hat / crash / ride. All fitted values remain above
that benchmark. Strong differences across kits and mic positions should
guide voicing choices, not be optimized away.

## Sample-free model candidate

The separate `fit_band_probe.py` controller was applied to all four cymbals,
with seven overlapping shared bandpasses and independent gain coefficients.
Each voice has a short excitation layer, a longer blooming wash, a frequency
tilt to the wash's decay, an initial stick tick/body knock and a sparse
inharmonic ring. Phase and noise come from an explicit seed. No reference
samples or extracted wave fragments are played by the renderer.

| Articulation | Same-kit held out: default → native fit → new | Other kit: default → native fit → new | New E90 |
|---|---:|---:|---:|
| Closed hat | 11.36 → 3.17 → 2.57 | 10.97 → 6.23 → 6.79 | 66 ms |
| Open hat | 10.19 → 7.55 → 3.33 | 11.39 → 8.17 → 5.80 | 646 ms |
| Crash | 10.32 → 9.14 → 3.17 | 7.59 → 7.02 → 6.72 | 1113 ms |
| Ride | 8.58 → 6.84 → 3.12 | 9.11 → 6.87 → 5.22 | 869 ms |

This table re-scores the native WAVs at seed 338 alone, so the native figures
are not expected to be exactly identical to the two-seed table above.
The alternate model is fit with seed 138 and validated with seed 338. The
matched-physical-hit overhead view also improves on the native fit for open
hat (6.59 → 4.16), crash (9.37 → 2.37) and ride (7.05 → 4.67). For closed hat
that mic comparison is a wash (5.00 → 5.05) and the independent sample favors
the native fit, suggesting an alternate brighter preset rather than treating
the close-mic candidate as universal.

Try any shipped candidate without a Submediant checkout or WAV references:

```sh
python preset_pack.py render rock/experimental-kit-presets.json open-hat open.wav
python preset_pack.py render rock/experimental-kit-presets.json crash crash.wav --choke 0.4
```

The serialized pack exactly regenerates the delivered 24 kHz float32 test
WAVs after final parameter quantization. Independent render checks verified
finite peaks below full scale, exact linear .4 vs .8 velocity scaling, and
silence after a 5 ms choke release. These are isolated synthesis prototypes,
not integrated Submediant kit changes. Future integration needs native event
routing, correct natural-tail scheduling and open-to-closed hat behavior,
an unchanged Pocket kit, separately voiced bow/bell/edge zones and velocity
timbre (not just amplitude). Do not re-use these settings as audio effects
on other drum pieces. Use the listening comparisons to set overall levels
in context rather than treating the fitting normalization as a mix decision.

### Brighter closed-hat alternate

A closed-hat pass adding the one matched Virtuosity overhead view to the
three center-mic fitting clips had E90 74 ms and did better on independent
Salamander than the first mid-mic-only probe: same-kit held-out 2.66 and
independent 6.08 (vs. 2.57 and 6.79), compared to the native fit's 3.17 and
6.23 at seed 338. The .15 lead over the native fit on one held-out external
recording is too small to claim a universal preference. This is the
closed-hat voicing used by `experimental-kit-presets-balanced.json`; it
uses the same controller as the other three voices.

```sh
mkdir -p alternate
cp rock/hhc-native-{baseline,fit}.wav alternate/
OPENBLAS_NUM_THREADS=1 python fit_band_probe.py hhc --refs /path/to/cymbal_refs/raw_wav \
  --out alternate --iters 24 --fit-extra /path/to/cymbal_refs/raw_oh/hhc_vl2_rr1.wav \
  --independent independent-heldout=/path/to/cymbal_refs/salamander/hihatClosed_OH_F_1.wav
```

### Additional independent checks

After the settings were fixed, two Salamander takes per hat state, three
crash recordings (including a softer hit and a different crash), and two
different rides were run through the same evaluation without refitting.

| Articulation | Default | Fitted native | New common model |
|---|---:|---:|---:|
| Closed hat | 10.96 | 6.46 | 6.31 (balanced) |
| Open hat | 11.27 | 7.81 | 5.59 |
| Crash | 8.47 | 7.24 | 5.58 |
| Ride | 8.97 | 7.09 | 4.75 |

See `rock/extra-heldout.json` for take-level scores. Re-run with
`python heldout_more.py rock /path/to/cymbal_refs/salamander rock/extra-heldout.json`.

Reference provenance: [Virtuosity Drums, CC0](https://github.com/sfzinstruments/virtuosity_drums/tree/9f04cf9a734527edfbb0a4eee1f674e45bbf71bc)
and [Alexander Holm's Salamander Drumkit](https://rytmenpinne.wordpress.com/sounds-and-such/salamander-drumkit/)
([specific StudioRack mirror](https://github.com/studiorack/salamander-drumkit/tree/8b6faa8847b4c02f4b5dd42c1836c28ffbe89d33)).
Reference recordings are not serialized into the presets.
