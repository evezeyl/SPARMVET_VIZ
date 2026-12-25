"""The structure of a recipe file and the lineage of a plot, read from the recipe graph.

Moved out of the old BLUEPRINT library (BP-S21a, D-1136): HOME's export bundle writes its lineage graph
from `build_plot_lineage`, so the code belongs to a shared library and not to BLUEPRINT. Nothing here imports another domain library.

Public API
----------
recipe_structure(raw)  /  recipe_structure_of_file(path)
    The structure of a recipe (which table feeds which join, which plot reads which table) as the recipe graph
    (`utils.recipe_graph`) draws it, for the part of the recipe the graph can draw; what it cannot draw is listed in `left_out`.
sibling_map(path, structure)
    The file of each element (`!include` not resolved): rel_path -> {role, tier, schema_id, schema_type, siblings, ingredients}.
build_plot_lineage(plot_id, path, structure=None, files=None)
    Backward trace: data sources -> T1 wrangling -> join -> the named places the plot reads -> plot (ADR-074, the export's lineage graph).

The recipe is in the `from:` form (FROM-KEYWORD-FORMAT, `.claude/design/studies/from_keyword_2026-12/DESIGN.md` sections 3 and 7.1):
a joined table lists what it reads in `from:`, a named T2 or T3 is written under `tier2:` or `tier3:` of its table, and a plot reads
a table or a named place by its `from:` (D-1425); the graph refuses the old form, so an old recipe has its refused places in `left_out`.
"""

from __future__ import annotations

# @deps
# provides: function:recipe_structure, function:recipe_structure_of_file, class:RecipeStructure, function:recipe_files, class:RecipeFiles, function:sibling_map, function:build_plot_lineage, function:build_place_lineage
# consumes: libs/utils/src/utils/recipe_tiers.py, libs/utils/src/utils/recipe_graph.py, libs/utils/src/utils/recipe_loader.py
# consumed_by: app/handlers/export_handlers.py
# doc: .claude/knowledge/architecture_decisions.md#ADR-074, .claude/design/studies/from_keyword_2026-12/DESIGN.md (sections 3, 7.1)
# @end_deps

import copy
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

import yaml
from utils.strict_yaml import NoShortcutLoader

from utils import recipe_tiers
from utils.audit_place_id import AUDIT_PLACE_LABEL
from utils.recipe_graph import GraphProblem, RecipeGraph, RecipeGraphError, build_graph
from utils.recipe_loader import load_recipe
from utils.recipe_tiers import METADATA_SCHEMA, NAMED_TIERS, SCHEMA_SECTIONS

# ── The structure of a recipe, from the recipe graph ──────────────────────────

# A recipe that cannot be drawn is cut down at most this many times: each round leaves out what the graph named, so it ends long before.
_MAX_ROUNDS = 50


@dataclass(frozen=True)
class RecipeStructure:
    """What the recipe graph says of the recipe, and what it could not draw.

    `graph`: the recipe graph of the part that can be drawn, or None when nothing can (the file is not a recipe, or it cannot be read).
    `left_out`: every place the graph refused, each with the recipe path and the reason in the graph's own words, in the order found.
    A recipe the graph accepts has an empty `left_out` and the whole recipe in the graph. For a recipe it refuses, the elements it
    named are taken out of a COPY and the graph is built again, so Blueprint still opens it; the places are never hidden.
    """
    graph: Optional[RecipeGraph]
    left_out: tuple

    def ingredients(self, join_id: str) -> list:
        """The tables a join reads (its `from:`), in the order the recipe writes them (the first is the base, D-1454); empty for a table, an unknown id or a join left out."""
        node = f"T1:{join_id}"
        if self.graph is None or not self.graph.has_node(node) or self.graph.node(node).collection_kind != "join":
            return []
        return [self.graph.node(parent).name for parent in self.graph.parents(node)]

    def from_of(self, plot_id: str) -> Optional[str]:
        """The node a plot reads by its `from:` (`T1:<table>`, `T2:<named T2>` or `T3:<named T3>`, D-1425), or None when the plot is not in the graph
        (it is in `left_out`)."""
        node = f"P:{plot_id}"
        return self.graph.plot_from(plot_id) if self.graph is not None and self.graph.has_node(node) else None

    def table_of(self, plot_id: str) -> Optional[str]:
        """The table whose place a plot reads (the table itself, or the table its named place is written in), or None when the plot is not in the graph."""
        node = f"P:{plot_id}"
        return self.graph.plot_table(plot_id) if self.graph is not None and self.graph.has_node(node) else None


def recipe_structure(raw: Any) -> RecipeStructure:
    """The structure of a resolved recipe (a dictionary) from the recipe graph; see `RecipeStructure`."""
    if not isinstance(raw, dict):
        return RecipeStructure(None, (GraphProblem("", "the recipe is not a mapping"),))
    left_out: list = []
    work = raw
    for _ in range(_MAX_ROUNDS):
        try:
            return RecipeStructure(build_graph(work), tuple(left_out))
        except RecipeGraphError as error:
            if work is raw:
                work = copy.deepcopy(raw)
            places = _places(work)
            named = [(problem, places.get(problem.path)) for problem in error.problems]
            if not all(place is not None for _, place in named):
                return RecipeStructure(None, tuple(left_out) + tuple(problem for problem, _ in named))
            left_out.extend(problem for problem, _ in named)
            _take_out([place for _, place in named])
    return RecipeStructure(None, tuple(left_out))


def recipe_structure_of_file(path: str) -> RecipeStructure:
    """The structure of the recipe file at `path` (its fragments read, `!include` resolved by the recipe loader).

    A file that cannot be read as a recipe (it is not YAML, a key is written twice, it is not a mapping) has no structure: `graph` is None
    and `left_out` says so; the checker and Blueprint's Validate report the file itself."""
    try:
        raw, problems = load_recipe(path)
    except Exception as exc:  # the loader reports a file it cannot read as problems; anything else is still no structure, never a crash
        return RecipeStructure(None, (GraphProblem(str(path), f"the file cannot be read: {exc}"),))
    if raw is None:
        return RecipeStructure(None, tuple(GraphProblem(p.path, p.message) for p in problems))
    return recipe_structure(raw)


# A key of a plot entry that the graph names in a problem (a step list, the old `target_dataset`, its `from:`): the whole plot is left out.
_PLOT_KEYS_LEFT_OUT_WHOLE = ("tier1", "tier2", "tier3", "steps", "target_dataset", "from")


def _places(raw: dict) -> dict:
    """{recipe path: (container, key or index)} for the places the graph names in its problems, with the same path words as the graph.

    What is taken out for a problem: the item of a join's `from:` it names, the join's `from:` (or old `ingredients`) as a whole, a tier written
    in the old form, a named place (also for a problem at its `from:`), a tier-1 step of a join, and the whole plot for a problem at one of its keys."""
    places: dict = {}

    def mapping(path: str, container: dict) -> None:
        for key in container:
            places[f"{path}.{key}" if path else str(key)] = (container, key)

    def named(path: str, body: Any) -> None:
        if not isinstance(body, dict):
            return
        for tier in NAMED_TIERS:
            places[f"{path}.{tier}"] = (body, tier)
            held = body.get(tier)
            if isinstance(held, dict):
                for name in held:
                    places[f"{path}.{tier}.{name}"] = (held, name)
                    places[f"{path}.{tier}.{name}.from"] = (held, name)

    for section in SCHEMA_SECTIONS:
        places[section] = (raw, section)
        if isinstance(raw.get(section), dict):
            mapping(section, raw[section])
            for sid, body in raw[section].items():
                named(f"{section}.{sid}", body)
    places[METADATA_SCHEMA] = (raw, METADATA_SCHEMA)
    named(METADATA_SCHEMA, raw.get(METADATA_SCHEMA))
    places["joins"] = (raw, "joins")
    joins = raw.get("joins")
    if isinstance(joins, dict):
        mapping("joins", joins)
        for jid, body in joins.items():
            if not isinstance(body, dict):
                continue
            named(f"joins.{jid}", body)
            for key in ("from", "ingredients"):
                places[f"joins.{jid}.{key}"] = (body, key)
            if isinstance(body.get("from"), list):
                for number in range(1, len(body["from"]) + 1):
                    places[f"joins.{jid}.from[{number}]"] = (body["from"], number - 1)
            tier1 = body.get("tier1")
            steps = tier1.get("steps") if isinstance(tier1, dict) else None
            if isinstance(steps, list):
                for number in range(1, len(steps) + 1):
                    places[f"joins.{jid}.tier1.steps[{number}]"] = (steps, number - 1)
    places["analysis_groups"] = (raw, "analysis_groups")
    groups = raw.get("analysis_groups")
    if isinstance(groups, dict):
        mapping("analysis_groups", groups)
        for gid, group in groups.items():
            if isinstance(group, dict) and isinstance(group.get("plots"), dict):
                plots = group["plots"]
                mapping(f"analysis_groups.{gid}.plots", plots)
                for pid in plots:
                    for key in _PLOT_KEYS_LEFT_OUT_WHOLE:
                        places[f"analysis_groups.{gid}.plots.{pid}.{key}"] = (plots, pid)
    return places


def _take_out(places: list) -> None:
    """Take the named places out of the copy: a mapping entry is deleted; list items go from the last to the first so the numbers hold."""
    lists: dict = {}
    for container, key in places:
        if isinstance(container, list):
            lists.setdefault(id(container), (container, set()))[1].add(key)
        elif isinstance(container, dict) and key in container:
            del container[key]
    for container, indexes in lists.values():
        for index in sorted(indexes, reverse=True):
            del container[index]


_MARK = "\x00INC\x00"


class _CapLoader(NoShortcutLoader):
    """YAML loader that keeps an `!include` as the marked name of its file instead of reading the file."""


_CapLoader.add_constructor("!include", lambda loader, node: f"{_MARK}{loader.construct_scalar(node)}")


def _tree_with_include_names(path: str) -> Any:
    """The YAML of the file as written, `!include` not followed; None when it cannot be read."""
    try:
        return yaml.load(Path(path).read_text(encoding="utf-8"), Loader=_CapLoader)  # noqa: S506 - controlled loader
    except Exception:
        return None


@dataclass(frozen=True)
class RecipeFiles:
    """The master file of a recipe read once: its tree with the `!include` names, and the `sibling_map` of it."""
    tree: Any
    ctx_map: dict


def recipe_files(path: str, structure: RecipeStructure) -> RecipeFiles:
    """Read the file at `path` once, for a caller that traces many plots and places of it."""
    tree = _tree_with_include_names(path)
    return RecipeFiles(tree, sibling_map(path, structure, tree))


def sibling_map(data_analysis_recipe_path_str: str, structure: RecipeStructure, tree: Any = None) -> dict:
    """Parse a master data analysis recipe WITHOUT resolving !include, then build a map:
      rel_path → {role, tier, schema_id, schema_type, siblings: {input_fields, tier1, tier2}, ingredients}

    A table or a join writes its tier 1 as its own key (D-0250); a tier 1 that is an !include has its file registered (role "wrangling"
    for a table, "join" for a join, `tier` "tier1"). A named T2 or T3 (under `tier2:` or `tier3:` of its table) is registered with role
    "place", `tier` "tier2" or "tier3", `schema_id` its own id and `table` the id of its table: by the file of the whole place or of its
    steps when it is an !include, else by its id. A plot entry is the plot itself (D-0252): written inline it is registered by its id,
    written as `!include` its file is registered too.

    The `!include` tags are read as the names of their files (`_tree_with_include_names`), not followed: this is where the FILE of each element comes from. The ingredients of a join come
    from `structure` (the recipe graph); this reader keeps no second description of them.
    `tree`: the file already read that way (`recipe_files`); else it is read here.
    """
    tree = _tree_with_include_names(data_analysis_recipe_path_str) if tree is None else tree
    if not isinstance(tree, dict):
        return {}

    ctx: dict = {}

    def _inc(val):
        if isinstance(val, str) and val.startswith(_MARK):
            return val[len(_MARK):]
        return None

    def _slot(block: dict, key: str):
        """Return the value for a data analysis recipe key as either:
          - a rel_path string  (when value is an !include marker)
          - {"inline": <val>}  (when value is defined inline and non-empty)
          - None               (key absent or empty list/None)
        This means the context map captures BOTH file-linked and inline content.
        """
        raw = block.get(key)
        inc_rel = _inc(raw)
        if inc_rel:
            return inc_rel           # file-linked — a rel_path string
        # Inline: non-None, non-empty list, non-empty dict
        if raw is not None and raw != [] and raw != {}:
            return {"inline": raw}   # inline content — a dict sentinel
        return None

    def _register(section_type: str, schema_id: str, block: dict,
                  ingredients: list | None = None):
        if not isinstance(block, dict):
            return
        inp = _slot(block, "input_fields")
        tier1 = _slot(block, "tier1")
        tier2 = _slot(block, "tier2")
        sib = {"input_fields": inp, "tier1": tier1, "tier2": tier2}
        ings = ingredients or []

        is_join_step = section_type == "joins"
        wrn_role = "join" if is_join_step else "wrangling"

        def _reg_if_file(slot_val, role, tier=None):
            if isinstance(slot_val, str):
                entry = {"role": role, "schema_id": schema_id,
                         "schema_type": section_type, "siblings": sib,
                         "ingredients": ings}
                if tier:
                    entry["tier"] = tier
                ctx[slot_val] = entry

        _reg_if_file(inp, "input_fields")
        _reg_if_file(tier1, wrn_role, "tier1")

        # For inline data analysis recipes (no !include files) register the schema_id itself as
        # a navigable key so TubeMap clicks can find this entry via ctx_map lookup.
        # Only add if no file-path key was registered for this schema (avoids duplicate).
        if schema_id not in ctx:
            ctx[schema_id] = {"role": wrn_role, "schema_id": schema_id,
                              "schema_type": section_type, "siblings": sib,
                              "ingredients": ings}

        # The named places of the table (D-1455, D-1470): the whole place, or its steps, may be an !include
        for tier in NAMED_TIERS:
            held = block.get(tier)
            if not isinstance(held, dict):
                continue
            for place_id, place in held.items():
                entry = {"role": "place", "tier": tier, "schema_id": place_id, "table": schema_id,
                         "schema_type": section_type, "siblings": sib, "ingredients": []}
                place_rel = _inc(place)
                steps_rel = _inc(place.get("steps")) if isinstance(place, dict) else None
                for rel in (place_rel, steps_rel):
                    if rel:
                        ctx[rel] = entry
                if place_id not in ctx:
                    ctx[place_id] = entry

    for section in ("data_schemas", "additional_datasets_schemas"):
        for sid, sdict in (tree.get(section) or {}).items():
            _register(section, sid, sdict)

    meta = tree.get("metadata_schema")
    if isinstance(meta, dict):
        _register("metadata_schema", "metadata_schema", meta)

    for aid, adict in (tree.get("joins") or {}).items():
        _register("joins", aid, adict, ingredients=structure.ingredients(aid))

    # analysis_groups → plots: each plot entry is the plot (inline, or the whole entry in its own file)
    for group_id, group_spec in (tree.get("analysis_groups") or {}).items():
        if not isinstance(group_spec, dict):
            continue
        for plot_id, plot_entry in (group_spec.get("plots") or {}).items():
            entry_rel = _inc(plot_entry)
            if entry_rel is None and not isinstance(plot_entry, dict):
                continue
            plot_ctx = {
                "role": "plot_spec",
                "schema_id": plot_id,
                "schema_type": "plots",
                "group_id": group_id,
                "siblings": {"input_fields": None, "tier1": None, "tier2": None},
                "ingredients": [],
            }
            if entry_rel:
                ctx[entry_rel] = plot_ctx
            # Always register by plot_id so inline plots are navigable from TubeMap
            if plot_id not in ctx:
                ctx[plot_id] = plot_ctx

    return ctx


def build_plot_lineage(plot_id: str, data_analysis_recipe_path: str, structure: Optional[RecipeStructure] = None,
                       files: Optional[RecipeFiles] = None) -> list[dict]:
    """Backward trace from a plot spec to its T1 data roots.

    str, str → list[dict]

    Returns an ordered list of step dicts representing the data pipeline
    from raw sources through T1 wrangling, assembly (join), the named T2 and T3 the plot reads
    by its `from:` (D-1425; each a "wrangling" step with the place id), to the plot spec leaf.
    Audit overlay nodes are appended by the caller (export_handlers.py).

    Step dict shape:
        {
          "step":      int,   # 1-based position in the chain
          "type":      str,   # "data_source" | "wrangling" | "join" | "plot_spec"
          "schema_id": str,   # ingredient / join / named place / plot id
          "label":     str,   # human-readable label from data analysis recipe, else schema_id
          "rel":       str,   # include rel_path (empty if N/A; always empty for a data source: the recipe names no data file, D-0967)
        }

    Returns [] if plot_id is not found in any analysis_group.
    `structure` and `files`: the `recipe_structure_of_file` and the `recipe_files` of the same file, made once by a caller that traces many plots; else made here.
    ADR-074.
    """
    data_analysis_recipe_dir = Path(data_analysis_recipe_path).parent

    tree = files.tree if files is not None else _tree_with_include_names(data_analysis_recipe_path)
    if not isinstance(tree, dict):
        return []

    def _rel_path(val) -> str | None:
        if isinstance(val, str) and val.startswith(_MARK):
            return val[len(_MARK):]
        return None

    # ── Locate the plot: its label comes from its entry (inline or in its own file); the table it reads comes from the recipe graph ──
    plot_label: str = plot_id
    found = False

    for _gid, group_spec in (tree.get("analysis_groups") or {}).items():
        if not isinstance(group_spec, dict):
            continue
        plots = group_spec.get("plots") or {}
        if plot_id not in plots:
            continue
        found = True
        plot_entry = plots[plot_id]
        # The entry is the plot's content (D-0237): inline, or the whole entry in its own file (`p: !include plots/p.yaml`)
        entry_rel = _rel_path(plot_entry)
        if entry_rel:
            try:
                plot_entry = yaml.load((data_analysis_recipe_dir / entry_rel).read_text(encoding="utf-8"),
                                       Loader=_CapLoader)  # noqa: S506
            except Exception:
                plot_entry = None
        if not isinstance(plot_entry, dict):
            break
        plot_label = plot_entry.get("ui_label", plot_id)
        break

    if not found:
        return []

    # ── Trace backward: the tables come from the recipe graph, the files from the sibling map ──────────────────
    if structure is None:
        structure = recipe_structure_of_file(data_analysis_recipe_path)
    if files is None:
        files = recipe_files(data_analysis_recipe_path, structure)
    steps = _chain_steps(structure, structure.from_of(plot_id), files.ctx_map)
    steps.append({"step": len(steps) + 1, "type": "plot_spec", "schema_id": plot_id, "label": plot_label, "rel": ""})
    return steps


def build_place_lineage(node_id: str, data_analysis_recipe_path: str, structure: Optional[RecipeStructure] = None,
                        files: Optional[RecipeFiles] = None) -> list[dict]:
    """The same backward trace as `build_plot_lineage`, ending at the place `node_id` (`T1:<table>`, `T2:<id>`, `T3:<id>`, `PS:<id>`) and with no plot at its end: for a place that no plot reads
    (the export draws every place of the recipe, FROM-EXPORT-FIX point 6). [] when the node is not a place of the graph."""
    if structure is None:
        structure = recipe_structure_of_file(data_analysis_recipe_path)
    if structure.graph is None or not structure.graph.has_node(node_id) or structure.graph.node(node_id).kind not in recipe_tiers.PLACE_KINDS:
        return []
    if files is None:
        files = recipe_files(data_analysis_recipe_path, structure)
    return _chain_steps(structure, node_id, files.ctx_map)


def _chain_steps(structure: RecipeStructure, read_node: Optional[str], ctx_map: dict) -> list[dict]:
    """The steps from the data sources through the wrangling and the join of the table, then each named place down to `read_node` (the step dict shape of `build_plot_lineage`)."""
    found = structure.graph.node(read_node) if structure.graph is not None and read_node is not None and structure.graph.has_node(read_node) else None
    target_dataset = (found.table or found.name) if found is not None else None      # a T1 node is its own table
    steps: list[dict] = []

    def _step(type_: str, schema_id: str, label: str, rel: str = "") -> dict:
        return {
            "step": len(steps) + 1,
            "type": type_,
            "schema_id": schema_id,
            "label": label,
            "rel": rel,
        }

    def _wrangling_label(sid: str) -> str:
        """`<id> / wrangling`: the tier 1 of a table. A named T2 or T3 is a node of its own (D-1455), so no note of a tier 2 is needed here."""
        return f"{sid} / wrangling"

    def _place_steps() -> list:
        """The named places between the table and the plot, from the table down: [] when the plot reads the table itself."""
        chain = []
        node = read_node
        while node is not None and structure.graph.node(node).kind in recipe_tiers.NAMED_KINDS:
            chain.append(structure.graph.node(node))
            parents = structure.graph.parents(node)
            node = parents[0] if parents else None
        return list(reversed(chain))

    def _place_label(node) -> str:
        """`<id> / T2: <ui_label>` (or T3), the place's readable name from the recipe (D-1451); the place "steps for this plot" the audit made is `<id> / <ui_label>` (its name says what it is)."""
        label = structure.graph.place_entry(node.id).get("ui_label")
        if node.kind == recipe_tiers.PLOT_STEPS:
            return f"{node.name} / {label or AUDIT_PLACE_LABEL}"
        return f"{node.name} / {node.kind}: {label}" if label else f"{node.name} / {node.kind}"

    def _place_rel(place_id: str) -> str:
        return next((r for r, e in ctx_map.items() if e.get("role") == "place" and e.get("schema_id") == place_id and r != place_id), "")

    def _tier1_node(sid: str, role: str):
        """The node of the tier 1 of a table (role "wrangling") or a join (role "join"): its include file, else the id
        (written inline). Never the node of the tier 2: a join reads the tier 1 of its ingredients."""
        return next(
            (r for r, e in ctx_map.items()
             if e.get("schema_id") == sid and e.get("role") == role and e.get("tier") != "tier2"),
            None,
        )

    if target_dataset:
        # a join (the engine's order: its ingredients as written), else a table read directly
        if structure.graph.node(f"T1:{target_dataset}").collection_kind == "join":
            join_rel = _tier1_node(target_dataset, "join")
            for ing_id in structure.ingredients(target_dataset):
                steps.append(_step("data_source", ing_id, ing_id))      # W5: a recipe names no data file (D-0967), so a data source has no rel
                wrn_rel = _tier1_node(ing_id, "wrangling")
                if wrn_rel:
                    steps.append(_step("wrangling", ing_id,
                                       _wrangling_label(ing_id), wrn_rel))
            steps.append(_step("join", target_dataset, target_dataset, join_rel))

        else:
            # Direct data schema, no assembly layer: its wrangling node holds its T1 and its T2 (issue #77)
            steps.append(_step("data_source", target_dataset, target_dataset))
            wrn_rel = _tier1_node(target_dataset, "wrangling")
            if wrn_rel:
                steps.append(_step("wrangling", target_dataset,
                                   _wrangling_label(target_dataset), wrn_rel))

        for node in _place_steps():
            steps.append(_step("wrangling", node.name, _place_label(node), _place_rel(node.name)))
    return steps

