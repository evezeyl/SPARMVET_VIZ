"""The whole way by clicks: add a filter and a dropped column, new page, Restore, and the table read from the export is the same (question 353).

WHY a browser test beside `test_restore_round_trip.py`: the headless one runs the app's handlers, but a rule that lives only in the screen (what a control sends, what a redraw keeps) is not run there.

The app of `test_audit_save_restore_browser` (developer app features, so that the save on Add is on; a user folder of its own) and the demo recipe.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_restore_round_trip_browser.py -q
"""
import io

import polars as pl
from playwright.sync_api import Page, expect

from app.tests.browser_view import add_condition_step, drop_columns, open_export_panel, set_mode, show_place, wait_preview_rows, wait_shiny
from app.tests.test_audit_add_browser import CARDS
from app.tests.test_audit_save_restore_browser import RECIPE, _open, _saves, dev_app  # noqa: F401
from app.tests.test_audit_try_browser import enter_audit, tables, world  # noqa: F401
from app.tests.test_export_download import _download
from app.tests.test_shiny_smoke import _choose_recipe, _open_app

ANSWERS_THE_SESSION_LIST = True      # D-1058: `_open` starts a new session by hand
PLACE = "T1:ResFinder"
DROPPED = "overlap"
DROP_PLACE = "T3:hits_no_hit_labelled"      # the named T3 the plot amr_heatmap reads
REASON = "round trip by clicks"


def _exported_tables(page: Page) -> dict:
    """{name in the zip: bytes} of every audited table, from a download made now."""
    open_export_panel(page)
    bundle = _download(page)
    found = {n.split("/", 1)[1]: bundle.read(n) for n in bundle.namelist() if n.endswith("_audited.tsv")}     # without the dated folder
    assert found, bundle.namelist()
    return found


def _table(found: dict, part: str) -> pl.DataFrame:
    names = [n for n in found if part in n]
    assert len(names) == 1, (part, sorted(found))
    return pl.read_csv(io.BytesIO(found[names[0]]), separator="\t", infer_schema=False)


def test_a_filter_and_a_dropped_column_come_back_after_restore_and_the_export_holds_the_same_table(page: Page, dev_app, tables, world):  # noqa: F811
    resfinder = world.orch.materialize_tier1("1_test_data_ST22_dummy", "ResFinder", world.anchors / "ResFinder.parquet").collect()
    expected = resfinder.filter(pl.col("identity") < tables["threshold"])          # computed here, not by the app's audit
    assert 0 < expected.height < resfinder.height

    _open(page, dev_app)
    enter_audit(page)
    show_place(page, PLACE, keep_chosen=False)
    wait_preview_rows(page, resfinder.height, timeout=60_000)
    add_condition_step(page, "identity", "lt", tables["threshold"], REASON)
    wait_preview_rows(page, expected.height, timeout=60_000)
    show_place(page, DROP_PLACE, keep_chosen=False)        # a column no later step reads is at the table the plot reads (a drop of it at ResFinder, T1, is refused)
    page.wait_for_function("(c) => Object.keys(document.getElementById('preview_col_selector').selectize.options).includes(c)", arg=DROPPED, timeout=60_000)
    wait_shiny(page, 60_000)
    drop_columns(page, [DROPPED], REASON)
    expect(page.locator("#audit_nodes_tier3")).to_contain_text("Drop Column", timeout=30_000)
    before = _exported_tables(page)
    filtered = _table(before, "ResFinder/T1")
    assert filtered.columns == expected.columns and filtered.height == expected.height
    assert filtered["sample_id"].to_list() == expected["sample_id"].cast(pl.String).to_list()
    assert [float(v) for v in filtered["identity"].to_list()] == expected["identity"].to_list()
    assert DROPPED not in _table(before, "hits_no_hit_labelled").columns
    assert _saves(dev_app.user), "the steps are saved"
    [saved] = [r.parent.name for r in (dev_app.user / "SPARMVET-VIZ_APP" / "sessions").glob("s_*/session.json")]

    def the_steps_are_back(how: str) -> None:
        show_place(page, PLACE, keep_chosen=False)
        expect(page.locator(CARDS)).to_contain_text(REASON, timeout=30_000)
        wait_preview_rows(page, expected.height, timeout=60_000)
        show_place(page, DROP_PLACE, keep_chosen=False)
        expect(page.locator("#audit_nodes_tier3")).to_contain_text("Drop Column", timeout=30_000)
        after = _exported_tables(page)
        assert sorted(after) == sorted(before), how
        assert [n for n in before if after[n] != before[n]] == [], f"{how}: a table of the export is not the one of before"

    # A new page, the session taken from HOME's list of sessions ("Continue"): the view has no data before the Restore
    _open_app(page, dev_app.url)
    _choose_recipe(page, RECIPE)
    page.locator("#session_list_continue_0").click()
    page.wait_for_selector(".nav-link:has-text('Quality Control'), #home_groups_nav .nav-link, .spv-lin-staged, #audit_nodes_tier3", state="attached", timeout=180_000)
    wait_shiny(page, 120_000)
    set_mode(page, "audit")          # the session comes back in the mode it was saved in
    wait_shiny(page, 120_000)
    the_steps_are_back("Continue in the list of sessions")

    # A new page, a new session first, then Restore on the card of the saved one
    _open(page, dev_app)
    set_mode(page, "exploration")
    wait_shiny(page)
    set_mode(page, "audit")
    wait_shiny(page)
    assert page.locator("[id^='t3_delete_']").count() == 0
    restore = page.locator(f"button[id^='session_restore_'][id*='{saved}']")      # item 633: the new session stands beside the saved one, each with its card
    if restore.count() == 0 or not restore.first.is_visible():
        page.locator("#nav_accordion").get_by_text("Session", exact=True).first.click()
        wait_shiny(page)
    expect(restore).to_have_count(1, timeout=30_000)
    group = page.locator("#session_groups_accordion .accordion-item").filter(has=restore).first.locator(".accordion-button")
    if group.count() and group.get_attribute("aria-expanded") != "true":
        group.click()
    restore.first.click()
    wait_shiny(page, 90_000)
    the_steps_are_back("Restore on the session card")
