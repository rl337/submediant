# Unchartable adoption

Submediant now uses the released `unchartable[pillow]==0.1.0` for six research
report paths and the default retained-equipment vector artwork. It is not yet a
complete replacement for native equipment layout or animated video widgets. This assessment uses the installed PyPI
wheel and the sibling Unchartable source, rather than assuming the package's
Submediant adapters cover every current consumer contract.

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
painted chart. Multi-line/rotated categorical labels are not available in 0.1.0;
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
| Physical equipment/video | Shared connection skins are useful, but current boards own rotated sockets, native footprints, obstacle validation, frame clocks and skin-specific controls. The Pillow backend returns encoded PNG bytes; a raw-image/in-place scene API is preferable before per-frame adoption. |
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
5. Expose a supported Pillow image or draw-into-target API, with bounded caching and
   clipping, to avoid a PNG encode/decode cycle for every animated widget.
6. Support wrapped/rotated category labels and per-observation bar colours where
   consumers need dense reports or deliberate categorical highlighting.

These are proposed package changes, not implemented capabilities. No changes to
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
