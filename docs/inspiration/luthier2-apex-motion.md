# A finite return at the missing cone tip

## Frozen protocol

Base `d70351d`. [Synthetic Instruments](luthier2-sources.md#synthetic-instruments)
by iieo (MIT), [oboe](https://github.com/iieo/synthetic-instruments/blob/a4edc872ce74caff52389d9623d206e1c4aef9d2/instruments/oboe.mjs#L79-L100)
and [bassoon notes](https://github.com/iieo/synthetic-instruments/blob/a4edc872ce74caff52389d9623d206e1c4aef9d2/docs/bassoon.md#L35-L66)
motivate two independent agreement studies. Keep tuning tables off throughout.
No physical instrument calibration. Use float64, all cases required.

* P86a. An open short branch and its low-frequency equivalent should agree
  in the limit but diverge in upper modes. Use normalized input reactances
  tan(kx) and kx for x = .08 m. This equivalent is inertive for the chosen
  open termination. It does not represent the sealed volume of P74a.
  Match the slope at zero with relative discrepancy below 1e-6 at 1 Hz.
  Keep a .52 m pressure-release main tube, 343 m/s speed and a shunt vent
  of normalized reactance k × 1.2 m. Place the vent .18, .22 and .26 m
  from the reed. Hold out modes 2–4 entirely. Require all four pole errors
  below 1e-6 Hz against independent pressure and flow matching, fourth
  mode differences above 50 Hz and second mode within 1e-6 Hz of 571⅔ Hz
  at the node with over 1 Hz departure on both sides. At zero frequency
  the branch reactances vanish identically. No optimization.
* IR86. A native dynamic reed feeding the two delay paths should reproduce
  the pinned oboe's internal normalized pressure at 80 mm and reserved
  60 mm apex distance. Use the default oboe, MIDI 69, velocity .75,
  200 ms, no vibrato or breath noise. Suppress slow drift on both paths
  and disable the pitch table. Keep the host's passive filter phase
  compensation. Inspect the first 160 ms at 96 kHz before radiation.
  In each 40 ms window compare RMS and complex means at 440, 880 and
  1320 Hz without alignment, trim or gain fitting. Require relative
  vector error below 1e-5 on every window and above .2 when incorrectly
  retaining the 80 mm apex on the reserve. This isolates the first
  register with the vent closed. No full output equivalence claim.

## Before implementing

The independent determinant placed the finite second resonance at
572.866390, 571.666667 and 572.866390 Hz. The lumped values were
586.945219, 585.237665 and 586.099632 Hz respectively. The unchanged
80 mm host missed 60 mm pressure observations by .81555, .44528,
.43442 and .51294 relative error on the four windows. All reference
observations were fixed before native implementation.

## Measurements

The [native paths](../../src/submediant/apex_motion.py) are injected by
ApexMotionConfig. Run `PYTHONPATH=src:tests python -m unittest test_apex_motion`
for both stages, replacement checks and boundary cases.

**P86a verified** · `taloneth_apex_vent`. Marching a unit flow through
the equivalent tip phase and the inertive shunt matched the determinant
within 4.55e-13 Hz on all 24 roots. Relative discrepancy at 1 Hz was
7.16e-7. Fourth poles separated by at least 63.93 Hz. The centered vent
left the second mode at 571⅔ Hz. Moving it 40 mm in either direction
raised the mode by 1.19972 Hz. The extra phase matters on this geometry.

**IR86 verified** · `taloneth_apex_pressure`. The native reed uses
a bilinear oscillator and solves for the pressure drop across the slit.
The four stationary main legs collapse to a single cubic interpolation
kernel by convolution, accounting for the two reads after writing.
Recompute main length from target period, actual tip travel and filter
phase. The direct and native pressure measurements agreed within the
following bounds. Tiny differences are numerical, without experimental
uncertainty estimates for an acoustic instrument.

| Apex (mm) | Upstream window RMS, normalized pressure | Maximum relative error |
|---|---|---:|
| 80 | .429417, .774471, .757300, .754867 | 1.57e-12 |
| 60 | .257210, .723065, .727319, .727537 | 7.44e-13 |

Reusing 80 mm missed every held window by at least 43.44%.
The two numerical studies have different losses and boundaries.
The closed-vent pressure comparison does not establish register switching.

## Direct capture replay

Use the [archived tap](https://github.com/rl337/submediant/blob/f481773e8790ee1b54adfa8ec43d42e11917c533/scripts/apices/apex_host.mjs)
in a private copy of the pinned MIT repository (copyright 2026 iieo).
Place it beside oboe.mjs. Run `node instruments/apex_host.mjs` from
that copy with Node 24.22.3 on Linux. The host adds a read-only pressure
tap, zeros Wander and controls the exported tuning object. Repeat in a
fresh process. Both runs returned the same SHA-256 values. Decode each
raw file as 15360 little-endian doubles, then apply
[taps](../../tests/acceptance/apices.py) in 80, 60 order. The fixture
stores only observations. External files and raw captures stay local.

| Resource | SHA-256 |
|---|---|
| Pinned codeload tar.gz | ac621ee3850e44462ab7a6bba5da806103a26b7fdafead8116cd8ad91b8ac2a1 |
| oboe.mjs | d22da7eeb596df309741ac82a7b7af38e96f02c24e69b9620645c1d26fd53706 |
| oboe/presets.mjs | c751da8fa7b6370d43b0f8f4a7c5aa546527c74fa7013ec8afd2462743182247 |
| trumpet/dsp.mjs | c62cc89b7b6736ab223d0d3843fd4b279ae7742fee050324fb32a281c492f235 |
| 80.raw | 5adb12f9bbb13de0f5169c4f6c786658ca9c05e7cf13e76742eae761a74153af |
| 60.raw | 7b441f572572e1bc8492a0bf921fbeefc3a9d904bcff4079d19252a003091838 |
