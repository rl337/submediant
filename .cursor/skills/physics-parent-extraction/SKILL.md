---
name: physics-parent-extraction
description: Identify and extract parameterized physics parents from generated Submediant instrument models while preserving their sounds; use when generalizing model families or reviewing reusable synthesis mechanisms.
---

# Extract parameterized physics parents

Compare equations, graph topology, units, normalization, observation stage and
backend before proposing reuse. Similar field names or fitted numbers do not
establish equivalent physical meanings: acoustic contact smoothing, magnetic
pickup aperture and temporal mallet contact are different parameters.

For compatible models, share the implementation contract and retain each leaf's
complete parameter values. Equal numbers alone do not justify shared constants.
Use `physics-hierarchy parameterize OUTPUT CANDIDATE...` through
`scripts/instrument_study.py` to extract supported candidate families. The parent
owns the family contract; explicit leaf values drive its existing compiler. Reject
unsupported families rather than guessing a conversion or duplicating DSP.

Require exact resolved-model equality and deterministic renderer parity before
calling extraction sound-preserving. For the guitar correction, run
`physics-hierarchy verify-parameterization STUDY OUTPUT`: it restores complete
independent fits through the parent, checks PCM equality and rechecks the same
retrospective scoring rows. Restoring only damping into a tied fit can leave its
other compensating parameters altered; compare complete independently fitted
models instead. Report parent-induced error separately from reference mismatch.

Tying leaf values, learning numerical defaults, refitting and promoting an
instrument are separate experiments. Keep historical exposure, licenses and
unknown physical measurements attached. Preserve backend distinctions and
standalone playback without runtime parent lookup. See PMO-13 in
[physical-modeler requirements](../../../docs/requirements/physical-modeler.md).
