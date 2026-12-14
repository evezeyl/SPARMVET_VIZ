"""libs/blueprint_arch/src/blueprint_arch/data_analysis_recipe_navigator.py
Pure data analysis recipe introspection engine (ADR-045).

Public API
----------
include_paths(raw_text)
    Every `!include` target of a recipe text, quoted or not, each once, in the order of the file.

recipe_structure(raw)  /  recipe_structure_of_file(path)  /  build_plot_lineage(plot_id, path)
    Moved to `utils.recipe_structure` (BP-S21a, D-1136; HOME's export uses them). The functions below take the structure from
    there and keep only what the graph does not know: the file of each element (`!include`), its role and its label.

build_sibling_map(data_analysis_recipe_path_str)
    Parse a master data analysis recipe WITHOUT resolving !include, then build:
    rel_path → {role, tier, schema_id, schema_type, siblings, ingredients}
    (`tier` is "tier1" or "tier2" for the file of one tier of a table or a join)

build_schema_registry(data_analysis_recipe_path_str, includes_map)
    Build a complete schema-level structural index:
    schema_id → {schema_type, input_fields, tier1, tier2, ...}

build_lineage_chain(selected_rel, ctx_map, target_ds_override=None)
    Construct an ordered list of components for the Lineage Rail.

load_fields_file(abs_path)
    Read a standalone fields YAML file, auto-unwrapping wrapper keys.

resolve_fields_for_schema(schema_id, ctx_map, inc_map, _stack=None)
    Walk ctx_map to find the output fields for schema_id (cycle-safe).

get_plot_ids_in_group(group_id, data_analysis_recipe_path)
    Forward trace: all plot IDs declared under analysis_groups[group_id].
    Used by export scope resolution (ADR-074).

generate_branch_plan(master_path, schema_id, role, new_id)
    Plan a node-level lineage bifurcation: shared upstream by !include reuse,
    divergent downstream as new empty fragment files wired into the master.
    Used by the Blueprint Architect Branch Node feature (BP-BRANCH-NODE-1,
    ADR-082 Q3). Replaces the legacy append-into-data-analysis-recipe Visual Fork.

Constraints (Two-Category Law — ADR-045)
-----------------------------------------
- Zero Shiny dependency: no import of shiny, reactive, render, or ui.
- Importable from headless scripts, test suites, and CLI tools without
  triggering any Shiny registration side-effects.
- All the functions are pure (no global mutable state).

Where the structure comes from (ADR-099 point 16(d), D-0031): the recipe is read ONCE into the recipe graph, and the ingredients of a
join and the table a plot reads are asked of it. This module keeps no second description of the structure. What the graph cannot
draw (an ingredient that is no table, a plot with no table, a cycle of joins, a repeated id) does not stop Blueprint: it is left out
of the structure, listed in `RecipeStructure.left_out` with its place and why, and the rest still opens (Blueprint reports and never
crashes, D-0029). `build_lineage_chain` and `resolve_fields_for_schema` work on the map of `build_sibling_map` only (they are given no
recipe and no graph), so their structure comes in through the `ingredients` of that map.
"""

from __future__ import annotations

# @deps
# provides: function:include_paths (every !include target of a recipe text, quoted or not), function:build_sibling_map (optional structure argument: the caller loads the recipe once for several calls; entry keys: role; tier = tier1 or tier2 for a tier file (new); schema_id; schema_type; siblings = input_fields/tier1/tier2 with no wrangling and no output_fields; ingredients; a plot entry is the plot itself, D-0250 D-0252), function:build_lineage_chain, function:build_schema_registry, function:load_fields_file, function:resolve_fields_for_schema, function:get_plot_ids_in_group, function:generate_branch_plan (BP-BRANCH-NODE-1 — replaces generate_fork_yaml)
# consumes: libs/utils/src/utils/portable_names.py (slug_problem: the id of a new branch is what the recipe check accepts), libs/utils/src/utils/recipe_tiers.py, libs/utils/src/utils/recipe_structure.py (RecipeStructure, recipe_structure_of_file, sibling_map)
# consumed_by: app/handlers/blueprint_handlers.py, app/handlers/home_theater.py, app/handlers/export_handlers.py, libs/blueprint_arch/src/blueprint_arch/blueprint_mapper.py
# doc: .claude/knowledge/architecture_decisions.md#ADR-045, .claude/knowledge/architecture_decisions.md#ADR-074
# @end_deps

import re
from pathlib import Path
from typing import Optional

import yaml

from utils import portable_names
from utils.example_data import example_data_file_of, with_table_added
from utils.recipe_structure import RecipeStructure, recipe_structure_of_file, sibling_map
from utils.recipe_tiers import SCHEMA_SECTIONS

# ── Public API ────────────────────────────────────────────────────────────────

def include_paths(raw_text: str) -> list[str]:
    """Every `!include` target of a recipe text, each once, in the order of the file.

    WHY it reads the YAML and does not scan the text: the recipe writer leaves a plain path unquoted (`mlst_bar: !include
    d/plots/MLST_counts_bar.yaml`) and the author may quote it; a scan for quotes found the quoted ones only, so a plot node
    found no file and Blueprint opened it as "0 steps". Raises yaml.YAMLError for a text that is not YAML.
    """
    found: list[str] = []

    class _Loader(yaml.SafeLoader):
        pass

    _Loader.add_constructor("!include", lambda loader, node: found.append(loader.construct_scalar(node)) or "")
    yaml.load(raw_text, Loader=_Loader)  # noqa: S506 - the loader is the safe loader with one tag that only records the path
    return list(dict.fromkeys(found))


def build_sibling_map(data_analysis_recipe_path_str: str, structure: Optional[RecipeStructure] = None) -> dict:
    """The sibling map of a recipe file (see `utils.recipe_structure.sibling_map`); the structure it holds (the ingredients of a join) is the recipe graph's.

    `structure`: the `recipe_structure_of_file` of the SAME file, built by the caller once when several calls read the same recipe
    (the file is then loaded once). Not given: it is built here. Never cached by name: the caller owns the object and its freshness."""
    if structure is None:
        structure = recipe_structure_of_file(data_analysis_recipe_path_str)
    return sibling_map(data_analysis_recipe_path_str, structure)


def build_lineage_chain(selected_rel: str, ctx_map: dict, target_ds_override: str | None = None) -> list[dict]:
    """
    Constructs an ordered list of components for the Lineage Rail.
    Strategy:
    1. From the selected node, walk *backward* to the earliest ancestor.
    2. Then walk *forward*.
    target_ds_override: optional ID to trigger plot ancestry lookup.

    A join reads the tier 1 of its ingredients (a table's tier 2 runs only where a plot reads the table directly), so the
    chain of a join lists the tier 1 of its ingredients, never their tier 2.
    """
    if selected_rel not in ctx_map:
        return []

    def _node(rel: str, is_active: bool) -> dict:
        e = ctx_map[rel]
        return {
            "rel": rel,
            "schema_id": e.get("schema_id", rel),
            "role": e.get("role", "unknown"),
            # the tier 2 file of a table or a join has the id of its table: the rail tells the two files apart
            "label": e.get("schema_id", rel) + (" (tier 2)" if e.get("tier") == "tier2" else ""),
            "is_active": is_active,
        }

    # Build lookup indexes for fast traversal
    # schema_id → list of rels for that schema_id (different roles)
    by_schema: dict[str, list[str]] = {}
    for rel, e in ctx_map.items():
        sid = e.get("schema_id", "")
        by_schema.setdefault(sid, []).append(rel)

    # the join of each schema id (the last one registered: the id itself when the join is written inline or has files)
    join_rels: dict[str, str] = {
        e["schema_id"]: rel
        for rel, e in ctx_map.items()
        if e.get("role") == "join"
    }

    # The plot entries of ctx_map do not carry `target_dataset` (it is inside the entry), so the chain of a plot
    # needs `target_ds_override` and stops at the plot without it.

    entry = ctx_map[selected_rel]
    role = entry.get("role", "unknown")
    schema_id = entry.get("schema_id", "")
    sib = entry.get("siblings", {})

    chain: list[dict] = []

    if role == "plot_spec":
        # Chain: [Ancestors..., plot(active)]
        target_ds = target_ds_override
        if target_ds:
            # Recursively find the "best" anchor/assembly node for this target
            origin_rels = by_schema.get(target_ds, [])
            priority = ["join", "wrangling", "input_fields"]
            best_origin = None
            for p in priority:
                match = [r for r in origin_rels
                         if ctx_map[r]["role"] == p and ctx_map[r].get("tier") != "tier2"]
                if match:
                    best_origin = match[0]
                    break

            if best_origin:
                origin_chain = build_lineage_chain(best_origin, ctx_map)
                for node in origin_chain:
                    node["is_active"] = False
                    chain.append(node)

        chain.append(_node(selected_rel, True))

    elif role == "join":
        # Chain: [ingredient_wranglings..., join tier 1, join tier 2]
        for ing_id in entry.get("ingredients", []):
            ing_rels = by_schema.get(ing_id, [])
            # Prefer the wrangling file for each ingredient: its tier 1 (a join never reads an ingredient's tier 2)
            wrn_rels = [r for r in ing_rels if ctx_map[r]["role"] == "wrangling"
                        and ctx_map[r].get("tier") != "tier2"]
            for r in (wrn_rels or ing_rels[:1]):
                chain.append(_node(r, r == selected_rel))
        own = [r for r in (sib.get("tier1"), sib.get("tier2")) if isinstance(r, str) and r in ctx_map]
        if selected_rel in own:
            for r in own:
                chain.append(_node(r, r == selected_rel))
        else:
            chain.append(_node(selected_rel, True))

    else:
        # input_fields or wrangling
        # Chain: [input_fields, tier 1, tier 2, ?join]
        inp_rel = sib.get("input_fields")
        wrn_rels = [r for r in (sib.get("tier1"), sib.get("tier2")) if isinstance(r, str) and r in ctx_map]

        if isinstance(inp_rel, str) and inp_rel in ctx_map:
            chain.append(_node(inp_rel, inp_rel == selected_rel))
        for wrn_rel in wrn_rels:
            chain.append(_node(wrn_rel, wrn_rel == selected_rel))

        # Check if this schema_id is an ingredient in any join
        for join_sid, join_rel in join_rels.items():
            asm_entry = ctx_map[join_rel]
            if schema_id in asm_entry.get("ingredients", []):
                chain.append(_node(join_rel, False))
                # show first join only (branching handled by Rail UI)
                break

        if not chain:
            chain = [_node(selected_rel, True)]

    # Deduplicate while preserving order
    seen: set[str] = set()
    deduped = []
    for node in chain:
        if node["rel"] not in seen:
            seen.add(node["rel"])
            deduped.append(node)

    return deduped


def build_schema_registry(data_analysis_recipe_path_str: str,
                           includes_map: dict, structure: Optional[RecipeStructure] = None) -> dict:
    """Build a complete schema-level structural index of a data analysis recipe.

    Unlike build_sibling_map (which indexes *file paths*), this maps:
      schema_id → {
        "schema_type": str,
        "input_fields":  str | {"inline": val} | None,
        "tier1":         str | {"inline": val} | None,
        "tier2":         str | {"inline": val} | None,
        "ingredients":   list[str],        # join only
        "target_dataset": str | None,      # plot only: the table the plot reads, from the recipe graph
        "group_id":      str | None,       # plot only
        "source":        dict | None,      # raw data source block
      }

    Both !include references (stored as rel_path strings) and inline content
    (stored as {"inline": <value>}) are captured, giving a complete structural
    view of the data analysis recipe regardless of how authors have factored their YAML.

    The ingredients of a join and the table of a plot come from the recipe graph, which reads the whole recipe with its fragments (a plot
    written in its own file included). `includes_map` is no longer read: it was how this function found the file of a plot to read its
    target; the callers still pass it (the handlers are not changed by this step). A plot with no valid table (its file is missing, it
    names no table or an unknown one) has `target_dataset` None and is listed in the structure's `left_out`, never an error.

    `structure`: the `recipe_structure_of_file` of the same file when the caller already built it (one load for several calls); else built here.
    """
    class _CapLoader(yaml.SafeLoader):
        pass

    _MARK = "\x00INC\x00"

    def _capture(loader, node):
        return f"{_MARK}{loader.construct_scalar(node)}"

    _CapLoader.add_constructor("!include", _capture)

    try:
        raw = Path(data_analysis_recipe_path_str).read_text(encoding="utf-8")
        tree = yaml.load(raw, Loader=_CapLoader)  # noqa: S506
    except Exception:
        return {}

    if not isinstance(tree, dict):
        return {}

    if structure is None:
        structure = recipe_structure_of_file(data_analysis_recipe_path_str)

    def _slot(val):
        """Convert a raw block value to either a rel_path, {"inline":<v>}, or None."""
        if val is None:
            return None
        if isinstance(val, str) and val.startswith(_MARK):
            return val[len(_MARK):]
        if val == [] or val == {}:
            return None
        return {"inline": val}

    reg: dict = {}

    def _add(schema_id, schema_type, block, group_id=None):
        if not isinstance(block, dict):
            return
        entry = {
            "schema_type":   schema_type,
            "input_fields":  _slot(block.get("input_fields")),
            "tier1":         _slot(block.get("tier1")),
            "tier2":         _slot(block.get("tier2")),
            "ingredients":   structure.ingredients(schema_id) if schema_type == "joins" else [],
            "target_dataset": None,
            "group_id":      group_id,
            "source":        block.get("source") if not isinstance(
                block.get("source"), str) else None,
        }
        reg[schema_id] = entry

    for section in SCHEMA_SECTIONS:
        for sid, sdict in (tree.get(section) or {}).items():
            _add(sid, section, sdict)

    meta = tree.get("metadata_schema")
    if isinstance(meta, dict):
        _add("metadata_schema", "metadata_schema", meta)

    for aid, adict in (tree.get("joins") or {}).items():
        _add(aid, "joins", adict)

    for group_id, group_spec in (tree.get("analysis_groups") or {}).items():
        if not isinstance(group_spec, dict):
            continue
        for plot_id, plot_entry in (group_spec.get("plots") or {}).items():
            if not (isinstance(plot_entry, dict) or _slot(plot_entry) is not None):
                continue
            reg[plot_id] = {
                "schema_type":    "plots",
                "input_fields":   None,   # resolved from target_dataset at display time
                "tier1":          None,
                "tier2":          None,
                "ingredients":    [],
                "target_dataset": structure.target_of(plot_id),
                "group_id":       group_id,
                "source":         None,
            }

    return reg


def load_fields_file(abs_path: Path) -> dict | list:
    """Read a standalone fields YAML file.
    Unwraps a single redundant `input_fields` wrapper key to mirror ConfigManager's
    ADR-014 auto-unnesting behaviour. `output_fields` is not a key of a recipe any more.
    """
    try:
        content = yaml.safe_load(abs_path.read_text(encoding="utf-8")) or {}
    except Exception:
        return {}
    if isinstance(content, dict) and len(content) == 1:
        key = next(iter(content))
        if key == "input_fields":
            return content[key]
    return content


def resolve_fields_for_schema(schema_id: str, ctx_map: dict, inc_map: dict,
                               _stack: set | None = None) -> dict:
    """Walk ctx_map to find the fields of schema_id.

    Priority:
      1. input_fields file (file-linked via !include)
      2. transparent join — merge the fields of the ingredients
      3. inline input_fields from siblings sentinel

    Recipe format 1 has no `output_fields`: what a join publishes is its last step, so the fields of a join are those
    of its ingredients here (the columns the steps add or drop are not computed).

    Returns an ADR-041 Rich Dict: {slug: {type, ...}} or empty dict.
    Cycle guard via _stack prevents infinite recursion.
    """
    if _stack is None:
        _stack = set()
    if schema_id in _stack:
        return {}
    _stack = _stack | {schema_id}  # immutable copy so siblings don't share state

    rels = [r for r, e in ctx_map.items() if e.get("schema_id") == schema_id]

    # Pass 1: input_fields file
    for r in rels:
        if ctx_map[r].get("role") == "input_fields":
            ap = inc_map.get(r)
            if ap:
                f = load_fields_file(Path(ap))
                if f:
                    return f if isinstance(f, dict) else {}
            break

    # Pass 2: transparent join — merge ingredients' fields
    for r in rels:
        if ctx_map[r].get("role") == "join":
            combined: dict = {}
            for ing_id in ctx_map[r].get("ingredients", []):
                combined.update(
                    resolve_fields_for_schema(ing_id, ctx_map, inc_map, _stack))
            if combined:
                return combined

    # Pass 3: inline input_fields from siblings sentinel
    for r in rels:
        sib = ctx_map[r].get("siblings", {})
        in_slot = sib.get("input_fields")
        if isinstance(in_slot, dict) and "inline" in in_slot:
            inline_val = in_slot["inline"]
            if isinstance(inline_val, dict) and inline_val:
                return inline_val

    return {}


# ── ADR-074 export / scope helpers ────────────────────────────────────────────

def get_plot_ids_in_group(group_id: str, data_analysis_recipe_path: str) -> list[str]:
    """Return all plot IDs declared under analysis_groups[group_id].

    str, str → list[str]

    Forward trace used by export scope resolution and test discovery.
    Returns [] when group_id is absent or the data analysis recipe cannot be parsed.
    ADR-074.
    """
    class _CapLoader(yaml.SafeLoader):
        pass

    # Capture !include values as plain strings — we only need the plot key names.
    _CapLoader.add_constructor("!include", lambda l, n: l.construct_scalar(n))

    try:
        raw = Path(data_analysis_recipe_path).read_text(encoding="utf-8")
        tree = yaml.load(raw, Loader=_CapLoader)  # noqa: S506
    except Exception:
        return []

    if not isinstance(tree, dict):
        return []

    group_spec = (tree.get("analysis_groups") or {}).get(group_id)
    if not isinstance(group_spec, dict):
        return []

    plots = group_spec.get("plots") or {}
    return list(plots.keys()) if isinstance(plots, dict) else []


# ── BP-BRANCH-NODE-1: node-level lineage bifurcation (ADR-082 Q3) ───────────────

_INC_MARK = "\x00INC\x00"


def _load_captured(raw: str):
    """Load YAML capturing every !include target as a marked string (non-resolving)."""
    class _CapLoader(yaml.SafeLoader):
        pass

    def _capture(loader, node):
        return f"{_INC_MARK}{loader.construct_scalar(node)}"

    _CapLoader.add_constructor("!include", _capture)
    return yaml.load(raw, Loader=_CapLoader)  # noqa: S506 – controlled loader


def _inc_path(val):
    """Return the !include rel-path if val is a captured marker, else None."""
    if isinstance(val, str) and val.startswith(_INC_MARK):
        return val[len(_INC_MARK):]
    return None


def _render_block_key(key: str, value, indent: int) -> str:
    """yaml.dump {key: value} and re-indent every line by `indent` spaces."""
    pad = " " * indent
    dumped = yaml.safe_dump(
        {key: value}, default_flow_style=False, sort_keys=False, allow_unicode=True
    ).rstrip("\n")
    return "\n".join((pad + line) if line else line for line in dumped.split("\n"))


def _key_line(line: str) -> str:
    """The line without a comment after its key (`joins:  # why` gives `joins:`): a note of the author must not hide the key."""
    return re.sub(r":\s+#.*$", ":", line.rstrip())


def _insert_after_top_level_anchor(raw: str, anchor: str, block_text: str) -> str | None:
    """Insert block_text immediately after a top-level key line `anchor` (col 0)."""
    lines = raw.split("\n")
    for i, line in enumerate(lines):
        if _key_line(line) == anchor and not line.startswith((" ", "\t")):
            return "\n".join(lines[:i + 1] + block_text.split("\n") + lines[i + 1:])
    return None


def _line_key(line: str) -> str | None:
    """The mapping key a line `<key>:` holds, as YAML reads it (plain, 'single' or "double" quoted), else None.

    A group id is free text (D-1305): one that YAML must quote (`#tag`, `yes`, `123`, `- x`) is written quoted, so a match on the text `<id>:` would miss it.
    The key is compared as text (`yes` read as a boolean by YAML 1.1 is still the group `yes` when it is quoted, as the app writes it)."""
    text = _key_line(line).strip()
    if not text.endswith(":"):
        return None
    try:
        parsed = yaml.safe_load(text)
    except yaml.YAMLError:
        return None
    if isinstance(parsed, dict) and len(parsed) == 1 and next(iter(parsed.values())) is None:
        return str(next(iter(parsed)))
    return None


def _insert_into_group_plots(raw: str, group_id: str, block_text: str) -> str | None:
    """Insert block_text after the `plots:` line nested under the group `group_id` (indent 2), whatever way YAML writes its key."""
    lines = raw.split("\n")
    in_group = False
    for i, line in enumerate(lines):
        stripped = _key_line(line).strip()
        indent2 = line.startswith("  ") and not line.startswith("   ")
        # group header at indent 2
        if indent2 and _line_key(line) == group_id:
            in_group = True
            continue
        if in_group:
            # a new indent-2 sibling ends the group before we found plots:
            if indent2 and stripped.endswith(":"):
                if stripped != "plots:":
                    return None
            if stripped == "plots:":
                return "\n".join(lines[:i + 1] + block_text.split("\n") + lines[i + 1:])
    return None


# The new, empty tier file of a branch: a tier is a mapping with its steps (D-0250); a flat list is refused by the format and by
# the engine. Tier 2 is not written: an absent tier 2 means the table of tier 2 equals the table of tier 1.
_EMPTY_TIER = "steps: []\n"


def _branch_label(source: dict, new_id: str) -> str:
    """The label of a branch: the label of what it branches from, else the new id in words, marked "(branch)"."""
    return f"{source.get('ui_label') or new_id.replace('_', ' ').title()} (branch)"


def _plot_branch_label(entry: dict, new_id: str) -> str:
    """The `ui_label` of a branched plot: the label of the plot it branches from, marked "(branch)"."""
    return f"{entry.get('ui_label') or new_id.replace('_', ' ').title()} (branch)"


def _branch_error(msg: str) -> dict:
    return {"ok": False, "error": msg, "summary": "",
            "new_master_text": "", "fragments": []}


def generate_branch_plan(
    master_path: str,
    schema_id: str,
    role: str,
    new_id: str,
) -> dict:
    """Plan a node-level lineage bifurcation (ADR-082 Q3 / BP-BRANCH-NODE-1).

    Splits one lineage in two AT the selected node: everything upstream stays
    SHARED (reused by the same !include reference, or copied inline for small
    mappings like source/ingredients), and the divergent downstream is written
    as NEW empty fragment files wired into the master via fresh !include keys.
    This is the Bifurcation Point Rule (rules_data_engine.md) made interactive —
    the canonical example is Summary / Summary_quality (shared input_fields,
    divergent wrangling).

    What is written is recipe format 1: no `output_fields` key (the published
    columns are the last step of a join's tier 1), a `ui_label` on the new schema
    or join, a `ui_label` on the new plot, and a tier as its own key, a mapping
    with `steps` (D-0250), never a flat list.

    Returns:
      {
        "ok": bool,
        "error": str,                # populated when ok is False
        "summary": str,              # human description for a notification
        "new_master_text": str,      # full master YAML with the branch inserted
        "fragments": [               # NEW empty fragment files to create on disk
            {"abs_path": str, "rel_include": str, "content": str}, ...
        ],
      }

    Role handling (the selected node's role decides what is shared vs divergent):
      wrangling / input_fields                   → branch a data_schema:
          SHARED  : source, null_values, strip (copied inline: the same file, read
                    in the same way; a key the source schema lacks is not invented),
                    completion (copied, its marker renamed to the branch's id: E06),
                    input_fields (!include reused)
          DIVERGE : new tier 1 file (steps: [])
      join                                       → branch an assembly:
          SHARED  : ingredients (copied inline)
          DIVERGE : new tier 1 file (steps: [])
      plot_spec                                  → branch a plot (leaf node):
          SHARED  : target_dataset (carried inside the copied entry)
          SEED    : a COPY of the original entry under new_id, in its own file,
                    with the branch label as `ui_label` — a plot is a leaf, the
                    whole entry is the branch unit, and an empty plot cannot
                    render. (Distinct from the empty-seed rule for data_schemas.)

    Pure (no Shiny). Reads master_path with a non-resolving loader so !include
    references survive as strings, then performs a text-level insertion that
    preserves all existing !include tags untouched.
    """
    id_problem = portable_names.slug_problem(new_id, "plot" if role == "plot_spec" else "table")
    if id_problem:
        return _branch_error("New " + id_problem[0].lower() + id_problem[1:])

    mp = Path(master_path)
    if not master_path or not mp.exists():
        return _branch_error("Master data analysis recipe not found.")

    try:
        raw = mp.read_text(encoding="utf-8")
        tree = _load_captured(raw)
    except Exception as exc:
        return _branch_error(f"Cannot read data analysis recipe: {exc}")
    if not isinstance(tree, dict):
        return _branch_error("Data analysis recipe is not a valid YAML mapping.")

    master_dir = mp.parent
    basename = mp.stem

    # ── data_schema branch ──────────────────────────────────────────────────
    if role in ("wrangling", "input_fields"):
        section = None
        block = None
        for sec in ("data_schemas", "additional_datasets_schemas"):
            d = tree.get(sec) or {}
            if schema_id in d and isinstance(d[schema_id], dict):
                section, block = sec, d[schema_id]
                break
        if block is None:
            return _branch_error(f"Data schema '{schema_id}' not found.")
        if new_id in (tree.get(section) or {}):
            return _branch_error(f"ID '{new_id}' already exists in {section}.")

        wrn_rel = f"{basename}/wrangling/{new_id}_wrangling.yaml"

        lines = [f"  {new_id}:", _render_block_key("ui_label", _branch_label(block, new_id), indent=4)]
        source = block.get("source")
        if source not in (None, {}, []):
            lines.append(_render_block_key("source", source, indent=4))
        # how the file is read is part of what is shared; a key the source schema lacks is not chosen here
        for key in ("null_values", "strip"):
            if key in block:
                lines.append(_render_block_key(key, block[key], indent=4))

        # The branch reads the same ids, so it takes part in the completion of the ids as its table does: the block is copied (what an added line means is the
        # same for the same file), with the marker renamed to the branch's own id, because two tables never share a marker (E06; D-0613). A table of
        # `additional_datasets_schemas` is never completed, so it has no block to copy.
        completion = block.get("completion") if section == "data_schemas" else None
        if isinstance(completion, dict) and isinstance(completion.get("marker"), str):
            marker = completion["marker"]
            kept = marker[len(schema_id) + 1:] if marker.startswith(f"{schema_id}_") and len(marker) > len(schema_id) + 1 else marker
            lines.append(_render_block_key("completion", {**completion, "marker": f"{new_id}_{kept}"}, indent=4))

        inp_raw = block.get("input_fields")
        inp_inc = _inc_path(inp_raw)
        if inp_inc:
            lines.append(f"    input_fields: !include '{inp_inc}'")
        elif inp_raw not in (None, {}, []):
            lines.append(_render_block_key("input_fields", inp_raw, indent=4))
        else:
            lines.append("    input_fields: {}")

        lines.append(f"    tier1: !include '{wrn_rel}'")
        block_text = "\n".join(lines)

        new_master = _insert_after_top_level_anchor(raw, f"{section}:", block_text)
        if new_master is None:
            return _branch_error(f"Could not locate '{section}:' in the data analysis recipe.")

        plan = {
            "ok": True, "error": "",
            "summary": (f"Branched {schema_id} -> {new_id}: shares source + "
                        "input_fields; new empty tier 1."),
            "new_master_text": new_master,
            "fragments": [
                {"abs_path": str(master_dir / wrn_rel), "rel_include": wrn_rel,
                 "content": _EMPTY_TIER},
            ],
        }
        # W5 (D-0967): the recipe names no data file; the template's example-data file (`<id>.data.yaml`, D-1022) lists the file of each table. The branch reads
        # the same file as its base, so the plan lists it there too (PROVISIONAL, the builder's reading). A file that does not list the base is left as it is.
        listing = example_data_file_of(mp)
        if listing.is_file():
            try:
                listing_text = listing.read_text(encoding="utf-8")
                base_entry = ((yaml.safe_load(listing_text) or {}).get("tables") or {}).get(schema_id)
                if isinstance(base_entry, dict) and base_entry.get("path"):
                    plan["example_data"] = {"abs_path": str(listing), "content": with_table_added(
                        listing_text, new_id, str(base_entry["path"]), comment=f"the same file as {schema_id} (a branch made in BLUEPRINT)")}
                    plan["summary"] += f" Its data file is listed in {listing.name}."
            except (OSError, ValueError, yaml.YAMLError) as exc:
                return _branch_error(f"Cannot list the branch in the example-data file {listing.name}: {exc}")
        return plan

    # ── join / assembly branch ──────────────────────────────────────────────
    if role == "join":
        join_def = (tree.get("joins") or {}).get(schema_id)
        if not isinstance(join_def, dict):
            return _branch_error(f"Assembly '{schema_id}' not found in joins.")
        if new_id in (tree.get("joins") or {}):
            return _branch_error(f"ID '{new_id}' already exists in joins.")

        rec_rel = f"{basename}/assembly/{new_id}_assembly.yaml"

        lines = [f"  {new_id}:", _render_block_key("ui_label", _branch_label(join_def, new_id), indent=4)]
        ingredients = join_def.get("ingredients")
        if ingredients not in (None, {}, []):
            lines.append(_render_block_key("ingredients", ingredients, indent=4))
        lines.append(f"    tier1: !include '{rec_rel}'")
        block_text = "\n".join(lines)

        new_master = _insert_after_top_level_anchor(raw, "joins:", block_text)
        if new_master is None:
            return _branch_error("Could not locate 'joins:' in the data analysis recipe.")

        return {
            "ok": True, "error": "",
            "summary": (f"Branched assembly {schema_id} -> {new_id}: shares "
                        "ingredients; new empty tier 1."),
            "new_master_text": new_master,
            "fragments": [
                {"abs_path": str(master_dir / rec_rel), "rel_include": rec_rel,
                 "content": _EMPTY_TIER},
            ],
        }

    # ── plot_spec branch (leaf duplication, shares target_dataset) ───────────
    if role == "plot_spec":
        group_id = None
        plot_def = None
        for gid, gval in (tree.get("analysis_groups") or {}).items():
            if not isinstance(gval, dict):
                continue
            plots = gval.get("plots") or {}
            if schema_id in plots and (isinstance(plots[schema_id], dict) or _inc_path(plots[schema_id])):
                group_id, plot_def = gid, plots[schema_id]
                break
        if plot_def is None:
            return _branch_error(f"Plot '{schema_id}' not found in any analysis_group.")
        if new_id in (((tree.get("analysis_groups") or {}).get(group_id) or {}).get("plots") or {}):
            return _branch_error(f"Plot ID '{new_id}' already exists in group '{group_id}'.")

        entry_rel = f"{basename}/plots/{new_id}.yaml"

        # Seed the new plot with a COPY of the original entry (the whole entry is the plot, D-0252), in its own file.
        entry_inc = _inc_path(plot_def)
        if entry_inc:
            try:
                src_entry_text = (master_dir / entry_inc).read_text(encoding="utf-8")
                src_entry = _load_captured(src_entry_text)
            except Exception as exc:
                return _branch_error(f"Cannot read source plot '{entry_inc}': {exc}")
            if not isinstance(src_entry, dict) or not src_entry:
                return _branch_error(f"Plot '{schema_id}' has no usable content to branch.")
            # the file keeps its comments; only the line of the short name changes, so that the two plots can be told apart
            entry_text, changed = re.subn(
                r"(?m)^ui_label:.*$", lambda _m: _render_block_key("ui_label", _plot_branch_label(src_entry, new_id), indent=0),
                src_entry_text, count=1)
            if not changed:
                return _branch_error(f"Plot '{schema_id}': the file '{entry_inc}' has no `ui_label:` line at its root, "
                                     "so the branch cannot name itself. Write the short name of the plot there first.")
        elif isinstance(plot_def, dict) and plot_def:
            if "ui_label" not in plot_def:
                return _branch_error(f"Plot '{schema_id}' has no `ui_label`, so the branch cannot name itself.")
            # the new file holds the entry itself: an included file has no wrapper key (spec 6.1, check F01)
            entry_text = yaml.safe_dump(
                {**plot_def, "ui_label": _plot_branch_label(plot_def, new_id)},
                default_flow_style=False, sort_keys=False, allow_unicode=True)
        else:
            return _branch_error(f"Plot '{schema_id}' has no usable content to branch.")

        block_text = f"      {new_id}: !include '{entry_rel}'"

        new_master = _insert_into_group_plots(raw, group_id, block_text)
        if new_master is None:
            return _branch_error(
                f"Could not locate the 'plots:' block under group '{group_id}'.")

        return {
            "ok": True, "error": "",
            "summary": (f"Branched plot {schema_id} -> {new_id} in group "
                        f"'{group_id}': shares target_dataset (entry copied)."),
            "new_master_text": new_master,
            "fragments": [
                {"abs_path": str(master_dir / entry_rel), "rel_include": entry_rel,
                 "content": entry_text},
            ],
        }

    return _branch_error(
        f"Role '{role}' is not branchable. Select a data schema, assembly, or plot node.")
