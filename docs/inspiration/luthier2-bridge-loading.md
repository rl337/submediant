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

## Results and bounds

[Protocol](https://github.com/rl337/submediant/commit/bc413d7aaa2943f94d5a7517c82ab3db73eec705)
and [controls](https://github.com/rl337/submediant/commit/ae9fce933e4448bc1d15d6ed75b9a127e186557d)
precede the intervention. [BridgeLoadingConfig](../../src/submediant/bridge_loading.py)
owns ModalLoad and ParallelResponse. The existing FamilyBindings supply
BridgeAssembler. The [tests](../../tests/test_bridge_loading.py) substitute
absent springs, shifted poles and an always-running clock.

### XS08 verified · taloneth_load_split

The [G02 approximation](luthier2-modeler.md#g02--where-does-the-energy-go)
accounts for energy leaving a pinned mode. Its frequency stays fixed.
Here the signed bridge shear acts in both directions. The native state
matrix and independent quartic agreed within 5e-13 in both Hz and /s.
Every tested position missed the scalar pitch by more than 1 Hz on
even the nearer pole. At coincidence the split was 14.637 Hz.
Adding scalar loss on top of reciprocal transfer raised the mean loss
by another 123.08/s. Use intrinsic loss alone in this coupled model.

| Body Hz | Extra scalar /s | Coupled poles Hz | Losses /s |
|---:|---:|---:|---:|
| 200 | 1.156 | 197.237, 222.477 | 7.145, 1.709 |
| 205 | 2.050 | 201.684, 223.039 | 7.004, 2.047 |
| 210 | 4.569 | 205.850, 223.883 | 6.635, 2.612 |
| 215 | 17.333 | 209.552, 225.190 | 5.913, 3.530 |
| 220 | 246.163 | 212.557, 227.194 | 4.821, 4.819 |
| 225 | 17.278 | 214.723, 230.036 | 3.639, 6.197 |
| 230 | 4.562 | 216.149, 233.617 | 2.717, 7.315 |
| 235 | 2.048 | 217.067, 237.706 | 2.124, 8.105 |
| 240 | 1.155 | 217.674, 242.106 | 1.763, 8.661 |

These are damped poles. They do not guarantee two audible peaks at a
particular pickup or establish the detuning boundary outside this sweep.

### P01a verified · taloneth_idle_load

[FrankenSim](luthier2-sources.md#frankensim) supplied the concept of
unplayed components loading a support. No upstream code or measurements
are used. For the one-link model, damping the receiver changed donor
velocity by 81.32% relative to light damping across three frequencies.
Attachment versus disconnection differed by 87.82% relative to the
disconnected state. Removing the branch recovered the isolated velocity
within 7.13e-15 m/s. Maximum velocity and relative power errors were
2.43e-13 m/s and 4.45e-16 or less.

### P32a verified · taloneth_branch_swap

[Pelle Juul's Yaybahar](https://github.com/PelleJuul/yaybahar/blob/53cb71b465509732add3e04f9575c194203d4641/source/Yaybahar.cpp#L23-L100)
motivated two branches on a common donor. We reduce each extended
component to one coordinate. Swapping the damped membrane changed the
permuted velocities by less than 3.67e-15 m/s. Remote damping changed
the donor by 10.13%. Worst velocity error was below 5.85e-14 m/s
and power imbalance below 4.45e-16 relative. These are steady phasors,
separate from [dispersive propagation](luthier2-loop-phase.md).

### IR51 verified · taloneth_bank_clock

[Gabriel Soule's Resonarium](https://github.com/gabrielsoule/resonarium/blob/a4004aa67f1519adaf7c06447c2e441d145406d4/plugin/Source/dsp/WaveguideKernel.cpp#L505-L544)
was compiled directly as a standalone GPLv3 kernel. Observe the 440 Hz
solo output before bank normalization. With no audible lane on either
channel the kernel skips the block. A single muted resonator in a
nonempty bank keeps advancing. This distinguishes two uses of silence
that [P51a](luthier2-history.md) treated at the lane level.

ParallelResponse uses a cubic interpolation polynomial, bilinear low-pass
sections and a stationary closed-loop transfer function evaluated on
active samples. The public controls were delay 104.4854355 samples,
feedback 0.99478054, loop normalization 0.99999595 and post gain 1.
The loop and output cutoffs were 3 and 9 kHz. All silent windows were
zero and the maximum native suffix error was 6.15e-7 relative.
This establishes a solo response under fixed controls. The native
comparison evaluates a full trace offline. It does not cover retunes,
other topologies or the plugin's host lifecycle.

## Replay

Run `PYTHONPATH=src:tests python -m acceptance run` with any ID above
at the [integrated revision](../requirements/stories/luthier2-experiments.md).
For a fresh capture check out the [archived host](https://github.com/rl337/submediant/tree/ae9fce933e4448bc1d15d6ed75b9a127e186557d/scripts/load21)
separately. Set DSP to the pinned Resonarium plugin/Source/dsp directory
and run from that Submediant checkout with the research dependencies.

```sh
g++ -std=c++20 -O2 -I"$DSP" scripts/load21/bank.cpp "$DSP/WaveguideKernel.cpp" -o /tmp/resonarium-bank
PYTHONPATH=src:tests python scripts/load21/measure.py /tmp/resonarium-bank
```

The host reports delay, decay, two normalizations and 1536 signed samples
per row, ordered first by block size then by number of muted resonators.
The measurement checks against the digest-protected fixture. No external
kernel source is bundled.
