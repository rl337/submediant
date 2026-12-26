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

## Verified for the intact simulation and controlled disconnections

The [protocol](https://github.com/rl337/submediant/blob/205c8a7fed8c93ed48365ba3180013d76754f0c4/docs/inspiration/luthier2-bore-return.md)
precedes the [direct reference](https://github.com/rl337/submediant/blob/8f9fb453732b14808a7d2fc91172d40d32885b1a/scripts/xa25/reference.py)
and the [paired meter](https://github.com/rl337/submediant/blob/f8cb3f7f397dc2bcc3136c92af64bb8f7e71fe5e/src/submediant/wind_feedback.py).
The host runs in a private copy of the pinned source with one fresh
flute per condition. It samples the same `turb` as XA24. Opening the
return sets `jIn` to zero after sampling its uncut value. Disabling
feedback removes the window velocity input to acoustic displacement
and jet history while the window and bore still evolve. Both cuts leave
the turbulent drive identical to the intact one. The simulation remains
a numerical reference with no microphone, room or performer validation.

For every attack, the original jet fit agreed within 1.48e−17 m/s.
All twenty dry pressure and output onset pairs matched XA20. The first
pressure crossing was at frame 384 and the first sound crossing at
522. The last admissible frame before the earliest pressure crossing
was 383, leaving 95 frames between the exclusive cutoff and that bound.
The pressure balance residual stayed below 2.45e−15 Pa over 23,040
samples. Opening the return produced zero applied contribution with
uncut peaks of at least 0.09465 Pa. Removing feedback changed the
pressure trace by at least 9.959e−6 Pa in peak absolute difference.

| Measurement over 80 rows | Worst error |
|---|---:|
| Jet components and RMS | 5.21e−18 m/s |
| Pressure components and RMS | 4.45e−16 Pa |
| Wrapped pressure lead where defined | 1.78e−15 rad |
| Growth divided by max(1, target growth) | 2.28e−15 |

All twenty intact phases resolved. Silence and the zeroed return
had no pressure phase or pressure growth. The four 8 ms ramps in
each cut crossed the relative pressure threshold within the first
288 frames. These eight rows test disconnection only. Use independent
intact grids for RE25 and RE26 and recheck the cutoff on every attack.
RE18 and RE19 remain refuted. RE11 still needs a verified forecast.

The first calibration applied a twofold amplitude step while checking
a steady sinusoid's phase. The finite-window fit missed the ideal
delay by 0.000788 radians. Separating the stationary delay control
from the growth control gave errors below 2.78e−17 radians and
4.45e−16 in growth. No external target, timing or gate changed.
The phase of a changing envelope remains a windowed estimate.

## Replay

Use the [executable story](../../tests/fixtures/acceptance/junction/bore_contribution.json)
with research dependencies. For exact replay use `f8cb3f7f397dc2bcc3136c92af64bb8f7e71fe5e`.

```sh
PYTHONPATH=src:tests python -m acceptance run taloneth_bore_contribution
```

For external regeneration use a fresh destination and GCC 14.2.0 on
Linux. Set `PJ` to a checkout containing Pajupilli revision
`066976b4340ef19eb4c53dccdb098b36f41644bf` with matching source files.
The [host recipe](https://github.com/rl337/submediant/blob/8f9fb453732b14808a7d2fc91172d40d32885b1a/scripts/xa25/probe.sh)
uses the archived attack and crossing controls from `dec7828`. It
checks source blobs, compiles in the destination and compares two
independent runs. Keep the full records local. Only window moments,
reference fits, onset times and diagnostics are in the public fixture.

```sh
rev=8f9fb453732b14808a7d2fc91172d40d32885b1a
d=build/xa25-replay
mkdir -p build && mkdir "$d"
git show "$rev:scripts/xa25/probe.sh" > "$d/probe.sh"
git show "$rev:scripts/xa25/reference.py" > "$d/reference.py"
PJ="$PJ" bash "$d/probe.sh" "$d/run"
OPENBLAS_NUM_THREADS=1 python "$d/reference.py" "$d/run"
cmp "$d/run/xa25-pajupilli.json" tests/fixtures/wind/xa25-pajupilli.json
```

Both raw observations had SHA-256
`770721a666434e2bebcffb10e556009d85678d58429f1da935538acf76df55d5`.
The public fixture had SHA-256
`80653fa3154233bfb27b120f13c7504e834928f23a2811460336cc0d238cd4c8`.
