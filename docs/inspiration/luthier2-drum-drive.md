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

## Controls and replay

The [protocol](https://github.com/rl337/submediant/commit/1f4798e31600aebbe224fe0f473c085de18bd0d8)
and [controls](https://github.com/rl337/submediant/tree/448fc745e5ba8f3b9225a5b6bbb70d2b5218a183/scripts/kick23)
precede the intervention. Use `PYTHONPATH=src:tests python -m acceptance run`
and the named ID at the [integrated revision](../requirements/stories/luthier2-experiments.md).
DrumDriveConfig owns PulseResonator, PedalImpact and PortWork.
The supplied ModalLoad and WireCoupling come from BridgeLoadingConfig
and TransferConfig. [Tests](../../tests/test_drum_drive.py) exercise
fresh providers and reject shifted tuning, sealed vents, disconnected
wires and forced short strokes.

For the float capture check out the controls revision separately. Point
DSP at the pinned ChowKick src/dsp directory. Run `mkdir -p build/kick`
then `bash scripts/kick23/build.sh "$DSP" build/kick` on little-endian
Linux. The capture contains six rows of 2400 little-endian floats
(rectangular then triangular at 1, 3 and 2 ms). Use
`PYTHONPATH=src python scripts/kick23/control.py` with SciPy for the
independent physical controls. DOP853 limits steps to 1/30000 s and
samples at 24 kHz. Compare by the stated tolerances across environments.
[Acceptance actions](../../tests/acceptance/drives.py) verify both
committed fixture hashes.

### IR22 verified · taloneth_kick_filter

Jatin Chowdhury's [ChowKick coefficients](https://github.com/Chowdhury-DSP/ChowKick/blob/4a11869c961f1580b6cf5e8be2eb3aebdb42b1d2/src/dsp/ResonantFilter.cpp#L90-L105)
and [linear processor](https://github.com/Chowdhury-DSP/ChowKick/blob/4a11869c961f1580b6cf5e8be2eb3aebdb42b1d2/src/dsp/ResonantFilterProcs.h#L53-L73)
are BSD-3-Clause. The isolated host directly compiles both routines
with scalar floats, standard trigonometry, fixed controls and zero state.
No JUCE, SIMD, smoothing, WDF drive, pitch linkage or saturation.
The native transfer function includes the slight attenuation inside
the feedback path. Across all six pulses the worst relative L2 was
0.000302 full and 0.000358 late or less. Shortening the held-out input
cost at least 55.19% over the full response.

### P22a verified · taloneth_kick_glide

Host and native counts matched. At 2 ms the apparent early shift
between pulses was 10.953 Hz while the late shift was 0.097 Hz.
The output peak during the drive is sensitive to feedthrough. This is
bias in a timing estimator, without any physical pitch or perception claim.

| Duration ms | Rectangular lag ticks | Triangular lag ticks | Rectangular late Hz | Triangular late Hz |
|---|---:|---:|---:|---:|
| 1 | 138 | 149 | 160.097 | 160.097 |
| 3 | 148 | 144 | 160.000 | 160.000 |
| 2 held | 136 | 145 | 160.000 | 160.097 |

### XK19 verified · taloneth_kick_hold

[Pajupilli kick](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/kick.h)
(Apache 2.0) motivated the two heads and restraint. PedalImpact uses
fixed-step RK4. Compression increases with relative head speed and
leaks through a prescribed conductance. Both counts (including the
initial impact) and duty matched the reference exactly. Worst level
change error was below 0.00067 dB. The largest isolated changes from
vent and pillow were 0.871 and 5.534 dB. A released beater returned
once in this undamped pedal model. The high buried counts illustrate
the synthetic restraint rather than a calibrated foot trajectory.

| Pedal | Vent | Pillow | Contacts | Duty % | Batter ΔdB | Front ΔdB |
|---|---|---|---:|---:|---:|---:|
| Released | No | No | 2 | 5.625 | −0.290 | −4.642 |
| Released | No | Yes | 2 | 6.406 | −5.825 | −7.568 |
| Released | Yes | No | 2 | 5.573 | −0.673 | −5.277 |
| Released | Yes | Yes | 2 | 6.354 | −6.095 | −8.439 |
| Buried | No | No | 9 | 34.635 | −0.978 | −1.614 |
| Buried | No | Yes | 10 | 40.313 | −3.994 | −2.617 |
| Buried | Yes | No | 9 | 34.740 | −1.250 | −1.580 |
| Buried | Yes | Yes | 10 | 40.885 | −4.225 | −3.020 |

### XK20 verified for wire motion and port measurements · taloneth_snare_tension

[Pajupilli snare](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/snare.h)
(Apache 2.0) and [PMS drums](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/drums.rs#L807)
(MIT or Apache 2.0) motivated isolating wire and impact paths.
WireCoupling uses eight substeps and centered velocities. We use wire
frequency as a tension proxy at fixed length and linear density.
Duty matched exactly and the largest decay error was 0.000431 dB
or less. The disconnected wire gave no contact and −2.737 dB on
both strikes. The rim and shell work measurements are reported below.
The minimum work prediction failed despite accurate measurement.

| Speed m/s | Wire Hz | Contact % | Head ΔdB |
|---:|---:|---:|---:|
| 0.15 | 230 | 31.67 | −2.842 |
| 0.15 | 350 | 42.81 | −3.705 |
| 0.90 | 230 | 36.35 | −2.814 |
| 0.90 | 350 | 54.58 | −2.954 |

### P03d refuted · taloneth_rim_budget

PortWork augments the spring system with a sinusoidal drive and
integrates signed force times velocity with eight substeps per tick.
Undriven external work was zero even when the other port moved through
the link. Adaptive net work was 1748.087 and 758.921 µJ for short rim
and shell pulses, then **0.170** and 3.244 µJ for long pulses.
Native errors were below 0.014 µJ. Changing duration altered rim work
by 99.99%, yet the long rim pulse missed the strict 1 µJ lower bound
in both calculations. The independent wire removal control above
also changed decay by up to 0.968 dB. Revisit the missed work prediction
only after separating gross and net transfer under measured cross-stick
and brush forces. Neither reduction implements a real brush or assigns
causes to fitted recording parameters.

### Source SHA-256

| Input | SHA-256 |
|---|---|
| ResonantFilter.cpp | b74268cfa4059f95143d4d26aa752810810a469c8e6608d392e432b0dd052a80 |
| ResonantFilterProcs.h | 3dd3761deeb324699ff747a2123641b5428f79343eeacac2e02e77246ac9ecda |
| kick.h | be6230b22eeaa70c76e93f621fd4f792c3cd026dcce8c55060978aebbeff0812 |
| snare.h | d481aeacd385ff680119f697ddbab3f138f74662aedaa28016e14ca49e8bcfa0 |
| drums.rs | f15dbb0e6340ec97f01618b916efee28529b7c64425885e29a0d49c663068996 |
