.. _effects-pedals:

Effects pedals and pedalboards
==============================

Patch a mono instrument, microphone, or mixer output into an effects pedal in
an equipment studio. Route its ``out`` to the next pedal's ``in`` or to a mixer
input. Effects run on the studio's 24 kHz clock. Each pedal defaults to the
:ref:`skin-chrome-pedal` skin. The labels are engraved, the controls are recessed,
and the waveform display uses that pedal's actual output. A device's ``skin``
field overrides the family default.

.. _effects-pedal-catalog:

The ten effects
---------------

Each effect has its own validated controls. Omit settings to use the defaults.
Values with a wet ``mix`` control use the range 0–1.

.. list-table::
   :header-rows: 1
   :widths: 16 38 46

   * - Effect
     - Sound
     - Controls and defaults
   * - ``overdrive``
     - Soft saturation that rounds peaks and adds harmonics.
     - ``drive`` 4, ``level`` 0.65
   * - ``distortion``
     - Hard clipping for a more abrupt edge.
     - ``drive`` 9, ``level`` 0.45
   * - ``fuzz``
     - Asymmetric saturation that adds even as well as odd harmonics.
     - ``drive`` 18, ``level`` 0.35
   * - ``compressor``
     - Attenuates peaks above threshold with smoothed gain changes.
     - ``threshold_db`` −18, ``ratio`` 4, ``attack_ms`` 8, ``release_ms`` 90
   * - ``tremolo``
     - Pulses the guitar's volume. The depth sets how far the troughs dip.
     - ``rate_hz`` 4.5, ``depth`` 0.65
   * - ``chorus``
     - Blends a gently delayed and modulated copy with the input.
     - ``rate_hz`` 0.8, ``depth`` 0.65, ``mix`` 0.35
   * - ``flanger``
     - Sweeps a comb filter by blending an inverted, very short delayed copy.
     - ``rate_hz`` 0.4, ``depth`` 0.85, ``mix`` 0.5
   * - ``phaser``
     - Sweeps notches using four all-pass stages.
     - ``rate_hz`` 0.7, ``depth`` 0.8, ``mix`` 0.5
   * - ``delay``
     - Repeats the input with successive attenuation.
     - ``time_ms`` 250, ``feedback`` 0.48, ``repeats`` 5, ``mix`` 0.3
   * - ``reverb``
     - Adds a diffuse decaying tail and blends it with the input.
     - ``decay_s`` 0.85, ``mix`` 0.25

This JSON record adds a short delay to a studio's ``devices`` array.

.. code-block:: json

   {
     "id": "slapback",
     "label": "Slapback",
     "kind": "pedal",
     "effect": "delay",
     "settings": {"time_ms": 105, "repeats": 3, "feedback": 0.24, "mix": 0.28}
   }

The delay spacing supports 20–450 ms and 1–8 repeats. Delay normalizes the
wet repeat weights so overlapping echoes stay within the input peak. Reverb supports
0.15–1.8 seconds of decay. Set ``"bypass": true`` for a sample-identical
pass-through with zero added tail. Serial pedals contribute to the studio's
four-second total tail budget.

Build the same delay in Python and inspect the actual ports and tail.

.. doctest:: pedalboard

   >>> from submediant import PedalDefinition, PedalEffect
   >>> echo = PedalDefinition("slapback", "Slapback", effect=PedalEffect.DELAY,
   ...     settings=(("time_ms", 105), ("repeats", 3), ("feedback", .24), ("mix", .28)))
   >>> tuple(port.id for port in echo.component.ports)
   ('in', 'out')
   >>> echo.tail_frames
   7560

.. _combination-splitter:

Combination splitter
--------------------

The splitter takes one mono input and selects one of two to eight named output
ports. Each port can have its own linear level, from 0 to 2. Each cue names a
destination and an absolute sample frame. Start the schedule at frame zero
and place subsequent cues in increasing order within the authored score.
The default transition fades out over 120 frames before the cue and fades
in over 120 frames afterwards. Only the selected output can carry signal at
any instant. Delay and reverb already in a chain can keep ringing into its
mixer return.

.. code-block:: json

   {
     "id": "selector",
     "label": "Pedal selector",
     "kind": "combination-splitter",
     "outputs": [{"id": "dry", "label": "Dry"}, {"id": "echo", "label": "Echo"}],
     "cues": [{"startFrame": 0, "output": "dry"}, {"startFrame": 72000, "output": "echo"}],
     "fadeFrames": 120
   }

Route the guitar into ``selector.in``, ``selector.dry`` to a mixer return, and
``selector.echo`` into ``slapback.in``. Route ``slapback.out`` to its own mixer
return. The band's stereo output can go directly from a ``stereo-mixer`` into
mastering. Select its ``left`` port with ``master`` and its ``right`` port with
``masterRight`` in the same version-1 studio descriptor. Use ``"layoutStyle": "tabletop"`` for
the combined component and mastering view.

.. doctest:: pedalboard

   >>> import numpy as np
   >>> from submediant.combination_splitter import CombinationSplitter
   >>> from submediant.equipment_model import decode_device
   >>> selector = decode_device({
   ...     "id": "selector", "label": "Selector", "kind": "combination-splitter",
   ...     "outputs": [{"id": "dry", "label": "Dry"}, {"id": "echo", "label": "Echo"}],
   ...     "cues": [{"startFrame": 0, "output": "dry"}, {"startFrame": 4, "output": "echo"}],
   ...     "fadeFrames": 2,
   ... })
   >>> result = CombinationSplitter(selector).process((), {"in": np.ones(8)}, 8)
   >>> result.outputs["dry"].tolist()
   [1.0, 1.0, 1.0, 0.5, 0.0, 0.0, 0.0, 0.0]
   >>> result.outputs["echo"].tolist()
   [0.0, 0.0, 0.0, 0.0, 0.0, 0.5, 1.0, 1.0]

.. _five-solos-demo:

Five-solo demo
--------------

The `five-solo example <https://github.com/rl337/submediant/tree/main/examples/performance/pedal-solos>`_
runs a solid-body guitar through the selector and makes all ten effects
audible across five chains. It places each chain side by side in signal
order with hard layout adjacency. The compact rotary indicator in the demo
tracks the same cues as the splitter. The stereo mixer feeds the mastering
row at the bottom of the board.

.. list-table::
   :header-rows: 1

   * - Chapter
     - Chain
   * - 0:00 Clean melodic
     - Compressor → Chorus → Reverb
   * - 0:14 Blues-rock
     - Overdrive → Delay
   * - 0:28 Hard-rock lead
     - Distortion → Flanger → Delay
   * - 0:42 Psychedelic fuzz
     - Fuzz → Phaser
   * - 0:56 Neoclassical finale
     - Tremolo → Reverb

The finale demonstrates its chain with the same phrase twice. The held chord
starts at the dry cue at 0:56 and repeats after the wet cue at 0:59. Listen
for the tremolo on the held chord and the short reverb ring after the last note.
The solo starts at 1:02.5.

Install the ``video`` extra, put FFmpeg on PATH, and run this command from the
repository root.

.. code-block:: sh

   python examples/performance/pedal-solos/render_pedal_solos.py build/pedal-solos --fps 4

The command produces a chaptered playback MP4, a lossless MP4, and a 24-bit
WAV master. The exporter compares the decoded lossless movie audio with the
WAV samples and checks that the splitter outputs are mutually exclusive.
