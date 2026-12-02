# Schematic vocabulary research and original design assets

Date: 2026-11-29. Status: researched proposal and original vector examples. This is
not an exhaustive industry standard, a compliance claim or implemented DSP support.

## Primary references and adoption decisions

**USITT/TSDCA, April2022, Sound Documentation Recommended Practice**, especially
printed pp10–15,19–21,27–30 and39–42: use separate system diagrams and physical
plans, identify device instances/I/O, provide a legend, and make crossings/splits
unambiguous. Its framework also covers routing and equipment details; it is not a
universal catalogue of all Submediant instrument/DSP glyphs. Our line styles and
instrument icons below are explicitly our adaptations, not certified symbols.
[Official TSDCA PDF](https://tsdca.org/app/uploads/USITT-TSDCA-Sound-Documentation-Recommendations_April_2022_APPROVED.pdf),
[TSDCA release notice](https://tsdca.org/announcing-the-release-of-usitt-tsdca-sound-documentation-recommended-practice/).
The USITT-hosted PDF link returned404 during this check; the partner-hosted copy
was readable and its relevant pages were visually inspected.

**Shure FP410 block diagram**, manual printed p8: a useful example of named inputs,
processing blocks, control paths, outputs and metering inside one device. Adopt
explicit functional boundaries and typed I/O labeling, not its branded artwork.
[Manufacturer manual](https://pubs.shure.com/view/guide/FP410/en-US.pdf).

**Yamaha EM2820**, Block & Level Diagram, printed p14: use its separation of channel
paths, named stereo/send buses and output stages as a reference for readable
hierarchical routing; preserve bus/channel identity when abstracting. It does not
specify our signal domains or instrument drawings.
[Manufacturer diagram](https://data.yamaha.com/files/download/other_assets/2/333922/EM2820_en.pdf).

**Electrical/DSP context:** IEC60617 is the electrical diagram-symbol reference,
not a free general-purpose instrument icon pack. Consult the appropriate published
symbols and use permissions before importing standard artwork; these draft assets
are original geometric drawings. Conventional gain triangles, round sums,
multiplication and named delay/filter blocks are useful functional precedents.
[IEC catalogue](https://webstore.iec.ch/en/publication/2723),
[MathWorks gain](https://www.mathworks.com/help/simulink/slref/gain.html),
[MathWorks sum](https://www.mathworks.com/help/simulink/slref/sum.html).
No third-party symbol files or manufacturer drawings are copied into the repo.

## Draft geometry and anchors

The [catalogue](visuals/studio-visualization/symbol-catalog.json) records53 draft
symbols, family/parent relationships and text aliases. The
[atlas](visuals/studio-visualization/symbol-atlas.svg) uses reusable SVG symbol/use
definitions. The bowed/plucked families share a string-body base; named violin,
viola/cello and guitar variants reuse the family glyph with text identification.
An icon existing here does not establish a corresponding synthesized instrument.

Start with an8-unit design grid,64×64 glyph viewBox and1.8-unit monochrome stroke.
A112×112 labelled footprint and16-pixel primary caption are draft minimum candidates
at native display size; longer labels/units/port inventories increase measured size.
Mathematical marks inside a glyph are graphic notation, not numerical readout text.
Use unique short IDs with a full-name legend rather than truncating identities.
These dimensions need actual-size raster/print/viewport qualification before becoming
runtime defaults. Preserve contrast and a minimum visible stroke after projection.

Named slots are left(0,32), right(64,32), top(32,0), bottom(32,64), with room to expand
for additional ports. An equipment representation binds actual typed port IDs to
these slots; a glyph does not manufacture inputs/outputs or dictate a one-in/one-out
contract. Left/right are ordinary input/output preferences; control positions may
use top/bottom when declared. Rotations/mirroring remap anchors and label bounds.
Port labels retain domain/schema/channel information. Equipment/path identity is
independent of symbol/representation instance identity.

Unknown equipment can use a labelled functional device block only when policy
permits and records the abstraction. It is not an invented pictogram or a claim
that its internals are visible. Physical plan objects use actual authored dimensions
and positions; schematic footprints are logical drawing dimensions.

## Connection conventions

See the [vector connection sheet](visuals/studio-visualization/connection-conventions.svg).
Proposed monochrome conventions are:

- Electrical sampled signals: thin solid directed line; explicit WF/AUDIO badges.
- Multichannel bus: heavier directed line plus count/slash and ordered channel labels.
- Acoustic propagation: dotted directed relationship, with distance/incidence/path
  labels when the selected mode provides them; no electrical cable coil/length.
- Musical events: long-dashed line with schema/timebase identifier.
- Control: dash-dot line with payload schema. Boolean gate/trigger and continuous
  gain/parameter automation are distinct payloads; line style is not a type cast.
- Recorded Performance reference: paired line with PERF/bus/provenance label,
  explicitly a recorded-value reference rather than a physical signal cable.

Use a filled dot only at an actual declared connection/split. A crossing has a gap
or bridge and no dot. Musical merging, Boolean combination and audio summation
remain explicit operators; graphical intersections never create them. Cross-view
references identify the same endpoint instead of adding fictitious long cables.
Color may supplement a physical face but is never necessary to decode the schematic.

## Seven representation examples

The [compressor sheet](visuals/studio-visualization/representation-families.svg)
shows schematic, minimal equipment, seven-segment numeric, meter, operation curve,
designed face and expanded graph choices. Example minimum candidates range from
112×112 for a labelled symbol through384×256 for its example face; the expanded
example is content-measured. These are not universal sizes for every processor.
The face reuses the schematic compressor glyph, and the internal control path is
separate from its sampled audio path. All numbers/curves/bars are illustrative
static design data, not retained production observations.

The [480p composition](visuals/studio-visualization/flat-experiment-480.svg) demonstrates
one purpose at an independently chosen resolution. It is an authored concept with
explicitly provisional combo-speaker/preamp boundaries, not an actual executed rig.
The [360° planning strip](visuals/studio-visualization/maximal-360-plan.svg) reserves
expanded instrument areas and room/capture/engineering/editorial regions. It is not
a spherical frame or evidence of angular readability/head-tracked playback.

## Validation before adoption

Check every required family, stable unique ID, shared family aliases, vector bounds,
named anchors, label/unit overflow, monochrome decoding, junction/crossing distinction
and reference integrity. Rasterize draft sheets at their stated sizes and inspect
them; qualify future dynamic examples against actual observations. Prototype at
least one instrument, microphone, mixer and processor across applicable families;
verify an identical equipment/observation identity through every representation.
A polar family glyph is not a calibrated microphone response plot. A designed face
may use a real signed polar response only when tied to its actual microphone model.
