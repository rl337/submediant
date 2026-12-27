# Off-grid contact and hand-drum gestures

## Frozen protocol on 2d637c9

All trials compare isolated numerical responses at matched coordinates.
Use every case without delay or amplitude fitting. These are comparisons
with independent controls. No listening or equipment change is claimed.

* **P44a**. The interpolated velocity and a force distributed by its
  transpose should conserve instantaneous power even with missing cells.
  Use the four corners in lower-left, lower-right, upper-left, upper-right
  order at local fractions 0.25 and 0.75. Test full support, missing
  upper-right, bottom edge and lower-left only. Measure all four unit
  velocity probes and both signs of 1 N. Require velocity agreement with
  Tao below 1e-7 m/s, missing loads exactly zero and force and power
  imbalance below 1e-12 N and W. Tao's isolated corner force write
  should lose over 0.1 N on at least one incomplete support. Separately
  check whether the fully connected cell's actual force footprint sums
  above 1.1 N for a positive 1 N input.
* **IR44**. Predict the signed node displacements in Tao's eight-neighbor
  grid from a single initial unit force at (2,2), (2.25,2.75) and held
  (3.6,1.3). Run 128 ticks on a free 7 by 6 grid, mass 8, velocity
  multiplier 0.997. Compare against the original cell, interpolation
  and instrument updates. Require relative L2 below 0.001 per trace.
  Omitting cell force spreading should cost over 0.1 relative per case.
  Rounding the held position must cost over 0.01. Use Tao's model units.
* **XK23**. A centered elliptical palm should split angular modal energy
  during a 50 ms hold but leave the original damping after release.
  Use a unit-mass-normalized 200 Hz pair with local shapes x/R and y/R,
  R = 0.1 m. Rotate 40 and 10 mm semi-axes through 0, 45 and 90 degrees
  with 1000/s area-averaged velocity drag. Launch both velocities at
  1 m/s with zero displacement. Require the absolute x-energy share
  change from 0 to 90 degrees above 0.3, diagonal share within 0.001
  of half and relative total mechanical energy error below 1e-6 against
  an independent damped oscillator solution. Intrinsic amplitude loss
  is 3/s. Over 50 ms after release require the envelope rate within
  1e-6/s of that value at each angle. A circular palm of equal area
  must leave equal shares within 1e-8.
* **P45b**. At 24 kHz vary duration (6 or 48 samples of equal-impulse
  raised cosine) independently of the receiver filter (identity or
  taps 0.5, 0.5). Drive a synthetic 200 and 3600 Hz pair with amplitude
  loss 20/s and equal unit impulse velocity. Compare 1024 velocity
  samples and filtered observations to analytic convolution within 1e-8
  relative L2 on all four paths. Require the force change to alter dry
  velocity by over 10%, the filter to alter observed velocity by over
  1% on the short impact and filter selection alone to leave the dry
  response exactly unchanged. No IR or plugin asset is used.

## Controls before intervention

The direct Tao probe observed sums of 0.1875, 0.25, 0.8125 and 1
for the isolated writes from one to four corners. With four corners on
a connected grid the same input summed to 4.41843987 after neighbor
distribution. This is distinct from the isolated power experiment.

The independent two-axis solution gave modal energy pairs
(0.050149, 0.326886), (0.050149, 0.050149) and
(0.326886, 0.050149) J in angular order, versus (0.224668, 0.224668)
J for every circular control. Analytical impulse convolution gave
1.00711 relative dry contrast and 0.22813 relative filter contrast.

## Results and scope

The [protocol](https://github.com/rl337/submediant/commit/98355bac4931155c74703283def236a41c032e62)
precedes the [controls](https://github.com/rl337/submediant/commit/bdc222d3adc1912e6a1324113fdbf8ee67136bf9).
[PalmMotionConfig](../../src/submediant/palm_motion.py) owns these
offline services. [Unit checks](../../tests/test_palm_motion.py) reject
lost force, omitted spreading, an absent hand and a bypassed filter.

### P44a verified · taloneth_contact_power

Mark Pearson's [Tao access point](https://github.com/MindBuffer/tao/blob/2b0941882bd51598a5bd6a08f02a7927f13615dc/libtao/TaoAccessPoint.cc#L120-L198)
fills missing velocity corners before interpolation. It drops their
[force shares](https://github.com/MindBuffer/tao/blob/2b0941882bd51598a5bd6a08f02a7927f13615dc/libtao/TaoAccessPoint.cc#L285-L294)
if no cell exists. ContactPatch assigns absent shares to the nearest
populated corners, splitting ties. Reading and writing with this same
vector matched all four velocity bases exactly, balanced both power
and applied force exactly in all 32 probes, and never loaded missing
corners. The original one-corner write lost 0.8125 N in isolation.
The [Tao cell](https://github.com/MindBuffer/tao/blob/2b0941882bd51598a5bd6a08f02a7927f13615dc/libtao/TaoCell.cc#L30-L43)
also excites its neighbors. Its connected response therefore represents
a larger footprint. We do not claim reciprocal work for that footprint.

### IR44 verified · taloneth_grid_strike

The independent host compiled the original [grid force](https://github.com/MindBuffer/tao/blob/2b0941882bd51598a5bd6a08f02a7927f13615dc/libtao/TaoInstrument.cc#L627-L662)
and [position](https://github.com/MindBuffer/tao/blob/2b0941882bd51598a5bd6a08f02a7927f13615dc/libtao/TaoInstrument.cc#L786-L805)
methods including the access and cell operations. The harness built
the neighbor links, disabled graphics and chose the local corner cells.
VibratingGrid computes a free graph Laplacian and convolves the initial
bilinear load with the separately supplied footprint. Orthogonal and
diagonal neighbors receive 1/2 and 1/2.82 of each local share. The
table compares every node after every update with no alignment or
rescaling. Rounding the held point to (4,1) cost 0.017585 relative.

| Grid coordinates | Full relative error | Without spreading |
|---|---:|---:|
| 2, 2 | 2.10e-6 | 0.773620 |
| 2.25, 2.75 | 1.90e-6 | 0.773604 |
| 3.6, 1.3 | 2.62e-6 | 0.773603 |

This reproduces the isolated free lattice under an imposed load in tick
units. Instrument geometry selection, continuous-coordinate lookup,
devices, locked edges, joined cells and audio rendering are excluded.

### XK23 verified · taloneth_palm_angle

[Pajupilli hand drums](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/handdrum.cc#L693-L704)
(Apache 2.0) motivated contact geometry. PalmDamping integrates a
four-state system with a damping tensor equal to the ellipse's
area-normalized second moment times drag divided by radius squared.
An independent solution rotates velocities into the palm axes and
uses two scalar damped sinusoids. The x shares at 0, 45 and 90 degrees
were 13.3008%, 50% and 86.6992%. Circular controls stayed at 50%.
Total energy relative error was below 6.72e-14. The norm of velocity
plus intrinsic loss times displacement, paired with damped angular
frequency times displacement, decayed at 3/s within 6.32e-13/s after
release. No continuing damping or change in modal stiffness was applied.
These synthetic linear angular shapes do not calibrate a measured hand.

### P45b verified · taloneth_gesture_filter

[JoeCleveland's Darbuka Plugin](https://github.com/JoeCleveland/Darbuka-Plugin/blob/64087aa57a35588cefa9720f2f1d7fec814efedc/source/PluginProcessor.cpp#L135-L202)
routes gesture to both force and convolution. No top-level license was
located. Only the routing idea is used. GestureResponse computes exact
sampled velocity section coefficients from state transitions and filters
the resulting dry sum separately. The first pulse sample is at the
center of the first force interval. Analytical convolution uses velocity
immediately after each impulse. Maximum dry and filtered waveform errors
were below 7.41e-13 relative. The dry change from duration was 1.00711
relative and the short-strike change from filtering was 0.22813 relative.
Changing filters left dry motion identical. This is a synthetic contrast,
without real gestures, plugin execution or sampled impulse responses.

## Replay

Run `PYTHONPATH=src:tests python -m acceptance run` with a story ID
above at the [integrated revision](../requirements/stories/luthier2-experiments.md).
To rebuild, check out [the capture revision](https://github.com/rl337/submediant/tree/bdc222d3adc1912e6a1324113fdbf8ee67136bf9/scripts/palm23)
separately. Set TAO to the pinned GPLv2-or-later source directory.
Run from that Submediant checkout with GCC and NumPy.

```sh
work=$(mktemp -d)
root=$PWD
cp "$TAO"/include/TaoAccessPoint.h "$TAO"/include/TaoCell.h "$work/"
cp "$TAO"/libtao/TaoAccessPoint.cc "$TAO"/libtao/TaoCell.cc "$TAO"/libtao/TaoInstrument.cc "$work/"
(cd "$work" && bash "$root/scripts/palm23/run.sh")
python scripts/palm23/control.py "$work/original.txt"
```

The original float traces were printed to nine significant digits
and restored as float32. Repeated host runs produced the same text.
The [actions](../../tests/acceptance/palms.py) verify the frozen
NPZ hash. Compare new captures numerically within the stated gates.

| Input | SHA-256 |
|---|---|
| TaoAccessPoint.cc | 4472ddd40ad1ffc51f469460ef526e7df7f805273646eb5d179763e575aa2626 |
| TaoCell.cc | 5466d466712710ae4f5601187f23f74d7e1d97442253fc19fb1d531ea3e2d229 |
| TaoInstrument.cc | a81e7a51463b5aaacc439a09582463464fd66eebd189c0a67b9af20fa935eb60 |
| Tao.h | 1ee7abade93deabf3092928b53cf45e041cec2e701be1f48f5daa46695d9c250 |
| TaoAccessPoint.h | ba89149a0a9938fe4efce007bcd00cd053537ab62997e7f0efeb466e5156db90 |
| TaoCell.h | 75d78028092dde6723c5468d838525963b31acde861c20f2440a609a7ade3178 |
| handdrum.cc | 5fddc12372ecff2c84b450bd3e63867a36ade4f72e5980f3d53f656c5511292a |
| PluginProcessor.cpp | 39efed517cd3fbe618c48146ca28b9bb90c078ade53ee563a08071949667fba7 |
| original.txt | 43fc1fd9df23255de275a3d1b623ca60f1af787f3e32f937546bcc5a16238bd9 |
