"""The whole way by clicks: add a filter and a dropped column, new page, Restore, and the table read from the export is the same (question 353).

The export also refuses audit steps that belong to another recipe than the open one. Here it must NOT refuse a genuine export: after another recipe and back, after "Continue" and Restore,
and in another user folder after the bundle of this one is imported and restored while another recipe is open. Every export of the test holds no EXPORT_NOT_CREATED.txt, holds the steps
and names the open recipe.

WHY a browser test beside `test_restore_round_trip.py`: the headless one runs the app's handlers, but a rule that lives only in the screen (what a control sends, what a redraw keeps) is not run there.

The app of `test_audit_save_restore_browser` (developer app features, so that the save on Add is on; a user folder of its own) and the demo recipe.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_restore_round_trip_browser.py -q
"""
import io

import polars as pl
import yaml
from playwright.sync_api import Page, expect

from app.tests.browser_view import add_condition_step, drop_columns, explain_click, open_export_panel, set_mode, show_place, wait_notice_said, wait_preview_rows, wait_shiny
from app.tests.test_audit_add_browser import CARDS
from app.tests.test_audit_save_restore_browser import RECIPE, _open, _saves, dev_app  # noqa: F401
from app.tests.test_audit_try_browser import enter_audit, tables, world  # noqa: F401
from app.tests.test_export_download import _download
from app.tests.test_home_no_recipe_at_start_browser import _App, _deployment
from app.tests.test_shiny_smoke import _choose_recipe, _open_app

ANSWERS_THE_SESSION_LIST = True      # D-1058: `_open` starts a new session by hand
PLACE = "T1:ResFinder"
DROPPED = "overlap"
DROP_PLACE = "T3:hits_no_hit_labelled"      # the named T3 the plot amr_heatmap reads
REASON = "round trip by clicks"
OTHER = "3_test_no_joins"


def _exported(page: Page) -> tuple[dict, bytes]:
    """({name in the zip: bytes} of every audited table, the zip) from a download made now: the export is written, holds the added steps and names the open recipe."""
    open_export_panel(page)
    bundle = _download(page)
    files = {n.split("/", 1)[-1]: bundle.read(n) for n in bundle.namelist()}     # without the dated folder
    assert "EXPORT_NOT_CREATED.txt" not in files, files["EXPORT_NOT_CREATED.txt"].decode()
    assert REASON in files["audit_steps.yaml"].decode()
    assert yaml.safe_load(files["effective_run.yaml"])["recipe_run"]["recipe_id"] == page.locator("#data_analysis_recipe_id").input_value() == RECIPE
    found = {n: data for n, data in files.items() if n.endswith("_audited.tsv")}
    assert found, sorted(files)
    return found, bundle.fp.getvalue()


def _table(found: dict, part: str) -> pl.DataFrame:
    names = [n for n in found if part in n]
    assert len(names) == 1, (part, sorted(found))
    return pl.read_csv(io.BytesIO(found[names[0]]), separator="\t", infer_schema=False)


def _restore_card(page: Page, saved: str) -> None:
    """Restore on the card of the session `saved` in the open Session panel (its group is opened first)."""
    restore = page.locator(f"button[id^='session_restore_'][id*='{saved}']")
    expect(restore).to_have_count(1, timeout=30_000)
    group = page.locator("#session_groups_accordion .accordion-item").filter(has=restore).first.locator(".accordion-button")
    if group.count() and group.get_attribute("aria-expanded") != "true":
        group.click()
    restore.first.click()


def test_a_filter_and_a_dropped_column_come_back_after_restore_and_the_export_holds_the_same_table(page: Page, dev_app, tables, world, tmp_path):  # noqa: F811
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
    before, bundle_zip = _exported(page)
    filtered = _table(before, "ResFinder/T1")
    assert filtered.columns == expected.columns and filtered.height == expected.height
    assert filtered["sample_id"].to_list() == expected["sample_id"].cast(pl.String).to_list()
    assert [float(v) for v in filtered["identity"].to_list()] == expected["identity"].to_list()
    assert DROPPED not in _table(before, "hits_no_hit_labelled").columns
    assert _saves(dev_app.user), "the steps are saved"
    [saved] = [r.parent.name for r in (dev_app.user / "SPARMVET-VIZ_APP" / "sessions").glob("s_*/session.json")]

    def the_steps_are_back(how: str) -> None:
        show_place(page, PLACE, keep_chosen=False, busy_timeout=90_000)
        expect(page.locator(CARDS)).to_contain_text(REASON, timeout=30_000)
        wait_preview_rows(page, expected.height, timeout=60_000)
        show_place(page, DROP_PLACE, keep_chosen=False, busy_timeout=90_000)
        expect(page.locator("#audit_nodes_tier3")).to_contain_text("Drop Column", timeout=30_000)
        after, _ = _exported(page)
        assert sorted(after) == sorted(before), how
        assert [n for n in before if after[n] != before[n]] == [], f"{how}: a table of the export is not the one of before"

    audited_rows = _table(before, "hits_no_hit_labelled").height

    def in_force_on_the_page() -> None:
        """Read BEFORE any place is chosen: HOME shows the table of the plot, and it is the audited one. A Show would draw it again and hide a view that was not drawn again."""
        badge = page.locator("#home_data_preview_badge")
        expect(badge).to_contain_text("after the audit steps that reach it", timeout=120_000)
        wait_preview_rows(page, audited_rows, timeout=60_000)
        page.wait_for_function("(c) => { const s = document.getElementById('preview_col_selector').selectize; return Object.keys(s.options).length > 0 && !(c in s.options); }",
                               arg=DROPPED, timeout=60_000)

    # The same page: another recipe (the steps are set aside), then back
    _choose_recipe(page, OTHER)
    expect(page.locator("#shiny-notification-panel")).to_contain_text("The audit steps of the recipe", timeout=30_000)
    _choose_recipe(page, RECIPE)
    # nothing is loaded again: HOME lists the sessions of the recipe (D-1058), the user continues the one she left
    with explain_click(page, "session_list_", "#data_analysis_recipe_id", dev_app.log):
        page.locator("#session_list_continue_0").click()
        page.wait_for_selector("#lineage_root .spv-lin-line[data-id='T1:ResFinder']", timeout=180_000)
    wait_shiny(page, 120_000)
    in_force_on_the_page()
    the_steps_are_back("another recipe and back")

    # A new page, the session taken from HOME's list of sessions ("Continue"): the view has no data before the Restore
    _open_app(page, dev_app.url)
    _choose_recipe(page, RECIPE)
    with explain_click(page, "session_list_", "#data_analysis_recipe_id", dev_app.log):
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
    with explain_click(page, "session_restore_", "#data_analysis_recipe_id", dev_app.log):
        _restore_card(page, saved)
        wait_shiny(page, 90_000)
        wait_notice_said(page, "Session restored", timeout=120_000)      # from the record: the notice lasts 6 s, the page can stay busy longer
    in_force_on_the_page()
    the_steps_are_back("Restore on the session card")

    # Another user folder: the bundle is imported while another recipe is open, then restored
    bundle_file = tmp_path / "bundle.zip"
    bundle_file.write_bytes(bundle_zip)
    deployment, user = _deployment(tmp_path, "testing/recipes/")
    fresh = _App(deployment, tmp_path)
    fresh.env["SPARMVET_APP_FEATURES"] = "developer"
    with fresh:
        _open_app(page, fresh.url)
        _choose_recipe(page, OTHER)
        page.locator("#nav_accordion").get_by_text("Reproducibility bundle", exact=True).first.click()
        wait_shiny(page)
        page.set_input_files("#import_bundle_upload", str(bundle_file))
        expect(page.locator("#shiny-notification-panel")).to_contain_text("press Restore", timeout=120_000)
        assert (user / "SPARMVET-VIZ_APP" / "sessions" / saved / "session.json").is_file()
        page.locator("#nav_accordion .accordion-button:has-text('Session')").first.click()
        wait_shiny(page)
        with explain_click(page, "session_restore_", "#data_analysis_recipe_id", fresh.log):     # seen once: nothing moved after the click
            _restore_card(page, saved)
            expect(page.locator("#data_analysis_recipe_id")).to_have_value(RECIPE, timeout=60_000)
        page.wait_for_selector("#lineage_root .spv-lin-line[data-id='T1:ResFinder']", timeout=180_000)      # the session comes back in the mode it was saved in
        wait_shiny(page, 120_000)
        the_steps_are_back("import of the bundle and Restore")
