# Mechanical coupling study

Use `luthier coupling` to test mechanical connectivity separately from audio summation. The study changes the soundpost and cavity restoring-force paths while freezing the source, reference-derived pitch/amplitude performance controls, plate geometry, material, drive port, radiation observations, inherited body and pressure calibration. This is an isolated research adapter; it does not change accepted instruments.

## Commands

```sh
python3 scripts/instrument_study.py luthier coupling --help
python3 scripts/instrument_study.py luthier coupling register build/luthier-landscape-v1 build/luthier-coupling-v1
OPENBLAS_NUM_THREADS=1 python3 scripts/instrument_study.py luthier coupling run build/luthier-coupling-v1
python3 scripts/instrument_study.py luthier coupling audit build/luthier-coupling-v1
```

Always choose a new output directory. `fit`, `evaluate` and `deliver` are separately available stages; failed starts remain preserved. Registration archives source and pins the parent source, corpus, controls, license metadata, cached stems and reference-only percentile schema. Fitting freezes selections before evaluating the already-examined development partition.

Outputs include `coupling-report.html`, `matrix.csv`, `report.json`, mechanical frequency responses, static port compliance, signed top/back/aperture contributions, per-note percentile reports, convergence evidence, and common-gain audio. Training and development arrays retain full-band losses, missing/excess energy, normalized shape error, power ratios and individual note losses. `comparison.wav` plays reference, incumbent, training-selected assembly. `topology.wav` plays reference, coupled, grounded-post, released-post and grounded-cavity cases at the same assembly settings. `performance.wav` retains the selected topology's flat counterfactual.

## Coordinate and circuit audit

The network uses outward-normal top and back coordinates. Those normals point in opposite global directions. A soundpost joining the surfaces therefore extends by their **sum** in these coordinates:

`extension = p_top · q_top + p_back · q_back`

Its elastic energy is `postStiffness * extension² / 2`. Equal global motion corresponds locally to opposing outward displacements and produces no extension. Opposing global motion changes the distance between plates and loads the post.

The aperture coordinate is integrated outward volume flow. With cavity compliance `C = V / (rho * c²)`, the cavity energy is:

`(a_top · q_top + a_back · q_back + q_aperture)² / (2C)`

The same volume sum supplies the compact exterior monopole approximation. Thus the existing plus signs are internally consistent; replacing one with a minus without changing the other ports is a different mechanical model, not a notation correction.

This is a reciprocal, coupled multiport network. Calling the entire instrument simply series or parallel hides the shared force paths. Grounding a port changes the mechanical constraints and force transmission; muting a radiation observation changes only what is heard. The new study tests the former, whereas the earlier [assembly](luthier-body-assembly.md) and [landscape](luthier-error-landscape.md) studies primarily tested the latter.

Coordinate reflection is a correctness gate: transform stiffness, mass, input, output observations and port vectors consistently and the pressure transfer and impulse response must remain invariant. A coordinate reflection is not a fitted candidate.

## Matrix and numerical controls

Six families are tested one intervention at a time:

- Coupled: inherited shared soundpost and cavity force paths.
- Post grounded: retain top and back soundpost self-stiffness, remove their mutual spring terms.
- Post released: remove the soundpost spring entirely; leave cavity coupling intact.
- Cavity grounded: retain top, back and aperture cavity self-stiffness, remove mutual cavity terms.
- Post orientation mismatch: deliberately reverse only the back's post sign.
- Cavity orientation mismatch: deliberately reverse only the back's cavity sign.

Grounding preserves the complete reduced top-plate port block. Diagonalizing each reduced modal entry would also change internal top-plate mechanics and is not this intervention. Grounded and released models are diagnostic controls, not proposed violin constructions. The orientation mismatches are additionally excluded from eligible selection: passivity alone does not establish geometric correctness.

Post stiffness factors are 0.25, 1 and 4 relative to the authored 60 kN/m, except the released case, which appears once. This gives 16 networks. Each is combined with IIR or aligned FIR at 700 Hz, inherited-body coefficient zero or one, and physical gain 0.125, 0.5 or one. Together with exact incumbent and direct-only controls, there are 194 assemblies. All physical observation weights remain one.

The primary fixed assembly is `direct + 0.5 * alignedLowpass700(physical)`, with inherited body removed. The mechanical transfer and static compliance are cleaner connectivity evidence than any single audio assembly. Supplementary assembly settings test whether the primary choice masks a useful response. No output gain is fitted or normalized per candidate. The fixed Rayleigh damping coefficients remain unchanged, but their stiffness-proportional contribution follows the changed stiffness matrix; connectivity comparisons therefore include that damping-law consequence.

For every network, the archived six-level reduction is compared with an eight-level reduction on the same fine mesh over 30–900 Hz. The relative convergence threshold is 2%. Near-silent responses use a declared denominator floor of one-millionth of nominal response norm and retain a separate nominal-normalized error; numerical silence is never amplified to fit the recording. This is reduction convergence, not renewed mesh convergence or validation above 900 Hz.

Positive mass, stiffness and damping, reciprocal dense response, modal compilation, energy identities, coordinate invariance and deterministic replay are checked. Full-band transfer screening uses 4,001 frequencies; selected and audition candidates receive pole-aware refinement and local maximization against a complete-transfer cap of eight. Other grid points remain screening-only. The same shared spectral analyzer and frozen training-reference percentile partition used by the landscape study are retained. Full DC–Nyquist discrepancy includes excess energy.

## First result: 2026-11-25

The first completed study is `build/luthier-coupling-v1`. It found no evidence of a connection-sign implementation bug. Consistent back-coordinate reflection produced exactly unchanged transfer and impulse responses for all 16 networks. The largest six/eight-level relative discrepancy was about 0.000139%; dense/modal transfer differences were at floating-point scale.

At nominal strength, the first three coupled mapped modes were approximately 260, 301 and 481 Hz. Grounding the post moved them to 268, 390 and 512 Hz; grounding the cavity gave 342, 404 and 438 Hz. These are modes of the simplified flat model, not measured violin signature-mode assignments.

In the primary fixed assembly, development error was 71.52% for the coupled network, 81.62% for grounded post, 47.95% for released post and 55.76% for grounded cavity. All were worse than the incumbent's 46.32%. Reducing coupled post strength to one-quarter lowered that fixed-assembly error to 57.32%, still substantially worse than the incumbent. These comparisons do not establish an optimal real soundpost stiffness.

The released-post result was numerically identical to the direct-only control. Driving-point mobility remained finite, but compact radiation was near zero. In this symmetric reduced geometry, removing the post prevents appreciable excitation of the modeled volume-radiating response. That is suppression of a radiation channel, not stationary plates and not proof a real violin without a post would be silent. Directional and higher-order radiation are absent.

At nominal strength, the 510–592 Hz training-reference band contributed mean normalized squared error 0.24573 for the primary coupled assembly, 0.43494 for grounded post and 0.08585 for grounded cavity, versus 0.01728 for the incumbent. Connectivity clearly changes this error region, but grounding does not repair the whole instrument. These are squared-error contributions, not additive percentage-error values, and the band is not an independently identified physical mode.

Across eligible training candidates, selection retained the original coupled topology and nominal stiffness, added physical gain 0.125 through the IIR crossover and retained the full inherited body. Training error fell from 41.05% to 40.51%, but development error rose from 46.32% to 47.17%; eight of ten development notes regressed. No model is promoted.

The evidence favors investigating the simplified geometry, excitation and radiation response rather than replacing the connection signs. Preserve the coupled topology as the reference. More realistic back/plate/rib modes and drive/radiation geometry need independent tests; the present symmetric flat coupon and single back mode do not identify the recorded violin.

## Research and limitations

[Nadarajah's soundpost thesis](https://www.repository.cam.ac.uk/items/ff459c73-9ddc-4d96-b606-e34fbd43bc86) studies axial and bending coupling springs, fit, tightness and position. Our scalar spring omits many of those mechanisms. [Woodhouse's account of signature modes](https://euphonics.org/5-3-0-the-origin-of-the-signature-modes-of-a-violin/) explains how structural asymmetry and soundpost coupling affect excitation of volume-radiating modes. These sources motivate the mechanical controls; the exact coordinate/energy audit above is a derivation for our implementation.

The recording is one previously exposed URMP violin performance, with frozen supported pitch and amplitude motion. Geometry, instrument maker, microphone position and recording chain are unknown. Corpus license metadata is inherited; the local archive is not byte-authenticated against the published distribution. The body remains a flat coupon with one back mode and compact monopole output, without measured arching, ribs, bassbar, flexible bridge, directional radiation or string/body feedback. Mechanical consistency does not establish acoustic fidelity. All new assemblies remain offline and no accepted native instrument behavior changes.
