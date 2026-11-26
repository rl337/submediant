# F-hole airflow and cut-plate mechanics

Luthier's `f-holes` study isolates two effects that the earlier ellipse-only
body compiler could not distinguish: how a contour conducts air, and how cutting
that contour changes wood stiffness beneath a bridge. It is an offline physical
diagnostic, not an audio equalizer, fitted violin, or accepted instrument change.

## Reproduce

```sh
python3 scripts/instrument_study.py luthier f-holes --help
python3 scripts/instrument_study.py luthier f-holes register build/f-holes-new
python3 scripts/instrument_study.py luthier f-holes run build/f-holes-new
python3 scripts/instrument_study.py luthier f-holes summary build/f-holes-new
python3 scripts/instrument_study.py luthier f-holes audit build/f-holes-new
```

`airflow`, `mechanics` and `report` can also run separately. Registration freezes
the source, shape, material, supports, load patches, resolution ladders, numerical
budgets and convergence gates. Use new directories: attempts and completed evidence
are preserved. There is no corpus access, fitting, promotion, or change to synthesis.

`FHoleStudyConfig` injects the aperture and plate solvers and their owning immutable
options. `FHoleShape` describes a fixed 64-segment curved stem with round terminal
eyes, mirrored into a pair. This is an authored f-hole approximation, not a traced
maker's contour: nicks, asymmetric eyes, undercut edges and local thickness
graduation remain absent. Dimensions and wood constants are hypotheses.

## Acoustic calculation

The openings are discretized into square cells. The low-frequency potential-flow
problem is `1 = integral(q(y)/(2*pi*|x-y|)) dA` on the aperture. With this half-space
potential convention, two-sided thin-wall conductivity is
`C = 0.5 * integral(q) dA`. The circular limit is `2*r`.

The diagonal uses the exact centered-square integral
`integral(1/r) dA = 4*h*asinh(1)`. Off-diagonal cells use their centroid distance.
Both openings enter the same positive linear system, so their interaction is
calculated rather than supplied as a guessed mutual coefficient. Negative flux
is rejected, never clipped. Finite thickness is approximated afterward by
`1/C_thick = 1/C_thin + thickness/area`; it is not a thick-wall boundary-element solve.

The f-shaped pair is compared with circular and elliptical pairs of equal authored
total area. That area comes from a separate 0.2 mm contour integration. Every
coarser numerical grid reports its actual represented area and opening connectivity.
The analytical circle and ellipse tests measure absolute numerical error separately
from last-step mesh stability. The ellipse reference is
`pi*a/ellipk(1-b^2/a^2)` with the elliptic parameter convention.

The airflow ladder is 1.5, 1.0, 0.75 and 0.5 mm. A single f-shaped opening and a more
widely separated pair test interaction. Uniformly scaling a discretized aperture
scales conductivity linearly. The finest analytic-check errors must remain below
4%, and last-step conductivity changes below 2%. Passing the latter does not imply
2% absolute accuracy for an unknown real f-hole.

## Mechanical calculation

The experiment uses one flat 200 × 120 mm orthotropic rectangular plate, 2.8 mm
thick. The contour is cut from this material; it is no longer just an air parameter.
Uncut, f-shaped and circular-cut plates share the same material, rim support,
bridge-foot positions and fixed 8 × 5 mm load patches. The 64 mm hole-center spacing
keeps the circular controls clear of the patches. A 52 mm initial draft was rejected
before registration because its circular cuts intersected the load support.

This is a plate coupon, not the whole arched violin. Its boundary condition is
simply supported: transverse displacement zero on the outer rim, rotations free.
Internal cut edges are naturally free; orphan nodes are removed. Cuts reaching the
rim, lost opening connectivity, disconnected material, and partly unsupported
bridge patches fail explicitly.

The finite elements are axis-aligned rectangular MITC4 Mindlin plates with three
DOFs per node: displacement `w` and slope components `theta_x`, `theta_y`. These
names do not mean rotations about identically named physical axes.

- Curvature: `[theta_x,x, theta_y,y, theta_x,y + theta_y,x]`.
- Shear: `[w,x - theta_x, w,y - theta_y]`, sampled at the corresponding mid-edge
  tying points and linearly interpolated in the other natural coordinate.
- Full 2 × 2 Gauss integration for bending and assumed shear; no extra reduced
  integration or hourglass stabilization.
- Reciprocal orthotropic bending stiffness, with separate declared `Gxy`, `Gxz`
  and `Gyz`. Transverse shear correction is 5/6.
- Consistent translational mass `rho*h` and rotational inertia `rho*h^3/12`.

Whole elements whose centers fall inside a contour are removed, so the staircase
boundary must converge under refinement. Bridge loading is integrated exactly
over each physical patch's intersection with each rectangular element. Patch size
does not shrink with grid size, and loads are not moved to the nearest node.

A unit sideways force at an ideal rigid bridge tip produces a vertical foot-force
pair scaled by `bridge_height/foot_spacing`. With projected force vector `b`,
`b.T K^-1 b` is **generalized lateral bridge-tip compliance**, in metres/newton.
Pure rotational compliance is that number divided by bridge height squared.
The JSON's historical field name `staticRockingComplianceM_N` denotes this
generalized displacement response, not radians/newton-metre.

Supported modes solve `K v = lambda M v` with mass normalization. The report retains
relative eigen residuals, mass orthogonality, four modes beyond the requested cutoff,
and the gap to the next omitted mode. Positive assembled modal damping produces
the driving-point mobility `sum(i*w*b_j^2/(lambda_j-w^2+2i*zeta*w*sqrt(lambda_j)))`.
Its real part must be nonnegative. This is mechanical velocity per force at the
bridge port; it is not far-field sound pressure.

The final mechanical ladder is 2.0, 1.5, 1.0 and 0.8 mm, with 64 modes at each
resolution. The finest check starts at 128 modes and computes sixteen additional
modes, including adjacent ones until the next frequency gap reaches 0.5%.
Insufficient extra inventory fails the cutoff gate rather than silently splitting
a cluster. Reported checks include:

- Last-step static compliance change below 3%.
- Last-step complex mobility change below 15% over a fixed 500-point logarithmic
  30–3000 Hz grid, using the finer response's aggregate L2 norm as denominator.
- 64-to-128-mode response change below 10%, with at least 97% of direct static
  compliance represented by the larger modal sum.
- At least 0.5% frequency gap at the final cutoff, to flag a split near-degenerate
  cluster. Highest retained and next omitted frequencies remain visible.

Localized response differences are normalized to the finer curve's overall peak,
not divided pointwise at antiresonances. Hole area changes and convergence of the
f/uncut, circle/uncut and f/circle contrasts accompany the individual gates.

## Findings and interpretation

The initial run `build/luthier-fholes-v1` passed its preregistered mesh gates.
The reviewed `build/luthier-fholes-v2` added analytic errors, area contrasts,
mass normalization and a cutoff-gap gate. It exposed a split near-degenerate
cluster and a 4.2% represented hole-area mismatch at 1 mm. The separately registered
`build/luthier-fholes-v3` adds the 0.8 mm mesh and complete-cluster policy, with
unchanged physical geometry, material and convergence tolerances. All final gates
pass. Earlier artifacts remain archived, including the failed v2 gate.

For this authored geometry, the finest f-hole pair has about 50% more thin-wall
conductivity than the circular pair, or 41% more with the approximate wall-thickness
correction. At a fixed rigid cavity volume this corresponds to about an 18.6%
higher air-resonance frequency. Pair interaction reduces thin conductance by about
12.8% compared with twice the isolated-hole result. These are not universal violin
percentages.

At fixed loading, the f-shaped cuts increase generalized bridge-tip compliance by
about 65.2% relative to the uncut plate. Equal-area circular cuts increase it by
19.6%. Thus the f-shaped coupon is about 38.1% more compliant than the circular-cut
coupon. Their represented mechanical removed areas are now exactly equal; the
acoustic mesh areas differ by 0.29%. The stiffness effect is distinct from airflow.
The f-hole compliance changes about 0.38% between the last two meshes; its complex
mobility changes 6.72%, illustrating why a stable static result alone is insufficient.

The f/uncut compliance contrast changes 0.33% at the final refinement, the
circle/uncut contrast 0.93%, and the f/circle thin-conductivity contrast 0.19%.
The finest analytic circular/elliptical conductivity checks have a maximum error
of 0.273%. Increasing the retained modal inventory changes the mechanical response
by approximately 1.5–2.0%; the larger sums represent 98.6–99.1% of direct static
compliance. These are numerical checks for the simplified model, not experimental
validation of a real instrument.

These results support carrying **cut-induced plate flexibility** into subsequent
body experiments rather than changing only an aperture area or adding generic
reverb. They do not establish the missing hollow timbre, the sampled instrument's
dimensions, or a real violin's bridge-hill frequency. A mechanical mobility curve
must not simply be applied as an audio filter.

The next integration must project cut-plate modes into the bridge, cavity,
back/soundpost and radiating-surface network, preserving their phase and coupling.
The diagnostic inventory reaches about 17 kHz, above the 24 kHz renderer's 12 kHz
Nyquist limit. It must not be compiled wholesale into audio filters. A validated
low-frequency reduction must preserve the omitted modes' compliance contribution
while respecting the runtime bandwidth.
Actual shell arching, ribs, bass bar, bridge flexibility, and directional radiation
remain material gaps. Freeze that model before comparing performance-matched audio.
No new audition or native instrument change is claimed by this isolated study.

## Sources and validation

[Nia et al.](https://doi.org/10.1098/rspa.2014.0905) establish the conductance
formulation and interacting-aperture approach. [Gough's bridge-island study](https://isma2017.cirmmt.mcgill.ca/proceedings/pdf/ISMA_2017_paper_34.pdf)
motivates studying the cuts' structural effect, including earlier simplified
rectangular-plate experiments. [The pyfe3d formulation documentation](https://saullocastro.github.io/pyfe3d/shell_quad4.html)
documents MITC4 tying points and quadrature. Our solver is independently implemented
from these mathematical formulations; no third-party source code is vendored.

Tests cover rigid patches, exactly three unconstrained element rigid modes,
positive mass, no extra hourglass mode, analytical plate frequencies, thin-plate
behavior, static convergence, physical patch normalization, reciprocity, passive
mobility, circular/elliptical conductance, scaling, pair interaction and bounds.
No recordings are accessed; existing corpus licensing, specimen and measurement
uncertainties are neither resolved nor changed by this study.

The full suite passed 842 tests with four skips; the final six targeted tests also
passed after adding complete-cluster handling. Completion audits verify all three
registered runs against their archived implementations. Accepted synthesis,
instrument hierarchy and deterministic audio behavior remain unchanged.
