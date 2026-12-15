.. _luthier-typed-performances:

Typed performances and instrument hierarchies
=============================================

Submediant separates descriptions from execution. A :class:`~submediant.performance_model.MusicalSong`
contains authored musical events. A :class:`~submediant.equipment_model.EquipmentStudioDefinition`
contains devices and routing. A :class:`~submediant.performance_model.PerformanceBinding`
maps logical parts to device IDs. A fresh :class:`~submediant.equipment_studio.EquipmentStudio`
session resolves interpretation and owns execution state.

Create data first
-----------------

.. doctest::

   >>> from submediant.performance_model import Note, MusicalPart, MusicalSong
   >>> from submediant.component_model import InstrumentFamily
   >>> note = Note('pluck', 0, 1200, 67, .4, 'string-1')
   >>> song = MusicalSong('Example', 2400, (MusicalPart('melody', InstrumentFamily.STRING, (note,)),))
   >>> song.title
   'Example'

Frames use the declared sample clock; pitches use MIDI numbering. Voices identify
physical resources where a family requires them. A musical part is not a physical
string. Sustain, release, sympathetic receivers and room tails can extend beyond
the authored note duration.

Compose an instrument and route it
----------------------------------

.. doctest::

   >>> from submediant.equipment_model import EquipmentStudioDefinition, MixerDefinition, Connection, Endpoint
   >>> from submediant.ukulele_equipment import UkuleleDefinition
   >>> from submediant.performance_model import PerformanceBinding, PartAssignment
   >>> from submediant.equipment_studio import EquipmentStudio
   >>> instrument = UkuleleDefinition('uke', 'Ukulele')
   >>> studio = EquipmentStudioDefinition('example', (instrument, MixerDefinition('master', 'Master')), (Connection(Endpoint('uke', 'out'), Endpoint('master', 'in')),), Endpoint('master', 'out'))
   >>> binding = PerformanceBinding((PartAssignment('melody', 'uke'),))
   >>> session = EquipmentStudio(studio).session(song, binding)
   >>> len(session.song.parts)
   1
   >>> result = session.render()
   >>> result.frames >= song.duration_frames
   True

Hierarchy boundaries
--------------------

* :class:`~submediant.equipment_model.EquipmentDefinition` describes a device.
  Plucked, bowed, mallet and percussion types retain their distinct controls.
* :class:`~submediant.audio_component.AudioComponent` executes audio. Factories
  and Config hooks select implementations; serialized song data does not import
  arbitrary Python classes.
* :class:`~submediant.instrument_candidate.InstrumentCandidate` is an unparented
  modeling result. Its playback capabilities may be broader than its supported
  native-equipment conversion. Auditioning is not promotion.
* :class:`~submediant.physics_templates.PhysicalModelTemplate` shares a supported
  equation/parameter contract. Leaves retain their full independent coefficients.
  A shared parent does not imply identical damping or other fitted values.

See :doc:`luthier-inventory` for declared classes, fields and hooks. Experimental
detailed-bowed bundles currently use a separate format and offline renderer.
