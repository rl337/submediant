# Geometry-derived coupled violin body

This opt-in Luthier experiment connects bridge rocking, top/back plate motion,
cavity pressure and aperture airflow. It investigates the missing hollow quality
with the objectionable Gaussian contact branch muted. It does not change accepted
instruments or implement a complete carved-shell simulation.

## Commands

```sh
python3 scripts/instrument_study.py luthier geometry-body --help
python3 scripts/instrument_study.py luthier geometry-body inspect build/geometry-preflight-new
python3 scripts/instrument_study.py luthier geometry-body compile examples/instruments/violin-coupled-body.json build/geometry-compiled-new
python3 scripts/instrument_study.py luthier geometry-body register build/luthier-hollow-body-v1 build/geometry-body-new
python3 scripts/instrument_study.py luthier geometry-body run build/geometry-body-new
python3 scripts/instrument_study.py luthier geometry-body audit build/geometry-body-new
python3 scripts/instrument_study.py luthier geometry-body report build/geometry-body-new build/geometry-listening-new
python3 scripts/instrument_study.py luthier geometry-body probe build/geometry-body-new/selected-candidate.json build/geometry-probe-new
```

`fit` and `evaluate` are separate subcommands. Use new output directories;
attempt markers prevent overwriting failed or completed experiments. Registration
archives the source and pins inherited corpus, controls and parent results.
`probe` reads compiled filters and the source-model snapshot without reading the
corpus or running the physical compiler. Normal playback uses the injected
`GeometryBodyRuntimeConfig`; no physical solve is needed at playback.
`compile` accepts the strict versioned `CoupledBodyGeometry` JSON structure (see
`examples/instruments/violin-coupled-body.json`; all values are authored hypotheses), producing `geometry.json`,
`compiled.json` and `physics.json`. It does not open samples or fit a sound.
The compiled transfer needs a source definition and explicit audio scale to form
a complete playable instrument.

## What is physical

The model has four generalized coordinates: top breathing displacement, top
rocking displacement, back breathing displacement, and expelled air volume.
The first three are metres; the last is cubic metres. Their different mass units
are intentional. All internal geometry is SI and strict frozen dataclasses reject
unknown fields, nonfinite values and invalid material stiffness.

Top and back are equivalent rectangular orthotropic plates. Their displacement
bases are `sin(m*pi*x/L)*sin(n*pi*y/W)`: top `(1,1)` and `(1,2)`, back `(1,1)`.
Each modal mass is `rho*h*L*W/4`. Bending stiffness follows
`(L*W/4)*(D11*kx^4 + 2*(D12+2*D66)*kx^2*ky^2 + D22*ky^4)` with reciprocal
orthotropic Poisson ratios. Grain follows length.

Arching adds a reduced shallow-shell membrane-energy term with curvatures
`8*arch/L^2` and `8*arch/W^2`. The explicit `arch_restraint` factor represents
unresolved in-plane relaxation and boundary compliance. It is an effective
hypothesis, not a measured wood property or a solved shell boundary condition.
The equivalent cavity volume is `L*W*(rib_depth + 4/9*(top_arch+back_arch))`, using
the integral of a separable parabolic arch. This is not the actual violin outline.

A lateral string force produces bridge torque. Equal/opposite vertical forces at
the bridge feet project onto the top modes, with force conversion
`bridge_height/foot_spacing`. The symmetric breathing mode has exactly zero direct
projection; the rocking mode is excited. An off-center installed soundpost spring
couples rocking to breathing and back motion. Its energy is
`0.5*k_post*(p.T*q)^2`, where `p` contains the mode values at the post. Both outward
plate displacements have the same sign because their sum changes post length.
The installed stiffness is effective; it is not inferred from a bare rod's `EA/L`.

For an elliptical opening with semi-axes `a,b`, thin-wall Rayleigh conductivity is
`pi*a/ellipk(1-b^2/a^2)`; SciPy takes the elliptic parameter, not eccentricity.
The circular limit is `2*a`. Finite thickness adds `thickness/(pi*a*b)` to inverse
conductivity. Independent opening conductivities add. The paired elongated holes
are **ellipse-equivalent acoustic apertures**, not a numerical solution of an
actual f-hole contour. Mutual airflow, opening placement, and the cuts' changes
to local bridge-island stiffness remain unmodeled. No universal empirical
interaction correction is inserted.

The aperture's volume-coordinate inertia is `rho_air/conductivity`. For volume
vector `a = [4LW/pi^2, 0, 4LW/pi^2, 1]`, cavity compression adds the positive
rank-one stiffness `(rho_air*c^2/V)*a*a.T`. Outward wall movement and expelled air
have the same sign in this convention. Mass-normalized symmetric diagonalization
produces assembled modes. Each gets the same declared positive damping ratio;
the implementation does not discard off-diagonal damping from another model.

Compact far-field monopole pressure at one metre is
`rho_air/(4*pi)*a.T*q_acceleration`. Modal residues can have either sign because
the radiation and bridge drive project differently. This permits physically
derived cancellations. There is no separate peak normalization for each geometry.
The raw transfer is reported in Pa/N, but the existing pitched waveform is an
uncalibrated force proxy and the recording's microphone gain is unknown.

## Frequency boundary and existing sound

The complete pitched response is
`old + mix*L700*(scale*physical - old)`, where `L700` is a fixed fourth-order
Butterworth lowpass. The native body component returns the correction needed by
the existing pitched-plus-body graph. This replaces part of the low-frequency
response rather than blindly stacking new low modes on the old ones. It retains
the prior higher-frequency response and source. Zero mix reproduces the old
response exactly.

The complementary branches sum algebraically; their magnitudes are not power
complementary. Phase interactions near crossover remain visible in the complete
complex transfer and peak guard. The 700 Hz crossover is a modeling boundary,
not proof that compact monopole radiation is accurate through 700 Hz. Directional
radiation, dipoles, higher shell modes, bridge mass, bass bar, flexible ribs and
string-loading feedback are absent. This is a hybrid low-frequency physical
experiment, not a complete from-scratch violin.

## Frozen experiment

The source, timing, pitch and amplitude movements are inherited unchanged. Contact
is zero in every arm. The old richer-body response with contact muted is the
incumbent. Fourteen training notes and ten disjoint evaluation notes come from the
same already-examined URMP violin recording; evaluation is developmental.

Eighty-one geometries vary top arch height (12/15/18 mm), top thickness
(2.4/2.8/3.2 mm), opening width (4/6/8 mm), and rib depth (26/30/34 mm). Each uses
replacement mix 0.25, 0.5 or 1. The source and other dimensions/material priors
remain fixed. These bounds are authored hypotheses, not measurements of the
recorded instrument. Nominal geometry is ordered first; strict training
improvement and the complete-response peak cap determine selection. The exact
incumbent is always available. No evaluation-driven grid expansion occurs.
Selectable candidates have a complete-transfer peak cap of 8. Fixed listening
diagnostics have a separate safety cap of 32 and cannot become selected winners.

One positive pressure-to-audio conversion is calculated from equal-note training
powers of the lowpassed incumbent and nominal physical response. It remains the
same for every candidate and control. Full-spectrum squared Hellinger selects;
the primary report remains reference-energy percentile magnitude error with
within-band discrepancy and model-only energy. Absolute level differences and
full-spectrum shape distance remain separate. Fine harmonic movement and shared
timbre/energy diagnostics accompany the report.

Fixed diagnostics compare nominal paired elongated openings against one circular
opening of equal total area, and against removal of air coupling. These keep the
same calibration and mix 0.5; they are not separately optimized. The latter is a
mathematical cavity-coupling ablation, not a sealed physical violin. Neither
control changes plate stiffness around an actual cut. A flat-performance
counterfactual uses the selected model with reference movement removed.

Listening files contain the first six seconds, including fit and evaluation
notes. Primary `common-gain-comparison.wav` plays reference, contact-free incumbent,
then selected candidate. `common-gain-mechanisms.wav` plays reference, nominal,
equal-area circle, then no-air control. Separate RMS-matched versions use one
gain per entire model derived from training notes, not per-note normalization.
Full phrase FLOAT WAVs and the exact gains/headroom are retained.
`report` also produces `common-gain-physical-comparison.wav` and its separately
RMS-matched counterpart, ordered reference, incumbent, fixed nominal physical
model. This remains useful when selection retains the incumbent.

## First run

`build/luthier-geometry-body-v1` used 244 objective calls: the incumbent and 243
geometry/mix combinations. None improved the registered training objective, so
the selected model is exactly the contact-free incumbent. The nominal geometry
has coupled modes near 193, 276, 399 and 550 Hz, with rigid-wall air resonance near
240 Hz. These are predictions of the authored approximation, not measured modes.

On the ten development evaluation notes, percentile magnitude error was 46.3161%
for the incumbent, 67.5683% for nominal geometry, 68.3013% for the circular opening,
and 57.4829% without cavity coupling. Full-spectrum shape distances were 30.7107,
33.1386, 33.1133 and 33.3033 respectively. Thus the regression is not solely an
overall level mismatch. Nominal/circular harmonic-motion errors were lower on
the three supported notes, but that narrow diagnostic does not outweigh the
spectral regression or establish a mechanism.

Native/cache error stayed below 2e-14, every listening arm reproduced exactly in
137-frame studio blocks, and contact output was zero. The frozen model is not
promoted. Detailed f-hole cuts and bridge-island compliance remain relevant next
mechanisms; this experiment cannot reject their role in the perceived hollow
sound. Merely extending this coarse dimension grid is not supported by the result.

The v1 report inherited historical parent caveats without marking their scope.
The later listening sidecar explicitly clarifies that earlier peak-normalization
and direct-contact caveats describe the parent experiments, not this run. Future
registrations separate `historicalParentLimits` from current limits. Frozen v1
artifacts remain intact. The first independent probe's identity check compared a
body factory with the recorded composite-instrument factory; its failed directory
is preserved. The corrected probe v2 passes without changing synthesis or fitting.

## Verification and evidence gaps

Tests cover aperture and plate scaling, rigid-wall Helmholtz limits, positive
mechanical energy and damping, symmetry of bridge excitation, transfer of rocking
through an off-center post, continuous mechanical versus digital response,
stable poles and free decay, strict serialization, exact neutral behavior, native
cache agreement, zero contact, and exact 137-frame studio playback.

The [Nia et al. soundhole study](https://doi.org/10.1098/rspa.2014.0905) supports
conductance-based aperture modeling and coupled air/structure radiation.
[Woodhouse's account of Gough's shell models](https://euphonics.org/5-3-0-the-origin-of-the-signature-modes-of-a-violin/)
motivates separating breathing/rocking and structural asymmetry;
[signature modes and formants](https://euphonics.org/5-3-signature-modes-and-formants/)
explains the bridge/body interaction. None identifies the geometry of this sample.

URMP's official deposit metadata records CC0-1.0; the user-supplied local archive
matches its layout but has not been byte-verified against the published archive.
Specimen, dimensions, microphone, room, bow and rosin remain unknown. A lower
error would support this candidate's usefulness, not prove recovered geometry
or establish that f-holes explain the perceived hollow character. No promotion
or hierarchy change follows automatically.
