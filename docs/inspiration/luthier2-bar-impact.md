# Bar impact and material transfer

## Frozen on a4ece8c

At 24 kHz require every stated bound with no alignment, pitch or level fit
except the explicit force normalization and training below. These are
opt-in component tests. No listening, measured-instrument or preset claims.

* **XK13**. Compare the native exponential (0.1 ms), a 1 ms squared sine,
  and a moving 10 g mallet striking a 40 g, 300 Hz mode through 80 kN/m
  unilateral contact. Start at zero deflection with mallet velocity 1 m/s
  and bar velocities −0.3, 0, +0.3 m/s. Stop at first separation, with
  no hysteresis. Against independent adaptive integration require each
  force within 0.1% relative L2 and separation within one sample. Scale
  every pulse to 0.01 N s within 1e-10 N s, measure the first −3 dB
  amplitude crossing on a 1 Hz grid and require all three stationary
  widths to differ by over 50 Hz. Require over 10% raw impulse span
  relative to rest across restrikes, while prescribed force stays fixed.
* **P04c**. Require the XK13 restrike and isolate five further effects.
  Use velocity after unit modal impulse in bending, torsion and axial
  motion (300, 810, 1500 Hz), first 50 ms. Mirror a half-width offset
  to reverse torsion alone. The center pickup must hide it and opposite
  pickups recover it by differencing. Turn a quarter-strength axial drive
  on and off at fixed bending. A released pedal adds 20/s to 2/s loss,
  so its 50 ms amplitude ratio must match exp(−1). Couple a 300 Hz
  tube mode to bending at 0.04 times squared angular frequency, compare
  with the uncoupled trace. Require analytic trace, null, ratio and
  symmetry errors below 1e-8, and each active contribution above 0.1 peak.
* **IR49**. Host the original Balatube ModalVoice at 300 Hz and 0.3 s
  base T60. With matched unit impulse and equal-energy tapered noise
  (1, 15 and held 7 ms) on the external input, predict 3072 signed
  pre-effects samples for each material from modal metadata. Require
  relative L2 below 0.5% per render and over 20% error swapping endpoints.
* **P49a**. Given each endpoint's pole frequencies and decay, estimate
  six normalized gains jointly from the 1 and 15 ms responses to known
  excitation. Withhold the entire 7 ms noise burst and seed. Require
  absolute gain errors below 0.005 and relative held waveform error
  below 0.5%. Fitting as if the training drive were an impulse must miss
  the held waveform by over 10% for each endpoint. Reject rank deficiency.

## Evidence and replay

The [protocol](https://github.com/rl337/submediant/commit/e624dbff75e71b67793d95f610b5ffd39db5eb73)
and [independent controls](https://github.com/rl337/submediant/commit/43d521e1189103048b8ed017030bb64c1de0cfe6)
precede the native providers in [BarImpactConfig](../../src/submediant/bar_impact.py).
Use `PYTHONPATH=src:tests python -m acceptance run` with the story ID
in each heading at the [integrated revision](../requirements/stories/luthier2-experiments.md).
The [adverse providers](../../tests/test_bar_impact.py) ignore incoming
bar velocity, fix the pickup at center, shift all poles by 1% or replace
the fitted gains with equal weights. Each fails its corresponding story.

To rebuild the capture, check out the control revision separately and
run `python scripts/impacts/capture.py /path/to/Balatube/src/Balatube.cpp`
with the research dependencies and g++. It verifies the pinned source
digest, isolates lines 30–43 and 107–171 in a temporary C++17 host and
recreates `tests/fixtures/impacts/reference.npz`. Two local captures
were byte-identical, SHA-256
`19a06e845eb58a9f3c9a3003a429f1f3c9508ecc47316b203269ec2b3aab6ed1`.
Different math libraries may round differently. Compare the arrays at
the declared tolerances before interpreting any binary discrepancy.

| Source and role | Rights | File SHA-256 |
|---|---|---|
| [SantiJay7's Balatube.cpp](https://github.com/SantiJay7/Balatube/blob/716ee260e650607addea01ee475cde40c97ccddd/src/Balatube.cpp#L107-L171), direct ModalVoice | GPLv3, isolated executable built outside Git | `3649b74991e2682e0f4b191b9f57555d3b7740d8db5877923961bcda52097f91` |
| [PMS mallet.rs](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/mallet.rs#L1322), prescribed pulse and mobile tip concepts | MIT or Apache 2.0 | `b6917b7170a4b2c3eaef8f906083f93b0b6004b39a792a44912f9c7782b67b91` |
| [Pajupilli bars.cc](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/bars.cc#L93-L108), tube coupling and twist, lines 654, 751 and 1179 for axial drive, damper and restrike | Apache 2.0 | `7688f8ab4708ad47aac4887e1c8b11a93947ac36cb3bd92829a2fcbd7a9b18f2` |
| [Pajupilli piano.cc](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/piano.cc#L2772-L2779), independent directional pickup weights | Apache 2.0 | `26bda46417b3bae87970624ab9b93023d0c61a1359cdef433aa843c95608f99e` |

## Findings

### XK13 verified · taloneth_bar_restrike

BarStrike integrates linear tip contact by velocity Verlet at 16 substeps
per sample, interpolating the first zero of compression. The independent
adaptive DOP853 reference used relative tolerance 1e-12 and absolute
tolerance 1e-14 in SI units. Launching at a zero crossing isolates two
opposite phases and a stationary bar. Initial deflection is zero.

| Initial bar velocity (m/s) | Reference separation (ms) | Raw impulse (mN s) | Matched half-power width (Hz) |
|---:|---:|---:|---:|
| −0.3 | 0.95951 | 19.2811 | 622 |
| 0 | 1.03007 | 16.5327 | 581 |
| +0.3 | 1.22745 | 14.6957 | 497 |

Maximum force error was 9.78e-6 relative and separation error below
0.000082 sample. Impulse uses the sampled sum divided by sample rate.
Raw impulse span was 27.74% relative to rest. The normalized impulse
error was below 2e-18 N s. The [existing exponential](../../src/submediant/mallet_response_graph.py)
crossed at 1616 Hz, the unchanged squared sine at 721 Hz and the
stationary moving-tip solution at 581 Hz. Width resolution is 1 Hz.
No hysteretic loss, repeat collision or hammer flight is inferred.

### P04c verified in isolated controls · taloneth_bar_axes and taloneth_bar_restrike

The moving strike above isolates the previous bar motion. BarMotion
uses complex poles for the three normalized velocities, and a separate
matrix exponential for a pair of equal-mass modes. Analytic cosines
and the symmetric and antisymmetric pair solutions are the references.

| Intervention | Observation |
|---|---|
| Mirror the strike | Twist changed sign exactly. Bending stayed unchanged. |
| Move the observation | Center suppressed twist. Half the pickup difference recovered it within 5.56e-17. |
| Apply axial drive | Peak axial contribution 0.25. Other axes and projected axial error within 1.12e-16. |
| Release the pedal | Final ratio 0.36787944 within 1.40e-14 of the target. |
| Couple the air column | Tube peak 0.999398 versus zero. Maximum paired trace error below 1.50e-13. |

The largest damped-axis trace error was below 6.36e-14. These checks
isolate projection, polarity, loss and energy exchange. They do not
validate a specific pickup design, real pedal timing, tube radiation
or the complete Pajupilli instrument.

### IR49 verified · taloneth_bar_tube

Only the isolated pre-effects ModalVoice was hosted. Its external
input received an impulse or linearly tapered Gaussian noise with
Euclidean norm one, seeds 322, 323 and 324 for 1, 15 and 7 ms. Both
materials received identical drives and fresh state. There is no Rack
processing, internal noise, distortion, reference recording or sample
reuse. The native ImpactBank uses second-order digital sections with
frequencies, normalized weights and decay metadata from the host.
Single-precision controls and response arithmetic in the host differ
from the native double precision. Drive norm error stayed below 1.34e-8.

| Relative L2 | Impulse | 1 ms | 15 ms | Held 7 ms |
|---|---:|---:|---:|---:|
| Free bar | 4.30e-5 | 3.20e-5 | 4.12e-5 | 5.19e-5 |
| Stopped tube | 1.10e-4 | 7.19e-5 | 9.75e-5 | 9.26e-5 |

Swapping material endpoints cost at least 1.043 relative L2.

### P49a verified · taloneth_impact_gains

Stack the two training design matrices with one column per unit-gain
mode driven by its actual burst. Least squares rejects rank-deficient
inputs. It estimates normalized effective gains at known poles. The
held drive enters prediction only. The adverse fit substitutes impulse
responses for both training matrices, keeping the same observations.

| Material | Maximum gain error | Held waveform error | Wrong-drive error |
|---|---:|---:|---:|
| Free bar | 2.49e-6 | 5.09e-5 | 0.86016 |
| Stopped tube | 4.97e-6 | 8.97e-5 | 0.65351 |

This covers transfer between synthetic drives on one host tuning.
Measured forces, microphone transfer, unknown poles and a universal
minimum burst length remain outside the comparison.
