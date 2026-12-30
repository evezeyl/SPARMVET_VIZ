#!/usr/bin/env python3
"""Smoke test of a built portable release: unzip it into a fresh folder, start it, request the page, open the demo recipe in a browser.

What it proves (the same steps a tester does): the zip unzips, the start script starts the app with nothing installed, the page answers, the documentation
link target answers, the demo recipe opens on its example data (its plots appear), a session is written inside the unzipped folder, and the app stops.
It also proves the isolation (D-1081, D-1083): the app is started with a HOSTILE computer (a PYTHONPATH and a user site-packages that hold decoy copies of polars, plotnine
and matplotlib, and a home folder of their own) and `launch.py --isolation-report` must show that Python runs isolated, that every import-path entry and every library lies inside
the release, that the installed versions are the ones of uv.lock, and that no decoy was loaded. Quarto (D-1082): an export made in the browser must hold report.html rendered by the Quarto of the release; LaTeX (D-1091): it must hold report.pdf too, rendered by the TinyTeX of the release (a decoy TeX first on the PATH must not run).
The vendored icons must be served by the app and the page must make no request to another computer.
What it cannot prove: that a company's rules (AppLocker, antivirus, proxy) let the program run.

Needs Playwright with Chromium in the Python that runs this script (`pip install playwright && playwright install chromium`) unless --no-browser-check is given.
For the source flavour it needs `uv` on the PATH and internet; give UV_CACHE_DIR / UV_PYTHON_INSTALL_DIR in the environment to keep its downloads in a scratch folder.
Example: ./.venv/bin/python assets/scripts/smoke_portable_release.py --zip tmpAI/release_out/sparmvet-demo-0.1.0-abc1234-linux.zip --work tmpAI/smoke_full
Exit code 0 = everything passed; otherwise the first failed step is printed with the end of the app's output.
"""
from __future__ import annotations

import argparse
import os
import re
import signal
import io
import tempfile
import json
import stat
import subprocess
import sys
import time
import tomllib
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from typing import Dict, Iterable, List, Optional
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[2]


def _load_release_module(name: str):
    """release/<name>.py loaded by path (it is not a package): the name rule must be the one the release itself reports with."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, ROOT / "release" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


normalise = _load_release_module("isolation_report").normalise
RECIPE = "1_test_data_ST22_dummy"
GROUP = ".nav-link:has-text('Quality Control')"


def wait_quiet(page, timeout: int) -> None:
    """The wait of the browser tests for "the app has answered" (app/tests/page_quiet.py, loaded by path when first needed, as it needs Playwright): "not busy" alone returns before the app
    has started to work."""
    global _page_quiet
    if _page_quiet is None:
        import importlib.util
        spec = importlib.util.spec_from_file_location("page_quiet", ROOT / "app" / "tests" / "page_quiet.py")
        _page_quiet = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_page_quiet)
    _page_quiet.wait_quiet(page, timeout)


_page_quiet = None


class SmokeError(Exception):
    pass


def extract(zip_path: Path, work: Path) -> Path:
    """Unzip into `work` (which must not exist or be empty), keeping the execute bits; return the release folder (the one folder inside)."""
    if work.exists() and any(work.iterdir()):
        raise SmokeError(f"{work} is not empty: the smoke test starts from a fresh folder.")
    work.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as archive:
        for info in archive.infolist():
            archive.extract(info, work)
            mode = info.external_attr >> 16
            if mode:
                (work / info.filename).chmod(stat.S_IMODE(mode))
    folders = [p for p in work.iterdir() if p.is_dir()]
    if len(folders) != 1:
        raise SmokeError(f"The zip should hold one folder; found {[p.name for p in folders]}.")
    return folders[0]


def start_command(release: Path, port: int, extra: Iterable[str] = ()) -> list:
    """The command a tester's double-click runs (the same Python flags and options as the start scripts), with the options that keep the browser from opening and fix the port."""
    flags = ["--no-browser", "--port", str(port), *extra]
    windows = os.name == "nt"
    if (release / "python").is_dir():
        # start.bat ends with `pause`, so the smoke test runs what it runs: the release's Python on launch.py. -I: no user site-packages, no PYTHONPATH of the computer
        exe = release / "python" / ("python.exe" if windows else "bin/python3")
        return [str(exe), "-I", "-X", "utf8", str(release / "launch.py"), *flags]
    return ["uv", "run", "--frozen", "--no-dev", "python", "-I", "-X", "utf8", "launch.py", "--fetch-quarto", "--fetch-tinytex", "--fetch-chromium", *flags]


# ---- isolation (D-1081): a hostile computer, and what the report of the release must show -----------------------------------------------------------------------

DECOY_LIBRARIES = ("polars", "plotnine", "matplotlib")


def release_python_minor() -> str:
    with open(ROOT / "release" / "profile.toml", "rb") as handle:
        return str(tomllib.load(handle)["release"]["python"])


def make_decoys(base: Path, minor: Optional[str] = None) -> Dict[str, object]:
    """A hostile computer under `base`: a home folder whose user site-packages (the Linux and the Windows place) holds decoy `polars` and `matplotlib`, and a PYTHONPATH folder with a
    decoy `plotnine`. A decoy writes the file `LOADED` in `base` when it is imported (when it can: inside a container that path does not exist) and then fails to import, so a leak is both visible and fatal.
    Returns {env, marker, folders}: `env` is what to add to the environment of the app."""
    minor = minor or release_python_minor()
    base.mkdir(parents=True, exist_ok=True)
    marker = base / "LOADED"
    home, appdata, pythonpath = base / "home", base / "appdata", base / "pythonpath"
    user_sites = [home / ".local" / "lib" / f"python{minor}" / "site-packages", appdata / "Python" / f"Python{minor.replace('.', '')}" / "site-packages"]
    for folder, names in [(user_sites[0], ("polars", "matplotlib")), (user_sites[1], ("polars", "matplotlib")), (pythonpath, ("plotnine",))]:
        for name in names:
            (folder / name).mkdir(parents=True, exist_ok=True)
            (folder / name / "__init__.py").write_text(f"try:\n    open({str(marker)!r}, 'a').write({name!r} + '\\n')\nexcept OSError:\n    pass\nraise ImportError('decoy {name} from the computer, not from the release')\n", encoding="utf-8")
    env = {"HOME": str(home), "USERPROFILE": str(home), "APPDATA": str(appdata), "PYTHONPATH": str(pythonpath)}
    return {"env": env, "marker": marker, "folders": [home, appdata, pythonpath]}


BROWSER_NAMES = ("google-chrome", "chromium-browser", "chromium", "chrome", "msedge", "microsoft-edge")     # the browsers of a computer that Quarto may look for


def make_decoy_quarto(base: Path) -> dict:
    """The programs of a computer that must NOT be used, in a folder that is put FIRST on the PATH of the app: a `quarto` (it writes the file QUARTO_DECOY_USED and fails), a TeX
    (`lualatex`, `pdflatex`, `xelatex`, `tlmgr`: they write TEX_DECOY_USED and fail) and a browser (`google-chrome`, `chromium-browser`, `chromium`, `chrome`, `msedge`, `microsoft-edge`: BROWSER_DECOY_USED). The app puts the Quarto
    and the LaTeX of the release before every other (launch.py), so those decoys are never run. The browser is the same case since D-1106: the release ships its own headless browser and
    launch.py gives it to Quarto through QUARTO_CHROMIUM, which Quarto reads before it looks for `google-chrome` on the PATH (or, on Windows, for Chrome and Edge in the registry), so a
    decoy browser must never be run and the PDF and Word forms of the report must still be made, with their Data Lineage diagram.
    Returns {folder, marker, tex_marker, browser_marker}."""
    folder = base / "fake_quarto_bin"
    folder.mkdir(parents=True, exist_ok=True)
    marker, tex_marker, browser_marker = base / "QUARTO_DECOY_USED", base / "TEX_DECOY_USED", base / "BROWSER_DECOY_USED"
    for name, mark in (("quarto", marker), ("lualatex", tex_marker), ("pdflatex", tex_marker), ("xelatex", tex_marker), ("tlmgr", tex_marker),
                       *((name, browser_marker) for name in BROWSER_NAMES)):
        script = folder / name
        script.write_text(f"#!/bin/sh\necho used > '{mark}'\nexit 1\n", encoding="utf-8")
        script.chmod(0o755)
        (folder / f"{name}.cmd").write_text(f"@echo used> \"{mark}\"\r\n@exit /b 1\r\n", encoding="utf-8")
    return {"folder": folder, "marker": marker, "tex_marker": tex_marker, "browser_marker": browser_marker}


def locked_versions() -> Dict[str, str]:
    """{name: version} of the libraries of uv.lock for the app (what the build installs): `uv export` of the lock, the same call as the build."""
    text = subprocess.run(["uv", "export", "--frozen", "--no-dev", "--no-emit-project", "--no-header", "--project", str(ROOT)], capture_output=True, text=True, encoding="utf-8", check=True).stdout
    return parse_requirements(text)


def parse_requirements(text: str) -> Dict[str, str]:
    found: Dict[str, str] = {}
    for line in text.splitlines():
        if line and not line.startswith(("#", " ", "-")) and "==" in line:
            name, rest = line.split("==", 1)
            found[normalise(name.strip())] = rest.split()[0].rstrip(";")
    return found


# libraries that must be loaded from the release; the first group is the release's own code
RELEASE_OWN = ("app", "utils", "transformer", "viz_factory", "ingestion", "connector")
MUST_IMPORT = (*RELEASE_OWN, "shiny", "polars", "plotnine", "matplotlib", "pandas", "numpy", "PIL", "yaml")
BASE_EXTRAS = {"pip", "setuptools", "wheel", "sparmvet-viz"}      # what a Python or a uv environment holds besides the lock


def _inside(path: str, roots: List[str]) -> bool:
    here = os.path.normcase(os.path.realpath(path))
    return any(here == r or here.startswith(r.rstrip(os.sep) + os.sep) for r in (os.path.normcase(os.path.realpath(root)) for root in roots))


def isolation_problems(report: dict, roots: List[str], locked: Dict[str, str], decoy_folders: Iterable[Path] = (), marker: Optional[Path] = None) -> List[str]:
    """What is wrong in the report of `launch.py --isolation-report`: an empty list means the release runs only on its own Python and libraries.
    `roots` are the folders that may hold code (the release, the Python of the image); `locked` is uv.lock; `decoy_folders` and `marker` come from make_decoys."""
    problems: List[str] = []
    if not report["flags"]["isolated"]:
        problems.append("Python did not run isolated (-I): the user site-packages and PYTHONPATH of the computer can reach the app.")
    allowed = [*roots, report["prefix"], report["base_prefix"]]
    for entry in report["sys_path"]:
        if entry in ("", ".") or not _inside(entry, allowed):
            problems.append(f"the import path has an entry outside the release: {entry!r}")
    for entry in filter(None, report["pythonpath_env"].split(os.pathsep)):
        if not _inside(entry, allowed):
            problems.append(f"PYTHONPATH holds an entry outside the release: {entry!r}")
    for folder in decoy_folders:
        if any(str(folder) in entry for entry in report["sys_path"]):
            problems.append(f"the decoy folder {folder} is on the import path")
    for name, info in report["modules"].items():
        if "file" in info and not _inside(info["file"], allowed):
            problems.append(f"{name} is loaded from outside the release: {info['file']}")
        if name in MUST_IMPORT and "error" in info:
            problems.append(f"{name} cannot be imported from the release: {info['error']}")
    if not report.get("quarto"):
        problems.append("Quarto is not on the PATH of the app, so the export cannot render report.html")
    elif not _inside(report["quarto"], allowed):
        problems.append(f"the Quarto the app would run is not the one of the release: {report['quarto']}")
    if not report.get("lualatex"):
        problems.append("LaTeX is not on the PATH of the app, so the export cannot render report.pdf")
    elif not _inside(report["lualatex"], allowed):
        problems.append(f"the LaTeX the app would run is not the one of the release: {report['lualatex']}")
    shipped_browser = (report.get("chromium") or {}).get("QUARTO_CHROMIUM")
    if not shipped_browser:
        problems.append("QUARTO_CHROMIUM is not set, so Quarto would look for a browser of the computer for the diagram of the PDF and Word reports")
    elif not _inside(shipped_browser, allowed):
        problems.append(f"the browser Quarto would use is not the one of the release: {shipped_browser}")
    for name in ("CHROME_PATH", "PUPPETEER_EXECUTABLE_PATH"):
        if (report.get("chromium") or {}).get(name):
            problems.append(f"{name} of the computer reaches the app: {report['chromium'][name]}")
    tex_variables = {k: v for k, v in (report.get("tex_environment") or {}).items() if k not in ("SPARMVET_TINYTEX", "OSFONTDIR", "TEXMFVAR")}
    if tex_variables:
        problems.append(f"TeX variables of the computer reach the app: {sorted(tex_variables)}")
    if (report.get("tex_environment") or {}).get("TEXMFVAR") and not _inside(report["tex_environment"]["TEXMFVAR"], [*allowed, tempfile.gettempdir(), "/tmp"]):
        problems.append(f"TEXMFVAR points outside the release and the temporary folder: {report['tex_environment']['TEXMFVAR']}")
    matched = 0
    for name, version in locked.items():
        have = report["distributions"].get(name)
        if have is None:
            continue
        matched += 1
        if have != version:
            problems.append(f"{name} {have} is installed, uv.lock says {version}")
    if locked and matched < 30:
        problems.append(f"only {matched} of the locked libraries were found installed: the release does not hold the locked set")
    extras = sorted(set(report["distributions"]) - set(locked) - BASE_EXTRAS)
    if extras:
        problems.append(f"installed libraries that uv.lock does not list: {extras}")
    if marker is not None and marker.exists():
        problems.append(f"a decoy library of the computer was imported: {marker.read_text(encoding='utf-8').split()}")
    return problems


def read_isolation_report(output: str) -> dict:
    for line in output.splitlines():
        if line.startswith("ISOLATION_REPORT "):
            return json.loads(line.split(" ", 1)[1])
    raise SmokeError("`--isolation-report` printed no ISOLATION_REPORT line:\n" + "\n".join(output.splitlines()[-15:]))


# ---- what the page loads and the report of an export ---------------------------------------------------------------------------------------------------------

VENDOR_FILES = ("bootstrap-icons.css",)


def check_vendor_files(url: str) -> None:
    """The vendored scripts (the icons) are served by the app itself: no CDN, so the page works without the internet."""
    for name in VENDOR_FILES:
        if get(f"{url}/vendor/{name}") != 200:
            raise SmokeError(f"The vendored file /vendor/{name} is not served by the app (the release must not depend on the internet for it).")


def is_local(request_url: str) -> bool:
    parsed = urlparse(request_url)
    return parsed.scheme in ("data", "blob", "about") or parsed.hostname in ("127.0.0.1", "localhost", "::1")


def local_only_page(browser, viewport: Optional[dict] = None):
    """A page that may talk to this computer only; the addresses it tried elsewhere are collected in `page.blocked` (a release must make none)."""
    context = browser.new_context(viewport=viewport or {"width": 1500, "height": 1000}, accept_downloads=True)
    blocked: List[str] = []

    def handle(route):
        if is_local(route.request.url):
            route.continue_()
        else:
            blocked.append(route.request.url)
            route.abort()
    context.route("**/*", handle)
    page = context.new_page()
    page.blocked = blocked
    return page


def check_nothing_external(page) -> None:
    if page.blocked:
        raise SmokeError("The page asked another computer for files (a release works without the internet): " + ", ".join(sorted(set(page.blocked))[:5]))


def open_saved_report(page, html: str) -> None:
    """Open a report.html in the same browser, which may talk to this computer only: what it asks for elsewhere is added to `page.blocked`."""
    report = page.context.new_page()
    report.set_content(html, wait_until="load", timeout=120_000)
    report.close()


def open_documentation(page, url: str, site: Path) -> int:
    """Open every page of the shipped documentation (`site`, its docs/_site) from the app, in the browser that may talk to this computer only. Returns the number of pages."""
    pages = sorted(path.relative_to(site).as_posix() for path in site.rglob("*.html"))
    for name in pages:
        reader = page.context.new_page()
        address = f"{url.rstrip('/')}/docs/{name}"
        answer = reader.goto(address, wait_until="load", timeout=60_000)
        if answer is None or not answer.ok:
            raise SmokeError(f"The documentation page {address} did not open: the app answered {answer.status if answer else 'nothing'}.")
        reader.close()
    return len(pages)


def check_lineage_block(bundle: zipfile.ZipFile) -> None:
    """The report.qmd of the bundle holds the mermaid block of the Data Lineage: without it the PDF and Word checks would prove nothing about the browser."""
    sources = [n for n in bundle.namelist() if n.endswith("report.qmd")]
    if not sources or "```{mermaid}" not in bundle.read(sources[0]).decode("utf-8", "replace"):
        raise SmokeError("The report.qmd of the export has no mermaid diagram (Data Lineage): the check of the browser would prove nothing.")


def docx_diagram_problem(docx: bytes, report_qmd: str) -> Optional[str]:
    """None when the Word file holds one picture for each figure of the report plus the diagram of each mermaid block; else a plain line. (A Word file made without the browser has no diagram,
    or Quarto stops with an error before a file is made.)"""
    figures = len(re.findall(r"^!\[[^\]]*\]\(", report_qmd, flags=re.MULTILINE))
    diagrams = report_qmd.count("```{mermaid}")
    with zipfile.ZipFile(io.BytesIO(docx)) as word:
        pictures = [n for n in word.namelist() if n.startswith("word/media/")]
    if len(pictures) != figures + diagrams:
        return f"report.docx holds {len(pictures)} pictures; the report has {figures} figures and {diagrams} diagram(s), so {figures + diagrams} were expected (the Data Lineage diagram is missing or a figure is)."
    return None


EMU_PER_INCH = 914400
WORD_DEFAULT_PAGE = (12240, 15840, 1440, 1440, 1440, 1440)      # twips: Letter, one inch of margin on every side (what Pandoc's Word file has when it names no page)


def docx_picture_problems(docx: bytes, tolerance: float = 1.01) -> List[str]:
    """One plain line for each picture of the Word file that is larger than the text area of its page (it would be cut off or run over the margin; D-1116, defect D3 of the Windows retest:
    the diagram was 5.8 x 19.7 inches in a text area 9 inches tall). The page size and margins are read from the file when it names them, else Word's default (Letter, one inch)."""
    with zipfile.ZipFile(io.BytesIO(docx)) as word:
        xml = word.read("word/document.xml").decode("utf-8", "replace")
    size = re.search(r'<w:pgSz[^>]*w:w="(\d+)"[^>]*w:h="(\d+)"', xml)
    margins = re.search(r'<w:pgMar[^>]*', xml)
    width, height, top, right, bottom, left = WORD_DEFAULT_PAGE
    if size:
        width, height = int(size.group(1)), int(size.group(2))
    if margins:
        top, right, bottom, left = (int(re.search(rf'w:{side}="(\d+)"', margins.group(0)).group(1)) if re.search(rf'w:{side}="(\d+)"', margins.group(0)) else v
                                    for side, v in (("top", top), ("right", right), ("bottom", bottom), ("left", left)))
    text_w, text_h = (width - left - right) * 635 * tolerance, (height - top - bottom) * 635 * tolerance      # a twip is 635 EMU
    found = []
    for number, match in enumerate(re.finditer(r'<wp:extent cx="(\d+)" cy="(\d+)"', xml), 1):
        cx, cy = int(match.group(1)), int(match.group(2))
        if cx > text_w or cy > text_h:
            found.append(f"picture {number} of report.docx is {cx / EMU_PER_INCH:.1f} x {cy / EMU_PER_INCH:.1f} inches, larger than the text area of the page ({text_w / EMU_PER_INCH:.1f} x {text_h / EMU_PER_INCH:.1f}): it is cut off.")
    return found


def _pdf_streams(pdf: bytes) -> List[str]:
    """The text of every stream of the PDF that can be read (the compressed ones are inflated), one string each: the page contents and the object streams."""
    import zlib
    streams = []
    for match in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", pdf, flags=re.DOTALL):
        try:
            streams.append(zlib.decompress(match.group(1)).decode("latin-1"))
        except zlib.error:
            streams.append(match.group(1).decode("latin-1"))        # a stream that is not compressed
    return streams


_PDF_OPERATORS = re.compile(r"(?<![\w.])(q|Q)(?![\w.])|([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+cm(?![\w])|(/[^\s/<>\[\]()]+)\s+Do(?![\w])")


def pdf_drawn_sizes(content: str) -> List[tuple]:
    """[(width, height)] in points of every object a page content draws (`/Name Do`), taken from the current transformation matrix: the matrices `a b c d e f cm` multiply, `q` saves and `Q` restores
    them. Only the scale of a matrix is read (a picture is not rotated or sheared). The size a picture is DRAWN at is not its number of pixels: LuaTeX scales the whole page first."""
    stack, sx, sy, out = [], 1.0, 1.0, []
    for match in _PDF_OPERATORS.finditer(content):
        if match.group(1) == "q":
            stack.append((sx, sy))
        elif match.group(1) == "Q":
            sx, sy = stack.pop() if stack else (1.0, 1.0)
        elif match.group(2) is not None:
            sx, sy = sx * float(match.group(2)), sy * float(match.group(5))
        elif match.group(8) is not None:
            out.append((abs(sx), abs(sy)))
    return out


def pdf_picture_problems(pdf: bytes, tolerance: float = 1.01) -> List[str]:
    """One plain line for each object of the PDF that is drawn larger than its page (the diagram was 13.4 x 45 inches on a page of 8.5 x 11: only a corner showed, D-1116). The page is its /MediaBox (the
    largest one when the file has several); the size is read from the page content (`pdf_drawn_sizes`). Needs no PDF library, so it runs on every machine that runs the smoke test."""
    streams = _pdf_streams(pdf)
    boxes = [(float(a), float(b)) for text in [pdf.decode("latin-1"), *streams]
             for a, b in re.findall(r"/MediaBox\s*\[\s*0\s+0\s+([\d.]+)\s+([\d.]+)\s*\]", text)]
    if not boxes:
        return ["report.pdf names no page size (/MediaBox): the size of its pictures cannot be checked."]
    page_w, page_h = max(b[0] for b in boxes), max(b[1] for b in boxes)
    found, number = [], 0
    for content in streams:
        for w, h in pdf_drawn_sizes(content):
            number += 1
            if w > page_w * tolerance or h > page_h * tolerance:
                found.append(f"picture {number} of report.pdf is drawn {w / 72:.1f} x {h / 72:.1f} inches on a page of {page_w / 72:.1f} x {page_h / 72:.1f}: it is cut off.")
    return found


NOT_READ = ("", "null", "~", "unknown", "nogit", "not recorded", "not a release, no git history")      # the last one: the words of app/modules/app_versions.py (a test holds them equal)
NAMED_VERSIONS = ("python", "app", "polars", "plotnine", "shiny", "pillow")


def version_problems(bundle: zipfile.ZipFile, in_container: bool = False) -> List[str]:
    """What the record of an export of a BUILT release does not say about its versions (item 465): app, release, commit, python, polars, plotnine, shiny, pillow, the sha256 of uv.lock, and,
    for a smoke test of the image (`in_container`), that it ran in a container and the name of the image, whether or not the export lists it as missing.
    Reads effective_run.yaml line by line: the runner of the smoke test has no YAML library."""
    records = [n for n in bundle.namelist() if n.rsplit("/", 1)[-1] == "effective_run.yaml"]
    if not records:
        return ["the export holds no effective_run.yaml"]
    top: Dict[str, str] = {}
    software: Dict[str, str] = {}
    block = ""
    for line in bundle.read(records[0]).decode("utf-8").splitlines():
        match = re.match(r"^( *)([A-Za-z0-9_]+):(.*)$", line)
        if not match:
            continue
        indent, key, value = len(match[1]), match[2], match[3].strip().strip("'\"")
        if indent == 0:
            top[key], block = value, key
        elif indent == 2 and block == "software_versions":
            software[key] = value
    wanted = {key: top.get(key, "") for key in ("app_version", "release_version", "git_commit", "uv_lock_sha256")}
    wanted.update({f"software_versions.{key}": software.get(key, "") for key in NAMED_VERSIONS})
    problems = [f"{name} is {value or 'empty'!r}" for name, value in wanted.items() if value in NOT_READ]
    if in_container:
        if top.get("containerized") != "true":
            problems.append("containerized is not true, though the app runs in a container")
        if top.get("image_ref", "") in NOT_READ:
            problems.append("image_ref is empty")
    return problems


def export_and_check_report(page, formats: Iterable[str] = ("html", "pdf", "docx"), collected: Optional[list] = None, in_container: bool = False) -> int:
    """Export from the open app (the Export panel, default settings, once for each report format) and check that the bundle holds the report RENDERED, by the Quarto and the LaTeX of the
    release (D-1082, D-1091, D-1106): report.html, then report.pdf and report.docx (real files, not the source report.qmd and no report_RENDER_FAILED.txt), both with the Data Lineage diagram
    that Quarto draws with the browser of the release: the report.qmd of the bundle must hold its mermaid block, and the Word file must hold one picture for each figure of the report PLUS the diagram.
    Returns the size of report.html. `collected`, when given, receives the bytes of each downloaded bundle (the smoke test of the image compares them with the copy written on the server)."""
    if not page.locator("#export_bundle_download").is_visible():
        page.locator("#nav_accordion .accordion-button", has_text="Reproducibility bundle").first.click()
        page.wait_for_selector("#export_bundle_download", state="visible", timeout=60_000)
    page.locator("#export_user_name").fill("smoke")
    html_size = 0
    for fmt in formats:
        page.locator(f"input[name='export_report_format'][value='{fmt}']").check()
        wait_quiet(page, 60_000)
        with page.expect_download(timeout=900_000) as info:
            page.locator("#export_bundle_download").click()
        downloaded = Path(info.value.path()).read_bytes()
        if collected is not None:
            collected.append(downloaded)
        bundle = zipfile.ZipFile(io.BytesIO(downloaded))
        names = bundle.namelist()
        refused = [n for n in names if n.endswith("EXPORT_NOT_CREATED.txt")]
        if refused:
            raise SmokeError("The export was refused:\n" + bundle.read(refused[0]).decode("utf-8", "replace")[:600])
        unread = version_problems(bundle, in_container)
        if unread:
            raise SmokeError("The export of the release does not say which versions made it: " + "; ".join(unread))
        failed = [n for n in names if n.endswith("report_RENDER_FAILED.txt")]
        if failed:
            raise SmokeError(f"Quarto could not render report.{fmt} of the export:\n" + bundle.read(failed[0]).decode("utf-8", "replace")[:800])
        reports = [n for n in names if n.endswith(f"/report.{fmt}") or n == f"report.{fmt}"]
        if not reports:
            raise SmokeError(f"The export holds no report.{fmt} (only: " + ", ".join(n for n in names if "report" in n) + ")")
        data = bundle.read(reports[0])
        if fmt == "html":
            if len(data) < 20_000 or b"Results Report" not in data:
                raise SmokeError(f"report.html is not a rendered report ({len(data)} bytes).")
            html_size = len(data)
            open_saved_report(page, data.decode("utf-8"))
        elif fmt == "pdf":
            if len(data) < 50_000 or not data.startswith(b"%PDF-") or b"%%EOF" not in data[-2048:]:
                raise SmokeError(f"report.pdf is not a rendered PDF ({len(data)} bytes, starts with {data[:8]!r}).")
            check_lineage_block(bundle)
            cut = pdf_picture_problems(data)
            if cut:
                raise SmokeError("A picture of report.pdf does not fit its page: " + " ".join(cut[:3]))
        elif fmt == "docx":
            check_lineage_block(bundle)
            cut = docx_picture_problems(data)
            if cut:
                raise SmokeError("A picture of report.docx does not fit its page: " + " ".join(cut[:3]))
            problem = docx_diagram_problem(data, bundle.read(next(n for n in names if n.endswith("report.qmd"))).decode("utf-8", "replace"))
            if problem:
                raise SmokeError(problem)
    return html_size


def stop(process: subprocess.Popen) -> None:
    if process.poll() is not None:
        return
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)], capture_output=True, check=False)
    else:
        os.killpg(process.pid, signal.SIGTERM)
    try:
        process.wait(timeout=30)
    except subprocess.TimeoutExpired:
        process.kill()


def get(url: str, timeout: float = 5) -> int:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:        # noqa: S310 - the local app
            return response.status
    except urllib.error.HTTPError as error:
        return error.code
    except OSError:
        return 0


def wait_for_page(url: str, process: subprocess.Popen, log: Path, timeout: float) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if process.poll() is not None:
            raise SmokeError(f"The app stopped with exit code {process.returncode} before the page answered.\n{tail(log)}")
        if get(url) == 200:
            return
        time.sleep(1)
    raise SmokeError(f"The page {url} did not answer within {timeout:.0f} s.\n{tail(log)}")


def tail(log: Path, lines: int = 25) -> str:
    return "\n".join(log.read_text(encoding="utf-8", errors="replace").splitlines()[-lines:]) if log.exists() else "(no output)"


def open_demo_recipe(url: str, wait_ms: int, screenshot: Path, docs_site: Path) -> int:
    """In a headless browser that may talk to this computer only: open the page, choose the demo recipe, answer 'Continue' on its example data, wait for the plots, look at the Gallery,
    export and check the rendered report, open report.html and every page of the documentation (`docs_site`). Returns the size of report.html."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            page = local_only_page(browser, {"width": 1280, "height": 900})
            page.goto(url)
            page.wait_for_selector("#data_analysis_recipe_id", timeout=wait_ms)
            page.locator("#data_analysis_recipe_id").select_option(RECIPE)
            page.wait_for_selector("#example_data_continue", timeout=wait_ms)
            page.locator("#example_data_continue").click()
            page.wait_for_selector(GROUP, timeout=wait_ms)
            wait_quiet(page, wait_ms)
            if page.locator(".shiny-output-error").count():
                raise SmokeError("An output of the page shows an error: " + page.locator(".shiny-output-error").first.inner_text()[:300])
            page.screenshot(path=str(screenshot))
            page.locator("a.nav-link:has-text('GALLERY'), a.nav-link:has-text('Gallery'), [data-value*='allery']").first.click()
            wait_quiet(page, 60_000)
            page.locator("a.nav-link:has-text('HOME'), a.nav-link:has-text('Home')").first.click()
            wait_quiet(page, 60_000)
            size = export_and_check_report(page)
            if docs_site.is_dir():
                print(f"opened {open_documentation(page, url, docs_site)} pages of the documentation")
            check_nothing_external(page)
            return size
        finally:
            browser.close()


def parse_args(argv: Optional[Iterable[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--zip", type=Path, required=True, help="the zip made by build_portable_release.py")
    parser.add_argument("--work", type=Path, required=True, help="a fresh folder to unzip into (must be empty or absent)")
    parser.add_argument("--port", type=int, default=8765, help="the port to start the app on (default: %(default)s)")
    parser.add_argument("--timeout", type=float, default=600, help="seconds to wait for the app to answer (default: %(default)s; the uv way downloads first)")
    parser.add_argument("--no-browser-check", action="store_true", help="only request the page and the documentation; do not open the recipe")
    return parser.parse_args(list(argv) if argv is not None else None)


def check_licence_files(release: Path) -> None:
    """D-1085, D-1086, D-1090: the unzipped release carries our licence and copyright, the credit of the example data and the licences of the third-party parts."""
    for name in ("LICENSE", "NOTICE", "DATA_SOURCES.md", "THIRD_PARTY_LICENSES/README.md", "app/src/www/vendor/licenses/bootstrap-icons-1.11.1-LICENSE-MIT.txt"):
        if not (release / name).is_file():
            raise SmokeError(f"The release holds no {name}.")
    if "Norwegian Veterinary Institute" not in (release / "NOTICE").read_text(encoding="utf-8"):
        raise SmokeError("NOTICE does not name the copyright holder.")
    if not any((release / "THIRD_PARTY_LICENSES" / "python-packages").glob("*/*/*")):
        raise SmokeError("THIRD_PARTY_LICENSES holds no licence file of a Python package.")
    if (release / "python").is_dir() and not any((release / "THIRD_PARTY_LICENSES" / "python-runtime").glob("*/LICENSE.cpython.txt")):
        raise SmokeError("THIRD_PARTY_LICENSES holds no licence text of the Python runtime.")
    if (release / "quarto").is_dir() and not (release / "THIRD_PARTY_LICENSES" / "texts" / "pandoc-3.6.3-COPYING-GPL-2.0.txt").is_file():
        raise SmokeError("Quarto is in the release but the licence text of its Pandoc is not.")
    if (release / "tinytex").is_dir():
        for name in ("texlive/texlive-packages.txt", "texlive/LICENSE.TL", "texlive/LICENSE.CTAN", "texts/LPPL-1.3c.txt", "texts/GPL-3.0.txt"):
            if not (release / "THIRD_PARTY_LICENSES" / name).is_file():
                raise SmokeError(f"LaTeX (tinytex/) is in the release but THIRD_PARTY_LICENSES/{name} is not.")
        if not (release / "tinytex" / "ARCHIVE.txt").is_file():
            raise SmokeError("tinytex/ARCHIVE.txt (which archives the LaTeX is made of) is not in the release.")
    if (release / "chromium").is_dir():
        for name in ("chromium/LICENSE.headless_shell.linux.txt" if (release / "python" / "bin").is_dir() else "chromium/LICENSE.headless_shell.windows.txt", "chromium/chromium-components.txt", "texlive/texlive-licences.txt"):
            if not (release / "THIRD_PARTY_LICENSES" / name).is_file():
                raise SmokeError(f"The headless browser (chromium/) is in the release but THIRD_PARTY_LICENSES/{name} is not.")
        if not (release / "chromium" / "LICENSE.headless_shell").is_file() or not (release / "chromium" / "ARCHIVE.txt").is_file():
            raise SmokeError("chromium/LICENSE.headless_shell or chromium/ARCHIVE.txt (the licences and the archive of the browser) is not in the release.")
    print("licence files: LICENSE, NOTICE, DATA_SOURCES.md and THIRD_PARTY_LICENSES are in the release")


def run(args: argparse.Namespace) -> None:
    release = extract(args.zip.resolve(), args.work.resolve())
    print(f"unzipped to {release}")
    check_licence_files(release)
    url = f"http://127.0.0.1:{args.port}"
    log = args.work.resolve() / "app_output.log"
    decoys = make_decoys(args.work.resolve() / "_hostile_computer")
    fake_quarto = make_decoy_quarto(args.work.resolve() / "_hostile_computer")
    env = {**os.environ, "PYTHONUTF8": "1", **decoys["env"], "PATH": str(fake_quarto["folder"]) + os.pathsep + os.environ["PATH"]}       # a hostile computer: the release must not lean on its PYTHONPATH, its user site-packages or its home
    with open(log, "w", encoding="utf-8") as sink:
        process = subprocess.Popen(start_command(release, args.port), cwd=release, stdout=sink, stderr=subprocess.STDOUT, env=env,
                                   **({"start_new_session": True} if os.name != "nt" else {}))
    try:
        wait_for_page(url + "/", process, log, args.timeout)
        print(f"page answers at {url}/")
        if get(url + "/docs/index.html") != 200:
            raise SmokeError("The documentation link target /docs/index.html does not answer 200.")
        print("documentation answers at /docs/index.html")
        check_vendor_files(url)
        print("The vendored icons are served by the app")
        report_run = subprocess.run(start_command(release, args.port + 1, ["--isolation-report"]), cwd=release, env=env, capture_output=True, text=True, encoding="utf-8", timeout=300)
        problems = isolation_problems(read_isolation_report(report_run.stdout + report_run.stderr), [str(release)], locked_versions(), decoys["folders"], decoys["marker"])
        if problems:
            raise SmokeError("The release is not isolated from the computer:\n  " + "\n  ".join(problems))
        print("isolated: every import-path entry and library is inside the release, the versions are those of uv.lock, no decoy library of the computer was imported")
        if not args.no_browser_check:
            size = open_demo_recipe(url + "/", wait_ms=240_000, screenshot=args.work.resolve() / "smoke_home.png", docs_site=release / "docs" / "_site")
            print(f"the demo recipe {RECIPE} opened on its example data; the Gallery opened; the export holds a rendered report.html ({size} bytes) a rendered report.pdf and report.docx with the Data Lineage diagram, from the Quarto, the LaTeX and the browser of the release")
            if fake_quarto["marker"].exists():
                raise SmokeError("The app ran the Quarto of the computer (the decoy first on the PATH), not the Quarto of the release.")
            if fake_quarto["browser_marker"].exists():
                raise SmokeError("The PDF or Word export ran a browser of the computer (a decoy google-chrome, msedge, ... first on the PATH), not the headless browser of the release.")
            if fake_quarto["tex_marker"].exists():
                raise SmokeError("The app ran a TeX program of the computer (a decoy first on the PATH), not the LaTeX of the release.")
            if decoys["marker"].exists():
                raise SmokeError(f"A decoy library of the computer was imported while the app ran: {decoys['marker'].read_text(encoding='utf-8')}")
            sessions = list((release / "my_data" / "SPARMVET-VIZ_APP" / "sessions").glob("s_*"))
            if not sessions:
                raise SmokeError("No session was written inside the unzipped folder (my_data/SPARMVET-VIZ_APP/sessions).")
            print(f"a session was written inside the release folder: {sessions[0].name}")
    finally:
        stop(process)
    print("SMOKE TEST PASSED")


def main(argv: Optional[Iterable[str]] = None) -> int:
    try:
        run(parse_args(argv))
    except SmokeError as error:
        print(f"SMOKE TEST FAILED: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
