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
