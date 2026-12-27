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
- the room below the mark (3 times the distance to its own table) is measured at 100 %, the size the map opens with, also on a map of many rows; zoomed out to the smallest and in to the largest the rest holds;
- a node that is shown, chosen, marked and under the pointer keeps the frame around the dark ring, so that each can be told.

Mutation index (each seen failing): MUTATION M4 the start view of HOME's map with no room at the left; MUTATION M1 HOME's rows as close as before (`HOME_DY = 17`); MUTATION M2 the mark beside the dot as before; MUTATION M3 the frame no larger than the dot; MUTATION M5 `HOME_DY = 30` (seen failing on the map of many rows).
"""
import json

import pytest
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.tests.browser_view import set_mode, wait_shiny
from app.tests.conftest import shiny_app  # noqa: F401
from app.tests.test_home_map_double_click_browser import NEEDS_AUDIT, _enter_audit, back_to_exploration, ready  # noqa: F401
from app.tests.test_lineage_view_browser import _dot, _open_panel
from app.tests.test_shiny_smoke import _choose_recipe, _open_app, _wait_shiny
from utils.lineage_data import lineage_of
from utils.lineage_layout import HOME_DY, view_data

# for every node as the shown one: what is wrong with the boxes on the screen
_CHECK = """async (args) => {
  const [ids, only, rest] = args;
  const root = document.getElementById('lineage_root');
  const send = (name, value) => Shiny.shinyapp.dispatchMessage(JSON.stringify({custom: {[name]: value}}));
  const marks = {}; ids.forEach(i => { marks[i] = 1; });
  await send('lineage_marks', marks);
  const dots = Array.from(root.querySelectorAll('.spv-lin-dot')).filter(d => d.style.display !== 'none');
  const box = e => e.getBoundingClientRect();
  const hit = (a, b) => a.left < b.right - 0.5 && b.left < a.right - 0.5 && a.top < b.bottom - 0.5 && b.top < a.bottom - 0.5;
  // the screen distance between two boxes (0 when they touch or overlap), and a table as it is with the 2.5 px ring of a chosen place around it
  const dist = (a, b) => Math.hypot(Math.max(0, a.left - b.right, b.left - a.right), Math.max(0, a.top - b.bottom, b.top - a.bottom));
  const ringed = b => ({left: b.left - 2.5, right: b.right + 2.5, top: b.top - 2.5, bottom: b.bottom + 2.5});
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
    // the mark is part of its own table: it touches the green frame, and it is nearer to its own square than to any other; a chosen table below does not touch it
    const k = own.width / 11;
    // the room below the mark is promised at the size the map opens with, so it is measured there
    if (rest && Math.abs(k - 1) > 0.02) { wrong.push([id, 'not at 100 %', k]); continue; }
    const under = bg.top - frame.bottom;
    if (under > k * 1 + 0.5 || under < -k * 1 - 0.5) wrong.push([id, 'mark not joined to its frame', under]);
    const mine = dist(bg, own);
    for (const other of dots) if (other !== dot) {
      if (!(mine < dist(bg, box(other)))) wrong.push([id, 'mark as near to another table', other.dataset.id, mine, dist(bg, box(other))]);
      if (dist(bg, ringed(box(other))) <= 0) wrong.push([id, 'a chosen table below would touch the mark', other.dataset.id]);
      if (rest && dist(bg, box(other)) < 3 * mine - 0.5) wrong.push([id, 'no room below the mark', other.dataset.id, mine, dist(bg, box(other))]);
    }
    if (frame.left > own.left - 1 || frame.right < own.right + 1 || frame.top > own.top - 1 || frame.bottom < own.bottom + 1) wrong.push([id, 'frame does not go around']);
    const stars = Array.from(root.querySelectorAll('.spv-lin-dotmark')).filter(e => e.style.display !== 'none' && e.textContent);
    if (!only && bg.left < box(root.querySelector('.spv-lin-map')).left) wrong.push([id, 'cut at the left']);
    for (const other of dots) if (other !== dot && hit(bg, box(other))) wrong.push([id, 'over the table', other.dataset.id]);
    for (const star of stars) if (hit(bg, box(star))) wrong.push([id, 'over a star', star.dataset.for]);
    // the star of the shown table is beside its square, nearer to it than to any other table
    const mineStar = stars.filter(e => e.dataset.for === id);
    if (mineStar.length !== 1) wrong.push([id, 'star count', mineStar.length]);
    else {
      const s = box(mineStar[0]), d = dist(s, own);
      if (dist(s, frame) > 1.5 * k + 0.5) wrong.push([id, 'star not beside its frame', dist(s, frame)]);
      for (const other of dots) if (other !== dot && !(d < dist(s, box(other)))) wrong.push([id, 'star as near to another table', other.dataset.id, d, dist(s, box(other))]);
    }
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


def _enter_audit_at_full_size(page: Page) -> None:
    """`_enter_audit` zooms the map out, for the tests that click dots below the box: back to 100 %, the size the map opens with."""
    _enter_audit(page)
    page.locator("#lineage_root .spv-lin-zoom").filter(has_text="Reset view").click()


def _ids(page: Page) -> list:
    return page.locator("#lineage_root .spv-lin-dot").evaluate_all("els => els.filter(e => e.style.display !== 'none').map(e => e.dataset.id)")


@NEEDS_AUDIT
def test_the_mark_of_every_shown_node_is_under_it_and_over_no_other(ready: Page):
    page = ready
    _enter_audit_at_full_size(page)
    ids = _ids(page)
    assert len(ids) > 50
    got = page.evaluate(_CHECK, [ids, None, True])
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
        got = page.evaluate(_CHECK, [ids, few, False])
        assert got == [], (name, got[:12])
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


# two tables of one column, of two different graphs, with no other table between them: two places of one graph replace each other as a choice, so only these can be chosen together
_STACKED = """() => { const g = {}; JSON.parse(document.querySelector('#lineage_root script').textContent).nodes.forEach(n => { g[n.id] = n.group; });
    const d = Array.from(document.querySelectorAll('#lineage_root .spv-lin-dot')).filter(e => e.style.display !== 'none' && e.dataset.id.startsWith('T1:'))
    .map(e => { const b = e.getBoundingClientRect(); return [e.dataset.id, Math.round(b.left), b.top]; }).sort((a, b) => a[1] - b[1] || a[2] - b[2]);
    for (let i = 1; i < d.length; i++) if (d[i][1] === d[i - 1][1] && g[d[i][0]] !== g[d[i - 1][0]]) return [d[i - 1][0], d[i][0]];
    return []; }"""


@NEEDS_AUDIT
def test_the_mark_stays_with_its_table_when_two_stacked_tables_are_chosen_together(ready: Page):
    page = ready
    _enter_audit_at_full_size(page)
    pair = page.evaluate(_STACKED)
    assert len(pair) == 2, pair
    for place in pair:
        page.locator(f'#lineage_root .spv-lin-line[data-id="{place}"]').click()
        wait_shiny(page)
    expect(page.locator("#lineage_root .spv-lin-staged-line")).to_have_count(2)
    rings = [_dot(page, place).evaluate("d => getComputedStyle(d).fill") for place in pair]
    assert rings == ["rgb(26, 26, 26)"] * 2, rings      # both look chosen
    got = page.evaluate(_CHECK, [_ids(page), pair, True])
    assert got == [], got[:12]
    for place in pair:
        page.locator(f'#lineage_root .spv-lin-line[data-id="{place}"]').click()
        wait_shiny(page)


def _many_rows(tables: int) -> dict:
    """The map data of a recipe with `tables` tables and one plot each: as many rows as tables, whatever the shipped recipes hold."""
    raw = {"id": "many", "data_schemas": {f"table_{i:03d}": {"input_fields": {"id": {"type": "String"}}, "tier1": {"steps": []}} for i in range(tables)},
           "analysis_groups": {"g": {"ui_label": "g", "plots": {f"plot_{i:03d}": {"ui_label": f"plot {i}", "from": f"table_{i:03d}", "layers": [{"name": "plotnine_geom_point"}]}
                                                                 for i in range(tables)}}}}
    return view_data(lineage_of(raw), dy=HOME_DY)


@NEEDS_AUDIT
def test_the_mark_keeps_its_room_on_a_map_of_many_rows(ready: Page):
    """A map of 120 rows opens at 100 % like any other (it is never fitted to its box) and the rule holds there; zoomed out twice by the user the mark is still the nearest to its own table and touches no other.
    The panel's data is replaced in the page by a made-up recipe; the script builds the map from it as it does from the server's."""
    page = ready
    _enter_audit(page)
    data = _many_rows(120)
    page.evaluate("""json => { const n = document.createElement('div'); n.id = 'lineage_root'; n.className = 'spv-lineage';
        const s = document.createElement('script'); s.type = 'application/json'; s.textContent = json; n.appendChild(s); document.getElementById('lineage_root').replaceWith(n); }""", json.dumps(data))
    expect(page.locator("#lineage_root .spv-lin-dot")).to_have_count(len(data["nodes"]))
    wait_shiny(page)
    ids = _ids(page)
    few = [ids[0], ids[1], "T1:table_060", "P:plot_060", ids[-1]]
    assert page.evaluate(_CHECK, [ids, few, True])[:12] == []      # as it opens, before any zoom button
    for _ in range(2):
        page.locator("#lineage_root .spv-lin-zoom").filter(has_text="-").click()
    assert page.evaluate(_CHECK, [ids, few, False])[:12] == []


# last in the file: it opens other recipes in the shared page
@NEEDS_AUDIT
@pytest.mark.parametrize("recipe", ["figshare_integration", "cgmlst_hamming"])
def test_the_mark_is_part_of_its_own_table_on_the_other_shipped_recipes(page: Page, shiny_app: ShinyAppProc, recipe: str):
    """The same at 100 %, the smallest and the largest zoom, on every table and figure."""
    _open_app(page, shiny_app.url)
    _choose_recipe(page, recipe)
    _wait_shiny(page, 180_000)
    set_mode(page, "audit", wait_timeout=60_000)
    _open_panel(page, wait_timeout=60_000)
    wait_shiny(page, 60_000)
    ids = _ids(page)
    assert len(ids) > 3
    assert page.evaluate(_CHECK, [ids, None, True])[:12] == []
    buttons = page.locator("#lineage_root .spv-lin-zoom")
    for name, button, times in (("out", "-", 6), ("in", "+", 12)):
        for _ in range(times):
            buttons.filter(has_text=button).click()
        got = page.evaluate(_CHECK, [ids, ids, False])
        assert got == [], (name, got[:12])
        buttons.filter(has_text="Reset view").click()
    set_mode(page, "exploration", wait_timeout=60_000)
