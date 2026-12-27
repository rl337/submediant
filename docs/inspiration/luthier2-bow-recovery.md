# Friction at reversal and cooling between strokes

## Frozen protocol on 804211a

**P07a**. Does a bounded, safeguarded Newton step recover the unique slip
root at reversal? Divide the [BowedStringJUCE](luthier2-sources.md#bowedstringjuce)
equation by its linear coefficient. Use q + g q exp(−100 q²) = d,
with g = 0.012, 1 and 2.1. The slope is at least 1 − 2g exp(−1.5),
so every case has exactly one root. Traverse 41 evenly spaced demands
from −0.4 to +0.4 m/s and back, then jump to +0.2 and −0.2.
Carry the previous root. Require zero sign errors, residual and absolute
error below 1e-10 m/s against independent bisection, and no failures in
32 iterations. A one-step cap must report a failure. Record the raw
Newton control with the source's 1e-4 step tolerance under the same cap.
No multiple-root or full plugin claims.

**XS11**. Does finite-layer diffusion improve restart force and slip timing
relative to the current single exponential on an independent spatial
cooling simulation? Drive the default RosinContact for 120 ms at 1 N
and 0.8 m/s. Copy the resulting normalized heat after that identical
stroke. Compare cooling only during lift. Use a uniformly hot layer,
insulated on one side and at ambient on the other. Choose thickness so
the slowest decay time is the existing 120 ms. Hold out 1, 4, 16, 64,
256 and 1024 ms rests without fitting. Restart at 1 N and −0.061 m/s,
report force magnitude at first slip and frames to slip at 24 kHz.
Use identical native contact during restart. Reference the mean of a
512-cell finite volume solve and require 256-cell agreement within
1e-4 normalized heat and one frame. A 64-mode approximation must
preserve first-stroke work and terminal heat within 1e-12, predict each
restart within 0.0002 N and one frame, and reduce both RMS errors by
at least 80%. Missing slip by 1000 frames rejects the case. No physical
rosin calibration or inference about sustained tone.

## Before the intervention

[Reversal and spatial controls](../../tests/acceptance/recovery.py)
use the existing BowSessions injector. For gains 0.012, 1 and 2.1,
unprotected Newton took no more than 32 iterations in all 83 cases per
gain. Its peak residuals were 2.32e-10, 7.67e-8 and 4.59e-8 m/s.
The 32-step cap is our safety stop. Upstream logs after 10000 iterations
and continues. Bisection uses absolute tolerance 1e-14 m/s.

At 24 kHz, submediant.rosin-contact-v1 accumulated 0.06231828676649161 J
of external work and 0.21904240987392545 normalized heat. Unload resets
bristle displacement. The two finite volume grids agreed within the gates.

| Rest ms | Single rate N | Single rate frame | Spatial N | Spatial frame |
|---:|---:|---:|---:|---:|
| 1 | 0.62117170 | 65 | 0.62498679 | 66 |
| 4 | 0.62278401 | 65 | 0.62944625 | 67 |
| 16 | 0.62901380 | 67 | 0.63869942 | 70 |
| 64 | 0.64989897 | 73 | 0.65849522 | 76 |
| 256 | 0.68895831 | 89 | 0.69101118 | 90 |
| 1024 | 0.69998124 | 96 | 0.69998479 | 96 |

## Findings

[Protocol](https://github.com/rl337/submediant/commit/8f75849b5796b2b371408e9f9cd17b4b1b683224)
and [reference measurements](https://github.com/rl337/submediant/commit/922e6f0a53536af5461e5a336496775c15e234d6)
precede the intervention. Replay with `PYTHONPATH=src:tests python -m acceptance run`
and either story ID from the [integrated revision](../requirements/stories/luthier2-experiments.md).

* **P07a verified** in `taloneth_reversal_root`. Following
  [Silvin Willemsen's contact equation](https://github.com/SilvinWillemsen/BowedStringJUCE/blob/e1d701beb5ab28b3d2deff09c33aba863563292c/Source/ViolinString.cpp#L123-L148),
  BowFriction uses a bracket from zero to the free velocity and falls back
  to its midpoint. Across 249 samples there were zero wrong signs and zero
  convergence failures, with at most nine iterations. Maximum residual
  was 8.43e-14 m/s or less and root error below 7.16e-14 m/s. The
  forced one-step timeout was reported. These results cover the monotone
  portion of the law. They cannot select between multiple admissible roots.
* **XS11 verified** in `taloneth_rosin_rest`. The
  [PMS heat history](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/bowed_string.rs#L461-L478)
  motivated a comparison of cooling rates. LayerCooling sums odd modes
  with normalized weights 8/(π² n²) and times 120/n² ms. External work
  and terminal heat were identical across the two native first strokes.
  The candidate matched every spatial frame above. Worst force error was
  3.10e-7 N and the force RMS error fell to 0.00238% of baseline.
  Timing RMS error fell from two frames to zero. Truncation is qualified
  only for the tested rests. There is no change to in-stroke diffusion,
  thermal units or the equipped cello.

BowRecoveryConfig supplies both providers. The [replacement tests](../../tests/test_bow_recovery.py)
reject premature termination and a return to single-rate cooling.

## REF10 remains open

The [PMS overview](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/docs/PHYSMOD_MATH_AND_REPOS.md#L395-L407)
gives 1094–1107 for Mansour, Woodhouse and Scavone, *Enhanced Wave-Based
Modelling of Musical Strings, Part 2*. The [second note](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/docs/CHIMERAX_DEEP_LEADS_STRINGS_BODY_SPACE.md#L34-L55)
gives 1082–1093. Neither is primary evidence. Publisher metadata and the
authors' publication lists were unavailable from this environment.
Check the actual issue (Acta Acustica 102, issue 6, 2016) before accepting
either page range. An entry for Part 1 cannot resolve Part 2 by itself.

Two more specific leads than those pages are available. At FrankenSim
revision 6363cb5 the manifests identify transcribed scientific facts,
with attribution, separately from reproducing the article or its figures.
No article assets or table files are included here.

* [Pitteroff and Woodhouse, Part I, 84, 543–562](https://github.com/Dicklesworthstone/frankensim/blob/6363cb5517cad23064116277a76f3d80bbb5f97f/data/matdb/seed-v1/bow-hair-horse-pitteroff-woodhouse-acustica1998/manifest.tsv).
  The [ribbon data](https://github.com/Dicklesworthstone/frankensim/blob/6363cb5517cad23064116277a76f3d80bbb5f97f/data/matdb/seed-v1/bow-hair-horse-pitteroff-woodhouse-acustica1998/properties.tsv) give widths of 10, 10, 13
  and 16 mm for violin through bass. A violin hank of about 200 hairs
  has at most 50 in contact. A ten-millimetre ribbon represented by
  ten numerical bands does not imply ten active hairs.
* [Smith and Woodhouse, JMPS 48, 1633–1681](https://github.com/Dicklesworthstone/frankensim/blob/6363cb5517cad23064116277a76f3d80bbb5f97f/data/matdb/seed-v1/rosin-smith-woodhouse-jmps2000/manifest.tsv).
  The [reported constant properties](https://github.com/Dicklesworthstone/frankensim/blob/6363cb5517cad23064116277a76f3d80bbb5f97f/data/matdb/seed-v1/rosin-smith-woodhouse-jmps2000/properties.tsv) imply
  diffusivity 0.113/(1010 × 250) = 4.48e-7 m²/s. The single-sided slab
  with a 120 ms slow mode would then be about 0.364 mm thick, using
  L = π√(ατ)/2. That is an implied length, not a measured coating thickness.
  The normalized XS11 comparison therefore cannot validate these constants.

For replay check SHA-256 of the two properties.tsv files in that order
against `605c5eb3a95ea66e9228d41dd44f0d364ef847c3d00641f5af47aa2f9c82b95c`
and `21aa6f4465b43a4b3c55c24af429d685a39d2da377adba8d860927fca3ac9aba`.
Verify primary measurement conditions, reuse terms and uncertainties
before admitting a width-dependent trace or measured cooling curve.
