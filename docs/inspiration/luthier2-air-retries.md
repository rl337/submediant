# Batch 33 · Timing and frequency resolution

## Registration at 98f2b5b

**RE52.** Can a second incoming wave observation recover reliable travel
from turbulence during [Pajupilli](luthier2-jet-timing.md#replay) attacks?
Keep the eight development prefixes and all [XA37](luthier2-jet-search.md)
gates. Require zero mistaken controls including all named warnings, 12 clear
and 60 adverse cases with seeds 41 and 53. Retain the default grid and
support. Change only the receiver to the face four cells farther down the
bore, using the same pressure and flow decomposition. On two independent
copies of each attack add a single +0.1 m/s perturbation to the turbulent
jet at frame 48 or 176. Use the strongest absolute differential return over
0–32 frames as a timing reference. Require unique interior peaks, no change
before injection, and both references and the unperturbed lag within one
frame of each other. Require at least one accepted reading per aim and ramp
pair. The pulse measures a simulated response peak, including the exciter
and scattering. It cannot establish a real jet's flight time. No forecasts.

**RE42.** Test whether the [P70b](luthier2-hole-network.md) tie disappears
on the [XA32](luthier2-hole-sweeps.md) grid. Preserve the 1 Hz control.
At 0.125 Hz rerun each ±20 mm entrance fit, keeping the low peak within
two bins. Compare the original three upper metrics on the new grid with
strict reductions per spacing and absolute limits of 1e−7 rad, one bin and
1e−6 dB. Also require improvement in quartic upper peak centers against
the direct brackets with 1/65536 Hz uncertainty. Reserve 55 mm.

**RE50.** Keep the [NF14](luthier2-vent-sweep.md) 0.5 Hz control. Repeat
all four fingerings at 0.125 Hz and compare the first three peaks and dips
with [XA34](luthier2-extrema.md) interpolation on each side. Require strict
improvement in worst error per fingering, ≤0.125 Hz absolute, and ≤1%
complex error at reference bins. Record raw bins as a resolution control.
Reserve a 490 mm tube of radius 8 mm with 250 and 360 mm hole positions,
keeping chimney lengths, radii, air and radiation unchanged.

## RE52 · Rejected timing observations

A flute designer needs to distinguish turbulent motion at the jet from
sound returning through the tube before using its timing to predict how a
note starts. The earlier method found a match for every attack, including
ones so ambiguous that selecting a different noise realization moved the
estimated lag.

**Coverage refuted. Travel unresolved.** Both receivers returned 0/2
usable pairs in each aim × ramp group. All 12 clear sweeps retained
exact delays with 6 Hz maximum pitch error. All 60 adverse controls
were rejected with their required warnings. No forecast attack was read.

| Aim µm | Seed | Ramp ms | Original → distal lag, frames | Original → distal signed correlation | Pulse lags, frames |
|---:|---:|---:|---:|---:|---:|
| 0 | 17 | 8 | 3 → 0 | .07915 → .06729 | 32, 21 |
| 0 | 17 | 32 | 5 → 4 | −.06008 → −.03669 | 32, 28 |
| 0 | 29 | 8 | 3 → 0 | .34646 → .33789 | 32, 21 |
| 0 | 29 | 32 | 3 → 0 | .35222 → .34092 | 32, 28 |
| 100 | 17 | 8 | 3 → 0 | .07914 → .06719 | 32, 21 |
| 100 | 17 | 32 | 5 → 4 | −.06016 → −.03675 | 32, 28 |
| 100 | 29 | 8 | 3 → 0 | .34641 → .33779 | 32, 21 |
| 100 | 29 | 32 | 3 → 0 | .35220 → .34090 | 32, 28 |

The new unperturbed observations are below .70 even without the pulse test.
The disturbance and pressure histories matched before injection. Every
early response peaked at the upper bound. No peak pair qualifies as
calibrated timing. Before any growth or carrier forecast, locate the full
return independently on a longer calibration run, then check whether it
can be observed inside the unchanged causal forecast window. No noise,
ambiguity or edge limit changed.

## RE42 · Exterior interaction

A woodwind maker can compensate one resonance by changing the inlet length.
If that also predicts the higher resonances, extra coupling between open
holes might add nothing useful. The original 1 Hz test left the retuned and
coupled networks tied on upper peak frequency at 120 mm.

**Verified on the finer numerical reference.** At 1 Hz the original
retuned errors were 1, 0 and .5 Hz in the first three rows versus zero
for the coupled network. On the finer grid every retuned first peak was
on the reference bin. The table shows upper-band errors of the retuned
control. The directed coupled model reduced every row to ≤5.86e−14 rad
RMS phase, zero binned frequency error and ≤6.76e−15 dB mean absolute
depth error. Quartic errors are mean absolute deviations from direct
bracket centers before uncertainty. Adding 1/65536 Hz to the candidate
and subtracting it from the control still leaves all four improved.

| Gap mm | Inlet offset mm | Phase rad | Two peaks Hz | Two minima dB | Quartic Hz, retuned → coupled |
|---:|---:|---:|---:|---:|---:|
| 30 | .40071 | .036742 | 1 | .515545 | .960533 → .00000146 |
| 120 | .09289 | .012406 | .125 | .615592 | .182043 → .00000144 |
| 70 | .16505 | .017169 | .375 | .635745 | .348656 → .00000338 |
| 55 held | .21190 | .022033 | .500 | .555857 | .555096 → .00000379 |

The first run accidentally used the default reciprocal foot. Its phase
errors were .00345–.00508 rad and depth errors .06396–.16800 dB, failing
the limits. The [original adapter](../../tests/acceptance/holes.py)
explicitly uses the host's directed foot. Restoring that setting matches
the registered comparison. The driver preserves the reciprocal result
as a sensitivity control. The held gap was already observed in that
diagnostic run. No fit rule, spacing or threshold changed.

## RE50 · Closed chimney correction

An instrument designer needs to know whether modeling the trapped air and
junction mass under a closed pad matters as much as modeling the radiation
of open holes. On the 0.5 Hz grid the closed tube had no detectable
difference between the two models. The distal, both and proximal controls
missed by 49, 85.5 and 39 Hz respectively, reduced to zero bins by the
corrected model.

**Verified for both tubes at 0.125 Hz.** All eight worst frequency errors
fell strictly. The closed improvement is visible even in raw bins, before
interpolation. The table uses Hz for worst absolute deviations across the
first three peaks and three dips. Complex error is the largest relative
impedance discrepancy of the corrected response at the six host bins.

| Tube mm | Open holes | Raw ideal → corrected | Interpolated ideal → corrected | Complex error |
|---:|---|---:|---:|---:|
| 540 | Neither | .500 → 0 | .452230 → 5.68e−14 | 2.62e−13 |
| 540 | Distal | 49.375 → 0 | 49.333856 → 1.14e−13 | 8.15e−13 |
| 540 | Both | 85.250 → 0 | 85.214420 → 1.14e−13 | 1.39e−13 |
| 540 | Proximal | 39.125 → 0 | 39.093731 → 0 | 8.59e−14 |
| 490 held | Neither | .500 → 0 | .465160 → 1.14e−13 | 2.75e−13 |
| 490 held | Distal | 52.125 → 0 | 52.110070 → 2.84e−14 | 6.11e−14 |
| 490 held | Both | 84.750 → 0 | 84.732109 → 1.14e−13 | 2.12e−13 |
| 490 held | Proximal | 44.000 → 0 | 44.018191 → 0 | 1.57e−13 |

The two tube studies establish agreement under shared solver assumptions.
Neither establishes measured acoustic fidelity or changes equipment defaults.
The original coarse ties remain part of the record.

## Replay

Check out [the one-off driver at 4a078b7](https://github.com/rl337/submediant/blob/4a078b7/scripts/b33_air.py)
with full Git history. It reuses the archived probe and direct sweeps.
The [Pajupilli reference](luthier2-jet-timing.md#replay) uses GCC on Linux.
Set PJ to that pinned checkout and ACMT to the absolute path of the
[ACMT files](luthier2-hole-sweeps.md#replay) for Octave 9.4.0.
Use the [OpenWInD environment](luthier2-vent-sweep.md#replay) and a fresh
output path. The measurements use the existing injected observers and
solvers. No external source or rendered sample is bundled.

```sh
export PYTHONPATH=src:tests OPENBLAS_NUM_THREADS=1
python scripts/b33_air.py build/luthier2/air33-new
python -m unittest test_jet_quality test_jet_search test_jet_timing \
  test_hole_network test_hole_sweeps test_vent_sweep test_wind_valve
```

All 18 focused tests passed. Independent runs reproduced these SHA-256
values on Linux with Python 3.13.18, NumPy 2.5.5 and SciPy 1.18.1.

| Observation | SHA-256 |
|---|---|
| Pajupilli observation JSON | `7631e21c5c0b576fa727ff8029b8504da777eab808daa5764146024a72e580e3` |
| ACMT sweeps then local 30, 120, 70, 55 text | `694c7945ed71fc16dd1c223cf02e6a04c5b9444ad7c755b4e178c07ab7e135f6` |
| OpenWInD 540 mm complex arrays in table order | `5277063c70ae963bc875fc76a60acb5c5751cbfd9a86fa9244598ee2bbe0e451` |
| OpenWInD 490 mm complex arrays in table order | `bb5cf2599454fe60539f06bba94d3e59fe3404483171f100182657a4e01c9564` |

### Additional sealed spacing

The initial reciprocal run exposed the 55 mm case. To test generalization
after correcting the adapter, reserve **85 mm** as a fresh spacing. Run the
exact directed and reciprocal comparisons from `4a078b7` with 85 replacing
55 in the four gap-specific literals only. Keep both controls and every
threshold. Score once and retain the outcome even if it fails.

Registered at `f20fb44`. **85 mm passed.** At .161827 mm inlet correction
the first peak coincided. Upper phase error fell from .016658 rad to
2.44e−13, upper peak error from .3125 Hz to zero, depth error from .68428
to 3.38e−15 dB and quartic error from .244411 Hz to .00000604 Hz.
Reciprocal phase error remained .004441 rad. Both ACMT output sets hashed
to `3dec05d6e84233b763cc3f6fc4ba9b8fa874dad3fd548f34955236a71c8cc343`.
