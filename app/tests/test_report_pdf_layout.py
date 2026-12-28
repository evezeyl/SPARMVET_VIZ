"""The PDF form of the export report keeps every line inside the page (layout only; the content is not changed).

A real export (the harness of `test_export_audited_tables`, with an audit step) gives `report.qmd` and the layout filter beside it; a very long hash, a long
path and a wide table row are added to it; Quarto renders the PDF; the words of the PDF may not run past the page width. The test is skipped, with its reason,
when Quarto or a LaTeX engine is not installed.

Mutation index (seen failing): MUTATION P1 the filter is not applied (remove `filters:` from the pdf block) -> a hash runs off the page.

Run: PYTHONPATH=.:$(ls -d libs/*/src | tr '\\n' ':') ./.venv/bin/python -m pytest app/tests/test_report_pdf_layout.py -q
"""
import io
import re
import shutil
import subprocess
import zipfile

import pytest

from app.modules.program_run import run_group
from app.tests.test_export_report_texts import RENDER_TIMEOUT_SECONDS
from app.modules.report_pdf_layout import REPORT_PDF_FILTER_NAME
from app.modules.report_theme import REPORT_THEME_NAME
from app.tests.audit_export_harness import FLAGS, audit_kwargs
from app.tests.test_export_unread_tables import Wide
from app.tests.test_export_download_path import _download_function, _run
from app.tests.program_said import said

def step(place, reason):
    """A row filter on the column `group` of the export world `Wide`."""
    from app.modules.session_manager import make_audit_step
    return make_audit_step("filter_row", {"column": "group", "op": "eq", "value": "A", "dtype": "String", "na": "remove"}, reason=reason, place=place, started_from="subtab_p")


LONG_HASH = "ab" * 64
LONG_PATH = "/home/user/a_very_long_folder_name/another_long_folder_name/yet_another_long_folder_name/the_file_with_a_long_name_of_data.tsv"


@pytest.mark.skipif(not shutil.which("quarto") or not (shutil.which("lualatex") or shutil.which("xelatex")) or not shutil.which("pdftotext"),
                    reason="the PDF test needs Quarto, a LaTeX engine (lualatex or xelatex) and pdftotext")
def test_the_pdf_report_has_no_line_past_the_page_width(tmp_path, monkeypatch):
    world = Wide(tmp_path / "w")
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    nodes = [step("T1:T", reason="a long reason " * 12)]
    yielded = _run(_download_function(world, view, [], monkeypatch, flags=FLAGS, extra_values={"export_report_format": "pdf"},
                                      **audit_kwargs(world, nodes, in_audit=True)))
    archive = zipfile.ZipFile(io.BytesIO(yielded[0]))
    names = {n.split("/", 1)[-1]: n for n in archive.namelist()}
    assert REPORT_PDF_FILTER_NAME in names, "the filter travels with report.qmd so that a local render gives the same PDF"
    work = tmp_path / "render"
    (work / "_render").mkdir(parents=True)
    for plot in (n for n in archive.namelist() if "/plots/" in n and n.endswith(".png")):
        (work / "_render" / plot.rsplit("/", 1)[-1]).write_bytes(archive.read(plot))
    (work / REPORT_PDF_FILTER_NAME).write_bytes(archive.read(names[REPORT_PDF_FILTER_NAME]))
    (work / REPORT_THEME_NAME).write_bytes(archive.read(names[REPORT_THEME_NAME]))
    qmd = archive.read(names["report.qmd"]).decode("utf-8")
    qmd += (f"\n\n## Long things\n\nThe sha256 is {LONG_HASH} and the file is {LONG_PATH} and `{LONG_HASH}` in code.\n\n"
            "| Step | Written at | Action | Details | Justification | Plots built from it |\n"
            "|--|--------|-------|---------------|---------------|--------|\n"
            f"| 1 | {LONG_PATH} | `{LONG_HASH}` | {LONG_HASH} | {LONG_HASH} | {LONG_PATH} |\n")
    (work / "report.qmd").write_text(qmd, encoding="utf-8")
    monkeypatch.undo()
    result = run_group(["quarto", "render", "report.qmd", "--no-execute", "--to", "pdf"], cwd=work, encoding="utf-8", timeout=RENDER_TIMEOUT_SECONDS)
    assert (work / "report.pdf").exists(), said(result)
    subprocess.run(["pdftotext", "-bbox", "report.pdf", "bbox.html"], cwd=work, check=True)
    width, past = None, []
    for line in (work / "bbox.html").read_text(encoding="utf-8").splitlines():
        page = re.search(r'<page width="([\d.]+)"', line)
        if page:
            width = float(page.group(1))
        word = re.search(r'xMax="([\d.]+)"[^>]*>(.*)</word>', line)
        if word and float(word.group(1)) > width - 36:   # the margin is 2 cm (57 pt); 36 pt leaves room for the rounding
            past.append(word.group(2)[:40])
    assert not past, f"words past the right margin: {past[:5]}"


def test_the_front_matter_names_the_filter_that_the_bundle_carries():
    from app.handlers import export_handlers
    source = open(export_handlers.__file__, encoding="utf-8").read()
    assert f"filters: [{REPORT_PDF_FILTER_NAME}]" in source
