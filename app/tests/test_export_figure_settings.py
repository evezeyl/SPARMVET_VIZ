"""The Export panel's figure settings change the FILES of the bundle (item 402; `.claude/design/export_specification.md` section 2).

The real download generator (`export_bundle_download`) runs headless on a tiny recipe (the harness of `test_export_download_path.py`); the pictures of the bundle
are read back: PNG pixel size and resolution, the page size of SVG and PDF, the report format asked of Quarto and the file in the bundle, the label of the bundle folder.
That the controls of the screen reach the download is `test_export_figure_settings_browser.py`.

Meaning read (PROVISIONAL where the design says so): the plot size is in inches, "Web" is 300 dpi and "Publication" 600 dpi; SVG and PDF are resolution-independent, so
the quality changes their page size not at all.

Run: PYTHONPATH=. ./.venv/bin/python assets/scripts/run_capped.py -- ./.venv/bin/python -m pytest app/tests/test_export_figure_settings.py -q
"""
from __future__ import annotations

import io
import re
import subprocess
import zipfile
import xml.etree.ElementTree as ET

import pytest
from PIL import Image

from app.handlers import export_handlers
from app.tests.test_cache_chain import World
from app.tests.test_export_download_path import _download_function, _run
from utils.table_keys import clear_data_analysis_recipe_cache

# the panel values that the tests change one at a time
BASE = {"export_preset": "web", "export_plot_format": "png", "export_report_format": "html", "export_plot_width": 8, "export_plot_height": 5}


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def _export(tmp_path, monkeypatch, *, rendered=(), on_render=None, **values):
    """(zip, [the formats asked of Quarto]); `rendered`: the report formats that the stubbed Quarto "writes" (a small file of that name); `on_render`: called with the folder Quarto is run in."""
    world = World(tmp_path)
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    function = _download_function(world, view, [], monkeypatch, extra_values={**BASE, **values})
    asked: list[str] = []

    def quarto(args, *a, cwd=None, **k):
        to = args[list(args).index("--to") + 1]
        asked.append(to)
        if on_render:
            on_render(__import__("pathlib").Path(cwd))
        if to in rendered:
            (__import__("pathlib").Path(cwd) / f"report.{to}").write_bytes(f"rendered {to}".encode())
        return subprocess.CompletedProcess(args, 0, "", "")

    monkeypatch.setattr(export_handlers, "run_group", quarto)
    yielded = _run(function)
    assert len(yielded) == 1
    z = zipfile.ZipFile(io.BytesIO(yielded[0]))
    assert "EXPORT_NOT_CREATED.txt" not in z.namelist()
    return z, asked


def _pictures(z) -> dict:
    """{extension: bytes} of the one plot of the bundle (`<table>/plots/p.<ext>`)."""
    return {n.rsplit(".", 1)[1]: z.read(n) for n in z.namelist() if re.search(r"/plots/p\.\w+$", n)}


def _png_size(data: bytes) -> tuple:
    return Image.open(io.BytesIO(data)).size


def _svg_size_points(data: bytes) -> tuple:
    root = ET.fromstring(data)
    return tuple(float(re.fullmatch(r"([0-9.]+)pt", root.attrib[k]).group(1)) for k in ("width", "height"))


def _pdf_size_points(data: bytes) -> tuple:
    boxes = re.findall(rb"/MediaBox\s*\[\s*0\s+0\s+([0-9.]+)\s+([0-9.]+)\s*\]", data)
    assert len(set(boxes)) == 1, boxes
    return float(boxes[0][0]), float(boxes[0][1])


@pytest.mark.parametrize("preset,dpi", [("web", 300), ("publication", 600)])
def test_quality_sets_the_pixels_of_the_png(tmp_path, monkeypatch, preset, dpi):
    z, _ = _export(tmp_path, monkeypatch, export_preset=preset)
    pictures = _pictures(z)
    assert set(pictures) == {"png"}
    assert _png_size(pictures["png"]) == (8 * dpi, 5 * dpi)


@pytest.mark.parametrize("width,height", [(6, 5), (8, 7), (4.5, 3)])
def test_width_and_height_change_the_png_each_on_its_own(tmp_path, monkeypatch, width, height):
    """Against the base of 8 x 5 at 300 dpi: the changed side changes, the other stays."""
    z, _ = _export(tmp_path, monkeypatch, export_plot_width=width, export_plot_height=height)
    assert _png_size(_pictures(z)["png"]) == (int(width * 300), int(height * 300))


@pytest.mark.parametrize("fmt,size", [("svg", _svg_size_points), ("pdf", _pdf_size_points)])
@pytest.mark.parametrize("preset,width,height", [("web", 8, 5), ("publication", 8, 5), ("web", 6, 5), ("web", 8, 7)])
def test_the_vector_formats_have_the_page_of_the_panel_whatever_the_quality(tmp_path, monkeypatch, fmt, size, preset, width, height):
    z, _ = _export(tmp_path, monkeypatch, export_plot_format=fmt, export_plot_width=width, export_plot_height=height, export_preset=preset)
    pictures = _pictures(z)
    assert set(pictures) == {fmt}, "only the chosen format is in the folder of the plots"
    assert size(pictures[fmt]) == (width * 72, height * 72)


@pytest.mark.parametrize("fmt,magic", [("png", b"\x89PNG"), ("svg", b"<"), ("pdf", b"%PDF")])
def test_the_plot_format_is_the_format_of_the_file(tmp_path, monkeypatch, fmt, magic):
    z, _ = _export(tmp_path, monkeypatch, export_plot_format=fmt)
    pictures = _pictures(z)
    assert set(pictures) == {fmt} and pictures[fmt].startswith(magic)


@pytest.mark.parametrize("fmt", ["html", "pdf", "docx"])
def test_the_report_format_is_asked_of_quarto_and_put_in_the_bundle(tmp_path, monkeypatch, fmt):
    z, asked = _export(tmp_path, monkeypatch, export_report_format=fmt, rendered=("html", "pdf", "docx"))
    assert asked == [fmt]
    reports = {n.rsplit("/", 1)[1] for n in z.namelist() if re.search(r"/report\.(html|pdf|docx)$", n)}
    assert reports == {f"report.{fmt}"}
    assert z.read(next(n for n in z.namelist() if n.endswith(f"/report.{fmt}"))) == f"rendered {fmt}".encode()


@pytest.mark.parametrize("plot_fmt,report_fmt", [("svg", "pdf"), ("pdf", "html")], ids=["SVG plots, PDF report", "PDF plots, HTML report"])
@pytest.mark.parametrize("preset,width,height", [("web", 8, 5), ("publication", 8, 5), ("web", 6, 5), ("web", 8, 7)])
def test_the_png_made_for_the_report_has_the_size_and_quality_of_the_panel(tmp_path, monkeypatch, plot_fmt, report_fmt, preset, width, height):
    """The report cannot show the chosen format, so a PNG of its own is made for it (it is not in the zip: it is read from the folder Quarto renders in)."""
    which = __import__("shutil").which
    monkeypatch.setattr("shutil.which", lambda name, *a, **k: None if name == "rsvg-convert" else which(name, *a, **k))     # with it a PDF report takes SVG
    for_report: list[bytes] = []
    _export(tmp_path, monkeypatch, export_plot_format=plot_fmt, export_report_format=report_fmt, export_preset=preset,
            export_plot_width=width, export_plot_height=height, on_render=lambda folder: for_report.extend(f.read_bytes() for f in folder.rglob("p.png")))
    dpi = 300 if preset == "web" else 600
    assert len(for_report) == 1
    picture = Image.open(io.BytesIO(for_report[0]))
    assert picture.size == (width * dpi, height * dpi) and tuple(round(v) for v in picture.info["dpi"]) == (dpi, dpi)


@pytest.mark.parametrize("label,expected", [("Ola Test", "Ola_Test"), ("second", "second"), ("", "user")])
def test_the_label_is_the_end_of_the_name_of_the_bundle_folder(tmp_path, monkeypatch, label, expected):
    z, _ = _export(tmp_path, monkeypatch, export_user_name=label)
    tops = {n.split("/")[0] for n in z.namelist()}
    assert len(tops) == 1
    assert re.fullmatch(rf"\d{{8}}_\d{{6}}_{expected}", next(iter(tops))), tops


@pytest.mark.parametrize("preset,dpi", [("web", 300), ("publication", 600)])
def test_the_png_says_its_resolution_and_carries_the_provenance(tmp_path, monkeypatch, preset, dpi):
    z, _ = _export(tmp_path, monkeypatch, export_preset=preset)
    picture = Image.open(io.BytesIO(_pictures(z)["png"]))
    recorded = picture.info.get("dpi")
    assert recorded is not None and tuple(round(v) for v in recorded) == (dpi, dpi)
    assert picture.text.get("sparmvet:plot_id") and picture.text.get("sparmvet:data_analysis_recipe_id")
    assert "Software" in picture.text                                       # what the drawing library had written is kept
    picture.load()                                                           # the chunks are well formed: the pixels still read
