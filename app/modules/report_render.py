"""How the export calls Quarto to render report.qmd: the command and how long it may take (no Shiny).

The release (portable zip, uv way, container image) ships its own LaTeX for the PDF form of the report (D-1091) and tells the app where it is with the environment
variable SPARMVET_TINYTEX (set by release/tinytex_install.py at the start). With it Quarto is told not to install TeX packages by itself: the tree is complete and
may be read-only, there may be no internet, and an install from the internet would make the PDF depend on what a server serves that day. A package that is missing then
stops the render with an error that names it, which the export shows. Without the variable (a developer's own Quarto and TeX) nothing is added.

The PDF of a recipe with many plots takes minutes on a slow computer (the demo recipe: about 1.5 minutes on a fast one), so its limit is longer than the others.
"""
from __future__ import annotations

from typing import List, Mapping

# @deps
# provides: function:render_command, function:render_timeout
# consumed_by: app/handlers/export_handlers.py, app/tests/test_report_render.py
# doc: .claude/design/export_specification.md
# @end_deps

TINYTEX_ENV = "SPARMVET_TINYTEX"
NO_AUTO_INSTALL = "latex-auto-install:false"
DEFAULT_TIMEOUT_SECONDS = 120
PDF_TIMEOUT_SECONDS = 900


def render_command(qmd_path: str, out_ext: str, env: Mapping[str, str]) -> List[str]:
    """The `quarto render` command for report.qmd in the format `out_ext` (html, pdf or docx)."""
    command = ["quarto", "render", qmd_path, "--no-execute", "--to", out_ext, "--output", f"report.{out_ext}"]
    if out_ext == "pdf" and env.get(TINYTEX_ENV):
        command += ["-M", NO_AUTO_INSTALL]
    return command


def render_timeout(out_ext: str) -> int:
    """Seconds Quarto may take for the format `out_ext`."""
    return PDF_TIMEOUT_SECONDS if out_ext == "pdf" else DEFAULT_TIMEOUT_SECONDS
