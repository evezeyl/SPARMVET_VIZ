"""The "shown" mark, the frame and the "*" of HOME's map lie under their own table and over no other (D-1171, D-1422), in the browser.

Run (qa app features):
    PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_home_map_shown_mark_browser.py -q

# @deps
# consumes: app/src/www/lineage_view.js (the shown mark, the frame, the place of the "*"), libs/utils/src/utils/lineage_layout.py (HOME_DY), config/ui/theme.css section 44
# doc: .claude/design/spaces/HOME.md section on the lineage panel, .claude/knowledge/decision_ledger.md (D-1171, D-1422)
# @end_deps

On the demo `1_test_data_ST22_dummy`, every node in turn is made the shown one (the message the server sends, `lineage_shown`), with a "*" at every node (the message `lineage_marks`), and the
boxes drawn on the screen are compared:
- the word "shown" is inside its green fill, centred under its own dot and below its frame;
- the fill overlaps no other dot and no other "*"; the "*" of the node is under it too and beside the fill, still visible;
- in the first column it is not cut by the left edge of the map at the start view;
- zoomed out to the smallest and in to the largest the same holds;
- a node that is shown, chosen, marked and under the pointer keeps the frame around the dark ring, so that each can be told.

Mutation index (each seen failing): MUTATION M4 the start view of HOME's map with no room at the left; MUTATION M1 HOME's rows as close as before (`HOME_DY = 17`); MUTATION M2 the mark beside the dot as before; MUTATION M3 the frame no larger than the dot.
"""
import pytest
from playwright.sync_api import Page

from app.tests.browser_view import wait_shiny
from app.tests.conftest import shiny_app  # noqa: F401
from app.tests.test_home_map_double_click_browser import NEEDS_AUDIT, _enter_audit, back_to_exploration, ready  # noqa: F401
from app.tests.test_lineage_view_browser import _dot

# for every node as the shown one: what is wrong with the boxes on the screen
_CHECK = """async (args) => {
  const [ids, only] = args;
  const root = document.getElementById('lineage_root');
  const send = (name, value) => Shiny.shinyapp.dispatchMessage(JSON.stringify({custom: {[name]: value}}));
  const marks = {}; ids.forEach(i => { marks[i] = 1; });
  await send('lineage_marks', marks);
  const dots = Array.from(root.querySelectorAll('.spv-lin-dot')).filter(d => d.style.display !== 'none');
  const box = e => e.getBoundingClientRect();
  const hit = (a, b) => a.left < b.right - 0.5 && b.left < a.right - 0.5 && a.top < b.bottom - 0.5 && b.top < a.bottom - 0.5;
  const shownEls = sel => Array.from(root.querySelectorAll(sel)).filter(e => e.style.display !== 'none' && e.textContent !== undefined);
  const wrong = [];
  for (const id of (only || ids)) {
    await send('lineage_shown', {place: id});
    const dot = root.querySelector(`.spv-lin-dot[data-id="${CSS.escape(id)}"]`);
    const bgs = shownEls('.spv-lin-shownbg'), frames = shownEls('.spv-lin-shownframe');
    const words = shownEls('.spv-lin-shownmark').filter(e => e.textContent);
    if (bgs.length !== 1 || words.length !== 1 || frames.length !== 1) { wrong.push([id, 'count', bgs.length, words.length, frames.length]); continue; }
    const bg = box(bgs[0]), word = box(words[0]), frame = box(frames[0]), own = box(dot);
    if (words[0].textContent !== '\\u2713 shown' || word.left < bg.left - 0.5 || word.right > bg.right + 0.5) wrong.push([id, 'word not inside', word.width, bg.width]);
    if (Math.abs((bg.left + bg.right) / 2 - (own.left + own.right) / 2) > 1.5) wrong.push([id, 'not centred']);
    if (bg.top < own.bottom) wrong.push([id, 'not under its table']);
    if (frame.left > own.left - 1 || frame.right < own.right + 1 || frame.top > own.top - 1 || frame.bottom < own.bottom + 1) wrong.push([id, 'frame does not go around']);
    const stars = Array.from(root.querySelectorAll('.spv-lin-dotmark')).filter(e => e.style.display !== 'none' && e.textContent);
    if (!only && bg.left < box(root.querySelector('.spv-lin-map')).left) wrong.push([id, 'cut at the left']);
    for (const other of dots) if (other !== dot && hit(bg, box(other))) wrong.push([id, 'over the table', other.dataset.id]);
    let ownStar = 0;
    for (const star of stars) {
      const s = box(star);
      const centre = (s.left + s.right) / 2;
      if (hit(bg, s)) wrong.push([id, 'over a star', centre - bg.right]);
      if (s.top > own.bottom - 0.3 * bg.height && centre >= (own.left + own.right) / 2 - 1 && centre <= bg.right + 0.25 * bg.width && s.top < bg.bottom) ownStar += 1;
    }
    if (ownStar !== 1) wrong.push([id, 'its star is not under it', ownStar]);
  }
  await send('lineage_shown', {place: null});
  // a "*" reads as its own table's: it lies clearly nearer to its own dot than to the dot below in the same column
  const centre = e => { const b = box(e); return [(b.left + b.right) / 2, (b.top + b.bottom) / 2]; };
  for (const star of Array.from(root.querySelectorAll('.spv-lin-dotmark')).filter(e => e.style.display !== 'none' && e.textContent)) {
    const own = root.querySelector(`.spv-lin-dot[data-id="${CSS.escape(star.dataset.for)}"]`);
    const s = centre(star), o = centre(own);
    for (const other of dots) {
      const n = centre(other);
      if (other !== own && Math.abs(n[0] - o[0]) < 1 && n[1] > o[1] && !(s[1] - o[1] < 0.75 * (n[1] - s[1]))) wrong.push([star.dataset.for, 'its star reads as the table below', other.dataset.id]);
    }
  }
  await send('lineage_marks', {});
  return wrong;
}"""


def _ids(page: Page) -> list:
    return page.locator("#lineage_root .spv-lin-dot").evaluate_all("els => els.filter(e => e.style.display !== 'none').map(e => e.dataset.id)")


@NEEDS_AUDIT
def test_the_mark_of_every_shown_node_is_under_it_and_over_no_other(ready: Page):
    page = ready
    _enter_audit(page)
    ids = _ids(page)
    assert len(ids) > 50
    got = page.evaluate(_CHECK, [ids, None])
    assert got == [], (len(got), sorted({w[1] for w in got}), [w for w in got if w[1] != "word not inside"][:12])


@NEEDS_AUDIT
def test_the_mark_stays_clear_when_the_map_is_zoomed(ready: Page):
    page = ready
    _enter_audit(page)
    ids = _ids(page)
    few = ["T1:ResFinder", "T1:MLST", "P:amr_heatmap", ids[0], ids[-1]]      # a dense part, a plot, the first and the last dot drawn
    buttons = page.locator("#lineage_root .spv-lin-zoom")
    for name, button, times in (("out", "-", 6), ("in", "+", 12)):
        for _ in range(times):
            buttons.filter(has_text=button).click()
        assert page.evaluate(_CHECK, [ids, few]) == [], name
        buttons.filter(has_text="Reset view").click()


@NEEDS_AUDIT
def test_shown_chosen_marked_and_hovered_on_one_table_can_each_be_told(ready: Page):
    page = ready
    _enter_audit(page)
    _dot(page, "T1:ResFinder").click()
    wait_shiny(page)
    page.evaluate("""async () => { await Shiny.shinyapp.dispatchMessage(JSON.stringify({custom: {lineage_marks: {'T1:ResFinder': 1}}}));
                                   await Shiny.shinyapp.dispatchMessage(JSON.stringify({custom: {lineage_shown: {place: 'T1:ResFinder'}}})); }""")
    dot = _dot(page, "T1:ResFinder")
    dot.hover()
    got = dot.evaluate("""d => { const f = Array.from(document.querySelectorAll('#lineage_root .spv-lin-shownframe')).filter(e => e.style.display !== 'none')[0];
        const s = getComputedStyle(d), fs = getComputedStyle(f);
        return {fill: s.fill, ring: parseFloat(s.strokeWidth), outline: s.outlineStyle + ' ' + s.outlineColor, frame: fs.stroke, frameFill: fs.fill,
                gap: (f.getBoundingClientRect().width - d.getBoundingClientRect().width) / 2}; }""")
    assert got["fill"] == "rgb(26, 26, 26)" and got["frame"] == "rgb(30, 126, 52)" and got["frameFill"] == "none", got
    assert got["outline"] == "solid rgb(52, 91, 235)", got
    assert got["gap"] > got["ring"] / 2 + 0.5, got      # the frame lies outside the dark ring of the chosen place
