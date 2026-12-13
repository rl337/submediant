.. _foley-work:

Procedural Foley: from bodies to a film
=======================================

Submediant's ongoing Foley work explores how reusable bodies, materials and
interactions can produce game effects and musical instruments. Luthier studies
separate physical estimates from authored sound-design choices, then retain
resolved timing and parameters so a production can be reproduced.

.. _riverbed-production:

Featured production: Riverbed Resonance
----------------------------------------

An open field along a riverbed becomes an ensemble. Scattered drips find a sad
D-minor melody, tins grow into angry percussion, the melody returns, and the
final twenty seconds dissolve into scarce sounds. Quiet rain on wet sand follows
the intensity arc. The original 3:36 production is by Richard Lee; Waxworks
produced the film and Submediant produced the procedural sound.

.. figure:: _static/foley/riverbed.png
   :alt: Four percussion tins on supports beside a rainy riverbed.
   :width: 960px

   The percussion cluster in the Waxworks film. Still: Richard Lee,
   CC BY 4.0; see the :download:`artwork credit <_static/foley/riverbed-credit.txt>`.

Thirty containers provide eighteen struck-glass voices, four tin percussion
voices and eight wind bottles. The score retains 1,094 vessel impacts, 5,299
wet-sand rain contacts and 78 wind envelopes. The frozen score
retains its historical title, *Cave of Small Hours*; the finished production is
*Riverbed Resonance* and the scene and spatial mix are outdoors.

.. _foley-reproduction:

Reproduce the production
------------------------

See the :doc:`production card <production-cards/riverbed-resonance>` for inline
audio, attempted experiments, measured plots and video-credit QR assets.

The `original Foley example <https://github.com/rl337/submediant/tree/main/examples/foley/riverbed>`_
contains the resolved composition, camera path, object placements, contacts and
portable renderer. From a checkout with Submediant installed::

   python examples/foley/riverbed/render.py --validate-only
   python examples/foley/riverbed/render.py --output build/music/riverbed-example/v1 --start 84 --seconds 12

The renderer writes the full 216-second stereo 48 kHz/24-bit master, five stems,
a PCM16 audition and an optional excerpt. It synthesizes the full work before
cropping, preserving continuous wind noise, filter state and tails. Outputs go
under ignored ``build/``; no private Waxworks checkout or prior render is needed.

The camera-following edition keeps the original source performance and contact
times while changing left/right balance and distance throughout each sound.
Quiet outdoor reflection taps replace the earlier cave tail. The supplied
sidecar binds sounds to object IDs at exact sample times; it does not claim a
general Waxworks animation importer.

.. _foley-modeling-limits:

What this example establishes
-----------------------------

The bottle-and-can studies distinguish body resonances from excitation and air
cavities. The liquid matrix retains density, viscosity, surface tension,
temperature and actual fill volume. Current fill previews change air volume;
they do not solve liquid-loaded walls, viscosity damping or slosh. Struck-glass
pitches and wind harmonic arrangements in the song are authored musical
voicings. Rain on wet sand is a muffled filtered-noise contact hypothesis.

The stereo model uses the actual film camera and source positions, equal-power
panning and a softened distance law with an artistic audibility floor. It has no
Doppler, arrival delay, HRTF or terrain occlusion. Reflection taps are an authored
outdoor effect, not calibrated riverbed acoustics.

The shared provenance retains the accepted film and source hashes, historical
synchronization results and the promoted source-plan identity. The example
checks regenerated source hashes, decoded stem reconstruction and export
headroom. Historical film validation is distinguished from checks available
without the movie. Exact audio identity was verified in the recorded reference
runtime; cross-platform floating-point identity is not guaranteed.

Read the `production and research guide <https://github.com/rl337/submediant/blob/main/docs/guides/foley-riverbed-production.md>`_
for the progression from resonance studies to this production and the remaining
mechanisms to investigate.
