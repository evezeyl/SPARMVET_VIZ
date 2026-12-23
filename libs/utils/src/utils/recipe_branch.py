"""Branch actions of the recipe editor, as edits (slice BP-S12a, D-1145, D-1149; changed by the `from:` change, slice S7, D-1450, D-1470, D-1480).

A branch is a lineage bifurcation at the END of a tier: upstream stays shared, downstream diverges (ADR-082 Q3). The format holds these shapes,
and these functions write them:
- `new_t2`: a new NAMED T2 of a table, written inside the table under `tier2:` with `from: <its table>` (answer 264); it is offered at the end of a tier 1;
- `new_t3`: a new NAMED T3 of a table, written under `tier3:` with `from: <a named T2 of that table>` (D-1470); it is offered at the end of a named T2, never at the
  end of a tier 1 and never on a table that has no named T2;
- `new_join`: a new join, `from: [the table at the place, the other tables]` (D-1454); it needs at least one other table (the one-table "New join" is replaced
  by "New T2": steps on one table are a named T2, D-1450);
- `new_plot`: a new plot that reads the place (`from:` the table, the named T2 or the named T3, D-1425); a plot only draws;
- `copy_plot`: a copy of a plot, under another id, reading the same place.
Each new element is written as its own fragment file, the way the shipped recipes do (`<recipe id>/wrangling/<id>.yaml` for a named place, which holds the
WHOLE entry, `<recipe id>/assembly/<join id>_assembly.yaml` for the tier 1 of a join, `<recipe id>/plots/<plot id>.yaml` for a plot entry), and is ONE change
(`utils.recipe_edit.Compound`: one journal line, one undo). `copy_steps` is NOT a branch: it is the ordinary edit "Copy steps to ...", the way a split
inside a tier is written (D-1149, Q7 option a), and it says so in a note: the copied steps are repeated work, a change of one is not made to the other.
BLUEPRINT never makes the node "steps for this plot": only the audit does (answer 263, D-1514; F12 refuses it in the `build` profile).

A place is the id of a node of the recipe graph (`utils.recipe_graph`): `T1:<table>`, `T2:<named T2 id>`, `T3:<named T3 id>`, `P:<plot id>`. Only the end of a
tier is a place to branch from: there is no function that branches at a step inside a tier. `offers_at` says which actions a place offers and, for each one it
does not, why, in one plain sentence; the rules it applies are the format's (the checker's J04 for the tables of a join, F05 for the reading of a named place,
D-1470 for the levels), none of its own. The ids of tables, joins and named places are ONE name space (D-1463): a new id that clashes there, after capitals and
Unicode form (N02), is refused here, before it is written. The recipe check judges the new element afterwards, as it judges any edit: nothing here blocks what the check only
reports (D-0009). What is refused here is what cannot be written at all: an id already in use, an id that is no file name, a table that is not there, a group
that does not exist and has no label to be made with, and a named place with no `ui_label` or no step (F07, F08: a named place is written only with both).

Rename and delete of a named place (PLACE-RENAME-DELETE-BLUEPRINT; D-1463 one name space, D-1470 a named T3 reads a named T2, D-1466 several plots may read one place): the places
that READ a place are found through the recipe graph (the children of its node: a named T3, a place "steps for this plot", a plot), never by a search of the text, and each reader's
`from:` is a path of the resolved recipe, so a `from:` written in an included file is changed in that file. A rename is ONE `Compound` (the key of the place, every `from:` that reads it):
one undo brings all back, byte for byte. A delete of a place nothing reads is the removal of its key; a delete of a place that is read is never done silently and never rewired silently:
`delete_place(..., rewire=False)` refuses with the readers named, `rewire=True` (the confirmation of the screen) makes the readers read what the deleted place read (its `from:`), also when
the format forbids that reading (a named T3 would read a table, D-1470): BLUEPRINT warns and does not refuse (Eve item 297, 2026-12-21: the recipe may fail the check until it is fixed, and
HOME does not open it meanwhile; `delete_plan.breaks` says what the check will report). The table id, the join id and the plot id are other things: not renamed here. A `ui_label` is not
touched; the file an included place is written in stays where it is (its name keeps the old id), and a delete leaves the file unread: both are said in the notes of the change.

Pure: no Shiny, no disk (the text of a source file is handed in), no registry.

PROVISIONAL (the builder's, MINE in the design): the words of every sentence, the file names (`wrangling/<id>.yaml`, `<id>_assembly.yaml`), the label "(copy)" of a copied
plot, that a group named for a new plot is made when it does not exist and a label is given, that an id must be letters, digits, underscore and hyphen
because it becomes a file name, that a new named place asks for its first step (the check refuses a place with none, F08), that a plot is offered at every end
of a tier including a tier 1 whose table has named places (the plot then reads the tier 1 itself, which the format allows).

# @deps
# provides: function:offers_at, function:join_candidates, function:new_t2, function:new_t3, function:new_join, function:new_plot, function:copy_plot, function:copy_steps, function:plot_path, function:branch_edit, function:name_space_problem, function:place_table, function:place_readers, function:place_name_problem, function:rename_place, function:delete_plan, function:delete_place, class:PlaceReader, class:DeletePlan, constant:BRANCH_ACTIONS
# consumes: libs/utils/src/utils/recipe_edit.py (AddFile, AddKey, InsertItem, SetValue, Compound, EditRefused, set_value, same_recipe, read_text), libs/utils/src/utils/recipe_factory.py (Include, minimal_join, minimal_plot, minimal_named_place, recipe_text), libs/utils/src/utils/recipe_graph.py (build_graph, RecipeGraphError), libs/utils/src/utils/recipe_tiers.py, libs/utils/src/utils/portable_names.py (fold_key)
# consumed_by: libs/blueprint_arch/src/blueprint_arch/draft_session.py, libs/utils/tests/test_recipe_branch.py, libs/blueprint_arch/tests/test_draft_branch.py
# doc: .claude/design/studies/from_keyword_2026-12/DESIGN.md (sections 3.3, 3.4, 3.6, 10), .claude/design/studies/blueprint_2026-12/round2/design.md (section 3, slice S12a), .claude/design/spaces/BLUEPRINT.md
# @end_deps
"""
from __future__ import annotations

import copy
from collections import Counter
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from utils import recipe_tiers
from utils.portable_names import fold_key
from utils.fix_text import with_fix
from utils.recipe_check import NAME_RULE_CODES, RECIPE_ID_FORM, check_recipe
from utils.recipe_edit import (AddFile, AddKey, Compound, EditRefused, InsertItem, RecipePath, RemoveKey, RenameKey, SetValue, apply_in_memory, read_text, same_recipe,
                               set_value)
from utils.recipe_factory import Include, minimal_join, minimal_named_place, minimal_plot, recipe_text
from utils.recipe_graph import RecipeGraph, RecipeGraphError, build_graph

NEW_T2 = "new_t2"
NEW_T3 = "new_t3"
NEW_JOIN = "new_join"
NEW_PLOT = "new_plot"
COPY_PLOT = "copy_plot"
BRANCH_ACTIONS = (NEW_T2, NEW_T3, NEW_JOIN, NEW_PLOT, COPY_PLOT)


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


def _named_ids(raw: dict) -> List[str]:
    return [str(name) for name in recipe_tiers.named_place_index(raw)]


def _taken_ids(raw: dict) -> List[str]:
    """The ids of the ONE name space of a recipe (D-1463): every table, the metadata, every joined table and every named place. Plot ids are their own name space."""
    return _schemas(raw) + _joins(raw) + _named_ids(raw)


def name_space_problem(raw: Any, new_id: Any, what: str, ignore: Optional[str] = None) -> Optional[str]:
    """None when `new_id` can be the id of a new table, join or named place; else one plain sentence (D-1463). An id that is no file name, or one that is already used
    in the one name space, also when it differs only by capitals or the Unicode form (check N02), is refused: `from:` could not tell the two apart. `ignore`: an id that does not count as
    taken (the old id of a place that is being renamed)."""
    if not isinstance(new_id, str) or not new_id.strip():
        return f"Give the new {what} an id."
    if not RECIPE_ID_FORM.match(new_id):
        return (f"The id '{new_id}' cannot be used: it is also the name of the file of the new {what}, so it starts with a letter or a digit and has "
                "letters, digits, underscore and hyphen only.")
    if isinstance(raw, dict):
        for taken in _taken_ids(raw):
            if ignore is not None and taken == ignore:
                continue
            if taken == new_id:
                return f"The id '{new_id}' is already used in this recipe (a table, a join or a named place): choose another."
            if fold_key(taken) == fold_key(new_id):
                return (f"The id '{new_id}' is the same as '{taken}' apart from capitals or the form of a letter: the ids of tables, joins and named places are one list, "
                        "and `from:` could not tell them apart. Choose another.")
    return None


def place_table(raw: Any, place: str) -> str:
    """The table a place of the graph belongs to: the table of a `T1:`, the table a named place is written in, the table a plot reads (its place's table). EditRefused for an id that is not a node."""
    graph = _graph(raw)
    return _table_of(_node(graph, place))


def _table_of(node) -> str:
    return node.name if node.kind == "T1" else (node.table or node.name)


def join_candidates(raw: Any, place: str) -> List[str]:
    """The tables that can be the other tables of a join branched from `place` (a join reads source tables only, J04): every schema of the recipe
    (data, additional, the metadata) except the base itself, in the order the recipe writes them."""
    graph = _graph(raw)
    node = _node(graph, place)
    return [s for s in _schemas(raw) if s != _table_of(node)]


# -- what a place offers

def offers_at(raw: Any, place: str) -> Dict[str, Optional[str]]:
    """For each branch action, None when `place` offers it, else the reason in one plain sentence. EditRefused when the recipe cannot be drawn as a
    graph or `place` is not a node of it. Only the end of a tier offers anything: the place of a step inside a tier does not exist here.

    The rule of the next available tier (D-1450, D-1470): at the end of a tier 1 a named T2 is offered, never a named T3; at the end of a named T2 a named T3 is offered;
    at the end of a named T3 only a plot. A plot is offered at the end of every tier; a join only at the end of the tier 1 of a source table."""
    graph = _graph(raw)
    node = _node(graph, place)
    if node.kind == "DS":
        why = "The file as read is not the end of a tier: branch from the table after its tier 1."
        return {a: why for a in BRANCH_ACTIONS}
    if graph.is_metadata_node(node.id):
        why = "The metadata table is not a place to branch from: join it onto a data table, the data table first."
        return {a: why for a in BRANCH_ACTIONS}
    offers: Dict[str, Optional[str]] = {}
    if node.kind == "P":
        why = "A figure is not the end of a tier: to start from this plot, copy it."
        offers = {NEW_T2: why, NEW_T3: why, NEW_JOIN: why, NEW_PLOT: why, COPY_PLOT: None}
        return offers
    # a new named T2 reads the tier 1 of its table
    if node.kind == "T1":
        offers[NEW_T2] = None
    else:
        offers[NEW_T2] = (f"A named T2 reads the tier 1 of its table: branch from the end of the tier 1 of {node.table}.")
    # a new named T3 reads a named T2 (D-1470: a tier is a successive level, never the tier 1)
    if node.kind == "T2":
        offers[NEW_T3] = None
    elif node.kind == "T1":
        if recipe_tiers.named_places(_table_body(raw, node.name), "tier2"):
            offers[NEW_T3] = f"A named T3 reads a named T2, not a tier 1: branch from the end of a named T2 of {node.name}."
        else:
            offers[NEW_T3] = (f"A named T3 reads a named T2, and {node.name} has none. Make a named T2 first, then a named T3 from it.")
    else:
        offers[NEW_T3] = "After a named T3 only a plot can follow; there is no fourth tier."
    # a new join reads the tier 1 of source tables
    if node.kind != "T1":
        offers[NEW_JOIN] = "A join reads the tier 1 of its tables, not their named places: branch from the tier 1 end of a table."
    elif node.collection_kind != "schema":
        offers[NEW_JOIN] = "A join joins tables of the recipe, not another join. Branch from a table."
    else:
        offers[NEW_JOIN] = None
    offers[NEW_PLOT] = None                      # a plot reads any end of a tier (D-1425); it only draws
    offers[COPY_PLOT] = "Only a plot can be copied: choose a plot."
    return offers


def _table_body(raw: dict, table: str) -> Any:
    return recipe_tiers.collection_bodies_in_order(raw).get(table)


def _require(raw: Any, place: str, action: str) -> Tuple[RecipeGraph, Any]:
    offers = offers_at(raw, place)
    if offers[action] is not None:
        raise EditRefused(offers[action])
    graph = _graph(raw)
    return graph, graph.node(place)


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

def _new_place(raw: Any, place: str, action: str, kind: str, new_id: str, label: Any, steps: Optional[Iterable[dict]], why: Optional[str]) -> Compound:
    graph, end = _require(raw, place, action)
    problem = name_space_problem(raw, new_id, f"named {kind}")
    if problem:
        raise EditRefused(problem)
    if not isinstance(label, str) or not label.strip():
        raise EditRefused(f"Give the named {kind} a name. HOME shows it where a place is chosen.")
    chosen = [dict(step) for step in (steps or ()) if isinstance(step, dict)]
    if not chosen:
        raise EditRefused(f"A named {kind} needs at least one step. Choose its first step; you can add the others after.")
    table = _table_of(end)
    reads = table if kind == "T2" else end.name
    entry = minimal_named_place(kind, reads, chosen, label.strip(), why=why.strip() if isinstance(why, str) and why.strip() else None)
    rid = _recipe_id(raw)
    rel, include = _fragment(rid, "wrangling", new_id)
    tier = "tier2" if kind == "T2" else "tier3"
    body_path = _table_path(raw, table)
    edit = _add_to(raw, body_path + (tier,), new_id, include, f"the {tier} of {table}")
    reads_words = f"the tier 1 of {table}" if kind == "T2" else f"the named T2 {reads}"
    what = f"branch from the end of {end.name}: new named {kind} {new_id} (reads {reads_words})"
    return Compound((AddFile(rel, recipe_text(entry)), edit), what, ())


def new_t2(raw: Any, place: str, new_id: str, label: str, steps: Iterable[dict], *, why: Optional[str] = None) -> Compound:
    """A new named T2 of the table at `place` (the end of its tier 1): written inside the table under `tier2:` as its own file `<recipe id>/wrangling/<new_id>.yaml`
    that holds the whole entry (`ui_label`, `why`, `from: <its table>`, `steps`; answer 264). One change. `label` (the ui_label) and at least one step are required
    (F07, F08)."""
    return _new_place(raw, place, NEW_T2, "T2", new_id, label, steps, why)


def new_t3(raw: Any, place: str, new_id: str, label: str, steps: Iterable[dict], *, why: Optional[str] = None) -> Compound:
    """A new named T3 of the table at `place` (the end of a named T2 of it): written under `tier3:` with `from: <that named T2>` (D-1470), as its own file
    `<recipe id>/wrangling/<new_id>.yaml`. One change. Offered only at the end of a named T2: never at the end of a tier 1, never on a table with no named T2."""
    return _new_place(raw, place, NEW_T3, "T3", new_id, label, steps, why)


def new_join(raw: Any, place: str, new_id: str, others: Sequence[str] = (), *, label: Optional[str] = None, description: Optional[str] = None) -> Compound:
    """A new join `from: [the table at place, *others]` (the base first, D-1454, D-1480) with its own empty tier 1 in `<recipe id>/assembly/<new_id>_assembly.yaml`.
    One change. At least one other table is needed: the steps of a single table are a named T2 (D-1450), so the one-table join is not made here. The steps that join the
    tables are written afterwards: the note of the change says so, because the recipe check does not (PROVISIONAL: a join with an empty tier 1 and a note; the join
    designer writes the steps). The first table of `from:` is the base: another order gives other rows."""
    graph, end = _require(raw, place, NEW_JOIN)
    problem = name_space_problem(raw, new_id, "join")
    if problem:
        raise EditRefused(problem)
    candidates = join_candidates(raw, place)
    chosen = list(others)
    if not chosen:
        raise EditRefused("A join joins at least two tables: choose the other table(s). To write steps on one table, make a named T2 of it (New T2).")
    for other in chosen:
        if other == end.name or chosen.count(other) > 1:
            raise EditRefused(f"The table '{other}' is listed twice; list each table once.")
        if other not in candidates:
            raise EditRefused(f"'{other}' is not a table of this recipe. A join joins tables; the tables are: {', '.join(candidates) or 'none'}.")
    rid = _recipe_id(raw)
    rel, include = _fragment(rid, "assembly", f"{new_id}_assembly")
    made = minimal_join([end.name, *chosen], [], label=label)
    entry: Dict[str, Any] = {"ui_label": made["ui_label"]}
    if description:
        entry["description"] = description
    entry["from"] = made["from"]
    entry["tier1"] = include
    names = " + ".join([end.name, *chosen])
    what = f"branch from the tier 1 of table {end.name}: new join {new_id} ({names})"
    return Compound((AddFile(rel, recipe_text({"steps": []})), _add_to(raw, ("joins",), new_id, entry, "joins")), what,
                    (f"The join {new_id} has no step yet: write the steps that join {names}. The first table, {end.name}, is the base: another order gives other rows.",))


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
             layers: Optional[Iterable[dict]] = None, group_label: Optional[str] = None,
             old_components: Optional[Mapping[str, str]] = None) -> Compound:
    """A new plot that reads the place `place` (`from:` the table, the named T2 or the named T3 at the end of that tier, D-1425), in `group` (made when it does not
    exist and `group_label` is given), as its own file `<recipe id>/plots/<new_id>.yaml`. One change. A plot only draws: it holds no steps (D-1426). Without `layers` it is a
    bar chart (`plotnine_geom_bar`) and without `mapping` it has no aesthetic yet: the note of the change says that the user still writes it (the recipe check does not)."""
    graph, end = _require(raw, place, NEW_PLOT)
    problem = _id_problem(new_id, _plots(raw), "plot")
    if problem:
        raise EditRefused(problem)
    rid = _recipe_id(raw)
    rel, include = _fragment(rid, "plots", new_id)
    try:
        entry = minimal_plot(end.name, dict(mapping or {}), layers, label=label, old_components=old_components)
    except ValueError as err:   # an old component name: refused with the new name, as the recipe check does
        raise EditRefused(str(err)) from err
    edit, made = _group_edit(raw, group, group_label, new_id, include)
    what = f"branch from the end of {end.name}: new plot {new_id} in {made}group {group}"
    notes: Tuple[str, ...] = ()
    if not mapping:
        notes = (f"The plot {new_id} has no mapping yet: write which column is x, which is y and which is the fill or colour, or the plot shows nothing useful.",)
    return Compound((AddFile(rel, recipe_text(entry)), edit), what, notes)


def copy_plot(raw: Any, place: str, new_id: str, *, group: Optional[str] = None, group_label: Optional[str] = None, label: Optional[str] = None,
              source_text: Optional[str] = None) -> Compound:
    """A copy of the plot at `place` (`P:<plot>`) under `new_id`, reading the same place, in its own file `<recipe id>/plots/<new_id>.yaml`, in `group` (the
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


def _table_path(raw: dict, name: str) -> RecipePath:
    """The path of a table or a joined table in the recipe."""
    for section in recipe_tiers.SCHEMA_SECTIONS:
        body = raw.get(section)
        if isinstance(body, dict) and name in body:
            return (section, name)
    if name == recipe_tiers.METADATA_SCHEMA and isinstance(raw.get(name), dict):
        return (name,)
    if name in _joins(raw):
        return ("joins", name)
    raise EditRefused(f"the recipe has no table '{name}'")


def _steps_holder(raw: dict, graph: RecipeGraph, place: str) -> Tuple[RecipePath, Optional[list]]:
    """(the path of the mapping that holds `steps` at `place`, the steps written there or None when they are not written). A tier 1 is `<table>.tier1`; a named place is
    `<table>.tier2.<id>` or `<table>.tier3.<id>`."""
    node = _node(graph, place)
    if node.kind == recipe_tiers.PLOT_STEPS:
        raise EditRefused("The place 'steps for this plot' is written only by the audit: it is not edited here, so steps cannot be copied to or from it.")
    if node.kind not in ("T1", "T2", "T3"):
        raise EditRefused("The file as read and a figure have no steps: choose the end of a tier.")
    if node.kind == "T1":
        path = _table_path(raw, node.name) + ("tier1",)
    else:
        index = recipe_tiers.named_place_index(raw)
        found = index.get(node.name)
        if found is None:
            raise EditRefused(f"'{place}' is not a named place of this recipe")
        tier, table, _place = found
        path = _table_path(raw, table) + (tier, node.name)
    held = _at(raw, path)
    if held is None:
        return path, None
    if not isinstance(held, dict):
        raise EditRefused(f"{_words(place)} is not a mapping with steps, so steps cannot be copied to or from it")
    steps = held.get("steps")
    if steps is None:
        return path, None
    if not isinstance(steps, list):
        raise EditRefused(f"the steps of {_words(place)} are not a list")
    return path, steps


def _words(place: str) -> str:
    kind, _, name = place.partition(":")
    return {"T1": f"tier 1 of {name}", "T2": f"named T2 {name}", "T3": f"named T3 {name}", "P": f"plot {name}", "PS": "steps for this plot"}.get(kind, place)


def copy_steps(raw: Any, source: str, target: str, *, steps: Optional[Sequence[int]] = None, at: Optional[int] = None) -> Compound:
    """The ordinary edit "Copy steps to ...": the steps of the tier at `source` (all, or those at the positions `steps`, 0-based, in the order
    given) are copied into the tier at `target`, at position `at` (0-based; the end by default). One change. Not a branch: a split inside
    a tier is written as copied steps (D-1149), and the note says that the copies are repeated work. A tier 1 the target does not write yet is
    written. The check judges the result (a join step copied to a named place is refused by the check as it would be if typed)."""
    graph = _graph(raw)
    src_path, src_steps = _steps_holder(raw, graph, source)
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
    dst_path, dst_steps = _steps_holder(raw, graph, target)
    if dst_steps is None:
        held = _at(raw, dst_path)
        if isinstance(held, dict):
            edits: List[Any] = [AddKey(dst_path, "steps", copies)]
        else:
            edits = [AddKey(dst_path[:-1], dst_path[-1], {"steps": copies})]
        position = 0
    else:
        position = len(dst_steps) if at is None else at
        if isinstance(position, bool) or not isinstance(position, int) or not 0 <= position <= len(dst_steps):
            raise EditRefused(f"The {_words(target)} has {len(dst_steps)} step(s): the position to copy to is between 1 and {len(dst_steps) + 1}.")
        edits = [InsertItem(dst_path + ("steps",), position + k, step) for k, step in enumerate(copies)]
    n = len(copies)
    what = f"copy {n} step{'s' if n != 1 else ''} from the {_words(source)} to the {_words(target)}"
    note = (f"The {n} step{'s' if n != 1 else ''} copied now exist{'s' if n == 1 else ''} twice, once in the {_words(source)} and once in the "
            f"{_words(target)}: this is repeated work, and a change to one is not made to the other.")
    return Compound(tuple(edits), what, (note,))


def branch_edit(raw: Any, action: str, place: str, **params: Any) -> Compound:
    """The edit of one branch action at `place` (`BRANCH_ACTIONS`); `params` are those of the function of the action. EditRefused for an unknown
    action or one the place does not offer."""
    if action == NEW_T2:
        return new_t2(raw, place, **params)
    if action == NEW_T3:
        return new_t3(raw, place, **params)
    if action == NEW_JOIN:
        return new_join(raw, place, **params)
    if action == NEW_PLOT:
        return new_plot(raw, place, **params)
    if action == COPY_PLOT:
        return copy_plot(raw, place, **params)
    raise EditRefused(f"'{action}' is not a branch action; the actions are: {', '.join(BRANCH_ACTIONS)}")


# -- rename and delete a named place (PLACE-RENAME-DELETE-BLUEPRINT)

@dataclass(frozen=True)
class PlaceReader:
    """One place that reads a named place: `kind` is `T3` (a named T3), `PS` (a place "steps for this plot") or `P` (a plot); `ident` its id; `from_path` the path, in the resolved recipe,
    of the `from:` that names the place."""
    kind: str
    ident: str
    from_path: RecipePath

    @property
    def words(self) -> str:
        if self.kind == "PS":
            from utils.audit_place_id import is_audit_place_id, plot_of_audit_place
            return f"the audit's steps for plot {plot_of_audit_place(self.ident)}" if is_audit_place_id(self.ident) else f"the place {self.ident}"
        return {"T3": f"named T3 {self.ident}", "P": f"plot {self.ident}"}.get(self.kind, self.ident)


@dataclass(frozen=True)
class DeletePlan:
    """What deleting a named place touches: `readers` (the places that read it), `rewire_to` (the id they would read instead: what the deleted place read; None when nothing reads it),
    `breaks` (the lines of the recipe check that the recipe would have after the delete and has not now: a named T3 that would read a table, a place the audit made that would read a named
    T2; the delete is a WARNING, never a refusal, Eve item 297: BLUEPRINT is where a recipe is made, and HOME does not open a recipe that fails the check until it is fixed). A named T3 that does not say what it reads cannot be drawn in the graph, so `_named` refuses it before."""
    readers: Tuple[PlaceReader, ...]
    rewire_to: Optional[str]
    breaks: Tuple[str, ...] = ()


def _named(raw: Any, place: str, what: str) -> Tuple[RecipeGraph, str, str, str, RecipePath]:
    """(graph, kind T2 or T3, id, the key of its tier, the path of its entry in the resolved recipe) of a named T2 or named T3; EditRefused for any other place."""
    graph = _graph(raw)
    node = _node(graph, place)
    if node.kind not in ("T2", "T3"):
        raise EditRefused(f"Only a named T2 or a named T3 can be {what} here; '{place}' is not one.")
    index = recipe_tiers.named_place_index(raw)
    found = index.get(node.name)
    if found is None:
        raise EditRefused(f"'{place}' is not a named place of this recipe")
    tier, table, _entry = found
    return graph, node.kind, node.name, tier, _table_path(raw, table) + (tier, node.name)


def place_readers(raw: Any, place: str) -> List[PlaceReader]:
    """The places that read the named T2 or named T3 `place` (`T2:<id>` or `T3:<id>`), in graph order, found through the recipe graph: the nodes whose parent it is. Each one's `from:` is
    checked to say the id of the place. EditRefused for a place that is not a named T2 or T3, or a recipe that cannot be drawn."""
    graph, kind, ident, _tier, _path = _named(raw, place, "renamed or deleted")
    readers: List[PlaceReader] = []
    for child in graph.children(place):
        node = graph.node(child)
        if node.kind == "P":
            path = plot_path(raw, node.name) + ("from",)
        elif node.kind in ("T3", "PS"):
            _tier2, _table, _e = recipe_tiers.named_place_index(raw)[node.name]
            path = _table_path(raw, _table) + (_tier2, node.name, "from")
        else:
            continue
        if _at(raw, path) != ident:
            raise EditRefused(f"The `from:` of {PlaceReader(node.kind, node.name, path).words} does not say '{ident}' as a plain id, so it cannot be followed. Nothing was changed.")
        readers.append(PlaceReader(node.kind, node.name, path))
    return readers


def place_name_problem(raw: Any, old_id: str, new_id: Any, kind: str) -> Optional[str]:
    """None when the named place `old_id` may get the id `new_id` by the quick checks; else one plain sentence: an empty id, the same id, one that is no file name or is already used in the ONE
    list of tables, joins and named places (`name_space_problem`, the same after capitals or the form of a letter too, D-1463; the place's own old id does not count as used, so a change of
    capitals is a rename). The reserved words, the endings and the form of an audit place are NOT judged here: `rename_place` asks the recipe checker itself (`_checker_refusal`)."""
    if not isinstance(new_id, str) or not new_id.strip():
        return f"Give the named {kind} a name (its id)."
    if new_id == old_id:
        return f"The id is already '{old_id}': give another."
    return name_space_problem(raw, new_id, f"named {kind}", ignore=old_id)


def _checker_refusal(raw: Any, edits: Sequence[Any]) -> Optional[str]:
    """The line of the recipe checker (profile `build`) for a problem of the name rules (F09, AU05, N01, N02) that the edited recipe has and the recipe as it is has not; else None. The rule
    is the checker's, never a second copy of it here."""
    if not isinstance(raw, dict):
        return None
    before = Counter(p.code for p in check_recipe(raw, "build").problems if p.code in NAME_RULE_CODES)
    after = check_recipe(apply_in_memory(raw, edits), "build")
    seen: Counter = Counter()
    for problem in after.problems:
        if problem.code not in NAME_RULE_CODES:
            continue
        seen[problem.code] += 1
        if seen[problem.code] > before[problem.code]:
            return f"The id cannot be used: {with_fix(problem.message, problem.fix)} (check {problem.code})."
    return None


def rename_place(raw: Any, place: str, new_id: str) -> Compound:
    """Rename the named T2 or named T3 `place` to `new_id`: ONE change (one undo): the key of the place and the `from:` of every place that reads it (found through the recipe graph).
    Only references to this place change. EditRefused, nothing written, for a name the checker would refuse or one already used."""
    graph, kind, old, tier, entry_path = _named(raw, place, "renamed")
    problem = place_name_problem(raw, old, new_id, kind)
    if problem:
        raise EditRefused(problem)
    readers = place_readers(raw, place)
    edits: List[Any] = [SetValue(reader.from_path, new_id) for reader in readers]
    edits.append(RenameKey(entry_path, new_id))
    problem = _checker_refusal(raw, edits)
    if problem:
        raise EditRefused(problem)
    who = f"; {len(readers)} place{'s' if len(readers) != 1 else ''} read it and now say '{new_id}': " + ", ".join(r.words for r in readers) if readers else "; nothing reads it"
    notes = ("The file the place is written in, if it has one, keeps its old name; the text of the recipe guide, if you wrote one, may still name the old id.",)
    return Compound(tuple(edits), f"rename named {kind} {old} to {new_id}{who}", notes)


def _delete_edits(raw: Any, ident: str, entry_path: RecipePath, readers: Sequence[PlaceReader], rewire_to: Optional[str]) -> List[Any]:
    """The edits of a delete: every reader reads `rewire_to`, and the key of the place (the whole tier key when the tier holds this place only) goes."""
    edits: List[Any] = [SetValue(reader.from_path, rewire_to) for reader in readers]
    held = _at(raw, entry_path[:-1])
    only_one = isinstance(held, dict) and set(held) == {ident}        # the tier holds this place only: the whole tier key goes, not `tier2: {}`
    edits.append(RemoveKey(entry_path[:-1] if only_one else entry_path))
    return edits


def _new_problem_lines(raw: Any, edits: Sequence[Any]) -> Tuple[str, ...]:
    """The lines of the recipe check (profile `build`) that the edited recipe has more than the recipe as it is, as the checker words them: the judge is the checker, never a rule of this module."""
    if not isinstance(raw, dict):
        return ()
    before = Counter((p.code, p.path) for p in check_recipe(raw, "build").problems)
    lines: List[str] = []
    for problem in check_recipe(apply_in_memory(raw, edits), "build").problems:
        key = (problem.code, problem.path)
        if before[key] > 0:
            before[key] -= 1
            continue
        lines.append(f"{with_fix(problem.message, problem.fix)} (check {problem.code})")
    return tuple(lines)


def delete_plan(raw: Any, place: str) -> DeletePlan:
    """What deleting the named T2 or named T3 `place` touches: who reads it, what they would read instead, and which problems of the recipe check the delete would make (`breaks`). The format
    forbids some readings (D-1470: a named T3 reads a named T2 only; a place "steps for this plot" reads a named T3 only); BLUEPRINT does not refuse them (Eve item 297, 2026-12-21): it warns."""
    graph, kind, ident, tier, entry_path = _named(raw, place, "deleted")
    readers = tuple(place_readers(raw, place))
    if not readers:
        return DeletePlan((), None)
    entry = graph.place_entry(place)
    target = graph.node(place).table if kind == "T2" else entry["from"]       # a named T3 always has a `from:` here: the graph is not drawn without it
    return DeletePlan(readers, target, _new_problem_lines(raw, _delete_edits(raw, ident, entry_path, readers, target)))


def delete_place(raw: Any, place: str, *, rewire: bool = False) -> Compound:
    """Delete the named T2 or named T3 `place`: ONE change (one undo). A place nothing reads is deleted. A place that is read is NOT deleted unless `rewire` is True (the confirmation of the
    screen): the places that read it then read what it read (its `from:`: a named T3 or plot that read a named T2 reads the table, a plot that read a named T3 reads that T3's named T2), and the
    steps of the deleted place are no longer run for them. The recipe may fail the check after it (`delete_plan(...).breaks` says how); that is not a refusal here (Eve item 297, 2026-12-21).
    EditRefused when it is read and `rewire` is False (the readers are named)."""
    graph, kind, ident, tier, entry_path = _named(raw, place, "deleted")
    plan = delete_plan(raw, place)
    if plan.readers and not rewire:
        raise EditRefused(f"{', '.join(r.words for r in plan.readers)} read{'s' if len(plan.readers) == 1 else ''} the named {kind} {ident}: it is not deleted until you confirm what they read instead.")
    edits = _delete_edits(raw, ident, entry_path, plan.readers, plan.rewire_to)
    after = (f"; {len(plan.readers)} place{'s' if len(plan.readers) != 1 else ''} now read {plan.rewire_to}: " + ", ".join(r.words for r in plan.readers)) if plan.readers else ""
    return Compound(tuple(edits), f"delete named {kind} {ident}{after}",
                    ("If the place was written in a file of its own, that file stays in the folder but is no longer read.",))
