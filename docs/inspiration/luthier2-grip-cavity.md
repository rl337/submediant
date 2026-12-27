# Moving grips and resonant openings

## Protocol before implementation

These are independent absolute agreement studies, all cases required.
No fit, registration shift or playback change. Use binary64 for the
reduced models. Equations specify ideal targets with no measurement
noise. Numerical tolerances allow roundoff. The direct firmware body
test allows additional error for float32 and approximate math.

* **XK25** A moving cowbell grip changes the energy split even at
  matched total energy. Launch three modal energies 1, .7, .4 mJ.
  Over 40 and 80 ms sweep signed participation from (1, .2, -.3)
  to (.1, .4, .9) linearly at peak amplitude loss 30/s. Compare
  the intermediate and final energy vectors to independent quadrature
  within 1e-10 mJ. An equal fade must miss by over 5 percentage
  points of energy share at both times. Keep zero grip invariant.
* **XK26** A wooden block roof and a neck plug give two moving
  resonances straddling the vented roof. Use masses .005 and .00007 kg,
  effective areas .003 and .0002 m², a 520 Hz bare roof, 141120 Pa
  bulk modulus and 200, 350 and 500 cm³. Match the independent
  quadratic roots and pressure-release roof within 1e-7 Hz.
  Require each branch to fall by over 1 Hz per volume step and clear
  the bare frequency by over 1 Hz, with zero pressure coupling
  removing the extra resonance.
* **P48a** Box aperture changes the air center and independently
  muffles the direct path. At 0, 50 and 100% hand cover require
  agreement with ideal 210 Hz square-root area tuning within 1e-7 Hz
  and prewarped analog low-pass magnitude at 5 kHz within 1e-6 dB,
  with over 100 Hz and 30 dB endpoint drops. Require a solid board to
  have no air branch and unchanged output.
* **IR48** A native box body should reproduce FM1 Fimba's left body
  output under the same analytical tine drive, even at reserved 73%
  cover. Compare 0, 50, 100 and 73% against direct host measurements.
  For each of four consecutive 512-frame windows retain RMS and
  complex mean projections at 196, 1210 and 4120 Hz. Require relative
  vector error under 0.1% per window, two identical fresh host runs
  per cover and over 10% discrepancy using open cover on the reserve.
  No other engine stages are claimed.

## Results

The [controls and host](https://github.com/rl337/submediant/tree/fd9a9a6175030997c18c2a2393d1acae24e623ab/scripts/gripcavity)
precede the native implementation. The [native services](../../src/submediant/grip_cavity.py)
are opt-in probes owned by GripCavityConfig. Every verdict below concerns
absolute agreement on these controls. None measures improvement in studio
playback. Run `PYTHONPATH=src:tests python -m acceptance run` with any
story ID below at the [batch revision](../requirements/stories/luthier2-experiments.md).

### XK25 verified · taloneth_cowbell_grip

[Pajupilli's face damping](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/metalperc.cc#L279-L288)
motivated this test. MovingGrip integrates squared local participation
exactly on each straight segment. At 40 ms the three energies were
0.227183, 0.601292, 0.372212 mJ. At 80 ms they were 0.169314,
0.447233, 0.145979 mJ. Largest discrepancy from quadrature was
5.56e-17 mJ or less. The equal-energy scalar fade missed the observed
energy shares by up to 28.70 and 25.41 percentage points respectively.
Releasing pressure preserved all energies. The shapes are prescribed,
without measured bell geometry or friction between finger and shell.

### XK26 verified · taloneth_block_volume

[Pajupilli's block strike](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/woodperc.cc#L140)
motivated a separate two-coordinate calculation. VentedBlock couples
the roof and neck through the squared difference of swept volumes.
Both frequencies fell with increasing volume. The pressure-release
control consistently returned 520 Hz alone. Maximum absolute deviation
from the quadratic control was 1.14e-13 Hz. The minimum step was
5.332 Hz. This excludes vent loss and radiation.

| Volume cm³ | Lower Hz | Upper Hz | Offsets from bare roof Hz |
|---|---|---|---|
| 200 | 95.360 | 551.082 | −424.640, +31.082 |
| 350 | 73.874 | 537.738 | −446.126, +17.738 |
| 500 | 62.427 | 532.407 | −457.573, +12.407 |

### P48a verified · taloneth_aperture_loss

[FM1 Fimba](https://github.com/andrewrasta/fm1-fimba/blob/16acfea57c74ffe1686ea4f5580b0558aa2833eb/firmware/src/dsp/kalimba.c#L630-L652)
separates tuning from hand filtering. TineResponse uses prewarped
analog sections and keeps a tenth of the area open at full cover.
Air centers were 210, 155.740 and 66.408 Hz with zero observed center
error. Corresponding 5 kHz losses were 0.00069, 23.107 and 50.604 dB
within 3.56e-15 dB of the independent transfer. A one-mode solid
board had no air component and identical nonzero outputs.

### IR48 verified · taloneth_covered_tine

The separate direct test targets the original
[render_body](https://github.com/andrewrasta/fm1-fimba/blob/16acfea57c74ffe1686ea4f5580b0558aa2833eb/firmware/src/dsp/kalimba.c#L1550-L1604)
Box with fixed cover and no buzz, knock, effects or hand smoothing.
Drive mono and both direct inputs identically from rest with an
analytical tine, the sum of zero-phase sines at 196, 1210 and 4120 Hz
with amplitudes .4, .2 and .1 times exp(−12t), t in seconds.
Use 2048 little-endian float32 samples at 44100 Hz in eight-frame
blocks. Compare the left output with no trim or scaling. The original
firmware voice generator and the board preset are outside this test.

| Hand cover | Largest relative window error | Raw SHA-256 shared by both fresh processes |
|---|---|---|
| 0% | 1.512e-5 | 92cf966281d2c6ba5f0f092ba95e4398ee4ed7c30eca73edb892159889010293 |
| 50% | 2.324e-6 | 88246505d778ae2e7c8f80326aa14b86b9bedccc5a790917b1f605ec5d9f59ea |
| 100% | 2.936e-7 | 48999106054955534315258a2dcc3458a4c991d18988510839ca85d5786947ee |
| 73% reserved | 3.890e-7 | 1127d5a69188c6ae6fd45c6f5d8a9b8aeb17665ccd96291736a55d6076fe6f45 |

The open substitution missed each reserved window by at least 201.8%.
No fitting used any of the windows. For replay use the archived scripts
above in a separate private directory alongside the three pinned Fimba
DSP files. Compile with GCC 14.2 on Linux using
`gcc -O2 -ffp-contract=off -I. observe.c -lm -o observe` and run
`python capture.py` with NumPy. Only summary measurements are retained
in the shared fixture. Keep raw captures and upstream files local.

| Input and role | Terms | SHA-256 |
|---|---|---|
| Pajupilli metalperc.cc idea | Apache-2.0 | a6cadc729e34a168970b0ccbde9f48ca2d04819475adc611a332dd8471728679 |
| Pajupilli woodperc.cc idea | Apache-2.0 | 01bf3806ad821910a1446deba15b36741bec92f11095eca8aa83063cb26939ac |
| Fimba kalimba.c direct | GPL-3.0-only | 41b986c2add8d158b7143574b1103d4ade34ddcf0ff456a88d93bf3fab052433 |
| Fimba kalimba.h header | GPL-3.0-only | 40b214647dd3a1e4b3f6a83abc453462ebba88fbf1c57266d4f1d1101d220970 |
| Fimba fastmath.h header | GPL-3.0-only | 71d0fb4c242e6c03e435cebacc1e978f928ce2672d6b47a48b68372e72453349 |
| Synthetic tine input | Local analytical signal | d0e62587f6344e733843c031ec892f40f9b9a1a5280bea7a1ffd71c3f9be8218 |
| body.json | Numerical summaries | cde52915d0c8e8b305c67d21512df8a783b11984ed52806523398abde5bdb92e |
