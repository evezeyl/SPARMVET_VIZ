"""Browser tests of the Claude helper tab of the BLUEPRINT screen (slice BP-S20): the tab, the two switches, a proposal shown as a diff with the check before and after,
Apply then Undo, Discard, a proposal that fails the check, an empty proposal, a proposal that cannot be applied, a failing backend, the request for data (nothing sent before a Yes),
and the helper off with its reason. A FAKE backend answers (`blueprint_helper_app.py`); no real Claude call is ever made.

Mutation index (each seen failing): M1 Apply writes nothing (`hooks.changed` not called / `apply_reviewed` skipped) -> `test_apply_then_undo`; M2 the person's switch ignored (the
tab asks without it) -> `test_the_helper_is_off_until_the_person_switches_it_on`; M3 a proposal applied on arrival (no click) -> `test_apply_then_undo` (the table is still 20 rows before Apply);
M4 data sent before a Yes -> `test_data_is_sent_only_after_a_yes`.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_blueprint_helper_browser.py -q
"""
import json
import os
import shutil
from pathlib import Path

from app.tests.conftest import own_run_folder
import pytest
import yaml
from playwright.sync_api import Page, expect
from shiny.run._run import shiny_app_gen

ISOLATES = "isolate\tpicked\tweight\tcode\n" + "".join(f"{i:03d}\t2024-01-{i % 28 + 1:02d}\t{i * 0.5}\tA{i}\n" for i in range(1, 21))
STATE = own_run_folder("blueprint_helper_browser")
BLUEPRINT_FOLDER = None      # this module sets the variable itself per mode; conftest restores it at the end of the module
APP = Path(__file__).parent / "blueprint_helper_app.py"


def _wait(page: Page) -> None:
    page.wait_for_function("() => !document.documentElement.classList.contains('shiny-busy')", timeout=30000)
    page.wait_for_timeout(300)


def _run(mode: str):
    folder = STATE / mode
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    os.environ.update({"SPARMVET_TEST_BLUEPRINT_FOLDER": str(folder), "SPARMVET_TEST_HELPER_MODE": mode, "SPARMVET_TEST_HELPER_LOG": str(folder / "requests.jsonl")})
    generator = shiny_app_gen(APP, timeout_secs=60)
    return folder, generator, next(generator)


def _requests(folder: Path) -> list:
    log = folder / "requests.jsonl"
    return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()] if log.exists() else []


def _new_recipe(browser, url: str, tmp_path_factory, name: str, table: str = "") -> Page:
    page = browser.new_page()
    page.goto(url)
    page.wait_for_selector("#bp-start_new")
    data = tmp_path_factory.mktemp("bphelper") / "isolates.tsv"
    data.write_text(table or ISOLATES, encoding="utf-8")
    page.click("#bp-start_new")
    _wait(page)
    page.fill("#bp-new_id", name)
    page.set_input_files("#bp-data_files", str(data))
    expect(page.locator("text=isolates.tsv").first).to_be_visible(timeout=15000)
    page.select_option("#bp-idcol_isolates_tsv", "isolate")
    page.select_option("#bp-kind_isolates_tsv", "data")
    page.click("#bp-create_session")
    _wait(page)
    expect(page.locator("#bp-check_line")).to_contain_text("0 errors", timeout=30000)      # creating the session reads and checks the files: slow on a busy machine
    return page


@pytest.fixture(scope="module")
def helper(browser, tmp_path_factory):
    folder, generator, proc = _run("both")
    page = _new_recipe(browser, proc.url, tmp_path_factory, "amr")
    page.folder = folder
    yield page
    page.close()
    generator.close()


@pytest.fixture(scope="module")
def off(browser, tmp_path_factory):
    folder, generator, proc = _run("off")
    page = _new_recipe(browser, proc.url, tmp_path_factory, "amr")
    page.folder = folder
    yield page
    page.close()
    generator.close()


def _claude(page: Page) -> None:
    page.click("a[data-value='Claude']")
    _wait(page)


def _ask(page: Page, text: str) -> None:
    page.fill("#bp-helper_message", text)
    page.click("#bp-helper_ask")
    _wait(page)


def _expect_rows(page: Page, rows: str) -> None:
    page.click("a[data-value='Table']")
    page.click("button:has-text('Tier 1')")
    _wait(page)
    expect(page.locator("#bp-table_line")).to_contain_text(rows, timeout=30000)      # the table is drawn again after a change: wait for it


def test_the_helper_is_off_until_the_person_switches_it_on(helper: Page):
    page = helper
    names = page.locator(".spv-bp-centre .nav-tabs a.nav-link").all_inner_texts()
    assert names[-1].strip() == "Claude" and names[:3] == ["Table", "Plot", "Recipe text"]
    _claude(page)
    expect(page.locator("#bp-helper_user_off")).to_contain_text("switched off")
    assert page.locator("#bp-helper_message").count() == 0 and page.locator("#bp-helper_ask").count() == 0
    assert _requests(page.folder) == []
    page.locator("#bp-helper_on").check()
    _wait(page)
    expect(page.locator("#bp-helper_status")).to_contain_text("Choose how Claude is reached")       # both backends are allowed: the person chooses, the app does not
    assert page.locator("#bp-helper_message").count() == 0
    assert page.locator("#bp-helper_backend").input_value() == ""          # nothing is chosen for the person
    page.select_option("#bp-helper_backend", "claude_api")
    _wait(page)
    expect(page.locator("#bp-helper_before")).to_contain_text("will receive")
    expect(page.locator("#bp-helper_before")).to_contain_text("No rows of your files are sent unless you say yes to the rows shown")
    expect(page.locator("#bp-helper_key_state")).to_contain_text("No API key yet")
    assert (page.folder / "helper_preferences.json").exists()


def test_apply_then_undo(helper: Page):
    page = helper
    _claude(page)
    _ask(page, "keep a few rows (head)")
    box = page.locator("#bp-helper_proposal_text")
    expect(box).to_contain_text("Claude proposes 1 change", timeout=20000)
    expect(box).to_contain_text("After them: 0 errors, 3 warnings (now: 0 errors, 3 warnings)")
    expect(box).to_contain_text("Nothing changes until you click Apply")
    expect(page.locator("#bp-helper_proposal")).to_contain_text("polars_head")
    expect(page.locator("#bp-helper_proposal .spv-bp-diff-add").first).to_be_visible()
    _expect_rows(page, "20 rows")                                          # the proposal changed nothing: only Apply does
    _claude(page)
    page.click("#bp-helper_apply")
    _wait(page)
    expect(page.locator("#bp-message_text")).to_contain_text("Applied", timeout=30000)
    expect(page.locator("#bp-message_text")).to_contain_text("Undo takes it back")
    _expect_rows(page, "5 rows")
    page.click("#bp-undo")
    _wait(page)
    expect(page.locator("#bp-message_text")).to_contain_text("Undone: \"Claude's proposal: Keep the first five rows.\"".replace('"', "'"), timeout=30000)
    expect(page.locator("#bp-message_text")).to_contain_text("from the claude")
    _expect_rows(page, "20 rows")
    _claude(page)
    expect(page.locator("#bp-helper_proposal")).to_have_count(0)           # an applied proposal is gone from the panel


def test_what_is_shown_is_what_was_sent(helper: Page):
    page = helper
    _claude(page)
    page.locator("#bp-helper_sent summary").click()
    shown = page.locator("#bp-helper_sent pre").inner_text()
    sent = _requests(page.folder)[-1]
    assert shown.strip() == f"=== Instructions (system) ===\n{sent['system']}\n=== Message ===\n{sent['user_text']}".strip()
    assert "keep a few rows (head)" in sent["user_text"] and "isolates" in sent["user_text"]
    assert "2024-01-" not in sent["user_text"] and "2024-01-" not in sent["system"]           # no data value in the request


def test_discard_changes_nothing_and_a_proposal_that_fails_the_check_says_so(helper: Page):
    page = helper
    _claude(page)
    _ask(page, "bad idea please")
    box = page.locator("#bp-helper_proposal_text")
    expect(box).to_contain_text("Claude proposes 1 change", timeout=20000)
    expect(box).to_contain_text("(now: 0 errors, 3 warnings)")
    assert "After them: 0 errors, 3 warnings" not in box.inner_text()          # the check after is not the check now: the person sees it before clicking
    page.click("#bp-helper_discard")
    _wait(page)
    expect(page.locator("#bp-helper_proposal")).to_have_count(0)
    expect(page.locator("#bp-helper_note")).to_contain_text("Nothing was changed")
    expect(page.locator("#bp-check_line")).to_contain_text("0 errors", timeout=30000)      # creating the session reads and checks the files: slow on a busy machine
    expect(page.locator("#bp-undo")).to_be_disabled()                        # nothing was written, so there is nothing of Claude's to undo


def test_an_empty_proposal_and_one_that_cannot_be_applied_change_nothing(helper: Page):
    page = helper
    _claude(page)
    _ask(page, "is anything wrong? (empty)")
    expect(page.locator("#bp-helper_view")).to_contain_text("Nothing needs to change", timeout=20000)
    expect(page.locator("#bp-helper_proposal")).to_have_count(0)
    _ask(page, "change the missing value")
    expect(page.locator("#bp-helper_note")).to_contain_text("cannot be applied", timeout=20000)
    expect(page.locator("#bp-helper_proposal")).to_have_count(0)
    _expect_rows(page, "20 rows")


def test_an_edit_of_the_contact_is_left_out_and_the_screen_says_so(helper: Page):
    page = helper
    _claude(page)
    _ask(page, "fill in the contact")
    box = page.locator("#bp-helper_proposal_text")
    expect(box).to_contain_text("Claude proposes 1 change", timeout=20000)      # the edit of the contact is not one of them
    expect(page.locator("#bp-helper_note")).to_contain_text("The contact was kept as it is.")
    page.click("#bp-helper_discard")
    _wait(page)


def test_a_failing_backend_is_one_plain_sentence(helper: Page):
    page = helper
    _claude(page)
    _ask(page, "this will fail")
    expect(page.locator("#bp-helper_note")).to_contain_text("could not be reached", timeout=20000)
    expect(page.locator("#bp-helper_proposal")).to_have_count(0)
    _expect_rows(page, "20 rows")


def test_data_is_sent_only_after_a_yes(helper: Page):
    page = helper
    _claude(page)
    before = len(_requests(page.folder))
    assert page.locator("#bp-helper_warning").count() == 0                       # no question, no warning
    _ask(page, "look at the data")
    expect(page.locator("#bp-helper_offer")).to_contain_text("No rows of your files have been sent so far", timeout=20000)
    warning = page.locator("#bp-helper_warning")
    expect(warning).to_have_text("Do not send confidential data. You decide, and you are responsible for what is sent.")
    expect(warning).to_have_css("color", "rgb(214, 40, 40)")
    assert int(warning.evaluate("e => getComputedStyle(e).fontWeight")) >= 700
    assert warning.bounding_box()["y"] < page.locator("#bp-helper_data_yes").bounding_box()["y"]      # it is read before the click
    expect(page.locator("#bp-helper_offer")).to_contain_text("first 3 rows of table isolates")
    asked = _requests(page.folder)
    assert len(asked) == before + 1 and all("2024-01-" not in r["user_text"] for r in asked)
    page.click("#bp-helper_data_no")
    _wait(page)
    expect(page.locator("#bp-helper_note")).to_contain_text("No rows of your files were sent")
    assert warning.count() == 0                                                     # the question is answered: the warning is gone
    assert len(_requests(page.folder)) == before + 1
    _ask(page, "look at the data again")
    expect(page.locator("#bp-helper_offer")).to_be_visible(timeout=20000)
    before = len(_requests(page.folder))
    page.click("#bp-helper_data_yes")
    expect(page.locator("#bp-helper_proposal_text")).to_contain_text("Claude proposes 1 change", timeout=20000)
    asked = _requests(page.folder)
    last = asked[-1]
    assert len(asked) == before + 1 and "First 3 rows of table isolates" in last["user_text"] and "2024-01-02" in last["user_text"]
    page.click("#bp-helper_discard")
    _wait(page)


def test_a_yes_is_not_kept_the_next_time_rows_would_be_sent(helper: Page):
    """D-1391: each time data rows would be sent the app asks again; the Yes of the question before is not kept for the rest of the conversation."""
    page = helper
    _claude(page)
    _ask(page, "look at the data")
    expect(page.locator("#bp-helper_offer")).to_be_visible(timeout=20000)
    page.click("#bp-helper_data_yes")
    expect(page.locator("#bp-helper_proposal_text")).to_be_visible(timeout=20000)
    page.click("#bp-helper_discard")
    _wait(page)
    before = len(_requests(page.folder))
    _ask(page, "look at the data once more")                                      # the same conversation: the earlier Yes does not carry over
    expect(page.locator("#bp-helper_offer")).to_be_visible(timeout=20000)
    expect(page.locator("#bp-helper_offer")).to_contain_text("Already sent in this conversation")
    asked = _requests(page.folder)
    assert len(asked) == before + 1 and "2024-01-02" not in asked[-1]["user_text"]   # no rows went with the second question
    page.click("#bp-helper_data_no")
    _wait(page)


def test_switching_the_helper_off_again_hides_the_ask_box(helper: Page):
    page = helper
    _claude(page)
    page.locator("#bp-helper_on").uncheck()
    _wait(page)
    expect(page.locator("#bp-helper_user_off")).to_be_visible()
    assert page.locator("#bp-helper_message").count() == 0
    assert json.loads((page.folder / "helper_preferences.json").read_text())["on"] is False


def test_the_helper_off_in_the_deployment_says_why_and_offers_nothing(off: Page):
    page = off
    names = page.locator(".spv-bp-centre .nav-tabs a.nav-link").all_inner_texts()
    assert names[-1].strip() == "Claude"
    _claude(page)
    expect(page.locator("#bp-helper_off")).to_contain_text("Claude helper: off")
    expect(page.locator("#bp-helper_off")).to_contain_text("belongs to the account that runs the app")
    for control in ("#bp-helper_on", "#bp-helper_message", "#bp-helper_ask", "#bp-helper_key"):
        assert page.locator(control).count() == 0
    assert _requests(page.folder) == [] and not (page.folder / "helper_preferences.json").exists()


def test_a_proposal_applied_while_a_step_is_edited_does_not_make_the_save_replace_another_step(browser, tmp_path_factory):
    folder, generator, proc = _run("both")
    try:
        page = _new_recipe(browser, proc.url, tmp_path_factory, "amr")

        def steps() -> list:
            texts = [yaml.safe_load(f.read_text()) for f in folder.rglob("*.yaml") if "/recipe/" in str(f) and "preview" not in str(f)]
            return next(t for t in texts if t and "data_schemas" in t)["data_schemas"]["isolates"]["tier1"]["steps"]

        page.locator("button[onclick*='\"tier:schema:isolates:tier1']").first.click()
        _wait(page)
        page.click("#bp-add_open")
        _wait(page)
        page.select_option("#bp-step_action", "polars_reverse")
        _wait(page)
        page.click("#bp-step_save")
        _wait(page)
        page.locator(".spv-bp-steps button:text-is('Edit')").first.click()
        _wait(page)
        page.locator("#bp-sp_comment").fill("why it is reversed")
        _claude(page)
        page.locator("#bp-helper_on").check()
        _wait(page)
        page.select_option("#bp-helper_backend", "claude_api")
        _wait(page)
        page.fill("#bp-helper_key", "not-a-real-key")
        page.click("#bp-helper_key_use")
        _wait(page)
        _ask(page, "head please")
        page.click("#bp-helper_apply")
        _wait(page)
        assert [s["action"] for s in steps()] == ["polars_head", "polars_reverse"]
        page.click("#bp-step_save")
        _wait(page)
        assert [s["action"] for s in steps()] == ["polars_head", "polars_reverse"], "the step of the helper is not replaced"
        assert steps()[1]["comment"] == "why it is reversed" and "comment" not in steps()[0], steps()
        page.close()
    finally:
        generator.close()


def test_the_question_box_keeps_what_is_typed_when_it_is_drawn_again(helper: Page):
    page = helper
    _claude(page)
    page.locator("#bp-helper_on").check()      # the test before may have switched it off (module fixture)
    _wait(page)
    typed = "a question not sent yet"
    page.fill("#bp-helper_message", typed)
    _wait(page)
    page.locator(".spv-bp-node:has-text('Tier 1')").first.click()          # another place is chosen: the panel is drawn again
    _wait(page)
    _claude(page)
    expect(page.locator("#bp-helper_message")).to_have_value(typed)
    page.fill("#bp-helper_message", "")
    _wait(page)
    page.locator(".spv-bp-node:has-text('Fields')").first.click()
    _wait(page)
    expect(page.locator("#bp-helper_message")).to_have_value("")


def _claude_on(page: Page) -> None:
    _claude(page)
    page.locator("#bp-helper_on").check()      # the test before may have switched it off (module fixture)
    _wait(page)
    if page.locator("#bp-helper_backend").input_value() == "":             # run alone, nothing is chosen yet
        page.select_option("#bp-helper_backend", "claude_api")
        _wait(page)


def test_a_path_pasted_and_asked_at_once_is_named_first_and_sent_by_the_next_press(helper: Page):
    page = helper
    _claude_on(page)
    warning = page.locator("#bp-helper_path_warning")
    expect(warning).to_have_count(0)
    before = len(_requests(page.folder))
    typed = "nothing, about /srv/Kari Nordmann"
    page.fill("#bp-helper_message", typed)
    page.click("#bp-helper_ask")                                            # at once: the warning is not on the page yet
    _wait(page)
    expect(warning).to_contain_text("/srv/Kari Nordmann (in your message)")
    expect(page.locator("#bp-helper_note")).to_contain_text("Nothing was sent yet")
    assert len(_requests(page.folder)) == before
    assert warning.bounding_box()["y"] < page.locator("#bp-helper_ask").bounding_box()["y"]
    page.click("#bp-helper_ask")
    _wait(page)
    assert len(_requests(page.folder)) == before + 1 and "/srv/Kari Nordmann" in _requests(page.folder)[-1]["user_text"]
    expect(warning).to_contain_text("in the conversation, in your words")
    _ask(page, "nothing more")                                              # the paths have been shown: one press sends
    assert len(_requests(page.folder)) == before + 2


def test_a_path_that_was_seen_before_ask_is_sent_by_one_press(helper: Page):
    page = helper
    _claude_on(page)
    before = len(_requests(page.folder))
    page.fill("#bp-helper_message", "nothing, about /srv/Seen Before")
    expect(page.locator("#bp-helper_path_warning")).to_contain_text("/srv/Seen Before (in your message)")
    expect(page.locator("#bp-helper_message")).to_be_focused()              # the box is not drawn again while typing
    page.click("#bp-helper_ask")
    _wait(page)
    assert len(_requests(page.folder)) == before + 1


def test_paths_in_the_recipe_and_in_offered_rows_are_named(browser, tmp_path_factory):
    folder, generator, proc = _run("both")
    try:
        rows = "isolate\tpicked\tweight\tcode\n" + "".join(f"{i:03d}\t2024-01-02\t1.5\t/srv/Kari Rows/{i}\n" for i in range(1, 6))
        page = _new_recipe(browser, proc.url, tmp_path_factory, "paths", rows)
        recipe = next(folder.rglob("paths.yaml"))
        recipe.write_text(recipe.read_text(encoding="utf-8") + "# made from /srv/Kari Recipe\n", encoding="utf-8")
        _claude_on(page)
        expect(page.locator("#bp-helper_path_warning")).to_contain_text("/srv/Kari Recipe (in the recipe, file paths.yaml line")
        page.fill("#bp-helper_message", "show me data")
        expect(page.locator("#bp-helper_path_warning")).to_contain_text("Kari Recipe")
        _ask(page, "show me data")
        expect(page.locator("#bp-helper_row_paths")).to_contain_text("/srv/Kari Rows/1", timeout=20000)
        expect(page.locator("#bp-helper_row_paths")).to_contain_text("in these rows, line")
        page.close()
    finally:
        generator.close()
