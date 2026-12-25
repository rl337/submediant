# Which physical mechanisms reach the candidate?

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

See the [instrument family review](luthier2-review.md) for the next proposed comparisons and their upstream sources.

The [offline modeler](../../src/submediant/physical_modeler.py) dispatches
family hypotheses. The critical question is whether changing a physical
parameter affects the candidate after export. A successful Luthier probe
alone does not guarantee that behavior.

## How the upstream approaches differ

| Approach and source | State and energy transfer | Submediant integration |
|---|---|---|
| [Resonant Grand wire design](https://github.com/cyrcule/ResonantGand/blob/1f0ba8f7daed7e1bf708101642479e5c3047859d/src/piano.cpp#L42) | Total mass sets inertia. Core bending rigidity shifts partials. Energy stored in bending contributes to material damping. | Our piano already has a [wire scale](../../src/submediant/piano_string_scale.py). G01 solves for tension given guitar mass and open pitch. It carries stiffness and loss through fret changes. |
| [Pajupilli guitar](https://github.com/jyrkialakuijala/pajupilli/blob/066976b4340ef19eb4c53dccdb098b36f41644bf/src/guitar.cc#L535) | The saddle fixes pickup position. Each polarization projects onto body coordinates. Bridge velocity returns to the string. | G01 carries physical string assignment and fixed aperture through the standard compiler. Our separate [family bridge](../../src/submediant/luthier_strings.py) observes additional coordinates. The dry pickup still lacks reciprocal feedback. |
| [PMS plucked strings](https://github.com/xirtus/pms/blob/e788369a3627d0229de073af0173968975e3efc7/src/plucked.rs#L769) | A modal bank loses energy preferentially near body resonances. Finger force and a second polarization shape onset and beating. | G02 adds frequency-dependent energy loss at each saddle. The existing [ukulele body](../../src/submediant/ukulele_dsp.py) filters the outgoing force and cannot alter string decay. A force-driven pluck and second polarization remain open. |
| [DustyTable contact](https://github.com/aike/DustyTable/blob/95db756f1563b50ee120641cd7686458130ffbd2/Source/dsp/VinylEngine.cpp#L68) | Contact runs on a finer clock, with filtering before the output rate. Mechanical transients depend on the interacting parts. | Our [hammer](../../src/submediant/piano_hammer.py) has force integration. H01 and C01 tested local integration and filtering. A triangular guitar initial displacement still bypasses pick loading and release. |
| [FrankenSim assembly concept](luthier2-experiments.md#frankensim) | Unplayed strings remain mechanical participants at shared attachment points. | The existing family network supports passive coupling. G02 retains only diagonal power transfer. No FrankenSim code, data or execution was used for these studies. See the [license note](../guides/luthier2.md). |

This work uses original Submediant types and equations. A stiff wire can
be modeled analytically without copying instrument tables. The example
parameters are authored for numerical comparisons. They do not describe
a particular manufacturer's instrument.

## G01 — which string played the pitch?

The old compiler's pitch-only cache made open A and low E stopped at
fret five share all modal parameters. In the new example their second
partials are 220.032 and 220.106 Hz respectively. The pickup also samples
different parts of their standing waves.

[Measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_scale_study.py) froze the
unchanged bank on all six strings at frets 0, 5, 12 and 24. The first
six modes are compared with a discrete second-difference operator for
tension and its square for bending. Doubling the mesh from 65,536 to
131,072 cells changed frequencies by under 4.74e-6 cent. A 32-point
spatial quadrature measures pickup response independently of the analytic
sinc. The target uses the same authored loss law. Baseline SHA-256
`37a18548d637cccbd368ab7f0e93fedd7930585351be3ecd6b3e6e561b7b269b`.

[Intervention](../../src/submediant/guitar_scale.py) uses continuous pinned
modes. For wave number k, angular frequency squared is
`(T k² + EI k⁴) / μ`. Bending loss scales with the fraction of energy in
bending. See the [decision code](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_scale_trial.py).

| Check | Required in every case | Observed |
|---|---:|---:|
| RMS pitch error reduction | ≥95% | ≥99.9996% |
| Maximum partial error | ≤0.0001 cent | ≤1.58e-6 cent |
| Open anchor error | ≤1e-8 cent | ≤1e-8 cent |
| Decay rate error | ≤1e-5 /s | ≤3.98e-9 /s |
| Absolute velocity coefficient error | ≤1e-8 | ≤2.56e-12 |

Verified for 24 cases. Starting RMS error ranged from 0.208 to 40.985
cents. The target assumes nonzero stiffness, so this establishes that the
new path implements that assumption accurately. It cannot establish
whether those stiffnesses fit real strings.

## G02 — where does the energy go?

[Measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_loading_study.py) froze G01
without bridge loading. For every string, frets 0, 5 and 12 and the first
eight partials, the target solves real sine and cosine coordinates of
three driven dampers. Average dissipated power divided by twice the
stored string energy gives the amplitude decay rate. Doubling phase
samples from 128 to 256 must change the result by less than 1e-10 /s.
Baseline SHA-256
`ba1d20a9b7a80e97a0273df6c5340f08f54dc07b1f13728ef9038fd9b3d90d66`.

[Intervention](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_loading_trial.py) evaluates
the real part of bridge mobility at each modal frequency. In the example,
the open A fundamental loses an extra 6.318 /s, its second partial
0.056 /s and its third 1.653 /s. Their predicted 60 dB decay times are
0.761, 2.394 and 1.503 seconds before note release. The mechanism changes
the oscillator decay itself, so turning off the observation cannot recover
the lost energy.

Verified for 18 cases. Every RMS error decreased by at least 95%.
Maximum absolute error was below 2.67e-15 /s against a 1e-8 /s limit.
All added rates were nonnegative, frequencies stayed fixed and zero
participation reproduced the original modes exactly. A strong bridge
can split modes and shift pitch. This approximation cannot predict that.

## Reproduce the comparisons

```sh
python scripts/instrument_study.py luthier scale-study --output build/g01-before.json
python scripts/instrument_study.py luthier scale-study --baseline build/g01-before.json --output build/g01-after.json
python scripts/instrument_study.py luthier loading-study --output build/g02-before.json
python scripts/instrument_study.py luthier loading-study --baseline build/g02-before.json --output build/g02-after.json
```

[Build the example](../guides/physical-modeler.md#dimensional-six-string-guitar)
to inspect inferred tension and modal rates in an exported candidate.

## What to measure next

1. Drive a ringing string with a finite pick force. Freeze the current
   displacement attack and compare contact impulse, release time, spectral
   centroid and energy remaining after a repeat pluck.
2. Test a reciprocal bridge against G02. Measure how muting an idle string
   moves a driven string's poles. At zero drive, track total mechanical
   energy including the body and both string polarizations.
3. Separate mechanical motion from radiation. Compare two independent
   pickup locations and a microphone on the same evolving state. Recheck
   the dry coordinates when only the microphone moves.
