# Automatic performance modes

Choose how much interpretation the performer adds, independently of the authored
notes and instrument calibration. Bowed instruments interpret bow controls; guitar,
bass and percussion now interpret native attack velocity. See
[instrument-relative directions](instrument-relative-directions.md) for family semantics
and the explicit authoring adapter for imported chip arrangements.

- **Non-expressive:** automatic expression off. Flat amplitude and neutral color/
  contact fallbacks; no added phrase pressure, tone, roughness or vibrato. Explicit
  authored dynamics, pressure, bends, vibrato and curves still play. Attacks,
  releases, contact noise, connected-note behavior, body and room are preserved.
- **Normal:** the existing expressive defaults and authored passage directions.
- **Awkward:** the existing Awkward voicing supplies a default for unmarked material.
- **GOAT:** the existing GOAT voicing supplies that default instead.

Awkward and GOAT do not force every passage to the same interpretation. A local
phrase direction blends from the baseline toward its target using ramped intensity.
Zero intensity leaves the baseline unchanged; full strength selects the local
voicing. The baseline uses the resolved stroke clock through slurs/double stops;
local phrase controls use their own clocks. Explicit vibrato retains its authored
clock and existing pitch-control precedence. The current voicings are authored
performance choices, not measured physiological laws.

## Select a mode

From the repository root, with the normal environment active:

```sh
python -m submediant audio examples/performance/performance-modes.song.json build/performance-modes/non-expressive.wav --studio studios/cello-room.equipment.json --binding examples/performance/grain-and-ember.binding.json --performance-mode non-expressive
```

Use `normal`, `awkward` or `goat` for the other modes. Add `--video output.mp4`
for the same execution's synchronized full video. Imported Wiggle sequences do
not accept this option.

The programmatic session API takes the enum:

```python
from submediant import EquipmentStudio, PerformanceMode
session = EquipmentStudio(definition).session(
    song, binding, performance_mode=PerformanceMode.NON_EXPRESSIVE
)
```

A studio Config can supply its default by overriding
`get_performance_options()` and returning neutral `PerformanceOptions`. The optional
`BowedInterpretationOptions.performance_mode` compatibility alias is checked against
that selection; conflicting explicit values fail. Bowed calibration stays in
`get_bowed_interpretation_options()`. An explicit session/CLI mode overrides only that field,
retaining other configured calibration. Non-expressive deliberately neutralizes
configured expressive fallback curves, while preserving explicit score curves.
Each session owns a fresh configuration and replaces its typed options binding
before constructing runtime services. Mode selection is included in render
identity and interpretation traces; suppressed phrase annotations remain recorded.

## Comparison and calibration

```sh
python scripts/check_performance_modes.py
python scripts/check_performance_modes.py --video
```

The comparison uses the same original unmarked study for all four modes, with no
explicit expressive curves or phrase directions. Outputs remain under ignored
`build/performance-modes/`. The video check verifies audio-only/video WAV equality,
lossless decoded PCM, full frame timing and finite/audible AAC playback for each
mode. Normal is also compared against an invocation with no explicit mode.

For baseline timbre calibration, use non-expressive with a probe that omits explicit
expressive curves. Authored curves in an existing piece are intentionally retained;
this switch does not flatten them. Separate baseline spectral balance from later
expressive-motion evaluation, and keep actual note-level variation visible instead
of relying solely on averaged phase distributions.

Contract: [BOW-07](../requirements/bowed-performance.md).


Earlier bowed-only validation: 335 tests ran successfully (four skipped), with ten mode-specific
regressions. All four comparison videos pass decoded-lossless sample equality,
audio-only/video WAV parity, 103-frame clocks and audible AAC checks. Each is
8.569167 seconds with tail. Historical Normal-mode flat/shaped full-minute pins
remain exact. Independent review has no remaining findings.
