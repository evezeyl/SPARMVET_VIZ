"""The controls of the Export panel reach the files of the bundle (item 402): the choices are clicked on the screen and the downloaded zip is read.

The meaning of each control is in `test_export_figure_settings.py` (headless, every value); here one choice of values per download proves that the screen sends them.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python assets/scripts/run_capped.py -- ./.venv/bin/python -m pytest app/tests/test_export_figure_settings_browser.py -q
"""
from __future__ import annotations

import io
import re
import zipfile
from pathlib import Path

import pytest
from PIL import Image
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.tests.browser_view import open_export_panel
from app.tests.conftest import shiny_app  # noqa: F401
from app.tests.test_export_figure_settings import _pdf_size_points, _svg_size_points
from app.tests.test_shiny_smoke import _load_data_analysis_recipe, _wait_shiny

# (quality, plot format, width, height, report format, label): each download differs from the one before in every control
CHOICES = [
    ("publication", "png", "6", "4", "docx", "Ola Test"),
    ("web", "pdf", "7", "3", "html", "second"),
    ("web", "svg", "5", "6", "pdf", "third"),
]


@pytest.fixture(scope="module")
def loaded(page: Page, shiny_app: ShinyAppProc):
    _load_data_analysis_recipe(page, shiny_app.url)
    open_export_panel(page)
    return page


def _choose_and_download(page: Page, preset, fmt, width, height, report, label):
    page.locator(f"#export_preset input[value='{preset}']").check()
    page.locator(f"#export_plot_format input[value='{fmt}']").check()
    page.locator(f"#export_report_format input[value='{report}']").check()
    for field, value in (("export_plot_width", width), ("export_plot_height", height), ("export_user_name", label)):
        box = page.locator(f"#{field}")
        box.fill(value)
        box.press("Tab")
    _wait_shiny(page)
    button = page.locator("#export_bundle_download")
    expect(button).to_be_enabled(timeout=60_000)
    with page.expect_download(timeout=600_000) as info:
        button.click()
    download = info.value
    return download.suggested_filename, zipfile.ZipFile(io.BytesIO(Path(download.path()).read_bytes()))


@pytest.mark.parametrize("preset,fmt,width,height,report,label", CHOICES)
def test_the_choices_on_the_screen_are_the_files_of_the_bundle(loaded, preset, fmt, width, height, report, label):
    filename, z = _choose_and_download(loaded, preset, fmt, width, height, report, label)
    names = z.namelist()
    assert not any(n.endswith("EXPORT_NOT_CREATED.txt") for n in names), names

    safe = label.replace(" ", "_")
    assert re.fullmatch(rf"\d{{8}}_\d{{6}}_{safe}_results\.zip", filename), filename
    tops = {n.split("/")[0] for n in names}
    assert len(tops) == 1 and next(iter(tops)).endswith("_" + safe), tops

    pictures = [n for n in names if re.search(r"/plots/[^/]+\.(png|svg|pdf)$", n)]
    assert pictures and {n.rsplit(".", 1)[1] for n in pictures} == {fmt}, pictures
    w, h = float(width), float(height)
    for name in pictures:
        data = z.read(name)
        if fmt == "png":
            dpi = 600 if preset == "publication" else 300
            assert Image.open(io.BytesIO(data)).size == (int(w * dpi), int(h * dpi)), name
        else:
            size = _svg_size_points(data) if fmt == "svg" else _pdf_size_points(data)
            assert size == (w * 72, h * 72), name

    rendered = {n.rsplit("/", 1)[1] for n in names if re.search(r"/report\.(html|pdf|docx)$", n)}
    failed = [z.read(n).decode() for n in names if n.endswith("report_RENDER_FAILED.txt")]
    assert rendered == {f"report.{report}"}, failed


def test_pdf_figures_with_an_html_report_say_that_the_report_shows_png_copies(loaded):
    line = loaded.get_by_text("An HTML report shows PNG copies of the figures, not the PDF files.")
    for plot, report, said in (("pdf", "html", True), ("png", "html", False), ("pdf", "pdf", False), ("pdf", "docx", False)):
        loaded.locator(f"#export_plot_format input[value='{plot}']").check()
        loaded.locator(f"#export_report_format input[value='{report}']").check()
        if said:
            expect(line).to_be_visible()
        else:
            expect(line).to_be_hidden()
        docx_line = loaded.get_by_text("A DOCX report shows SVG copies of the figures, not the PDF files.")
        if (plot, report) == ("pdf", "docx"):
            expect(docx_line).to_be_visible()
        else:
            expect(docx_line).to_be_hidden()
