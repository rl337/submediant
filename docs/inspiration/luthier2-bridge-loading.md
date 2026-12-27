# Strong loading and silent receivers

## Frozen protocol on d3d0d09

All are offline comparisons. Use the worst result over each declared
set unless otherwise indicated. No observation changes performance defaults.

* **XS08**. Sweep a 50 g body pole with Q 80 from 200 to 240 Hz
  in 5 Hz steps through a 220 Hz, 0.65 m string of density 0.004 kg/m,
  intrinsic loss 1/s and participation 0.65. The G02 scalar model
  cannot split the partial. Require both reciprocal pole frequencies
  and losses within 1e-6 Hz and 1e-6/s of the independent two-mode
  determinant. Require splitting above 10 Hz at coincidence, both
  poles at least 3 Hz from G02 there and over 1/s excess mean loss
  when G02 is also applied there. Report every setting with a nearest
  pole more than 1 Hz from G02.
* **P01a**. Drive a 220 Hz donor, attach a passive 221 Hz receiver
  by a spring and increase only its damping. Compare complex velocity
  at 210, 220 and 230 Hz against scalar impedance elimination. Expect
  over 5% relative donor change across the sweep for both damping and
  disconnection. Require exact isolation to 1e-12 m/s after detachment.
* **P32a**. Give the donor two identical spring and membrane paths.
  Increasing one remote membrane's loss should change donor velocity by
  over 1% relative across the sweep. Swapping branches must exchange
  velocity traces within 1e-10 m/s. For both branch studies use 1 g
  modes, 2/s baseline and 40/s raised amplitude loss, 100 N/m links,
  unit force. Each long branch has a 230 Hz spring mode then a 215 Hz
  membrane. Require all complex velocities within 1e-9 m/s of recursive
  elimination and relative input versus dissipated power error below 1e-9.
* **IR51**. Run the pinned Resonarium kernel at 48 kHz. Feed an impulse
  to two parallel resonators at 440 and 660 Hz, capture the first solo
  lane over 1536 ticks, silence ticks [256,768), then restore. Compare
  uninterrupted, one muted and both muted at 32 and 128 tick blocks.
  With a second audible lane, solo should resume the uninterrupted
  tail. With zero total gain the bank should instead resume the paused
  loop. Require exact silence, host suffix agreement with the respective
  controls within 1e-6 relative L2 and a wrong-clock error over 10%.
  Require native prediction within 0.1% relative L2 on every suffix.
  Take delay, decay and filter normalization from the public cache,
  retaining the default low-pass controls. No reassignment or pitch fit.

## Independent controls before intervention

The unchanged G02 rate in inverse seconds at coincidence is 246.16304
above intrinsic loss. The two-mass determinant gives 212.55668 and
227.19376 Hz at losses of 4.82080 and 4.81858/s. At the endpoints even
the closer pole misses 220 Hz by 2.47674 and 2.32595 Hz. Recursive
impedance elimination predicts relative donor changes of 81.32% for
damping the short branch and 10.13% for damping a long branch. Attaching
the lightly damped receiver changes the disconnected response by 87.82%.
Swapping the long branches leaves the donor unchanged.

The directly compiled C++ bank produced identical resumed suffixes to
the respective uninterrupted and paused controls at both block sizes.
Comparing the paused case against continuous advancement costs 148.35%
relative L2. Solo buffers were initialized to zero before each call.
The all-muted branch leaves the caller's destination untouched.
