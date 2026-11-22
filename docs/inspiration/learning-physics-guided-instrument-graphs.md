# Learning how physics should shape Submediant instrument graphs

Status: research proposal and next-experiment plan, 2026-11-21. This extends the
[compiler handoff](physics-guided-instrument-compiler.md); it does not amend
requirements or claim a general graph compiler has been implemented.

The reusable result should be a library of tested mechanisms, graph structures
and control relationships. A fitted preset is one output of that process. The
stronger result is a mechanism that predicts a change it was not fitted to.

## Three claims with different evidence

1. **Effective fit:** coefficients reproduce selected recordings. Our current
   xylophone work establishes this within a narrow reused development corpus.
2. **Physics-guided prediction:** constrained mechanisms predict withheld
   changes in pitch, excitation, geometry or musical context. This is the next
   research target; a lower spectral error alone does not establish it.
3. **Physical identification:** inferred quantities agree with independently
   measured properties of the actual specimen. Missing same-object dimensions,
   force/contact and capture measurements currently prevent this claim.

These distinctions matter even with eleven spectral bands. Many sounds and
graphs can share band-energy distributions. Timing, partial trajectories, decay,
level and response to interventions add complementary information; none makes
unknown physical measurements appear automatically.

## A concrete ambiguity in the current compiler

Run this self-contained synthetic probe without reference recordings:

```sh
PYTHONPATH=src python scripts/probe_bar_identifiability.py
```

The generated `build/physics-graph-learning/bar-identifiability.json` records
synthetic descriptions, compiler outputs, waveform comparisons and scaling
checks. Every supplied physical value is labeled inferred synthetic data.

The uniform rectangular-beam prior uses
`f1 proportional to h / L² * sqrt(E / rho)`.
Its logarithmic frequency sensitivity to `(L,h,E,rho)` is `(-2,1,0.5,-0.5)`.
Frequency alone constrains that combination rather than four independent values.

The probe compiles geometry-driven frequencies with `require-geometry`, not the
pitch-anchored policy. A 0.4 m long, 0.02 m thick bar and a 0.8 m long, 0.08 m
thick bar produce the same 497.63958 Hz fundamental and exact same PCM under
the current compiler. Multiplying both modulus and density by four gives another
exact match. Eleven-band differences are also exactly zero. The independent
single-parameter scaling checks agree with the analytical law to 1e-12.

This is a limitation of this simplified forward model: geometry affects frequency
while effective gains, decay and fractional strike position are held fixed.
Mass-dependent force response, absolute impact location and radiation are absent.
More physical measurements or a richer observation model can distinguish these
objects. The result does not assert that the real bars sound identical.

## Factor the causal graph, including the observation

```mermaid
flowchart LR
    I[Physical description and evidence] --> C[Constrained family compiler]
    G[Resolved musical gestures] -. typed events .-> E[Exciter or contact mechanism]
    C --> E
    C --> V[Vibrating object]
    E --> V
    V --> B[Optional body or radiator]
    V --> M[Instrument output mix]
    B --> M
    M --> R[Separate room and capture observation]
    R --> A[Common acoustic measurements]
    A --> T[Compare withheld interventions]
```

This is a proposed causal decomposition, not an existing Submediant graph schema.
Whether a dry path exists, which excitation drives a body, and whether coupling
is one-way are family-specific decisions. A body/radiator is not automatically an
extra parallel signal to add on top of a complete radiated signal.

The model distinguishes physical parameters, effective synthesis coefficients,
performance choices and observation/capture parameters. It does not fit arbitrary
source and capture filters simultaneously: they can trade off without identifying
either. Capture is controlled where possible and otherwise treated as an explicit,
restricted nuisance model. Physical force/displacement labels require meaningful
units and calibration; current normalized computational signals do not acquire
force units just by renaming their ports.

The parallel bowed study provides a useful precedent. Its actual source has
pitched/contact contributions and a persistent, pitched-driven body. Read-only
evidence was inspected in the other checkout's `bowed_dsp.py`,
`bowed-layer-balance.md` and `expressive-instrument-components.md`; that work was
not imported or modified here. Its controlled pressure probe changes level with
little change in shares; color changes spectrum; preceding notes change the body
response. These are properties of that implementation, not general bow laws.

Coherent layers require cross-power terms: the energy of a sum is not generally
the sum of layer energies. The other study's Gram-matrix accounting and actual
gain rerenders distinguish layer self-power from the effect of changing a layer.
Passive resonance retains its history; its share of the mixture is an outcome,
not a universal target percentage or a reason to reset it at every note.

## A reusable learning loop

1. **State a physical hypothesis and alternatives.** Describe the mechanism,
   assumptions, expected intervention response, parameter units and uncertainty.
   Include a simple empirical baseline of comparable capacity.
2. **Generate a small typed candidate set.** Physics restricts mode structure,
   scaling, excitation location, damping and topology. It does not justify every
   optional body/noise/coupling node. Add one mechanism when a discriminating
   experiment supports it.
3. **Validate the forward model before inversion.** Check scaling, causality,
   finite energy/tails, stability, units, mode pruning, state continuity and exact
   deterministic execution. Synthetic law tests establish implementation behavior.
4. **Check observability.** Vary one control or parameter at a time and inspect
   acoustic response. Equivalent parameter combinations stay unresolved. If a
   local Jacobian is useful, use dimensionless perturbations, several step sizes,
   explicit bound handling and singular vectors. Numerical rank describes local
   distinguishability within this model, not unique material recovery.
5. **Fit shared relationships.** Use shared family parameters and a small number
   of specimen/exciter coefficients across notes. Avoid independent per-recording
   patches that can explain anything. Keep parameter uncertainty and bound hits.
6. **Predict a withheld change.** Freeze coefficients, feature selection and
   architecture before evaluating new pitches, controls, contexts or specimens.
   Repeated optimizer starts and changes to the measurement protocol make earlier
   inspected tests development data.
7. **Select and simplify.** Compare matched predictions using acoustic loss,
   complexity and measured block-render CPU/memory costs. Preserve failures.
   Prefer the smaller candidate when extra structure has no reproducible benefit.
8. **Compile and retain evidence.** Export the family structure, calibrated
   profile, physical description and instance separately. Each selected mechanism
   carries its applicable range, supporting experiments, alternatives, unresolved
   ambiguities and runtime capability requirements.

The result is a mechanism catalog with an evidence ledger, not a rule such as
"excess high-frequency energy means add noise". The same residual can arise from
contact, wrong partials, damping, phase interference, room response or alignment.

## Measurements with distinct responsibilities

- Modal/partial frequencies and pitch trajectories check the vibrating-object
  structure and tuning. Eleven broad shares cannot replace modal identification.
- Decay trajectories and complete releases check damping and stored state.
- Matched-register eleven-band shares compare spectral balance over time; retain
  per-note signed and absolute errors and coherent stem accounting where available.
- Short-window attack and onset-energy measurements complement the 85.3 ms
  default spectral window, which smooths rapid envelope changes. Short contact
  can still affect the spectrum and an effective duration might be inferred
  indirectly under a constrained model. Our current contact-time coefficient
  is an authored effective excitation parameter without an independent physical
  contact-time measurement; window length alone does not establish identifiability.
- Absolute level is scored separately from normalized shares. Noise floors,
  reproducible takes/seeds and uncertainty belong to the comparison.
- Context probes (isolated note, repeated hit, connected passage, damped note)
  check whether state and coupling predict behavior rather than merely fit a hit.

Feature weights and tolerances are frozen on development data with declared units
and measurement uncertainty. A score is not compared directly across feature or
protocol versions. Room/capture and musical arrangement remain confounds unless
controlled.

## The next decisive xylophone experiment

### Add note-relative spectral coordinates alongside absolute Hz

Use `r = frequency / reference_f0` as an additional coordinate. Absolute bands
ask where energy falls in Hz; ratio bands ask where it falls relative to a note.
For example, the third partial of a harmonic 220 Hz note is 660 Hz, while the
third partial of a 440 Hz note is 1320 Hz: both occupy ratio 3. A fixed 900 Hz
feature remains at 900 Hz while moving from ratio 4.09 to 2.05. Fixed-frequency
features could originate in a body, room, microphone or processing; these views
do not uniquely identify that origin.

For xylophone and other inharmonic sources, ratios are continuous rather than
restricted to integer harmonic numbers. Mode ratios and their changes across
bars are useful hypotheses; they are not rounded into a harmonic template.
For bowed/plucked strings, relative partial structure and absolute body/capture
response can both matter. Timbre need not be invariant under transposition.

The two representations are projections of the same measured spectrum. At one
fixed pitch, relative coordinates do not provide independent physical evidence.
Their main benefit is making cross-pitch relationships easier to express and
test. Do not double their statistical weight by treating them as independent
observations. A combined objective and its weights need a separate frozen
ablation against absolute-only and relative-only diagnostics.

Run the exploratory, controlled comparison with:

```sh
PYTHONPATH=src python scripts/probe_pitch_relative_bands.py
```

`build/physics-graph-learning/pitch-relative-bands.json` retains the default
absolute-band protocol, reference pitches, RMS, common ratio coverage, covered
and excluded powers, conditional relative shares and source analysis identities.
It uses the existing mean power spectra; no production analyzer API or fitting
objective is changed.

The synthetic notes are 187.5 and 375 Hz with matching time intervals and known
reference frequencies. Relative centers are 0.5, 1, 1.5, 2, 3, 4, 6, 8, 10, 12
and 16, projected through a conserving triangular bank on the common observable
interval 0.5–16. Both harmonic and inharmonic proportional-partial fixtures are
tested. The harmonic octave pair has an L1 share difference of about 148.98
percentage points in absolute bands versus 3.72 in relative bands. The
inharmonic pair gives 149.20 versus 3.28. These are sums across bands, not mean
per-band errors. Finite fixed-Hz windows have pitch-dependent ratio resolution,
so invariance is approximate.

Adding a known fixed 900 Hz component makes the relative change much larger
(30.27 points for the mixed fixture). The isolated fixed component's absolute
shares are identical, while its relative position changes. This demonstrates
coordinate behavior for a known synthetic component, not source attribution
from an unknown recording.

For paired reference/render scoring, both signals use the **same independently
checked reference-note anchor**. Separately report synthesized pitch error and
reference-pitch confidence. Aligning each signal to its own estimated pitch can
hide detuning: the deliberately +50-cent fixture gives relative L1 error 9.06
points with the common reference anchor, versus 3.77 when self-aligned. Across
different reference notes, each note has its own checked reference anchor.

Real comparisons need several safeguards before promoting this into fitting:

- Check reference pitch independently; score uncertain/unpitched attacks as
  unavailable in this view. For inharmonic bars, state which modal/pitch reference
  defines `f0`, rather than presuming a missing harmonic fundamental.
- Freeze a ratio interval observable for every compared pitch. At 24 kHz,
  ratio 16 is not observable for high xylophone notes. Use restricted common
  coverage or explicit register strata. Report below/above-coverage power and
  retain absolute shares and level; never turn unavailable high ratios into
  zeros or silently renormalize away their absence.
- Preserve the same onset-relative phases, window and hop initially. Record
  resolution in both Hz and ratio units. Cycle-relative time is a separate
  possible experiment, not implicitly part of this coordinate change.
- Inspect individual-note changes and absolute deviations; opposite movements
  can cancel in signed averages. Separate coherent layer effects where possible.

This makes relative banding a useful part of the mallet-transfer experiment:
test whether the exciter changes modal balance consistently relative to each
bar while absolute-frequency features and pitch errors remain visible.

[Hélie et al.'s DAFx 2023 timbre representation](https://www.dafx.de/paper-archive/2023/DAFx23_paper_35.pdf)
is a research precedent for a harmonic-like view tied to a fundamental.
[Puckette's discussion of designer spectra](https://msp.ucsd.edu/techniques/latest/book-html/node89.html)
also distinguishes partial trajectories from frequency-based spectral envelopes.
The specific dual-band probe above is an exploratory proposal, not a reproduction
of those systems or a perceptual-timbre metric.

### Withheld mallet-transfer prediction

Test whether a small contact mechanism predicts a mallet change on new pitches.
The candidate Iowa hard-rubber and rosewood recordings offer a starting point,
subject to file-level permission/provenance, pitch and capture-condition checks.
Their category names do not establish measured hardness, contact duration or
equal striking force. Different takes/dynamic labels are imperfect controls.

Use a shared bar profile across both mallet conditions, with identical per-pitch
frequencies and intrinsic decays. Give each mallet only a small contact/level
description. Compare three similarly constrained alternatives:

- Level-only change with the same bar graph.
- Empirical spectral tilt plus level change.
- A finite contact-pulse mechanism driving the same bar response, plus level.

Train on selected C5–B5 pitches and select on disjoint development pitches. Reserve
a genuinely unexamined register, such as C6–B6, for the frozen control-transfer
prediction after checking source availability. Do not call our previously
examined C5–B5 evaluation pitches a fresh final test.

Predict the **difference between mallet conditions at each withheld pitch**, not
two independently fitted recordings. Score changes in attack, partial/band
shares, decay and absolute level. Shared bar errors can then be separated from
whether the exciter relationship transfers. A pulse model earns its complexity
only if it beats level-only and comparable empirical alternatives under the same
budget without breaking pitch, headroom, tails or deterministic execution.

The current Gaussian frequency weighting plus attack envelope is not an exact
factorization into a physical force pulse convolved with a bar response. A new
contact/bar candidate therefore needs an opt-in version; it is not a supposedly
sound-preserving extraction of the current leaf. No larger tube/radiator graph
is added until a separate intervention motivates it.

Even a successful mallet-transfer experiment supports predictive usefulness,
not measured material identification. Stronger physical validation would measure
several bars from the same stock, control strikes/capture, fit a shared material
combination on some geometries, and predict withheld geometries. The current
same-object measurement gap remains open.

## Transfer across families and runtime limits

For marimba, reuse tuned-bar/contact mechanisms while independently changing
undercut, range, resonator and profile evidence. Compare transfer with a fresh
fit; inherited code does not establish inherited acoustic validity.

For plucked strings, the analogous experiment varies pluck position or pick
contact while sharing string/bridge/body parameters. Courses, slightly different
tunings and sequential contact are explicit relations, not just extra oscillators.
For bowed strings, sustained excitation, contact noise and gesture trajectories
have different lifetimes from passive body state. A true bow-friction feedback
model would require a separately validated stable solver; the current empirical
cello source does not already implement it.

Today, the experimental xylophone compiles a fixed modal bank into one block
`AudioComponent`. The Wiggle VM remains a bounded acyclic integer graph with a
linear envelope; it cannot directly execute arbitrary exponential/modal or
feedback physics. Equipment composites provide real audio routing, observations
and block execution, but new typed strike/plan contracts, definition decoding,
factory dispatch, normal studio preflight, panels and export integration still
need explicit work. Public interfaces and persistence await separate review.

An offline beam/FEM/waveguide calculation may propose coefficients and topology;
playback still uses a small supported deterministic graph. Unsupported mechanisms
remain explicit gaps. No external graph feedback, general control scheduler or
nonlinear physics runtime is implied by this proposal.

## Research anchors

[Julius O. Smith's physical-model overview](https://dsprelated.com/freebooks/pasp/Physical_Models.html)
connects state-space descriptions with modal filters and waveguide implementations.
It supports choosing a suitable computational representation for a mechanism;
it does not make a fitted preset physically identified.

[Lagrange and Scherrer's two-step modal identification](https://www.dafx.de/paper-archive/2008/papers/dafx08_21.pdf)
uses broad analysis to select regions for focused modal estimation. This suggests
eleven-band diagnostics can guide a subsequent partial/decay investigation rather
than serve as the only identification objective.

[DiffSound (SIGGRAPH 2024)](https://jiajunwu.com/papers/diffsound_siggraph.pdf)
demonstrates an offline differentiable pipeline linking geometry/material models,
modal analysis and sound rendering under its experimental assumptions. It is
research precedent, not a capability or identification guarantee of Submediant.
No implementation code or dataset from these sources was copied by this work.
