# Compile damped modes into recipe graphs

Select `studios/modal.studio.json` to execute impulse-driven modal instruments
through the existing recipe, asset and sequence machinery. Existing studios,
recipes and instrument defaults retain their behavior.

For a musical example with shared Awkward/GOAT phrase tags, try the
[Log Cabin Blues theme and variations](../../examples/performance/log-cabin-blues/README.md).
Its authored voice and expression are separate from the frozen physical fitting
study; the ordinary sequence contains the already resolved numeric performance.

The new engine is `submediant-wiggle-modal-v1`. It accepts existing v3 operations
and adds an `impulse` source and a `modal` filter. This is a Submediant extension;
it is not an upstream Wiggle compatibility claim. The normal capability preflight
rejects these recipes in the default studio before execution.

## Try it

From the worktree root:

```sh
python3 scripts/instrument_study.py vm demo
python3 scripts/instrument_study.py vm benchmark
python3 scripts/instrument_study.py check --pattern test_wiggle_modal.py
python3 scripts/instrument_study.py vm legacy-check
```

The demo writes `build/wiggle-modal/demo.sequence.json`, `demo.wav` and
`demo.report.json`. It plays four overlapping notes using authored mode ratios,
decays and levels. The report includes coefficient-lowering provenance and the
verified WAV digest. It uses no recorded samples or fitted mallet parameters.
The generated sequence is ordinary song data and can also be rendered with:

```sh
python -m submediant audio build/wiggle-modal/demo.sequence.json build/wiggle-modal/replayed.wav --studio studios/modal.studio.json
```

The command driver reuses the checkout's Python environment and imports local
source directly, without shell wrappers or automatic dependency installation.
For programmatic execution, use `Studio(StudioDefinition.modal())` or load the
descriptor; service injection remains the existing `StudioConfig` path.

## Compiler boundary

`modal_synthesis.lower_damped_mode(frequency_hz, t60_seconds, gain)` returns an
immutable `LoweredDampedMode`. Its `mode` is a typed `song_model.ModalMode`;
the remaining fields record requested and achieved pole parameters. A compiler
can build a `ModalNode`, encode it through `encode_node`, normalize the graph
and compute its ordinary canonical recipe hash.

The wire node contains integer pole and numerator coefficients, not a second
set of physical parameters that could disagree with those coefficients:

```json
{
  "id": "bar",
  "op": "modal",
  "inputs": {"in": "strike"},
  "params": {
    "tailMs": 500,
    "modes": [{"a1Q30": 536870912, "a2Q30": 0, "b1Q30": 1073741824}]
  }
}
```

That illustrative first-order decay produces `0, 1001, 500, 250, ...` for a
single input sample of 1001. Physical lowering generally emits second-order
oscillatory modes. Signed gains allow modes to combine before output saturation.
The exact recurrence, bounds and rounding are specified in
[MOD-01 through MOD-06](../requirements/wiggle-modal-extension.md).

Every render starts fresh state. Audio excitation may contain several strikes,
and ordinary sequence placements can overlap independent rendered voices.
This VM remains a finite batch renderer; it does not add the equipment runtime's
streaming event/block API or infer note-off damping. `tailMs` is an explicit
rendering horizon and can cut off a long decay. Authors should choose a sufficient
horizon or explicitly author a downstream envelope when a fade is intended.

## Verification and cost

Tests compare integer execution with independent rational recurrence examples
and analytic damped-sine convolution. Three comfortably stable physical cases
stay within 1.01 PCM units of the analytic response, including output quantization.
Other tests cover negative arithmetic, opposing modes before saturation, input
end behavior, zero tail, maximum frames, nested engine restrictions, resource
budgets, immutable roundtrips, observations, state reset and actual studio songs.

One local measurement rendered a three-mode, 21624-frame strike in about 12 ms.
A two-bank graph with 32 modes per bank and 238800 output frames charged
15999600 of the 16000000 work units and rendered in about 1.55 seconds.
These are measurements on the development machine, not latency or real-time
guarantees. Re-run the benchmark to record the current host's timings.

## Connecting the instrument study

The [fitted-profile bridge](fitted-mallet-bridge.md) now supplies a separately
versioned approximation using existing VM operations. All 114 core synthetic
transfer cases pass its fixed limits; extreme high-register exceptions and
the preserved first-attempt failure are documented there. The distinctions
below remain relevant: this is numerical transfer, not new acoustic validation.

This extension supplies the modal execution target. The studied graph
also has a causal finite contact pulse and separately tapered modal kernels;
this primitive has a recursive exponential response with an explicit horizon.
Simply transferring gains and T60 values would change the fitted model.

The bridge explicitly versions that difference and compares the compiled graph
to the archived offline oracle before any additional acoustic validation.
Keep both empirical-tilt and contact-pulse candidates: the held-out primary mean
loss favored tilt (.422) over contact (.431), while both improved on level-only
(.574). Neither result identifies measured geometry or contact duration.

The experiment's archived `frozen-source/` and evaluation records remain intact.
These VM changes alter live source hashes, so the old freeze deliberately cannot
be evaluated against the modified checkout without restoring its archived source.
No fitting or held-out evaluation was repeated to accommodate this extension.
Dataset terms, unknown geometry, unmatched strike force/capture and authored
velocity behavior remain unresolved inputs to future instrument validation.
