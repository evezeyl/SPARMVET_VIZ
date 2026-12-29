"""browser_view.py - the header strip of HOME as the browser tests drive it (slice B, D-0016, D-0310).

# @deps
# consumes: app/handlers/home_theater.py (the inputs home_mode, data_view, source_table, audit_compare), app/src/www/lineage_view.js (the chosen places and their Show buttons)
# consumed_by: the browser tests that open a left panel (open_left_panel, open_export_panel), app/tests/test_audit_add_browser.py, app/tests/test_audit_one_plot_browser.py, app/tests/test_shiny_na_tick.py, app/tests/test_shiny_step_order.py, app/tests/test_tier_decides_filter_form.py, app/tests/test_filter_form_survives_rerender.py, app/tests/test_shiny_plot_tier3.py, app/tests/test_shiny_seed_places.py, app/tests/test_shiny_plot_errors.py, app/tests/test_filters_cleared_on_recipe_change.py, app/tests/test_shiny_session_restore.py, app/tests/test_export_download.py, app/tests/test_shiny_smoke.py, app/tests/test_browser_view_notices.py, app/tests/test_restore_round_trip_browser.py
# @end_deps

The mode switch (`home_mode`: "exploration" or "audit", only with the audit on) and the data choice (`data_view`: "SRC", "T1", "T2",
"T3"), the second list of Source (`source_table`) and the Compare switch of Audit mode (`audit_compare`). Every call waits until Shiny is
idle and checks that the choice is the one on the page.
"""
import re
from contextlib import contextmanager
from pathlib import Path

from playwright.sync_api import Error as PageError
from playwright.sync_api import Page, expect

# Shiny's progress line (the default "notification" style): the box that is on the page while a `ui.Progress` is open, and its line of text.
PROGRESS = ".shiny-progress-notification"
PROGRESS_LINES = f"{PROGRESS} .progress-message"


def wait_shiny(page: Page, timeout: int = 10_000) -> None:
    page.wait_for_function("() => !document.documentElement.classList.contains('shiny-busy')", timeout=timeout)


def open_left_panel(page: Page, title: str, probe: str | None = None, timeout: int = 120_000) -> None:
    """Open the panel `title` of the left sidebar; a panel that is open stays open. The click is decided by the panel's own `aria-expanded`, never by whether its content is visible: while a
    recipe opens, the cover hides the bodies of the panels (theme.css, visibility hidden) although they stay open, and a click then CLOSES the panel. `probe`: wait until it is visible."""
    header = page.locator("#nav_accordion > .accordion-item > .accordion-header > .accordion-button").filter(has_text=title).first
    expect(header).to_be_attached(timeout=timeout)
    if header.get_attribute("aria-expanded") != "true":
        header.click()
    wait_shiny(page, timeout)
    if probe:
        expect(page.locator(probe).first).to_be_visible(timeout=timeout)


def panel_title(sidebar, name: str):
    """The header of the left panel whose title STARTS with `name`: the heading of "Filters" goes on with the table it names (ADR-099), so an exact text would never match it."""
    return sidebar.locator(".accordion-button").filter(has_text=re.compile(rf"^\s*{re.escape(name)}"))


def open_export_panel(page: Page) -> None:
    open_left_panel(page, "Reproducibility bundle", "#export_bundle_download")


def open_plot(page: Page, plot_id: str, timeout: int = 60_000) -> None:
    """Exploration: open the plot `plot_id` by its id, whatever the order of the groups of the recipe: click the group tab that holds its plot tab, then the plot tab.
    A test must not assume that a plot is in the first group (RECIPES-CONSOLIDATE-ST22: the demo has the groups Quality Control, AMR, Plasmids, Curiosity, Results ...)."""
    tab = page.locator(f"a.nav-link[data-value='subtab_{plot_id}']")
    expect(tab).to_be_attached(timeout=timeout)
    group = page.evaluate(
        "(v) => { const t = document.querySelector(`a.nav-link[data-value='${v}']`); const pane = t && t.closest('.tab-pane'); return pane ? pane.getAttribute('data-value') : null; }",
        f"subtab_{plot_id}")
    if group:
        page.locator(f"a.nav-link[data-value='{group}']").first.click()
        wait_shiny(page, timeout)
    expect(tab).to_be_visible(timeout=timeout)
    tab.click()
    wait_shiny(page, timeout)
    # Idle is not enough: the server may still be drawing what was asked before the click, and the page is then idle for a moment with "Table to view" and the table of the plot BEFORE.
    # The column chooser of the data table carries the key of what it was drawn for, the open plot among it (`_chooser_key`), and it is sent with the new "Table to view".
    page.wait_for_function(
        """(plot) => { if (!document.querySelector('#data_strip_ui .theater-header-strip')) return true;      // no choice of the table on this page: nothing of the old plot to click
                       const key = document.querySelector('#preview_col_selector_key'); return !!key && key.value.split('|')[1] === plot; }""",
        arg=plot_id, timeout=timeout)
    wait_shiny(page, timeout)


def set_mode(page: Page, mode: str, wait_timeout: int = 10_000) -> None:
    """Switch the HOME mode and wait for the SERVER to have taken it (the caption under the control changes with the mode). The click can land before the control is ready, or be undone by a redraw
    of the mode row (found in the first test of several files, always under load): so wait for the control, click, and when the state did not change, click once more; then say plainly if it still did not."""
    wait_shiny(page, wait_timeout)       # after a switch of user space the page is still drawing HOME again: a click made then can land on the old control
    radio = page.locator(f"#home_mode input[value={mode}]")
    expect(radio).to_be_attached(timeout=30_000)
    caption = page.locator("#mode_caption_ui")
    was = caption.inner_text() if caption.count() else ""
    last_error = None
    for attempt in range(4):
        try:
            if attempt % 2 == 0:
                radio.check(force=True)
            else:
                page.locator(f"#home_mode label:has(input[value={mode}])").first.click()       # the visible label: another way in when the input click was undone
        except Exception as exc:        # Playwright: "Clicking the checkbox did not change its state" (the mode row was drawn again under the click)
            last_error = exc
        wait_shiny(page, wait_timeout)
        if radio.is_checked():
            break
        page.wait_for_timeout(1500 * (attempt + 1))        # the mode row is still being drawn again (entering or leaving Audit mode draws a lot): wait, then try again
        wait_shiny(page, wait_timeout)
    else:
        raise AssertionError(f"The mode control did not change to {mode!r} after four clicks (last error: {last_error})")
    if was and caption.count():
        try:
            page.wait_for_function("(was) => { const c = document.querySelector('#mode_caption_ui'); return !c || c.innerText !== was; }", arg=was, timeout=20_000)
        except Exception:
            pass       # the caption may be the same in both modes in some setups; the checked control below is the assertion
    wait_shiny(page, wait_timeout)
    expect(radio).to_be_checked()


def in_audit_mode(page: Page) -> bool:
    """True when the page is in Audit mode (the mode control says so)."""
    return page.locator("#home_mode input[value=audit]").count() > 0 and page.locator("#home_mode input[value=audit]").is_checked()


def set_view(page: Page, view: str) -> None:
    """The data choice "Table to view" of Exploration. In Audit mode the choice is hidden (slice 3a, D-0652): the table shown is the one chosen in "Path of the data" and shown with the
    button Show (`show_place`); with nothing shown it is the table the plot reads of the tab Exploration had, so `set_view(page, "T3")` is true already; any other view is asked of
    `show_place`. There are no plot tabs in Audit mode (slice 3b): when a TABLE is shown, `set_view(page, "T3")` fails and says to name the plot with `show_plot` (the helper never picks
    a plot for the test)."""
    if in_audit_mode(page):
        assert view == "T3", f"In Audit mode there is no 'Table to view': show the place with show_place(page, 'T1:<table>') instead of set_view({view!r})."
        expect(page.locator("#data_view")).to_have_count(0)
        wait_shiny(page)
        area = page.locator(".spv-audit-plot-area")
        assert not area.count() or "No figure" not in area.inner_text(), (
            "A table is shown and no figure is: name the plot whose table the test needs with show_plot(page, '<plot id>').")
        return
    # The choices are place ids (`place_path.choices`): Source, T1, `T2:<id>` and `T3:<id>` of the places on the path of the open plot, and `T3` (= the place the plot reads) only when the plot
    # reads a table or a named T2. A test that asks for "T2" or "T3" WITHOUT an id means "the one named T2 / named T3 of this plot" and is allowed only when the plot has exactly one: with none or
    # several the helper fails and the test must name the place (`T3:<id>`). Any other value is looked for as written, so a wrong name still fails.
    # No silent retries: a control that snaps back or loses a click is the fault HOME had before. Wait for the choices and for idle, choose ONCE, wait for idle, then assert that the choice is
    # still set and that the badge of the data table names it. The only second read allowed: the choices THEMSELVES were redrawn between the read and the click (the offered values changed);
    # when that happens twice the helper fails.
    redraws = 0
    while True:
        wait_shiny(page)
        expect(page.locator("#data_view input").first).to_be_attached(timeout=15_000)
        values = _offered(page)
        want = _resolve_view(view, values)
        try:
            page.locator(f'#data_view input[value="{want}"]').check(force=True, timeout=8_000)     # quoted: a place id such as `T2:<id>` holds a colon
        except Exception as exc:  # noqa: BLE001
            wait_shiny(page)
            if _offered(page) == values:
                raise AssertionError(f"The click on the data choice {want!r} was lost with the choices unchanged ({values}): {exc}") from exc
            redraws += 1
            assert redraws < 2, f"The choices of the data choice were redrawn twice under the click on {want!r}: {values} then {_offered(page)}"
            continue
        break
    wait_shiny(page)
    assert page.locator(f'#data_view input[value="{want}"]').is_checked(), f"The data choice {want!r} did not stay set after the click (the control snapped back)."
    tier = {"SRC": "Source"}.get(want, want.split(":")[0])
    expect(page.locator("#home_data_preview_badge")).to_contain_text(f"Viewing: {tier}", timeout=10_000)


def _offered(page: Page) -> list:
    return page.eval_on_selector_all("#data_view input", "els => els.map(e => e.value)")


def _resolve_view(view: str, values: list) -> str:
    """The value of the data choice a test means; fails when the name is ambiguous or absent (the test names the place then)."""
    if view in values or view not in ("T2", "T3"):
        return view
    named = [v for v in values if v.startswith(f"{view}:")]
    assert len(named) == 1, f"The data choice offers {values}: {view!r} is not one place of this plot ({len(named)} named {view}); name it ({view}:<id>)."
    return named[0]


def show_the_plots_table(page: Page) -> None:
    """Audit mode with a figure shown (what "nothing shown" means: the open plot): press the button "Show the table this plot reads" of the step bar, as a person does, so that a step can be tried (a figure is
    never a place for a step, D-1456). With a table shown already it does nothing."""
    button = page.locator(".spv-stepbar-reach-line button", has_text="Show the table this plot reads")
    if button.count():
        button.first.click()
        wait_shiny(page)
        expect(button).to_have_count(0, timeout=15_000)


def show_plot(page: Page, plot_id: str) -> None:
    """Audit mode: show the plot `plot_id` (the figure node P:<plot>; its table is the place the plot reads) in the one plot area. There are no plot tabs in Audit mode (slice 3b, D-0657): a plot is chosen in "Path of the data" and shown.
    Nothing stays chosen."""
    show_place(page, f"P:{plot_id}", keep_chosen=False)      # the figure is the node P:<plot> (the plot reads a named place; the figure is never a step place, D-1456)
    expect(page.locator(f"#plot_cell_{plot_id}")).to_be_attached(timeout=30_000)


def show_place(page: Page, place: str, keep_chosen: bool = True, busy_timeout: int = 10_000) -> None:
    """Audit mode: choose the place in "Path of the data" (a click on its line in the list, unless it is chosen already) and press Show on its line of the chosen places; wait until the
    lineage marks it as shown (slice 3a, D-0655). The panel must be on the page. `busy_timeout`: how long the app may stay busy after a click (a test that restores or exports gives more)."""
    line = page.locator(f"#lineage_root .spv-lin-line[data-id='{place}']")
    line.wait_for(state="attached", timeout=30_000)
    own_show = line.locator(".spv-lin-show")          # a figure or a source file is only seen: its own Show on its line, never chosen (D-1456)
    if own_show.count():
        own_show.first.click()
    else:
        if "chosen" not in (line.get_attribute("class") or ""):
            line.click()
            wait_shiny(page, busy_timeout)
        page.locator(f"#lineage_root .spv-lin-staged .spv-lin-show[data-place='{place}']").click()
    wait_shiny(page, busy_timeout)
    expect(page.locator(f"#lineage_root .spv-lin-line[data-id='{place}']")).to_have_class(re.compile(r"\bshown\b"), timeout=30_000)
    if not keep_chosen:
        # the place stays shown; nothing stays chosen (a chosen place is ticked in the dialog of Send to Audit, so a test that only wants to LOOK clears it)
        for b in page.locator("#lineage_root .spv-lin-clear").all():
            b.click()
    wait_shiny(page, busy_timeout)


def set_source(page: Page, table: str) -> None:
    page.locator("#source_table").select_option(table)
    wait_shiny(page)
    expect(page.locator("#source_table")).to_have_value(table)


_STILL_JS = """() => new Promise(resolve => {
  const read = () => { const e = document.querySelector('#audit_compare'); if (!e) return null; const r = e.getBoundingClientRect(); return [r.left, r.top, r.width, r.height].map(Math.round).join(','); };
  let last = read(), same = 0, ticks = 0;
  const timer = setInterval(() => { const now = read(); same = (now === last) ? same + 1 : 0; last = now; ticks += 1;
    if (same >= 4 || ticks > 60) { clearInterval(timer); resolve(same >= 4); } }, 100);
})"""


def set_compare(page: Page, on: bool) -> None:
    """Click the Compare switch once the screen has stopped moving under it: entering Audit mode opens the right panel (a width transition) and the layout
    above the switch settles a moment later; a click made while it moves lands beside the switch and changes nothing (found 2026-11-26)."""
    page.locator("#audit_compare").wait_for(state="attached", timeout=15_000)
    page.evaluate(_STILL_JS)
    page.locator("#audit_compare").set_checked(on, force=True)
    wait_shiny(page)


# D-0488: the data preview says its size in the badge ("12 rows", "1 row", "Showing 100 of 2340 rows"); the grid has no summary line of its own
_ROWS_JS = (r"(n) => { const t = (document.querySelector('#home_data_preview_badge') || {}).innerText || '';"
            r" const m = t.match(/(?:of )?(\d+) rows?\b/); return !!m && (n === null || +m[1] === n); }")


def preview_rows(page: Page) -> int:
    """The number of rows the data preview says its table has, read from the badge once it says one."""
    page.wait_for_function(_ROWS_JS, arg=None, timeout=20_000)
    text = page.locator("#home_data_preview_badge").inner_text()
    return int(re.search(r"(?:of )?(\d+) rows?\b", text).group(1))


def wait_preview_rows(page: Page, n: int, timeout: int = 20_000) -> None:
    """Retrying assertion: the data preview says its table has n rows."""
    page.wait_for_function(_ROWS_JS, arg=n, timeout=timeout)


def wait_preview_rows_below(page: Page, n: int, timeout: int = 20_000) -> None:
    """Retrying assertion: the data preview says its table has fewer than n rows."""
    page.wait_for_function(
        r"""(n) => { const t = (document.querySelector('#home_data_preview_badge') || {}).innerText || '';
                    const m = t.match(/(?:of )?(\d+) rows?\b/); return !!m && +m[1] < n; }""", arg=n, timeout=timeout)


def give_a_value(page: Page) -> None:
    """Give the value box of the add-row form a value (D-0915: the number boxes start empty, so "+ Add" adds nothing without one). A list of the column values: its first value is picked; a number box: the first value of the column in the preview."""
    page.wait_for_function("() => document.getElementById('fb_value') !== null", timeout=15_000)
    if page.evaluate("() => !!document.getElementById('fb_value').selectize"):
        page.wait_for_function("() => Object.keys(document.getElementById('fb_value').selectize.options).length > 0", timeout=15_000)
        page.evaluate("() => { const s = document.getElementById('fb_value').selectize; s.addItem(Object.keys(s.options)[0]); }")
    else:
        # a number that exists in the column (the first cell under its header in the preview), so that "not equal" removes rows
        cell = page.evaluate("""() => {
            const col = document.getElementById('fb_col').value;
            const ths = Array.from(document.querySelectorAll('#home_data_preview thead th'));
            const i = ths.findIndex(t => t.innerText.trim() === col);
            const td = document.querySelector('#home_data_preview tbody tr') && document.querySelector('#home_data_preview tbody tr').children[i];
            return i >= 0 && td ? td.innerText.trim() : '1';
        }""")
        page.locator("#fb_value").fill(cell)
        page.wait_for_timeout(200)
    wait_shiny(page)


# -- the one way to create an audit step (FLOW-3): stage a condition or a drop, Try, (mark), reason, Add to audit pipeline ----------------------------------
ADD_NOTICE = "Step added to the audit pipeline at"


def stage_condition(page: Page, column: str, op: str, value) -> None:
    """Audit mode or Exploration: build one condition row in the Filters panel on the table shown (a number is typed, a text is picked from the list of the column's values) and press "+ Add"."""
    from app.tests.test_filters_cleared_on_recipe_change import _choose_column_firmly
    from app.tests.test_shiny_smoke import _choose_fb_op
    _choose_column_firmly(page, column)
    _choose_fb_op(page, op)
    wait_shiny(page)
    page.wait_for_function("() => document.getElementById('fb_value') !== null", timeout=15_000)
    if page.evaluate("() => !!document.getElementById('fb_value').selectize"):     # a list of the column's values: the value is picked from it (its text)
        text = str(value)
        page.wait_for_function("(v) => { const e = document.getElementById('fb_value'); return e && e.selectize && Object.keys(e.selectize.options).includes(v); }", arg=text, timeout=15_000)
        page.evaluate("(v) => document.getElementById('fb_value').selectize.addItem(v)", text)
        page.wait_for_function("(v) => document.getElementById('fb_value').selectize.items.includes(v)", arg=text, timeout=5_000)
    else:
        page.locator("#fb_value").fill(repr(value))
        page.wait_for_timeout(200)
    wait_shiny(page)
    page.locator("#filter_add_row").click()
    wait_shiny(page)


ADDING_CLASS = "spv-step-adding-on"      # set at the click on "Confirm and add", taken away when the app has answered (`app/src/www/adding_step.js`)


def confirm_and_add(page: Page, button, timeout: int = 90_000) -> None:
    """Press "Confirm and add" and wait until the app has answered the click. `wait_shiny` alone is no such wait: right after a click the page is not yet marked busy, so it returns at once."""
    button.click()
    page.wait_for_function("(name) => !document.documentElement.classList.contains(name)", arg=ADDING_CLASS, timeout=timeout)
    wait_shiny(page, timeout)


def add_to_pipeline(page: Page, reason: str, expected_places: int | None = None) -> None:
    """The staged step (a condition built with `stage_condition`, or columns deselected for `drop_columns`) is TRIED already (its panel is on the page): type the reason ONCE (right panel, D-0778) and press
    "Confirm and add" at each pending place, one place at a time (D-0782), waiting for its notice, until the decision is complete and the trial is gone. `expected_places`: the number of places the
    decision must be written at (the last notice says "Written at N of N places")."""
    panel = page.locator(".spv-trial-panel")
    expect(panel).to_be_visible(timeout=60_000)
    box = page.locator("input[id^='trial_reason_']")
    box.fill(reason)
    box.press("Tab")
    wait_shiny(page)
    written = 0
    while True:
        button = page.locator("button[id^='place_add_']").first
        expect(button).to_be_enabled(timeout=15_000)
        clicked_id = button.get_attribute("id")
        close_added_lines(page)      # the line of an earlier click goes first, so that the line read below is the line of THIS click
        button.click()
        written += 1
        # The line stays 8 s (trial_handlers.py, `duration=8`) and the page can compute longer than that after an add: the line is read BEFORE waiting for the quiet page.
        notice = page.locator("#shiny-notification-panel")
        expect(notice).to_contain_text(ADD_NOTICE, timeout=60_000)
        if written == expected_places:
            expect(notice).to_contain_text(f"Written at {expected_places} of {expected_places} {'place' if expected_places == 1 else 'places'}", timeout=30_000)
        wait_shiny(page, 60_000)
        # the notice is sent before the panel is drawn again: the button just pressed can still be on the page, and counting the buttons then takes it
        # for a pending place (a second click, "written at 2 places" for a one-place step; the app ignores that second click, so the fault is the helper's).
        # Wait until THAT button (its id holds the number of the Try and the place) is gone; what remains are the places still pending.
        page.wait_for_function("(id) => !document.getElementById(id)", arg=clicked_id, timeout=30_000)
        if page.locator("button[id^='place_add_']").count() == 0:
            break
    if expected_places is not None:
        assert written == expected_places, f"the step was written at {written} places, expected {expected_places}"
    expect(panel).to_have_count(0, timeout=15_000)
    refuse_error_notices(page)


def refuse_error_notices(page: Page) -> None:
    """Fail when an error notice stands on the page: a helper must never close one, or let it pass, unseen."""
    errors = page.locator("#shiny-notification-panel .shiny-notification-error").all_inner_texts()
    assert not errors, f"An error notice stands on the page: {errors}"


def close_added_lines(page: Page) -> None:
    """Close the "Step added" lines, and no other notice; fails when an error notice stands on the page."""
    refuse_error_notices(page)
    page.evaluate("(words) => document.querySelectorAll('#shiny-notification-panel .shiny-notification').forEach(n => {"
                  " if (n.innerText.includes(words)) n.querySelector('.shiny-notification-close').click(); })", ADD_NOTICE)


def try_staged(page: Page) -> None:
    """Press Try (in the Filters panel, to the right of "+ Add") on the staged condition and wait for the panel of the trial."""
    expect(page.locator("#step_try")).to_be_enabled(timeout=15_000)
    page.locator("#step_try").click()
    wait_shiny(page, 90_000)
    expect(page.locator(".spv-trial-panel")).to_be_visible(timeout=60_000)


def add_condition_step(page: Page, column: str, op: str, value, reason: str, expected_places: int | None = None) -> None:
    """The whole way, for a condition: stage it on the table shown, Try, reason, Confirm and add at each place."""
    stage_condition(page, column, op, value)
    try_staged(page)
    add_to_pipeline(page, reason, expected_places)


def drop_columns(page: Page, columns: list, reason: str, expected_places: int | None = None) -> None:
    """The whole way, for a column drop: deselect the columns in the column chooser of the table shown, the column drop's own Try beside the table, reason, Confirm and add at each place."""
    for column in columns:
        page.evaluate("(c) => { const s = document.getElementById('preview_col_selector').selectize; s.removeItem(c); }", column)
    wait_shiny(page)
    expect(page.locator("#step_try_drop")).to_be_enabled(timeout=15_000)
    page.locator("#step_try_drop").click()
    wait_shiny(page, 90_000)
    add_to_pipeline(page, reason, expected_places)


def demo_words():
    """The demo recipe's words for what is counted (`utils.entity_words`): "entity" and "entities" until the recipe names its own (section `entity`)."""
    from pathlib import Path

    from utils.config_loader import ConfigManager
    from utils.entity_words import entity_words
    recipe = Path(__file__).resolve().parents[2] / "testing" / "recipes" / "1_test_data_ST22_dummy.yaml"
    return entity_words(ConfigManager(str(recipe)).raw_config)


# A notice stays on the screen for a few seconds and then goes, so a read of "how many are on the screen now" depends on when it is
# made: too early it finds none (the notice has not arrived), too late it finds none (it has gone). The page therefore keeps a
# record of every notice that was ever added (a MutationObserver installed before the first click), and the test counts that record:
# it waits until the expected number is there, then waits a short time and checks that no further one came.
RECORD_NOTICES = """() => {
  if (window.__seenNotices) return;
  window.__seenNotices = [];
  const note = (node) => {
    // One entry for each time a notice is SHOWN, in both ways Shiny does it: a whole notification added with its text inside, or a notification already there (a panel's result
    // line has a fixed id) whose text node is REPLACED. A notification added empty gets its text node a moment later: that one is recorded then, not twice.
    if (node.nodeType !== 1 || !node.classList) return;
    if (node.classList.contains('shiny-notification-content-text')) {
      window.__seenNotices.push(node.textContent);
    } else if (node.classList.contains('shiny-notification')) {
      const text = node.querySelector('.shiny-notification-content-text');
      if (text && text.textContent) window.__seenNotices.push(node.textContent);
    }
  };
  new MutationObserver((records) => records.forEach(r => r.addedNodes.forEach(note)))
    .observe(document.body, {childList: true, subtree: true});
}"""


def clear_notices(page: Page) -> None:
    """Empty the record (installing it first if the page has none): call it just before the action whose silence is tested."""
    page.evaluate(RECORD_NOTICES)
    page.evaluate("() => { window.__seenNotices.length = 0; }")


def notices_said(page: Page, word: str) -> list:
    """The recorded notices that hold `word`. A page without a record (a reload) fails: an empty answer from it would pass every "no notice"."""
    said = page.evaluate("() => window.__seenNotices || null")
    assert said is not None, "no record of the notices on this page"
    return [t for t in said if word in t]


def wait_notice_said(page: Page, word: str, timeout: int = 30_000) -> None:
    """Wait until a notice holding `word` has been said since `clear_notices`, whether or not it is still on the screen: a notice lasts some seconds, and a page that stays busy
    longer than that has taken it away again before a locator looks for it."""
    page.wait_for_function("(word) => window.__seenNotices.some(t => t.includes(word))", arg=word, timeout=timeout)


# What a click led to, recorded in the page: the frames the page sends, whether the button was bound at the click, the value of one control over time. Nothing is read unless the test fails.
_WATCH_CLICK = """([button, control]) => {
  const t0 = performance.now(), at = () => Math.round(performance.now() - t0);
  const record = window.__spvClick = {clicks: [], sent: [], values: []};
  const socket = window.Shiny.shinyapp.$socket, send = socket.send;
  socket.send = function (data) {
    if (String(data).indexOf(button) !== -1) record.sent.push([at(), String(data).slice(0, 300)]);
    return send.apply(this, arguments);
  };
  const clicked = (e) => {
    const b = e.target.closest && e.target.closest('button');
    if (b && b.id.indexOf(button) === 0) record.clicks.push([at(), b.id, b.classList.contains('shiny-bound-input') ? 'bound' : 'NOT bound', b.isConnected ? 'on the page' : 'replaced']);
  };
  document.addEventListener('click', clicked, true);
  const sample = () => {
    const c = document.querySelector(control), value = c ? c.value : '(no such control)';
    if (!record.values.length || record.values[record.values.length - 1][1] !== value) record.values.push([at(), value]);
  };
  sample();
  const timer = setInterval(sample, 100);
  record.stop = () => { clearInterval(timer); socket.send = send; document.removeEventListener('click', clicked, true); };
}"""


@contextmanager
def explain_click(page: Page, button: str, control: str, app_log: Path | None = None):
    """Around a click and the wait for what it must change: an `AssertionError` or a time out inside says the notices since here, what the page sent for the button (`button`: the start of
    its id), whether the button was bound when clicked, the values of `control` (a CSS selector) over time, and the last lines of the app's output (`app_log`). Passing costs nothing."""
    clear_notices(page)
    page.evaluate(_WATCH_CLICK, [button, control])
    try:
        yield
    except (AssertionError, PageError) as failure:
        seen = page.evaluate("() => ({clicks: window.__spvClick.clicks, sent: window.__spvClick.sent, values: window.__spvClick.values, notices: window.__seenNotices})")
        tail = app_log.read_text(errors="replace").splitlines()[-30:] if app_log else []
        lines = [f"What followed the click on '{button}...' (times in ms after the watch began):",
                 f"  clicks on the button (id, bound, on the page): {seen['clicks'] or 'NONE reached a button'}",
                 f"  frames sent to the server with the button's input: {seen['sent'] or 'NONE'}",
                 f"  values of {control} over time: {seen['values']}",
                 f"  notices since: {seen['notices'] or 'none'}",
                 "  last lines of the app's output:", *[f"    {line[:200]}" for line in tail]]
        raise AssertionError(f"{failure}\n\n" + "\n".join(lines)) from failure
    finally:
        page.evaluate("() => window.__spvClick && window.__spvClick.stop()")
