.. _python-api-reference:

Python API reference
====================

Start with :doc:`python-api` for complete programs that generate PCM, or use
this grouped reference for importable classes, field meanings, and methods.
The names below are re-exported by ``submediant``. Supporting types and returned
interfaces appear at the end with their actual module import paths.

This page retains the published ``api.html#submediant.Name`` addresses,
including existing member anchors. See :doc:`documentation-links` for citation
URLs. Stable addresses point to the latest documentation; they do not freeze
API behavior across future versions.

.. py:module:: submediant

.. testsetup::

   from submediant.performance_model import Note, MusicalPart, MusicalSong
   from submediant.component_model import InstrumentFamily
   from submediant.ranged_values import IntegerRange, FixedRange


.. _execution-api:

Execution and verified imports
------------------------------

Start with EquipmentStudio for new musical scores, Studio for imported
performances, and the graph helpers for individual recipes or assets. These
are synchronous offline APIs; return formats are documented per entry point.

.. autoclass:: submediant.EquipmentStudio
   :members:
   :undoc-members:

.. autoclass:: submediant.EquipmentStudioConfig
   :members:
   :undoc-members:

.. autoclass:: submediant.Studio
   :members:
   :undoc-members:

.. autoclass:: submediant.StudioConfig
   :members:
   :undoc-members:

.. autoclass:: submediant.StudioDefinition
   :members:
   :undoc-members:

.. autoclass:: submediant.StudioSession
   :members:
   :undoc-members:

.. autoclass:: submediant.SongData
   :members:
   :undoc-members:

.. autofunction:: submediant.replay

.. autofunction:: submediant.render_recipe

.. autofunction:: submediant.render_asset

.. autoclass:: submediant.RenderTrace
   :members:
   :undoc-members:

.. _musical-data-api:

Musical data and bindings
-------------------------

Immutable score data selects notes and controls. Bindings connect parts to
configured instruments without embedding executable Python in the score.

.. autoclass:: submediant.MusicalSong
   :members:
   :undoc-members:

.. autoclass:: submediant.MusicalPart
   :members:
   :undoc-members:

.. autoclass:: submediant.Note
   :members:
   :undoc-members:

.. autoclass:: submediant.BendPoint
   :members:
   :undoc-members:

.. autoclass:: submediant.PerformanceBinding
   :members:
   :undoc-members:

.. autoclass:: submediant.PartAssignment
   :members:
   :undoc-members:

.. autoclass:: submediant.StrummedChord
   :members:
   :undoc-members:

.. autoclass:: submediant.StringPitch
   :members:
   :undoc-members:

.. autoclass:: submediant.StrumDirection
   :members:
   :undoc-members:

.. _instrument-api:

Instrument definitions
----------------------

Definitions describe equipment; session services perform the synthesis.
Abstract families are extension contracts, while concrete definitions can be
placed in EquipmentStudioDefinition.devices. MIDI ranges and voice naming are
instrument-specific. Natural tails can extend the rendered frame count.

.. autoclass:: submediant.EquipmentStudioDefinition
   :members:
   :undoc-members:

.. autoclass:: submediant.StringVoicing
   :members:
   :undoc-members:

.. autoclass:: submediant.GuitarStringDefinition
   :members:
   :undoc-members:

.. autoclass:: submediant.GuitarString
   :members:
   :undoc-members:

.. autoclass:: submediant.PluckedInstrumentDefinition
   :members:
   :undoc-members:

.. autoclass:: submediant.StringedInstrumentDefinition
   :members:
   :undoc-members:

.. autoclass:: submediant.ElectricGuitarDefinition
   :members:
   :undoc-members:

.. autoclass:: submediant.BassDefinition
   :members:
   :undoc-members:

.. autoclass:: submediant.CedarBassDefinition
   :members:
   :undoc-members:

.. autoclass:: submediant.SolidWoodBassDefinition
   :members:
   :undoc-members:

.. autoclass:: submediant.FourStringCedarBassDefinition
   :members:
   :undoc-members:

.. autoclass:: submediant.FourStringSolidWoodBassDefinition
   :members:
   :undoc-members:

.. autoclass:: submediant.SixStringSimpleElectricDefinition
   :members:
   :undoc-members:

.. autoclass:: submediant.SixStringCedarElectricDefinition
   :members:
   :undoc-members:

.. autoclass:: submediant.BowedInstrumentDefinition
   :members:
   :undoc-members:

.. autoclass:: submediant.CelloDefinition
   :members:
   :undoc-members:

.. autoclass:: submediant.BowedStringSetup
   :members:
   :undoc-members:

.. autoclass:: submediant.PianoDefinition
   :members:
   :undoc-members:

.. autoclass:: submediant.MalletInstrumentDefinition
   :members:
   :undoc-members:

.. autoclass:: submediant.XylophoneDefinition
   :members:
   :undoc-members:

.. autoclass:: submediant.MarimbaDefinition
   :members:
   :undoc-members:

.. autoclass:: submediant.UkuleleDefinition
   :members:
   :undoc-members:

.. autoclass:: submediant.RockDrumKitDefinition
   :members:
   :undoc-members:

.. autoclass:: submediant.PocketDrumKitDefinition
   :members:
   :undoc-members:

.. autoclass:: submediant.DrumDefinition
   :members:
   :undoc-members:

.. autoclass:: submediant.SnareDefinition
   :members:
   :undoc-members:

.. autoclass:: submediant.CymbalDefinition
   :members:
   :undoc-members:

.. autoclass:: submediant.HiHatDefinition
   :members:
   :undoc-members:

.. autoclass:: submediant.GuitarAmplifierDefinition
   :members:
   :undoc-members:

.. autoclass:: submediant.BassAmplifierDefinition
   :members:
   :undoc-members:

A pedal is a mono audio processor with one input and one output. The effect
selects its available controls and defaults.

.. autoclass:: submediant.PedalDefinition
   :members:

.. autoclass:: submediant.PedalEffect

See :ref:`effects-pedal-catalog` for the ten effect models and controls.

.. autoclass:: submediant.combination_splitter.SplitterOutput

.. autoclass:: submediant.combination_splitter.SplitterCue

.. autoclass:: submediant.combination_splitter.CombinationSplitterDefinition

.. autoclass:: submediant.combination_splitter.CombinationSplitter
   :members: level_at

.. autoclass:: submediant.equipment_model.DirectStereoStudioDefinition

.. autoclass:: submediant.ChannelMixerDefinition
   :members:
   :undoc-members:

.. autoclass:: submediant.MixerChannel
   :members:
   :undoc-members:

Microphone recording and stereo consoles
----------------------------------------

The opt-in recording profile keeps mono microphone observations and exports
left/right stereo PCM at 24 kHz. Use explicit distances and angles for direct
capture or compile a geometric arrangement as shown in :doc:`modeled-rooms`.

.. autoclass:: submediant.RecordingStudioDefinition
   :members:
   :undoc-members:

.. autoclass:: submediant.AcousticEmitter
   :members:
   :undoc-members:

.. autoclass:: submediant.MicrophoneDefinition
   :members:
   :undoc-members:

.. autoclass:: submediant.MicrophoneArrival
   :members:
   :undoc-members:

.. autoclass:: submediant.MicrophonePattern
   :members:
   :undoc-members:

.. autoclass:: submediant.StereoMixerDefinition
   :members:
   :undoc-members:

.. autoclass:: submediant.StereoMixerChannel
   :members:
   :undoc-members:

.. _percussion-api:

Percussion events
-----------------

Percussion uses sample-clock strikes and persistent controls. Pitched mallet
instruments instead consume Notes in a percussion-family MusicalPart.

.. autoclass:: submediant.DrumStrike
   :members:
   :undoc-members:

.. autoclass:: submediant.CymbalStrike
   :members:
   :undoc-members:

.. autoclass:: submediant.HatPosition
   :members:
   :undoc-members:

.. autoclass:: submediant.HatState
   :members:
   :undoc-members:

.. autoclass:: submediant.Choke
   :members:
   :undoc-members:

.. autoclass:: submediant.StrikeZone
   :members:
   :undoc-members:

.. _expression-api:

Expression and bowing
---------------------

Score directions use beats at the song tempo; resolved controls use sample
frames or relative stroke positions. Parameter levels retain their owning
units; a color curve is not interchangeable with a contact or amplitude curve.

.. autoclass:: submediant.BowedNote
   :members:
   :undoc-members:

.. autoclass:: submediant.BowTechnique
   :members:
   :undoc-members:

.. autoclass:: submediant.PerformanceMode
   :members:
   :undoc-members:

.. autoclass:: submediant.PerformanceOptions
   :members:
   :undoc-members:

.. autoclass:: submediant.PhraseDirection
   :members:
   :undoc-members:

.. autoclass:: submediant.DirectionProfile
   :members:
   :undoc-members:

.. autoclass:: submediant.BeatClock
   :members:
   :undoc-members:

.. autoclass:: submediant.AmplitudePoint
   :members:
   :undoc-members:

.. autoclass:: submediant.BowAmplitudeShape
   :members:
   :undoc-members:

.. autoclass:: submediant.ResolvedBowAmplitude
   :members:
   :undoc-members:

.. autoclass:: submediant.ColorPoint
   :members:
   :undoc-members:

.. autoclass:: submediant.ContactPoint
   :members:
   :undoc-members:

.. autoclass:: submediant.SpectralColorCurve
   :members:
   :undoc-members:

.. autoclass:: submediant.ContactDriveCurve
   :members:
   :undoc-members:

.. autoclass:: submediant.StrokeGesture
   :members:
   :undoc-members:

.. autoclass:: submediant.StringEvent
   :members:
   :undoc-members:

.. autoclass:: submediant.TransitionSchedule
   :members:
   :undoc-members:

.. autoclass:: submediant.TransitionKind
   :members:
   :undoc-members:

.. autoclass:: submediant.BowedPerformancePlan
   :members:
   :undoc-members:

.. _parameters-api:

Parameters and exact numeric values
-----------------------------------

Bound values separate exact display/identity units from floating-point DSP
conversion. Parent-owned bindings are resolved before panels and audio are
constructed; they are not a global string-key registry.

.. autoclass:: submediant.RangedInteger
   :members:
   :undoc-members:

.. autoclass:: submediant.RangedFixedFloat
   :members:
   :undoc-members:

.. autoclass:: submediant.IntegerRange
   :members:
   :undoc-members:

.. autoclass:: submediant.FixedRange
   :members:
   :undoc-members:

.. autoclass:: submediant.ParameterBinding
   :members:
   :undoc-members:

.. autoclass:: submediant.ParameterTarget
   :members:
   :undoc-members:

.. autoclass:: submediant.ParameterExposure
   :members:
   :undoc-members:

.. autoclass:: submediant.ParameterResolver
   :members:
   :undoc-members:

.. _presentation-api:

Skins and recursive presentation
--------------------------------

Presentation data is independent of PCM. Colors use #RRGGBB; material and
renderer families select implemented painters. Recursive panel arrangements
preserve child boundaries instead of flattening an instrument's contents.

.. autoclass:: submediant.SkinDefinition
   :members:
   :undoc-members:

.. autoclass:: submediant.MaterialStyle
   :members:
   :undoc-members:

.. autoclass:: submediant.SkinStyle
   :members:
   :undoc-members:

.. autoclass:: submediant.ExcerptPalette
   :members:
   :undoc-members:

.. autoclass:: submediant.FullSongPalette
   :members:
   :undoc-members:

.. autoclass:: submediant.RowContainer
   :members:
   :undoc-members:

.. autoclass:: submediant.ColumnContainer
   :members:
   :undoc-members:

.. autoclass:: submediant.DisplayItem
   :members:
   :undoc-members:

.. autoclass:: submediant.ChildPanelItem
   :members:
   :undoc-members:

.. autoclass:: submediant.ChildPanels
   :members:
   :undoc-members:

.. autoclass:: submediant.DisplayOrientation
   :members:
   :undoc-members:

.. _returned-interfaces:

Returned interfaces and supporting types
----------------------------------------

These types have their own module import paths. They are documented here
because public operations return or require them; they are not additional
package-root exports.

.. autoclass:: submediant.equipment_studio.EquipmentSession
   :members:
   :undoc-members:

.. autoclass:: submediant.performance_execution.PerformanceResult
   :members:
   :undoc-members:

.. autoclass:: submediant.performance_spool.SpooledPerformanceResult
   :members:
   :undoc-members:

.. autoclass:: submediant.performance_spool.PCMReader
   :members:
   :undoc-members:

.. autoclass:: submediant.component_model.InstrumentFamily
   :members:
   :undoc-members:

.. autoclass:: submediant.component_model.SignalRef
   :members:
   :undoc-members:

.. autoclass:: submediant.equipment_model.Endpoint
   :members:
   :undoc-members:

.. autoclass:: submediant.equipment_model.Connection
   :members:
   :undoc-members:

.. autoclass:: submediant.studio.AudioContract
   :members:
   :undoc-members:

.. autoclass:: submediant.studio.IncompatibleSongError
   :members:
   :undoc-members:

.. autoclass:: submediant.studio_video.VideoOptions
   :members:
   :undoc-members:

.. _mastering-api:

Post-mix mastering
------------------

Compression presets document common input:output slopes. They normalize to the
existing numeric recipe representation; custom finite ratios from 1 to 20 remain
supported. Limiting uses its own peak-ceiling stage.

.. autoclass:: submediant.CompressionRatio
   :members:
   :undoc-members:

.. autoclass:: submediant.TonalEQ
   :members:
   :undoc-members:

.. autoclass:: submediant.LinkedCompressor
   :members:
   :undoc-members:

.. autoclass:: submediant.PeakLimiter
   :members:
   :undoc-members:

.. autoclass:: submediant.MasteringSettings
   :members:
   :undoc-members:

.. autoclass:: submediant.StereoLevelDisplay
   :members:
   :undoc-members:

.. autoclass:: submediant.LayoutTension
   :members:
   :undoc-members:

.. autoclass:: submediant.TensionKind
   :members:
   :undoc-members:

.. _retained-performances-api:

Retained performances and recapture
-----------------------------------

These supporting-module APIs preserve emitted audio separately from recording
arrangements. Reopened views contain the original full samples; close their
result to release owned spool storage. Current source/capture execution is
qualified at 24 kHz. Mastering may convert that clock explicitly.

.. autoclass:: submediant.source_takes.SourceTakePackage
   :members:

.. autoclass:: submediant.source_takes.SourceTakeConfig
   :members:

.. autoclass:: submediant.source_takes.TakeRetentionOptions
   :members:

.. autoclass:: submediant.source_take_model.StemRole
   :members:

.. autoclass:: submediant.source_take_model.SourceStem
   :members:

.. autoclass:: submediant.source_take_model.TakeObservation
   :members:

.. autoclass:: submediant.source_capture.RetainedCapturePackage
   :members:

.. autoclass:: submediant.source_capture.RetainedCaptureConfig
   :members:

.. autoclass:: submediant.master_mix_source.MasterMixReader
   :members:


.. autoclass:: submediant.room_illustration.RoomIllustrationOptions
   :members:

.. autoclass:: submediant.room_illustration.RoomIllustrator
   :members:

.. autoclass:: submediant.room_capture.RoomScene
   :members: load

.. autoclass:: submediant.room_capture.RoomCaptureConfig
   :members: compile, illustrate
