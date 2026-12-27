# Isolating drum drive, support and apparent pitch

## Frozen protocol at 2d637c9

Use 24 kHz, double precision except direct float capture. No peak
normalization, time fitting or production playback changes. Preserve
every case. All limits below apply per case unless a contrast is named.

* **IR22**. Will a stationary linear resonator predict a held-out drive?
  Compile [ChowKick](luthier2-sources.md#chowkick) linear processor and
  coefficient calculation at 160 Hz, Q 0.5, damping conductance 0.02.
  Use unit-sum rectangular and symmetric triangular pulses (midpoint
  samples), 1 and 3 ms then held 2 ms, observe 100 ms. Require under
  1% relative L2 on each full output and suffix from 10 ms. Replacing
  held duration with 1 ms must cost over 10% on each full trace.
* **P22a**. Pulse shape alone should move apparent early frequency by
  over 3 Hz at 2 ms while the free frequency changes by less than
  0.5 Hz. Use the same controls. Time from maximum during the pulse to
  the positive maximum in [0.75,1.75) nominal periods from strike.
  Compare with average peak spacing between 20 and 95 ms. Require
  early peak lag within one tick and late frequency within 0.5 Hz
  of the independent host. A drive maximum need not be a modal peak.
* **XK19**. At fixed 1 m/s entry, burying a 50 g beater should increase
  contact duty and repeat impact count compared to releasing it.
  Couple two 40 g heads at 65 and 89 Hz by a 3000 N/m leaking air
  spring. Cross restraint (1 kN/m pedal spring to −5 or +5 mm),
  vent (0 or 0.01 m², loss 343 A/(4 × 0.06) per second) and pillow
  (0 or 20/s added to batter amplitude loss). Both heads otherwise
  lose 6/s. Pad stiffness 30 kN/m. Count positive force runs over
  80 ms. Compare RMS velocities over 5–25 and 60–80 ms in dB for
  both heads. Require at least 0.1 dB change on one or more heads
  for vent and pillow separately. Against adaptive integration require
  exact counts, duty within 0.002 and levels within 0.05 dB.
* **XK20**. On a 30 g 180 Hz head at 0.15 and 0.9 m/s, compare
  2 g wires at 230 and 350 Hz (25 µm gap, 4000 N/m unilateral
  contact). Both amplitude losses are 12/s. Require nonzero contact,
  at least 0.005 duty change on at least one velocity and different
  decay by over 0.05 dB on at least one velocity. Compare 0–10
  and 30–40 ms head RMS speeds over 40 ms. Require duty within
  0.002 and decay within 0.05 dB of adaptive integration.
* **P03d and XK20 work control**. Separate transient forces from any
  fitted audio. Keep a 20 g 420 Hz rim linked to a 60 g 210 Hz
  shell by a 6000 N/m spring, losses 12/s. Apply isolated equal
  impulse (0.01 N s) half-sines to rim and shell ports, 1 ms
  cross-stick and 8 ms brush surrogates. Measure net work at each
  port, repeat with rim input removed. Require work within 1 µJ of
  adaptive integration, zero work at undriven ports, over 1 µJ
  positive work at each driven port and over 10% change of rim work
  with duration. Separately disconnect wires on both snare strikes.
  Require zero wire duty and over 0.01 dB head decay change on at
  least one connected row. These are isolated mechanical controls,
  without brush bristle noise, fitted samples or shell radiation.
