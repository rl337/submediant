# Explicit component exposure for each view

Status: implemented bounded SVG contract, 2026-11-30. This extends
[RPF-07](../requirements/rendering-profiles.md) and the
[V1 equipment representations](equipment-representations-v1.md).

A view chooses each component's representation. A signal-path plate can use
schematic symbols, while the same component has a designed equipment face in a
performance view and expanded internals in a diagnostic view. These choices do
not modify the component's audio definition, source identity or retained audio.

## Contract

Every component, including hidden descendants and atomic leaves, has an exhaustive
seven-family representation contract: schematic, minimal equipment, numeric,
meter, component plot, equipment face and internal graph. Each entry declares its
applicability and required observations/settings, plus minimum readable dimensions.
No implementation may omit a family silently. No false topology, measurements or
physical models are invented merely to populate a detail level.

Each new equipment view request requires one explicit representation family and
available bounds. Omitted detail, the former tuple of automatic alternatives,
insufficient space, incompatible content and missing required retained observations
fail explicitly. An author changes the view plan to choose another representation;
the renderer does not downgrade or shrink the component.

Expanded graph requests also require an explicit boundary/descendant layout
policy. Per-path overrides permit selected children to receive more exposure.
This replaces the old hardcoded minimal-equipment treatment of every child.
Overrides select a child's outer representation; its separate inner boundary
uses the explicit boundary policy. An atomic GRAPH uses its fixed graph-boundary
layout and has no expanded occurrences to receive that policy; overrides are rejected.
Graph edges remain the actual component connections; their layout must distinguish
parent boundary occurrences from child occurrences at every nested scope.

Semantic absences are explicit: a leaf graph shows its atomic boundary and states
that no internal components are declared; a numeric view without numeric settings
identifies that absence; a face without controls shows its actual interface. A
non-audio component does not acquire a fabricated audio meter. Missing retained
samples are unavailable data, not intrinsic inapplicability. Signal plots show
actual retained samples, while a microphone polar plot identifies its declared
response model. One must not be labeled as the other.

The existing legacy board constructors remain a compatibility surface. The new
presentation API owns mandatory exposure and complete representation declarations;
putting a per-view choice into ComponentDefinition would make one instrument have
conflicting audio definitions across views and contaminate saved source identities.

## Acceptance stories

### visual_component_exposure

Persona: [Wiggle Mouse](../personas.md#wiggle-mouse--producer-and-original-creator) — production author. When I introduce a band, I need listeners to recognize each player before I show them how one instrument works. I can choose how much of each instrument or processor
is exposed in each view, without changing its sound or losing readability.

Acceptance: one required family per requested component; seven explicit contract
entries for every root/descendant; actual settings and signal bindings; failure on
missing detail, too-small regions or missing evidence. A generic common renderer
is allowed only when its representation truthfully describes the component.

### visual_graph_exposure

Persona: [Wiggle Mouse](../personas.md#wiggle-mouse--producer-and-original-creator) — instrument author. When I explain one part of a complex instrument, showing every internal wire at once can hide the connection I want the reader to follow. I can expose a graph's connections while independently
choosing how its internal equipment is represented, so a complex diagram remains
readable and selected components receive emphasis.

Acceptance: explicit boundary and descendant choices, validated per-path overrides,
no hidden fallback, exact nested routing and unchanged audio identities.

## Implementation and validation

Touchpoints: `equipment_representation_model.py`, `equipment_representation.py`,
new presentation-contract services and the retained equipment adapter. All V1
scripts/tests migrate to the mandatory-family API. Data-driven coverage includes
real instrument families, microphones, room, mixer, amplifier, cabinet, mastering
components, nested scopes and atomic signal-processing nodes. Unsupported semantic
cases must be identified before painting, and observed data must retain its clock,
window and provenance. Fresh-process replay continues to forbid all audio execution.

This API work does not yet encode five-second static plates into a video. The
subsequent presentation scheduler owns plate duration and any explicit delivery
intro/outro timing, independently of the audio performance.


## API examples and migration

```python
from submediant.equipment_representation_model import (
    EquipmentViewRequest, RepresentationFamily as F, ViewSize, GraphLayout,
    ComponentDetail, ComponentPlot,
)
from submediant.component_model import SignalRef

symbol = EquipmentViewRequest('amp', ('amp',), F.SCHEMATIC, ViewSize(600, 400))
plot = EquipmentViewRequest('amp-wave', ('amp',), F.PLOT, ViewSize(800, 700),
    signal=SignalRef(('amp',), 'out'), plot=ComponentPlot.WAVEFORM)
graph = EquipmentViewRequest('mic-internals', ('booth-mic',), F.GRAPH,
    ViewSize(1200, 3000), graph_layout=GraphLayout(F.SCHEMATIC, F.MINIMAL,
        (ComponentDetail(('booth-mic', 'capsule'), F.FACE),)))
```

The provisional request API intentionally rejects the old `families=(...)` tuple
and requires `family`. This is not a serialized production-schema migration.
Manifests use `submediant.equipment-view` version 2 and identify every visible
occurrence's resolved family, each component's seven layout contracts and each
abstracted descendant's visible ancestor. The implementation owns a typed
`ComponentRepresentationLayouts` service, replaceable through `EquipmentViewConfig`.
Generic faces use actual controls and I/O; component-specific custom artwork is
an optional refinement, not required to represent each component honestly.

Measured waveform plots preserve interval extrema per display column. Spectrum
plots use periodic Hann one-sided mean-square power per bin with DC/Nyquist handling
and display each column's maximum bin power. They are not transfer functions or
substitutes for the qualified V2 numerical reports. Axis units, source port, native
clock/window and plot meaning are recorded. Polar plots use the actual recorded
microphone pattern and remain explicitly modeled responses.

Review scope, findings and qualification are recorded in
[the exposure review](component-exposure-review.md).


## Explicit port scope for recording overviews

Static boundary requests may set `ports=('out',)` (or another nonempty declared
subset) on schematic, minimal or face representations. Omit `ports` to show all.
This is an explicit interface abstraction, not an altered component. Declaration
order is retained, unknown/duplicate names fail and a routed hidden endpoint fails.
Manifests record selected scope and semantic omitted ports. The audio graph and
retained diagnostic signals remain complete. `check_static_plates.py
--connected-ports-only` derives the scope from displayed routes plus actual terminal
mix outputs. [The Cedar study](../../examples/performance/cedar-jazz/README.md)
uses this to fit its recording chain without hiding its measured string signals.
