# Retained equipment representations: V1 prototype

Implemented 2026-11-30 as an additive, bounded SVG renderer. This is the first
implementation increment for `visual_intentional_representation`,
`visual_schematic_vocabulary` and `visual_same_equipment_many_views`; it is not
complete RPF conformance or a replacement for existing movie boards.

## What works

- Seven independent representation families have typed requests and measured
  minimum/natural footprints. Ordered alternatives are explicit; an unsupported,
  data-incomplete or oversized representation records its reason before trying
  another permitted family. Otherwise rendering fails. Text/glyphs are not scaled
  below their declared size.
- The original53-symbol vocabulary ships as package data. Bowed/plucked families
  and named aliases share glyph definitions. Schematics and physical faces use
  the same symbols. Unknown components use a recorded generic functional block,
  not a guessed instrument or claimed implemented DSP.
- Minimal equipment shows actual boundary ports. Numeric displays show a selected
  resolved numeric setting using seven-segment geometry. A meter reduces a bounded
  window of actual retained samples to linear RMS/absolute peak and a fixed
  -60...0dBFS bar with overrange identification. Rendering other windows animates
  the meter without executing audio.
- Component plots currently support actual microphone signed polar models. They
  are explicitly model-derived, not measured response. Designed faces show actual
  resolved settings, numeric control positions and boundary ports as read-only
  depictions. Other specialized faces/plots remain future capability work.
- Expanded graphs show the actual hierarchy and scoped connections, including
  separately identified inner/outer composite-boundary occurrences. A composite
  input's inner face supplies its children; its outer face receives input. Both
  refer to the same semantic port. No audio node is duplicated.
- External wires require explicit visual occurrence mappings and must match an
  actual executed studio route. Repeated visual copies are never implicitly
  cross-connected. Orthogonal lanes avoid card interiors; real fan-in/out receives
  junction dots and unrelated crossings receive gaps. Electrical/acoustic/Music
  styles derive from actual routes. Bus/control/recorded-value vocabulary exists,
  but no new executable signal domains are introduced by this renderer.
- SVG metadata records selected/rejected representations, occurrences/anchors,
  component/topology coverage, observations/windows/methods, audio/configuration
  identities, glyph content and configured font identity. Presentation identity is
  separate from audio. Missing or expired observations never become zero meters.

## Boundaries and configuration

Existing `ComponentDefinition`, `SignalRef`, effective studio definitions and
retained result readers remain authoritative. The renderer receives an open result;
it owns no audio execution service. It does not extend the retained source-take
inventory: unavailable unseen internal observations still require the later V2
work, a permitted alternative or failure.

`SourceTakePackage.open_view()` retains its existing exact recorded-runtime
check. V1 does not migrate or newly qualify packages saved under an older runtime.
Keep those artifacts and use their qualified runtime; a mismatched runtime must
not silently rebuild audio to make a view. Cross-runtime verified observation/
graph snapshots require separate V2 design. The proof here records and reopens a
take within one stable qualified runtime.

The implementation lives in
[equipment_representation_model.py](../../src/submediant/equipment_representation_model.py),
[equipment_representation.py](../../src/submediant/equipment_representation.py) and
[schematic_symbols.py](../../src/submediant/schematic_symbols.py). Import these
provisional modules explicitly; no new root API exports or saved presentation
schema are frozen here. `EquipmentViewConfig` supplies typed renderer, catalogue,
typography and typography-option hooks. Resolution, bounds and observation windows
are render values; they are not added to the audio performance.

The first layout is an intentionally simple vertical diagram with external routing
lanes. Its measured instance/edge/canvas bounds reject overflow rather than hide
nodes. It does not yet implement general paging, eight production modes, 480p/1080p
purpose composition, spherical projection or movie encoding. A view explicitly
covers the equipment graph; score bindings and unrequested internal traces are
outside that scope. Selected graphs account for every descendant and scoped edge.

SVG labels use exact Pillow metrics for the configured installed font. The proof
qualifies Menlo on macOS and records a font digest; fonts are not embedded. A viewer
without that font can substitute different metrics, so portable typography is
**not qualified**. Supply the intended font through `ViewTypographyOptions` and
qualify that rendering environment. Catalogue/model imports do not require Pillow;
requesting SVG rendering uses the existing optional visual dependency. The original
functional glyph geometry remains vector artwork.

## Reproduce and inspect

Run from the repository root using the qualified local environment:

```sh
PYTHONPATH=src .venv/bin/python scripts/check_equipment_views.py
```

The proof authors the existing padded-booth performance once, closes that execution,
reopens the retained take and renders a routed rig, applicable family examples and
repeated views of the same amplifier. Synthesis, block DSP, recapture and mastering
entry points are trapped throughout the view pass. Artifact hashes must remain
unchanged. The temporary take is cleaned afterward; reference WAV, SVG metadata and
`proof.json` remain under ignored `build/equipment-views-v1/`. This checks reuse of
existing retained data, not the future full V2 observation inventory. On another
platform supply `--font-path` and inspect that font's native-size output.

Focused tests: `test_equipment_representation.py` and `test_schematic_symbols.py`.
They exercise the family/error matrix, configured overrides, actual topology,
inner boundaries, explicit repeated-instance routing, card clearance, resource
bounds, missing/closed observations and unchanged audio identities. The full regression suite passed1001tests (4skipped), including existing
technical and audio fixtures. See the
[implementation review](equipment-representations-v1-review.md) for findings,
resolutions and qualification limits.


## Subsequent API revision

The [component exposure contract](component-exposure.md) replaces the provisional
ordered-family fallback API with one mandatory family per view instance and explicit
graph child layouts. It completes common layouts across the component inventory,
adds measured waveform/spectrum plots, and emits version-2 view manifests. Historical
V1 example descriptions above document the original slice, not the current request
constructor. Audio definitions and legacy board exports keep their existing scope.
