# CORE07 — Can equipment selection preserve candidate provenance?

> Historical commands and fixtures use the [pinned replay checkout](../requirements/stories/luthier2-experiments.md#replay-a-historical-experiment).

**Verified for the native ukulele adapter.** A slot name matched all nine request and candidate pairs. The selection guard accepted the three correct pairs and rejected all six substitutions. An identical response alone could not distinguish two requests with different descriptions.

The [measurement](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_lineage_study.py) builds three local typed requests for the same slot. The second derives a pluck fraction of 0.32 from 0.20. The third changes only the description. Round-trip each request, run PhysicalModeler with no calibration, serialize and reload the candidate, convert to native equipment and compare fresh response hashes for the same isolated probe. The first and third response hashes match. The second differs. Slot comparison is an experimental control, not a claim that the studio accepts mismatched candidates.

Before implementing the [guard](https://github.com/rl337/submediant/blob/dec7828bb17822aa3d16089fbd4f3302c4fe4e70/src/submediant/luthier_lineage_trial.py), freeze all request, assembly, runtime, candidate and replay identities. Require rejection of every wrong candidate and request, altered profile, bright body, half level and changed slot. Preserve all valid replay hashes. Equal profiles can substitute at the equipment layer only when the correct candidate and request remain pinned. The candidate digest covers its runtime inventory. This assumes a trusted selection record.

An initial implementation rejected all valid pairs because it compared the ranged level object directly with a scalar. That failed run had SHA-256 `98ca681e532a221d15de8b5cf592f7b7ac351eb9808e18aba17b6fbafa06b70b`. Reading its DSP value fixed the comparison without changing the baseline or acceptance rule. The slot-only injected control still fails. This offline guard leaves studio behavior unchanged. Standalone candidates without native adapters remain outside the result.

Use fresh paths. The command uses LineageConfig, a PhysicalModelerConfig subclass. Explicitly injected configurations take precedence.

```sh
python scripts/instrument_study.py luthier lineage-study --output build/luthier2/CORE07/before.json
python scripts/instrument_study.py luthier lineage-study --baseline build/luthier2/CORE07/before.json --output build/luthier2/CORE07/after.json
```

Baseline SHA-256 `2f69abeda8d4adc6c8394ef60a4be8db921e92225a85c902a4bc39dd0fbc93bd`. Paired SHA-256 `ccfe95df33e33015f6c4c1b0d553d91ed72401799dfeb49b32b014bda0a74b60`.
