# End-to-end bowed geometry comparison

This experiment compares three fresh modeling approaches for violin, viola and
cello, with the same Iowa training recordings and a cap of 49 objective evaluations
per arm. It also scores the previous sample-fitted and incremental-geometry models
as historical references. Those historical models used different data and budgets.
They are not matched controls. Requirements: [BOW-11](../requirements/bowed-performance.md).

## The three approaches

1. **Geometry-naive:** begin with the independent authored scratch profile; fit
   source and effective body parameters through four complete coordinate sweeps.
2. **Incremental geometry:** begin with the same independent profile; spend three
   coordinate sweeps fitting it, then use the remaining budget for body-length
   perturbations through the existing similarity adapter.
3. **Geometry-first:** compile an independent plate/cavity response and physical
   contact description before fitting. Fit four complete sweeps over contact
   distance, rolloff, footprint, damping, effective stiffness correction and body
   gain. This changes both the source law and the body approximation; it is not
   an initialization-only ablation.

No fresh arm inherits the previously fitted coefficients. The original naive
prior, initial geometry-first model, incremental intermediate model and all fitted
snapshots are retained. No candidate is automatically promoted.

## Physical model and uncertainty

The descriptions in `examples/instruments/geometry-first-bowed/` carry explicit
units and assumptions. Back lengths come from the preceding maker-informed
hypotheses; speaking lengths use manufacturer reference values. Widths, rib depths,
plate thicknesses, material values, effective opening geometry, playing distances,
coupling strengths and decay times are authored plausible estimates. They are not
measurements of the recorded specimens.

The compiler combines an uncoupled Helmholtz air mode with four simply supported,
flat orthotropic plate modes. Grain runs along body length. A fixed rule enumerates indices 1–4 on each axis and selects the four lowest
frequencies that remain within the runtime 30–4000 Hz mode range across the
entire stiffness-correction interval. Selection uses geometry at unit correction,
so membership stays fixed during fitting. Omitted modes and their frequencies
are reported, including low modes excluded by the runtime limit. This rule is
declared before sample access and never uses recording error.
SI conversion uses metres, pascals, kilograms and seconds:

```text
nu_yx = nu_xy * E_y / E_x
D_x = E_x * h³ / (12 * (1 - nu_xy * nu_yx))
D_y = E_y * h³ / (12 * (1 - nu_xy * nu_yx))
D_xy = nu_xy * E_y * h³ / (12 * (1 - nu_xy * nu_yx))
D_s = G_xy * h³ / 12
omega² = (D_x*k_x⁴ + 2*(D_xy + 2*D_s)*k_x²*k_y² + D_y*k_y⁴) / (rho*h)
k_x = m*pi/L; k_y = n*pi/W; f_plate = omega/(2*pi)
V = L * W * rib_depth * cavity_shape_factor
f_air = 343/(2*pi) * sqrt(opening_area/(V * effective_opening_length))
```

The plate equation follows the simply supported orthotropic formulation in
[this NASA report](https://ntrs.nasa.gov/api/citations/19860008651/downloads/19860008651.pdf).
[UNSW's Helmholtz discussion](https://phys.unsw.edu.au/jw/Helmholtz.html) explains
the cavity approximation and why compliant instrument bodies complicate it.
[Violin construction measurements](https://www.phys.unsw.edu.au/music/publications/mclennan/profile2.pdf)
illustrate the need for actual specimen material and plate measurements; they do
not establish the values of these sample instruments.

The fixed nominal material assumptions are density 450 kg/m³, longitudinal
modulus 11 GPa, transverse modulus 0.8 GPa, shear modulus 0.6 GPa and Poisson ratio
0.35. A fitted effective stiffness correction multiplies the three moduli together;
it is not an identified wood property. The approximation omits arching, the back
plate, bass bar, soundpost, boundary compliance and plate–air coupling. Coupling
weights and T60 values remain declared authored priors, and the existing passive
body graph retains its low-pass observation path.

For source excitation, the compiler converts physical contact distance and
footprint to open-string fractions. The runtime uses:

```text
L_stopped/L_open = 2**((open_pitch - nominal_note_pitch)/12)
```

Fixed contact distance and footprint are normalized to that nominal stopped
length. All contacts must remain within the supported two-octave string range.
Bends, vibrato and portamento retain prescribed frequency trajectories; geometry
is not continuously solved during them. Pizzicato uses its own relative pluck
position, not the bow position. This is a prescribed periodic excitation model,
not a nonlinear bow-friction or string-tension solver.

`GeometryFirstBowedModel` is a distinct strict runtime format. It contains compiled
body modes and normalized source coefficients, with no runtime physical solve or
parent lookup. The injected factory recognizes its type and delegates older models
unchanged. The separate format prevents accidental playback through the older law.

## Data, budgets and commands

The common optimizer set is the previous 36 metadata-selected Iowa recordings,
of which 31 passed the fixed qualification gates. All three arms use precisely
the same successful IDs, windows, measured frequency anchors and hierarchical
string/pitch weights. Source-specific validation remains separate. Previously
opened Iowa and TinySOL validation is retrospective; reserved samples remain
unopened. TinySOL specimens are unidentified and the historical baselines already
used that source.

Naive and geometry-first get 48 proposals after their initial evaluation, using
steps .20, .06, .015 and .005 of their declared parameter intervals. Incremental
gets 36 ordinary proposals and at most 12 body-length proposals. All paths have
an enforced 49-unique-objective-call cap. Exact-model cache hits and rejected
candidates do not perform graph renders. Actual counts are reported, not padded.
Parameter spaces and mechanisms differ, so an equal cap does not establish equal
optimizer difficulty, convergence or a global optimum.

```sh
python3 scripts/instrument_study.py bowed-end-to-end register build/bowed-expanded-study-v1 build/bowed-geometry-study-v1 examples/instruments/geometry-first-bowed build/bowed-end-to-end-v1
python3 scripts/instrument_study.py bowed-end-to-end fit build/bowed-end-to-end-v1
python3 scripts/instrument_study.py bowed-end-to-end evaluate build/bowed-end-to-end-v1
python3 scripts/instrument_study.py bowed-end-to-end summary build/bowed-end-to-end-v1
python3 scripts/instrument_study.py bowed-end-to-end audition build/bowed-end-to-end-v1 build/georgia-bowed-end-to-end-v1
```

Registration pins code, input descriptions, historical completions and reference
inventories, and preflights the geometry parameter-box corners before audio access.
All nine selections freeze before evaluation. Shared eleven-band absolute/relative
and temporal features are unchanged; detailed attack/decay/timbre reports are
separate hashed files. Historical per-recording losses must replay within 1e-14.
The Georgia audition retains authored notes, resolved expression, fixed gains and
complete tails, and verifies the original baseline WAV.

## Verification of the registered run

`build/bowed-end-to-end-v1/` contains the frozen source snapshot, descriptions,
parameter-corner preflight, training traces and nine selected models. The final
implementation passed 675 tests (four skipped). The additional executable
`tests/runtime_geometry_first_probe.py` checks the mode-selection policy and
replays every serialized model without filesystem reads during DSP, then compares
whole-graph and 137-frame spooled rendering with slurs, bends, string crossings and
pizzicato. Run it using the research environment and the run's `frozen.json` path.

Mode omission is a conservative runtime truncation policy, not evidence that a
physical instrument lacks those modes. In particular, the cello's lowest plate
mode falls below the supported range at the low stiffness endpoint and is omitted
from this fixed four-mode approximation.

## Completed comparison: v1

All nine selections froze before evaluation. Each arm used the same 31 qualified
Iowa optimizer recordings; actual unique objective evaluations ranged from 37 to
42, below the 49 cap. There were 846 qualified diagnostic recordings across
training, development and evaluation, with 146 rejections preserved unchanged.
No reserved recordings were opened. Historical per-recording errors replayed
within 1e-14, and the independent audit verified code, inputs, diagnostics,
training weights, snapshot hashes and budgets.

For the **evaluation-role arco recordings**, relative error changes below use
the fresh geometry-naive fit as denominator; negative means lower objective error:

- Iowa violin (26 recordings): incremental +0.27%; geometry-first +14.10%.
- Iowa viola (29): incremental -0.54%; geometry-first -8.75%.
- Iowa cello (26): incremental -0.09%; geometry-first -9.66%.
- TinySOL violin (87): incremental +0.46%; geometry-first -1.49%.
- TinySOL viola (89): incremental -0.87%; geometry-first +11.15%.
- TinySOL cello (84): incremental +0.19%; geometry-first +5.53%.

The historical mixed-source fitted models remain better than all fresh arms on
TinySOL. Geometry-first has the lowest Iowa arco error among both fresh and
historical candidates for viola and cello; the historical violin remains better.
Different historical training data and budgets prevent interpreting those
historical comparisons as causal evidence for one method.

Geometry-first's Iowa pizzicato changes versus fresh naive are -0.22% violin
(6 recordings), -2.01% viola (9), and -1.40% cello (18). These small differences
are descriptive, not demonstrated significance. Pizzicato was not the training
objective. Arco fitting makes some pizzicato scores worse than their own priors;
this remains a separate modeling limitation.

None of the six fitted physical/effective parameters hits its declared bounds.
Selected body gains are violin 0.12, viola 0.68 and cello 0.16; the body is not
switched off. Selected stiffness corrections are 0.9325, 1.06 and 1.42. These
numbers are effective fitting coefficients, not identified wood properties.
The air frequencies are approximately 278, 215 and 102 Hz respectively. Detailed
selected descriptions, plate frequencies and omitted modes are in
`physical-translations.json`.

**Conclusion:** the reduced-order geometry-first path helps Iowa viola and cello,
but does not reliably transfer across recording sources. It also changes source
excitation and body response together, so this experiment cannot attribute gains
specifically to geometry initialization. The current results justify retaining
it as an experimental path, not replacing all bowed instruments. A follow-up
should separately ablate the body and stopped-string excitation, and test a
broader set of declared physical priors using training-only selection. Evaluation
here is retrospective and must not be relabeled an unseen holdout.

The completed source-separated numbers, including prior and historical losses,
are in `build/bowed-end-to-end-audit.log`; the full analysis is
`build/bowed-end-to-end-v1/analysis.json`, with hashed detailed timbre reports
under `diagnostics/`. The reusable study commands above reproduce the procedure
in a new output directory. Corpus provenance and licensing records remain those
of the expanded study: TinySOL requires CC BY 4.0 attribution; Iowa's publisher
permission statement is recorded without inventing an SPDX identifier. Recorded
specimen measurements and TinySOL maker identities remain unresolved.

Recording counts are not independent instrument counts: multiple string and
dynamic realizations of a pitch are related. No significance claim or confidence
interval is attached to these descriptive percentages. Interior parameters and
positive body gains do not establish identifiability, convergence or correct
physical geometry.

The completed Georgia audition is `build/georgia-bowed-end-to-end-v1/`: the
original and all three fitted paths preserve the same 1,101 notes and resolved
GOAT expression. Mixer gains are unchanged, with no normalization. Original WAV
replay is exact; every render is unclipped and ends with a zero tail. Candidate
renders last 237.117875 seconds; the original lasts 237.917875 seconds because of
its longer tail, not altered score timing. Absolute peaks are approximately
0.363 naive, 0.362 incremental and 0.313 geometry-first. These are equal-mixer
comparisons, not loudness-matched listening tests. No native instrument or
hierarchy entry was replaced.

The subsequent [source/body ablation](bowed-source-body-ablation.md) separates
these approach packages using fixed donor swaps and a fresh four-cell fit. It
finds that source changes drive most of the Iowa improvements and regressions,
with source-dependent interactions and no universal promotion.
