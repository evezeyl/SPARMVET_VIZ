"""A session runs on its own flat copy of its template, in a real browser (slice W2; D-0954, D-0975, D-0999).

The scene is made without editing any template of the app: a session of the demo template on its real data is SEEDED as one made on an OLDER version of the template (a copy in a
temporary folder whose first group has another name and which holds one more plot, `copy_only_plot`), and the app keeps that version in its store as the session's copy. The template on
disk is then "edited since": it is the demo template as it is.

What the test checks, in the browser: choosing the template opens the session of this data (D-0999) and the view runs ITS copy from the first open, without a Restore: the first group has
the name of the copy, the plot that only the copy has is mounted and draws (its slot was registered without a restart), and the line above the theater says that the session runs on its
copy of the template; it has no button (no update act, D-0958). A copy that cannot be used: `test_session_copy_refused_browser.py` (a file of its own: one app process per file).

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_session_copy_browser.py -q
"""
import os
import shutil
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.tests.conftest import shiny_app  # noqa: F401 — re-exports fixture

from app.tests.test_shiny_smoke import _INTERACTIVE_APP_FEATURES, _choose_recipe, _open_app, _wait_shiny

pytestmark = pytest.mark.usefixtures("no_stored_sessions")   # each test seeds its own session inside its body; an app-written register of the open recipe would be a second one (D-0999)

_LAUNCH_APP_FEATURES = os.environ.get("SPARMVET_APP_FEATURES", "developer")
DEMO = "1_test_data_ST22_dummy"
COPY_GROUP = "COPY OF THE RECIPE Quality Control"
DISK_GROUP = "Quality Control"
ROOT = Path(__file__).resolve().parents[2]


def _an_older_version(folder: Path) -> Path:
    """The demo template as an older version: its first group has another name and it holds one plot more."""
    pipelines = ROOT / "testing" / "recipes"
    folder.mkdir(parents=True, exist_ok=True)
    shutil.copy(pipelines / f"{DEMO}.yaml", folder / f"{DEMO}.yaml")
    shutil.copytree(pipelines / DEMO, folder / DEMO, dirs_exist_ok=True)
    path = folder / f"{DEMO}.yaml"
    text = path.read_text(encoding="utf-8")
    text = text.replace('ui_label: "📊 Quality Control"', f'ui_label: "{COPY_GROUP}"', 1)
    text = text.replace("      assembly_quality_dotplot:", f"      copy_only_plot: !include {DEMO}/plots/FastP_reads_horizontal_barplot.yaml\n      assembly_quality_dotplot:", 1)
    assert COPY_GROUP in text and "copy_only_plot" in text
    path.write_text(text, encoding="utf-8")
    return path


def _seed(sm, tmp_path, label: str) -> str:
    """A session of the demo template on its real data whose copy is the older version."""
    from app.tests.real_data_identity import real_files, seed_register
    return seed_register(sm, DEMO, real_files(DEMO), label=label, template=_an_older_version(tmp_path / f"older_{label}"), kept=real_files(DEMO))


def _group_tabs(page: Page) -> list[str]:
    return page.evaluate("() => [...document.querySelectorAll('#home_groups_nav .nav-link')].map(e => e.textContent.trim())")


@pytest.mark.skipif(_LAUNCH_APP_FEATURES not in _INTERACTIVE_APP_FEATURES, reason="sessions only in interactive app features files")
def test_choosing_the_template_opens_the_session_of_this_data_on_its_own_copy(page: Page, shiny_app: ShinyAppProc, tmp_path):
    from app.modules.session_manager import SessionManager
    from app.src.bootloader import bootloader
    sm = SessionManager(bootloader.get_location("user_data"))
    key = _seed(sm, tmp_path, "w2_older_copy")
    try:
        _open_app(page, shiny_app.url)
        _choose_recipe(page, DEMO)
        # the theater is built after the answer (opening of all tables and plots): under a loaded machine this takes well over 30 s, so the wait is 90 s
        # the template differs from the session's older copy: the notice comes first and nothing is drawn until it is answered (D-1060); the session keeps its copy
        page.locator("#template_keep").click(timeout=60_000)
        try:
            page.wait_for_function("(g) => [...document.querySelectorAll('#home_groups_nav .nav-link')].some(e => e.textContent.includes(g))", arg=COPY_GROUP, timeout=90_000)
        except Exception as exc:  # noqa: BLE001
            raise AssertionError(f"the view does not run the session's copy: tabs {_group_tabs(page)}; page {page.inner_text('#dynamic_tabs')[:800]!r}") from exc
        assert not any(DISK_GROUP in t and COPY_GROUP not in t for t in _group_tabs(page)), _group_tabs(page)
        expect(page.locator("#home_recipe_run_words")).to_contain_text("runs on its copy of the template", timeout=15_000)
        assert page.locator("#recipe_run_banner_ui button").count() == 0, "no update act (D-0958)"
        # the plot that only the copy has: its slot was registered without a restart, and it draws
        page.locator('a[data-value="subtab_copy_only_plot"]').click()
        _wait_shiny(page)
        expect(page.locator("#plot_group_copy_only_plot img")).to_be_visible(timeout=60_000)
    finally:
        shutil.rmtree(sm.root / key, ignore_errors=True)
