# Panel arrangements

A component can position its controls and direct child panels using immutable
layout-only containers from `submediant.panel_arrangement`:

```python
from submediant.panel_arrangement import (
    RowContainer, ColumnContainer, DisplayItem, ChildPanelItem, ChildPanels,
)

arrangement = RowContainer((
    DisplayItem('gain'),
    ColumnContainer((
        ChildPanels(RowContainer((
            ChildPanelItem('upper'),
            ChildPanelItem('lower'),
        ))),
        RowContainer((DisplayItem('volume'), DisplayItem('tone'))),
    )),
))
```

Set `ComponentDefinition.arrangement` to this value. It places gain above the
child region and volume/tone to its right. **Rows stack vertically; columns sit
side by side.** Nest containers to put controls on any side. All displays and
direct children must appear once. Put all child-panel references inside one
`ChildPanels` wrapper; that wrapper owns the rounded enclosure and white
separators. Layout-only containers have no title, separate frame, skin or jack.
Actual child components retain their titles, controls, skin inheritance and real
connection arrows. The shared measured plan supplies boundaries and separators;
adjacency never creates a signal link.

The guitar's exposed per-string LED readouts form a `RowContainer`, with its
neck controls stacked immediately to their right, bridge controls in the next
column, and its output display beneath both control columns. Natural widget
sizes and 8-pixel gaps keep this interface tight. Xylophone bar readouts form a `ColumnContainer` in ascending
pitch order, with controls above. Their vertical LED orientation is measured and
painted by the selected skin; it is a signal display, not a playable key graphic
or a claim about physical bar lengths. The native instrument graphs, observations
and audio algorithms stay unchanged.

All guitar/bass models inherit the same interface when `stringLeds` is enabled:
four or six strips, a neck volume/tone column, an additional bridge column only
for two-pickup instruments, and the output below. Existing full-detail/visibility
declarations and family skins remain authoritative.

Bowed instruments use ordered per-string strips, level/color in the first
control column and body gain/bite in the second. Output, pitched excitation,
bow-contact noise and body response remain distinct diagnostics in a compact
2×2 block underneath. The string strips observe existing string-bank outputs
before the shared body response, using the skin's fixed dBFS scale without
per-string normalization. Full child panels remain in their enclosure; the
accepted trio retains its explicit exposed-interface view. Parent-selected power
and parameter projections run first: excluded meters are not reintroduced, and
renamed/surfaced aliases remain visible. No audio ports or signals are added.

`with_readout_bank` builds these declarations from the effective interface.
Its control groups are placement preferences over surviving IDs, and
`output_columns` optionally wraps the diagnostics into explicit nested
containers. This does not enable automatic wrapping in the layout engine.

An arrangement belongs to the component definition because it can reference both
its panel displays and its direct children. It does not appear in `walk()` or
change compact-depth counting. Parameter ownership projection removes authorized
fields from the arrangement and places newly exposed aliases above retained
content. Explicit hidden-child projection removes their leaves during planning.
A retained arrangement blocks ancestor flowing-text collapse; tiny child values
still use the selected skin's tiny measurements. Existing declarations without an
arrangement keep their original grid/flow behavior.

Container depth is limited to 16 nodes along a path, with at most 256 items per
container and 512 total nodes. Natural measured sizes are preserved, with 8-pixel
control gaps, 32-pixel child routing gaps and 12-pixel child enclosure insets.
Both layout engines reject canvas overflow before DSP; they do not wrap a declared
row or column. Geometry and orientation are excluded from audio identity. The compiled layout
and explicit display orientations identify the video separately (`diagram-v3`).
Derived hidden-detail summaries appear once below arranged content, outside the
child enclosure, using selected-skin text metrics; they add no authored display IDs.

Run the focused regression suite with:

```sh
python -m unittest discover -s tests -p test_panel_arrangement.py -v
```

The full CI-equivalent check remains `python -m unittest discover -s tests -v`
with the `video,research` extras and FFmpeg installed. Generated proof frames,
WAVs and movies belong under ignored `build/`.
