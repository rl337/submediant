# Separate bowed source and body contributions

The `bowed-ablation` command compares the four combinations of authored/physical
body and legacy/stopped-length excitation, for violin, viola and cello. It follows
[BOW-09–11](../requirements/bowed-performance.md) and extends the
[end-to-end comparison](bowed-end-to-end-comparison.md) without replacing native
instruments or promoting a candidate.

## Two complementary comparisons

The first digit selects the source (0 legacy, 1 stopped-length); the second selects
the body (0 authored, 1 physical). Thus 00 is the old approach, 01 changes only the
body package, 10 changes only the source package and 11 changes both.

- **Frozen donor square:** combine the source and body packages from the two
  previously fitted endpoints. No fitting follows these swaps. The components
  were co-adapted in their original fits; a poor transplant may reflect that
  co-adaptation rather than an intrinsically inferior component.
- **Freshly fitted square:** independently initialize all four combinations and
  fit each with the same 31 qualified Iowa training recordings, objective,
  weighting, four coordinate sweeps and 49-unique-objective-evaluation cap.
  Keep factor-specific priors and bounds fixed across the corresponding cells.
  Retain all twelve unfitted priors as well as all twelve selected models.

This isolates **source and body approach packages**, not equations alone. The
legacy source has its original fractional-contact priors and bounds; the new
source has physically admissible contact distances and widths. The body factor
includes mode frequencies, decay/coupling coefficients, frequency scale and body
gain. The physical body's adjustable frequency parameter is effective stiffness;
the authored body's is uniform frequency scale. Equal search caps do not imply
equal optimization difficulty or convergence.

Only body modes, scale and gain transfer from the body donor. All non-body numeric
profile fields must match, and source coefficients come from the source donor.
Metadata names/pins do not select DSP. Inactive offline control representations
are reported and cannot affect the compiled runtime snapshot. The new strict
snapshot format dispatches through an injected source factory; older instruments
retain their existing implementation and PCM.

## Evidence and contrasts

Registration pins the previous completion, source/model/analysis evidence,
reference inventories, physical descriptions and a new source archive. All 768
parameter-box corners compile before audio access. All twelve fresh fits and
twelve fixed donor combinations freeze before evaluation. A separate fit-complete
hash protects that boundary. Both diagonal cells must reproduce the previous
run's active parameters, initial and fitted training loss, body modes and PCM.
Every evaluation recording must also replay its previous diagonal losses.

The same qualification rules and previously opened 846-recording diagnostic pool
are retained, with 146 failures kept explicit. Training and development diagnostics
remain distinct from evaluation-role recordings. Reserved samples remain unopened.
Iowa and TinySOL results stay separate; TinySOL specimen dimensions are unknown.
These are retrospective diagnostics, not fresh independent validation.

For each common weighted group, report losses and these signed simple effects:

```text
source on authored body = L10 - L00
source on physical body = L11 - L01
body on legacy source  = L01 - L00
body on stopped source = L11 - L10
interaction            = L11 - L10 - L01 + L00
```

Negative simple effects indicate lower objective error. Interaction is a
non-additivity statistic of this objective and model comparison, not measured
physical coupling. Report the frozen and refitted squares separately. Counts are
recordings, not independent instruments; related pitches/dynamics/strings do not
supply independent replications. No significance claim is attached to the raw
contrasts. Arco is primary; pizzicato is secondary because the source factor also
changes the pluck law and was fitted only on arco.

The shared eleven-band absolute/relative and temporal objective is unchanged.
Detailed attack, decay and timbre diagnostics remain outside fitting and are
stored as individually hashed reports. Dimensions, material properties and modal
truncation retain the previous study's explicit assumptions and limitations.
Corpus licenses/provenance remain unchanged: TinySOL CC BY 4.0 attribution and
Iowa's recorded publisher permission, without an invented SPDX identifier.

## Commands

```sh
python3 scripts/instrument_study.py bowed-ablation register build/bowed-end-to-end-v1 build/bowed-ablation-v1
python3 scripts/instrument_study.py bowed-ablation fit build/bowed-ablation-v1
python3 scripts/instrument_study.py bowed-ablation evaluate build/bowed-ablation-v1
python3 scripts/instrument_study.py bowed-ablation summary build/bowed-ablation-v1
python3 scripts/instrument_study.py bowed-ablation audition build/bowed-ablation-v1 build/georgia-bowed-ablation-v1
```

Each run needs a fresh directory. The summary also audits artifact/input/code
hashes, common training weights and budgets. `tests/test_bowed_ablation.py` tests
factor isolation, strict parsing, Config substitution, inactive controls and
endpoint replay. `tests/runtime_bowed_ablation_probe.py` accepts `frozen.json`
under the research environment and checks all saved snapshots with filesystem
reads and physical compilation forbidden during DSP, then compares whole-graph
rendering against 137-frame spooling with slurs, bends, crossings and pizzicato.

Georgia auditions retain the original score, resolved GOAT expression and mixer
gains, with no normalization. The original WAV must reproduce exactly and every
candidate must finish unclipped with its full tail. Listening comparisons are
separate from the isolated-note fitting objective.

## Execution checks for v1

The registered run is `build/bowed-ablation-v1/`. All twelve fits completed and
froze. Both diagonal cells reproduced the prior experiment's selected active
parameters and body modes exactly, initial/final training losses within 1e-15,
and actual probe PCM exactly. All 36 runtime snapshots (twelve selected,
twelve fixed donor combinations and twelve priors) rendered deterministically
without filesystem reads or physical compilation during DSP. Each also matched
whole-graph and 137-frame spooled rendering across slurs, bends, string crossings
and pizzicato. The final regression suite ran 682 tests with four skips.

## Results: source changes dominate the Iowa contrasts

All 846 qualified recordings completed, with the same 146 rejections. All four
diagonal entries (fixed and refitted 00/11) replayed previous per-recording losses
within 1e-14. Code, input, diagnostic, freeze-boundary, common-weight and budget
audits passed. Fresh arms used 35–40 unique objective evaluations each. Extra
endpoint PCM verification renders are counted separately from fitting.

For **refitted arco evaluation**, these percentages use the common old-source /
old-body loss (00) as denominator. In each line the order is **body only (01),
source only (10), both (11)**; negative means lower error:

- Iowa violin, 26 recordings: **+1.80%, +11.73%, +14.10%**.
- Iowa viola, 29: **−0.96%, −9.18%, −8.75%**.
- Iowa cello, 26: **+4.54%, −10.55%, −9.66%**.
- TinySOL violin, 87: **+1.81%, −1.44%, −1.49%**.
- TinySOL viola, 89: **+1.07%, +9.23%, +11.15%**.
- TinySOL cello, 84: **+7.00%, +8.67%, +5.53%**.

The **fixed donor square** supports the source-driven interpretation on Iowa:
source-only swaps change violin/viola/cello error by +13.37%, −8.55%, −12.30%;
body-only swaps change them by +0.82%, +0.30%, +4.34%. On TinySOL the corresponding
source-only changes are −1.73%, +9.09%, +0.02%, and body-only changes are +0.19%,
+3.01%, +6.97%.

Thus the new source package drives most of the earlier Iowa gains for viola and
cello and the violin regression. The physical body package alone does not provide
a consistent improvement. This is evidence about the declared models, priors,
bounds and optimizer, not proof that a specific physical equation is responsible.
All three new-source/old-body fits had the lowest training error, but that ranking
did not consistently transfer to evaluation recordings.

TinySOL cello illustrates adaptation and interaction: its fixed source-only swap
is nearly unchanged (+0.02%), while independently refitting that combination
produces +8.67% error. The refitted joint change is +5.53%, less than the sum of the
two isolated changes. Its interaction is −10.14% of the common baseline loss
(−0.00001982188608334293 in absolute loss units); the fixed-square interaction
is −1.46% of baseline. This is a loss interaction, not a measured mechanical
coupling or a demonstration of unique physical parameters.

Pizzicato remains secondary. Source-only refits reduce Iowa pizzicato error by
1.36%, 2.36% and 2.33% for violin, viola and cello respectively. Body-only cello
reduces it by 3.21%. These small sets (6, 9, 18 recordings) and their different
pluck law do not establish general pizzicato fidelity.

The next discriminating experiment would hold the body fixed and isolate the
stopped-length source law from its different contact priors/bounds. A flexible
pitch-dependent contact law is a hypothesis worth testing; these results do not
establish that real players maintain either a fixed absolute bow distance or a
fixed relative distance. No candidate has been promoted from this experiment.

Full absolute simple effects and interactions are in `analysis.json`; the compact
`comparison-summary.json` is a derived report bound to that analysis hash, with an
explicit shared denominator. Detailed attack/decay/timbre reports remain under
`diagnostics/`. The `summary` subcommand audits evidence before printing contrasts.

## Georgia auditions

All five renders (original plus four cells) completed with the same 1,101 notes,
resolved GOAT expression and mixer gains. The original and both endpoint WAVs
reproduce their previous hashes exactly. All candidates are unclipped, have full
zero-ended tails and last 237.117875 seconds. No normalization was applied; peak
levels are 0.363 (00), 0.359 (01), 0.314 (10), 0.313 (11). These are equal-mixer,
not loudness-matched comparisons.

- [Old source / old body (00)](../../build/georgia-bowed-ablation-v1/fit00.wav)
- [Old source / physical body (01)](../../build/georgia-bowed-ablation-v1/fit01.wav)
- [New source / old body (10)](../../build/georgia-bowed-ablation-v1/fit10.wav)
- [New source / physical body (11)](../../build/georgia-bowed-ablation-v1/fit11.wav)

The two legacy-source cello fits reach the lower damping bound (zero); no other
active parameter reaches its declared endpoint. This and the finite search budget
remain limitations; neither interior parameters nor exact replay establishes
convergence or physically identified coefficients.

The subsequent [matched contact-law experiment](bowed-contact-laws.md) separates
position and footprint scaling under common starting values/bounds and a fixed
body. Its [metadata audit](bowed-corpus-metadata.md) inventories all accessible
published fields and already-opened file annotations, with modeling gaps explicit.
