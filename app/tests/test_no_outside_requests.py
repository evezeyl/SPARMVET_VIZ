"""The exported report and the documentation ask no other computer for anything (ADR-071 rule 1).

The finder (`outside_addresses`) is tried on pages that hold an outside address, then run on what is really written: report.html
rendered from the report.qmd of an export, and every page and style sheet of the documentation rendered from `docs/`.
The two render tests need Quarto; without it they are SKIPPED with the reason "NOT CHECKED".

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_no_outside_requests.py -q
"""
import base64
import os
import re
import shutil
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from app.modules.report_theme import REPORT_THEME, REPORT_THEME_NAME
from app.tests.outside_addresses import in_css, in_html
from app.modules.program_run import run_group
from app.tests.test_audit_steps_table import _export, _written
from app.tests.program_said import said

ROOT = Path(__file__).resolve().parents[2]
NEEDS_QUARTO = pytest.mark.skipif(not shutil.which("quarto"), reason="NOT CHECKED: Quarto is not installed, so no page was rendered and searched")
AWAY = "https://elsewhere.example/x"
AXE = "https://cdn.skypack.dev/pin/axe-core@v4.10.3-aVOFXWsJaCpVrtv89pCa/mode=imports,min/optimized/axe-core.js"
SHEET = base64.b64encode(f"@import url('{AWAY}');".encode()).decode()
INCLUDE = re.compile(r"""^[ \t]*\{\{<\s*include\s+["']?(.+?)["']?\s*>\}\}[ \t]*$""", re.MULTILINE)


def included_files(docs: Path) -> set[Path]:
    """Every file a page of `docs` includes, includes of includes too; a file that does not exist fails with its name.

    As Quarto 1.8 does it: an include in an included file is read from the folder of the page, and "/" is `docs` itself."""
    found: set[Path] = set()
    pages = [p for p in sorted(docs.rglob("*")) if p.suffix in (".qmd", ".md") and not p.name.startswith("_")
             and not {"_site", ".quarto", "_freeze"} & set(p.relative_to(docs).parts)]
    for page in pages:
        to_read, seen = [page], set()
        while to_read:
            source = to_read.pop()
            for name in INCLUDE.findall(source.read_text(encoding="utf-8")):
                base = docs if name.startswith("/") else page.parent
                target = Path(os.path.normpath(base / name.lstrip("/")))
                assert target.is_file(), f"{source} includes {name}, which does not exist ({target})"
                if target not in seen:
                    seen.add(target)
                    to_read.append(target)
        found |= seen
    return found


def copy_of_the_documentation(root: Path, copy: Path) -> None:
    """Copy `docs/` of `root` into `copy`, with every file outside it that a page includes, and nothing else."""
    docs = root / "docs"
    shutil.copytree(docs, copy / "docs", ignore=shutil.ignore_patterns("_site", ".quarto", "_freeze"))
    for target in included_files(docs):
        if not target.is_relative_to(docs):
            assert target.is_relative_to(root), f"a page includes a file outside the project: {target}"
            (copy / target.relative_to(root)).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(target, copy / target.relative_to(root))


def _project(tmp_path: Path, files: dict[str, str]) -> Path:
    for name, text in files.items():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(text, encoding="utf-8")
    return tmp_path


def test_the_copy_holds_what_the_pages_include_and_nothing_else(tmp_path):
    root = _project(tmp_path / "root", {
        "docs/sub/page.qmd": "```python\n{{< include ../../libs/a/code.py >}}\n```\n  {{< include _part.md >}}\n{{< include '/top.md' >}}\n",
        "docs/sub/_part.md": "{{< include ../../other/nested.yaml >}}\n",
        "docs/top.md": "Write `{{< include path/to/script.py >}}` on a line of its own.\n",
        "docs/_site/old.qmd": "{{< include gone.md >}}\n",
        "libs/a/code.py": "x = 1\n",
        "libs/a/not_included.py": "x = 2\n",
        "other/nested.yaml": "a: 1\n",
    })
    copy_of_the_documentation(root, tmp_path / "copy")
    outside = {str(p.relative_to(tmp_path / "copy")) for p in (tmp_path / "copy").rglob("*") if p.is_file() and p.relative_to(tmp_path / "copy").parts[0] != "docs"}
    assert outside == {"libs/a/code.py", "other/nested.yaml"}


@pytest.mark.parametrize("files", [
    {"docs/page.qmd": "{{< include ../libs/missing.py >}}\n"},
    {"docs/page.qmd": "{{< include _part.md >}}\n", "docs/_part.md": "{{< include ../libs/missing.py >}}\n"},
])
def test_an_include_of_a_file_that_does_not_exist_is_named(tmp_path, files):
    with pytest.raises(AssertionError, match=r"includes \.\./libs/missing\.py, which does not exist"):
        copy_of_the_documentation(_project(tmp_path / "root", files), tmp_path / "copy")


@pytest.mark.parametrize("page", [
    f"<script src='{AWAY}'></script>",
    "<script src='//elsewhere.example/x'></script>",
    f"<link rel='stylesheet' href='{AWAY}'>",
    f"<link rel='preconnect' href='{AWAY}'>",
    f"<img src='{AWAY}'>",
    f"<img srcset='local.png 1x, {AWAY} 2x'>",
    f"<iframe src='{AWAY}'></iframe>",
    f"<style>body {{ background: url({AWAY}) }}</style>",
    f"<style>@import \"{AWAY}\";</style>",
    f"<style>@import\"{AWAY}\";</style>",
    f"<div style=\"background-image: url('{AWAY}')\"></div>",
    f"<link rel='stylesheet' href='data:text/css,%40import%20url%28%27{AWAY}%27%29%3B'>",
    f"<link rel='stylesheet' href='data:text/css;base64,{SHEET}'>",
    f"<script type='module'>import x from '{AWAY}';</script>",
    f"<script type='module'>import x from\"{AWAY}\";</script>",
    f"<script type='module'>import\"{AWAY}\";</script>",
    f"<style>div {{ background: image-set(\"{AWAY}\" 1x) }}</style>",
    f"<link rel='preload' as='image' imagesrcset='local.png 1x, {AWAY} 2x'>",
    f"<svg><filter><feImage href='{AWAY}'/></filter></svg>",
    f"<svg><script href='{AWAY}'></script></svg>",
    f"<meta http-equiv='refresh' content=\"0; url='{AWAY}'\">",
])
def test_the_finder_sees_an_address_the_browser_loads_by_itself(page):
    assert in_html(page), page


@pytest.mark.parametrize("page", [
    f"<a href='{AWAY}'>read</a>",
    f"<p>{AWAY}</p>",
    f"<link rel='canonical' href='{AWAY}'>",
    f"<style>/* see url({AWAY}) */ body {{ color: black }}</style>",
    "<script src='site_libs/a.js'></script><img src='data:image/png;base64,AAAA'>",
])
def test_the_finder_leaves_a_link_a_person_clicks_and_local_files(page):
    assert in_html(page) == []


@pytest.mark.parametrize("declared", ["class QuartoAxeChecker {}", "var QuartoAxeChecker = class {};"])
def test_the_checker_of_quarto_counts_only_when_the_page_switches_it_on(declared):
    checker = f"{declared} document.querySelector('#quarto-axe-checker-options'); await import('{AXE}');"
    script = f"<script type='module'>{checker}</script>"
    assert in_html(script) == []
    assert in_html("<script id='quarto-axe-checker-options' type='text/plain'>e30=</script>" + script) == [AXE]


@pytest.mark.parametrize("page", [
    f"<script src='{AXE}'></script>",
    f"<link rel='stylesheet' href='{AXE}'>",
    f"<img src='{AXE}'>",
    f"<script type='module'>await import('{AXE}');</script>",
    f"<script type='module'>class QuartoAxeChecker {{}} '#quarto-axe-checker-options'; import('{AXE}.other.js');</script>",
])
def test_the_address_of_the_checker_is_reported_anywhere_else(page):
    assert in_html(page), page


def test_the_finder_reads_a_style_sheet():
    assert in_css(f"@font-face {{ src: url(\"{AWAY}\") }}") == [AWAY]
    assert in_css("@font-face { src: url(fonts/a.woff2) }") == []


@pytest.fixture
def asked_outside(monkeypatch):
    """The addresses a program started from here asks for on another computer: a proxy of this process that writes them down and answers nothing.

    The look at the finished report is not enough: with a network, Quarto fetches what the page names and puts it inside the file, so
    the request is made and no address is left."""
    asked: list[str] = []

    class Refuse(BaseHTTPRequestHandler):
        def do_GET(self):
            asked.append(self.path)
            self.send_error(502)

        do_CONNECT = do_HEAD = do_POST = do_GET

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Refuse)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    for name in ("http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY"):
        monkeypatch.setenv(name, f"http://127.0.0.1:{server.server_address[1]}")
    for name in ("no_proxy", "NO_PROXY"):
        monkeypatch.setenv(name, "localhost,127.0.0.1")
    yield asked
    server.shutdown()
    server.server_close()


def test_the_front_matter_of_the_report_names_the_theme_file_that_is_written(tmp_path, monkeypatch):
    members, _ = _export(tmp_path, monkeypatch, [_written("T1:T", "a reason")])
    assert members[REPORT_THEME_NAME].decode("utf-8") == REPORT_THEME
    assert f"theme: [cosmo, {REPORT_THEME_NAME}]" in members["report.qmd"].decode("utf-8")


@NEEDS_QUARTO
def test_the_rendered_report_asks_no_other_computer(tmp_path, monkeypatch, request):
    members, archive = _export(tmp_path / "w", monkeypatch, [_written("T1:T", "a reason")])
    work = tmp_path / "render"
    (work / "_render").mkdir(parents=True)
    for plot in (n for n in archive.namelist() if "/plots/" in n and n.endswith(".png")):
        (work / "_render" / plot.rsplit("/", 1)[-1]).write_bytes(archive.read(plot))
    for name, data in members.items():
        if name.endswith((".qmd", ".lua", ".scss")):
            (work / name).write_bytes(data)
    monkeypatch.undo()
    asked = request.getfixturevalue("asked_outside")
    result = run_group(["quarto", "render", "report.qmd", "--no-execute", "--to", "html"], cwd=work, encoding="utf-8", timeout=600)
    assert (work / "report.html").exists(), said(result)
    assert asked == [], "making the report asked another computer"
    assert in_html((work / "report.html").read_text(encoding="utf-8")) == []


@NEEDS_QUARTO
def test_no_page_of_the_documentation_asks_another_computer(tmp_path):
    # a copy, so that nothing is written into the checkout
    copy = tmp_path / "project"
    copy_of_the_documentation(ROOT, copy)
    result = run_group(["quarto", "render", "docs", "--no-execute"], cwd=copy, encoding="utf-8", timeout=900)
    site = copy / "docs" / "_site"
    pages = sorted(site.rglob("*.html"))
    assert result.returncode == 0 and len(pages) > 30, f"{len(pages)} pages; {said(result)}"
    found = {str(p.relative_to(site)): in_html(p.read_text(encoding="utf-8")) for p in pages}
    found.update({str(p.relative_to(site)): in_css(p.read_text(encoding="utf-8")) for p in sorted(site.rglob("*.css"))})
    assert {name: addresses for name, addresses in found.items() if addresses} == {}
