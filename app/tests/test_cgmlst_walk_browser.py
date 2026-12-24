"""The cgMLST demo flow end to end, one browser walk, and the rule of the result lines (Eve, 2026-12-06; D-1057 to D-1063, D-1022, D-0967, D-0720).

What the design expects (stated before the run, D-0561), on the template `cgmlst_hamming` (no example data) in a scratch recipes folder and a fresh user folder, developer app features:
1. choosing it: the tables wait, nothing is loaded, no example-data question, no session list (no session yet);
2. Data Import: the 2 small files assigned to `hamming` and `additional_information`, Apply: ONE result line that names both files; the three plots draw;
3. the large files make a NEW session (the dialog for other main data, then its yes): ONE result line that names the large files, the small files' line is gone, the dialog is closed;
4. another template and back: the list shows both sessions and nothing is loaded; the result lines of the earlier action are gone; Continue the small one loads ITS data, Continue the large
   one loads ITS data (never the other's, never "has no data file"); every Continue has ONE result line;
5. an export (always with the session part), re-imported through the Export panel: ONE report, the recipe leg matches; leaving the recipe takes the report away;
6. deleting a session: its card, its confirmation and every line about it are gone;
7. with a changed template: the list marks the older session and the notice comes first on Continue; "Keep my copy" ends the notice and its own result line is the only one.
After EACH step the visible result line of that step is shown and the result line of the step before is gone (idle -> action -> ONE result -> idle;
`ui_implementation_contract.md` section 14, "Result lines of the panels").

The cgMLST files are READ from the main checkout's USER_DIRECTORY (standing permit 2026-11-30), copied to a scratch folder, never to git; the test is skipped when they are absent.
Screenshots of the three plots on the small and the large data go to `tmpAI/cgmlst_walk/`.

Run: PYTHONPATH=.:$(ls -d libs/*/src | tr '\\n' ':') SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_cgmlst_walk_browser.py -q
"""
from __future__ import annotations

import io
import re
import shutil
import subprocess
import zipfile
from pathlib import Path

import pytest
import yaml
from playwright.sync_api import Page, expect

from app.tests.example_data_page import QUESTION, answer
from app.tests.test_home_no_recipe_at_start_browser import REPO, _App
from app.tests.test_shiny_smoke import OPENING_WAIT_MS, _open_app, _wait_session_groups_open, _wait_shiny
from app.tests.listed_data import copy_recipes

ANSWERS_THE_EXAMPLE_DATA_QUESTION = True      # the module drives every question by hand
ANSWERS_THE_SESSION_LIST = True

RECIPE = "cgmlst_hamming"
OTHER = "1_test_data_ST22_dummy"
OLD, NEW = "Typing QC", "Typing Checks"
LIST = "#home_session_list"
SMALL_NAMES = ("2026-11-27_Streptococcus_uberis_hamming_distance.tsv", "2026-11-27_Streptococcus_uberis_additional_information.tsv")
LARGE_NAMES = ("2026-11-27_Streptococcus_dysgalactiae_hamming_distance.tsv", "2026-11-27_Streptococcus_dysgalactiae_additional_information.tsv")
SHOTS = REPO / "tmpAI" / "cgmlst_walk"
RESULT_AREAS = "'.shiny-notification, #data_import_result, .modal-dialog, #home_template_notice'"


def _main_checkout() -> Path:
    out = subprocess.run(["git", "worktree", "list", "--porcelain"], cwd=REPO, capture_output=True, text=True).stdout
    return Path(out.splitlines()[0].split(" ", 1)[1])


DATA = _main_checkout() / "USER_DIRECTORY" / "demo_data" / "converted"
pytestmark = pytest.mark.skipif(not all((DATA / d / n).is_file() for d, names in (("small", SMALL_NAMES), ("large", LARGE_NAMES)) for n in names),
                                reason="the owner's small and large cgMLST files are not on this machine (USER_DIRECTORY/demo_data/converted)")


def _make_app(tmp):
    """One app on a scratch recipes folder and a FRESH user folder (never USER_DIRECTORY); a context manager."""
    tmp.mkdir(parents=True, exist_ok=True)
    user, recipes = tmp / "user", tmp / "recipes"
    user.mkdir()
    copy_recipes(REPO / "testing" / "recipes", recipes)
    for stray in recipes.glob(f"{RECIPE}_imported_*.yaml"):      # a bundle imported by an earlier run is not part of the walk
        stray.unlink()
    dep = yaml.safe_load((REPO / "testing/deployments/202612_demo_deployment.yaml").read_text())
    dep["locations"]["user_data"] = str(user)          # never USER_DIRECTORY
    dep["locations"]["data_analysis_recipes"] = str(recipes)
    path = tmp / "dep.yaml"
    path.write_text(yaml.safe_dump(dep))
    a = _App(path, tmp)
    a.env["SPARMVET_APP_FEATURES"] = "developer"
    a.user, a.tmp, a.recipes = user, tmp, recipes
    return a


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    with _make_app(tmp_path_factory.mktemp("cgmlst_walk")) as a:
        yield a


# -- what is on the screen -----------------------------------------------------------------------------------------------------------------------------

def _toasts(page: Page) -> list[str]:
    """The text of every notification now in the page: the result lines of the panels."""
    return page.evaluate("() => [...document.querySelectorAll('.shiny-notification')].map(e => e.textContent.trim())")


def _screen(page: Page) -> str:
    """Everything a result can be written in: the toasts, the report of the bundle import, the result block of Data Import, the dialog, the template notice."""
    return "\n".join(page.evaluate(f"() => [...document.querySelectorAll({RESULT_AREAS})].map(e => e.textContent.trim())"))


def _shows(page: Page, text: str, timeout: int = 60_000) -> None:
    try:
        page.wait_for_function(f"(t) => [...document.querySelectorAll({RESULT_AREAS})].some(e => e.textContent.includes(t))", arg=text, timeout=timeout)
    except Exception as exc:  # noqa: BLE001
        raise AssertionError(f"the result line with '{text}' did not come. On the screen: {_screen(page)[:1500]}") from exc


def _gone(page: Page, *texts: str) -> None:
    on_screen = _screen(page)
    for t in texts:
        assert t not in on_screen, f"the result line with '{t}' of an earlier step is still on the screen:\n{on_screen[:1800]}"


def _one(page: Page, text: str) -> None:
    """ONE result line carries `text`: a second line with it is a message that was not replaced."""
    n = sum(1 for t in _toasts(page) if text in t)
    assert n <= 1, f"{n} result lines carry '{text}': {_toasts(page)}"


# -- the app --------------------------------------------------------------------------------------------------------------------------------------------

def _tabs(page: Page) -> list[str]:
    return page.evaluate("() => [...document.querySelectorAll('#home_groups_nav .nav-link')].map(e => e.textContent.trim())")


def _choose(page: Page, recipe: str) -> None:
    page.locator("#data_analysis_recipe_id").select_option(recipe)
    page.wait_for_timeout(500)
    _wait_shiny(page, OPENING_WAIT_MS)
    page.wait_for_timeout(1500)
    _wait_shiny(page, OPENING_WAIT_MS)


def _registers(app):
    from app.modules import session_register as sr
    root = app.user / "SPARMVET-VIZ_APP" / "sessions"
    regs = [sr.read_register(p) for p in sorted(root.glob("s_*")) if (p / sr.REGISTER_FILE).is_file()] if root.is_dir() else []
    return [r for r in regs if r["data_analysis_recipe_id"] == RECIPE]      # the imported bundle makes a session of its own recipe


def _open_panel(page: Page, title: str, probe: str) -> None:
    if page.locator(probe).count() == 0 or not page.locator(probe).first.is_visible():
        page.locator("#nav_accordion .accordion-button").filter(has_text=title).first.click()
        _wait_shiny(page)


def _assign_and_apply(page: Page, app, folder: str, names) -> None:
    ups = app.tmp / f"ups_{folder}"
    ups.mkdir(exist_ok=True)
    for n in names:
        shutil.copyfile(DATA / folder / n, ups / n)
    _open_panel(page, "Data Import", "#data_import_multi_upload")
    page.set_input_files("#data_import_multi_upload", [str(ups / n) for n in names])
    page.wait_for_selector("#data_import_assign_1", timeout=30_000)
    rows = page.locator("#data_import_assignment_ui .border.rounded")
    for i in range(2):
        label = rows.nth(i).locator("small").first.inner_text()
        page.select_option(f"#data_import_assign_{i}", "hamming" if "hamming" in label else "additional_information")
    _wait_shiny(page)
    page.locator("#data_import_apply").click()


def _plot_tabs(page: Page, tab: str) -> None:
    page.wait_for_selector(f"#home_groups_nav .nav-link:has-text('{tab}')", timeout=OPENING_WAIT_MS)
    _wait_shiny(page, OPENING_WAIT_MS)


def _count_hue(path: Path, hue: str) -> int:
    """Pixels of a red or a blue tone (the points are drawn with some transparency, so the tone is light): grey and white are neither."""
    from PIL import Image
    pix = Image.open(path).convert("RGB")
    if hue == "red":
        return sum(1 for r, g, b in pix.getdata() if r - g > 40 and r - b > 40)
    return sum(1 for r, g, b in pix.getdata() if b - r > 25 and b - g > 15)


def _shoot_plots(page: Page, group: str, label: str) -> dict[str, tuple[int, int]]:
    """Open each plot of the two groups, check that it is drawn (no error in its place) and save its picture; returns the counts of red and blue pixels of each plot."""
    SHOTS.mkdir(parents=True, exist_ok=True)
    counts = {}
    for grp, plots in ((group, ("Isolates with missing alleles", "Percent of alleles typed per isolate")), ("Hamming distances", ("Hamming distances",))):
        page.locator(f"#home_groups_nav .nav-link:has-text('{grp}')").first.click()
        _wait_shiny(page, OPENING_WAIT_MS)
        for plot in plots:
            tab = page.locator(f".tab-pane.active .nav-link:has-text('{plot}')")
            if tab.count():
                tab.first.click()
                _wait_shiny(page, OPENING_WAIT_MS)
            page.wait_for_selector(".shiny-plot-output img:visible, .shiny-image-output img:visible", timeout=OPENING_WAIT_MS)
            page.wait_for_timeout(1500)
            errors = page.locator(".shiny-output-error:visible")
            assert errors.count() == 0, [errors.nth(i).inner_text()[:200] for i in range(errors.count())]
            png = SHOTS / f"{label}_{re.sub(r'[^a-z]+', '_', plot.lower()).strip('_')}.png"
            page.locator(".shiny-plot-output img:visible, .shiny-image-output img:visible").first.screenshot(path=str(png))
            counts[plot] = (_count_hue(png, "red"), _count_hue(png, "blue"))
    return counts


# -- the walk -------------------------------------------------------------------------------------------------------------------------------------------

def test_1_to_3_choose_upload_small_then_a_new_session_with_the_large_files(page: Page, app):
    # 1. choosing: the template has invented example data (D-1203), so HOME asks; the user answers "Replace it" and the tables wait
    _open_app(page, app.url)
    _choose(page, RECIPE)
    answer(page, "replace")
    expect(page.locator("#home_recipe_waiting_data")).to_contain_text("has no data file in this session yet", timeout=60_000)
    assert page.locator(QUESTION).count() == 0 and page.locator(LIST).count() == 0 and _tabs(page) == []
    _gone(page, "imported and kept")

    # 2. the small files: ONE result line naming both; the "Checking" line is replaced by it
    _assign_and_apply(page, app, "small", SMALL_NAMES)
    _shows(page, "file(s) imported and kept by the app", timeout=120_000)
    for n in SMALL_NAMES:
        _shows(page, n)
    _one(page, "file(s) imported and kept by the app")
    _gone(page, "Checking 2 file(s)")
    _plot_tabs(page, OLD)
    small = _shoot_plots(page, OLD, "small")
    assert len(_registers(app)) == 1
    assert small["Hamming distances"][0] == 0, f"the small data has no pair at 7 or less (distances 1067-1145): no red point, got {small['Hamming distances']}"
    assert small["Hamming distances"][1] > 0, "the points of the small data are blue"

    # 3. the large files: other main data, a NEW session: the question, its yes, ONE new result line
    _assign_and_apply(page, app, "large", LARGE_NAMES)
    expect(page.locator(".modal-dialog")).to_be_visible(timeout=60_000)
    page.locator("#data_import_confirm_new_session").click()
    expect(page.locator(".modal-dialog")).to_have_count(0, timeout=60_000)       # the dialog closes when its action ends
    for n in LARGE_NAMES:
        _shows(page, n, timeout=120_000)
    _one(page, "file(s) imported and kept by the app")
    _gone(page, *SMALL_NAMES)                       # the small files' line is replaced
    _plot_tabs(page, OLD)
    large = _shoot_plots(page, OLD, "large")
    assert len(_registers(app)) == 2
    assert large["Hamming distances"][0] > 0, f"the large data has pairs at 7 or less: some red points, got {large['Hamming distances']}"


def test_4_the_list_shows_both_sessions_and_each_continue_loads_its_own_data(page: Page, app):
    _choose(page, OTHER)
    _gone(page, "imported and kept", *LARGE_NAMES, *SMALL_NAMES)      # a change of recipe clears the result lines of the panels
    _choose(page, RECIPE)
    expect(page.locator(LIST)).to_be_visible(timeout=60_000)
    assert page.locator(f"{LIST} .spv-session-list-row").count() == 2
    assert _tabs(page) == [] and page.locator(".shiny-plot-output img").count() == 0, "nothing is loaded by the choice"
    _gone(page, "imported and kept", "The data of this session is loaded")

    page.locator(f"{LIST} .spv-session-list-row").filter(has_text="uberis").locator(".spv-session-list-continue").click()
    _shows(page, "The data of this session is loaded")      # before the wait for the plots: the line lives 8 s
    _one(page, "The data of this session is loaded")
    assert any("uberis" in t for t in _toasts(page)) and not any("dysgalactiae" in t for t in _toasts(page)), _toasts(page)
    _plot_tabs(page, OLD)
    files = page.locator("#data_import_files_ui").inner_text() if page.locator("#data_import_files_ui").count() else ""
    assert "dysgalactiae" not in files, files

    _choose(page, OTHER)
    _gone(page, "The data of this session is loaded")
    _choose(page, RECIPE)
    expect(page.locator(LIST)).to_be_visible(timeout=60_000)
    page.locator(f"{LIST} .spv-session-list-row").filter(has_text="dysgalactiae").locator(".spv-session-list-continue").click()
    _shows(page, "The data of this session is loaded")
    _one(page, "The data of this session is loaded")
    assert any("dysgalactiae" in t for t in _toasts(page)) and not any("uberis" in t for t in _toasts(page)), _toasts(page)
    _plot_tabs(page, OLD)
    _open_panel(page, "Data Import", "#data_import_files_ui")
    files = page.locator("#data_import_files_ui").inner_text()
    assert "dysgalactiae" in files and "uberis" not in files, files
    assert not page.locator(".shiny-output-error:visible").count()


def test_5_export_the_session_part_and_reimport_it(page: Page, app, tmp_path):
    _open_panel(page, "Reproducibility bundle", "#export_bundle_download")
    page.locator("#export_user_name").fill("walk")
    # the pictures as PNG: the colours of the three plots are in the pixels (the large data has red points and coloured bars)
    from PIL import Image
    page.locator("input[name=export_plot_format][value=png]").check(force=True)
    _wait_shiny(page)
    with page.expect_download(timeout=240_000) as first:
        page.locator("#export_bundle_download").click()
    png_zip = zipfile.ZipFile(io.BytesIO(Path(first.value.path()).read_bytes()))
    pngs = {n: Image.open(io.BytesIO(png_zip.read(n))).convert("RGB") for n in png_zip.namelist() if n.endswith(".png") and "/plots/" in n}
    assert len(pngs) >= 3, list(png_zip.namelist())[:30]
    hues = {n: (sum(1 for r, g, b in im.getdata() if r - g > 40 and r - b > 40), sum(1 for r, g, b in im.getdata() if b - r > 25 and b - g > 15),
                sum(1 for r, g, b in im.getdata() if g - r > 30 and g - b > 20)) for n, im in pngs.items()}
    hamming = next(v for n, v in hues.items() if "hamming_scatter" in n)
    assert hamming[0] > 0 and hamming[1] > 0, f"the PNG of the pairs keeps both the red and the blue points: {hamming}"
    for n, (red, blue, green) in hues.items():
        if "hamming_scatter" not in n:
            assert red + blue + green > 0, f"the PNG {n} has no colour at all: the colours of the recipe are lost"
    page.locator("input[name=export_plot_format][value=svg]").check(force=True)
    _wait_shiny(page)
    with page.expect_download(timeout=240_000) as info:
        page.locator("#export_bundle_download").click()
    zpath = tmp_path / "bundle.zip"
    info.value.save_as(str(zpath))
    z = zipfile.ZipFile(io.BytesIO(zpath.read_bytes()))
    names = z.namelist()
    assert not any("EXPORT_NOT_CREATED" in n for n in names) and any(n.endswith(".svg") for n in names), names[:20]
    joined = "\n".join(z.read(n).decode("utf-8", "ignore") for n in names if n.endswith(".svg")).lower().replace(" ", "")
    assert "#d62828" in joined or "rgb(214,40,40)" in joined, "the export keeps the red of the colours (SVG fill)"
    assert "#345beb" in joined or "rgb(52,91,235)" in joined, "the export keeps the blue of the points"
    assert any("/session/" in n and n.endswith("session.json") for n in names), "the session part"
    page.set_input_files("#import_bundle_upload", str(zpath))
    # the same app, the same data, the same audit steps: the bundle IS a session already (row 12, D-1325): none is made, ONE line says so
    _shows(page, "you already have a session for this template on this data with the same audit steps", timeout=120_000)
    _one(page, "you already have a session for this template on this data with the same audit steps")
    _gone(page, "Imported as", "The data of this session is loaded")
    assert len(_registers(app)) == 2, "no new session was made"

    # another machine (a second app, a fresh user folder): the same bundle becomes a session there, and it continues
    with _make_app(tmp_path / "second") as app2:
        ctx2 = page.context.browser.new_context(viewport=page.viewport_size)
        page2 = ctx2.new_page()
        try:
            _open_app(page2, app2.url)
            _choose(page2, RECIPE)
            _open_panel(page2, "Reproducibility bundle", "#import_bundle_upload")
            page2.set_input_files("#import_bundle_upload", str(zpath))
            _shows(page2, "Imported as a session of 'cgmlst_hamming'", timeout=120_000)
            _one(page2, "Imported as a session of 'cgmlst_hamming'")
            _gone(page2, "you already have a session")
            assert len(_registers(app2)) == 1, "the bundle made one session in the second app"
            _choose(page2, OTHER)
            _choose(page2, RECIPE)
            expect(page2.locator(LIST)).to_be_visible(timeout=60_000)
            assert page2.locator(f"{LIST} .spv-session-list-row").count() == 1
            page2.locator(f"{LIST} .spv-session-list-row .spv-session-list-continue").first.click()
            _plot_tabs(page2, OLD)
            _shoot_plots(page2, OLD, "imported")
        finally:
            ctx2.close()


def test_6_deleting_a_session_removes_its_card_its_confirmation_and_every_line_about_it(page: Page, app):
    from app.modules.session_manager import session_input_id_part
    regs = _registers(app)
    assert len(regs) == 2
    target = next(r for r in regs if any("dysgalactiae" in str(f.get("original_name", "")) for f in r["main_data"]["files"].values()))
    sid = target["session_id"]
    safe = session_input_id_part(sid)
    page.locator(f"{LIST} .spv-session-list-row").filter(has_text="dysgalactiae").locator(".spv-session-list-continue").click() if page.locator(LIST).count() else None
    _plot_tabs(page, OLD)
    _open_panel(page, "Session", "#session_groups_accordion")
    item = page.locator("#session_groups_accordion .accordion-item").filter(has=page.locator(f"#session_delete_{safe}"))
    # The panel is drawn when its panel of the left bar is opened, some 100 ms after the click, and the first group is drawn OPEN. Asking `is_visible()` before the draw
    # said "no", and the click on the group's button that followed SHUT the group the draw had just opened (traced 2026-12-15, tmpAI/reports/full_run_flaky_four_2026-12-15.md:
    # one draw, one report "open", then the test's own click closes it). So: wait for the draw and the end of its animation, then ASSERT the first group is drawn open
    # (the app's rule, session_handlers.py): opening it here would hide an app that draws it shut.
    expect(item).to_have_count(1, timeout=30_000)
    _wait_session_groups_open(page, "test 6")
    expect(page.locator(f"#session_delete_{safe}")).to_be_visible()
    page.locator(f"#session_delete_{safe}").click()
    expect(page.locator(".modal-dialog")).to_contain_text("Delete this session?", timeout=15_000)
    page.locator("#session_delete_one_confirm").click()
    expect(page.locator(f"#session_delete_{safe}")).to_have_count(0, timeout=30_000)
    expect(page.locator(".modal-dialog")).to_have_count(0, timeout=15_000)
    _shows(page, "Session deleted")
    _one(page, "Session deleted")
    _gone(page, "The data of this session is loaded", "Imported as")
    assert not (app.user / "SPARMVET-VIZ_APP" / "sessions" / sid).exists()
    assert sid not in page.locator("body").inner_text().replace(sid[:24] + "…", ""), "a line still names the deleted session"
    assert page.locator(f"#session_restore_{safe}").count() == 0


def test_7_a_changed_template_marks_the_older_session_and_the_notice_comes_first(page: Page, app):
    f = app.recipes / f"{RECIPE}.yaml"
    head, sep, tail = f.read_text().partition("analysis_groups:")
    assert sep and f"ui_label: {OLD}" in tail
    f.write_text(head + sep + tail.replace(f"ui_label: {OLD}", f"ui_label: {NEW}", 1))
    _choose(page, OTHER)
    _gone(page, "Session deleted")
    _choose(page, RECIPE)
    expect(page.locator(LIST)).to_be_visible(timeout=60_000)
    rows = page.locator(f"{LIST} .spv-session-list-row")
    assert rows.count() == 1
    assert "made on an older version of this template" in rows.first.inner_text().lower()
    rows.first.locator(".spv-session-list-continue").click()
    expect(page.locator("#home_template_notice")).to_be_visible(timeout=OPENING_WAIT_MS)      # the notice comes first
    page.locator("#home_template_notice button", has_text="Keep my copy").click()
    _shows(page, "keeps its own copy")
    expect(page.locator("#home_template_notice")).to_have_count(0, timeout=30_000)      # the thing the line talks about is gone: the notice
    _one(page, "keeps its own copy")
    _gone(page, "Session deleted")
