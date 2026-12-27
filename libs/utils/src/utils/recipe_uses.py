"""Where a column or a place of a data analysis recipe is used: the "used in ..." list of BLUEPRINT (items 536 and 553).

A list that informs and decides nothing. It reads names: the arguments of a step that hold column names, the names INSIDE formulas (marked "in a formula", item 553; HOME's judgement of a drop
does not read them, D-1640), the keys of a join, the mapping and facets of a figure and the display names of a plot. A column is followed from where it enters (a data file, or the step that makes it)
through renames, joins and every place built from it, so that a same-named column of another table is another column.

What it cannot follow it says: a step whose effect on the column names it cannot tell (a pivot, an unnest, a step it does not know) leaves a note with every column alive there, and what
comes after is found by name only. A list that misses something without a word looks complete, so where in doubt it lists more (a text inside a formula that equals a column name is listed).

Pure: the resolved recipe (a dictionary) in, plain records out. No file, no engine, no data. What a step does to the names is read from `utils.step_effects` (one place for action names).

# @deps
# provides: method:RecipeUses.step_facts, method:RecipeUses.columns_before, method:RecipeUses.columns_of, constant:RIGHT_TABLE_PARAMS, class:RecipeUses, method:RecipeUses.origin, method:RecipeUses.changed_by, class:Origin, class:Event, class:ColumnUses, class:Use, class:PlaceReader, function:formula_refs, function:whole_table_actions, constant:MADE, constant:NAME, constant:FORMULA, constant:PATTERN, constant:ALL, constant:KEY, constant:FIGURE, constant:LABEL, constant:WRITTEN
# consumes: libs/utils/src/utils/action_names.py (JOIN_ASOF), libs/utils/src/utils/recipe_graph.py (build_graph), libs/utils/src/utils/step_effects.py (flow_of, names_read, written_names, ALL_COLUMNS_WHEN_ABSENT, FORMULA_PARAMS, NAMED_READS, VALUE_OR_FORMULA_PARAMS), libs/utils/src/utils/join_keys.py (key_columns, suffix_of), libs/utils/src/utils/plan_book.py (is_pattern), libs/utils/src/utils/recipe_tiers.py, libs/utils/src/utils/plot_text_check.py (facet_variables), libs/utils/src/utils/step_words.py (Known)
# consumed_by: app/blueprint/used_lists.py, app/blueprint/screen_model.py, app/tests/test_blueprint_column_offers.py, libs/utils/src/utils/lineage_data.py, libs/utils/src/utils/recipe_guide.py, app/modules/audit_tiers.py, libs/utils/tests/test_recipe_uses.py
# doc: .claude/design/spaces/BLUEPRINT.md
# @end_deps
"""
from __future__ import annotations

import ast
import re
from dataclasses import dataclass, replace
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Set, Tuple

from utils import action_names, join_keys, recipe_tiers, step_effects
from utils.component_names import is_family
from utils.plan_book import is_pattern
from utils.plot_text_check import FACET_PARAMETERS, facet_variables
from utils.step_texts import COLUMN_TEXTS
from utils.recipe_graph import RecipeGraph, RecipeGraphError, build_graph
from utils.step_words import Known

# How a column is used.
NAME, FORMULA, PATTERN, ALL, KEY, FIGURE, LABEL, WRITTEN, MADE = "name", "formula", "pattern", "all", "key", "figure", "label", "written", "made"

# Functions of `pl` whose text arguments are values, not column names; every other text argument of a `pl` function names a column.
_PL_VALUE_FUNCTIONS = ("lit",)
# Functions of `pl` that take columns without naming them when they are given no name: by type (`pl.col(pl.Float64)`) or by position.
_PL_UNNAMED_FUNCTIONS = ("col", "first", "last", "nth")
# Methods whose text arguments name columns.
_COLUMN_METHODS = ("over", "sort_by", "then", "otherwise", "top_k_by", "bottom_k_by")
# Methods (and namespaces) whose text arguments are values or new names.
_VALUE_METHODS = ("is_in", "replace", "replace_strict", "fill_null", "fill_nan", "alias", "eq", "ne", "eq_missing", "ne_missing", "gt", "ge", "lt", "le", "is_between", "cast", "round", "clip")
_VALUE_NAMESPACES = ("str", "dt", "name", "cat", "list", "arr", "bin")
_QUOTED = re.compile(r"""(['"])((?:(?!\1).)*)\1""")


def _texts(node: ast.AST) -> Iterable[str]:
    """The text constants of an argument: a text, or a list, tuple or set of texts."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        yield node.value
    elif isinstance(node, (ast.List, ast.Tuple, ast.Set)):
        for item in node.elts:
            yield from _texts(item)


def _chain(node: ast.AST) -> List[str]:
    """The attribute names of `a.b.c`, from the root name on; empty when the root is not a plain name."""
    found: List[str] = []
    while True:
        if isinstance(node, ast.Attribute):
            found.append(node.attr)
            node = node.value
        elif isinstance(node, ast.Call):
            node = node.func
        elif isinstance(node, ast.Name):
            return [node.id] + found[::-1]
        else:
            return []


def formula_refs(text: str) -> Tuple[Set[str], Set[str], bool, List[str]]:
    """(column names the formula certainly reads, other texts that may name a column, whether it takes every column, the column patterns it uses). A formula that is not Python gives its
    quoted texts as names."""
    certain: Set[str] = set()
    loose: Set[str] = set()
    patterns: List[str] = []
    everything = False
    try:
        tree = ast.parse(text.strip(), mode="eval")
    except (SyntaxError, ValueError, RecursionError):
        return {m.group(2) for m in _QUOTED.finditer(text) if m.group(2)}, set(), False, []

    def add(names: Iterable[str]) -> None:
        for name in names:
            if is_pattern(name):
                patterns.append(name)
            elif name:
                certain.add(name)

    def walk(node: ast.AST, value: bool) -> None:
        nonlocal everything
        if isinstance(node, ast.Constant):
            if isinstance(node.value, str) and not value and node.value:
                loose.add(node.value)
            return
        if isinstance(node, ast.Attribute):
            holder = node.value                                                 # pl.col.name, written so: not a method chained on pl.col("x")
            if isinstance(holder, ast.Attribute) and holder.attr == "col" and isinstance(holder.value, ast.Name) and holder.value.id == "pl":
                certain.add(node.attr)
            walk(node.value, value)
            return
        if isinstance(node, ast.Compare):
            for side in (node.left, *node.comparators):
                walk(side, True)
            return
        if isinstance(node, ast.Call):
            chain = _chain(node.func)
            method = node.func.attr if isinstance(node.func, ast.Attribute) else ""
            arguments = [*node.args, *(k.value for k in node.keywords)]
            of_pl = len(chain) == 2 and chain[0] == "pl"
            if chain[:1] == ["cs"] or (of_pl and chain[1] in ("all", "exclude")) or (chain[:2] == ["pl", "selectors"]):
                everything = True
            if of_pl and chain[1] in _PL_UNNAMED_FUNCTIONS and not any(True for a in arguments for _ in _texts(a)):
                everything = True
            namespace = node.func.value.attr if isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Attribute) else ""
            takes_columns = (of_pl and chain[1] not in _PL_VALUE_FUNCTIONS) or method in _COLUMN_METHODS
            holds_value = (of_pl and chain[1] in _PL_VALUE_FUNCTIONS) or method in _VALUE_METHODS or namespace in _VALUE_NAMESPACES
            for position, argument in enumerate(arguments):
                if takes_columns and not (of_pl and chain[1] == "format" and position == 0):
                    add(_texts(argument))
                walk(argument, holds_value or takes_columns)
            walk(node.func, value)
            return
        for child in ast.iter_child_nodes(node):
            walk(child, value)

    walk(tree.body, False)
    return certain, loose - certain, everything, patterns


@dataclass(frozen=True)
class Use:
    """One use. `node`: the place (a node id of the recipe graph); `step`: the number of the step in the place's list (from 1), None for a figure or a display name; `action`: the step's
    action; `how`: NAME, FORMULA, PATTERN, ALL, KEY, FIGURE, LABEL or WRITTEN; `name`: the name the column has there; `makes`: the columns a formula that reads it writes."""
    node: str
    step: Optional[int]
    action: str
    how: str
    name: str
    makes: Tuple[str, ...] = ()


@dataclass(frozen=True)
class ColumnUses:
    """The uses of one column, in the order of the recipe. `cannot_follow`: sentences that say what the app could not follow (the list may miss a use). `by_name`: the column was not found at the
    place asked, so every column of that name is listed."""
    uses: Tuple[Use, ...]
    cannot_follow: Tuple[str, ...] = ()
    by_name: bool = False
    made: Tuple[Use, ...] = ()           # the steps that make the column: said beside the list, not counted as uses


def whole_table_actions(schemas: Mapping[str, Mapping]) -> frozenset:
    """The actions that replace every column by one value computed from it, read from the action registry's forms (`app.shared.catalogues.action_schemas()`): the category is aggregation and
    the form asks for no column. No list of names is typed here, so a new summary of that category is known at once."""
    return frozenset(name for name, form in schemas.items()
                     if form.get("category") == "aggregation" and not any(p.get("widget") in ("column_selector", "mapping") for p in (form.get("params") or {}).values()))


@dataclass(frozen=True)
class PlaceReader:
    """A place that reads a place directly: `kind` is join, place (a named place) or figure; `node` its node id."""
    node: str
    kind: str


@dataclass(frozen=True)
class Event:
    """One thing that happens to a column: `kind` "source" (a column of a file: `number` None, `field` its definition), "made", "changed" or "replaced" (another meaning under the old name) (by the step `number` of `node`), or "text" (the step
    writes an explanation, `text`)."""
    ident: int
    node: str
    number: Optional[int]
    kind: str
    name: str
    text: str = ""
    field: Optional[Mapping] = None


@dataclass(frozen=True)
class Origin:
    """Where the column of one place comes from (`RecipeUses.origin`). `events`: what happens to it on the way to the place, in the order of the lineage; `from_data`: its name comes from the
    data, the recipe does not list it."""
    events: Tuple[Event, ...] = ()
    from_data: bool = False
    sides: Tuple[Tuple[Optional[str], "Origin"], ...] = ()      # (table id, origin) of the two columns a full join put into this one; None: the table before the join


class _Table:
    """The columns at one point: name to column identity. `open`: there may be columns the recipe does not name. `only_read`: names a step reads that no table declares
    and no step makes (a misspelled name is one): their uses are listed, but they are not told as columns."""

    def __init__(self, names: Optional[Mapping[str, int]] = None, open_: bool = False, suffixed: Sequence = (), no_nan: Iterable[str] = (), decimal: Iterable[str] = ()) -> None:
        self.names: Dict[str, int] = dict(names or {})
        self.open = open_
        self.suffixed: List[Tuple[str, "_Table"]] = list(suffixed)          # (suffix, right table) of the joins whose clashes the recipe cannot tell
        self.no_nan: Set[str] = set(no_nan)                                 # names whose declared type cannot hold NaN and that no step has written
        self.decimal: Set[str] = set(decimal)                               # names whose declared type is a decimal number, likewise
        self.only_read: Set[str] = set()

    def copy(self) -> "_Table":
        found = _Table(self.names, self.open, self.suffixed, self.no_nan, self.decimal)
        found.only_read = set(self.only_read)
        return found

    def known(self, joined: Optional[Known] = None) -> Known:
        names = tuple(n for n in self.names if n not in self.only_read)
        return Known(names, not self.open, joined, frozenset(self.no_nan), frozenset(self.decimal))


def _keys_dropped(step: Mapping, how: Any, left_keys: Sequence[str], right_keys: Sequence[str]) -> Tuple[Set[str], Set[str]]:
    """The key names a join takes away: (from the table, from the joined table). Which side loses its keys depends on the kind of join and on
    `coalesce`; the rules are what Polars does with the app's join actions, held by a test that runs the real joins (test_recipe_uses_join.py)."""
    merge = step.get("coalesce")
    if step.get("action") == action_names.JOIN_ASOF:
        by = step.get("by", step.get("by_right"))                                        # the `by` columns of the joined table are always dropped
        n_by = 1 if isinstance(by, str) else len(_as_list(by))
        on = len(right_keys) - n_by
        same = set() if merge is False else {b for a, b in zip(left_keys[:on], right_keys[:on]) if a == b}
        return set(), same | set(right_keys[on:])
    if merge is False or (how == "full" and merge is not True):
        return set(), set()
    if how == "right":
        return set(left_keys), set()
    return set(), set(right_keys)


def _plain_names(value) -> Tuple[str, ...]:
    """The names a step lists, when each is a name as written; () for a pattern or another form."""
    names = [value] if isinstance(value, str) else value if isinstance(value, list) else []
    return tuple(names) if all(isinstance(n, str) and n != "*" and not is_pattern(n) for n in names) else ()


def _as_list(value: Any) -> list:
    """`value` when the recipe writes a list there; else an empty one (the recipe check says what is wrong with it)."""
    return value if isinstance(value, list) else []


# Parameters of a step that name columns of the table it joins in (`right_ingredient`), not of its own table. A new join action with a column parameter must say which table it reads
# (test_column_offers.py).
RIGHT_TABLE_PARAMS = ("right_on", "by_right")


class RecipeUses:
    """The uses of every column and place of one recipe (a resolved recipe). `problem` is a sentence when the recipe cannot be read as connected places; then nothing is listed."""

    def __init__(self, raw: Any, whole_table: Iterable[str]) -> None:
        """`whole_table`: the actions that take every column (`whole_table_actions` of the registry's forms)."""
        self.whole_table = frozenset(whole_table)
        self.raw = raw
        self.problem = ""
        self.graph: Optional[RecipeGraph] = None
        self._parent: List[int] = []                                            # union-find over column identities
        self._uses: List[Tuple[int, Use]] = []
        self._made: List[Tuple[int, Use]] = []
        self._events: List[Event] = []
        self._sides: Dict[int, Tuple[Tuple[Optional[str], int], ...]] = {}      # a column that holds the values of two: (table id, identity) of each
        self._unsure: Set[int] = set()                                          # columns of a join whose side the recipe does not tell
        self._changed: Dict[Tuple[str, int], Optional[frozenset]] = {}          # (node, step index): the names the step makes or changes; None: the app cannot tell
        self._notes: Dict[int, List[str]] = {}
        # A step that takes every column is one record, not one per column: the columns it took (one dictionary for steps with equal columns) and what it is.
        self._whole: List[Tuple[Dict[str, int], str, int, str, Tuple[str, ...]]] = []
        self._whole_notes: List[Tuple[Dict[str, int], str]] = []
        self._columns: Dict[str, int] = {}                                      # the last such dictionary
        self._named: Dict[str, Set[int]] = {}                                   # every identity that ever had a name
        self._end: Dict[str, _Table] = {}
        self._lazy: Dict[Tuple[str, str], int] = {}
        self._facts: Dict[str, List[Known]] = {}                                # per node, the columns before each step of its list
        try:
            self.graph = build_graph(raw)
        except (RecipeGraphError, KeyError, TypeError, AttributeError) as error:
            first = error.problems[0].message if isinstance(error, RecipeGraphError) else type(error).__name__
            self.problem = f"The app cannot follow this recipe from table to table ({first}), so it cannot list where things are used."
            return
        for node_id in self.graph.nodes():
            self._walk(node_id)

    # ------------------------------------------------------------------ the columns at a point
    def columns_before(self, node_id: str, index: int) -> Optional[Known]:
        """The columns of the table before step `index` (from 0; the number of steps: after the last) of a place (`T1:x`, `T2:x`, `T3:x`), by the names the recipe declares
        or a step makes; a name that a step only reads is not one.
        `complete` False: there may be columns the recipe does not name. None when the recipe has no such place."""
        facts = self._facts.get(node_id)
        if facts is None or node_id not in self._end or index < 0:
            return None
        return facts[index] if index < len(facts) else self._end[node_id].known()

    def columns_of(self, table_id: str) -> Optional[Known]:
        """The declared columns at the end of the tier 1 of a table or a joined table; None when the recipe has none of that name."""
        end = self._end.get(f"T1:{table_id}")
        return None if end is None else end.known()

    # ------------------------------------------------------------------ identities
    def _new(self, name: str) -> int:
        self._parent.append(len(self._parent))
        ident = len(self._parent) - 1
        self._named.setdefault(name, set()).add(ident)
        return ident

    def _find(self, ident: int) -> int:
        while self._parent[ident] != ident:
            self._parent[ident] = self._parent[self._parent[ident]]
            ident = self._parent[ident]
        return ident

    def _union(self, first: int, second: int) -> None:
        a, b = self._find(first), self._find(second)
        if a != b:
            self._parent[b] = a

    def _get(self, table: _Table, scope: str, name: str) -> int:
        """The identity of `name` in `table`; a name the recipe did not tell before gets one (a column of the file, of a step the app did not follow, or a misspelled one)
        and is marked as only read."""
        ident = table.names.get(name)
        if ident is None:
            for suffix, right in table.suffixed:
                if name.endswith(suffix) and name[: -len(suffix)] in right.names:
                    ident = right.names[name[: -len(suffix)]]
                    if name[: -len(suffix)] in right.only_read:
                        table.only_read.add(name)
                    break
            if ident is None:
                ident = self._lazy.get((scope, name))
                if ident is None:
                    ident = self._lazy[(scope, name)] = self._new(name)
                table.only_read.add(name)
            table.names[name] = ident
            self._named.setdefault(name, set()).add(ident)
        return ident

    def _note(self, idents: Iterable[int], text: str) -> None:
        for ident in idents:
            notes = self._notes.setdefault(ident, [])
            if text not in notes:
                notes.append(text)

    def _use(self, ident: int, use: Use) -> None:
        self._uses.append((ident, use))

    def _columns_now(self, table: _Table) -> Dict[str, int]:
        if self._columns != table.names:
            self._columns = dict(table.names)
        return self._columns

    # ------------------------------------------------------------------ the walk
    def _walk(self, node_id: str) -> None:
        node = self.graph.node(node_id)
        parents = self.graph.parents(node_id)
        if node.kind == "DS":
            self._end[node_id] = self._source(node.name)
            return
        table = self._end[parents[0]].copy() if parents else _Table(open_=True)
        if node.kind == "P":
            self._figure(node_id, node.name, table)
            return
        scope = node.table or node.name
        facts = self._facts.setdefault(node_id, [])
        for number, step in enumerate(node.steps, start=1):
            facts.append(table.known(self._joined(step)))
            if isinstance(step, Mapping):
                before, known = table, len(self._parent)
                table = self._step(node_id, scope, number, step, table)
                self._record(node_id, number, step, before, table, known)
        self._end[node_id] = table

    def _record(self, node_id: str, number: int, step: Mapping, before: _Table, after: _Table, known: int) -> None:
        """What step `number` makes, changes and explains, as events; `known`: the number of identities before the step."""
        flow = step_effects.flow_of(step, tuple(before.names))
        joining = flow.join
        made = {name for name, ident in after.names.items() if ident >= known and name not in after.only_read} if not joining else set()
        changed: Set[str] = set()
        short = False
        if not joining:
            values, short = step_effects.changed_values(step, tuple(before.names))
            acted = set(flow.made) | set(values)
            changed = {name for name in acted if name in before.names and after.names.get(name) == before.names[name]}
        replaced: Set[str] = set()
        action = step.get("action")
        if action in step_effects.OTHER_MEANING:                             # `describe` puts statistics in every column; it is not in `changed`
            replaced = set(before.names) & set(after.names) if action == action_names.DESCRIBE else changed
            changed = changed - replaced
        for kind, names in (("made", made), ("changed", changed), ("replaced", replaced)):
            self._events.extend(Event(after.names[name], node_id, number, kind, name) for name in sorted(names))
        texts = step.get(COLUMN_TEXTS)
        if isinstance(texts, Mapping):
            self._events.extend(Event(after.names[str(name)], node_id, number, "text", str(name), text=" ".join(text.split()))
                                for name, text in texts.items() if str(name) in after.names and isinstance(text, str) and text.strip())
        changed = changed | replaced
        brought = set(after.names) - set(before.names) | {new for _, new in flow.renamed}     # a rename that swaps two names brings no new name
        told = not flow.lost and not (after.open and (joining or short))
        self._changed[(node_id, number - 1)] = frozenset(made | changed | brought) if told else None

    def changed_by(self, node_id: str, index: int) -> Optional[frozenset]:
        """The column names step `index` (from 0) of a place makes or changes (a join: those it brings); None when the app cannot tell."""
        return self._changed.get((node_id, index))

    def origin(self, node_id: str, name: str) -> Origin:
        """Where the data of the column `name` of the place `node_id` comes from and what happens to it on the way. A join that puts the values of two columns into one
        gives the two `sides`; when the app cannot tell whose data a column holds, nothing is said."""
        table = self._end.get(node_id)
        if self.graph is None or table is None:
            return Origin()
        ident = table.names.get(name)
        if ident is None:
            return Origin(from_data=table.open)
        if ident in self._unsure:
            return Origin()
        behind = self.graph.lineage_back(node_id)
        upstream = {*behind, node_id}
        depth = {nid: (len(self.graph.lineage_back(nid)), place) for place, nid in enumerate(self.graph.nodes()) if nid in upstream}

        def of(ident: int) -> Origin:
            events = tuple(sorted((e for e in self._events if e.node in upstream and e.ident == ident), key=lambda e: (*depth[e.node], e.number or 0)))
            sides = tuple((label, of(source)) for label, source in self._sides.get(ident, ()))
            started = sides or any(e.kind in ("source", "made") for e in events)
            return Origin(events, from_data=not started and table.open, sides=sides)

        return of(ident)

    def _joined(self, step: Any) -> Optional[Known]:
        """The columns of the table a join brings in, for a table of the data only: the names of a joined table may miss the key copy a full join keeps."""
        other = step.get("right_ingredient") if isinstance(step, Mapping) else None
        right = self._end.get(f"T1:{other}") if isinstance(other, str) and other in recipe_tiers.schema_bodies(self.raw) else None
        return None if right is None else right.known()

    def _source(self, table_id: str) -> _Table:
        body = recipe_tiers.schema_bodies(self.raw).get(table_id) or {}
        fields = body.get("input_fields")
        table = _Table(open_=not (isinstance(fields, Mapping) and fields))
        for name in (fields if isinstance(fields, Mapping) else []):
            table.names[str(name)] = self._new(str(name))
            self._events.append(Event(table.names[str(name)], f"DS:{table_id}", None, "source", str(name), field=fields[name] if isinstance(fields[name], Mapping) else None))
            kind = fields[name].get("type") if isinstance(fields[name], Mapping) else None
            if isinstance(kind, str):
                (table.decimal if kind.startswith("Float") else table.no_nan).add(str(name))
        completion = body.get("completion")
        marker = completion.get("marker") if isinstance(completion, Mapping) else None
        if isinstance(marker, str) and marker not in table.names:
            table.names[marker] = self._new(marker)
        return table

    def _step(self, node_id: str, scope: str, number: int, step: Mapping, table: _Table) -> _Table:
        action = step.get("action") if isinstance(step.get("action"), str) else ""
        if not action:
            self._whole_notes.append((self._columns_now(table), f"Step {number} of {node_id.partition(':')[2]} has no action name the app can read; what comes after is found by name only."))
            table.open = True
            return table
        flow = step_effects.flow_of(step, tuple(table.names))
        if flow.join:
            return self._join(node_id, scope, number, step, table)
        self._reads(node_id, scope, number, step, table)
        if action in self.whole_table:
            self._whole.append((self._columns_now(table), node_id, number, action, ()))
        written = step_effects.written_names(step)
        if flow.lost:
            where = f"From step {number} ({action}) of {node_id.partition(':')[2]} on, the app cannot follow every column: {flow.lost}. What comes after is found by name only."
            self._whole_notes.append((self._columns_now(table), where))
        after = table.copy()
        if flow.renamed:
            moved = {old: self._get(table, scope, old) for old, _ in flow.renamed}
            after.names = {n: i for n, i in table.names.items() if n not in moved}
            for old, new in flow.renamed:
                after.names[new] = moved[old]
                after.only_read.discard(new)
                if (scope, new) in self._lazy:
                    self._union(self._lazy[(scope, new)], moved[old])
                self._named.setdefault(new, set()).add(moved[old])
        if flow.only is not None:
            after.names = {n: self._get(table, scope, n) for n in flow.only}
            after.open = False
        for name in flow.gone:
            after.names.pop(name, None)
        for name in flow.made:
            after.only_read.discard(name)
            old = table.names.get(name)
            if old is None:
                after.names[name] = self._new(name)
                if (scope, name) in self._lazy:
                    self._union(self._lazy[(scope, name)], after.names[name])
                self._made.append((after.names[name], Use(node_id, number, action, MADE, name)))
            else:
                after.names[name] = old
                if name not in written:                                        # a formula writes a column that is there: it is computed again
                    self._use(old, Use(node_id, number, action, WRITTEN, name))
        if flow.lost:
            after.open = True
        if action in (action_names.UNPIVOT, action_names.PIVOT):
            self._reshaped(node_id, scope, number, step, table, after)
        self._kinds(step, action, flow, written, table, after)
        return after

    @staticmethod
    def _kinds(step: Mapping, action: str, flow, written, table: _Table, after: _Table) -> None:
        """Which columns still have a told kind (decimal or not) after a step: row steps keep it, a rename moves it, a cast sets it; any other step may write another kind."""
        renamed = {new for _, new in flow.renamed}
        cast = _plain_names(step.get("columns")) if action == action_names.CAST and not written else ()
        keeps = action in join_keys.ROW_STEPS or action in (action_names.DROP, action_names.SELECT, action_names.RENAME, action_names.WITH_COLUMNS)
        for attr in ("no_nan", "decimal"):
            held = getattr(after, attr)
            moved = {new for old, new in flow.renamed if old in getattr(table, attr)}
            setattr(after, attr, moved | (held - set(flow.made) - renamed) if keeps else held - set(cast) if cast else set())
        if cast and isinstance(step.get("dtype"), str):
            (after.decimal if step["dtype"].startswith("Float") else after.no_nan).update(cast)

    def _reshaped(self, node_id: str, scope: str, number: int, step: Mapping, table: _Table, after: _Table) -> None:
        """The columns a pivot or an unpivot certainly takes away. An unpivot leaves its index columns and the two it makes, nothing else; a pivot
        with an index leaves the index columns and columns whose names come from the data."""
        action, index = step.get("action"), step.get("index")
        if index is None and action == action_names.PIVOT:
            return                                                             # every column that is neither `on` nor `values` stays
        texts = [index] if isinstance(index, str) else [t for t in _as_list(index) if isinstance(t, str)]
        stays = [n for t in texts for n in (_taken(t, table.names) if is_pattern(t) else (t,))]
        made = [str(step.get("variable_name") or "variable"), str(step.get("value_name") or "value")] if action == action_names.UNPIVOT else []
        kept = {n: self._get(table, scope, n) for n in stays}
        kept.update({n: after.names[n] if n in after.names else self._new(n) for n in made})
        after.only_read.difference_update(made)
        if made:
            listed = step.get("on")
            on = [listed] if isinstance(listed, str) else [t for t in listed if isinstance(t, str)] if isinstance(listed, list) else []
            stacked = [n for t in on for n in (_taken(t, table.names) if is_pattern(t) else (t,))] if on else [n for n in table.names if n not in stays]
            place = node_id.partition(":")[2]
            self._note([self._get(table, scope, n) for n in stacked],
                       f"At step {number} of {place} its values go into the column {made[1]}: see the uses of {made[1]}.")
        after.names = kept
        if action == action_names.UNPIVOT:
            after.open = table.open and any(is_pattern(t) for t in texts)

    def _reads(self, node_id: str, scope: str, number: int, step: Mapping, table: _Table) -> None:
        """Every column of `table` the step reads, recorded."""
        action = step.get("action") if isinstance(step.get("action"), str) else ""
        found: Dict[str, Tuple[str, Tuple[str, ...]]] = {}

        def add(name: str, how: str, makes: Tuple[str, ...] = ()) -> None:
            before = found.get(name)
            found[name] = (before[0] if before else how, tuple(dict.fromkeys((before[1] if before else ()) + makes)))

        every: List[Tuple[str, ...]] = []                       # what each reading of every column makes
        columns = self._columns_now(table)                      # before a name that is only read is added

        for text in step_effects.named_texts(step):
            if "pl." in text:
                self._formula(text, table, add, (), every)
            elif is_pattern(text):
                for name in _taken(text, table.names):
                    add(name, PATTERN)
            else:
                add(text, NAME)
        for param, types in step_effects.ALL_COLUMNS_WHEN_ABSENT.get(action, {}).items():
            if step.get(param) is None:
                every.append(())
        value = step.get(step_effects.VALUE_OR_FORMULA_PARAMS.get(action, ""))
        if isinstance(value, str) and "pl." in value:
            self._formula(value, table, add, (), every)
        for param in step_effects.FORMULA_PARAMS.get(action, ()):
            held = step.get(param)
            if isinstance(held, Mapping):
                for target, text in held.items():
                    if isinstance(text, str):
                        self._formula(text, table, add, (str(target),), every)
            elif isinstance(held, (list, str)):
                for text in [held] if isinstance(held, str) else held:
                    if isinstance(text, str):
                        self._formula(text, table, add, (), every)
        if every:
            self._whole.append((columns, node_id, number, action, tuple(dict.fromkeys(m for made in every for m in made))))
        for name, (how, makes) in found.items():
            self._use(self._get(table, scope, name), Use(node_id, number, action, how, name, tuple(m for m in makes if m != name)))

    @staticmethod
    def _formula(text: str, table: _Table, add, makes: Tuple[str, ...], every: List[Tuple[str, ...]]) -> None:
        certain, loose, everything, patterns = formula_refs(text)
        for name in certain | {n for n in loose if n in table.names}:
            add(name, FORMULA, makes)
        for pattern in patterns:
            for name in _taken(pattern, table.names):
                add(name, PATTERN, makes)
        if everything:
            every.append(makes)

    def _join(self, node_id: str, scope: str, number: int, step: Mapping, table: _Table) -> _Table:
        action = step.get("action")
        other = step.get("right_ingredient")
        right = self._end.get(f"T1:{other}")
        if right is None:
            self._whole_notes.append((self._columns_now(table), f"Step {number} of {node_id.partition(':')[2]} joins a table the app cannot find; what comes after is found by name only."))
            table.open = True
            return table
        left_keys, right_keys = join_keys.key_columns(step)
        left_ids = [self._get(table, scope, k) for k in left_keys]
        right_ids = [self._get(right, str(other), k) for k in right_keys]
        for name, ident in [*zip(left_keys, left_ids), *zip(right_keys, right_ids)]:
            self._use(ident, Use(node_id, number, action, KEY, name))
        for left_id, right_id in zip(left_ids, right_ids):
            self._union(left_id, right_id)
        how = step.get("how", "left")
        after = table.copy()
        if how in ("semi", "anti"):
            return after
        suffix = join_keys.suffix_of(step)
        if not isinstance(suffix, str):
            suffix = join_keys.suffix_of({})
        gone_left, gone_right = _keys_dropped(step, how, left_keys, right_keys)
        if how == "full" and step.get("coalesce") is True:                     # one column holds the values of both keys
            for name, left_id, right_id in zip(left_keys, left_ids, right_ids):
                after.names[name] = self._new(name)
                self._union(left_id, after.names[name])
                self._sides[after.names[name]] = ((None, left_id), (str(other), right_id))
        for name in gone_left:
            after.names.pop(name, None)
            after.no_nan.discard(name)
            after.decimal.discard(name)
        for name, ident in right.names.items():
            if name in gone_right:
                continue
            target = name + suffix if name in after.names else name
            if table.open and name not in table.names:                        # the table may hold this name already: then it keeps its own and this one gets the suffix
                alias = self._new(target)
                self._union(ident, alias)
                self._unsure.add(alias)
                ident = alias
            after.names[target] = ident
            (after.only_read.add if name in right.only_read else after.only_read.discard)(target)
            self._named.setdefault(target, set()).add(ident)
            for marks, brought in ((after.no_nan, right.no_nan), (after.decimal, right.decimal)):
                marks.discard(target)
                if name in brought:                                            # a join brings a column with its type
                    marks.add(target)
        if right.open:
            after.open = True
        if table.open:
            after.suffixed.append((suffix, right))
        if step.get("predicates"):
            self._reads(node_id, scope, number, step, after)
        return after

    def _figure(self, node_id: str, plot_id: str, table: _Table) -> None:
        entry = recipe_tiers.plot_entries(self.raw).get(plot_id) or {}
        scope = self.graph.node(node_id).table or plot_id
        found: Dict[str, str] = {}

        def add(value: Any) -> None:
            if isinstance(value, str) and value:
                if value in table.names or not re.search(r"[()+*/ ]", value):
                    found.setdefault(value, FIGURE)
                else:
                    for word in re.findall(r"\w+", value):
                        if word in table.names:
                            found.setdefault(word, FORMULA)

        def mappings(mapping: Any) -> None:
            for value in (mapping.values() if isinstance(mapping, Mapping) else []):
                add(value)

        mappings(entry.get("mapping"))
        facet = entry.get("facet_by")
        for value in facet if isinstance(facet, list) else [facet]:
            add(value)
        for item in _as_list(entry.get("filters")):
            if isinstance(item, Mapping):
                add(item.get("column"))
        for layer in _as_list(entry.get("layers")):
            if not isinstance(layer, Mapping):
                continue
            params = layer.get("params") if isinstance(layer.get("params"), Mapping) else {}
            mappings(params.get("mapping"))
            if is_family(str(layer.get("name") or ""), "facet"):
                for key in FACET_PARAMETERS:
                    if key in params:
                        for value in facet_variables(params[key]):
                            add(value)
        for name, how in found.items():
            self._use(self._get(table, scope, name), Use(node_id, None, "", how, name))
        labels = entry.get("labels")
        for name in (labels if isinstance(labels, Mapping) else []):
            if str(name) in table.names:
                self._use(table.names[str(name)], Use(node_id, None, "", LABEL, str(name)))

    # ------------------------------------------------------------------ the answers
    def step_facts(self, node_id: str) -> Tuple[Optional[Known], ...]:
        """The columns before each step of a place, one entry per step of the graph's node, for the words of the step (`utils.step_words`);
        None for every step when the recipe cannot be followed."""
        steps = len(self.graph.node(node_id).steps) if self.graph is not None and self.graph.has_node(node_id) else 0
        facts = self._facts.get(node_id, [])
        return tuple(facts) if len(facts) == steps else (None,) * steps

    def columns_at(self, node_id: str) -> Tuple[str, ...]:
        """The column names the recipe tells at the end of a place (a source file: its fields), in their order. Not all of a file's columns when the recipe names none."""
        table = self._end.get(node_id)
        if table is None:
            return ()
        return tuple(table.names)

    def column(self, node_id: str, name: str) -> ColumnUses:
        """Where the column `name` of the place `node_id` is used."""
        if self.problem:
            return ColumnUses((), (self.problem,))
        table = self._end.get(node_id)
        by_name = table is None or name not in table.names
        wanted = {self._find(i) for i in (self._named.get(name, ()) if by_name else (table.names[name],))}
        listed = self._with_every_column(list(dict.fromkeys(use for ident, use in self._uses if self._find(ident) in wanted)), wanted)
        read = {(u.node, u.step) for u in listed if u.how != WRITTEN}                       # a step that reads and writes a column is one line
        uses = tuple(u for u in listed if u.how != WRITTEN or (u.node, u.step) not in read)
        notes: List[str] = []
        for ident, texts in self._notes.items():
            if self._find(ident) in wanted:
                notes.extend(t for t in texts if t not in notes)
        for columns, text in self._whole_notes:
            if text not in notes and any(self._find(i) in wanted for i in columns.values()):
                notes.append(text)
        if by_name:
            notes.append(f"The app cannot say from the recipe where the column {name} of this place comes from: every column called {name} is listed.")
        order = {nid: i for i, nid in enumerate(self.graph.nodes())}
        made = tuple(dict.fromkeys(use for ident, use in self._made if self._find(ident) in wanted))
        return ColumnUses(tuple(sorted(uses, key=lambda u: (order.get(u.node, len(order)), u.step or 0))), tuple(notes), by_name, made)

    def _with_every_column(self, listed: List[Use], wanted: Set[int]) -> List[Use]:
        """`listed` with the uses by the steps that take every column; a step that also names the column stays one line."""
        named = {(u.node, u.step, u.name): at for at, u in enumerate(listed) if u.how in (NAME, FORMULA, PATTERN)}
        found = list(listed)
        for columns, node_id, number, action, makes in self._whole:
            for name, ident in columns.items():
                if self._find(ident) not in wanted:
                    continue
                made = tuple(m for m in makes if m != name)
                at = named.get((node_id, number, name))
                if at is None:
                    found.append(Use(node_id, number, action, ALL, name, made))
                else:
                    found[at] = replace(found[at], makes=tuple(dict.fromkeys(found[at].makes + made)))
        return list(dict.fromkeys(found))

    def place(self, node_id: str) -> Tuple[PlaceReader, ...]:
        """The places that read the place `node_id` directly (a source file: what reads its tier 1)."""
        if self.graph is None or not self.graph.has_node(node_id):
            return ()
        if node_id.startswith("DS:"):
            node_id = "T1:" + node_id[3:]
        found = []
        for child in self.graph.children(node_id):
            node = self.graph.node(child)
            found.append(PlaceReader(child, "figure" if node.kind == "P" else "join" if node.kind == "T1" else "place"))
        return tuple(found)

    def figures(self, node_id: str) -> Tuple[str, ...]:
        """The figures built from a place, directly or through other places."""
        if self.graph is None or not self.graph.has_node(node_id):
            return ()
        return tuple(self.graph.plots_reading(node_id))


def _taken(pattern: str, names: Iterable[str]) -> Tuple[str, ...]:
    """The names a column pattern takes (`*`, `^...$`), by the engine's own reading."""
    from utils.polars_types import columns_taken
    return tuple(columns_taken(pattern, tuple(names)))
