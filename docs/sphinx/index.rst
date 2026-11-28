Submediant
==========

Python audio tools for verified Wiggle playback and note-driven performances
in reusable equipment studios.

Getting started
---------------

Install Python 3.10 or newer, then install the package from a checkout::

   python -m pip install .
   submediant --help

For a complete example, run these commands from the repository root::

   mkdir -p build
   gzip -dc tests/fixtures/black-canal.sequence.json.gz > build/black-canal.json
   submediant audio build/black-canal.json build/black-canal.wav

Video rendering additionally requires the ``video`` extra and FFmpeg on PATH.

.. toctree::
   :maxdepth: 2

   api
   contributing

Source
------

Browse the `source repository <https://github.com/rl337/submediant>`_ for
architecture notes, requirements, and research guides.

Copyright 2026 Richard Lee.
