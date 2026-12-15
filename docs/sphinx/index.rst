Submediant
==========

Python audio tools for verified Wiggle playback and note-driven performances
in reusable equipment studios.

Generate audio from Python or the CLI
-------------------------------------

See :doc:`python-api` to compose notes and receive a PCM array from an imported
Python program. See :doc:`cli` for audio, video, and album commands. The
:doc:`api` groups the public classes by role; :doc:`documentation-links` lists
stable addresses for articles.

Featured Foley production
-------------------------

:doc:`production-cards/riverbed-resonance` features the official production card.
:doc:`foley` follows the original riverbed film from bottle-and-can resonance
studies to a song with wet-sand rain and a camera-following stereo mix.

Getting started
---------------

Install Python 3.10 or newer, then create a virtual environment from a checkout::

   python3 -m venv .venv
   . .venv/bin/activate
   python -m pip install -e .
   submediant --help

For a complete example, run these commands from the repository root::

   mkdir -p build
   cp tests/fixtures/zigzag-fill.sequence.json build/zigzag-fill.json
   submediant audio build/zigzag-fill.json build/zigzag-fill.wav

See :doc:`runtime-setup` for video dependencies, FFmpeg setup, tests, and the
distinction between local execution and CI.

.. toctree::
   :maxdepth: 2

   runtime-setup
   cli
   python-api
   component-rendering
   effects-pedals
   modeled-piano
   modeled-rooms
   foley
   production-projects
   production-cards/index
   api
   luthier
   luthier-api
   luthier-configurations
   luthier-parameters
   luthier-performances
   luthier-inventory
   documentation-links
   contributing

Source
------

Browse the `source repository <https://github.com/rl337/submediant>`_ for
architecture notes, requirements, and research guides.

Copyright 2026 Richard Lee.
