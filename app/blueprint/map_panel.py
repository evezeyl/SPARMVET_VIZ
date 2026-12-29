"""The map of the data on the BLUEPRINT screen (slice BP-S19; design BLUEPRINT.md section 3 "The map for navigation" and section 8.1; D-1145).

WHAT THE USER SEES. In the left panel, above the tree of the recipe parts, a foldable "Map of the data": the same picture HOME draws in its panel "Path of the data" (the shared
layout `utils.lineage_layout`, the shared script `app/src/www/lineage_view.js`). A click on a dot selects that place, exactly as a click on its line in the tree does, and a click on a
line in the tree moves the mark on the map to the dot: ONE selection (`selected` of the screen), two ways to make it. Under the map, the menu of the selected node: "Branch from here" (the
branch actions of the end of that tier, the same buttons the right panel offers), "Add a step here", for a named T2 or named T3 "Rename this place" and "Delete this place" (they open the form in the right panel, PLACE-RENAME-DELETE-BLUEPRINT), "Show in the recipe text".

WHAT IT DOES NOT DRAW. A named place with no steps is not a dot of the map (design 3): it is a place that only the tree reaches. A recipe that cannot be drawn as a graph (a join names a table that
does not exist) shows "The map cannot be drawn: <why>"; the tree and the forms keep working (D-0009: never blocking).

FOCUS (D-1788). "Focus the map on this" in the node menu reduces the map to what is before or after one table, named place or plot (`utils.recipe_graph`); the lines above the map say how many
tables, named places and plots are hidden, what the check found there, and "Show all" draws the whole map again. A view only: the recipe, undo, the check and the tree are not touched. The
focus follows edits and ends, with a line, when its place is no longer in the recipe.

HOW THE TWO MEET. The script keeps the choice in the browser and tells the server through `lineage_chosen` (in single mode: one place); the server selects the tree node of that place. When the
selection changes by the tree, the server sends the message `lineage_select` with the place; the script marks it and does not answer (no loop). Places where the check found an error carry a "!", places with only advices an "i" (D-1405) (message `lineage_problems`; the map is not drawn again for it). The map is drawn again only when its data changes
(the JSON is compared before it is written, rule R3), so a click never draws it again (rule R4).

PROVISIONAL (the builder's choices, not decided): the words; that the node menu is a bar under the map for the selected node and not a pop-up at the dot; that the left panel keeps its width and the
list of the HOME panel is hidden here (the tree is the list).

Two-Category Law: `map_view`, `place_of_key`, `key_of_place`, `file_of_selection` are pure (no Shiny); `map_ui`, `map_server` only draw and route.

# @deps
# provides: class:Focus, function:focus_target, function:focus_words, function:outside_words, function:map_ui, function:map_server, function:map_view, function:place_of_key, function:key_of_place, function:file_of_selection, function:problem_places (returns {place: {errors, advices}}), class:MapView
# consumes: app/blueprint/screen_model.py, libs/utils/src/utils/lineage_data.py, libs/utils/src/utils/lineage_layout.py, libs/utils/src/utils/declared_plans.py, libs/utils/src/utils/recipe_graph.py, libs/utils/src/utils/recipe_edit.py, app/src/www/lineage_view.js
# consumed_by: app/blueprint/screen.py, app/tests/test_blueprint_map_panel.py, app/tests/test_blueprint_map_browser.py, app/tests/test_blueprint_place_rename_delete_browser.py
# doc: .claude/design/spaces/BLUEPRINT.md (sections 3, 8.1), config/ui/theme.css (sections 38, 41), .claude/knowledge/decision_ledger.md (D-1145, D-1149)
# @end_deps
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence

from shiny import reactive, render, ui

from utils.declared_plans import declared_plan_book
from utils.lineage_data import lineage_of
from utils.lineage_layout import view_data
from utils.recipe_edit import include_places
from utils import recipe_tiers
from utils.recipe_graph import RecipeGraphError, build_graph

EMPTY_WORDS = "The recipe has no table or plot to draw yet."
BRANCH_LABELS = {"new_t2": "New named T2", "new_t3": "New named T3", "new_plot": "New plot", "new_join": "New join", "copy_plot": "Copy plot"}


@dataclass(frozen=True)
class Focus:
    """The map reduced to one table or plot (D-1788): `target` its id in the graph (`T1:x`, `T2:x`, `T3:x`, `P:x`), `kept` the ids that are before or after it (itself included),
    `tables`, `places` (named T2 and T3) and `plots` hidden, `hidden_inputs` the names of the hidden tables that a table kept after it also reads (a later join)."""
    target: str
    name: str
    kept: frozenset
    tables: int
    places: int
    plots: int
    hidden_inputs: tuple


@dataclass(frozen=True)
class MapView:
    """What the map shows: the data for the browser (`payload`, the output of `lineage_layout.view_data`), or the plain words why there is none (`problem`); `focus` when it is reduced;
    `gone` when the focus asked for is not in the recipe any more."""
    payload: Optional[Dict[str, Any]]
    problem: str = ""
    focus: Optional[Focus] = None
    gone: bool = False
    present: frozenset = frozenset()      # the ids of the graph


def _name_of(graph: Any, node_id: str) -> str:
    """The name a line of the map's words uses for a node: the recipe's name of a named place, else the id."""
    node = graph.node(node_id)
    entry = graph.place_entry(node_id) if node.kind in recipe_tiers.NAMED_KINDS else None
    return str((entry or {}).get("ui_label") or "").strip() or node.name


def _without_loops(raw: dict) -> dict:
    """The recipe without the entries of a `from:` that lead a joined table back to itself (a loop cannot be drawn). The loop is told by the check (F05), and the joined table
    carries its mark on the map; the recipe itself is not changed."""
    joins = raw.get("joins")
    if not isinstance(joins, dict):
        return raw

    def reads(start: Any, target: str) -> bool:
        seen, todo = set(), [start]
        while todo:
            name = todo.pop()
            if name == target:
                return True
            if isinstance(name, str) and name not in seen:
                seen.add(name)
                body = joins.get(name)
                listed = body.get("from") if isinstance(body, dict) else None
                todo.extend(listed if isinstance(listed, list) else [])
        return False

    trimmed = {}
    for jid, body in joins.items():
        listed = body.get("from") if isinstance(body, dict) else None
        trimmed[jid] = dict(body, **{"from": [n for n in listed if not reads(n, jid)]}) if isinstance(listed, list) else body
    return dict(raw, joins=trimmed)


def _focus_of(graph: Any, lineage: Any, target: str) -> Focus:
    """What is kept and what is hidden when the map is reduced to `target`: before and after come from the graph; only nodes the map draws are counted."""
    kept = frozenset([target, *graph.lineage_back(target), *graph.lineage_forward(target)])
    drawn = [n.id for n in lineage.nodes]
    hidden = [i for i in drawn if i not in kept]
    kinds = [graph.node(i).kind for i in hidden]
    below = [i for i in graph.lineage_forward(target) if i in drawn]
    needed = {p for i in below for p in graph.parents(i)}
    inputs = tuple(_name_of(graph, i) for i in hidden if i in needed)
    return Focus(target, _name_of(graph, target), kept, kinds.count("T1"), sum(1 for k in kinds if k in recipe_tiers.NAMED_KINDS), kinds.count("P"), inputs)


def focus_target(model: Any, key: str) -> Optional[str]:
    """The graph id the map can be focused on for a tree key: a plot itself (`P:x`), else the place of the key; None when the key stands for neither."""
    sel = model.selection(key) if key else None
    if sel is not None and sel.kind == "plot" and sel.ident:
        return f"P:{sel.ident}" if place_of_key(model, key) else None
    return place_of_key(model, key)


def focus_words(focus: Focus) -> List[str]:
    """The lines above a focused map (PROVISIONAL words)."""
    def count(n: int, one: str) -> str:
        return f"{n} {one}{'' if n == 1 else 's'}"

    kind = {"P": "plot", "T2": "T2", "T3": "T3"}.get(focus.target.partition(":")[0], "table")
    lines = [f"Focus on {kind} {focus.name}: the map shows only what is before or after it."]
    hidden = [count(focus.tables, "table")]
    if focus.places:
        hidden.append(count(focus.places, "named place"))
    if focus.plots:
        hidden.append(count(focus.plots, "plot"))
    lines.append(f"Hidden on the map: {', '.join(hidden)}." if focus.tables or focus.places or focus.plots else "Nothing is hidden.")
    if focus.hidden_inputs:
        lines.append(f"Hidden, but used by a later join: {', '.join(focus.hidden_inputs)}.")
    if focus.target == f"T1:{recipe_tiers.METADATA_SCHEMA}":
        lines.append("The metadata is not drawn on the map: what is shown is built from it.")
    return lines


def outside_words(focus: Focus, problems: Dict[str, Dict[str, int]]) -> str:
    """What the check found at places the focus hides, "" when nothing (so that a hidden mark is never silent)."""
    errors = sum(p["errors"] for place, p in problems.items() if place not in focus.kept)
    advices = sum(p["advices"] for place, p in problems.items() if place not in focus.kept)
    if not errors and not advices:
        return ""
    found = ([f"{errors} error{'' if errors == 1 else 's'}"] if errors else []) + ([f"{advices} piece{'' if advices == 1 else 's'} of information"] if advices else [])
    return f"Outside the focus the check found {' and '.join(found)} (see the Alerts panel)."


def map_view(raw: Any, focus: Optional[str] = None) -> MapView:
    """The map of a resolved recipe: the shared lineage and layout, or the words why it cannot be drawn. `focus`: the graph id the map is reduced to. Never raises for a recipe the checker can read."""
    if not isinstance(raw, dict):
        return MapView(None, EMPTY_WORDS)
    try:
        try:
            graph = build_graph(raw)
        except RecipeGraphError:
            raw = _without_loops(raw)
            graph = build_graph(raw)
        lineage = lineage_of(raw, declared_plan_book(graph))
        held = _focus_of(graph, lineage, focus) if focus and graph.has_node(focus) else None
        shown = view_data(lineage, only=held.kept if held else None) if lineage.nodes else None
    except RecipeGraphError as error:
        return MapView(None, f"The map cannot be drawn: {error}")
    except (KeyError, TypeError, ValueError) as error:
        return MapView(None, f"The map cannot be drawn: {error}")
    gone = bool(focus) and not graph.has_node(focus)
    present = frozenset(graph.nodes())
    if shown is None:
        return MapView(None, EMPTY_WORDS, gone=gone, present=present)
    return MapView(shown, focus=held, gone=gone, present=present)


def _graph_ids(model: Any) -> Dict[str, str]:
    """The tree key of every graph place the tree has a tier node for: {`T1:x`: key, ...}."""
    found: Dict[str, str] = {}
    for node in model.tree():
        if node.kind != "tier":
            continue
        sel = model.selection(node.key)
        place = model.graph_place(sel) if sel is not None else None
        if place:
            found[place] = node.key
    return found


def key_of_place(model: Any, place: str) -> Optional[str]:
    """The key of the tree node that stands for a place of the graph (`T1:x`, `T2:x`, `T3:p`), or None when the tree has none (a source file, a figure, an old id)."""
    return _graph_ids(model).get(place)


def place_of_key(model: Any, key: str) -> Optional[str]:
    """The place of the graph a tree key stands for, or None. A tier 1 or a named place is its own place; a table, a join, the fields of a table stand for its tier 1; a plot for the place
    its `from:` names (a plot has no steps, so no place of its own); the other nodes (the info card, a group, the defaults) stand for no place."""
    if not key:
        return None
    sel = model.selection(key)
    if sel is None:
        return None
    if sel.kind == "tier":
        return model.graph_place(sel)
    if sel.kind in ("table", "fields", "join") and sel.ident:
        return f"T1:{sel.ident}"
    if sel.kind == "plot" and sel.ident:
        raw = model.raw()
        try:
            return build_graph(raw).plot_from(sel.ident) if isinstance(raw, dict) else None
        except (RecipeGraphError, KeyError):
            return None
    return None


def problem_places(model: Any) -> Dict[str, Dict[str, int]]:
    """What the check found at each place of the graph: {`T1:x`: {"errors": 1, "advices": 0}, ...}; places with neither are not listed. The map marks "!" where there is an error and
    "i" where there are only advices (D-1405; an error wins when both: PROVISIONAL). The tree counts a table's problems at or below it, so the count of the table (its own, its fields, its
    tier 1) goes to `T1:x` once the problems of its named places are taken out, and each named place counts its own at `T2:<id>` or `T3:<id>`; a plot's problems go to the place its `from:`
    names (a plot has no place of its own). Nodes that stand for no place (the info card, a group, the defaults) are left out."""
    nodes = {n.key: n for n in model.tree()}
    raw = model.raw()
    index = recipe_tiers.named_place_index(raw) if isinstance(raw, dict) else {}
    found: Dict[str, Dict[str, int]] = {}

    def add(place: str, errors: int, advices: int) -> None:
        if errors > 0 or advices > 0:
            entry = found.setdefault(place, {"errors": 0, "advices": 0})
            entry["errors"] += errors
            entry["advices"] += advices

    for key, node in nodes.items():
        head, _, rest = key.partition(":")
        if head in ("table", "join"):
            own = [(pid, nodes.get(f"tier:named_t{tier[-1]}:{pid}:{tier}")) for pid, (tier, table, _p) in index.items() if table == rest]
            e_named = sum(n.problems for _pid, n in own if n)
            a_named = sum(n.infos for _pid, n in own if n)
            add(f"T1:{rest}", node.problems - e_named, node.infos - a_named)
        elif head == "tier" and rest.startswith("named_t"):
            holder, _, more = rest.partition(":")
            pid, _, tier = more.rpartition(":")
            add(f"T{tier[-1]}:{pid}", node.problems, node.infos)
        elif head == "plot":
            try:
                add(build_graph(raw).plot_from(rest), node.problems, node.infos)
            except (RecipeGraphError, KeyError):
                pass
    return found


def file_of_selection(model: Any, sel: Any) -> Optional[str]:
    """The recipe file (path from the recipe's folder) that holds the steps of a tier selection, else the main recipe file; None when nothing is selected."""
    if sel is None:
        return None
    session = model.session
    main = f"{session.recipe_id}.yaml"
    if sel.kind != "tier":
        return main
    target = tuple(sel.path) if sel.holder in ("named_t2", "named_t3") else tuple(sel.path) + (sel.tier,)
    folder = Path(session.recipe_folder)
    try:
        held = include_places(session.recipe_file)
    except Exception:  # noqa: BLE001 - a recipe the includes of which cannot be read: the main file is the honest answer
        return main
    for file, places in held.items():
        if any(tuple(p) == target for p in places):
            try:
                return Path(file).relative_to(folder).as_posix()
            except ValueError:
                return main
    return main


def _safe_json(data: Any) -> str:
    """JSON for a `<script type="application/json">` tag: the text cannot close the tag or open a comment or a script in it. Every `<` is written as the escape `\\u003c` (the JSON reads it back as `<`):
    a `why` of a recipe holding `<!--<script>` would otherwise change how the browser reads the rest of the fragment."""
    return json.dumps(data, separators=(",", ":")).replace("<", "\\u003c")


def _keep_keyboard(wanted: str, fallback: str) -> str:
    """Script of a button that the next drawing removes: when the pressed button is gone and the keyboard focus was lost with it, the focus goes to `wanted` (else `fallback`)."""
    return ("(function(b,w,f){var n=0,t=setInterval(function(){if(++n>1200){clearInterval(t);return;}if(b.isConnected)return;clearInterval(t);"
            "setTimeout(function(){var a=document.activeElement;if(a&&a!==document.body)return;var e=document.querySelector(w)||document.querySelector(f);if(e)e.focus();},300);},50);})"
            f"(this,{json.dumps(wanted)},{json.dumps(fallback)});")


def map_ui():
    """The foldable map of the left panel: the map and, under it, the menu of the selected node."""
    return ui.tags.details(ui.tags.summary("Map of the data", class_="spv-bp-h"), ui.output_ui("map_focus"), ui.output_ui("map_view_ui"), ui.output_ui("map_menu"), open="open", class_="spv-bp-map")


def map_server(input, output, session, *, model, rev, selected, pick: Callable[[str], None], text_wanted, place_act: Optional[Callable[[str], None]] = None, centre_tab_id: str = "centre_tab", text_tab_name: str = "Recipe text", text_opened: Optional[Callable[[], None]] = None) -> None:
    """Register the map and its menu inside the screen's server. `model`: reactive.Value of the ScreenModel; `rev`: the counter that goes up after each change; `selected`: the key chosen in
    the tree; `pick(key)`: what a click on a tree line does (the screen's own function, so the map and the tree make the same selection); `text_wanted`: reactive.Value the Recipe text tab
    reads to choose its file."""
    map_json: reactive.Value[str] = reactive.Value("")
    map_problem: reactive.Value[str] = reactive.Value(EMPTY_WORDS)
    focused: reactive.Value[Optional[str]] = reactive.Value(None)       # the graph id the map is reduced to (a view only: nothing of the recipe, not part of undo)
    focus_shown: reactive.Value[Optional[Focus]] = reactive.Value(None)
    focus_ended: reactive.Value[tuple] = reactive.Value(("", ""))     # (the place the focus ended on, the line that says so); the line goes when the place is back
    opened: Dict[str, Any] = {"model": None}

    def ns(name: str) -> str:
        return session.ns(name)

    def prefix() -> str:
        """The module's input prefix ("bp-"): what the script puts before the name of an input it sets (an empty id is refused by `ns`, so it is cut from a real one)."""
        return str(session.ns("x"))[:-1]

    def _click(ns_id: str, payload: Any) -> str:
        return f"Shiny.setInputValue({json.dumps(ns_id)}, {json.dumps(payload)}, {{priority: 'event'}});"

    @reactive.effect
    def _compute():
        """The data of the map, written only when it changed (R3), so that a click or a rerun of nothing never draws the map again."""
        rev.get()
        m = model.get()
        target = focused.get()
        with reactive.isolate():
            if m is not opened["model"]:       # another session: its own map, not reduced
                opened["model"] = m
                target = None
                focused.set(None)
                focus_ended.set(("", ""))
        view = map_view(m.raw() if m is not None else None, target)
        text = _safe_json(view.payload) if view.payload is not None else ""
        with reactive.isolate():
            if view.gone:
                focused.set(None)
                focus_ended.set((target, f"The focus ended: {target.partition(':')[2]} is not in the recipe any more (deleted or renamed). The whole map is shown."))
            elif focus_ended.get()[0] in view.present:      # an Undo brought it back
                focus_ended.set(("", ""))
            focus_shown.set(view.focus)
            if map_json.get() != text:
                map_json.set(text)
            if map_problem.get() != view.problem:
                map_problem.set(view.problem)

    @render.ui
    def map_focus():
        held = focus_shown.get()
        if held is None:
            ended = focus_ended.get()[1]
            return ui.div(ended, class_="spv-bp-note", role="status") if ended else ui.div()
        rev.get()
        key = selected.get()
        m = model.get()
        lines = focus_words(held)
        if m is not None:
            outside = outside_words(held, problem_places(m))
            if outside:
                lines.append(outside)
            chosen = focus_target(m, key)
            if chosen and chosen not in held.kept:
                lines.append("The part chosen in the list is hidden on the map.")
        return ui.div(*[ui.div(line) for line in lines],
                      ui.tags.button("Show all", type="button", class_="spv-bp-btn", **{"data-menu": "show-all"},
                                     onclick=_click(ns("map_focus_all"), 1) + _keep_keyboard("[data-menu='focus']", ".spv-bp-map > summary")),
                      class_="spv-bp-note spv-bp-focus", role="status")

    @reactive.effect
    @reactive.event(input.map_focus_on)
    def _focus_on():
        m = model.get()
        target = focus_target(m, str(input.map_focus_on())) if m is not None else None
        if target:
            focus_ended.set(("", ""))
            focused.set(target)

    @reactive.effect
    @reactive.event(input.map_focus_all)
    def _focus_all():
        focus_ended.set(("", ""))
        focused.set(None)

    @render.ui
    def map_view_ui():
        text = map_json.get()
        if not text:
            return ui.div(map_problem.get(), class_="spv-bp-note")
        script = ui.tags.script(ui.HTML(text), type="application/json")
        return ui.div(ui.div(script, class_="spv-lineage", id=ns("map_root"), **{"data-ns": prefix(), "data-single": "1"}), class_="spv-bp-mapwrap")

    @reactive.effect
    @reactive.event(input.lineage_chosen)
    def _clicked():
        """A click on a dot: the place becomes the selection of the tree (one place; the script sends an empty list at the start, which changes nothing)."""
        value = input.lineage_chosen()
        places = [v for v in (value if isinstance(value, (list, tuple)) else [value]) if isinstance(v, str) and v]
        m = model.get()
        if m is None or not places:
            return
        key = key_of_place(m, places[-1])
        with reactive.isolate():
            if key and key != selected.get():
                pick(key)

    @reactive.effect
    async def _mark():
        """Tell the script which dot the tree selection stands for (at the start of the map and at each change of the selection)."""
        input.lineage_ready()
        rev.get()
        key = selected.get()
        m = model.get()
        place = place_of_key(m, key) if m is not None else None
        await session.send_custom_message("lineage_select", {"ns": prefix(), "place": place})

    @reactive.effect
    async def _problems():
        """Tell the script where the check found problems (at the start of the map and after each change); the map is not drawn again for it."""
        input.lineage_ready()
        rev.get()
        m = model.get()
        await session.send_custom_message("lineage_problems", {"ns": prefix(), "places": problem_places(m) if m is not None else {}})

    @render.ui
    def map_menu():
        rev.get()
        m = model.get()
        key = selected.get()
        sel = m.selection(key) if (m is not None and key) else None
        if m is None or sel is None:
            return ui.div("Choose a node on the map or in the tree.", class_="spv-bp-note spv-bp-mapmenu")
        parts: List[Any] = [ui.div(f"Selected: {sel.label}", class_="spv-bp-h")]
        buttons: List[Any] = []
        if sel.kind == "tier":
            offers = m.branch_offers(sel)
            open_ones = [a for a, why in offers.items() if why is None]
            if open_ones:
                parts.append(ui.div("Branch from here:", class_="spv-bp-nodenote"))
                for action in open_ones:
                    buttons.append(ui.tags.button(BRANCH_LABELS.get(action, action), type="button", class_="spv-bp-btn", **{"data-branch": action},
                                                  onclick=_click(ns("branch_open"), action)))
            else:
                parts.append(ui.div("Branch from here: " + ("; ".join(f"{BRANCH_LABELS.get(a, a)}: {why}" for a, why in offers.items()) or "nothing starts here."), class_="spv-bp-nodenote"))
            buttons.append(ui.tags.button("Add a step here", type="button", class_="spv-bp-btn", **{"data-menu": "add"}, onclick=_click(ns("add_open"), 1)))
        if sel.kind == "tier" and m.is_named_place(sel):
            buttons.append(ui.tags.button("Rename this place", type="button", class_="spv-bp-btn", **{"data-menu": "rename"}, onclick=_click(ns("map_place"), "rename")))
            buttons.append(ui.tags.button("Delete this place", type="button", class_="spv-bp-btn", **{"data-menu": "delete"}, onclick=_click(ns("map_place"), "delete")))
        target = focus_target(m, key)
        if target and target != focused.get():
            buttons.append(ui.tags.button("Focus the map on this", type="button", class_="spv-bp-btn", **{"data-menu": "focus"}, onclick=_click(ns("map_focus_on"), key) + _keep_keyboard(".spv-bp-focus [data-menu='show-all']", ".spv-bp-map > summary")))
        buttons.append(ui.tags.button("Show in the recipe text", type="button", class_="spv-bp-btn", **{"data-menu": "text"}, onclick=_click(ns("map_text"), key)))
        parts.append(ui.div(*buttons, class_="spv-bp-row"))
        return ui.div(*parts, class_="spv-bp-mapmenu")

    @reactive.effect
    @reactive.event(input.map_place)
    def _place_op():
        """"Rename this place" and "Delete this place" of the menu: the form opens in the right panel (the screen's own function; the map holds no rule)."""
        if place_act is not None:
            place_act(str(input.map_place()))

    @reactive.effect
    @reactive.event(input.map_text)
    def _show_text():
        """Open the Recipe text tab at the file that holds the selected node."""
        m = model.get()
        sel = m.selection(str(input.map_text())) if m is not None else None
        name = file_of_selection(m, sel) if m is not None else None
        if name:
            text_wanted.set(name)
        ui.update_navset(centre_tab_id, selected=text_tab_name, session=session)
        if text_opened is not None:
            text_opened()
