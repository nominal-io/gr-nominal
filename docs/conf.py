"""Sphinx config for the Nominal Sink docs."""

from nominal_sphinx_theme import theme_options

project = "Nominal Sink for GNU Radio"
copyright = "Nominal, Inc."

extensions = [
    "myst_parser",
    "sphinx.ext.intersphinx",
    "sphinx_copybutton",
    "sphinx_design",
    "nominal_sphinx_theme",
]

exclude_patterns = [".venv"]

myst_heading_anchors = 3
myst_enable_extensions = ["colon_fence", "deflist", "attrs_inline", "attrs_block"]

intersphinx_mapping = {"nominal": ("https://nominal-io.github.io/nominal-client", None)}

html_theme = "shibuya"
nominal_hub_url = "https://dev.nominal.io/"
html_title = "Nominal Sink for GNU Radio"
html_copy_source = False
html_show_sourcelink = False
html_sidebars = {"**": ["sidebars/localtoc.html"]}
html_theme_options = theme_options(
    toctree_maxdepth=1,
    nav_links=[{"title": "Guides", "url": "index"}],
)
