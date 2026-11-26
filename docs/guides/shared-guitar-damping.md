# Test a pooled guitar damping coefficient

Run `python3 scripts/instrument_study.py shared-guitar register build/shared-guitar-v1`,
then the same command with `fit` and `score`. Each stage preserves its outputs and
refuses overwriting. Registration pins source code, historical manifests and exact
clip identities. Keep code unchanged between stages; a changed implementation
requires a new registered experiment.

This compares two magnetic observation hypotheses: independently fitted guitars
(12 tonal parameters) and guitars sharing only damping_slope (11 parameters).
Fundamental T60, excitation position, pickup position/aperture and electrical filter
remain specimen-specific. Two complete authored starts and a bounded coordinate
schedule are frozen before fitting. The fit has no convergence guarantee. Score
means average takes within pitch, pitches within specimen, then specimens equally.

Only the old training corpora are used. Sorted pitch indices 2,5,... become a new
retrospective scoring partition: Shiny 51/69 and Emily 54/72, including both takes.
These clips already informed historical work; they are not pristine holdouts.
Original evaluation and reserved recordings are not opened. The fitting command
reads only the new fitting subset; scoring requires both arms frozen first.

The frozen report retains both starts, bounds, full search traces, actual renders,
selected models and environment. Shared models are replayed as feasible independent
models; an independently optimized higher training loss is an optimization gap.
Scoring uses the existing eleven absolute/relative band objective and detailed
shared timbre diagnostics, without level matching or retuning.

A common slope means common relative decay versus mode index, not absolute
frequency or a measured material property. T60, pickup and excitation can compensate
within the 900 ms observation window. Two recorded specimens cannot establish
population-level transfer. Source licenses remain the historical pinned CC0
claims; Shiny's unspecified archtop is not a verified semi-hollow Cedar specimen.
No dimensions are recovered, native model changes made, or numerical defaults
promoted by this experiment.

## First completed run

`build/shared-guitar-v1` completed 2,310 fitting/replay renders. Independent fitting
selected authored start 0; the shared arm selected start 1. Training mean loss was
0.00882704 independent versus 0.00892057 shared. The nested-model replay matched;
the independent search had no positive gap relative to the shared feasible result.
Neither finite coordinate schedule establishes convergence.

Independent slopes were 0.0032 (Shiny/Cedar reference) and 0.0204 (Emily); the
selected pooled slope was 0.0126. Retrospective scoring loss increased from
0.0217540 to 0.0238131 for Shiny (about 9.5%), and decreased from 0.00980330 to
0.00938976 for Emily (about 4.2%). Both Shiny pitches regressed. Emily pitch 54
regressed slightly while pitch 72 improved. The independent Shiny fit reached the
electrical time-constant lower bound, another reason not to interpret the fitted
values as identified physical properties.

Decision: retain the common damping equation in the structural parent, with
specimen-specific slope overrides. This run does not support installing a pooled
numerical default. Models, both-start traces and costs are in `fit/frozen.json`;
per-recording features and detailed timbre diagnostics are in `scoring/report.json`.
The historical native instruments, reports and unopened groups remain unchanged.

The other start reached independent slopes 0.0126/0.027 with training loss
0.00890472, and shared slope 0.006 with loss 0.00892985. Similar losses with quite
different slopes show sensitivity to initialization and compensating parameters.
All scoring comparisons above are independent fit → shared fit, not comparisons
with native defaults. Per-pitch mean loss was: Shiny 51, 0.0212759 → 0.0235475;
Shiny 69, 0.0222321 → 0.0240787; Emily 54, 0.00982640 → 0.0100103;
Emily 72, 0.00978019 → 0.00876924. This evidence does not prove that no useful
shared coefficient exists; it rejects promotion from this particular experiment.
