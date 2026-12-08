# Unchartable adoption

The `charts`, `research`, `video` and `skins` extras pin published
`unchartable[pillow]==0.4.0` on Python 3.11+. Audio-only installation continues
to support Python 3.10. Temporary Git pins have been removed.

## External skin packs

Report and equipment Config providers select bundled or external packs through
`get_skin_pack()`. Equipment passes the selected pack into `LayoutContext`.
Authored SVG is consumed in SVG/Pillow output, and invalid pack providers fail
during service construction. Existing explicit pack registration and resolution
remain covered by negative tests.

```python
from pathlib import Path
from unchartable import load_skin_pack
from submediant.report_charts import ReportChartConfig
from submediant.equipment_representation import EquipmentViewConfig

class StudioCharts(ReportChartConfig):
    def get_skin_pack(self):
        return load_skin_pack(Path("assets/studio.skinpack"))

class StudioViews(EquipmentViewConfig):
    def get_chart_config_class(self):
        return StudioCharts
```

Use `PNGReportChartConfig` for PNG reports. Equipment fragments retain their SVG
composition boundary. Directories and ZIP archives are supported.
`SkinRegistry` accepts ordered local paths/file URLs and HTTP(S) catalogues;
`builtin:ID` bypasses external overrides. Selection belongs in a Config provider.
See [release qualification](../skin-release-qualification.md).

## Equipment resource packs and shared drawing

Submediant ships nine complete `desktop-instruments-v1` packs: `atomcore`,
`led-city`, `guitar`, `amp`, `mixer`, `drum-machine`, `bass`, `navy`, and
`diagnostic`. Their SVG symbols, states, palettes and panel PNGs are included in
the wheel. Panel images are canonical authored resources; the authoring script
copies them while rebuilding the declarative symbols and manifests. Runtime
rendering no longer calls the retired equipment material painters.

```sh
python -m pip install 'submediant[skins]'
submediant-skins
submediant-skins --export build/standalone-skins
```

The exported library includes Unchartable's matching JavaScript runtime, fonts,
bundled packs and the nine equipment packs in one HTTP-discoverable catalogue.
It requires a new destination. `equipment_skin_registry(search_urls)` resolves
explicit host sources first, then Submediant packs, then upstream bundled packs.
`builtin:ID` selects an upstream pack explicitly. Invalid sources fail; there is
no silent replacement of malformed artwork. Unknown typed appearance IDs use
their declared geometry family only when no resource pack with that ID exists.

For chart use, subclass `EquipmentPackChartConfig` and override `get_skin_id()`
and optionally `get_skin_search_urls()`. For animated equipment, subclass
`EquipmentPackArtwork.create_registry()` and select that class with
`EquipmentSkinConfig.get_equipment_pack_artwork_class()`. For example:

```python
from submediant.equipment_pack_artwork import EquipmentPackArtwork
from submediant.equipment_studio import EquipmentStudioConfig
from submediant.skin_packs import equipment_skin_registry

class StudioArtwork(EquipmentPackArtwork):
    def create_registry(self):
        return equipment_skin_registry(("https://assets.example.org/skins/",))

class StudioConfig(EquipmentStudioConfig):
    def get_equipment_pack_artwork_class(self):
        return StudioArtwork
```

Equipment skins now retain layout policy and call one injected, lazy drawing
adapter. `PackImage`, `SkinSymbol`, `NumericWidget`, `CompactWaveform`,
`CompactSpectrum` and `SevenSegmentDisplay` replace local panel textures,
knob/slider geometry, VU needles, mono/stereo meter cells, waveform/history
painting and digit segments. Numeric parameter text stays exact; display-unit values, declared ranges and
steps pass directly to Unchartable without DSP unit scaling. Observations retain their fixed -60..0 dBFS
scale and explicit display clamping. Segmented strips now light complete cells
using Unchartable's fraction rule. Scientific notation uses shared text shaping
because 0.4.0's segment alphabet has no E; it is never shortened or clamped.

The shared contract is agreed in [Unchartable #17](https://github.com/rl337/unchartable/issues/17).
Submediant owns DSP, measurements, parameter authority, clocks, topology,
visibility, signal aggregation and retained-artifact provenance. Its physical
cable paths/plugs, compartment boundaries, text-flow layout, room floors and
jewel-case composition remain application artwork. The older Wiggle excerpt,
instrument-rig and full-song pipelines now use the same resource packs and shared
widgets. Their bespoke chassis, knob/fader, gauge, segment-digit, scope and
spectrum painters have been removed. Tiny controls and 9-pixel digit faces render
at a supported native size and scale into the existing layout; captions and
parameter selection stay application-owned. The two arrangement reference scripts
and executable documentation use this same drawing adapter.

Retained controls, numeric views and signed polar response plots also delegate
their geometry to Unchartable. Their renderer identity advances to v6 so new
artwork cannot masquerade as the old retained view. No DSP, clocks, serialized
audio or parameter contracts change. Scientific exponent readouts still use
shared text shaping because the segment alphabet has no E.

## Equipment migration qualification

The final legacy-video migration additionally checks both Atomcore and LED City
at the start, middle and end of excerpts, with and without instrument grouping,
and renders their full-song cabinets. Compact controls and CRTs fit their original
footprints, full-song encoding preserves decoded PCM, and custom one-colour host
palettes expand to the six colours required by the pack contract. Gauge contrast
is authored in the Atomcore/Guitar resources, not a renderer-specific branch.
The follow-up deletes the superseded painters; remaining code adapts measurements,
layout rectangles and application captions to shared components.

Against published Unchartable 0.4.0, the full regression run completed **1,136
tests with five skips**. Final numeric-domain and intensity refinements passed
26 focused pack/device/stereo checks and a repeated nine-appearance board proof.
The additional exact-domain test was added after full-suite collection.

- All nine real equipment boards render and preserve identical PCM SHA256
  `252c49bec63464322d2eae5cbc277a20bff86ff6f5d847b4adbe175c95c77960`.
- Fourteen retained views render with audio execution disabled and all three
  retained artifact hashes unchanged, including the migrated numeric view.
- All nine packs validate, round-trip through archives, load from the built
  wheel and render their packaged material. External source precedence and
  the injected artwork override are covered by tests.
- Browser DOM checks load the exported HTTP catalogue, create all **585**
  symbols across the nine packs, apply disabled states and verify silent
  programmatic numeric updates. This is not real-browser visual certification.
- The nine-skin control gallery and representative equipment board were
  visually inspected. These are new pack-based appearances, not pixel-identical
  copies of every procedural material variation.
- Warnings-as-errors documentation, published links and PCM examples pass.

Evidence remains under `build/pack-migration-*`; run the unittest suite and
`scripts/check_equipment_views.py` to repeat consumer checks. The authoring
command is `python scripts/bake_equipment_skin_packs.py NEW_DIRECTORY`.

## Published-wheel qualification

Verified the PyPI 0.4.0 wheel and source archive against their published SHA256
digests. Wheel SHA256:
`fdde0e9e615365217cb6456cb95e15ed4161b7e09542afcd51ebd2f91b44e827`.

On Darwin ARM64 / Python 3.13.18:

- 54 focused Submediant tests passed, including external pack loading, exact
  values, report/equipment rendering, skin selection and independent stereo levels.
- 66 upstream Python regression tests from the published source archive passed
  against the installed wheel.
- 19 JavaScript DOM tests from the published source archive passed.
- All 14 retained views rendered without audio execution during view rendering;
  all three retained audio artifact hashes remained unchanged.
- A custom archived pack rendered compact stereo strips, signed polar paths and
  a packaged PNG material in SVG and PNG.

The full 1,132-test Submediant suite previously passed against the earlier
a5075cf candidate; it was not repeated for the published-wheel qualification.
This earlier run did not certify real-browser visual acceptance or the nine
equipment migrations; the migration checks below cover the latter. The package-publication/pin gate is satisfied.

Evidence: `build/skin-pypi-040-consumer.log`,
`build/skin-pypi-040-upstream.log`, `build/skin-pypi-040-browser.log`,
`build/skin-pypi-040-proof/` and `build/skin-pypi-040-custom-v2/`.

## Native 0.3.0 integration

The `charts`, `research` and `video` extras historically pinned published 0.3.0;
the current extras now pin published 0.4.0 as described above.
Reports use native Chart/Series/Axis models, Figure/ChartView components and FigureService.
Retained equipment plots now use CompactWaveform and CompactSpectrum rather
than consumer-generated drawing segments. The caller supplies measured extrema,
actual bin edges in milliseconds, FFT-bin positions in Hz and explicit amplitude
or dB domains. Missing bins/observations remain missing. Aggregation, Hann FFT,
RMS/peak calculation and observation clocks stay with Submediant.

SharedSchematicSymbols now builds the local immutable record interface from
Unchartable's public metadata(), ids and content_identity. All four normalized
anchors map to the existing 64-unit viewport slots. Default equipment rendering
no longer reads the local symbol JSON/SVG. The local catalogue remains available
for callers of the standalone audio-independent SchematicSymbols API. Routing's
arrow marker and local record adaptation remain Submediant responsibilities.

Compact component arrangement uses the FigureService's configured skin, layout
and graph services, plus the existing renderer override. `get_chart_figures()`
is the injectable service hook; `get_chart_config_class()` continues to select
fonts, skin and output. Continuous horizontal meters intentionally retain their
existing continuous scale using native scene primitives; substituting the new
segmented vertical CompactMeter would change their display semantics.

No production file imports or calls `SubmediantDiagramService`, `studio_graph`,
`component_graph` or `submediant_skin` from Unchartable. Recursive exposure,
selected ports, omission/coverage manifests and audio provenance remain in this
application. The graph adapter was evaluated in disposable probes only, so it
requires no replacement production path. Unchartable 0.3.0 still imports and
registers its compatibility service internally; removing that registration is
part of upstream retirement, not a downstream dependency on the shim.

Renderer and symbol implementation identities were advanced for the new artwork.
Existing frozen audio and completed export identities are not rewritten. The
historical assessments below describe earlier integrations and are superseded
by this section. Native scientific heatmaps, dense category labels and graph
plans are available for later migrations of additional studies; this migration
does not claim all legacy Matplotlib scripts or animated boards were replaced.

## 0.2.0 upgrade (historical)

The `charts`, `research` and `video` extras now pin 0.2.0. Existing report and
retained-equipment wiring stays in place. The released package passed all nine
existing chart/artwork tests before upgrading the project environment.

The new `RenderSession.render_rgba()` API returns caller-owned Pillow images;
a probe confirmed exact decoded-PNG equality and mutation isolation. Reusable
sessions expose bounded caches and backend/font metadata. The transparent red
text probe now preserves red at 255 along partially transparent edges. These
APIs are available for a future animated-widget migration; the current physical
video boards have not been migrated in this dependency upgrade.

Remaining requests are tracked in
[Unchartable issue #5](https://github.com/rl337/unchartable/issues/5): compact
observation components, diverging/symmetric-log scales, measured graph bodies
and anchors, edge-label sizing, symbol metadata and dense categorical labels.
The original acoustic-label failure below was observed with 0.1.0; it is not a
confirmed 0.2.0 regression. The core raw-raster request is satisfied in 0.2.0.

## Installed scope

`python -m pip install -e '.[charts]'` installs the shared chart backend on
Python 3.11+. The `research` extra includes it, SoundFile and Matplotlib for
remaining studies. The `video` extra now also includes Unchartable and requires
Python 3.11+; this wires the default equipment renderer without a manual Config
override. Core audio dependencies and the Python 3.10 audio floor remain
unchanged. Do not add Unchartable imports to audio-only module initialization.
CI already installs the research extra, so it exercises the new report tests.

| Existing report | Shared rendering now used |
|---|---|
| `scripts/matched_bowed_reference_study.py` | Two grouped-bar reference/model comparisons |
| `scripts/bowed_matched_analysis_report.py` | Three instrument performance-factorial panels |
| `scripts/bowed_resonance_study.py` | Six line panels, logarithmic Hz axes, support gaps |
| `scripts/luthier_buzz_study.py` | Four isolation panels with actual reference lines |
| `scripts/luthier_broad_report.py` | Grouped model comparisons and reference benchmark |
| `scripts/reference_band_study.py` | Reference-percentile shares and common-order removal curves |

Existing output filenames remain unchanged. Rendered pixels, fonts and dimensions
change; old completed evidence is not regenerated. Numerical analysis, selection,
energy normalization, audio processing, file manifests and source pins stay with
the existing study code. Missing observations use `None` rather than a fabricated
zero. The resonance report checks shared frequency coordinates before comparing
sources. An entirely unavailable chart still fails explicitly under Unchartable's
current observation contract.

`submediant.report_charts.ReportCharts` only composes supplied charts into native
panels. It receives `FigureService` through pyiv. `ReportChartConfig` selects SVG;
`PNGReportChartConfig` selects PNG. Existing font, palette and renderer hooks remain
available by subclassing those Config classes. There is no Matplotlib compatibility
emulator, fallback renderer or separate chart model.

```python
from pathlib import Path
from unchartable import Chart, Series
from submediant.report_charts import save_report, ReportChartConfig

Path('build').mkdir(exist_ok=True)
chart = Chart(('Reference', 'Candidate'), (Series('Distance', (12, 18)),),
              y_label='Spectral distance (0–100)')
save_report('build/comparison.png', (chart,))
save_report('build/comparison.svg', (chart,), config=ReportChartConfig)
```

Panels reserve 944 × 520 pixels by default, with an explicit `panel_width` override
for dense labels. Broad mechanism reports use 2200 pixels; reference-band reports
use 1500 per panel. Layout happens before rendering, without shrinking an already
painted chart. Multi-line/rotated categorical labels are not available in 0.2.0;
wider native panels preserve all labels.

## Default equipment wiring

`EquipmentViewConfig` now injects `EquipmentChartArtwork` and
`SharedSchematicSymbols`. `StaticPlateConfig` inherits that wiring, so normal
retained equipment views and their static presentation plates use Unchartable
without opting into a separate renderer.

- All 53 glyphs come from Unchartable's catalogue. Domain labels, families, aliases,
  parents and anchors retain their existing Submediant contract. Glyph text uses
  shared font outlines. Panel text still uses the existing qualified typography.
- Waveform extrema, power-spectrum traces and horizontal level bars serialize
  through Unchartable scene primitives. Submediant keeps the existing 140-pixel
  plot footprints, aggregation, axes, units, observation windows and gain policy.
- Recursive cards, port identities, routing, numeric controls, polar plots and
  coverage metadata stay with the existing equipment view renderer. The compact
  animated stereo meter and physical video boards are unchanged.
- New rendering and symbol identities distinguish the changed artwork from old
  exports; audio, source and configuration identities are not rewritten.
- Override `get_chart_config_class()` for an Unchartable SVG Config subclass,
  `get_chart_artwork_class()` for the injected artwork service, or the existing
  `get_symbols_class()` hook for a different domain symbol provider. A non-SVG
  backend is rejected at this SVG composition boundary.

The metadata catalogue remains local; shared glyph drawing does not imply that
Unchartable now exposes Submediant's complete symbol metadata API. The compact
plots use the shared low-level scene API, not the full-size Chart helpers. The
proposed upstream compact components and in-place video API therefore remain useful.

## Evaluation of the remaining consumers

| Consumer | Fit and remaining work |
|---|---|
| Ordinary research bars/lines/scatter | Good fit. Forty scripts still import Matplotlib after this migration; many can move incrementally, but each plot's scientific semantics need inspection. |
| Feature-removal heatmaps | `Heatmap` provides a two-stop linear scale. Existing signed maps require a neutral zero, diverging colours and sometimes `SymLogNorm`; a direct substitution would misrepresent their scale. |
| Small waveform/spectrum equipment faces | Shared `waveform`/`spectrum` helpers target full charts. Our retained faces use bounded min/max or power observations, explicit sample clocks and roughly 140-pixel plot height. Standard Chart has a 320-pixel minimum dimension. |
| Compact stereo levels | `LevelMeter` accepts supplied dBFS values and peaks, but its title, axes and margins cannot fit the current 48-pixel-wide two-channel LED footprint. A 64 × 100 Figure with 8-pixel padding reproduces rejection. |
| Static studio routing | `studio_graph` renders the real production-package fixture: five nodes, six edges, two microphone captures and both master channels. Per-device component graphs also render. This is topology rendering, not retained-observation coverage. |
| Acoustic route labels | `studio_graph(studio, acoustic_labels=True)` on that same fixture fails in a 1900 × 1450 Figure with “Connection label has no clear space”. Unlabelled rendering works. Needs measured label-aware routing, explicit larger gaps, or a reported required extent. |
| Recursive equipment views | `component_graph` shows immediate children and boundary ports. Current Submediant views also require recursive overrides, inner/outer occurrences, exact chosen signals, omissions and coverage metadata. Those semantics remain local. |
| Schematic symbol catalogue | Unchartable contains the transferred vector vocabulary, but its `resolve()` returns an ID. Submediant needs a metadata record with family, parent, anchors, identity and SVG definitions. Replacing imports directly would break that contract. |
| Physical equipment/video | Shared connection skins are useful, but current boards own rotated sockets, native footprints, obstacle validation, frame clocks and skin-specific controls. 0.2.0 provides raw RGBA images and reusable sessions; per-frame adoption still needs consumer geometry and visual qualification. |
| Room/context illustrations | Physical placements, acoustic lineage and view provenance remain Submediant concerns. Shared scene primitives can eventually paint them, but `studio_graph` is not a physical room map. |

## Proposed upstream changes

1. Add compact, axis-optional observation components for min/max waveforms,
   spectra and segmented mono/stereo meters. Input is already-measured data with
   caller-supplied units/domain; no implicit FFT, normalization or invented samples.
   Qualify a 48 × 80 stereo face and 140-pixel-high retained signal plot.
2. Add diverging colour scales with explicit midpoint and symmetric-log transform,
   labelled colour bars and unavailable-cell handling. Test equal-magnitude signs,
   zero, threshold boundaries and shared bounds across panels.
3. Make graph edge-label dimensions part of routing/measurement. Add the actual
   two-microphone fixture with distance labels to upstream consumer acceptance.
   Expose required size instead of guessing increasingly large canvases.
4. Support measured custom node bodies, explicit port anchors and returned geometry
   so Submediant can preserve its occurrence/coverage manifest while sharing layout.
   Recursive expansion policies remain owned by Submediant.
5. **Core request satisfied in 0.2.0:** raw Pillow RGBA images and reusable sessions
   with bounded caching avoid a PNG encode/decode cycle for every animated widget.
   Consumer integration remains future work; no draw-into-target API is assumed.
6. Support wrapped/rotated category labels and per-observation bar colours where
   consumers need dense reports or deliberate categorical highlighting.

Except for item 5, these remain upstream requests; see issue #5 above. No changes to
the sibling Unchartable checkout or published distribution are part of this patch.
Retained equipment views use shared vector artwork, while their semantic
layout and provenance remain Submediant-owned; they do not use a topology-only
adapter. The independent audio/video timing and provenance contracts remain intact.

## Validation

`tests/test_report_charts.py` exercises PNG/SVG, explicit missing values, real
Config replacement and rejected invalid layout. `tests/test_report_chart_adoption.py`
renders five migrated plot entrypoints from synthetic frozen observations and
checks exact series values, log axes and reference levels. The sixth path keeps
its existing integrated analysis workflow; its chart geometry is checked with a
synthetic eleven-band, six-panel figure. These are rendering tests, not a claim
that private corpus studies were rerun or revalidated.

Run the documented full gate with `python -m unittest discover -s tests -v`.
Generated proof images and the full test log belong under
`build/unchartable-adoption/` and are not committed study evidence.

Validation for this adoption: the full suite completed 1,078 tests successfully
with four skips. The final focused report suite also passed all five tests,
including the subsequently added eleven-band layout and entrypoint checks.
Visual inspection covered the sustained-shape, isolation and broad comparison
proofs. A fresh-process import guard confirmed that importing `submediant` loads
neither Unchartable nor Pillow.

Default-equipment wiring validation: 21 focused artwork, recursive exposure,
equipment-view and static-plate export tests pass. The real padded-booth proof
(`scripts/check_equipment_views.py`) renders 14 views after synthesis, DSP,
recapture and mastering have been disabled; all retained artifact hashes remain
unchanged. Shared-symbol and waveform SVGs were also rasterized with the existing
Sharp tool and visually inspected. This qualifies the static vector boundary,
not the still-local animated physical boards.

The final full suite after default equipment wiring completed 1,084 tests
successfully, with four skips (`build/unchartable-adoption/wiring-full-suite.log`).

0.2.0 upgrade validation: the full suite completed 1084 tests successfully
with 4 skips (`build/unchartable-0.2-review/full-suite.log`). A fresh-process
check also confirmed that audio-only imports load neither Unchartable nor Pillow.

Visual smoke check after the upgrade: five synthetic report entrypoints and
14 retained equipment views rendered successfully. Inspection covered grouped
bars, reference lines, logarithmic plots with missing-data gaps, schematics,
minimal/face/numeric views, meters including silence, polar plots, recursive
internals, waveforms and spectra. No obvious clipping or missing artwork was
observed in those samples. The equipment proof disabled audio execution during
view rendering and verified unchanged retained artifact hashes. PNG report
proofs, rasterized equipment SVGs and contact sheets are under
`build/unchartable-0.2-review/`. This is representative static rendering
qualification, not an exhaustive visual review of every study or animated board.

Published 0.3.0 validation: 26 focused consumer tests and 21 upstream adoption
regression tests passed against the installed wheel (no sibling source override).
All 53 symbol anchors match the local contract. The real labelled studio rendered
in SVG/PNG, and the retained-equipment proof generated 14 views with audio
execution disabled and unchanged artifact hashes. Audio-only imports remain
isolated. Logs and proofs are under `build/unchartable-0.3-review/`. The full audio
suite was last run for the 0.2.0 upgrade; it was not repeated for this focused
rendering dependency verification.

Native migration validation: the full suite completed 1,085 tests successfully
with four skips (`build/unchartable-0.3-review/native-full-suite.log`). After
removing unnecessary fragment clipping to avoid duplicate SVG clip IDs, the
focused geometry/catalogue/exposure checks and 14-view retained proof passed
again. Retained audio hashes remain unchanged; representative waveform/spectrum
renders were visually inspected. Upstream retirement is tracked in
[issue #8](https://github.com/rl337/unchartable/issues/8). Generic rendering APIs
and regression fixtures must remain available when retiring compatibility exports.
