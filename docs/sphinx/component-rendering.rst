.. _component-rendering:

Component rendering and widget gallery
======================================

Submediant renders equipment panels to images and movie frames. A component
declares its ports, children, and displays; a skin supplies measurements and
painting. This guide shows the **actual renderers**, with reproducible Python
examples and PNG specimens for every named built-in skin.

These are offline, read-only visualizations. A painted knob does not handle
mouse input or change DSP. Change an owning equipment definition or parameter
binding, construct a new session, and render again to change a performance.
See :doc:`python-api` for that audio path.

From the repository root, install the dependencies and reproduce the images::

   python -m pip install -e '.[docs]'
   python docs/sphinx/examples/render_components.py

Images are generated under ``build/docs/components/``. The documentation checker
regenerates them before Sphinx and verifies that they reach the published site.
The docs extra includes Sphinx, Pillow, and Unchartable on Python 3.11+ (equipment
pack painting). FFmpeg and an audio render are unnecessary.
Download the :download:`complete runnable example <examples/render_components.py>`.
The downloaded script also works with an installed Submediant package; output
is relative to the current working directory, under ``build/docs/components/``.

.. _component-declarations:

Declare settings and signal displays
------------------------------------

Import the declaration types from ``submediant.component_model``. The example
uses these definitions for every skin, changing only the selected painter:

.. literalinclude:: examples/render_components.py
   :language: python
   :start-after: # start-declarations
   :end-before: # end-declarations

``NumericDisplay`` requires an exact ranged value plus a
``NumericControlKind``. ``DisplayElement.value`` must equal ``numeric.text``.
A setting has no signal reference; a waveform, meter, or LED strip must have
one and has no static ``value``. ``ComponentPanel`` holds the elements under
a title; element IDs must be unique within that panel.

For an adjustable parameter, use the range declared by the owning model rather
than inventing a display-only range. ``FixedRange.bind`` accepts display units;
``from_dsp`` converts with the range's ``base_scale``. ``NumericParameter`` binds
a range and control kind once and exposes ``display(value)`` for a setting.
The gallery's synthetic controls deliberately use demonstration ranges.

.. _component-skin-gallery:

Skin gallery
------------

The first nine skins use a shared tabletop panel with the same declarations and
signal. The grand piano preview uses a short performed score. Numeric values are gain .65, fader .35, and frequency 440 Hz.
The signal is a 440 Hz sine at .32 amplitude, sampled at 24 kHz, with a synthetic
history ramp. These are widget specimens, not measurements from a song.

There are **ten named themes backed by eight renderer families**. Navy uses
the Amp renderer with its own palette. A numeric KNOB/SLIDER declaration is a
semantic request: the selected skin and presentation decide whether it appears
as physical hardware or a textual setting. The gallery does not substitute one
skin's knob painter into another.

.. _skin-atomcore:

Atomcore
~~~~~~~~

Import ``ATOMCORE`` from ``submediant.skin_model``. It uses the analog material
and Atomcore renderer. In tabletop mode, numeric settings use the base text
presentation; the compound signal view adds the analog VU visualization.

.. figure:: ../../build/docs/components/skin-atomcore.png
   :alt: Atomcore tabletop panel with text settings, waveform, meter, and LED strips.
   :width: 760px

   Atomcore, tabletop presentation, shared synthetic signal.

.. _skin-led-city:

LED City
~~~~~~~~

Use ``LED_CITY`` for the digital chassis and palette. Its tabletop numeric
settings also use text rather than Guitar-style physical controls.

.. figure:: ../../build/docs/components/skin-led-city.png
   :alt: LED City digital chassis with numeric text and signal displays.
   :width: 760px

   LED City, tabletop presentation, shared synthetic signal.

.. _skin-guitar:

Guitar
~~~~~~

``GUITAR`` draws glossy wood, physical knobs/sliders, and geometric seven-segment
readouts. Its renderer is also the basis of several hardware-oriented families.

.. figure:: ../../build/docs/components/skin-guitar.png
   :alt: Glossy Guitar panel with knob, horizontal slider, numeric display, and signals.
   :width: 760px

   Guitar, tabletop presentation, shared synthetic signal.

.. _skin-diagnostic:

Diagnostic
~~~~~~~~~~

``DIAGNOSTIC`` uses the explicit plain diagram renderer. Its base numeric
settings are textual, keeping the presentation focused on declared data.

.. figure:: ../../build/docs/components/skin-diagnostic.png
   :alt: Plain Diagnostic component panel with text settings and measured signal widgets.
   :width: 760px

   Diagnostic, tabletop presentation, shared synthetic signal.

.. _skin-amp:

Amplifier
~~~~~~~~~

``AMP`` uses textured black hardware, amplifier knobs, and an analog VU display
with a small scope for signal observations in tabletop mode.

.. figure:: ../../build/docs/components/skin-amp.png
   :alt: Black amplifier panel with knobs, slider, VU faces, and LED strips.
   :width: 760px

   Amp, tabletop presentation, shared synthetic signal.

.. _skin-mixer:

Mixer
~~~~~

``MIXER`` uses its dedicated tabletop vertical fader and segmented level meter.
Its compound-layout controls use the inherited painting path instead.

.. figure:: ../../build/docs/components/skin-mixer.png
   :alt: Mixer panel with vertical fader, segmented meter, and amplifier-style controls.
   :width: 760px

   Mixer, tabletop presentation, shared synthetic signal.

.. _skin-drum-machine:

Drum machine
~~~~~~~~~~~~

``DRUM_MACHINE`` paints a horizontal LED_STRIP as an illuminated pad with a
level bar. It is driven by signal amplitude and is not an input button.

.. figure:: ../../build/docs/components/skin-drum-machine.png
   :alt: Drum-machine panel showing an illuminated signal pad and other controls.
   :width: 760px

   Drum machine, tabletop presentation, shared synthetic signal.

.. _skin-bass:

Bass
~~~~

``BASS`` uses a white resin body and the Guitar-family control geometry.

.. figure:: ../../build/docs/components/skin-bass.png
   :alt: White resin Bass panel with knob, slider, readout, and signal displays.
   :width: 760px

   Bass, tabletop presentation, shared synthetic signal.

.. _skin-navy:

Navy
~~~~

``NAVY`` is an Amp-family theme with navy/silver styling. It is used by the
native mallet instruments.

.. figure:: ../../build/docs/components/skin-navy.png
   :alt: Navy and silver Amp-family panel with real hardware widgets.
   :width: 760px

   Navy, tabletop presentation, shared synthetic signal.

.. _skin-piano:

Grand piano
~~~~~~~~~~~

The native grand piano uses the glossy black ``PIANO`` skin. Its LCD follows
the resolved note performance, with one column per key and up to two rows of
upcoming strikes. See :doc:`modeled-piano` for the configuration and audio.

.. figure:: ../../build/docs/components/skin-piano.png
   :alt: Glossy black grand piano equipment panel with three rows of key activity.
   :width: 760px

.. _skin-chrome-pedal:

Chrome pedal
~~~~~~~~~~~~

``CHROME_PEDAL`` is the default for effect pedals. It draws a beveled chrome
enclosure with etched labels and recessed controls. The waveform window
shows the pedal's output. See :doc:`effects-pedals` for the settings, routing,
and five-solo example.

.. figure:: ../../build/docs/components/skin-chrome-pedal.png
   :alt: Beveled chrome panel with engraved labels and recessed controls.
   :width: 760px

   Chrome pedal, tabletop presentation, shared synthetic signal.

.. _component-widgets:

Individual widget recipes
-------------------------

These crops are independently rendered panels, not drawings of hypothetical
widgets. The declaration examples all come from ``make_elements`` above.
Their appearance is skin-specific; the values and signal references stay typed.

.. _widget-knob:

Knob
~~~~

Use ``DisplayKind.SETTING`` with
``NumericDisplay(value, NumericControlKind.KNOB)``. The pointer uses the ranged
value's normalized position. The exact printed value and units come from that
same ranged object, avoiding a second display-only interpretation of the control.

.. figure:: ../../build/docs/components/widget-gain.png
   :alt: Guitar gain knob at .65 with its numeric readout.
   :width: 300px

   Guitar knob, value .65 within [0, 1].

.. _widget-slider:

Slider and mixer fader
~~~~~~~~~~~~~~~~~~~~~~

Use ``NumericControlKind.SLIDER`` with the same setting declaration. Guitar
paints a horizontal slider; Mixer tabletop mode paints a vertical fader. No
separate fader value type is required.

.. figure:: ../../build/docs/components/widget-fader.png
   :alt: Guitar horizontal slider at .35.
   :width: 300px

   Guitar tabletop slider at .35.

.. figure:: ../../build/docs/components/widget-mixer-fader.png
   :alt: Mixer vertical fader at .35 with seven-segment value.
   :width: 260px

   The same declared SLIDER through Mixer tabletop painting.

.. _widget-readout:

Numeric readout
~~~~~~~~~~~~~~~

Use ``NumericControlKind.READOUT`` for a displayed parameter without a knob or
slider. ``RangedInteger(440, 20, 999, unit='Hz')`` supplies the exact value and
units shown here. Readout metadata does not make a parameter adjustable.

.. figure:: ../../build/docs/components/widget-frequency.png
   :alt: Seven-segment 440 Hz frequency readout.
   :width: 300px

   Guitar readout, 440 Hz.

.. _widget-status:

Text setting or status
~~~~~~~~~~~~~~~~~~~~~~

Use ``DisplayElement('status', 'STATUS', DisplayKind.SETTING, value='DEMO / ON')``
without ``numeric`` for text. This is a label/value display, not a toggle.

.. figure:: ../../build/docs/components/widget-status.png
   :alt: Static text setting reading STATUS and DEMO / ON.
   :width: 300px

   Static status text in the Guitar skin.

.. _widget-waveform:

Waveform
~~~~~~~~

Use ``DisplayKind.WAVEFORM`` with a ``SignalRef`` naming an observed output.
The painter receives floating-point signal samples. For this isolated specimen,
``demo_signal`` supplies a known sine; normal performance boards select windows
from the execution result. Never pass WAV container bytes as waveform samples.

.. figure:: ../../build/docs/components/widget-wave.png
   :alt: Waveform display of the known 440 Hz synthetic signal.
   :width: 300px

   Guitar tabletop waveform and its derived level summary.

.. _widget-meter:

Meter
~~~~~

Use ``DisplayKind.METER`` and a real observed ``SignalRef``. The selected skin
computes RMS/peak summaries from the supplied samples. Guitar uses a level bar;
Amp and Mixer have specialized tabletop meter appearances.

.. figure:: ../../build/docs/components/widget-meter.png
   :alt: Guitar signal meter derived from the synthetic sine.
   :width: 300px

   Guitar tabletop meter; the full skin gallery shows the Amp and Mixer variants.

.. _widget-led-strip:

Horizontal LED strip
~~~~~~~~~~~~~~~~~~~~

Use ``DisplayKind.LED_STRIP``. Horizontal is the default orientation. Levels
are derived from the signal rather than a separately authored LED percentage.

.. figure:: ../../build/docs/components/widget-led.png
   :alt: Horizontal green and yellow LED level strip for the synthetic sine.
   :width: 300px

   Guitar tabletop horizontal LED strip.

.. _widget-vertical-led:

Vertical LED strip
~~~~~~~~~~~~~~~~~~

Pass ``orientation=DisplayOrientation.VERTICAL`` to an LED strip declaration.
The skin measures and paints a vertical strip observing the same signal.
Vertical orientation is rejected for the other DisplayKind values.

.. figure:: ../../build/docs/components/widget-vertical-led.png
   :alt: Vertical green and yellow LED strip for the same synthetic signal.
   :width: 180px

   Guitar tabletop vertical LED strip.

.. _widget-drum-pad:

Illuminated drum pad
~~~~~~~~~~~~~~~~~~~~

The DrumMachine renderer's horizontal LED strip looks like a pad. Select
``DRUM_MACHINE`` and use the same LED_STRIP declaration to obtain it.

.. figure:: ../../build/docs/components/widget-drum-pad.png
   :alt: Illuminated drum-machine pad displaying signal level.
   :width: 300px

   Signal-driven pad; it does not accept clicks or schedule percussion events.

.. _widget-range-examples:

Control endpoints and signed values
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The same declared range determines the displayed number and control position.
This image exercises minimum, middle, and maximum values of a signed [-1, 1]
range for both knobs and sliders. Out-of-range or excess-precision parameter
values are rejected, rather than silently changing a control's range to fit.

.. figure:: ../../build/docs/components/widget-control-ranges.png
   :alt: Six Guitar controls showing knob and slider positions at minus one, zero, and one.
   :width: 760px

   Signed controls at -1.00, .00, and 1.00; each uses two decimal places.

.. _buttons-and-switches:

Buttons, switches, and the legacy selector
------------------------------------------

The generic typed component API currently provides READOUT, KNOB, and SLIDER
numeric controls plus the display kinds shown above. It has **no general
button, toggle, switch-state, callback, or click-handling API**. A status label,
drum pad visualization, or decorative chassis footswitch does not supply one.

An existing **legacy analog graph** renderer does draw a five-stop waveform
selector tied to a serialized oscillator's ``op``. This is a separate rendering
path, not a generic NumericControlKind switch. The example's ``legacy_selector``
function calls ``submediant.analog_face.paint_face_analog`` for the five real
oscillator operations; each returned parameter list includes ``op``.

.. figure:: ../../build/docs/components/legacy-waveform-selector.png
   :alt: Five legacy analog oscillator faces with waveform selectors for sine, triangle, square, sawtooth, and noise.
   :width: 760px

   Legacy waveform-selector detents. These reflect serialized node values and
   do not mutate the graph when painted.

To trigger a drum, author a DrumStrike/CymbalStrike in the musical score. To
change a setting, replace its owning definition or parameter binding. A future
interactive button/switch abstraction would require an explicit control/event
contract; the current static rendering API does not define it.

.. _component-presentation:

Standard, compact, and tiny presentation
----------------------------------------

The tabletop images above use ``hardware=True``. Compound panels use
``hardware=False`` and STANDARD, COMPACT, or TINY presentation. These comparisons
use the same gain setting and waveform through the Guitar renderer:

.. figure:: ../../build/docs/components/presentation-standard.png
   :alt: Standard compound Guitar control and signal display with waveform history.
   :width: 600px

   STANDARD compound presentation, including waveform and synthetic level history.

.. figure:: ../../build/docs/components/presentation-compact.png
   :alt: Compact Guitar control and signal value rendered as short numeric summaries.
   :width: 480px

   COMPACT presentation uses compact numeric and signal summaries.

.. figure:: ../../build/docs/components/presentation-tiny.png
   :alt: Tiny Guitar setting and signal rendered as text summaries.
   :width: 480px

   TINY presentation uses text summaries. These are rendering choices, not new DSP.

.. _component-painting:

Bind, measure, and paint
------------------------

The composition root builds the typed skin factory with Config. Painters do not
construct injectors or discover services themselves:

.. literalinclude:: examples/render_components.py
   :language: python
   :start-after: # start-binding
   :end-before: # end-binding

``factory.bind(theme)`` returns the selected definition/renderer pair.
``renderer.measure`` accounts for labels, units, and the chosen presentation.
The example uses those natural sizes in a small gallery-only shelf layout:

.. literalinclude:: examples/render_components.py
   :language: python
   :start-after: # start-painting
   :end-before: # end-painting

After defining the example's imports and functions, render a standalone panel::

   image = paint_panel(skin_factory(), GUITAR, make_elements())
   Path("build").mkdir(exist_ok=True)
   image.save("build/component.png")

In a normal equipment performance, PerformanceLayout/TabletopLayout produces
placements and PerformanceBoard/TabletopBoard dispatches the corresponding
painting calls. Custom equipment declares its panel through the equipment's
``component`` property, returning the complete ComponentDefinition with real
ports and observation paths. Preserve every required display and child; adding
a picture does not create a new signal, exposed port, or DSP node.

Choose a device-specific skin with its typed ``skin`` field, or set a studio
skin/render fallback. Equipment resolves device override, then family skin,
then render fallback, then studio default. A fallback does not replace an
instrument's existing family choice. For a custom palette, use
``dataclasses.replace`` on an existing SkinDefinition and its typed palettes;
for different drawing behavior, override the owning ``get_*_skin_class`` hook
in EquipmentStudioConfig, calling ``super().configure()`` for extra bindings.

Respect the selected renderer's measurements before audio execution. Reject
insufficient space instead of squeezing controls, truncating numeric values,
or overlaying signal regions. Changing only presentation must preserve PCM;
widget images and video are observations of the performance, not its controls.

.. _widget-stereo-level:

Split stereo levels
-------------------

``StereoLevelDisplay`` observes distinct left and right signal references in one
mono-width vertical meter. Both channels use the same fixed dBFS scale and time
window. This specimen uses the declared synthetic sine on left and a separately
attenuated 0.3-times signal on right. Compound compact/tiny text preserves both
values; tabletop hardware retains the measured 48-pixel footprint.

.. image:: ../../build/docs/components/widget-stereo-level.png
   :alt: Two independently measured L/R strips in one mono meter width

Mixer-style sliders retain their existing three-digit numeric values, signs and
decimal points. The narrower skin measures these complete values and wraps labels
instead of rounding settings or removing units.
