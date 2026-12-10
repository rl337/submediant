.. _modeled-piano:

Modeled grand piano
===================

The native grand piano renders simultaneous strikes and independent key releases
across A0–C8. The bundled Yamaha C5 approximation models velocity-dependent
hammer contact, a per-key string scale, unison coupling, soundboard radiation,
and gradual damping. It has one mono audio output named ``out``.

.. figure:: ../../build/docs/components/skin-piano.png
   :alt: Glossy black piano panel with held and upcoming notes on the LCD.

   A held chord on the bottom row and an upcoming chord on the middle row.

:download:`Listen to the three-chord example (24 kHz mono WAV) <../../build/docs/components/grand-piano.wav>`.

The LCD shows one column per key from low to high. The bottom row shows held
keys and their strike velocity. Optional rows show upcoming strikes in successive
180 ms windows. Set ``lcdRows`` to 1, 2 or 3 in the equipment JSON. Changing
the display preserves the audio.

.. doctest::

   >>> from submediant import PianoDefinition
   >>> piano = PianoDefinition("piano", "Grand Piano", lcd_rows=2)
   >>> piano.component.panel.elements[0].rows
   2
   >>> [port.id for port in piano.component.ports if port.kind.value == 'audio']
   ['out']

The example loads the native preset and renders a short score. The result owns
the PCM and signal observations while the context is open. The WAV includes the
model's ringing tail.

.. literalinclude:: examples/preview_piano_rooms.py
   :language: python
   :pyobject: render_piano

See the `physical modeling notes <https://github.com/rl337/submediant/blob/main/docs/guides/piano-physical-observations.md>`_
for source recordings, calibration experiments and acoustic assumptions.
