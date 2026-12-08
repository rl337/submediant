# Opt-in modal recipe execution

## Motivation and ownership

Physical instrument compilers need a damped-modal execution target in the
existing recipe VM. The recipe loader owns version and coefficient validation;
typed nodes own immutable definitions; the planner owns resource bounds; the
renderer owns exact integer execution. A studio owns the available capabilities.
The compiler owns physical parameter lowering and its provenance.

## Requirements

### MOD-01: Explicit extension boundary

The `submediant-wiggle-modal-v1` engine MUST explicitly enable `impulse` and
`modal`. Wiggle v1–v3 MUST reject both operations. A legacy parent MUST reject
a reusable filter using this extension. The extension MAY use legacy v1–v3
filters. Engine compatibility MUST use declared capabilities rather than assume
all extensions form a linear version order. Default studio capabilities MUST
remain legacy-only; enabling this extension requires an explicit studio choice.
This engine MUST NOT be presented as upstream Wiggle v4 interoperability.

### MOD-02: Integer wire contract

`impulse` MUST have no inputs and accept integer `durationMs` (1–10000,
default 1) and `amplitudeMilli` (0–1000, default 1000). Its first sample MUST be
`trunc(32767*amplitudeMilli/1000)` and remaining samples MUST be zero.

`modal` MUST accept exactly the `in` input, one to 32 ordered modes, and integer
`tailMs` (0–2000, default 1000). Each mode MUST contain exactly integer
`a1Q30`, `a2Q30`, and `b1Q30`, with `Q=2^30`. The coefficient bounds MUST be
`-2Q <= a1Q30 <= 2Q`, `0 <= a2Q30 < Q`, `-2Q <= b1Q30 <= 2Q`, and
`abs(a1Q30) < Q+a2Q30`. Booleans, nonintegers, missing coefficients and unknown
fields MUST be rejected. Typed definitions MUST preserve canonical wire identity
and defensively freeze the mode collection.

### MOD-03: Recurrence and quantization

Each invocation MUST start every mode with zero state and previous input.
For PCM input `x`, state in PCM-times-Q units MUST update as:

```text
s[n] = trunc0((a1Q30*s[n-1] - a2Q30*s[n-2] + b1Q30*Q*x[n-1]) / Q)
y[n] = saturate16(trunc0(sum_over_modes(s[n]) / Q))
```

`trunc0` MUST truncate toward zero after the combined numerator. Intermediate
state and summation MUST NOT overflow or saturate. Input beyond its valid
length MUST be zero. Final node output MUST use existing signed 16-bit limits
and int32 storage. Recipe execution and observations MUST remain deterministic
for identical pinned integers and inputs, independent of prior invocations.

### MOD-04: Horizon and cost

Output length MUST be exactly input frames plus `24*tailMs`, within the existing
240000-frame node limit. At zero tail the delayed response to the final input
sample lies outside the output. The horizon MUST NOT be described as evidence
that the physical response has decayed; stable quantized recurrences can retain
small limit cycles. Implicit fading or normalization MUST NOT alter the response.

The shared expanded planning budget MUST charge one output-buffer frame plus
one recurrence update per mode per output frame, including nested filters.
The existing graph, expanded-node and 16000000-work-unit bounds MUST remain
enforced before DSP executes.

### MOD-05: Physical authoring is separate

A physical lowering helper MUST validate finite positive frequency below
Nyquist, finite positive T60, and supported signed gain. For the ideal response
`gain*r^n*sin(omega*n)`, it MUST lower `2*r*cos(omega)`, `r^2`, and
`gain*r*sin(omega)` into the three coefficients, rounded to nearest with ties
to even. It MUST reject unstable or nonoscillatory quantized poles and return
requested and achieved frequency/decay as authoring provenance. Runtime recipes
MUST execute pinned integers; authoring via platform transcendental functions
MUST NOT be claimed to generate identical coefficients on every platform.

### MOD-06: Compatibility and scientific scope

Existing recipe operations, sequence gain/placement rules, trace behavior and
approved WAV identities MUST remain unchanged. Adding modal capability MUST NOT
change current instruments or reinterpret their recipes. Analytic response and
deterministic execution tests MUST remain distinct from validation against
recorded instruments. A damped-modal recurrence alone MUST NOT be described as
reproducing a fitted model that includes different contact or taper algorithms.

## Acceptance anchors

- `tests/test_wiggle_modal.py`: independent exact recurrence and analytic
  convolution, strict codec validation, state reset, complete declared horizon,
  expanded budgets, nesting, tracing, overlapping placements and studio opt-in.
- `tests/test_typed_recipe_execution.py` and the existing suite: legacy behavior.
- `python3 scripts/instrument_study.py vm demo`: authored sequence and repeatable
  WAV through the ordinary studio renderer.
- `python3 scripts/instrument_study.py vm benchmark`: representative and
  near-budget processing measurements, without a real-time guarantee.
- `python3 scripts/instrument_study.py vm legacy-check`: both original legacy-wire fixtures and their exact WAV/frame pins.
  A temporary album made from those fixtures also verifies track pins, gaps, and side lengths.

Procedure: [Wiggle conformance](../../.cursor/skills/wiggle-conformance/SKILL.md).
Usage and remaining instrument work:
[modal recipe extension](../architecture/wiggle-modal-extension.md).
