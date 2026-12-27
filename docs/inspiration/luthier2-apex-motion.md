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
