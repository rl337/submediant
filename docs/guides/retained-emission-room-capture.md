# Compile room microphones for saved emissions

Use `RoomCaptureConfig.compile_microphones` when source audio is already rendered
and verified. It returns the same compiled microphone definitions as full-studio
compilation without requiring the saved PCM to impersonate an instrument device.
This compiles geometry; it neither loads audio nor creates a new capture package.

```python
from submediant.equipment_model import Endpoint
from submediant.microphone_model import MicrophoneDefinition, MicrophoneArrival, MicrophonePattern
from submediant.room_capture import RoomScene, RoomCaptureConfig

scene = RoomScene.load("studios/rooms/abbey-road-studio-two.room.json")
microphones = tuple(
    MicrophoneDefinition(
        pose.id, pose.id, pattern=MicrophonePattern.CARDIOID,
        arrivals=tuple(MicrophoneArrival(source.source.device, source.source, 1, 0)
                       for source in scene.sources),
    )
    for pose in scene.microphones
)
captures = RoomCaptureConfig().compile_microphones(microphones, scene)
```

The example uses that preset's explicit endpoints and poses. For a different
ensemble, author a new immutable scene with positions for every source and mic.
Temporary authored arrival distances/angles are replaced by full-precision geometry.
Provide unique arrival IDs if several ports belong to the same source device.

Every microphone must capture all sources declared in this single-room scene
exactly once. Input order is preserved; return values are an immutable tuple.
The scene allows at most24 sources and24 mics, and this entry point allows at most
128 total arrivals. Already-compiled microphones and incomplete, unknown or duplicate
inventories are rejected. `RoomCaptureConfig.get_compiler_class` remains the owning
injection hook. The full `compile(template, scene)` API retains its equipment and
complete-graph checks.

Before applying captures, bind every source endpoint one-to-one to retained finite
mono PCM at the declared clock and length. Verify source hashes. Treat deliberate
stereo signals as explicitly selected channels or virtual speaker pairs rather than
silently collapsing them. Use direct emissions for a new room capture; an old wet
mix cannot supply isolated direct sources or lose its existing room through metadata.

Use the existing microphone DSP for path/field/capsule behavior. An alternate retained-
PCM adapter must prove sample-level parity with normal equipment rendering over
complete microphone-track extents, including all tails. A console may have a longer
extent than its microphone tracks; compare the stage actually being tested. Retain
actual solo-source contribution measurements to establish bleed, rather than counting
routing entries alone. Record any compensation for newly introduced algorithmic
latency separately from physical travel or authored source offsets.

This API does not change equipment device schemas, add a generic PCM runtime or
qualify every retained-capture backend for microphone model3. It only resolves the
existing capture values for an independently owned audio binding. See
[REC-16](../requirements/recording-capture.md#rec-16-geometry-compilation-for-saved-emissions)
and [open-space capture](open-space-capture.md) for the separate boundaryless profile.

Run:

```sh
PYTHONPATH=src:tests python -m unittest test_retained_room_geometry test_room_capture test_recording_stereo
```
