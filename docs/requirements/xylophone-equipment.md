# Native xylophone equipment

The fitted xylophone can perform beside other native instruments through normal
EquipmentStudio audio and video exports. The instrument definition owns musical
validation and the component tree; injected preparation owns VM replay; the bar
bank owns fresh playback state. These requirements extend EQP-08/14/20 and FMB-01–04.

## XYL-01 — Native integration

`XylophoneDefinition` MUST derive from abstract `MalletInstrumentDefinition`,
accept pitched percussion-family notes through normal bindings, and expose one
external audio output. Supported pitches MUST be MIDI 65–83 with `bar-{pitch}`
voices. Unsupported pitch, bend, slide, bow or lift controls MUST fail before
DSP. There MUST be at most two attacks per frame and 32 overlapping natural
rings. Note-off MUST NOT truncate a bar's natural response.

## XYL-02 — Pinned bounded preparation

The package MUST contain the 38 validated empirical-tilt v2 unit-strike recipes
and their recipe/WAV hashes, for hardrubber and rosewood mallets. Native playback
MUST NOT require fitting archives, recordings or optional research/video imports.
Each render MUST prepare only its used pitches, sequentially, and verify exact
VM PCM pins. It MUST retain at most 600,000 float64 kernel samples per instrument
and preflight at most 12,000,000 VM work units. Options MAY lower these limits.
This bounded response bank is an explicit preparation allowance under EQP-20;
it does not permit full-song or per-note audio caches. Temporary VM preparation
arrays are separate from the retained bank; responses are individually bounded
to 32,768 samples. Cancellation/failure MUST release prepared state. No global
mutable kernel cache is permitted.

## XYL-03 — Performance and observations

The native shared percussion attack interpreter MUST resolve expression once,
scaling authored velocity without adding notes, timing changes or pitch changes.
Playback MUST apply resolved velocity and instrument level once to pinned unit
responses. This linear gain law is an authored runtime policy, not a validated
velocity-dependent physical model. Summation order MUST be deterministic across
block partitions. Every bar meter MUST observe its own actual output, including
overlapping tails. Skin and component visibility changes MUST preserve every
audio observation and WAV. Detailed and interface-only panels MUST use existing
typed projection and skin services; decorative controls MUST NOT imply DSP.

## XYL-04 — Acceptance and scope

Acceptance MUST include every packaged unit strike, injected factory/renderer,
budget and pin rejection, forced spool eviction, cancellation/failure cleanup,
phrase modes, native mixed-instrument CLI/video, full decoded ALAC equality,
AAC playback validation and an isolated built-wheel audio smoke test. Existing
instrument pins MUST remain unchanged. Dataset terms and missing geometry,
strike-force and capture measurements MUST remain explicit; fitted effective
parameters MUST NOT be described as identified physical properties.

Anchors: `tests/test_xylophone_equipment.py`, `scripts/check_xylophone_wheel.py`,
`python3 scripts/instrument_study.py equipment check` and `equipment video`.
See [the guide](../architecture/xylophone-equipment.md) and
[the equipment workflow](../../.cursor/skills/equipment-studio-development/SKILL.md).
