"""The two lists of BLUEPRINT, without Shiny: "used in ..." (where a column or a place of the open recipe is used) and "these texts still say ..." (the texts and guide sentences that may be old after
a change). Items 536, 537 and 553. They inform only: nothing is refused and no file of the recipe or of the guide is written.

The reading is `utils.recipe_uses` and `utils.old_words`; this module turns a selection of the screen into a question for them and their answers into lines with the place to open. What the user
said of a text ("this is right") and that she checked the guide are kept in a file of the session, outside the recipe.

# @deps
# provides: class:Line, class:OldText, class:OldTexts, function:place_lines, function:column_choices, function:column_uses_view, function:made_lines, function:counted, function:place_count, function:column_count, function:old_texts, function:guide_groups, function:this_is_right, function:guide_checked
# consumes: libs/utils/src/utils/recipe_uses.py, libs/utils/src/utils/old_words.py, libs/utils/src/utils/recipe_guide.py, libs/utils/src/utils/place_names.py, libs/utils/src/utils/recipe_tiers.py, libs/utils/src/utils/durable_io.py, app/blueprint/screen_model.py (ScreenModel), app/blueprint/words.py, app/shared/catalogues.py
# consumed_by: app/blueprint/used_panel.py, app/tests/test_blueprint_used_lists.py
# doc: .claude/design/spaces/BLUEPRINT.md
# @end_deps
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, List, Optional, Tuple

from app.blueprint import words
from app.shared.catalogues import action_schemas
from utils import recipe_tiers
from utils.old_words import Finding, old_words, readable, recipe_mark
from utils.place_names import place_name
from utils.recipe_edit import EditRefused
from utils.recipe_guide import find_guide, read_guide
from utils.recipe_uses import RecipeUses, Use, whole_table_actions

STATE_FILE = "old_words.json"           # in the folder of the session, beside the recipe and the journal
_PLACES_WITH_STEPS = ("table", "fields", "join", "tier")
GROUPED_FROM = 6                        # PROVISIONAL: this many guide sentences for one word, and more, are shown as one closed line with their number


@dataclass(frozen=True)
class Line:
    """One line of a list: what it says and the key of the tree it opens ("" when it opens nothing)."""
    text: str
    key: str = ""


@dataclass(frozen=True)
class OldText:
    where: str
    sentence: str
    word: str
    key: str            # of the finding: what "this is right" belongs to
    opens: str          # the key of the tree, "" when the text has no form (the guide)
    in_guide: bool = False
    line: int = 0       # the line of the guide file (from 1), for the tab Guide


@dataclass(frozen=True)
class OldTexts:
    texts: Tuple[OldText, ...] = ()
    guide_changed: bool = False
    problem: str = ""
    compared: str = ""      # said when not every change was compared


def _uses(model) -> RecipeUses:
    return model._kept("uses", lambda: RecipeUses(model.raw() or {}, whole_table_actions(action_schemas())))


def _node_of(model, sel) -> str:
    """The node of the recipe graph a selection of the screen stands for ("" when it stands for none)."""
    if sel is None or sel.kind not in _PLACES_WITH_STEPS:
        return ""
    if sel.kind == "tier" and sel.holder in ("named_t2", "named_t3"):
        graph = _uses(model).graph
        for node_id in (graph.nodes() if graph else []):
            node = graph.node(node_id)
            if node.kind in ("T2", "T3", "PS") and node.name == sel.ident:
                return node_id
        return ""
    return f"T1:{sel.ident}"


def _tree_key(model, node_id: str) -> str:
    """The line of the tree that shows the place `node_id`."""
    kind, _, name = node_id.partition(":")
    if node_id == "info" or kind == "group":
        key = node_id
    elif kind == "DS":
        key = f"table:{name}"
    elif kind == "T1":
        key = f"tier:{'schema' if name in recipe_tiers.schema_bodies(model.raw() or {}) else 'join'}:{name}:tier1"
    elif kind == "T2":
        key = f"tier:named_t2:{name}:tier2"
    elif kind in ("T3", "PS"):
        key = f"tier:named_t3:{name}:tier3"
    elif kind == "P":
        key = f"plot:{name}"
    else:
        key = ""
    return key if key and model.selection(key) is not None else ""


def _title(model, node_id: str) -> str:
    raw = model.raw() or {}
    kind, _, name = node_id.partition(":")
    if node_id == "info":
        return "Info card"
    if kind == "group":
        group = (raw.get("analysis_groups") or {}).get(name) or {}
        return f"Group {group.get('ui_label') or name}"
    if kind == "P":
        plot = recipe_tiers.plot_entries(raw).get(name) or {}
        return f"Figure {plot.get('ui_label') or name}"
    if kind == "DS":
        return f"Table {name}"
    return place_name(raw, node_id, _uses(model).graph)


def place_lines(model, sel) -> Tuple[Tuple[Line, ...], Tuple[Line, ...], str]:
    """(the places that read the place directly, the figures built from it, what the app cannot follow) of the selected place."""
    uses = _uses(model)
    if uses.problem:
        return (), (), uses.problem
    node_id = _node_of(model, sel)
    if not node_id:
        return (), (), ""
    readers = tuple(Line(_title(model, r.node), _tree_key(model, r.node)) for r in uses.place(node_id) if r.kind != "figure")
    figures = tuple(Line(_title(model, f"P:{p}"), _tree_key(model, f"P:{p}")) for p in uses.figures(node_id))
    return readers, figures, ""


def _column_node(model, sel) -> str:
    return f"DS:{sel.ident}" if sel.kind in ("table", "fields") else _node_of(model, sel)


def column_choices(model, sel) -> Tuple[str, ...]:
    """The columns the selected place holds: those the recipe names, and for a tier also those of its preview."""
    node_id = _column_node(model, sel) if sel is not None and sel.kind in _PLACES_WITH_STEPS else ""
    if not node_id:
        return ()
    names = list(_uses(model).columns_at(node_id))
    if sel.kind == "tier":
        names += [n for n in model.columns_here(sel) if n not in names]
    return tuple(names)


def counted(uses: int, places: int, at_least: bool = False) -> str:
    """"7 uses in 4 places": the form of a column's count (one place may use it several times)."""
    text = words.COUNT.format(uses=uses, u="use" if uses == 1 else "uses", places=places, p="place" if places == 1 else "places")
    return words.AT_LEAST.format(count=text) if at_least else text


def place_count(n: int) -> str:
    """The head of a table or step: each place that reads it, or figure built from it, counts once, so one number says it."""
    return words.PLACE_USED_IN.format(n=n, places="place" if n == 1 else "places") if n else words.PLACE_NOT_READ


def column_count(model, sel, name: str) -> Tuple[int, int, bool]:
    """(how often the column is used, in how many places, whether the app could follow all of it)."""
    found = _uses(model).column(_column_node(model, sel), name)
    return len(found.uses), len({u.node for u in found.uses}), not found.cannot_follow


def _step_of(model, use: Use) -> str:
    where = _title(model, use.node)
    return f"{where}, step {use.step} ({use.action})" if use.step is not None else where


def _use_text(model, use: Use, asked: str) -> str:
    where = _step_of(model, use)
    said = [words.HOW_A_COLUMN_IS_USED[use.how]]
    if use.name != asked:
        said.append(f"called {use.name} there")
    if use.makes:
        said.append(f"to make {', '.join(use.makes)}")
    said = [s for s in said if s]
    return f"{where}: {', '.join(said)}" if said else where


def made_lines(model, sel, name: str) -> Tuple[Line, ...]:
    """"Made in ..." for each step that makes the column: said beside the list and not counted as a use."""
    found = _uses(model).column(_column_node(model, sel), name)
    return tuple(Line(words.MADE_IN.format(where=_step_of(model, u)), _tree_key(model, u.node)) for u in found.made)


def column_uses_view(model, sel, name: str) -> Tuple[str, Tuple[Line, ...], Tuple[str, ...]]:
    """(the head line "N uses in M places", one line per use, what the app could not follow) of one column of the selected place."""
    found = _uses(model).column(_column_node(model, sel), name)
    head = counted(len(found.uses), len({u.node for u in found.uses}), bool(found.cannot_follow))
    return head, tuple(Line(_use_text(model, u, name), _tree_key(model, u.node)) for u in found.uses), found.cannot_follow


# -- these texts still say ... -----------------------------------------------------------------------------------------------------------------------------

def _state_file(model) -> Path:
    return model.session.folder / STATE_FILE


def _state(model) -> dict:
    """What the user said so far. A file that cannot be read counts as nothing said: the texts are listed again, never hidden."""
    try:
        held = json.loads(_state_file(model).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        held = {}
    held = held if isinstance(held, dict) else {}
    right = held.get("right")
    mark = held.get("guide_checked")
    return {"right": [k for k in right if isinstance(k, str)] if isinstance(right, list) else [], "guide_checked": mark if isinstance(mark, str) else ""}


def _keep(model, state: dict) -> None:
    target = _state_file(model)
    made = target.with_name(f".{target.name}.tmp-{os.getpid()}")
    made.write_text(json.dumps(state), encoding="utf-8")
    os.replace(made, target)


def _guide(model) -> str:
    held = read_guide(find_guide(model.session.recipe_file))
    return held.text if held is not None and not held.problem else ""


def _found(model) -> Tuple[Tuple[Finding, ...], str, str, str, str]:
    """(every finding, the mark of the recipe now, the mark of the first one, the guide, what was not compared): kept until a file of the recipe changes."""
    def make():
        history = model.session.earlier()
        if not history.changes:
            return (), "", "", "", ""        # nothing was changed: nothing can be old
        current = model.raw()
        guide = _guide(model)
        read = model.__dict__.setdefault("_old_words_read", {})           # what old_words read of each earlier state, which never changes
        partly = words.OLD_COMPARED.format(n=history.compared, total=history.changes) if history.compared < history.changes else ""
        first = history.original or (history.states[0] if history.states else None)
        return old_words(history.states, current, guide, read), recipe_mark(current), recipe_mark(first) if first else "", guide, partly
    return model._kept("old_texts", make)


def _where(model, finding: Finding) -> str:
    if finding.node == "guide":
        where = f"Guide, {finding.field}" if finding.field else "Guide"
        return words.GUIDE_LINE.format(where=where, line=finding.line)
    return readable(f"{_title(model, finding.node)}, {finding.field}")


def guide_groups(texts: Tuple[OldText, ...]) -> Tuple[Tuple[OldText, ...], Tuple[Tuple[str, Tuple[OldText, ...]], ...]]:
    """(the texts shown one by one, the groups shown closed): the guide sentences of a word that has `GROUPED_FROM` of them or more (a column whose name is an ordinary word) go in one closed
    line with their number. Nothing is left out: opening the line shows every sentence."""
    said: dict = {}
    for text in texts:
        if text.in_guide:
            said.setdefault(text.word, []).append(text)
    grouped = {word: tuple(found) for word, found in said.items() if len(found) >= GROUPED_FROM}
    return tuple(t for t in texts if not (t.in_guide and t.word in grouped)), tuple(grouped.items())


def old_texts(model) -> OldTexts:
    """The texts that may be old and are not yet said to be right, and whether the recipe changed since the guide was checked. A recipe that does not read now cannot be compared."""
    if not isinstance(model.raw(), dict) or model.read_problems():
        return OldTexts(problem=words.OLD_UNREADABLE.format(why=words.RECIPE_DOES_NOT_READ))
    try:
        findings, mark, first, guide, partly = _found(model)
    except (EditRefused, OSError) as error:
        return OldTexts(problem=words.OLD_UNREADABLE.format(why=getattr(error, "reason", type(error).__name__)))
    state = _state(model)
    texts = tuple(OldText(_where(model, f), f.sentence, f.word, f.key, "" if f.node == "guide" else _tree_key(model, f.node), f.node == "guide", f.line)
                  for f in findings if f.key not in state["right"])
    checked = state["guide_checked"] or first
    return OldTexts(texts, bool(guide and checked and checked != mark), compared=partly)


def this_is_right(model, key: str) -> None:
    state = _state(model)
    if key not in state["right"]:
        state["right"].append(key)
        _keep(model, state)


def checked_drawn(model) -> Tuple[str, str]:
    """What "I checked it" is about: the recipe and the guide as they are now."""
    return recipe_mark(model.raw() or {}), _guide(model)


def guide_checked(model, drawn: Optional[Tuple[str, str]] = None) -> bool:
    """`drawn`: `checked_drawn` when the button was shown; a recipe or guide changed since (another window) is not marked as checked, and False is returned."""
    if drawn is not None:
        model.session.reread()
        if checked_drawn(model) != drawn:
            return False
    state = _state(model)
    state["guide_checked"] = recipe_mark(model.raw() or {})
    _keep(model, state)
    return True
