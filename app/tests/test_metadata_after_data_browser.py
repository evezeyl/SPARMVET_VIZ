"""New data uploaded alone, then the metadata that belongs to it, is refused (the set of ids of a session does not change, D-0986). The sentence of the refusal names a way that
works; this test takes that way in a real browser: open the app again, start a new session, upload the data file and the metadata file together in one Apply.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_metadata_after_data_browser.py -q
"""
import os
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.tests.conftest import shiny_app  # noqa: F401 - re-exports fixture
from app.tests.example_data_page import answer
from app.tests.test_data_import_session_browser import OPEN_RECIPE, _wait_dialog_shown
from app.tests.test_shiny_smoke import _INTERACTIVE_APP_FEATURES, _choose_recipe, _open_app, _wait_shiny

pytestmark = pytest.mark.usefixtures("no_stored_sessions")

_LAUNCH_APP_FEATURES = os.environ.get("SPARMVET_APP_FEATURES", "developer")
SENTENCE = "upload its data files and this metadata file together, in one Apply"
ANSWERS_THE_SESSION_LIST = True      # the test chooses on the list of sessions itself (app/tests/example_data_page.py)
ANSWERS_THE_EXAMPLE_DATA_QUESTION = True


def _own_files(folder: Path) -> list[tuple[str, Path]]:
    """The recipe's example data with every line of one entity taken out: another dataset, with the metadata that belongs to it. `(table, file)`, one per file."""
    from app.tests.real_data_identity import real_files

    files = {table: Path(record["path"]) for table, record in real_files(OPEN_RECIPE).items()}
    gone = files["metadata_schema"].read_text().splitlines()[1].split("\t")[0]
    one_per_file: dict[Path, str] = {}      # tables that read one file get one upload; the metadata's file is assigned to the metadata
    for table, source in sorted(files.items(), key=lambda item: item[0] != "metadata_schema"):
        one_per_file.setdefault(source, table)
    own = []
    for source, table in one_per_file.items():
        target = folder / f"own_{source.name}"
        target.write_text("".join(line for line in source.read_text().splitlines(keepends=True) if gone not in line.rstrip("\n").split("\t")))
        own.append((table, target))
    return own


def _open_import_panel(page: Page) -> None:
    """Open the panel Data Import; after "Start a new session" the app has opened it itself, and a click would close it."""
    _wait_shiny(page, 120_000)
    if not page.locator("label:has(#data_import_multi_upload)").is_visible():
        page.locator("#nav_accordion").get_by_text("Data Import").first.click()
        _wait_shiny(page, 120_000)
    page.wait_for_selector("#data_import_multi_upload", state="attached", timeout=10_000)


def _apply(page: Page, files: list[tuple[str, Path]]) -> None:
    page.set_input_files("#data_import_multi_upload", [str(path) for _, path in files])
    page.wait_for_selector(f"#data_import_assign_{len(files) - 1}", timeout=30_000)
    for i, (table, _) in enumerate(files):
        page.select_option(f"#data_import_assign_{i}", table)
    _wait_shiny(page)
    page.locator("#data_import_apply").click()


def _yes_new_session(page: Page) -> None:
    expect(page.locator(".modal-content")).to_contain_text("new session", timeout=120_000)
    _wait_dialog_shown(page)
    page.locator("#data_import_confirm_new_session").click()
    expect(page.locator("body")).to_contain_text("imported and kept by the app", timeout=240_000)
    _wait_shiny(page, 240_000)


@pytest.mark.skipif(_LAUNCH_APP_FEATURES not in _INTERACTIVE_APP_FEATURES, reason="the upload controls only exist for interactive app features files")
def test_the_way_the_refusal_names_takes_own_data_with_own_metadata(page: Page, shiny_app: ShinyAppProc, tmp_path):
    from app.modules.session_manager import SessionManager
    from app.src.bootloader import bootloader

    manager = SessionManager(bootloader.get_location("user_data"))
    manager.delete_all_sessions()
    files = _own_files(tmp_path)
    metadata = [f for f in files if f[0] == "metadata_schema"]
    data = [f for f in files if f[0] != "metadata_schema"]
    assert metadata and data
    try:
        _open_app(page, shiny_app.url)
        _choose_recipe(page, OPEN_RECIPE)
        answer(page, "continue", timeout=120_000)
        _open_import_panel(page)
        _apply(page, data)
        _yes_new_session(page)
        _apply(page, metadata)
        expect(page.locator("body")).to_contain_text("would change the set of ids", timeout=120_000)
        expect(page.locator("body")).to_contain_text(SENTENCE)

        _open_app(page, shiny_app.url)      # "open the app again"
        _choose_recipe(page, OPEN_RECIPE)
        page.get_by_role("button", name="Start a new session with data I choose").click(timeout=60_000)
        answer(page, "replace", timeout=120_000)      # no data of the example is loaded
        _open_import_panel(page)
        _apply(page, data + metadata)
        expect(page.locator("body")).to_contain_text(f"{len(files)} file(s) imported and kept by the app", timeout=240_000)
    finally:
        manager.delete_all_sessions()
