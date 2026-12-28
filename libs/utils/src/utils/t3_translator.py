# engine: python-polars (writes the Polars filter and drop actions of an audit step)
"""
Audit node -> recipe-action translator (ADR-097 decision 4, REPRO-TRANSLATOR-1, issue #47; the only translation, shared by the audit copy and the export).

Translates ONE committed audit node of HOME (a row filter, an exclusion by key or a column drop) into the registered wrangling action (or actions) that stand for it. The audit
copy of the recipe (`utils.audit_copy`, built by `app/modules/audit_places.py`) writes the result as the audit step of the node, at the place of the node (the tier 1 or tier 2
of a table, a named T3); the saved steps of a session hold the same nodes (the export writes no recipe with them baked in, ADR-108). The three
tiers are one mechanism: the former fork of a join per plot (`build_mode2_recipe`, which wrote the steps of a plot into a private copy of its join) is gone, and with it the
"skipped" plots: a node that cannot be translated raises `UntranslatableNode` where the step is written, so no step is ever left out.

Pure (stdlib and the shared `utils.filter_values`, which reads a value against a dtype name; it builds no table) - Two-Category Law, no Shiny.

Engine-coverage note (closed in #52): all eight filter ops (`eq`, `ne`, `gt`, `ge`, `lt`, `le`, `in`, `not_in`) and `between` are translatable; the approximation of a strict `gt`
as an inclusive `ge` is not made (it would silently include one boundary value).
"""
from __future__ import annotations

from utils import action_names
from utils.filter_values import FilterValueError, read_filter_value, HAS_VALUE, is_decimal, kind_of
from utils.filter_words import value_text
from utils.na_choice import na_of

# @deps
# provides: function:translate_t3_node, class:UntranslatableNode, function:node_words
# consumes: libs/utils/src/utils/na_choice.py (stdlib only), libs/utils/src/utils/filter_values.py, libs/utils/src/utils/filter_words.py (value_text)
# consumed_by: app/modules/audit_places.py (audit_copy_for, node_words), libs/utils/tests/test_t3_translator.py
# doc: .claude/knowledge/architecture_decisions.md#ADR-097, .claude/design/reproducible_export_design.md#4D
# @end_deps


class UntranslatableNode(Exception):
    """An audit node whose type/op has no registered-action equivalent today.

    Callers must treat this as "the step cannot be written, surface why" - never as a cue to
    approximate and never as a step to leave out. Carries the plain-text reason in its message.
    """


_KIND_WORDS = {"filter_row": "row filter", "exclusion_row": "row exclusion", "drop_column": "column removal"}
_OP_WORDS = {"eq": "equals", "ne": "is not", "gt": "is above", "ge": "is at least", "lt": "is below", "le": "is at most", "in": "is one of", "not_in": "is not one of",
             "between": "is between", HAS_VALUE: "has a value"}


def node_words(node: dict) -> str:
    """The audit step in plain words (never the raw dictionary of the node, with its ids, time stamps and names of the file): its kind, its column, what it compares."""
    params = node.get("params") or {}
    words = "the " + _KIND_WORDS[node.get("node_type")] if node.get("node_type") in _KIND_WORDS else "a step of an unknown kind"
    told = [f"column {params['column']!r}"] if params.get("column") else []
    if "op" in params:
        told.append(_OP_WORDS.get(str(params["op"]), "with an operator the app does not know"))
    value = params.get("value")
    if value is not None:
        told.append(", ".join(value_text(v) for v in value) if isinstance(value, (list, tuple)) else value_text(value))
    return words + (f" ({' '.join(told)})" if told else "")


# Ops that `modif_filter` represents EXACTLY (libs/transformer/src/transformer/actions/modified.py): the audit dialog and the
# recipe filter share one vocabulary (`between` included: bounds as [low, high], the ends in `closed`).
FILTER, DROP = action_names.FILTER, action_names.DROP
_TRANSLATABLE_OPS = {"eq", "ne", "gt", "ge", "lt", "le", "in", "not_in", "between"}


def _has_value_steps(column: str, params: dict, node: dict) -> list[dict]:
    """`has a value` as the exact Polars actions: drop the empty (null) cells, and in a column of decimal numbers the NaN too.

    The type of the column decides the second step (`drop_nans` is refused by Polars on any other type), so a node without its type is not translated."""
    dtype = params.get("dtype")
    if not dtype:
        raise UntranslatableNode(f"column {column!r}: the step does not say the type of the column - {node_words(node)}")
    if params.get("na", "remove") != "remove":
        raise UntranslatableNode(f"column {column!r}: 'has a value' cannot keep the rows with no value - {node_words(node)}")
    steps = [{"action": action_names.DROP_NULLS, "subset": [column]}]
    if kind_of(dtype) == "float" and not is_decimal(dtype):
        steps.append({"action": action_names.DROP_NANS, "subset": [column]})
    return steps


def translate_t3_node(node: dict) -> list[dict]:
    """One T3 audit node -> one or more canonical wrangling actions (`action:` key
    format, rules_data_analysis_recipe_structure.md §7).

    Raises UntranslatableNode when the node's type/op has no registered-action
    equivalent today. An `aesthetic_override` node (removed, D-1304) is not an audit step on data: passing one
    here raises, it is not silently skipped.
    """
    node_type = node.get("node_type")
    params = node.get("params", {}) or {}

    if node_type in ("filter_row", "exclusion_row"):
        column = params.get("column")
        op = params.get("op", "eq")
        value = params.get("value")
        if not column:
            raise UntranslatableNode(f"the step has no column, so it cannot be applied: {node_words(node)}")
        # Same auto-promotion viz_factory.render() applies at render time (eq/in -> in,
        # ne/not_in -> not_in, when the stored value is a list) — a committed node can
        # carry op="eq" with a list value and only be promoted at render time, so this
        # translator must apply the identical rule or it would mistranslate it as a
        # single-value eq filter on a list, which polars would not evaluate as intended.
        if op == HAS_VALUE:
            return _has_value_steps(column, params, node)
        if isinstance(value, list):
            if op in ("eq", "in"):
                op = "in"
            elif op in ("ne", "not_in"):
                op = "not_in"
        if op not in _TRANSLATABLE_OPS:
            raise UntranslatableNode(f"the app cannot apply this comparison to rows: {node_words(node)}")
        if op in ("in", "not_in"):
            value = value if isinstance(value, list) else [value]
        if op == "between" and not (isinstance(value, (list, tuple)) and len(value) == 2):
            raise UntranslatableNode(f"'is between' needs the two bounds, the lower and the upper: {node_words(node)}")
        # ADR-104 point 7: the value has the type of the column. A step an older panel stored with the value as text is typed
        # here from the dtype it carries; a value that cannot be read is reported, never guessed. No dtype: left as written.
        dtype = params.get("dtype")
        if dtype:
            try:
                value = ([read_filter_value(v, dtype) for v in value] if isinstance(value, list)
                         else read_filter_value(value, dtype))
            except FilterValueError as exc:
                raise UntranslatableNode(f"column {column!r}: {exc} - {node_words(node)}") from exc
        # `na` is the choice the user made in the HOME dialog (keep or remove the rows with no value). A step
        # written before the choice existed has none and always removed them, so it is exported as "remove".
        try:
            na = na_of(params)
        except ValueError as exc:
            raise UntranslatableNode(f"{exc} - {node_words(node)}") from exc
        step = {"action": FILTER, "column": column, "op": op, "value": list(value) if op == "between" else value, "na": na}
        if op == "between":
            # the ends the user chose (both or none in the dialog); never lost on the way to the recipe
            step = {**step, "closed": params.get("closed", "both")}
        return [step]

    if node_type == "drop_column":
        column = params.get("column")
        if not column:
            raise UntranslatableNode(f"the step has no column, so it cannot be applied: {node_words(node)}")
        return [{"action": DROP, "columns": [column]}]

    raise UntranslatableNode(f"it is a kind of step this app does not know, so it cannot be applied: {node_words(node)}")
