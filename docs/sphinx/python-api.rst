.. _python-integration:

Generate PCM from Python
========================

Submediant performs offline synthesis. You can compose a score, select an
instrument and render samples entirely from Python, without a CLI subprocess,
prerecorded audio, Pillow, or FFmpeg. Install the package as described in
:doc:`runtime-setup`. Run the examples below from the repository root.

Choose the API for the data you own
-----------------------------------

* **New notes and instruments:** :class:`submediant.MusicalSong` plus
  :class:`submediant.EquipmentStudio` produces a result with a PCM array.
* **An imported Wiggle performance:** :class:`submediant.SongData` plus
  :class:`submediant.Studio`, or :func:`submediant.replay`, returns verified WAV
  bytes. Decode that container to obtain PCM.
* **A synthesis graph:** :func:`submediant.render_recipe` or
  :func:`submediant.render_asset` returns integer sample arrays directly.

All three paths currently use mono audio at 24,000 Hz and signed 16-bit signal
values. The returned Python types differ: do not write WAV bytes to a device
expecting headerless PCM, or interpret integer samples as normalized floats.

.. _pcm-from-notes:

Compose notes and render PCM
----------------------------

This complete example builds three pitched-percussion notes, one xylophone,
an explicit output endpoint, and a part-to-device binding. It writes a WAV
and a headerless signed-16-bit little-endian file under ``build/python-api/``.

.. literalinclude:: examples/compose_pcm.py
   :language: python

Run it with::

   python docs/sphinx/examples/compose_pcm.py

The score uses integer sample frames: 6,000 frames is 0.25 seconds. ``pitch``
is a MIDI note number and ``velocity`` is a dimensionless value in [0, 1].
``voice`` has an instrument-specific meaning; this xylophone requires
``bar-65`` for MIDI 65 and supports pitches 65–83. It is a percussion-family
instrument even though its notes have pitch. Its natural ringing is deliberate;
continuous bends are unsupported.

The instrument owns its model and synthesis controls. The song owns notes and
timing. The binding explicitly connects the ``melody`` part to ``xylo``.
``Endpoint`` and ``InstrumentFamily`` use their documented supporting-module
imports; they are not package-root exports.

The returned in-memory ``result.pcm`` is a read-only NumPy array with dtype
``<i2`` and shape ``(result.frames,)``. Ringing and effect tails may extend
beyond ``song.duration_frames``. Use the actual returned length. Copy the
array when you want independently owned, writable samples. To obtain
normalized floating-point samples for another library::

   normalized = pcm.astype("float32") / 32768.0

An audio device must be configured for the matching rate/channel/sample format,
or the application must resample/convert explicitly. Submediant does not open
a sound device and these calls do not provide realtime streaming.

.. _reusable-equipment:

Reuse a studio or load descriptors
----------------------------------

Reuse immutable definitions and the EquipmentStudio facade. Call ``session``
for each song/binding to construct isolated services. The supported JSON
boundary is equivalent to typed construction::

   from submediant import (
       EquipmentStudio, EquipmentStudioDefinition, MusicalSong, PerformanceBinding,
   )

   root = "examples/performance/xylophone-trio"
   song = MusicalSong.load(f"{root}/song.json")
   definition = EquipmentStudioDefinition.load(f"{root}/hardrubber.equipment.json")
   binding = PerformanceBinding.load(f"{root}/binding.json")
   studio = EquipmentStudio(definition)
   session = studio.session(song, binding)

This creates a validated session without rendering audio yet. A descriptor
selects supported data models; it never imports arbitrary executable Python
classes.

.. _result-lifetime:

Results, exports, and verification
----------------------------------

``session.render()`` is the in-memory path. It retains measured device signals
as float64 arrays, distinct from final quantized PCM. Very large observation
sets are rejected rather than allocated without a bound. Use ``export`` for
disk-backed rendering::

   with studio.session(song, binding).export("build/performance.wav") as result:
       print(result.frames, result.render_id, result.wav_sha256)
       raw_pcm_bytes = result.pcm.tobytes()

Unlike the in-memory result, an export result's ``pcm`` is a reader, not an
ndarray. ``tobytes()`` materializes all samples; ``wav`` materializes the whole
WAV. ``copy_wav(destination)`` copies the temporary WAV without loading it all
into Python memory. Temporary files and signal readers are invalid after
``close`` or context exit; the published destination WAV remains available.

``expected=(render_id, wav_sha256)`` optionally verifies an equipment render.
The render ID includes the effective configuration, implementation identities,
interpretation, audio format, and NumPy version. A WAV digest hashes the whole
container. Do not carry a pin across a deliberate synthesis change or promise
byte equality across arbitrary package/dependency versions.

An imported SongData instead carries its already approved WAV digest. Normal
replay always enforces it; an override declaring compatible capabilities does
not disable this check.

.. _verified-sequence:

Decode verified imported playback to PCM
----------------------------------------

This uses the repository's distributable compressed fixture and preserves its
approved performance. It imports data rather than composing new notes.

.. literalinclude:: examples/replay_pcm.py
   :language: python

Run it with::

   python docs/sphinx/examples/replay_pcm.py

``replay(song)`` is a convenience alternative to
``Studio().session(song).render_audio()``. Both return WAV bytes. Use ``wave``
to read their frames; a fixed header-offset assumption is not part of the API.
For bounded inspection, pass ``RenderTrace(start_frame=0, stop_frame=2400)``
as ``trace=`` to either imported-audio entry point. Trace bounds select observed
frames; they do not shorten the rendered WAV or skip its verification.

.. _pcm-from-recipe:

Render a graph directly
-----------------------

This lower-level example produces a 100 ms, 440 Hz sine graph. Recipe duration
uses milliseconds and ``frequencyMilliHz`` uses thousandths of a hertz.

.. literalinclude:: examples/recipe_pcm.py
   :language: python

Run it with::

   python docs/sphinx/examples/recipe_pcm.py

``render_recipe`` returns a one-dimensional ``int32`` array whose signal values
fit signed 16-bit PCM. Convert explicitly to ``<i2`` before writing two-byte
samples. This differs from the equipment result, whose PCM already has that
dtype. Filter recipes additionally require a named input sample array for each
input port; an input's sample rate must be 24,000 Hz.

``render_asset(root_id, assets)`` performs a complete asset dependency tree from
a serialized bundle. It returns the same integer-sample representation, without
the song's placements, room mix, or final WAV pin. Asset validation still
applies. Support is bounded by the implemented engine operations and fixtures;
accepting an engine name is not proof of all upstream interoperability.

.. _extending-studios:

Extend the intended interfaces
------------------------------

Subclass :class:`submediant.EquipmentStudioConfig` or
:class:`submediant.StudioConfig` to select trusted service implementations.
Override the existing typed ``get_*_class`` or owning option hooks, and call
``super().configure()`` when adding bindings. Pass the Config **class** as
``config_type`` to the studio; never share a configured instance across songs.
Fresh sessions isolate runtime state, without promising concurrent use of one
session is safe.

Keep executable service bindings in configuration and musical content in
MusicalSong/SongData. Definition objects describe instruments and routing;
they do not become running DSP services until the session is constructed.
The grouped :doc:`api` documents exports, returned interfaces, and supporting
types with their actual import paths.

Validation failures generally raise ``ValueError``. Imported records may also
raise ``KeyError`` for missing fields, file loaders can raise ``OSError`` or
JSON decode errors, and optional video can raise tool/dependency errors.
Handle these at the application's boundary; do not suppress a failed hash
check and treat its output as an approved performance.
