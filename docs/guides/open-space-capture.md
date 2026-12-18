# Capture in open space

Use `OpenSpaceScene` for boundaryless direct capture. This is an acoustic-space
option for a recording studio; the instrument execution studio remains unchanged.
It compiles into the existing microphone runtime, without a dummy enclosing box.

```python
from submediant import EquipmentStudio, EquipmentStudioDefinition
from submediant.open_space_capture import OpenSpaceScene, OpenSpaceCaptureConfig

template = EquipmentStudioDefinition.load("studios/session-ensemble.equipment.json")
space = OpenSpaceScene.load("studios/spaces/open-space.scene.json")
recording = OpenSpaceCaptureConfig().compile(template, space)
# Use recording with EquipmentStudio(recording).session(song, binding).
```

The example positions are authored for the session-ensemble inventory. A different
inventory needs explicit poses for every emitter and microphone. Sources and
microphones may use negative coordinates; there are no walls or containment tests.
Coordinates are bounded to ±100 metres per axis, and every source/microphone pair
must be separated by 0.01–343 metres. This is a bounded local-capture implementation,
not a kilometre-scale weather solver.

`submediant.open-space-scene` version1 contains `id`, `sources`, `microphones` and
`provenance`. Sources contain `source: [device, port]` and `positionM: [x,y,z]`.
Microphones contain `id`, `positionM` and a nonzero `forward` vector. Unknown fields,
including surfaces, reflection orders and banded room fields, are rejected. All
loaded data is immutable. Source directivity overrides are not yet supported.

The compiler retains the template's microphone model1 or2, polar pattern, sensitivity
and capsule filters. Each source/microphone pair receives one full-precision direct
path, distance attenuation and travel delay. There are no reflected paths, late
reverberant returns, coupled spaces or rectangular room modes. The internal compiled
`RoomMicrophoneDefinition` name is shared for compatibility; it does not imply a
modeled room. `OpenSpaceCaptureConfig.get_compiler_class()` is the injection hook.
The room illustrator and production CLI's existing `--room` input still accept room
scenes; select this new acoustic space through the Python API above.

For an existing stereo recording already placed at the listener, select a dry mix
route: no room bus or return, no extra geometric distance/delay, and no added reverb.
Record that route and its input perspective in the run. Do not run a geometric
capture just to label a mix open space, or claim this compiler processed a mix when
it did not. Keep listener-space sources distinct from newly rendered point sources.

No added reflections does not establish that the inputs contain none. Field
recordings can contain ground or landscape returns; this profile cannot remove
those. Musical delay and room treatment in an approved score are separate artistic
choices. Thunder can retain a rolling tail in open space because different parts of
the channel reach the listener at different times, as described by the
[National Weather Service](https://www.weather.gov/safety/lightning-science-thunder).

Distance, direction and microphone response remain audible without reflections.
Atmospheric frequency absorption, terrain/ground interference and weather refraction
are separate effects, currently unimplemented by this profile. Do not infer a
physical absorption model from production EQ or the microphone's high-frequency cut.

Validation:

```sh
PYTHONPATH=src:tests python -m unittest test_open_space_capture test_room_capture test_recording_stereo
```

These tests prove direct-only capture and regression behavior; they do not certify
that an arbitrary field recording is anechoic. See [REC-15](../requirements/recording-capture.md#rec-15-open-space-direct-capture).
