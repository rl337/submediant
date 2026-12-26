# XA25 — Measure the flute bore’s contribution before onset

## Protocol frozen on 9c58455

[RE18 and RE19](luthier2-jet-phase.md) failed to predict onset from
jet turbulence alone. Can a meter recover a second, synchronized signal
from the bore without shifting either clock or seeing the attack?
Test agreement with an external simulation. A pressure measurement by
itself says nothing about improved onset prediction.

Use [Pajupilli](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/flute.cc#L706-L824)
(Apache-2.0). At the embouchure junction, record the signed contribution
of net incoming bore flow to the midpoint pressure equation,
`jIn / (2 fs C)` Pa. This term excludes the cell's stored pressure and
the current window load. It combines both sides of the junction. It
does not separate a single traveling wave or represent radiated pressure.
Independently recover it from `(pNew − pOld)/2 + Qmid/(2 fs C)` before
rounding the updated pressure to float. Use the same sample's turbulent
jet velocity in m/s as in [XA24](luthier2-flute-boundary.md).

Use the twenty XA24 combinations of aim 0 and 100 µm, seed 17 and 29,
and ramp 8, 18, 32, 46 and 60 ms. Keep all holes open, edge distance
6 mm, 500 Pa final supply, dry output, 48 kHz and 300 ms support.
Run each twice in separate processes. Require identical files. For
the intact flute use frames [0,288), ending at least 95 frames before
the earliest archived onset bracket. Recheck the dry pressure and
output 5% crossings. Give the following diagnostic controls identical
support without assigning them the intact onset.

- Zero lung pressure must silence both channels.
- Open the return path by zeroing the incoming term before the solve.
  Require zero applied pressure contribution despite nonzero upstream flow.
- Disable acoustic feedback into the jet history and displacement while
  keeping the bore active. Require nonzero pressure distinct from intact.
  Preserve the turbulence drive across all three driven conditions.

Freeze the direct least-squares reference at 1310 Hz on the uninterrupted
clock before implementing the paired meter. First verify conservation
within 1e−10 Pa per sample and reproduce the XA24 jet coefficients
within 1e−10 m/s. Use six 48-frame local projections per channel.
Require both signed components and RMS within 1e−10 in each channel's
units. Compare pressure phase minus jet phase using `cosine − i sine`.
Require circular error at most 1e−8 radians above 1e−12 amplitude in
both channels. Otherwise phase must be undefined. Require all twenty
intact pairs to resolve phase. Calibrate on known sinusoids and a
one-frame lag. Reject unmatched clocks and incomplete windows.
Retain every case. No training or coefficient fitting beyond the
specified projection.

For RE25 readiness also fit the first and last three windows separately.
Compare final to initial amplitude ratios within 1e−8 relative or
absolute error, using the same floor on the denominator. A doubled
sinusoid must give two. Silence must give no ratio.
