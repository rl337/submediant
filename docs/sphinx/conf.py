"""Public API documentation; research and acquired sources are not published."""
from importlib.metadata import version as package_version

project = "Submediant"
author = "Richard Lee"
copyright = "2026 Richard Lee"
release = package_version("submediant")
extensions = ["sphinx.ext.autodoc", "sphinx.ext.doctest", "sphinx.ext.napoleon", "sphinx.ext.githubpages"]
html_theme = "alabaster"
html_logo = "../assets/submediant-logo.png"
html_theme_options = {"logo_name": False}
html_title = "Submediant documentation"
autodoc_typehints = "description"
autodoc_member_order = "bysource"

html_baseurl = "https://rl337.org/submediant/"
