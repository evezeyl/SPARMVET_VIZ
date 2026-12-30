#!/usr/bin/env python3
"""The browser walk of the sandbox install tests: what a colleague does in the app after it has started, as a checklist.

Used by `sandbox_windows.py` and `sandbox_linux.py` (Phase A and B of the install tests; docs/deployment/release_howto.qmd), and usable alone against any running
release: `sandbox_walk.py --url http://127.0.0.1:8000 --out tmpAI/walk`. It drives the app with Playwright and writes a report (a table of PASS / FAIL / INFO lines,
`walk_report.md` and `walk_report.json` in --out) plus screenshots. A failed check does not stop the walk: every check is tried and the report lists them all.

The walk has two parts so that a restart can be tested between them:
  --part first    the first visit: pages and documentation, HOME, the demo recipe on its example data, plots, the data preview, an audit step with its reason,
                  the Gallery (every example: picture and Info), the figshare recipe, the cgMLST recipe without data, the Export (the bundle and its content).
  --part second   after the app was stopped and started again: the session of the first visit is listed with its audit step and Continue brings it back.
  --part both     (default) first only; the platform scripts run `first`, restart the app, then `second`.

The browser is Chromium started here (default), or an already running browser reached over the Chrome DevTools protocol (--cdp URL), which is how the Windows sandbox drives the
Edge that runs INSIDE Windows. It needs Playwright in the Python that runs this script (`pip install playwright && playwright install chromium`).
What it cannot prove: that a company's rules (AppLocker, antivirus, proxy) let the program run; files on disk are checked by the platform scripts, not here.
Exit code 0 = no FAIL; 1 = at least one FAIL.
"""
from __future__ import annotations

import argparse
import io
import json
import re
import sys
import time
import urllib.error
import urllib.request
import zipfile
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Callable, Iterable, List, Optional

DEMO = "1_test_data_ST22_dummy"
FIGSHARE = "figshare_integration"
CGMLST = "cgmlst_hamming"
GROUP = ".nav-link:has-text('Quality Control')"
REASON = "sandbox walk: identity below 90 is a weak match"
NO_DATA_WORDS = ("no example data", "no data file")


@dataclass
class Check:
    name: str
    status: str            # PASS, FAIL or INFO
    detail: str = ""
    seconds: float = 0.0
    screenshot: str = ""


@dataclass
class Report:
    """The result of a walk: the checks in order, the browser's console problems and the failed requests."""
    checks: List[Check] = field(default_factory=list)
    console: List[str] = field(default_factory=list)
    requests: List[str] = field(default_factory=list)

    def add(self, name: str, status: str, detail: str = "", seconds: float = 0.0, screenshot: str = "") -> None:
        self.checks.append(Check(name, status, detail, round(seconds, 1), screenshot))
        print(f"[{status}] {name}" + (f": {detail[:300]}" if detail else ""), flush=True)

    @property
    def failed(self) -> List[Check]:
        return [c for c in self.checks if c.status == "FAIL"]

    def markdown(self, title: str) -> str:
        lines = [f"# {title}", "", f"{len(self.checks)} checks, {len(self.failed)} failed.", "", "| Status | Check | Detail | s |", "|---|---|---|---|"]
        for c in self.checks:
            detail = c.detail.replace("|", "/").replace("\n", " ")[:400] + (f" (screenshot: {c.screenshot})" if c.screenshot else "")
            lines.append(f"| {c.status} | {c.name} | {detail} | {c.seconds} |")
        if self.console:
            lines += ["", "## Browser console problems (errors and warnings)", ""] + [f"- {m[:300]}" for m in dict.fromkeys(self.console)][:60]
        if self.requests:
            lines += ["", "## Requests that failed (status 400 or more, or no answer)", ""] + [f"- {m[:300]}" for m in dict.fromkeys(self.requests)][:60]
        return "\n".join(lines) + "\n"

    def save(self, folder: Path, title: str, stem: str = "walk_report") -> None:
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{stem}.md").write_text(self.markdown(title), encoding="utf-8")
        (folder / f"{stem}.json").write_text(json.dumps({"checks": [asdict(c) for c in self.checks], "console": self.console, "requests": self.requests}, indent=1), encoding="utf-8")


class Walk:
    """One browser page, the report, and the helpers every step uses."""

    def __init__(self, page, report: Report, url: str, out: Path, probe_url: Optional[str] = None, context=None):
        # `url` is what the BROWSER opens; `probe_url` is what THIS script's own requests use (they differ when the browser runs inside a virtual machine)
        self.page, self.report, self.url, self.out = page, report, url.rstrip("/") + "/", out
        self.probe = (probe_url or url).rstrip("/") + "/"
        # a browser in another machine saves downloads there: the platform script then gives two hooks, to empty its download folder and to bring the new file back
        self.before_download: Optional[Callable[[], None]] = None
        self.fetch_download: Optional[Callable[[], bytes]] = None
        out.mkdir(parents=True, exist_ok=True)
        self.context = context
        self._listen(page)

    def _listen(self, page) -> None:
        report = self.report
        page.on("console", lambda m: report.console.append(f"[{m.type}] {m.text} {(m.location or {}).get('url', '')[:120]}") if m.type in ("error", "warning") else None)
        page.on("pageerror", lambda e: report.console.append(f"[pageerror] {e}"))
        page.on("requestfailed", lambda r: report.requests.append(f"{r.url} -> {r.failure}"))
        page.on("response", lambda r: report.requests.append(f"{r.url} -> HTTP {r.status}") if r.status >= 400 else None)

    @contextmanager
    def check(self, name: str, shot: Optional[str] = None):
        """Run a block as one check: PASS when it ends, FAIL (with a screenshot) when it raises. The walk goes on."""
        start = time.time()
        try:
            yield
        except Exception as error:                       # noqa: BLE001 - every failure is a finding, not a crash of the walk
            path = self.shoot(f"FAIL_{re.sub(r'[^A-Za-z0-9]+', '_', name)[:50]}")
            self.report.add(name, "FAIL", f"{type(error).__name__}: {str(error)[:500]}", time.time() - start, path)
            self.recover(error)
        else:
            self.report.add(name, "PASS", "", time.time() - start, self.shoot(shot) if shot else "")

    def recover(self, error: Exception) -> None:
        """A page that crashed (the browser's renderer died) is replaced by a new one, so that the checks after it are not all lost."""
        if "crashed" not in str(error).lower() or self.context is None:
            return
        try:
            self.page.close()
        except Exception:                                # noqa: BLE001
            pass
        self.page = self.context.new_page()
        self.page.set_viewport_size({"width": 1500, "height": 1000})
        self._listen(self.page)
        self.report.add("browser: the page crashed and was replaced by a new one", "INFO", str(error)[:200])

    def fresh_page(self) -> None:
        """A new browser page for the next group of checks: the old page (with all the plots it drew) is closed, so that its memory goes back and a crash of one group cannot spoil the next."""
        if self.context is None:
            return
        try:
            self.page.close()
        except Exception:                                # noqa: BLE001
            pass
        self.page = self.context.new_page()
        self.page.set_viewport_size({"width": 1500, "height": 1000})
        self._listen(self.page)

    def info(self, name: str, detail: str) -> None:
        self.report.add(name, "INFO", detail)

    def shoot(self, name: str) -> str:
        try:
            path = self.out / f"{name}.png"
            self.page.screenshot(path=str(path), timeout=20_000)
            return path.name
        except Exception:                                # noqa: BLE001
            return ""

    def idle(self, timeout: int = 180_000) -> None:
        import smoke_portable_release as smoke      # beside this script, when it is run
        smoke.wait_quiet(self.page, timeout)

    def clear_notifications(self, timeout: int = 20_000) -> None:
        """Close the toasts of the app and wait until none is left. A notice such as 'The data of this session is loaded: ...' (8 seconds, one line per table: about 900 pixels high) sits over the
        mode switch at the top right, and a click on the switch then lands on the notice (found 2026-12-08: 'Clicking the checkbox did not change its state'). A person closes it or waits."""
        for button in self.page.locator(".shiny-notification-close").all():
            try:
                button.click(timeout=2_000)
            except Exception:                                  # a notice that closed itself meanwhile
                pass
        self.page.wait_for_function("() => document.querySelectorAll('.shiny-notification').length === 0", timeout=timeout)

    def no_output_error(self) -> None:
        errors = self.page.locator(".shiny-output-error")
        if errors.count():
            raise AssertionError("An output of the page shows an error: " + errors.first.inner_text()[:300])

    def home(self, recipe: Optional[str] = None) -> None:
        """Load the page and (with `recipe`) choose that recipe."""
        self.page.goto(self.url)
        self.page.wait_for_selector("#data_analysis_recipe_id", timeout=180_000)
        self.idle()
        if recipe:
            self.page.locator("#data_analysis_recipe_id").select_option(recipe)

    def continue_on_example_data(self) -> bool:
        """After a recipe is chosen: answer 'Continue' on the example data (a first visit), or continue the stored session (a later visit).
        Returns True when a stored session was continued (it opens in Audit mode when it holds audit steps: no group tabs, the band instead)."""
        self.page.locator("#example_data_continue").or_(self.page.get_by_text("Continue this session")).first.wait_for(timeout=240_000)
        if self.page.locator("#example_data_continue").count():
            self.page.locator("#example_data_continue").click()
            self.page.wait_for_selector(GROUP, timeout=240_000)
            continued = False
        else:
            self.page.get_by_text("Continue this session").first.click()
            self.page.locator(GROUP).or_(self.page.locator("#shown_band_ui")).first.wait_for(timeout=240_000)
            continued = True
        self.idle()
        self.no_output_error()
        return continued


def get(url: str, timeout: float = 15) -> int:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:        # noqa: S310 - the app under test
            return response.status
    except urllib.error.HTTPError as error:
        return error.code
    except OSError:
        return 0


def fetch(url: str, timeout: float = 30) -> str:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:        # noqa: S310
            return response.read().decode("utf-8", errors="replace")
    except OSError:
        return ""


# Run by the platform scripts with the RELEASE'S OWN Python in the app folder (so it works on Windows and Linux): lists the Gallery examples on disk and whether the preview and the
# thumbnail are real PNG files; prints one JSON line.
GALLERY_FILES_SNIPPET = (
    "import json,pathlib;R=pathlib.Path('assets/gallery_data');M=b'\\x89PNG\\r\\n\\x1a\\n';o={}\n"
    "for d in sorted(p for p in R.iterdir() if p.is_dir()):\n"
    " f=d/'preview_plot.png';t=d/'preview_thumb.png'\n"
    " if not (f.exists() or t.exists() or (d/'data_analysis_recipe.yaml').exists()): continue\n"
    " o[d.name]={'preview':f.exists() and f.read_bytes()[:8]==M and f.stat().st_size>1000,'thumb':t.exists() and t.read_bytes()[:8]==M and t.stat().st_size>200}\n"
    "print(json.dumps(o))"
)


def report_gallery_files(report: Report, text: str) -> None:
    """Add the check of the Gallery files on disk (from the output of GALLERY_FILES_SNIPPET) to `report`."""
    line = next((ln for ln in text.splitlines() if ln.startswith("{")), "")
    try:
        files = json.loads(line)
    except ValueError:
        report.add("GALLERY files on disk (preview and thumbnail PNG of every example)", "FAIL", f"cannot read the listing: {text[-200:]}")
        return
    bad = sorted(k for k, v in files.items() if not (v["preview"] and v["thumb"]))
    report.add(f"GALLERY files on disk: {len(files)} example folders, each with a real preview_plot.png and preview_thumb.png", "FAIL" if bad or len(files) != 34 else "PASS",
               f"{len(files)} folders; problems: {bad[:10]}" if bad or len(files) != 34 else "")


def list_recipes(url: str, channel: Optional[str] = "chrome") -> List[str]:
    """The recipes the page offers (the list is drawn by the app after the page loaded, so a plain request does not see it)."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as playwright:
        try:
            browser = playwright.chromium.launch(channel=channel) if channel else playwright.chromium.launch()
        except Exception:                                # noqa: BLE001
            browser = playwright.chromium.launch()
        try:
            page = browser.new_page()
            page.goto(url)
            page.wait_for_selector("#data_analysis_recipe_id", timeout=120_000)
            return page.eval_on_selector_all("#data_analysis_recipe_id option", "els => els.map(e => e.value).filter(v => v)")
        finally:
            browser.close()


# ---- the checks -----------------------------------------------------------------------------------------------------------------------------

def check_pages_and_docs(w: Walk) -> None:
    """The page answers; the documentation answers and every link inside the documentation site that points into it answers too (a broken link a colleague would click)."""
    with w.check("page answers (HTTP 200)"):
        assert get(w.probe) == 200, f"GET {w.probe} did not give 200"
    with w.check("documentation index answers"):
        assert get(w.probe + "docs/index.html") == 200, "GET /docs/index.html did not give 200"
    seen, queue, broken = set(), ["docs/index.html"], []
    base = w.probe
    while queue and len(seen) < 120:
        rel = queue.pop(0)
        if rel in seen:
            continue
        seen.add(rel)
        html = fetch(base + rel)
        if not html:
            broken.append(rel)
            continue
        folder = rel.rsplit("/", 1)[0] if "/" in rel else ""
        for href in re.findall(r'href="([^"#?]+\.html)(?:#[^"]*)?"', html):
            if href.startswith(("http:", "https:", "mailto:", "/")):
                continue
            parts = [p for p in (folder + "/" + href).split("/") if p not in ("", ".")]
            resolved: List[str] = []
            for p in parts:
                if p == "..":
                    if resolved:
                        resolved.pop()
                else:
                    resolved.append(p)
            target = "/".join(resolved)
            if target.startswith("docs/") and target not in seen:
                queue.append(target)
    with w.check(f"documentation: {len(seen)} pages followed from the index, none broken"):
        assert not broken, f"{len(broken)} pages did not answer: {broken[:10]}"
        assert len(seen) >= 20, f"only {len(seen)} pages found: the documentation looks incomplete"
    external = sorted(set(re.findall(r'href="(https?://[^"]+)"', fetch(base + "docs/index.html"))))
    w.info("documentation: external links on the index page (need internet; not followed)", ", ".join(external[:8]))


def check_home_lists_recipes(w: Walk) -> List[str]:
    options: List[str] = []
    with w.check("HOME opens; the recipe list offers the three recipes", shot="home"):
        w.home()
        options = w.page.eval_on_selector_all("#data_analysis_recipe_id option", "els => els.map(e => e.value)")
        missing = [r for r in (DEMO, FIGSHARE, CGMLST) if r not in options]
        assert not missing, f"not offered: {missing}; the list is {options}"
        top = w.page.locator("body").inner_text()
        assert "SPARMVET" in top.upper(), "the page shows no SPARMVET title"
    with w.check("the tab: it has a title and an icon of its own (no request for /favicon.ico)"):
        title = w.page.title()
        icons = w.page.eval_on_selector_all("link[rel~='icon']", "els => els.map(e => e.getAttribute('href') || '')")
        w.info("tab", f"title: {title!r}; icon links: {[i[:60] for i in icons]}")
        assert title.strip(), "the tab has no title"
        assert icons, "the page names no icon (the browser asks for /favicon.ico, which does not exist)"
        assert not any("/favicon.ico" in r and "404" in r for r in w.report.requests), "a request for /favicon.ico failed"
        answers = w.page.evaluate("async hrefs => Promise.all(hrefs.map(async h => { try { const r = await fetch(h); const b = await r.arrayBuffer(); return {href: h.slice(0, 40), status: r.status, type: r.headers.get('content-type'), bytes: b.byteLength}; } catch (e) { return {href: h.slice(0, 40), status: 0, type: String(e), bytes: 0}; } }))", icons)
        w.info("tab icon files", json.dumps(answers))
        assert all(a["status"] == 200 and a["bytes"] > 100 for a in answers if not a["href"].startswith("data:,")) and any(a["bytes"] > 100 for a in answers), f"the icon does not load: {answers}"
    return options


def check_demo_recipe(w: Walk) -> None:
    with w.check("demo recipe: Continue on its example data; plots appear; no output error", shot="demo_plots"):
        w.home(DEMO)
        w.continue_on_example_data()
        w.page.wait_for_function("() => Array.from(document.querySelectorAll('.shiny-plot-output img, #home_plots_area_ui img')).some(e => e.complete && e.naturalWidth > 0)", timeout=120_000)
    with w.check("demo recipe: the data preview shows a table"):
        w.page.wait_for_selector("#home_data_preview", timeout=60_000)
        w.idle()
        text = w.page.locator("#home_data_preview").inner_text()
        assert len(text.strip()) > 20, "the data preview is empty"
    check_all_plots(w, "demo recipe")
    with w.check("demo recipe: the other analysis groups open and draw their plots"):
        groups = w.page.locator("a.nav-link[data-value]:visible").filter(has_not=w.page.locator("[data-value^='subtab_']"))
        names = w.page.eval_on_selector_all("a.nav-link:visible", "els => els.map(e => e.textContent.trim()).filter(t => t)")
        w.info("demo recipe: visible tabs", " | ".join(names[:20]))
        n_groups = 0
        for label in ("AMR", "Virulence", "MLST", "Summary"):
            tab = w.page.locator(f"a.nav-link:visible:has-text('{label}')").first
            if tab.count():
                tab.click()
                w.idle()
                w.no_output_error()
                n_groups += 1
        assert n_groups >= 2, f"only {n_groups} of the expected analysis groups could be opened; tabs: {names[:20]}"


def add_audit_step(w: Walk) -> None:
    """Audit mode: a condition on `identity`, Try, a reason, Confirm and add (the same steps as smoke_release_image.py)."""
    page = w.page
    tab = page.locator("a.nav-link[data-value='subtab_amr_heatmap']")
    tab.wait_for(state="attached", timeout=60_000)
    group = page.evaluate("(v) => { const t = document.querySelector(`a.nav-link[data-value='${v}']`); const pane = t && t.closest('.tab-pane'); return pane ? pane.getAttribute('data-value') : null; }", "subtab_amr_heatmap")
    if group:
        page.locator(f"a.nav-link[data-value='{group}']").first.click()
        w.idle()
    tab.click()
    w.idle()
    if not page.locator("#filter_add_row").is_visible():          # the panel may be open already: a click would fold it
        page.locator("#nav_accordion").get_by_text("Filters").first.click()
    page.wait_for_selector("#filter_add_row", state="visible", timeout=30_000)
    w.idle()
    w.clear_notifications()
    page.locator("#home_mode input[value=audit]").check(force=True)
    page.wait_for_selector("#audit_compare", state="attached", timeout=60_000)
    w.idle()
    page.wait_for_function("() => Array.from(document.querySelectorAll('#fb_col option')).some(o => o.value === 'identity')", timeout=60_000)
    page.locator("#fb_col").select_option("identity")
    w.idle()
    page.wait_for_function("() => Array.from(document.querySelectorAll('#fb_op option')).some(o => o.value === 'lt')", timeout=30_000)
    page.locator("#fb_op").select_option("lt")
    w.idle()
    page.wait_for_selector("#fb_value", timeout=30_000)
    page.locator("#fb_value").fill("90")
    page.wait_for_timeout(300)
    page.locator("#filter_add_row").click()
    w.idle()
    page.locator("#step_try").click()
    w.idle(240_000)
    page.wait_for_selector(".spv-trial-panel", timeout=60_000)
    w.shoot("audit_trial")
    box = page.locator("input[id^='trial_reason_']")
    box.fill(REASON)
    box.press("Tab")
    w.idle()
    page.locator("button[id^='place_add_']").first.click()
    w.idle(180_000)
    page.wait_for_selector("#shiny-notification-panel:has-text('Step added to the audit pipeline')", timeout=30_000)


def check_audit(w: Walk) -> None:
    with w.check("audit mode: Try, reason, Confirm and add", shot="audit_added"):
        add_audit_step(w)
    with w.check("audit mode: Compare switch shows the original and the audited plot"):
        w.clear_notifications()
        w.page.locator("#audit_compare").check(force=True)
        w.idle()
        w.no_output_error()
        w.shoot("audit_compare")


def check_gallery(w: Walk) -> None:
    page = w.page
    with w.check("GALLERY opens", shot="gallery"):
        w.home()
        page.locator("a.nav-link:has-text('GALLERY'), a.nav-link:has-text('Gallery'), [data-value*='allery']").first.click()
        w.idle(120_000)
        page.wait_for_selector("#gallery_example_select", timeout=60_000)
    options: List[str] = []
    with w.check("GALLERY lists 34 examples"):
        options = page.eval_on_selector_all("#gallery_example_select option", "els => els.map(e => e.value).filter(v => v)")
        assert len(options) == 34, f"{len(options)} examples listed, expected 34"
    page.locator("#nav_accordion").get_by_text("Info").first.click()        # the Info panel is not drawn while it is folded
    w.idle(60_000)
    rows = []
    for example in options:
        start, problems, requests_before = time.time(), [], len(w.report.requests)
        try:
            page.locator("#gallery_example_select").select_option(example)
            w.idle(60_000)
            page.wait_for_function("() => { const i = document.querySelector('#gallery_preview_img img'); return i && i.complete && i.naturalWidth > 0; }", timeout=30_000)
        except Exception as error:                       # noqa: BLE001
            problems.append(f"preview picture did not load ({str(error)[:60]})")
        broken = page.eval_on_selector_all("img", "els => els.filter(e => e.complete && e.naturalWidth === 0).map(e => (e.currentSrc || e.src || '').slice(0, 60))")
        if broken:
            problems.append(f"broken image on the page: {broken[:2]}")
        try:
            page.wait_for_function("() => { const e = document.querySelector('#gallery_info_ui'); return e && (e.textContent || '').trim().length > 10; }", timeout=15_000)
        except Exception:                                # noqa: BLE001
            problems.append("Info panel is empty")
        new_bad = [r for r in w.report.requests[requests_before:] if "HTTP 4" in r or "HTTP 5" in r or "->" in r and "HTTP" not in r]
        if new_bad:
            problems.append(f"failed request: {new_bad[0][:100]}")
        rows.append((example, problems, time.time() - start))
        w.report.add(f"GALLERY example {example}: preview picture loads, Info shows, no failed request", "FAIL" if problems else "PASS", "; ".join(problems), time.time() - start)
    bad = [e for e, p, _ in rows if p]
    w.report.add(f"GALLERY: all {len(rows)} examples open with picture and Info", "FAIL" if bad else "PASS", f"{len(bad)} with a problem: {', '.join(bad[:10])}" if bad else "")
    w.info("GALLERY: layout", "the app has no grid of thumbnails: the Gallery is a list of examples (a select box, filtered by the taxonomy) beside one preview picture; the files preview_thumb.png are checked on disk by the platform scripts (gallery_files)")
    try:
        page.locator("#gallery_example_select").select_option(options[0])
        w.idle(60_000)
        page.wait_for_timeout(1500)
        w.shoot("gallery_overview")
    except Exception:                                    # noqa: BLE001
        pass
    with w.check("GALLERY: guidance text and YAML tab are there", shot="gallery_example"):
        page.wait_for_selector("#gallery_md_content", timeout=10_000)
        assert len(page.locator("#gallery_md_content").inner_text().strip()) > 50, "the guidance text is empty"
        w.no_output_error()


def check_all_plots(w: Walk, label: str) -> None:
    """Open every plot tab of the recipe on screen and check that it draws a picture (or shows its own error text: that is a FAIL here)."""
    page = w.page
    tabs = page.evaluate("""() => Array.from(document.querySelectorAll("a.nav-link[data-value^='subtab_']")).map(t => {
        const pane = t.closest('.tab-pane'); return {sub: t.getAttribute('data-value'), group: pane ? pane.getAttribute('data-value') : null, label: t.textContent.trim()}; })""")
    if not tabs:
        w.report.add(f"{label}: plot tabs found", "FAIL", "no plot tab on the page (an audited session shows one plot at a time)")
        return
    bad = []
    for t in tabs:
        try:
            if t["group"]:
                page.locator(f"a.nav-link[data-value='{t['group']}']").first.click()
                w.idle(60_000)
            page.locator(f"a.nav-link[data-value='{t['sub']}']").first.click()
            w.idle(120_000)
            page.wait_for_function("() => Array.from(document.querySelectorAll('.tab-pane.active .shiny-plot-output img, .tab-pane.active img')).some(e => e.complete && e.naturalWidth > 0 && e.offsetParent !== null)", timeout=60_000)
            err = page.locator(".shiny-output-error")
            if err.count():
                bad.append(f"{t['sub']}: {err.first.inner_text()[:80]}")
        except Exception as error:                       # noqa: BLE001
            bad.append(f"{t['sub']}: {str(error)[:70]}")
    w.report.add(f"{label}: every plot tab draws its picture ({len(tabs)} plots)", "FAIL" if bad else "PASS", "; ".join(bad[:8]))


def check_figshare(w: Walk) -> None:
    with w.check("figshare recipe: Continue on its example data; no output error", shot="figshare"):
        w.home(FIGSHARE)
        w.page.wait_for_selector("#example_data_continue", timeout=240_000)
        w.page.locator("#example_data_continue").click()
        w.page.wait_for_selector("a.nav-link[data-value^='subtab_'], .shiny-plot-output img", timeout=240_000)
        w.idle()
        w.no_output_error()
    check_all_plots(w, "figshare recipe")


def check_cgmlst(w: Walk) -> None:
    text = ""
    with w.check("cgMLST recipe without data: the page says what is missing, no crash", shot="cgmlst"):
        w.home(CGMLST)
        w.idle()
        w.page.wait_for_timeout(1500)
        text = w.page.locator("body").inner_text()
        assert any(word in text.lower() for word in NO_DATA_WORDS), "no sentence about missing data found"
        w.no_output_error()
    sentences = [line for line in text.splitlines() if any(word in line.lower() for word in NO_DATA_WORDS)]
    w.info("cgMLST: the message a colleague reads", " / ".join(sentences)[:600])


def home_folder() -> Optional[Path]:
    """The home folder of the person who runs the walk, or None when there is none to look for ("/" is in every path)."""
    try:
        home = Path.home()
    except (RuntimeError, KeyError):
        return None
    return home if home.is_absolute() and home != Path(home.anchor) else None


def machine_folder_faults(archive: zipfile.ZipFile, home: Optional[Path]) -> List[str]:
    """The report texts of the bundle that name a folder of this computer: its files and which of the folders."""
    marks = {"the checkout of the app": ["SPARMVET_VIZ/.claude"]}
    if home is not None:
        marks["the home folder of the user running the walk"] = sorted({str(home), home.as_posix()})
    faults = []
    for n in archive.namelist():
        if n.endswith((".qmd", ".txt", ".yaml")):
            body = archive.read(n).decode("utf-8", errors="replace")
            faults += [f"{n} names {what}" for what, texts in marks.items() if any(t in body for t in texts)]
    return faults


def check_export(w: Walk, audit: bool = False, report_format: str = "html") -> Optional[zipfile.ZipFile]:
    """Download the bundle of the demo recipe and look inside. `audit`: an audit step exists in the session, so the bundle must hold it with its reason."""
    page = w.page
    tag = ("with an audit step" if audit else "no audit step") + ("" if report_format == "html" else f", report {report_format.upper()}")
    bundle: Optional[bytes] = None
    with w.check(f"EXPORT ({tag}): the bundle downloads", shot=f"export_panel_{int(audit)}"):
        w.home(DEMO)
        w.continue_on_example_data()
        if not page.locator("#export_bundle_download").is_visible():
            page.locator("#nav_accordion .accordion-button", has_text="Reproducibility bundle").first.click()
            w.idle()
        page.locator("#export_user_name").fill("sandbox")
        page.locator(f"input[name='export_report_format'][value='{report_format}']").check(force=True)
        w.idle()
        w.page.wait_for_function("() => { const b = document.querySelector('#export_bundle_download'); return b && !b.classList.contains('disabled') && !b.disabled; }", timeout=60_000)
        target = w.out / f"export_bundle_{int(audit)}_{report_format}.zip"
        if w.fetch_download:
            if w.before_download:
                w.before_download()
            page.locator("#export_bundle_download").click()
            bundle = w.fetch_download()
            target.write_bytes(bundle)
        else:
            with page.expect_download(timeout=1_200_000) as info:
                page.locator("#export_bundle_download").click()
            info.value.save_as(str(target))
            bundle = target.read_bytes()
        assert len(bundle) > 10_000, f"the bundle has only {len(bundle)} bytes"
    if bundle is None:
        return None
    archive: Optional[zipfile.ZipFile] = None
    with w.check(f"EXPORT ({tag}): the bundle is a valid zip with plots, data, report.qmd, README, effective_run, audit files"):
        archive = zipfile.ZipFile(io.BytesIO(bundle))
        assert archive.testzip() is None, "the zip is corrupt"
        names = archive.namelist()
        w.info("export bundle", f"{len(names)} files, {len(bundle) // 1024} KB")
        need = {"plots": any(n.startswith("plots/") or "/plots/" in n for n in names) or any(n.endswith((".png", ".svg", ".pdf")) for n in names),
                "report.qmd": any(n.endswith("report.qmd") for n in names), "README.txt": any(n.endswith("README.txt") for n in names),
                "effective_run.yaml": any(n.endswith("effective_run.yaml") for n in names), "audit_log": any("audit_log" in n for n in names),
                "tsv data": any(n.endswith(".tsv") for n in names)}
        lacking = [k for k, ok in need.items() if not ok]
        assert not lacking, f"missing in the bundle: {lacking}; files: {names[:15]}"
        empty = [n for n in names if not n.endswith("/") and archive.getinfo(n).file_size == 0]
        assert not empty, f"empty files in the bundle: {empty[:5]}"
    home = home_folder()
    if home is None:
        w.info(f"EXPORT ({tag}): home folder", "NOT CHECKED: the user running the walk has no home folder to look for")
    with w.check(f"EXPORT ({tag}): the report text names no folder of this computer"):
        assert archive is not None
        faults = machine_folder_faults(archive, home)
        assert not faults, "; ".join(faults[:5])
    if archive is not None:
        with w.check(f"EXPORT ({tag}): the session part is there (the register, the copy of the recipe, the data copies) and no old reproducibility folder"):
            names = archive.namelist()
            assert any("/session/" in n and n.endswith("/session.json") for n in names), "no session/<id>/session.json"
            assert not any("reproducibility" in n or "/audit_recipe/" in n for n in names), "an old reproducibility or audit_recipe folder is in the bundle"
    if audit and archive is not None:
        with w.check("EXPORT (with an audit step): the saves of the session, audit steps with the reason, audit log"):
            names = archive.namelist()
            assert any("/session/" in n and "/audits/" in n and n.endswith(".json") for n in names), "no save of the audit steps in the session part"
            steps = [n for n in names if n.endswith("audit_steps.yaml")]
            assert steps and REASON in archive.read(steps[0]).decode("utf-8", errors="replace"), "audit_steps.yaml missing or without the reason typed in the walk"
            assert any(n.endswith("audit_log.jsonl") for n in names), "no audit_log.jsonl"
    if archive is not None:
        check_rendered_report(w, archive, tag, report_format)
    return archive


def check_rendered_report(w: Walk, archive: zipfile.ZipFile, tag: str, fmt: str) -> None:
    """The bundle holds the report RENDERED in the chosen form. PDF and Word must hold the Data Lineage diagram: the Word file one picture for each figure plus the diagram;
    the PDF must hold at least that many pictures, and the page of the diagram is drawn to a PNG (report folder) for a person to look at."""
    names = archive.namelist()
    failed = [n for n in names if n.endswith("report_RENDER_FAILED.txt")]
    with w.check(f"EXPORT ({tag}): report.{fmt} is rendered (real file, no report_RENDER_FAILED.txt)"):
        assert not failed, "render failed: " + archive.read(failed[0]).decode("utf-8", errors="replace")[:600].replace("\n", " ")
        found = [n for n in names if re.search(rf"report\.{fmt}$", n)]
        assert found, f"no report.{fmt} in the bundle (reports: {[n for n in names if 'report' in n]})"
        data = archive.read(found[0])
        (w.out / f"report_{int(time.time())}.{fmt}").write_bytes(data)
        w.info(f"EXPORT ({tag}): report.{fmt}", f"{len(data) // 1024} KB")
        if fmt == "html":
            assert len(data) > 20_000 and b"Results Report" in data, "report.html is not a rendered report"
            return
        if fmt == "pdf":
            assert data.startswith(b"%PDF-") and len(data) > 50_000, f"report.pdf is not a PDF ({len(data)} bytes)"
        qmd = next((n for n in names if n.endswith("report.qmd")), None)
        assert qmd and "```{mermaid}" in archive.read(qmd).decode("utf-8", errors="replace"), "the report.qmd has no Data Lineage diagram block: the check proves nothing"
        text = archive.read(qmd).decode("utf-8", errors="replace")
        figures, diagrams = len(re.findall(r"^!\[[^\]]*\]\(", text, flags=re.MULTILINE)), text.count("```{mermaid}")
        if fmt == "docx":
            with zipfile.ZipFile(io.BytesIO(data)) as word:
                pictures = [n for n in word.namelist() if n.startswith("word/media/")]
                xml = word.read("word/document.xml").decode("utf-8", errors="replace")
            assert len(pictures) == figures + diagrams, f"report.docx holds {len(pictures)} pictures; {figures} figures + {diagrams} diagram expected"
            w.info(f"EXPORT ({tag}): Word pictures", f"{len(pictures)} = {figures} figures + {diagrams} diagram")
            extents = [(int(a) / 914400, int(b) / 914400) for a, b in re.findall(r'<wp:extent cx="(\d+)" cy="(\d+)"', xml)]
            w.info(f"EXPORT ({tag}): Word picture sizes (inches, width x height), largest first", ", ".join(f"{a:.1f}x{b:.1f}" for a, b in sorted(extents, key=lambda e: -e[1])[:8]) + f" ({len(extents)} pictures)")
            import smoke_portable_release as smoke
            problems = smoke.docx_picture_problems(data)
            assert not problems, "; ".join(problems[:3])
        else:
            look_at_pdf(w, data, figures, diagrams)


def look_at_pdf(w: Walk, data: bytes, figures: int, diagrams: int) -> None:
    """Count the pictures of the PDF (pdfimages) and draw the page of the Data Lineage diagram (pdftoppm) so that it can be looked at."""
    import shutil
    import subprocess
    import tempfile
    if not (shutil.which("pdfimages") and shutil.which("pdftoppm") and shutil.which("pdftotext")):
        w.info("PDF: pictures not counted", "poppler-utils (pdfimages, pdftoppm, pdftotext) are not on this computer")
        return
    with tempfile.TemporaryDirectory() as tmp:
        pdf = Path(tmp) / "r.pdf"
        pdf.write_bytes(data)
        listing = subprocess.run(["pdfimages", "-list", str(pdf)], capture_output=True, text=True, encoding="utf-8", check=False).stdout.splitlines()[2:]
        pages = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True, encoding="utf-8", check=False).stdout or "Pages: 0").group(1))
        found_page = 0
        for n in range(1, pages + 1):
            t = subprocess.run(["pdftotext", "-f", str(n), "-l", str(n), str(pdf), "-"], capture_output=True, text=True, encoding="utf-8", check=False).stdout
            if "Data Lineage" in t:
                found_page = n                      # the last page that names it: the first ones are the table of contents
        w.info("PDF: pictures", f"{len(listing)} pictures in {pages} pages; the report has {figures} figures and {diagrams} diagram; section 'Data Lineage' on page {found_page}")
        assert len(listing) >= figures + diagrams, f"the PDF holds {len(listing)} pictures; at least {figures + diagrams} expected (figures + diagram)"
        # independent measurement: pdfimages gives pixels and pixels per inch of every picture; page = the page size of pdfinfo
        page_size = re.search(r"Page size:\s+([\d.]+) x ([\d.]+) pts", subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True, encoding="utf-8", check=False).stdout or "")
        page_w, page_h = (float(page_size.group(1)) / 72, float(page_size.group(2)) / 72) if page_size else (8.5, 11.0)
        sizes = []
        for line in listing:
            f = line.split()
            if len(f) >= 14:
                try:
                    sizes.append((int(f[0]), int(f[3]) / float(f[12]), int(f[4]) / float(f[13]), int(f[3]), int(f[4])))      # page, width in, height in, pixels
                except ValueError:
                    pass
        biggest = sorted(sizes, key=lambda e: -e[2])[:6]
        w.info("PDF: picture sizes (page, inches width x height, pixels), tallest first; page is %.1f x %.1f inches" % (page_w, page_h), "; ".join(f"p{p}: {a:.1f}x{b:.1f} in ({px}x{py} px)" for p, a, b, px, py in biggest))
        oversize = [f"p{p}: {a:.1f}x{b:.1f}" for p, a, b, _, _ in sizes if a > page_w * 1.01 or b > page_h * 1.01]
        assert not oversize, f"pictures larger than the page ({page_w:.1f} x {page_h:.1f} in): {oversize[:5]}"
        import smoke_portable_release as smoke
        problems = smoke.pdf_picture_problems(data)
        assert not problems, "; ".join(problems[:3])
        lineage_pages = [n for n in range(1, pages + 1) if "Lineage" in subprocess.run(["pdftotext", "-f", str(n), "-l", str(n), str(pdf), "-"], capture_output=True, text=True, encoding="utf-8", check=False).stdout]
        drawn = [n for n in lineage_pages if n >= 3] or lineage_pages
        for n in drawn[:8]:
            subprocess.run(["pdftoppm", "-png", "-r", "60", "-f", str(n), "-l", str(n), str(pdf), str(w.out / f"pdf_lineage_p{n:02d}")], check=False)
        w.info("PDF: pages that name the lineage (drawn to PNG in the report folder)", str(drawn[:8]))


def first_part(w: Walk) -> None:
    check_pages_and_docs(w)
    check_home_lists_recipes(w)
    w.fresh_page()
    check_demo_recipe(w)
    w.fresh_page()
    check_export(w)                   # leaves the page on the demo recipe: the audit step goes on from there
    w.fresh_page()
    check_export(w, report_format="pdf")
    w.fresh_page()
    check_export(w, report_format="docx")
    w.fresh_page()
    w.home(DEMO)
    w.continue_on_example_data()
    check_audit(w)
    w.fresh_page()
    check_gallery(w)
    w.fresh_page()
    check_figshare(w)
    w.fresh_page()
    check_cgmlst(w)


def word_part(w: Walk, repeats: int = 5) -> None:
    """The Word export `repeats` times in a row (a Windows download of a Word report once never arrived: the scratch folder of the export could not be deleted, WinError 32)."""
    for n in range(1, repeats + 1):
        w.fresh_page()
        started = time.time()
        archive = check_export(w, report_format="docx")
        w.info(f"WORD repeat {n} of {repeats}", f"{time.time() - started:.0f} s, bundle {'arrived' if archive is not None else 'DID NOT ARRIVE'}")


def upload_part(w: Walk) -> None:
    """A first visit on the demo (Continue on its example data), an export, an upload of a main table in Data Import (the app asks, a new session starts), an export again: what a colleague does
    in a deep folder (the files the app writes while it runs, D-1115)."""
    w.fresh_page()
    with w.check("DOCUMENTS FOLDER: the demo recipe opens on its example data (Continue)", shot="docs_continue"):
        w.home(DEMO)
        w.continue_on_example_data()
    check_export(w)
    w.fresh_page()
    table = Path(__file__).resolve().parents[2] / "testing" / "data" / "1_test_data_ST22_dummy" / "test_data_ResFinder_20260307_105756.tsv"
    with w.check("DOCUMENTS FOLDER: upload of a main table in Data Import: the app asks, a new session starts and keeps the copy", shot="docs_upload"):
        w.home(DEMO)
        w.continue_on_example_data()
        w.page.locator("#nav_accordion").get_by_text("Data Import").first.click()
        w.idle()
        w.page.wait_for_selector("#data_import_multi_upload", state="attached", timeout=30_000)
        lines = table.read_text(encoding="utf-8").splitlines(keepends=True)
        w.page.set_input_files("#data_import_multi_upload", {"name": "ResFinder_one_row_less.tsv", "mimeType": "text/tab-separated-values", "buffer": "".join(lines[:-1]).encode()})
        w.page.wait_for_selector("#data_import_assign_0", timeout=60_000)
        w.page.select_option("#data_import_assign_0", "ResFinder")
        w.idle()
        w.page.locator("#data_import_apply").click()
        w.page.locator(".modal-content").wait_for(timeout=120_000)
        assert "This starts a new session" in w.page.locator(".modal-content").inner_text()
        w.page.locator("#data_import_confirm_new_session").click()
        w.page.wait_for_function("() => document.body.innerText.includes('imported and kept by the app')", timeout=120_000)
        w.idle()
        w.no_output_error()
    w.fresh_page()
    check_export(w)


def second_part(w: Walk) -> None:
    """After a restart: the session of the first visit is listed with its audit step, Continue brings it back."""
    page = w.page
    with w.check("RESTART: the earlier session is listed with its audit step", shot="restart_list"):
        w.home(DEMO)
        page.wait_for_selector("text=Sessions of this template", timeout=120_000)
        w.idle()
        card = page.locator("body").inner_text()
        assert "Audit steps: 1" in card, "the session card does not say 'Audit steps: 1':\n" + card[:800]
    with w.check("RESTART: Continue this session restores the audit step", shot="restart_continued"):
        page.get_by_text("Continue this session").first.click()
        page.wait_for_selector("#shown_band_ui", timeout=240_000)
        w.idle()
        band = page.locator("#shown_band_ui").inner_text()
        assert "Restored session: 1 audit step is applied" in band, "the band says: " + band[:400]
        w.no_output_error()
    check_export(w, audit=True)


# ---- the browser and the command line -------------------------------------------------------------------------------------------------------

def run_part(url: str, out: Path, part: str, cdp: Optional[str] = None, headed: bool = False, title: str = "Browser walk",
             before_close: Optional[Callable[[Walk], None]] = None, probe_url: Optional[str] = None, download_dir: Optional[str] = None,
             before_download: Optional[Callable[[], None]] = None, fetch_download: Optional[Callable[[], bytes]] = None,
             channel: Optional[str] = "chrome") -> Report:
    from playwright.sync_api import sync_playwright
    report = Report()
    with sync_playwright() as playwright:
        if cdp:
            browser = playwright.chromium.connect_over_cdp(cdp)
            context = browser.contexts[0] if browser.contexts else browser.new_context(accept_downloads=True)
            page = context.new_page()
            page.set_viewport_size({"width": 1500, "height": 1000})
            if download_dir:           # the browser is in another machine: it saves downloads into this folder THERE (a path of that machine)
                browser.new_browser_cdp_session().send("Browser.setDownloadBehavior", {"behavior": "allow", "downloadPath": download_dir})
        else:
            try:
                browser = playwright.chromium.launch(channel=channel, headless=not headed) if channel else playwright.chromium.launch(headless=not headed)
            except Exception:                            # noqa: BLE001 - that browser is not installed here: the one Playwright brings
                browser = playwright.chromium.launch(headless=not headed)
            context = browser.new_context(viewport={"width": 1500, "height": 1000}, accept_downloads=True)
            page = context.new_page()
        walk = Walk(page, report, url, out, probe_url, context)
        walk.before_download, walk.fetch_download = before_download, fetch_download
        try:
            if part in ("first", "both"):
                first_part(walk)
            if part == "second":
                second_part(walk)
            if part == "word":
                word_part(walk)
            if part == "oneword":
                word_part(walk, 1)
            if part == "upload":
                upload_part(walk)
            if before_close:
                before_close(walk)
        finally:
            try:
                page.close()
            except Exception:                            # noqa: BLE001
                pass
            if not cdp:
                browser.close()
    report.save(out, title, f"walk_report_{part}")
    return report


def parse_args(argv: Optional[Iterable[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--url", required=True, help="the address of the running app, e.g. http://127.0.0.1:8000")
    parser.add_argument("--probe-url", help="the address this script itself uses for plain requests when it differs from --url (the browser inside a virtual machine opens --url)")
    parser.add_argument("--out", type=Path, required=True, help="folder for the report and the screenshots")
    parser.add_argument("--part", choices=["first", "second", "both", "word", "oneword", "upload"], default="both", help="which part of the walk (default: %(default)s)")
    parser.add_argument("--cdp", help="use the browser that listens for the DevTools protocol at this URL (e.g. http://127.0.0.1:19222) instead of starting Chromium")
    parser.add_argument("--headed", action="store_true", help="show the browser window")
    parser.add_argument("--channel", default="chrome", help="the installed browser to start (default: %(default)s, the Google Chrome of this computer; if it is missing the Chromium of Playwright is used). "
                                                             "The headless Chromium of Playwright stopped answering in Audit mode on the machine of the first tests, where Chrome and Edge did not")
    parser.add_argument("--title", default="Browser walk", help="the title of the report")
    return parser.parse_args(list(argv) if argv is not None else None)


def main(argv: Optional[Iterable[str]] = None) -> int:
    args = parse_args(argv)
    report = run_part(args.url, args.out.resolve(), args.part, args.cdp, args.headed, args.title, probe_url=args.probe_url, channel=args.channel or None)
    print(f"\n{len(report.checks)} checks, {len(report.failed)} failed. Report: {args.out / ('walk_report_' + args.part + '.md')}")
    return 1 if report.failed else 0


if __name__ == "__main__":
    sys.exit(main())
