# Playable coupled cut-plate experiment

`luthier cut-body` turns the [f-hole diagnostic](luthier-fholes.md) into an
experimental bowed-body response. It couples the cut plate's physical bridge,
volume and post ports to a back plate and cavity, then calculates compact
monopole pressure. Mechanical bridge mobility is not used as an audio EQ.
This is an audition of a flat plate coupon, not a reconstructed real violin.

```sh
python3 scripts/instrument_study.py luthier cut-body --help
python3 scripts/instrument_study.py luthier cut-body register \
  build/luthier-geometry-body-v1 build/luthier-fholes-v3 build/cut-body-new
python3 scripts/instrument_study.py luthier cut-body run build/cut-body-new
python3 scripts/instrument_study.py luthier cut-body summary build/cut-body-new
python3 scripts/instrument_study.py luthier cut-body audit build/cut-body-new
python3 scripts/instrument_study.py luthier cut-body review build/cut-body-new build/cut-body-review-new
```

`compile` and `render` may run separately. Registration freezes source and input
hashes, physical parameters, comparison arms, numerical gates, render budgets,
performance controls and exposure roles. Compilation is independent of reference
audio. Failed attempts remain intact. There is no optimizer or automatic promotion.

## Reduced mechanics and pressure

The top is the prior 200 × 120 × 2.8 mm orthotropic MITC4 coupon, with the same
simply supported rim, physical bridge-foot patches, and authored f-shaped cuts.
Its three work-conjugate ports are lateral bridge force, integrated transverse
material volume, and the right-foot patch's average displacement. The volume
integral excludes removed elements. The post attaches at that right-foot patch;
this is an authored support location, not a measured installed soundpost.

With plate stiffness `K`, mass `M`, and load columns `B`, the reduction starts
with all columns of `K^-1 B`. Repeated `K^-1 M` applications enrich the basis.
Each column is mass-normalized before twice-reorthogonalized rank testing, so
the volume port cannot disappear merely because its units produce smaller values.
Six block levels retain at most 18 plate coordinates. Eight levels provide an
independent convergence check with at most 24 coordinates. The complete static
matrix `B.T K^-1 B`, including cross-port terms, must be reproduced.

The coupled system adds one flat back-plate sine mode and an expelled-air volume
coordinate. The back uses the same rectangular dimensions, 3.5 mm thickness,
650 kg/m³ density and declared orthotropic material constants. Cavity volume is
length × width × 30 mm. Its aperture inertia uses the audited interacting-pair
finite-wall conductance from the f-hole diagnostic. A 60 kN/m post adds positive
rank-one stiffness; cavity compression adds `rho*c²/V * a*a.T`. Outward top,
back and expelled-air volumes use the same sign convention. An ideal rigid
bridge maps lateral string force to opposite vertical foot forces.

The assembled damping is `C = alpha*M + beta*K`, with damping ratio 0.04 at
200 and 900 Hz. This effective Rayleigh law is explicitly a hypothesis, not
identified material loss or measured body decay. In direct dynamic checks the
post and cavity stiffness receive the same `1 + beta*s` factor.

Pressure is `rho/(4*pi*1m) * s² * a.T * (M*s²+C*s+K)^-1 * b`.
Every reduced mode, with its signed pressure residue, is compiled to a stable
biquad by the bilinear transform. High analog frequencies are warped, not
aliased; they remain numerical closure preserving the reduced system, not
validated acoustic resonances. No modes are silently dropped at Nyquist, and
there is no ad hoc residual-compliance filter.

## Numerical and rendering checks

The full sparse plate remains the numerical reference. A five-coordinate
port-feedback solve couples its exact dynamic multiport receptance to the back
and aperture. Both full and reduced systems are evaluated at the same bilinear-
warped frequency. This tests the reduction separately from discretization.

- Static multiport and reciprocity errors are scaled by `sqrt(Hii*Hjj)`.
- Six/eight-level pressure discrepancy must be below 0.5% aggregate complex L2
  on 2,000 logarithmic points spanning 30–900 Hz, with equal point weights.
- Full sparse pressure discrepancy must remain below 1% aggregate and 3% of
  the reference band's maximum amplitude. Scaled multiport discrepancy must
  remain below 1%. No pointwise ratios at antiresonance zeros are used.
- Full checkpoints include 31 logarithmic seeds, reduced resonances and their
  damping neighborhoods, and the five largest dense-grid reduction discrepancies.
- The assembled 1.0/0.8 mm mesh pressure discrepancy is reported separately,
  with a preregistered 15% aggregate gate. This is not an absolute accuracy claim.
- The complete native hybrid response is checked across DC–Nyquist. Native and
  cached rendering must agree within 2e-14, 137-frame studio replay must be exact,
  contact must remain zero, and the four-second tail must decay below 1e-8.

The existing `CompiledGeometryBody` accepts a bounded 3–32 filters; previous
three/four-mode snapshots and their rendering are unchanged. A serialized
experimental candidate plays without the FEM compiler or corpus. It can be
checked independently using `luthier geometry-body probe CANDIDATE NEW_OUT`.

## Auditions and analysis

All arms use the same inherited source and frozen reference-derived timing,
pitch and amplitude motion. The earlier noisy contact path remains muted.
One training-only scalar converts nominal f-body pressure into the baseline
low-frequency audio scale; all candidates share it. The hybrid replaces 25%,
50% or 100% of the old output through a fixed 700 Hz low-pass. Upper-frequency
response remains inherited. The crossover is a modeling boundary, not evidence
that compact monopole radiation is accurate throughout that range.

Audition orders are stored in `report.json`:

- `comparison`: reference → contact-free incumbent → 50% f-cut body.
- `cuts`: 50% f-cut body → 50% equal-area circular-cut body.
- `mixtures`: 25% → 50% → 100% f-cut replacement.
- `mechanisms`: f-cut → uncut plate with f conductance → f-cut with circular
  conductance. The uncut/open-cavity arm is a deliberately nonphysical virtual-
  opening control isolating mechanical stiffness.
- `performance`: reference → flat-control f-body → performance-matched f-body.

`common-gain-*` preserves one shared gain across generated candidates.
`rms-matched-*` supplies a separately labeled training-RMS-matched listening
comparison; it does not change scoring or establish perceptual equal loudness.
All files use common anti-clipping headroom within each listening set. Full
phrase float WAVs and portable unparented candidate JSONs are also retained.

Reference-energy percentile error leads the report, with full-spectrum shape,
within-band and harmonic-motion/timbre diagnostics retained per development note.
Reference partitions are identical across candidates. `performance-controls.json`
retains original tracking details and fallbacks; a flat counterfactual is rendered.
No winner is selected from evaluation scores or listening results.

The recording is the already examined URMP violin excerpt, not fresh validation.
Corpus metadata says CC0-1.0, but local archive identity is not byte-authenticated
against the published gzip. Actual instrument dimensions, arching, bassbar, ribs,
bridge flexibility, microphone and room remain unknown. Neither the coupon nor
its one-mode back identifies the source of the recording's hollow timbre.

## First audition results

`build/luthier-cut-body-v1` completed numerical and native replay checks. The
1.0/0.8 mm assembled-pressure changes were 0.20% for the uncut plate, 4.23% for
the f-shaped cuts, and 1.01% for circular cuts. Six/eight-level f-body reduction
error was 0.000070%; reduced/full sparse f-body pressure error was 0.000152%.
Reduction error is therefore negligible beside the coupon's mesh uncertainty.
These numbers do not measure accuracy against a real instrument.

All candidates have 18 reduced plate coordinates plus back and air: 20 compiled
filters. The f-body analog modal inventory spans 260.5–11235.8 Hz, bilinear mapped
to 260.4–7438.3 Hz. The uncut and circular inventories extend above Nyquist in
analog frequency and are likewise warped, not truncated. High-mode closure must
not be interpreted as measured audible resonances. The separate review reproduces
the compiled pressure curves exactly and records all ranges and matrix diagnostics.

The new body **did not improve the recorded-reference metric**. Reference-
percentile magnitude error is 46.32% for the contact-free incumbent, versus
52.83%, 64.96% and 99.58% for 25%, 50% and 100% f-body replacement. At 50%,
the circular, stiffness-only and airflow-only controls score 165.44%, 92.85%
and 59.49%. This level-sensitive error is unbounded; it is not perceptual accuracy.
Full-spectrum normalized shape error also increases, from 30.71 to 34.00 for
50% f-body replacement. No candidate is promoted or selected from these scores.
The purpose of the clips is to audition the mechanism before changing the
assumed body geometry, source or coupling.

All seven arms preserve the same performance identity, have zero contact,
native/cache error at most 6.39e-15, exact 137-frame studio replay and decayed
tails. Explicit mapped-pole checks put the maximum hybrid transfer below 7.40.
The fresh-process f-candidate probe also passes without corpus access or physical
compilation. The complete suite passed 848 tests with four skips, followed by
six focused tests including the corrected budget preflight. See the separate
operational deviation below before describing overall protocol compliance.

## Operational accounting

The initial `build/luthier-cut-body-v1` protocol budgeted 18 native executions
but omitted six existing preparation/oracle renders. Its seven fixed arms use
14 whole/replay executions plus one flat counterfactual: 21 executions in total.
This is an operational protocol deviation, not a fully compliant budget pass.
The audited review sidecar lists the executions and preserves the original
registration and results unchanged. No extra candidates, adaptive searches or
evaluation-driven changes were introduced. Numerical and rendering checks remain
separate from budget compliance.

Future registration budgets 24 total native executions and checks the full
preparation + arm + counterfactual count before reference access. A focused test
requires an insufficient budget to fail before decoding the corpus. The `review`
sidecar also records reduction rank, mass orthogonality, original stiffness
asymmetry, modal frequency ranges, checkpoint predictions, and explicit pole-
neighborhood response checks without changing the candidate or audition gains.
