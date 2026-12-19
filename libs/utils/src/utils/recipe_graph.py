# engine: python-polars (reads the Polars select and drop actions to know the columns of a table)
"""The recipe graph: one model of a data analysis recipe, built once from the resolved recipe (ADR-099 point 16(d), 16(i); ADR-101 point 3).

It serves HOME's audit (where does a field exist, which plots read a table), Blueprint's lineage, the checker (J08, X7)
and the cache keys (the precise parts of a table's key). The recipe is read once, here; everything else is a query.

Input: the resolved recipe, a dictionary (the loader has merged every `!include`). No file is read, no data frame is
built, no registry is asked. Output: a `RecipeGraph`.

Nodes (the `from:` form, FROM-KEYWORD-FORMAT; study `.claude/design/studies/from_keyword_2026-12/DESIGN.md` section 7.1):
- `DS:<schema>`      the source table of a data schema, as declared (`input_fields`);
- `T1:<table>`       the table after its tier 1; a table is a schema or a joined table;
- `T2:<named T2 id>` a named T2 of a table (D-1452): its parent is the `T1:` of the table it is written in (D-1515: its `from:` names that table);
- `T3:<named T3 id>` a named T3 of a table: its parent is the `T2:` its `from:` names, always a named T2 of the same table (D-1470);
- `PS:<place id>`    the place "steps for this plot" (D-1514, D-1612; PROVISIONAL prefix): only the audit writes it, between a named T3 that several plots read and ONE of those plots. Its
                     parent is that `T3:`, its one child is the plot; it is written under `tier3` beside that T3 (`recipe_tiers.plot_steps_places` tells it from a named T3);
- `P:<plot id>`      a figure (PROVISIONAL prefix): its parent is the node its `from:` names (a table's `T1:`, a `T2:`, a `T3:` or a `PS:`, D-1425).
Edges: `DS:S` to `T1:S`; `T1:I` to `T1:J` for every table `I` of the `from:` of a joined table `J` (a join reads the tier 1 of the tables it
names, D-0344, D-1454); `T1:C` to `T2:<n>` for a named T2 `n` of `C`; `T2:<f>` to `T3:<n>` for a named T3 `n` whose `from:` is `f`; `T3:<f>` to `PS:<n>` for a
place "steps for this plot" `n` whose `from:` is `f`; the node of
a plot's `from:` to `P:<plot>`. As data every table has T1, T2 and T3 (an unwritten tier equals the one before it, 259.5a); only a WRITTEN named
place is a node, so `T2:`, `T3:` and `PS:` name places, not tables, and `T3:` no longer means a plot. Two plots may read one node (D-1466). A table of
a `from:` that names a joined table is drawn too (a chain of tier-1 nodes), although the checker refuses it (F05).

The steps of a node are the steps its tier RUNS: every step of `steps`, the audit steps (steps with an audit id, D-1280) among them (`recipe_tiers.step_list`).
So a filter audit step keeps the columns and a drop audit step removes the column it names, exactly as the same steps do when an author writes them
(a step number in a message is its place in the list `steps`, audit steps included).

Order: every list this module returns is in graph order. It is a topological order (a node after all its parents); among
nodes that are free to come next the recipe order decides: schemas (`data_schemas`, `additional_datasets_schemas`,
`metadata_schema`), then joins, then the named places (those of the tables, then those of the joins, each table's tier 2 before its tier 3, in the
order written), then plots in the order of the groups. Plots always come last, in the order of the recipe. `parents(n)` is the exception: the order the recipe writes `from:` in (the first
table is the base, D-1454).

Columns: a node's columns are never guessed. `column_info(n)` says what is known and how:
- `declared`: the `input_fields` of the schema, kept through steps that only choose or order rows (`join_keys.ROW_STEPS`);
- `select`: the last step is a `polars_select` of plain column names (DEC23, DEC37): the columns are exactly those, in the
  order written, whatever came before;
- `drop`: a `polars_drop` of plain names after known columns;
- `provider`: where the recipe cannot say, the caller's `columns_provider(node_id)` (a dry run on column names, a stored
  schema; `recipe_format_spec.md` R10, not built) said so;
- `unknown`: nothing says. `names` is then None and `reason` names the step or the missing declaration. Any other step
  (a join, a rename, `polars_with_columns`, an unpivot, ...) leaves the columns unknown, because the recipe does not
  declare what such a step does to them.

Order of columns: for a table whose columns come from the declared fields, the SET of columns is known and the ORDER is not:
the engine returns the columns in the order of the FILE, not of `input_fields` (`ingestor.py`). `ColumnInfo.order_known` says
it: True only after a `polars_select` (the order written), kept by steps that choose or order rows and by a `polars_drop`;
False for `declared`, for a `provider` answer and for `unknown`. A caller must not rely on the order when it is False.

Provisional choices of the builder, not decided by the owner:
- a join that names a join as ingredient is drawn (a chain of tier-1 nodes), although the engine and the checker accept source
  tables only today;
- the signature `build_graph(raw, *, columns_provider=None)` differs from the one on the mechanism page;
- the build is strict: it raises `RecipeGraphError` on a broken recipe instead of returning a partial graph;
- the rule of what a step does to the column list (only row steps, a plain `polars_select` and a plain `polars_drop` are
  understood; every other step makes the columns unknown);
- the key-family rule: the `by` columns of an as-of join link families too, and families are by column name for the whole
  recipe (not per table).

Raises `RecipeGraphError` for what makes a graph impossible (a join whose `from:` is missing or names an unknown table, a join step whose `right_ingredient` is not in
the join's `from:`, a cycle of joins, a named T3 whose `from:` is not a named T2 of its table (a place "steps for this plot" reads a named T3 of its table instead), a plot without `from:` or whose `from:` names nothing, a plot written in the
old form (`target_dataset`, `tier3`), one id for two places); the error lists every problem with the place in the recipe.
The checker (`recipe_check`) still judges the recipe; this module does not repeat its advice.

Consumed by: libs/utils/tests/test_recipe_graph.py. The checker takes the graph as its `graph` argument
(`columns_of(dataset_id)`). Blueprint's navigator, the tube map, the export lineage and the J08 call are rebuilt on it next.
If deleted: nothing runs yet; the rebuild of those callers needs it.

# @deps
# provides: method:RecipeGraph.plot_from, method:RecipeGraph.plot_table, method:RecipeGraph.place_entry, function:build_graph, function:source_tables_of_plot, function:source_tables_of_table, function:key_candidates_for, function:key_candidate_sources, class:RecipeGraph, class:RecipeGraphError, class:GraphProblem, class:Node, class:ColumnInfo, method:RecipeGraph.declared_entity_keys
# consumes: libs/utils/src/utils/recipe_tiers.py (named_places, join_from, plot_from, step_list, plot_steps_places, NAMED_KINDS, PLACE_KINDS, TIER_OF_KIND), libs/utils/src/utils/join_keys.py, libs/utils/src/utils/action_names.py, libs/utils/src/utils/step_effects.py (effect_of, for the key candidates), libs/utils/src/utils/plot_text_check.py (facet_variables, facet_variable_problems, FACET_PARAMETERS)
# consumed_by: libs/utils/tests/test_recipe_graph.py, libs/utils/tests/test_key_candidates.py (key_candidates_for), libs/utils/src/utils/lineage_walk.py (declared_entity_keys, key_family_of, lineage_forward, plot_columns), libs/utils/src/utils/declared_plans.py (column_info, parents), libs/utils/src/utils/key_drop.py (build_graph), app/tests/test_read_source.py (source_tables_of_plot: the source tables that feed a plot, for the Source view of HOME, D-0310)
# doc: .claude/knowledge/architecture_decisions.md#adr-099, .claude/knowledge/architecture_decisions.md#adr-101, .claude/design/home_stage2_mechanism_spec.md (sections 1 to 3, P3), .claude/design/home_audit_steps.md (D1, 5a points 3, 8, 18), .claude/design/studies/from_keyword_2026-12/DESIGN.md (sections 3, 7.1)
# @end_deps
"""
import heapq
import re
from dataclasses import dataclass, replace
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional, Sequence, Set, Tuple

from utils import action_names, join_keys, recipe_tiers, step_effects, ui_schema
from utils.component_names import is_family
from utils.plot_text_check import FACET_PARAMETERS, facet_variable_problems, facet_variables

ColumnsProvider = Callable[[str], Optional[Sequence[str]]]

METADATA_NOT_A_PLACE = recipe_tiers.METADATA_NOT_A_PLACE


@dataclass(frozen=True)
class GraphProblem:
    """One thing that makes the graph impossible: the place in the recipe and what is wrong."""
    path: str
    message: str


class RecipeGraphError(ValueError):
    """The recipe cannot be drawn as a graph; `problems` lists every reason, each with its place in the recipe."""

    def __init__(self, problems: Iterable[GraphProblem]) -> None:
        self.problems: Tuple[GraphProblem, ...] = tuple(problems)
        super().__init__("the recipe cannot be drawn as a graph:\n" + "\n".join(f"  {p.path}: {p.message}" for p in self.problems))


@dataclass(frozen=True)
class Node:
    """One node. `steps` is a read-only tuple of the recipe's own step dictionaries (not copied; do not change them).

    kind: DS, T1, T2, T3, PS (the place "steps for this plot") or P. name: the schema, table, named place or plot id. path: the recipe element the node is written as
    (`data_schemas.A`, `joins.J`, `joins.J.tier2.<id>`, `analysis_groups.g.plots.p`). steps_path: where its step list is written (empty for DS and P).
    collection_kind: `schema` or `join` (the kind of the table) for DS and every place, None for P. read_by_plot: whether a plot reads the node or a node
    below it (a named place no plot reads is a valid place, D-1430). table: the table the node belongs to (for P: the table of the node it reads)."""
    id: str
    kind: str
    name: str
    path: str
    steps_path: str
    steps: Tuple[Any, ...]
    collection_kind: Optional[str] = None
    read_by_plot: bool = False
    table: Optional[str] = None


@dataclass(frozen=True)
class ColumnInfo:
    """What is known of the columns of a node. `names` is None when they are not known; `how` says why they are known
    (`declared`, `select`, `drop`, `provider`) or `unknown`; `reason` says in words what stops the knowledge (empty when known).
    `order_known`: True only when the ORDER of `names` is the order of the table (after a `polars_select`); False when only the set
    of columns is known (the engine returns the file's order for a source table, not the order of `input_fields`)."""
    names: Optional[Tuple[str, ...]]
    how: str
    reason: str = ""
    order_known: bool = False


_PLAIN_NAME = re.compile(r"[^\s.()]+")


def _is_plain_name(text: str) -> bool:
    return bool(_PLAIN_NAME.fullmatch(text)) and not text.startswith("pl.")


def _plain_names(value: Any) -> Optional[Tuple[str, ...]]:
    """A list of plain column names, or None. `*` and a `^...$` pattern are selections by pattern, not names."""
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        return None
    if any(item == "*" or (item.startswith("^") and item.endswith("$")) for item in value):
        return None
    return tuple(value)


def _as_names(value: Any) -> List[str]:
    if isinstance(value, str):
        return [value]
    return [item for item in value if isinstance(item, str)] if isinstance(value, list) else []


def _facet_layer_columns(layer: dict) -> List[str]:
    """The columns a facet layer names in `facets`, `rows` and `cols` (a name, a list of names, or a formula such as `~a + b`, `a ~ b`).

    A facet text that is not a plain column name is refused by `facet_variable_problems` and is not read as a column."""
    component = layer.get("name") if isinstance(layer.get("name"), str) else ""
    params = layer.get("params") if isinstance(layer.get("params"), dict) else {}
    names: List[str] = []
    if is_family(component, "facet"):
        for key in FACET_PARAMETERS:
            if key in params:
                refused = set(facet_variable_problems(params[key]))
                names.extend(piece for piece in facet_variables(params[key]) if isinstance(piece, str) and piece not in refused)
    return names


class RecipeGraph:
    """The graph of one recipe. Built by `build_graph`; read-only."""

    def __init__(self, nodes: Dict[str, Node], parents: Dict[str, List[str]], bodies: Dict[str, Any],
                 plot_entries: Dict[str, Any], columns_provider: Optional[ColumnsProvider]) -> None:
        self._nodes = nodes                                   # in graph order
        self._index = {nid: i for i, nid in enumerate(nodes)}
        self._parents = parents
        self._children: Dict[str, List[str]] = {nid: [] for nid in nodes}
        for nid in nodes:
            for parent in parents[nid]:
                self._children[parent].append(nid)
        for nid in nodes:
            self._children[nid].sort(key=self._index.__getitem__)
        self._bodies = bodies                                 # collection id -> its schema or join body
        self._plot_entries = plot_entries
        self._provider = columns_provider
        self._info: Dict[str, ColumnInfo] = {}

    # ------------------------------------------------------------------ structure
    def nodes(self) -> List[str]:
        """Every node id, in graph order."""
        return list(self._nodes)

    def has_node(self, node_id: str) -> bool:
        """True when the recipe has a node of this id (`DS:`, `T1:`, `T2:`, `T3:`, `PS:` or `P:` and a name); a bare table id is not a node."""
        return node_id in self._nodes

    def node(self, node_id: str) -> Node:
        """The node of an id; KeyError with a plain message when the recipe has none."""
        if node_id not in self._nodes:
            raise KeyError(f"no node {node_id!r} in the recipe graph")
        return self._nodes[node_id]

    def edges(self) -> List[Tuple[str, str]]:
        """Every edge (parent, child), by the graph order of the parent, then of the child."""
        found = [(parent, nid) for nid in self._nodes for parent in dict.fromkeys(self._parents[nid])]
        return sorted(found, key=lambda edge: (self._index[edge[0]], self._index[edge[1]]))

    def parents(self, node_id: str) -> List[str]:
        """The nodes a node reads directly, in the order the recipe gives them (the ingredients in written order)."""
        self.node(node_id)
        return list(dict.fromkeys(self._parents[node_id]))

    def children(self, node_id: str) -> List[str]:
        """The nodes that read a node directly, in graph order."""
        self.node(node_id)
        return list(self._children[node_id])

    def lineage_back(self, node_id: str) -> List[str]:
        """Every node a node depends on (not itself), in graph order."""
        return self._reach(node_id, self._parents)

    def lineage_forward(self, node_id: str) -> List[str]:
        """Every node that depends on a node (not itself), in graph order."""
        return self._reach(node_id, self._children)

    def _reach(self, node_id: str, links: Dict[str, List[str]]) -> List[str]:
        self.node(node_id)
        seen: Set[str] = set()
        stack = list(links[node_id])
        while stack:
            current = stack.pop()
            if current not in seen:
                seen.add(current)
                stack.extend(links[current])
        return sorted(seen, key=self._index.__getitem__)

    def collections(self) -> List[str]:
        """The ids of the tables (schemas, then joins), in graph order."""
        return [node.name for node in self._nodes.values() if node.kind == "T1"]

    def plots(self) -> List[str]:
        """The plot ids, in the order of the recipe."""
        return [node.name for node in self._nodes.values() if node.kind == "P"]

    def plot_from(self, plot_id: str) -> str:
        """The node a plot reads (its `from:`, D-1425): `T1:<table>`, `T2:<named T2>`, `T3:<named T3>` or `PS:<steps for this plot>`. KeyError for a plot the recipe does not have."""
        return self.parents(f"P:{plot_id}")[0]

    def plot_table(self, plot_id: str) -> str:
        """The table whose place a plot reads (the table of its `from:`: the table itself, or the table a named place is written in)."""
        return self._nodes[self.plot_from(plot_id)].table

    def place_entry(self, node_id: str) -> dict:
        """The mapping a named place (a named T2, a named T3 or a place "steps for this plot") is written as (its `ui_label`, `why`, `description`, `steps`; for a T3 its `from`), as the recipe writes it
        (not copied; do not change it). KeyError for a node that is not a named place."""
        node = self.node(node_id)
        if node.kind not in recipe_tiers.NAMED_KINDS or node.table not in self._bodies:
            raise KeyError(node_id)
        place = recipe_tiers.named_places(self._bodies[node.table], recipe_tiers.TIER_OF_KIND[node.kind]).get(node.name)
        if place is None:
            raise KeyError(node_id)
        return place

    def plots_reading(self, node_id: str) -> List[str]:
        """The plots that depend on a node (a plot node gives itself), in the order of the recipe. Several plots may read one node (D-1466)."""
        node = self.node(node_id)
        if node.kind == "P":
            return [node.name]
        return [self._nodes[n].name for n in self.lineage_forward(node_id) if self._nodes[n].kind == "P"]

    def source_tables(self, node_id: str) -> List[str]:
        """The source tables (DS nodes) a node depends on, itself included when it is one, in graph order."""
        node = self.node(node_id)
        found = [n for n in self.lineage_back(node_id) if self._nodes[n].kind == "DS"]
        return ([node_id] if node.kind == "DS" else []) + found

    def same_t1_definition(self, table_a: str, table_b: str, file_hashes: Optional[Mapping[str, str]] = None) -> bool:
        """True when two tables have the same definition up to their tier 1, as the TEXT of the recipe: for schemas the same source type,
        null values, strip, `input_fields` and tier 1; for joins the same ingredients in the same order and the same tier 1. A schema
        and a join are never the same. Labels, descriptions, comments and the tier 2 are not part of it. KeyError for an id that is not
        a table.

        Two DIFFERENT schema ids read the same file only when `file_hashes` ({table: SHA-256 of the content of the file the session reads for it}, the files as
        imported into the session) gives both a hash and the hashes are equal (D-0969: identity by the content of the imported files, never by a path; the
        recipe names no path, D-0967). Without `file_hashes`, or when one of them has no file, two schema ids are never the same. The answer must never be used
        alone to share a stored table: the key decides that (D-0025)."""
        for table in (table_a, table_b):
            if table not in self._bodies:
                raise KeyError(f"no table {table!r} in the recipe")
        if table_a != table_b and self._nodes[f"T1:{table_a}"].collection_kind == "schema" == self._nodes[f"T1:{table_b}"].collection_kind:
            hashes = file_hashes or {}
            if not hashes.get(table_a) or hashes.get(table_a) != hashes.get(table_b):
                return False
        return self._definition(table_a) == self._definition(table_b)

    def _definition(self, table: str) -> Tuple[Any, ...]:
        body = self._bodies[table]
        if self._nodes[f"T1:{table}"].collection_kind == "join":
            ingredients = tuple(self._nodes[p].name for p in self._parents[f"T1:{table}"])
            return ("join", ingredients, body.get("tier1"))
        return ("schema", body.get("source"), body.get("null_values"), body.get("strip"), body.get("input_fields"), body.get("tier1"))

    # ------------------------------------------------------------------ columns
    def _resolve(self, node_or_table: str) -> Optional[str]:
        if node_or_table in self._nodes:
            return node_or_table
        if f"T1:{node_or_table}" in self._nodes:
            return f"T1:{node_or_table}"
        return None

    def column_info(self, node_or_table: str) -> ColumnInfo:
        """What is known of a node's columns and why; a table id means its tier 1. `order_known` says whether the order of `names` is a
        fact or only the order the recipe lists them in. KeyError for an id the recipe does not have."""
        node_id = self._resolve(node_or_table)
        if node_id is None:
            raise KeyError(f"no node or table {node_or_table!r} in the recipe graph")
        if node_id not in self._info:
            info = self._derive(node_id)
            if info.names is None and self._provider is not None:
                given = self._provider(node_id)
                if given is not None:
                    info = ColumnInfo(tuple(given), "provider", order_known=False)
            self._info[node_id] = info
        return self._info[node_id]

    def columns_of(self, node_or_table: str) -> Optional[Tuple[str, ...]]:
        """The columns of a node, or of a table after its tier 1 (the checker's call); None when not known.

        The SET is what is known. The order is the order of the table only when `column_info(...).order_known` is True (after a
        `polars_select`); for a table whose columns come from the declared fields it is the order of `input_fields`, which the
        engine does not promise (it returns the file's order).

        None is also the answer for an id the recipe does not have: `has_node` tells the two apart."""
        if self._resolve(node_or_table) is None:
            return None
        return self.column_info(node_or_table).names

    def _derive(self, node_id: str) -> ColumnInfo:
        node = self._nodes[node_id]
        if node.kind == "DS":
            fields = self._bodies[node.name].get("input_fields")
            if not isinstance(fields, dict):
                return ColumnInfo(None, "unknown", f"{node.path}.input_fields is not a mapping of column names")
            if not fields:
                return ColumnInfo(None, "unknown", f"{node.path}.input_fields is empty, so the table keeps every column of its file and the recipe does not list them")
            if not all(isinstance(name, str) for name in fields):
                return ColumnInfo(None, "unknown", f"{node.path}.input_fields has a name that is not text")
            return ColumnInfo(tuple(fields), "declared", order_known=False)
        parents = self._parents[node_id]
        if not parents:
            return ColumnInfo(None, "unknown", f"{node.path} has no table to start from")
        start = self.column_info(parents[0])           # a join starts from its first ingredient: the base table
        return self._flow(start, node.steps, node.steps_path)

    @staticmethod
    def _flow(start: ColumnInfo, steps: Sequence[Any], steps_path: str) -> ColumnInfo:
        names, how, reason, ordered = start.names, start.how, start.reason, start.order_known
        for number, step in enumerate(steps, start=1):
            where = f"{steps_path}[{number}]"
            action = step.get("action") if isinstance(step, dict) else None
            if action in join_keys.ROW_STEPS:
                continue
            if action == action_names.SELECT:
                chosen = _plain_names(step.get("exprs"))
                extra = sorted(str(key) for key in step if key != "exprs" and key not in ui_schema.STEP_KEYS)
                if chosen is not None and not extra and all(_is_plain_name(name) for name in chosen):
                    names, how, reason, ordered = chosen, "select", "", True
                    continue
                why = (f"{where} ({action}): the step has the key(s) {extra}, which the engine does not expose" if extra else
                       f"{where} ({action}): `exprs` is not a list of plain column names")
            elif action == action_names.DROP and names is not None:
                dropped = _plain_names(step.get("columns"))
                if dropped is not None:
                    names, how = tuple(n for n in names if n not in set(dropped)), "drop"
                    continue
                why = f"{where} ({action}): `columns` is not a list of plain column names"
            else:
                why = f"{where} ({action}): the recipe does not declare what this step does to the columns"
            if names is not None:
                names, how, reason, ordered = None, "unknown", why, False
        return ColumnInfo(names, how, reason, ordered if names is not None else False)

    def column_presence(self, column: str) -> Dict[str, str]:
        """For every node, in graph order: `yes` (the column is certainly there), `no` (the columns are known and it is not) or `unknown`."""
        found: Dict[str, str] = {}
        for node_id in self._nodes:
            names = self.column_info(node_id).names
            found[node_id] = "unknown" if names is None else ("yes" if column in names else "no")
        return found

    def nodes_with_column(self, column: str) -> List[str]:
        """The nodes that certainly have the column, in graph order. A node whose columns are unknown is not listed:
        `nodes_with_unknown_columns` lists those, so nothing is hidden."""
        return [n for n, state in self.column_presence(column).items() if state == "yes"]

    def nodes_with_unknown_columns(self) -> List[str]:
        """The nodes whose columns are not known, in graph order."""
        return [n for n in self._nodes if self.column_info(n).names is None]

    def shared_columns(self, node_a: str, node_b: str) -> Optional[Tuple[str, ...]]:
        """The columns two nodes (or two tables, at their tier 1) both have, in the order of the first; None when either side is unknown.

        A set: the order is a fact only when `column_info` of the first node says `order_known`."""
        first, second = self.columns_of(node_a), self.columns_of(node_b)
        if first is None or second is None:
            return None
        return tuple(name for name in first if name in set(second))

    def plot_columns(self, plot_id: str) -> Tuple[str, ...]:
        """The columns the plot entry names: the values of `mapping`, `facet_by`, the columns of `filters`, then the columns of the facet
        layers (`facets`, `rows`, `cols`), once each, in that order.

        Columns named inside the parameters of other layers are not read."""
        entry = self._plot_entries[plot_id]
        names: List[str] = []
        mapping = entry.get("mapping")
        if isinstance(mapping, dict):
            names.extend(value for value in mapping.values() if isinstance(value, str))
        names.extend(_as_names(entry.get("facet_by")))
        filters = entry.get("filters")
        for item in filters if isinstance(filters, list) else []:
            if isinstance(item, dict) and isinstance(item.get("column"), str):
                names.append(item["column"])
        layers = entry.get("layers")
        for layer in layers if isinstance(layers, list) else []:
            if isinstance(layer, dict):
                names.extend(_facet_layer_columns(layer))
        return tuple(dict.fromkeys(names))

    # ------------------------------------------------------------------ key families
    def key_families(self) -> List[Tuple[str, ...]]:
        """The key families: the columns declared `is_entity_id` in any schema, joined into one family when a join equates them
        (`on`, or `left_on` with `right_on`). Never found from equal column names alone. A family is a sorted tuple of column
        names; the list is sorted. A join on columns that no schema declares as a key makes no family (`home_audit_steps.md` 5a points 3, 13)."""
        declared = {name for body in self._schema_bodies() if isinstance(body.get("input_fields"), dict)
                    for name, field in body["input_fields"].items() if isinstance(field, dict) and field.get("is_entity_id") is True}
        parent: Dict[str, str] = {}

        def find(name: str) -> str:
            parent.setdefault(name, name)
            while parent[name] != name:
                parent[name] = parent[parent[name]]
                name = parent[name]
            return name

        for name in declared:
            find(name)
        for table in self.collections():
            if self._nodes[f"T1:{table}"].collection_kind != "join":
                continue
            for step in self._nodes[f"T1:{table}"].steps:
                if isinstance(step, dict) and step.get("action") in join_keys.JOIN_ACTIONS:
                    left, right = join_keys.key_columns(step)
                    for left_name, right_name in zip(left, right):
                        parent[find(left_name)] = find(right_name)
        groups: Dict[str, List[str]] = {}
        for name in list(parent):
            groups.setdefault(find(name), []).append(name)
        families = [tuple(sorted(group)) for group in groups.values() if declared & set(group)]
        return sorted(families)

    def declared_entity_keys(self, table_id: str) -> Tuple[str, ...]:
        """The columns a schema declares `is_entity_id` in its `input_fields`, in the order written; empty for a join or for a schema
        that declares none. KeyError for an id that is not a table of the recipe. The declaration only: the name is never guessed."""
        if table_id not in self._bodies:
            raise KeyError(f"no table {table_id!r} in the recipe graph")
        if self._nodes[f"T1:{table_id}"].collection_kind != "schema":
            return ()
        fields = self._bodies[table_id].get("input_fields")
        return tuple(name for name, field in fields.items() if isinstance(field, dict) and field.get("is_entity_id") is True) if isinstance(fields, dict) else ()

    def key_family_of(self, column: str) -> Optional[Tuple[str, ...]]:
        """The key family a column belongs to, or None."""
        return next((family for family in self.key_families() if column in family), None)

    def _schema_bodies(self) -> List[dict]:
        return [self._bodies[t] for t in self.collections() if self._nodes[f"T1:{t}"].collection_kind == "schema"]

    # ------------------------------------------------------------------ the rule of places
    # PROVISIONAL names (the builder's, not decided by the owner): places, below, chosen_places_problem, derived_places.
    # The rule (D-0553, D-0555, D-0560): the user chooses at most one place on a path; the places below a chosen one are derived.
    # `lineage_forward` is the "below" of the study; the first node of an original table (`DS:`, the file as read) is a node and never a place.
    def places(self) -> List[str]:
        """The nodes where an audit step may be written, in graph order: the tier 1 of every table, every named T2 and named T3 and every place "steps for this plot" (D-1456: an audit step always
        lives at a place, never on a plot). A `DS:` node and a plot (`P:`) are never places; nor is a place of the metadata table (D-0632)."""
        return [nid for nid, node in self._nodes.items() if node.kind in recipe_tiers.PLACE_KINDS and not self.is_metadata_node(nid)]

    def is_metadata_node(self, node_id: str) -> bool:
        """True for the tier 1 and the named places of the metadata table (`metadata_schema`): it is never an audit place (D-0632: no audit operation on it;
        anonymisation is done before the data enters the app). The wording of the refusal is PROVISIONAL."""
        node = self.node(node_id)
        return node.kind in recipe_tiers.PLACE_KINDS and node.table == recipe_tiers.METADATA_SCHEMA and node.collection_kind == "schema"

    def below(self, place: str) -> List[str]:
        """Every node reached from a place downstream (a join reads the tier 1 of the tables of its `from:`, a named T2 reads its table's tier 1, a named T3
        its named T2, a place "steps for this plot" its named T3, a plot the node of its `from:`), not the place itself, in graph order. KeyError for an id that is not a node."""
        return self.lineage_forward(place)

    def chosen_places_problem(self, chosen: Iterable[str]) -> Optional[str]:
        """None when the set of chosen places is valid, else one plain sentence. Valid: every id is a place and none lies below another chosen one
        (the tier-1 places of several original tables may be chosen together). An empty set is valid (nothing chosen)."""
        ids = list(dict.fromkeys(chosen))
        allowed = set(self.places())
        for nid in ids:
            if nid not in self._nodes:
                return f"'{nid}' is not a place of this recipe."
            if self.is_metadata_node(nid):
                return METADATA_NOT_A_PLACE
            if nid not in allowed:
                return (f"'{nid}' is not a place where a step can be written: it is the file as read, not a table after a tier." if self._nodes[nid].kind == "DS"
                        else f"'{nid}' is not a place where a step can be written: it is a plot, and an audit step lives at a place, never on a plot (D-1456).")
        for upper in ids:
            below = set(self.below(upper))
            for lower in ids:
                if lower in below:
                    return (f"'{lower}' lies below '{upper}': choose one of them, not both. "
                            f"The places below a chosen place are derived and cannot be chosen in the same step.")
        return None

    def derived_places(self, chosen: Iterable[str]) -> List[str]:
        """The places that lie below a chosen place (they cannot be chosen in the same step), in graph order; a chosen place is not listed
        unless it lies below another chosen one. KeyError for an id that is not a node."""
        reached: Set[str] = set()
        for nid in chosen:
            reached.update(self.below(nid))
        allowed = set(self.places())
        return [nid for nid in self._nodes if nid in reached and nid in allowed]


# ---------------------------------------------------------------------- building

# PROVISIONAL names (the coordinator's, owner's question P-B7): source_tables_of_plot, source_tables_of_table. It lives here, with the graph, because it is a pure query of the map (no data,
# no file, no engine); the orchestrator reads the tables it names (`DataOrchestrator.read_source`).
def source_tables_of_plot(graph: "RecipeGraph", plot_id: str) -> List[str]:
    """The ids of the source tables (data schemas, metadata, additional datasets) that feed a plot, each once, in graph order.
    The order is the graph order (a table after those it depends on; among free ones the order of the recipe: schemas as declared), not the order
    the ingredients of a join are written in. KeyError ("The recipe has no plot 'x'.") for a plot id the recipe does not have: KeyError is the
    type `RecipeGraph.node` and `plot_key` already raise, so callers of the graph handle it. A plot that reads a table directly lists that table's source;
    a plot on a join lists the source of every table of the join's `from:`."""
    if not graph.has_node(f"P:{plot_id}"):
        raise KeyError(f"The recipe has no plot '{plot_id}'.")
    return [graph.node(n).name for n in graph.source_tables(f"P:{plot_id}")]


def _graph_of(recipe: Any) -> "RecipeGraph":
    return recipe if isinstance(recipe, RecipeGraph) else build_graph(recipe)


def places_of(recipe: Any) -> List[str]:
    """The places of a recipe (a resolved recipe or a RecipeGraph): see `RecipeGraph.places`. PROVISIONAL name."""
    return _graph_of(recipe).places()


def below(recipe: Any, place: str) -> List[str]:
    """Every node below a place: see `RecipeGraph.below`. PROVISIONAL name."""
    return _graph_of(recipe).below(place)


def chosen_places_problem(recipe: Any, chosen: Iterable[str]) -> Optional[str]:
    """None when the chosen places are a valid set, else one plain sentence: see `RecipeGraph.chosen_places_problem`. PROVISIONAL name."""
    return _graph_of(recipe).chosen_places_problem(chosen)


def derived_places(recipe: Any, chosen: Iterable[str]) -> List[str]:
    """The places below the chosen ones: see `RecipeGraph.derived_places`. PROVISIONAL name."""
    return _graph_of(recipe).derived_places(chosen)


def source_tables_of_table(graph: "RecipeGraph", table_id: str) -> List[str]:
    """The same for a table (a schema or a join): the source tables its tier 1 reads, each once, in graph order.
    The order is the graph order, as for a plot. KeyError ("The recipe has no table or join 'x'.") for an id that is not a table of the recipe."""
    if not graph.has_node(f"T1:{table_id}"):
        raise KeyError(f"The recipe has no table or join '{table_id}'.")
    return [graph.node(n).name for n in graph.source_tables(f"T1:{table_id}")]


SOURCE_DECLARED = "declared in the recipe"
SOURCE_GROUP_BY = "group-by columns of the last aggregation"
SOURCE_ENTITY_KEY = "entity id declared on an ingredient"


def _declared_key(declared: Any, entry_id: str) -> Optional[Tuple[str, ...]]:
    """The declared key the CALLER gives (a column name, a non-empty list of column names, or None when none is declared). The library reads no recipe key
    for it: the name and place of that key in the recipe are NOT decided (D-0489; the owner decided only that an author MAY declare one), and the caller
    will read it once the format has it. A declaration that is not a text or a non-empty list of texts is refused with a plain message: an ignored
    declaration would be a silent failure."""
    if declared is None:
        return None
    names = (declared,) if isinstance(declared, str) else (tuple(declared) if isinstance(declared, (list, tuple)) else None)
    if not names or not all(isinstance(n, str) and n for n in names):
        raise ValueError(f"The declared key of the table {entry_id!r} must be a column name or a non-empty list of column names, got {declared!r}.")
    return names


def _carry(columns: Tuple[str, ...], step: Any) -> Optional[Tuple[str, ...]]:
    """The candidate key after one step, or None when the step removes a column of it or when what it does to the columns is not read (the column may
    not exist after it, and a column is never assumed to survive)."""
    effect = step_effects.effect_of(step)
    kind = effect.kind
    if kind == step_effects.UNREAD:
        return None
    if kind == step_effects.RENAME:
        mapping = dict(effect.pairs)
        return tuple(mapping.get(c, c) for c in columns)
    if kind == step_effects.DROP:
        return None if any(c in effect.columns for c in columns) else columns
    if kind in (step_effects.SELECT, step_effects.GROUP):
        return columns if all(c in effect.columns for c in columns) else None
    return columns


def key_candidate_sources(raw: Any, entry_id: str, declared: Any = None) -> List[Tuple[Tuple[str, ...], str]]:
    """The columns that may identify one row of the result of a place (a table or a named place), each with where it comes from, in this order:
    1. the key the author DECLARED for the table, given by the caller as `declared` (None: none; its name and place in the recipe are not decided, D-0489);
    2. the group columns of the LAST aggregation among the steps of the chain that makes the place (the table's tier 1, then the named places down to it; read through `step_effects.effect_of`), followed through the later steps;
    3. the entity key declared (`is_entity_id`) on each ingredient, followed through all the steps.
    A column is followed through a rename and kept by a join, a computed column and a cast; it is NOT offered when a later step drops it, when a select does
    not name it, when an aggregation does not group by it, or when a later step is one the walk does not read. Each candidate is listed once.

    These are only CANDIDATES, read from the recipe by names: `table_compare.compare` verifies each one on the data (present, same type, no missing value,
    unique in both tables) and refuses what fails, so nothing here is a guess that the result depends on. KeyError for an id that is not a table of the
    recipe; ValueError for a declaration that is wrongly written.

    `entry_id` is the id of a TABLE, a JOINED TABLE or a NAMED PLACE (one name space, D-1463), never a plot id (a plot holds no steps, D-1426: compare the place
    its `from:` names). A table id reads its tier 1 only (an unwritten T2 equals T1); a named place reads the steps of every place on its chain."""
    graph = build_graph(raw)
    node_id = next((f"{kind}:{entry_id}" for kind in recipe_tiers.PLACE_KINDS if graph.has_node(f"{kind}:{entry_id}")), None)
    if node_id is None:
        raise KeyError(f"The recipe has no table, join or named place '{entry_id}'.")
    chain = [node_id]
    while graph.node(chain[0]).kind != "T1":
        chain.insert(0, graph.parents(chain[0])[0])
    table_node = chain[0]
    found: List[Tuple[Tuple[str, ...], str]] = []

    def add(columns: Optional[Tuple[str, ...]], source: str) -> None:
        if columns and columns not in [known for known, _ in found]:
            found.append((columns, source))

    add(_declared_key(declared, entry_id), SOURCE_DECLARED)
    steps = [step for nid in chain for step in graph.node(nid).steps]
    last_group = next((i for i in range(len(steps) - 1, -1, -1) if step_effects.effect_of(steps[i]).kind == step_effects.GROUP), None)
    if last_group is not None:
        carried: Optional[Tuple[str, ...]] = step_effects.effect_of(steps[last_group]).columns
        for step in steps[last_group + 1:]:
            carried = _carry(carried, step) if carried else None
        add(carried, SOURCE_GROUP_BY)
    for parent in graph.parents(table_node):
        carried = graph.declared_entity_keys(graph.node(parent).name) or None
        for step in steps:
            carried = _carry(carried, step) if carried else None
        add(carried, SOURCE_ENTITY_KEY)
    return found


def key_candidates_for(raw: Any, entry_id: str, declared: Any = None) -> List[Tuple[str, ...]]:
    """`key_candidate_sources` without the sources: the ordered column tuples to hand to `table_compare.compare` as `key_candidates`.
    `entry_id` is a table, join or named place id (never a plot id); `declared` is the key the caller read from the recipe (None when none)."""
    return [columns for columns, _ in key_candidate_sources(raw, entry_id, declared)]


def build_graph(raw: Any, *, columns_provider: Optional[ColumnsProvider] = None) -> RecipeGraph:
    """The graph of a resolved recipe in the `from:` form.

    columns_provider: optional `f(node_id) -> columns or None`, asked only for a node whose columns the recipe cannot say.
    Raises `RecipeGraphError` listing every reason when the graph cannot be drawn."""
    if not isinstance(raw, dict):
        raise RecipeGraphError([GraphProblem("", "the recipe is not a mapping")])
    problems: List[GraphProblem] = []
    schemas = _schemas(raw, problems)
    joins = _joins(raw, schemas, problems)
    froms = _froms(joins, schemas, problems)
    _join_steps(joins, froms, problems)
    named = _named_places(schemas, joins, problems)
    plots = _plots(raw, set(schemas) | set(joins), named, problems)
    cycle = _cycle({jid: [i for i in ids if i in joins] for jid, ids in froms.items()})
    if cycle:
        first = cycle[0]
        problems.append(GraphProblem(f"joins.{first}.from", "the joins form a cycle: " + " -> ".join(cycle + [first])
                                     + "; a join reads the tier 1 of the tables of its from:, so none of them can read it back"))
    if problems:
        raise RecipeGraphError(problems)

    nodes: Dict[str, Node] = {}
    parents: Dict[str, List[str]] = {}
    bodies: Dict[str, Any] = {}
    kinds: Dict[str, str] = {}
    for sid, (path, body) in schemas.items():
        bodies[sid], kinds[sid] = body, "schema"
        nodes[f"DS:{sid}"] = Node(f"DS:{sid}", "DS", sid, path, "", (), "schema", table=sid)
        parents[f"DS:{sid}"] = []
        _table_node(nodes, parents, sid, path, body, "schema", [f"DS:{sid}"])
    for jid, (path, body) in joins.items():
        bodies[jid], kinds[jid] = body, "join"
        _table_node(nodes, parents, jid, path, body, "join", [f"T1:{i}" for i in froms[jid]])
    for name, (kind, table, path, place, parent) in named.items():
        steps = tuple(recipe_tiers.step_list({"place": place}, "place"))
        nodes[f"{kind}:{name}"] = Node(f"{kind}:{name}", kind, name, path, f"{path}.steps", steps, kinds[table], table=table)
        parents[f"{kind}:{name}"] = [parent]
    plot_entries: Dict[str, Any] = {}
    for pid, path, source, entry in plots:
        plot_entries[pid] = entry
        nodes[f"P:{pid}"] = Node(f"P:{pid}", "P", pid, path, "", (), None, table=nodes[source].table)
        parents[f"P:{pid}"] = [source]
    read: Set[str] = set()
    stack = [parent for pid, _, _, _ in plots for parent in parents[f"P:{pid}"]]
    while stack:
        current = stack.pop()
        if current not in read:
            read.add(current)
            stack.extend(parents[current])
    nodes = {nid: (replace(node, read_by_plot=True) if nid in read and node.kind != "P" else node) for nid, node in nodes.items()}
    ordered = _graph_order(nodes, parents)
    return RecipeGraph({nid: nodes[nid] for nid in ordered}, parents, bodies, plot_entries, columns_provider)


def _table_node(nodes: Dict[str, Node], parents: Dict[str, List[str]], cid: str, path: str, body: Any, kind: str, t1_parents: List[str]) -> None:
    t1_steps = tuple(recipe_tiers.step_list(body, "tier1"))
    nodes[f"T1:{cid}"] = Node(f"T1:{cid}", "T1", cid, path, f"{path}.tier1.steps", t1_steps, kind, table=cid)
    parents[f"T1:{cid}"] = t1_parents


def _schemas(raw: dict, problems: List[GraphProblem]) -> Dict[str, Tuple[str, Any]]:
    found: Dict[str, Tuple[str, Any]] = {}

    def add(sid: Any, path: str, body: Any) -> None:
        if not isinstance(body, dict):
            problems.append(GraphProblem(path, "a schema is a mapping"))
        elif sid in found:
            problems.append(GraphProblem(path, f"the schema id {sid!r} is also written at {found[sid][0]}; an id names one table"))
        else:
            found[sid] = (path, body)

    for section in recipe_tiers.SCHEMA_SECTIONS:
        held = raw.get(section)
        if held is None:
            continue
        if not isinstance(held, dict):
            problems.append(GraphProblem(section, "a section of schemas is a mapping of id to schema"))
            continue
        for sid, body in held.items():
            add(sid, f"{section}.{sid}", body)
    if recipe_tiers.METADATA_SCHEMA in raw:
        add(recipe_tiers.METADATA_SCHEMA, recipe_tiers.METADATA_SCHEMA, raw[recipe_tiers.METADATA_SCHEMA])
    return found


def _joins(raw: dict, schemas: Dict[str, Tuple[str, Any]], problems: List[GraphProblem]) -> Dict[str, Tuple[str, Any]]:
    held = raw.get("joins")
    found: Dict[str, Tuple[str, Any]] = {}
    if held is None:
        return found
    if not isinstance(held, dict):
        problems.append(GraphProblem("joins", "joins is a mapping of id to join"))
        return found
    for jid, body in held.items():
        path = f"joins.{jid}"
        if not isinstance(body, dict):
            problems.append(GraphProblem(path, "a join is a mapping"))
        elif jid in schemas:
            problems.append(GraphProblem(path, f"the id {jid!r} names a schema ({schemas[jid][0]}) and a join; an id names one place (D-1463)"))
        else:
            found[jid] = (path, body)
    return found


def _froms(joins: Dict[str, Tuple[str, Any]], schemas: Dict[str, Tuple[str, Any]], problems: List[GraphProblem]) -> Dict[str, List[str]]:
    """{join id: the tables of its `from:`, in the order written, each once} (D-1454: the first is the base)."""
    found: Dict[str, List[str]] = {}
    for jid, (path, body) in joins.items():
        ids: List[str] = []
        listed = body.get("from")
        if "ingredients" in body and "from" not in body:
            problems.append(GraphProblem(f"{path}.ingredients", "`ingredients` is now `from:` (a list of table ids, the first is the base); write from: [...]"))
        elif not isinstance(listed, list):
            problems.append(GraphProblem(path if listed is None else f"{path}.from", "a joined table says what it reads with from: [<the base table>, <the tables joined onto it>]"))
        for number, name in enumerate(listed if isinstance(listed, list) else [], start=1):
            where = f"{path}.from[{number}]"
            if not isinstance(name, str):
                problems.append(GraphProblem(where, "an item of from: is a table id (text)"))
            elif name not in schemas and name not in joins:
                problems.append(GraphProblem(where, f"names {name!r}, which is not a table or a joined table of this recipe"))
            elif name not in ids:
                ids.append(name)
        found[jid] = ids
    return found


def _join_steps(joins: Dict[str, Tuple[str, Any]], froms: Dict[str, List[str]], problems: List[GraphProblem]) -> None:
    """A tier-1 step of a join that names a `right_ingredient` the join's `from:` does not list would be a missing edge (checker J05)."""
    for jid, (path, body) in joins.items():
        for number, step in enumerate(recipe_tiers.step_list(body, "tier1"), start=1):
            name = step.get("right_ingredient") if isinstance(step, dict) else None
            if isinstance(name, str) and name not in froms[jid]:
                problems.append(GraphProblem(f"{path}.tier1.steps[{number}]",
                                             f"the step names right_ingredient {name!r}, which is not in the from: of join {jid!r}; list it in from:"))


def _named_places(schemas: Dict[str, Tuple[str, Any]], joins: Dict[str, Tuple[str, Any]],
                  problems: List[GraphProblem]) -> Dict[str, Tuple[str, str, str, dict, str]]:
    """{place id: (node kind T2, T3 or PS, table, path, place, parent node)} of the named places, tables first then joins, tier 2 before tier 3 within a table.
    A named T2 reads its table's T1 (D-1455); a named T3 reads the named T2 its `from:` names, of the same table (D-1470); a place "steps for this plot" reads the named T3 its `from:`
    names, of the same table, wherever the two stand under `tier3` (D-1612). A tier in the old form, an id that
    names two places (D-1463) and a named T3 that does not read a named T2 of its own table make the graph impossible."""
    found: Dict[str, Tuple[str, str, str, dict, str]] = {}
    taken: Dict[str, str] = {**{sid: path for sid, (path, _) in schemas.items()}, **{jid: path for jid, (path, _) in joins.items()}}
    for table, (table_path, body) in list(schemas.items()) + list(joins.items()):
        for tier in recipe_tiers.NAMED_TIERS:
            if recipe_tiers.is_old_tier_form(body.get(tier)):
                problems.append(GraphProblem(f"{table_path}.{tier}", f"`{tier}` holds named places (each with its ui_label and steps); this is the form before them"))
        for name, place in recipe_tiers.named_places(body, "tier2").items():
            path = f"{table_path}.tier2.{name}"
            if name in taken:
                problems.append(GraphProblem(path, f"the id {name!r} also names {taken[name]}; tables, joined tables and named places share one name space (D-1463)"))
                continue
            taken[name] = path
            if place.get("from") != table:
                problems.append(GraphProblem(f"{path}.from", f"a named T2 reads the table it sits in, {table!r} (D-1515); its from: is {place.get('from')!r}"))
                continue
            found[name] = ("T2", table, path, place, f"T1:{table}")
        for_one_plot = recipe_tiers.plot_steps_places(body)
        for name, place in recipe_tiers.named_places(body, "tier3").items():
            path = f"{table_path}.tier3.{name}"
            if name in taken:
                problems.append(GraphProblem(path, f"the id {name!r} also names {taken[name]}; tables, joined tables and named places share one name space (D-1463)"))
                continue
            taken[name] = path
            source = place.get("from")
            if name in for_one_plot:
                found[name] = (recipe_tiers.PLOT_STEPS, table, path, place, f"T3:{source}")
                continue
            if not (isinstance(source, str) and source in found and found[source][0] == "T2" and found[source][1] == table):
                problems.append(GraphProblem(f"{path}.from", f"a named T3 reads a named T2 of its own table {table!r} (D-1470); its from: is {source!r}"))
                continue
            found[name] = ("T3", table, path, place, f"T2:{source}")
    return found


def _plots(raw: dict, tables: Set[str], named: Dict[str, Tuple[str, str, str, dict, str]], problems: List[GraphProblem]) -> List[Tuple[str, str, str, dict]]:
    """[(plot id, path, the node its from: names, entry)] in the order of the recipe."""
    groups = raw.get("analysis_groups")
    found: List[Tuple[str, str, str, dict]] = []
    if groups is None:
        return found
    if not isinstance(groups, dict):
        problems.append(GraphProblem("analysis_groups", "analysis_groups is a mapping of id to group"))
        return found
    seen: Dict[str, str] = {}
    for gid, group in groups.items():
        plots = group.get("plots") if isinstance(group, dict) else None
        if not isinstance(plots, dict):
            problems.append(GraphProblem(f"analysis_groups.{gid}", "a group is a mapping with a `plots` mapping"))
            continue
        for pid, entry in plots.items():
            path = f"analysis_groups.{gid}.plots.{pid}"
            if not isinstance(entry, dict):
                problems.append(GraphProblem(path, "a plot is a mapping"))
                continue
            if pid in seen:
                problems.append(GraphProblem(path, f"the plot id {pid!r} is also written at {seen[pid]}; it is written twice and a plot id names one plot"))
                continue
            seen[pid] = path
            held = [key for key in ("tier1", "tier2", "tier3", "steps") if key in entry]
            if held:
                problems.append(GraphProblem(f"{path}.{held[0]}", "a plot holds no steps (D-1426): write them in a named place and set the plot's from: to it"))
            source = recipe_tiers.plot_from(entry)
            if source is None:
                problems.append(GraphProblem(f"{path}.target_dataset" if "target_dataset" in entry else path,
                                             "`target_dataset` is now `from:`" if "target_dataset" in entry else "the plot has no from:, so nothing to read"))
            elif not isinstance(source, str) or (source not in tables and source not in named):
                problems.append(GraphProblem(f"{path}.from", f"names {source!r}, which is not a table or a named place of this recipe"))
            elif not held:
                found.append((pid, path, f"T1:{source}" if source in tables else f"{named[source][0]}:{source}", entry))
    return found


def _cycle(reads: Dict[str, List[str]]) -> List[str]:
    """One cycle of joins (a list of ids, each reading the next, the last reading the first), or an empty list."""
    state: Dict[str, int] = {}
    trail: List[str] = []

    def visit(jid: str) -> List[str]:
        state[jid] = 1
        trail.append(jid)
        for other in reads.get(jid, []):
            if state.get(other) == 1:
                return trail[trail.index(other):]
            if state.get(other) is None:
                inner = visit(other)
                if inner:
                    return inner
        trail.pop()
        state[jid] = 2
        return []

    for jid in reads:
        if state.get(jid) is None:
            found = visit(jid)
            if found:
                return found
    return []


def _graph_order(nodes: Dict[str, Node], parents: Dict[str, List[str]]) -> List[str]:
    """A topological order; the node written earlier in the recipe comes first when several are free."""
    construction = {nid: i for i, nid in enumerate(nodes)}
    waiting = {nid: len(set(parents[nid])) for nid in nodes}
    children: Dict[str, List[str]] = {nid: [] for nid in nodes}
    for nid in nodes:
        for parent in set(parents[nid]):
            children[parent].append(nid)
    ready = [construction[nid] for nid, count in waiting.items() if count == 0]
    heapq.heapify(ready)
    names = list(nodes)
    order: List[str] = []
    while ready:
        nid = names[heapq.heappop(ready)]
        order.append(nid)
        for child in children[nid]:
            waiting[child] -= 1
            if waiting[child] == 0:
                heapq.heappush(ready, construction[child])
    return order
