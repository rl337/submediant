Installation and runtime
========================

Run these commands from a checkout of the repository. Python 3.10 or newer is
required for Submediant; use Python 3.12 when building this documentation.

Local Python environment
------------------------

Create and activate a virtual environment before installing the package::

   python3 -m venv .venv
   . .venv/bin/activate
   python -m pip install -e .
   python -m submediant --help

The base installation includes NumPy, SciPy, and pyiv. Audio rendering to WAV
does not require Pillow or FFmpeg. Keep generated audio, video, and reports
under the ignored ``build/`` directory.

Video rendering
---------------

Install Pillow through the video extra::

   python -m pip install -e '.[video]'

Install FFmpeg separately in the environment that runs Python. On macOS with
Homebrew::

   brew install ffmpeg

On Debian or Ubuntu::

   sudo apt-get update
   sudo apt-get install ffmpeg fonts-dejavu-core

Check that Python can find the executable, then inspect its encoders::

   python -c "import shutil; print(shutil.which('ffmpeg'))"
   ffmpeg -hide_banner -encoders

The first command must print an executable path rather than ``None``. Full-song
video requires both ``libx264`` and ``alac`` encoders. Submediant invokes the
executable named ``ffmpeg`` through PATH; installing the video extra alone does
not supply it.

For example, render an excerpt from the distributable fixture::

   mkdir -p build
   gzip -dc tests/fixtures/black-canal.sequence.json.gz > build/black-canal.json
   python -m submediant video build/black-canal.json build/black-canal.mp4 --duration 2

The historical macOS full-song validation used a local FFmpeg binary supplied
by ``imageio-ffmpeg``. That package is outside Submediant's declared dependencies,
and Submediant does not automatically discover its bundled binary. An existing
bundled binary must be exposed as ``ffmpeg`` on PATH, or replaced by a separate
FFmpeg installation.

Research and tests
------------------

Reference-audio analysis uses the optional research extra::

   python -m pip install -e '.[research]'

For the test environment used by CI, install both extras and make FFmpeg
available before running the suite::

   python -m pip install -e '.[video,research]'
   python -m unittest discover -s tests -v

Docker and CI
-------------

The current repository provides no Dockerfile, Compose service, or container
launcher. The documented runtime uses a local Python virtual environment.
The inherited Docker workflow guidance and ``.dockerignore`` do not supply a
container runtime for Submediant.

The Python conformance workflow runs on a GitHub-hosted Ubuntu runner. It
installs FFmpeg with ``apt-get``, installs ``.[video,research]``, and runs the
unit tests. The documentation workflow uses Python 3.12 and ``.[docs]`` to
build Sphinx HTML and render the component gallery with Pillow. It does not
need FFmpeg or the video extra.
