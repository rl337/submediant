Building the documentation
==========================

Use Python 3.12 for the documentation toolchain. From the repository root, install the documentation dependencies and build::

   python -m pip install '.[docs]'
   python -m sphinx -W --keep-going -b html docs/sphinx build/docs/html

Open ``build/docs/html/index.html`` in a browser. Generated HTML stays under the
ignored ``build/`` directory.

API documentation follows the package's explicit exports and their docstrings.
Add or improve docstrings alongside code changes. This site uses a dedicated
source directory so local research reports and acquired source collections are
not automatically included in the published documentation.

Pull requests build the site without deploying. Successful builds on ``main``
publish through the GitHub Pages environment. The workflow can also be run
manually on ``main``. GitHub Pages must use GitHub Actions as its publishing
source in repository settings.

The repository can remain private. For a private personal repository, GitHub
Pages requires GitHub Pro. The published site is public, so only the dedicated
Sphinx sources and generated API documentation are uploaded. Implementation
source-code pages are not generated.
