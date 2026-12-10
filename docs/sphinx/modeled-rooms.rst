.. _modeled-rooms:

Modeled recording rooms
=======================

Compile a recording studio against a room scene to derive direct paths, early
reflections and late decay. Abbey Road Studio Two and Rickshaw Stop ship as
version 2 scenes with authored acoustic estimates. These diagrams show the
shared example arrangement in physical coordinates. The equipment panel
layout is independent of the acoustic geometry.

.. _native-room-previews:

.. figure:: ../../build/docs/components/abbey-road-studio-two.png
   :alt: Abbey Road Studio Two room plan with source and microphone positions.
   :width: 760px

   Abbey Road Studio Two with its authored treated-room configuration.

.. figure:: ../../build/docs/components/rickshaw-stop.png
   :alt: Rickshaw Stop room plan with source and microphone positions.
   :width: 760px

   Rickshaw Stop with its authored partial audience.

How the room shapes the recording
---------------------------------

Image paths account for distance, arrival direction and energy absorbed at the
six boundaries. Microphone model 3 uses three acoustic bands with crossovers at
350 Hz and 2.4 kHz. Material scattering reduces specular reflections and feeds
the diffuse response. Boundary loss and audience absorption shape the late
decay. Low room modes couple according to source and microphone positions.
A scene can also specify source directivity or a delayed secondary-space return.

Compilation resolves these fields into versioned microphone records. Compiled
recordings can replay independently of the scene file. Legacy direct and
early-reflection profiles remain playable. The native scenes estimate the
venues' geometry and acoustic treatment from documented and authored assumptions.

Compile and illustrate
----------------------

Use a recording template that declares acoustic emitters and microphones. The
scene supplies their positions and the microphone aim vectors. The illustration
uses the same resolved geometry and paths that the studio renders.

.. literalinclude:: examples/preview_piano_rooms.py
   :language: python
   :pyobject: render_rooms

.. doctest::

   >>> from submediant.room_capture import RoomScene
   >>> scene = RoomScene.load("studios/rooms/abbey-road-studio-two.room.json")
   >>> scene.payload()["version"]
   2
   >>> len(scene.acoustics.surface_bands)
   6

See the `recording architecture and venue provenance <https://github.com/rl337/submediant/blob/main/docs/architecture/recording-studios.md>`_
for the field schema and comparison commands.
