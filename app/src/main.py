# engine: python-plotnine (chooses the matplotlib backend the app draws with)
# @deps
# provides: app (Shiny App instance, entry point), docs_available (bool flag for conditional docs link)
# consumes: matplotlib (the backend), shiny, app.src.ui, app.src.server, app.src.bootloader, app.modules.page_connection
# consumed_by: Shiny runner (uvicorn/shiny run), __main__, help modal handlers
# @end_deps
# app/src/app.py
from pathlib import Path

import matplotlib

# One fixed backend for every figure of the app, before anything draws: the variable MPLBACKEND or a `matplotlibrc` of the computer must not
# change a figure (ADR-090), and another backend measures the text with another renderer. A saved .svg or .pdf file is unchanged by this:
# matplotlib chooses the writer of a saved file by its format.
matplotlib.use("agg")

from shiny import App
from app.modules.page_connection import keep_pages_connected
from app.src.bootloader import bootloader
from app.src.ui import app_ui
from app.src.server import server

# Vendored static assets (JS/CSS) served locally — no CDN dependency (air-gap safe).
# www/ contains: vendor/{bootstrap-icons} at pinned versions.
_www = Path(__file__).parent / "www"

# ADR-096: Conditional docs bundling. Pre-deployment: `quarto render docs/` writes
# docs/_site/ (project.output-dir in docs/_quarto.yml). When present, it's mounted as
# static content at /docs/ and the "Full Documentation" link in sidebar_nav_ui (gated
# on docs_available) opens /docs/index.html in a new tab. A deployment that skips the
# render simply shows no link — fails closed, never a broken link.
_docs_site = Path(__file__).parent.parent.parent / "docs" / "_site"
docs_available = _docs_site.exists()

_static_assets = {"/": _www}
if docs_available:
    _static_assets["/docs"] = _docs_site

app = App(app_ui, server, static_assets=_static_assets)
keep_pages_connected(app)   # a long opening must not cost the page its connection, whatever command started the app

if __name__ == "__main__":
    # Internal execution hook
    import os
    import sys
    print("--- SPARMVET DASHBOARD INITIALIZED ---")
    print("Mode: pipeline")
    print(f"Python interpreter running the app: {sys.executable}")
    if docs_available:
        print("✅ Documentation available at /docs/")
    else:
        print("ℹ️  Documentation not bundled (run 'quarto render docs/' before deployment)")
