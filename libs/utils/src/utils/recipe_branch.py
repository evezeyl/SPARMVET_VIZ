"""Branch actions of the recipe editor, as edits (slice BP-S12a, D-1145, D-1149; design of BLUEPRINT round 2, section 3).

A branch is a lineage bifurcation at the END of a tier: upstream stays shared, downstream diverges (ADR-082 Q3). The format holds three
shapes, and these functions write them:
- `new_join`: a new join that reads the tier 1 of a table (that table is its base, the first ingredient; the other tables are chosen);
- `new_plot`: a new plot that reads the end of a table or a join (a plot reads the table after its tier 2; with no tier 2 step, after its tier 1);
- `copy_plot`: a copy of a plot, under another id, reading the same table (another tier 3, mapping or layers is then an ordinary edit).
Each new element is written as its own fragment file, the way the shipped recipes do (`<recipe id>/assembly/<join id>_assembly.yaml` for the
tier 1 of a join, `<recipe id>/plots/<plot id>.yaml` for a plot entry), and is ONE change (`utils.recipe_edit.Compound`: one journal line, one
undo). `copy_steps` is NOT a branch: it is the ordinary edit "Copy steps to ...", the way a split inside a tier is written (D-1149, Q7 option a),
and it says so in a note: the copied steps are repeated work, a change of one is not made to the other.

A place is the id of a node of the recipe graph (`utils.recipe_graph`): `T1:<table>`, `T2:<table>`, `T3:<plot>`. Only the end of a tier is
a place to branch from: there is no function that branches at a step inside a tier. A tier 2 with no step is the same table as its tier 1
(identity), so it is read as the end of the tier 1 (`end_of`). `offers_at` says which actions a place offers and, for each one it does not,
why, in one plain sentence; the rules it applies are the format's (the checker's J04 for the ingredients of a join, the reading of a plot's
table), none of its own. The recipe check judges the new element afterwards, as it judges any edit: nothing here blocks what the check only
reports (D-0009). What is refused here is what cannot be written at all: an id already in use, an id that is no file name, a table that is not
there, a group that does not exist and has no label to be made with.

Pure: no Shiny, no disk (the text of a source file is handed in), no registry.

PROVISIONAL (the builder's, MINE in the design): the words of every sentence, the file names (`<id>_assembly.yaml`), the label "(copy)" of a copied
plot, that a group named for a new plot is made when it does not exist and a label is given, that an id must be letters, digits, underscore and hyphen
because it becomes a file name, that a place with an empty tier 2 stands for its tier 1.
PROVISIONAL, a user-experience choice (not in the design): a new plot is refused at the tier 1 end of a table that has tier-2 steps ("branch from the
tier 2 end"); the alternative is to offer it there and read the table after its tier 2 anyway. PROVISIONAL too: a new join starts with an empty
tier 1 and a note; the join designer writes its steps.
Open for the check slice: the length of a new id against the path budget of D-1117 (only HOME's `app/modules/name_budget.py` computes it, and the libraries
do not import it, D-1136).

# @deps
# provides: function:offers_at, function:end_of, function:join_candidates, function:new_join, function:new_plot, function:copy_plot, function:copy_steps, function:plot_path, function:branch_edit, constant:BRANCH_ACTIONS
# consumes: libs/utils/src/utils/recipe_edit.py (AddFile, AddKey, InsertItem, SetValue, Compound, EditRefused, set_value, same_recipe, read_text), libs/utils/src/utils/recipe_factory.py (Include, minimal_join, minimal_plot, recipe_text), libs/utils/src/utils/recipe_graph.py (build_graph, RecipeGraphError), libs/utils/src/utils/recipe_tiers.py
# consumed_by: libs/blueprint_arch/src/blueprint_arch/draft_session.py, libs/utils/tests/test_recipe_branch.py, libs/blueprint_arch/tests/test_draft_branch.py
# doc: .claude/design/studies/blueprint_2026-12/round2/design.md (section 3, slice S12a), .claude/design/spaces/BLUEPRINT.md
# @end_deps
"""
from __future__ import annotations

import copy
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from utils import recipe_tiers
from utils.recipe_check import RECIPE_ID_FORM
from utils.recipe_edit import (AddFile, AddKey, Compound, EditRefused, InsertItem, RecipePath, SetValue, read_text, same_recipe,
                               set_value)
from utils.recipe_factory import Include, minimal_join, minimal_plot, recipe_text
from utils.recipe_graph import RecipeGraph, RecipeGraphError, build_graph

NEW_JOIN = "new_join"
NEW_PLOT = "new_plot"
COPY_PLOT = "copy_plot"
BRANCH_ACTIONS = (NEW_JOIN, NEW_PLOT, COPY_PLOT)

_TIERS = {"T1": "tier1", "T2": "tier2", "T3": "tier3"}


# -- reading the recipe

def _graph(raw: Any) -> RecipeGraph:
    if not isinstance(raw, dict):
        raise EditRefused("the recipe does not read, so nothing can branch from it")
    try:
        return build_graph(raw)
    except RecipeGraphError as error:
        first = error.problems[0]
        raise EditRefused(f"the recipe cannot be drawn as a graph yet, so nothing can branch from it: {first.path}: {first.message}")


def _node(graph: RecipeGraph, place: str):
    if not isinstance(place, str) or not graph.has_node(place):
        raise EditRefused(f"'{place}' is not a place of this recipe")
    return graph.node(place)


def end_of(raw: Any, place: str) -> str:
    """The place where the table or plot of `place` ends: a tier 2 with no step is the table of its tier 1 (an empty tier equals the one before,
    ADR-014), so its place is that tier 1; every other place is its own end. EditRefused for an id that is not a node."""
    graph = _graph(raw)
    node = _node(graph, place)
    if node.kind == "T2" and not node.steps:
        return f"T1:{node.name}"
    return place


def _schemas(raw: dict) -> List[str]:
    found: List[str] = []
    for section in recipe_tiers.SCHEMA_SECTIONS:
        body = raw.get(section)
        if isinstance(body, dict):
            found.extend(str(k) for k in body)
    if isinstance(raw.get(recipe_tiers.METADATA_SCHEMA), dict):
        found.append(recipe_tiers.METADATA_SCHEMA)
    return found


def _joins(raw: dict) -> List[str]:
    body = raw.get("joins")
    return [str(k) for k in body] if isinstance(body, dict) else []


def _plots(raw: dict) -> Dict[str, Tuple[str, Any]]:
    """plot id -> (group id, its resolved entry)."""
    found: Dict[str, Tuple[str, Any]] = {}
    groups = raw.get("analysis_groups")
    for gid, group in (groups.items() if isinstance(groups, dict) else []):
        plots = group.get("plots") if isinstance(group, dict) else None
        for pid, entry in (plots.items() if isinstance(plots, dict) else []):
            found[str(pid)] = (str(gid), entry)
    return found


def join_candidates(raw: Any, place: str) -> List[str]:
    """The tables that can be the other ingredients of a join branched from `place` (a join reads tables only, J04): every schema of the recipe
    (data, additional, the metadata) except the base itself, in the order the recipe writes them."""
    graph = _graph(raw)
    node = _node(graph, end_of(raw, place))
    return [s for s in _schemas(raw) if s != node.name]


# -- what a place offers

def offers_at(raw: Any, place: str) -> Dict[str, Optional[str]]:
    """For each branch action, None when `place` offers it, else the reason in one plain sentence. EditRefused when the recipe cannot be drawn as a
    graph or `place` is not a node of it. Only the end of a tier offers anything: the place of a step inside a tier does not exist here."""
    graph = _graph(raw)
    node = _node(graph, place)
    if node.kind == "DS":
        why = "The file as read is not the end of a tier: branch from the table after its tier 1."
        return {a: why for a in BRANCH_ACTIONS}
    if graph.is_metadata_node(node.id):
        why = "The metadata table is not a place to branch from: join it onto a data table, the data table first."
        return {a: why for a in BRANCH_ACTIONS}
    end = graph.node(end_of(raw, place))
    offers: Dict[str, Optional[str]] = {}
    # a new join reads the tier 1 of a table
    if end.kind == "T3":
        offers[NEW_JOIN] = "Nothing reads a plot, so a join cannot branch from it."
    elif end.kind == "T2":
        offers[NEW_JOIN] = "A join reads the tier 1 of its tables, not their tier 2: branch from the tier 1 end of this table."
    elif end.collection_kind != "schema":
        offers[NEW_JOIN] = "A join joins tables, not another join (check J04): branch from a table."
    else:
        offers[NEW_JOIN] = None
    # a new plot reads what a table or a join ends with
    if end.kind == "T3":
        offers[NEW_PLOT] = "A plot is not read by another plot: to start from this one, copy it."
    elif end.kind == "T1" and graph.node(f"T2:{end.name}").steps:
        # PROVISIONAL (a user-experience choice, not in the design): refused here, offered at the tier 2 end
        n = len(graph.node(f"T2:{end.name}").steps)
        offers[NEW_PLOT] = (f"A plot reads the table after its tier 2 ({n} step{'s' if n != 1 else ''}): "
                            "branch from the tier 2 end of this table.")
    else:
        offers[NEW_PLOT] = None
    offers[COPY_PLOT] = None if end.kind == "T3" else "Only a plot can be copied: choose a plot."
    return offers


def _require(raw: Any, place: str, action: str) -> Tuple[RecipeGraph, Any]:
    offers = offers_at(raw, place)
    if offers[action] is not None:
        raise EditRefused(offers[action])
    graph = _graph(raw)
    return graph, graph.node(end_of(raw, place))


# -- ids and the sections that hold the new element

def _recipe_id(raw: dict) -> str:
    rid = raw.get("id")
    if not isinstance(rid, str) or not rid:
        raise EditRefused("the recipe has no id, so the folder of its new files is not known")
    return rid


def _id_problem(new_id: Any, taken: Iterable[str], what: str) -> Optional[str]:
    if not isinstance(new_id, str) or not new_id.strip():
        return f"Give the new {what} an id."
    if not RECIPE_ID_FORM.match(new_id):
        return (f"The id '{new_id}' cannot be used: it is also the name of the file of the new {what}, so it starts with a letter or a digit and has "
                "letters, digits, underscore and hyphen only.")
    if new_id in set(taken):
        return f"The id '{new_id}' is already used in this recipe: choose another."
    return None


def _at(value: Any, path: RecipePath) -> Any:
    for part in path:
        if isinstance(value, dict) and part in value:
            value = value[part]
        else:
            return None
    return value


def _add_to(raw: dict, path: RecipePath, key: str, value: Any, words: str):
    """The edit that adds `key: value` to the mapping at `path`; when that mapping is not written yet (or is written with no value) the edit writes it."""
    holder = _at(raw, path)
    if isinstance(holder, dict):
        return AddKey(path, key, value)
    parent = _at(raw, path[:-1])
    if isinstance(parent, dict):
        if path[-1] not in parent:
            return AddKey(path[:-1], path[-1], {key: value})
        if parent[path[-1]] is None:
            return SetValue(path, {key: value})
    raise EditRefused(f"{words} is not a mapping, so a new element cannot be added to it")


def _fragment(rid: str, folder: str, name: str) -> Tuple[str, Include]:
    rel = f"{rid}/{folder}/{name}.yaml"
    return rel, Include(rel)


# -- the actions

def new_join(raw: Any, place: str, new_id: str, others: Sequence[str] = (), *, label: Optional[str] = None, description: Optional[str] = None) -> Compound:
    """A new join that reads the tier 1 of the table at `place` (its base, the first ingredient) and of `others` (tables, in the order given), with
    its own empty tier 1 in `<recipe id>/assembly/<new_id>_assembly.yaml`. One change. The steps that join the tables are written afterwards: the
    note of the change says so, because the recipe check does not (PROVISIONAL: a join with an empty tier 1 and a note; the join designer writes
    the steps)."""
    graph, end = _require(raw, place, NEW_JOIN)
    taken = _schemas(raw) + _joins(raw)
    problem = _id_problem(new_id, taken, "join")
    if problem:
        raise EditRefused(problem)
    candidates = join_candidates(raw, place)
    chosen = list(others)
    for other in chosen:
        if other == end.name or chosen.count(other) > 1:
            raise EditRefused(f"The table '{other}' is listed twice; list each table once (check J04).")
        if other not in candidates:
            raise EditRefused(f"'{other}' is not a table of this recipe. A join joins tables; the tables are: {', '.join(candidates) or 'none'}.")
    rid = _recipe_id(raw)
    rel, include = _fragment(rid, "assembly", f"{new_id}_assembly")
    made = minimal_join([end.name, *chosen], [], label=label)
    entry: Dict[str, Any] = {"ui_label": made["ui_label"]}
    if description:
        entry["description"] = description
    entry["ingredients"] = made["ingredients"]
    entry["tier1"] = include
    names = " + ".join([end.name, *chosen])
    what = f"branch from the tier 1 of table {end.name}: new join {new_id} ({names})"
    return Compound((AddFile(rel, recipe_text({"steps": []})), _add_to(raw, ("joins",), new_id, entry, "joins")), what,
                    (f"The join {new_id} has no step yet: write the steps that join {names}.",))


def _group_edit(raw: dict, group: str, group_label: Optional[str], new_id: str, include: Include):
    groups = raw.get("analysis_groups")
    existing = groups.get(group) if isinstance(groups, dict) else None
    if isinstance(existing, dict):
        return _add_to(raw, ("analysis_groups", group, "plots"), new_id, include, f"plots of the group '{group}'"), ""
    if existing is not None:
        raise EditRefused(f"the group '{group}' is not a mapping, so a plot cannot be added to it")
    if not group_label or not str(group_label).strip():
        known = ", ".join(str(g) for g in groups) if isinstance(groups, dict) and groups else "none yet"
        raise EditRefused(f"The group '{group}' does not exist (the groups are: {known}). Choose a group, or give a label to make this one.")
    entry = {"ui_label": str(group_label).strip(), "plots": {new_id: include}}
    return _add_to(raw, ("analysis_groups",), group, entry, "analysis_groups"), f"the new group {group}, "


def new_plot(raw: Any, place: str, new_id: str, group: str, *, label: Optional[str] = None, mapping: Optional[Mapping[str, str]] = None,
             layers: Optional[Iterable[dict]] = None, group_label: Optional[str] = None) -> Compound:
    """A new plot that reads the table or join at `place` (the end of its tier 1 or of its tier 2), in `group` (made when it does not exist and
    `group_label` is given), as its own file `<recipe id>/plots/<new_id>.yaml`. One change. Without `layers` it is a bar chart (`geom_bar`)
    and without `mapping` it has no aesthetic yet: the note of the change says that the user still writes it (the recipe check does not)."""
    graph, end = _require(raw, place, NEW_PLOT)
    problem = _id_problem(new_id, _plots(raw), "plot")
    if problem:
        raise EditRefused(problem)
    rid = _recipe_id(raw)
    rel, include = _fragment(rid, "plots", new_id)
    entry = minimal_plot(end.name, dict(mapping or {}), layers, label=label)
    edit, made = _group_edit(raw, group, group_label, new_id, include)
    what = f"branch from the end of {end.name}: new plot {new_id} in {made}group {group}"
    notes: Tuple[str, ...] = ()
    if not mapping:
        notes = (f"The plot {new_id} has no mapping yet: write which column is x, which is y and which is the fill or colour, or the plot shows nothing useful.",)
    return Compound((AddFile(rel, recipe_text(entry)), edit), what, notes)


def copy_plot(raw: Any, place: str, new_id: str, *, group: Optional[str] = None, group_label: Optional[str] = None, label: Optional[str] = None,
              source_text: Optional[str] = None) -> Compound:
    """A copy of the plot at `place` under `new_id`, reading the same table, in its own file `<recipe id>/plots/<new_id>.yaml`, in `group` (the
    group of the original by default; made when it does not exist and `group_label` is given). The label is `label`, else the original's with
    " (copy)". One change.

    `source_text` is the text of the file the original is written in, when the plot entry is the whole of an included file: the copy then keeps its
    comments and layout and only the label line changes. Without it, or when it does not read as the plot, the copy is written from the plot as the
    recipe reads it and a note says that comments of the original are not copied."""
    graph, end = _require(raw, place, COPY_PLOT)
    plots = _plots(raw)
    if end.name not in plots:
        raise EditRefused(f"the recipe has no plot '{end.name}'")
    problem = _id_problem(new_id, plots, "plot")
    if problem:
        raise EditRefused(problem)
    original_group, entry = plots[end.name]
    if not isinstance(entry, dict):
        raise EditRefused(f"the plot '{end.name}' is not a mapping, so it cannot be copied")
    new_label = label if label is not None else f"{entry.get('ui_label') or end.name} (copy)"
    rid = _recipe_id(raw)
    rel, include = _fragment(rid, "plots", new_id)
    notes: Tuple[str, ...] = ()
    text: Optional[str] = None
    if source_text is not None:
        try:
            same = same_recipe(read_text(source_text), entry)
        except EditRefused:
            same = False
        if same:
            text = set_value(source_text, ("ui_label",), new_label).text if "ui_label" in entry else None
    if text is None:
        text = recipe_text({**copy.deepcopy(entry), "ui_label": new_label})
        notes = ("The copy is made from the plot as the recipe reads it: comments written in the file of the original are not copied.",)
    edit, made = _group_edit(raw, group or original_group, group_label, new_id, include)
    what = f"copy plot {end.name} as {new_id} in {made}group {group or original_group}"
    return Compound((AddFile(rel, text), edit), what, notes)


def plot_path(raw: Any, plot_id: str) -> RecipePath:
    """The path of the plot entry `plot_id` in the recipe (`analysis_groups`, its group, `plots`, the id); EditRefused when there is no such plot."""
    found = _plots(raw).get(plot_id) if isinstance(raw, dict) else None
    if found is None:
        raise EditRefused(f"the recipe has no plot '{plot_id}'")
    return ("analysis_groups", found[0], "plots", plot_id)


def _element_path(raw: dict, kind: str, name: str) -> RecipePath:
    if kind == "T3":
        return plot_path(raw, name)
    for section in recipe_tiers.SCHEMA_SECTIONS:
        body = raw.get(section)
        if isinstance(body, dict) and name in body:
            return (section, name)
    if name == recipe_tiers.METADATA_SCHEMA and isinstance(raw.get(name), dict):
        return (name,)
    if name in _joins(raw):
        return ("joins", name)
    raise EditRefused(f"the recipe has no table '{name}'")


def _steps_place(raw: dict, graph: RecipeGraph, place: str) -> Tuple[RecipePath, str, Optional[list]]:
    """(the path of the element, the key of the tier, the steps written there or None when the tier is not written)."""
    node = _node(graph, place)
    if node.kind not in _TIERS:
        raise EditRefused("The file as read has no steps: choose the end of a tier.")
    path = _element_path(raw, node.kind, node.name)
    tier = _TIERS[node.kind]
    body = _at(raw, path)
    held = body.get(tier) if isinstance(body, dict) else None
    if held is None:
        return path, tier, None
    if not isinstance(held, dict):
        raise EditRefused(f"{tier} of '{node.name}' is not a mapping with steps, so steps cannot be copied to or from it")
    steps = held.get("steps")
    if steps is None:
        return path, tier, None
    if not isinstance(steps, list):
        raise EditRefused(f"the steps of {tier} of '{node.name}' are not a list")
    return path, tier, steps


def _words(place: str) -> str:
    kind, _, name = place.partition(":")
    return {"T1": f"tier 1 of {name}", "T2": f"tier 2 of {name}", "T3": f"tier 3 of the plot {name}"}.get(kind, place)


def copy_steps(raw: Any, source: str, target: str, *, steps: Optional[Sequence[int]] = None, at: Optional[int] = None) -> Compound:
    """The ordinary edit "Copy steps to ...": the steps of the tier at `source` (all, or those at the positions `steps`, 0-based, in the order
    given) are copied into the tier at `target`, at position `at` (0-based; the end by default). One change. Not a branch: a split inside
    a tier is written as copied steps (D-1149), and the note says that the copies are repeated work. A tier the target does not write yet is
    written. The check judges the result (a join step copied to a tier 2 is refused by the check as it would be if typed)."""
    graph = _graph(raw)
    src_path, src_tier, src_steps = _steps_place(raw, graph, source)
    if not src_steps:
        raise EditRefused(f"The {_words(source)} has no step to copy.")
    if steps is None:
        picked = list(range(len(src_steps)))
    else:
        picked = list(steps)
        for i in picked:
            if isinstance(i, bool) or not isinstance(i, int) or not 0 <= i < len(src_steps):
                raise EditRefused(f"The {_words(source)} has {len(src_steps)} step(s): there is no step at position {i + 1 if isinstance(i, int) else i}.")
        if not picked:
            raise EditRefused("Choose at least one step to copy.")
    copies = [copy.deepcopy(src_steps[i]) for i in picked]
    dst_path, dst_tier, dst_steps = _steps_place(raw, graph, target)
    if dst_steps is None:
        body = _at(raw, dst_path)
        held = body.get(dst_tier) if isinstance(body, dict) else None
        if isinstance(held, dict):
            edits: List[Any] = [AddKey(dst_path + (dst_tier,), "steps", copies)]
        else:
            edits = [AddKey(dst_path, dst_tier, {"steps": copies})]
        position = 0
    else:
        position = len(dst_steps) if at is None else at
        if isinstance(position, bool) or not isinstance(position, int) or not 0 <= position <= len(dst_steps):
            raise EditRefused(f"The {_words(target)} has {len(dst_steps)} step(s): the position to copy to is between 1 and {len(dst_steps) + 1}.")
        edits = [InsertItem(dst_path + (dst_tier, "steps"), position + k, step) for k, step in enumerate(copies)]
    n = len(copies)
    what = f"copy {n} step{'s' if n != 1 else ''} from the {_words(source)} to the {_words(target)}"
    note = (f"The {n} step{'s' if n != 1 else ''} copied now exist{'s' if n == 1 else ''} twice, once in the {_words(source)} and once in the "
            f"{_words(target)}: this is repeated work, and a change to one is not made to the other.")
    return Compound(tuple(edits), what, (note,))


def branch_edit(raw: Any, action: str, place: str, **params: Any) -> Compound:
    """The edit of one branch action at `place` (`BRANCH_ACTIONS`); `params` are those of the function of the action. EditRefused for an unknown
    action or one the place does not offer."""
    if action == NEW_JOIN:
        return new_join(raw, place, **params)
    if action == NEW_PLOT:
        return new_plot(raw, place, **params)
    if action == COPY_PLOT:
        return copy_plot(raw, place, **params)
    raise EditRefused(f"'{action}' is not a branch action; the actions are: {', '.join(BRANCH_ACTIONS)}")
