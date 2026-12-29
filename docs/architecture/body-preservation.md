# ARCH01 preservation record

**Question.** Can two pairs of implementations share their common behavior
without changing the resolved models, state, floating-point output or recorded
audio? Require exact agreement at each partition on the same machine. A
different backend ID, parameter, memory value or sample rejects the change.

The [review](physics-instrument-hierarchy.md#arch01-body-ownership) started at
`0fee026`. Commit `2ce3229` added only the comparison driver. Commit
`fc95c92` made the extractions and added [contract tests](../../tests/test_body_contracts.py).
The one-off driver remains available at the baseline revision.

## Paired measurements

Use fresh instances for each of 65536, 509 and 1021 frames. A seeded
4,800-frame drive exercises the passive cello, signed correction, hollow
proxy, active compiled geometry and bypassed feed with a changed multiplier.
For each partition compare definition and factory identity, filter arrays,
per-block output and its rounded int16 projection, memory after every block
and closed state. For bars compare the studio and factory identities,
ordered events, prepared kernels, state cleanup, render ID and spooled WAV.

All 15 bowed and six bar records matched byte for byte. Both JSON files had
SHA-256 `4a0d9165e87588426d539006463d77fa21e0771f3f81bf322274e06b2960d9e9`
on Linux x86-64 with Python 3.13.18, NumPy 2.5.5 and SciPy 1.18.1.
Compare the two runs locally. This digest is specific to the measurement host.

As a separate routing check, render the same bar fixtures for song duration
plus the instrument tail. Compare every output of `process` to concatenated
`audio_blocks` at 509 and 1021 frames. All 20 xylophone and 25 marimba
outputs matched exactly within and across revisions. Eight additional studio
checks retained frame counts and WAV digests for cedar, cello, piano, kernel
precision, plate, bass definition, cello definition and kick definition.

## Replay

From a checkout with the project dependencies installed, use a single Python
executable for both worktrees. These commands leave the current branch alone.

```sh
root=$(mktemp -d)
py=$(command -v python)
git worktree add --detach "$root/base" 2ce3229
git worktree add --detach "$root/candidate" fc95c92
for side in base candidate
do
  (cd "$root/$side" && OPENBLAS_NUM_THREADS=1 PYTHONPATH=src:tests \
    "$py" scripts/arch32_parity.py) > "$root/$side.json" || exit 1
done
cmp "$root/base.json" "$root/candidate.json"
git worktree remove "$root/base"
git worktree remove "$root/candidate"
```

The Linux baseline rejected five marimba float64 pins and one ukulele
digest before extraction. The paired marimba test injects a local kernel
provider that renders the same responses without asserting the macOS pins.
This measures local parity only. The production digest checks and fixtures
remain intact and require the macOS ARM validation job. The other family
baselines and test scopes are in the linked ownership traces.

The change supports sharing these two contracts. It supplies no evidence
for retuning, merging other solvers or reopening a failed hypothesis.
