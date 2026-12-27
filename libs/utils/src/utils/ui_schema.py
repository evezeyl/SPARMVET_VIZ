"""
The vocabulary of `ui_schema` widgets, and the value shape each widget stands for.

# @deps
# provides: constant:WIDGETS, function:expected_shape, function:shape_problem, function:step_problems, function:schema_declaration_problems, class:StepProblem
# consumed_by: libs/utils/src/utils/recipe_forms.py, libs/utils/tests/test_step_problems.py, libs/transformer/tests/test_ui_schemas.py, libs/transformer/tests/test_action_schema_examples.py
# doc: .claude/design/recipe_format_spec.md (section 8; checks ST03, ST04, ST07, ST09, ST10, ST11; R3), .claude/knowledge/architecture_decisions.md (ADR-075)
# @end_deps

Two registries (`transformer` actions, `viz_factory` components) describe their parameters with these widgets; the
Blueprint form renders them and the recipe checker tests values against them. One list here, read by all, so the
registries, the form and the checker cannot disagree.

A parameter's shape is what the recipe holds: a scalar, a list, a mapping, or a list of mappings.
"""
import ast
import datetime
import difflib
from dataclasses import dataclass
from typing import Any, Iterable, List, Optional

from utils import action_names
from utils import recipe_tiers
from utils.step_texts import STEP_WORD_KEYS

WIDGETS = (
    "column_selector",     # one column, or several when `multi`
    "expression",         # a Polars expression as text
    "enum",               # one of `options`, or several when `multi`
    "dtype_picker",       # a Polars dtype name
    "number",             # with `or_column: true` also the name of a column, as text
    "string",             # plain text, a scalar
    "color",              # hex, name, or a mapping to a column or palette (Blueprint)
    "column_or_literal",  # a column name or a literal value
    "bool",
    "list",               # a YAML list; `items: mapping` when every item is a mapping
    "mapping",            # a YAML mapping, for example old name to new name
    "any",                # a value of any form; the schema `rules` (`shape`) say which form the other parameters make it
)


def expected_shape(param_def: dict) -> str:
    """'scalar', 'list', 'mapping' or 'list_of_mapping' for one parameter declaration."""
    widget = param_def.get("widget")
    if widget == "mapping":
        return "mapping"
    if widget == "any":
        return "any"
    if widget == "list":
        return "list_of_mapping" if param_def.get("items") == "mapping" else "list"
    if widget in ("column_selector", "enum") and param_def.get("multi"):
        return "list"
    return "scalar"


def shape_problem(param_def: dict, value: Any) -> Optional[str]:
    """What is wrong with a value for a `list` or `mapping` parameter, or None. Scalar widgets are not judged here."""
    shape = expected_shape(param_def)
    if shape == "mapping" and not isinstance(value, dict):
        return "write a mapping, for example {old_name: new_name}"
    if shape in ("list", "list_of_mapping"):
        if not isinstance(value, list):
            return "write a list, for example [a, b]"
        if shape == "list_of_mapping" and not all(isinstance(item, dict) for item in value):
            return "every item of the list must be a mapping, for example {matches: S, value: 0}"
    return None


# ---- the one rule set that judges a step against its action's schema -------------------------------------------

# Keys every step may carry besides the action's own parameters (spec 7.5): the note (`comment`, which is also the reason of an audit step) and the `id` (the audit id,
# legal only on an audit step in an audit recipe: the checker judges where it stands, the engine reads steps that were already checked, D-1280), and the heading and sentence
# of a group of steps (`utils.step_texts`, item 579).
STEP_KEYS = ("action", "id", "comment") + STEP_WORD_KEYS

# Old spellings of the column selector that the wrangler used to guess (spec 7.5, decision DEC14).
_COLUMN_ALIASES = ("column", "source", "source_column", "target_column")

_SCALAR_WIDGETS = ("string", "number", "bool", "enum", "dtype_picker", "expression", "column_selector")


@dataclass(frozen=True)
class StepProblem:
    """One problem found in one step: a check code of the catalogue, the parameter, what is wrong and the fix."""
    code: str
    param: str
    message: str
    fix: str = ""

    def text(self) -> str:
        """'what is wrong. Fix: what to write.' (the message style of spec P5)."""
        return f"{self.message}. Fix: {self.fix}" if self.fix else self.message


def _present(spec: dict, name: str) -> bool:
    return spec.get(name) is not None


def _is_reserved(key: Any) -> bool:
    return isinstance(key, str) and key.startswith("__") and key.endswith("__") and len(key) > 4


def _single_value_problem(param_def: dict, value: Any) -> Optional[str]:
    """What is wrong with a value for a scalar widget, or None."""
    widget = param_def.get("widget")
    multi = bool(param_def.get("multi"))
    if widget in ("column_selector", "enum") and multi:
        return None
    if widget not in _SCALAR_WIDGETS:
        return None
    if isinstance(value, (list, dict)):
        return "write a single value"
    if widget == "bool" and not isinstance(value, bool):
        return "write true or false"
    if widget in ("string", "column_selector") and not param_def.get("any_scalar") and not isinstance(value, str):     # any_scalar: the parameter is a value
        return param_def.get("text_fix") or "write text; a number or true/false must be written in quotes"
    if widget == "number":
        column = bool(param_def.get("or_column"))                   # Polars takes a column name there too
        if isinstance(value, bool) or not isinstance(value, (int, float, str) if column else (int, float)):
            return "write a number or a column name" if column else "write a number"
    return None


def _min_items_problem(param_def: dict, value: Any) -> Optional[tuple]:
    """`min_items: n` on a list or mapping parameter: (what is wrong, the fix) for an empty or too short value, or None.

    Only for an action that already refuses the empty value at run time, so the checker says it first (DEC03).
    An optional `min_items_hint` says what the author can write instead (for example "leave it out"); an optional
    `min_items_why` says why the empty value is refused when "the step would do nothing" is not what Polars would do.
    """
    wanted = param_def.get("min_items")
    if wanted is None or not isinstance(value, (list, dict)) or len(value) >= wanted:
        return None
    what = "a mapping with" if isinstance(value, dict) else "a list of"
    hint = param_def.get("min_items_hint")
    fix = f"write {what} at least {wanted} item" + ("s" if wanted != 1 else "") + (f", or {hint}" if hint else "")
    why = param_def.get("min_items_why") or "so the step would do nothing"
    return (f"is empty, {why}" if not value else f"has fewer than {wanted} items"), fix


def _names_problem(param_def: dict, value: Any) -> Optional[str]:
    """What is wrong with an element of a list of column names, or None.

    The schema declares a list of names as `widget: column_selector` with `multi: true`; every element of it is the name of a
    column, so it is text. A number, a nested list, a mapping, true/false or an empty value there could not run.
    """
    if param_def.get("widget") != "column_selector" or not param_def.get("multi") or not isinstance(value, list):
        return None
    for item in value:
        if not isinstance(item, str):
            fix = f"write a column name (text) for every element, for example [a, b]; {item!r} is not a column name"
            if item is None or isinstance(item, (int, float, bool, datetime.date)):
                # YAML turns an unquoted 2022, yes, null or 2024-01-01 into a number, true/false, empty value or date
                fix += f"; a column named like this must be written in quotes, for example \"{item}\""
            return fix
        if _is_formula(item):
            # DEC37: a list of names takes no formula; the read would fail later with "unable to find column" (FORMULA-IN-SELECT-EXPRS-LATE)
            return (f"write column names only; {item!r} is a formula, not a column name: make the column with a polars_with_columns step first "
                    "and write its name here")      # PROVISIONAL words
    return None


def _is_formula(text: str) -> bool:
    """True for a text that calls something that `pl.` holds (`pl.col('a')`, `pl.lit(1).alias('b')`): no column is named like that. A name with brackets (`Length (bp)`,
    `pl (mm)`: a platelet count) or with a dot and no call (`pl.x`) is a name."""
    try:
        tree = ast.parse(text.strip(), mode="eval")
    except (SyntaxError, ValueError, RecursionError):
        return False
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            root, dotted = node.func, False
            while isinstance(root, (ast.Attribute, ast.Call, ast.Subscript)):
                dotted = dotted or isinstance(root, ast.Attribute)
                root = root.func if isinstance(root, ast.Call) else root.value
            if dotted and isinstance(root, ast.Name) and root.id == "pl":
                return True
    return False


def _options_problem(param_def: dict, value: Any) -> Optional[str]:
    options = param_def.get("options")
    if param_def.get("widget") != "enum" or not options:
        return None
    values = value if param_def.get("multi") and isinstance(value, list) else [value]
    for item in values:
        if item not in options:
            return "write one of " + ", ".join(str(o) for o in options)
    return None


def _shape_label(shape: str) -> str:
    return {"list": "a list, for example [a, b]", "pair": "a list of two values, [low, high]",
            "scalar": "a single value", "mapping": "a mapping, for example {old_name: new_name}"}[shape]


def _fits(shape: str, value: Any) -> bool:
    if shape == "list":
        return isinstance(value, list)
    if shape == "pair":
        return isinstance(value, list) and len(value) == 2
    if shape == "mapping":
        return isinstance(value, dict)
    return not isinstance(value, (list, dict))


def _as_list(value: Any) -> list:
    return list(value) if isinstance(value, (list, tuple)) else [value]


def _rule_problems(spec: dict, rules: Iterable[dict]) -> List[StepProblem]:
    problems: List[StepProblem] = []
    for rule in rules:
        if "one_of" in rule:
            names = rule["one_of"]
            given = [n for n in names if _present(spec, n)]
            if len(given) != 1:
                problems.append(StepProblem(
                    "ST11", "", "exactly one of " + ", ".join(names) + " is wanted, " + (
                        "none was given" if not given else "several were given: " + ", ".join(given)),
                    "keep one of " + ", ".join(names)))
        elif "exclusive" in rule:
            names = rule["exclusive"]
            given = [n for n in names if _present(spec, n)]
            if len(given) > 1:
                problems.append(StepProblem(
                    "ST11", given[1], "these cannot be given together: " + ", ".join(given),
                    "keep only one of " + ", ".join(names)))
        elif "together" in rule:
            names = rule["together"]
            given = [n for n in names if _present(spec, n)]
            missing = [n for n in names if n not in given]
            if given and missing:
                problems.append(StepProblem(
                    "ST11", missing[0], " and ".join(names) + " go together, but only " + " and ".join(given) + " was written",
                    "write " + " and ".join(missing) + " as well, or write none of " + ", ".join(names)))
        elif "one_item_when" in rule:
            one, given_name = rule["one_item_when"]
            if _present(spec, given_name) and isinstance(spec.get(one), list) and len(spec[one]) > 1:
                problems.append(StepProblem(
                    "ST11", given_name, f"{given_name} works with one `{one}` column only, {len(spec[one])} were given",
                    f"write one column in {one}, or remove {given_name}"))
        elif "when" in rule:
            if not all(name in spec and spec[name] in _as_list(wanted) for name, wanted in rule["when"].items()):
                continue
            condition = ", ".join(f"{name} is {spec[name]}" for name in rule["when"])
            for name in rule.get("require", []):
                if not _present(spec, name):
                    problems.append(StepProblem("ST11", name, f"{name} is required when {condition}", f"add {name}"))
            for name in rule.get("forbid", []):
                if _present(spec, name):
                    problems.append(StepProblem("ST11", name, f"{name} cannot be given when {condition}", f"remove {name}"))
            for name, shape in rule.get("shape", {}).items():
                if _present(spec, name) and not _fits(shape, spec[name]):
                    problems.append(StepProblem(
                        "ST11", name, f"{name} has the wrong form when {condition}", f"write {_shape_label(shape)}"))
    return problems


def _choices(definition: dict) -> str:
    """What the author may write for a missing required parameter: `: true or false`, `: one of a, b, c`, or nothing when the form has no short list."""
    if definition.get("widget") == "bool":
        return ": true or false"
    if definition.get("widget") == "enum" and definition.get("options"):
        return (": one or more of " if definition.get("multi") else ": one of ") + ", ".join(str(o) for o in definition["options"])
    return ""


def step_problems(action: str, spec: dict, schema: Optional[dict]) -> List[StepProblem]:
    """Every problem of one step against its action's schema, in a fixed order; an empty list means the step is sound.

    The checker (before a run) and the engine (during a run) both call this, so a recipe cannot pass one and fail
    the other. It needs the schema: the caller decides what to do about an action that has none.
    """
    if not isinstance(schema, dict):
        raise ValueError(f"action {action!r} has no schema: its parameters cannot be checked")
    params = schema.get("params", {})
    extra = set(schema.get("allowed_extra_names", ()))
    problems: List[StepProblem] = []

    for key in spec:
        if _is_reserved(key):
            problems.append(StepProblem(
                "ST09", str(key), f"{key} is an engine key and cannot be written in a recipe", f"remove {key}"))
        elif key == recipe_tiers.OLD_AUDIT_REASON:   # the reason key of the removed two-list form (D-1280): refused with the new form named
            problems.append(StepProblem("ST03", str(key), f"{key} is not a key of a step any more", recipe_tiers.TWO_LIST_REMOVED))
        elif key not in params and key not in STEP_KEYS and key not in extra:
            fix = schema.get("not_exposed", {}).get(key) or _unknown_fix(str(key), params, spec)
            problems.append(StepProblem("ST03", str(key), f"{key} is not a parameter of {action}", fix))

    for name, definition in params.items():
        if definition.get("required") and not _present(spec, name):
            problems.append(StepProblem("ST04", name, f"{name} is required by {action}", f"add {name}{_choices(definition)}"))

    for name, definition in params.items():
        if not _present(spec, name) or (action == action_names.CAST and name == "strict"):   # anything but true has a rule of its own (ST20, item 558)
            continue
        value = spec[name]
        if expected_shape(definition) == "list" and definition.get("widget") in ("column_selector", "enum") \
                and not isinstance(value, list):
            problems.append(StepProblem("ST07", name, f"{name} takes a list", f"write [{value}]"))
            continue
        wrong = shape_problem(definition, value) or _single_value_problem(definition, value) \
            or _names_problem(definition, value) or _options_problem(definition, value)
        if wrong:
            problems.append(StepProblem("ST10", name, f"{name} has the wrong form", wrong))
            continue
        if definition.get("unique") and isinstance(value, list) and any(item in value[:i] for i, item in enumerate(value)):
            problems.append(StepProblem("ST10", name, f"{name} names a value twice", "write each value once"))
            continue
        short = _min_items_problem(definition, value)
        if short:
            problems.append(StepProblem("ST10", name, f"{name} {short[0]}", short[1]))

    problems.extend(_rule_problems(spec, schema.get("rules", [])))
    return problems


def _unknown_fix(key: str, params: dict, spec: dict) -> str:
    if key in _COLUMN_ALIASES and "columns" in params and "columns" not in spec:
        return "write columns"
    close = difflib.get_close_matches(key, list(params), n=1, cutoff=0.6)
    if close:
        return f"write {close[0]}"
    return "remove it, or write one of " + ", ".join(params) if params else "remove it"


# ---- the registry checks its own declarations ------------------------------------------------------------------

_RULE_FORMS = {"one_of", "exclusive", "together", "when", "one_item_when"}
_WHEN_KEYS = {"when", "require", "forbid", "shape"}


def schema_declaration_problems(schema: dict) -> List[str]:
    """What is wrong in a schema's own `rules`: an unknown form, or a parameter the schema does not declare."""
    params = set(schema.get("params", {}))
    found: List[str] = []
    for name, definition in schema.get("params", {}).items():
        if "min_items" not in definition:
            continue
        wanted = definition["min_items"]
        if isinstance(wanted, bool) or not isinstance(wanted, int) or wanted < 1:
            found.append(f"{name}: min_items must be a positive whole number, it is {wanted!r}")
        if expected_shape(definition) not in ("list", "list_of_mapping", "mapping"):
            found.append(f"{name}: min_items belongs on a list or a mapping parameter")
    for name, definition in schema.get("params", {}).items():
        # `help` (D-1140): the optional help line of a parameter, shown by the forms; one line of text
        if "help" in definition and not (isinstance(definition["help"], str) and definition["help"].strip() and "\n" not in definition["help"]):
            found.append(f"{name}: help must be one line of text that is not empty, it is {definition['help']!r}")
    for name, definition in schema.get("params", {}).items():
        for extra in ("min_items_hint", "min_items_why"):
            if extra in definition and ("min_items" not in definition or not isinstance(definition[extra], str)):
                found.append(f"{name}: {extra} must be a text and needs min_items")
    for index, rule in enumerate(schema.get("rules", [])):
        forms = _RULE_FORMS & set(rule)
        if len(forms) != 1:
            found.append(f"rule {index} must be one of {sorted(_RULE_FORMS)}, it is {sorted(rule)}")
            continue
        if "when" in rule:
            unknown_keys = set(rule) - _WHEN_KEYS
            if unknown_keys:
                found.append(f"rule {index} has unknown keys {sorted(unknown_keys)}")
            names = list(rule["when"]) + list(rule.get("require", [])) + list(rule.get("forbid", [])) \
                + list(rule.get("shape", {}))
            for shape in rule.get("shape", {}).values():
                if shape not in ("list", "pair", "scalar", "mapping"):
                    found.append(f"rule {index} has the unknown shape {shape!r}")
        else:
            names = list(rule[next(iter(forms))])
            if "together" in rule and len(names) < 2:
                found.append(f"rule {index}: together names at least two parameters, it names {names}")
        for name in names:
            if name not in params:
                found.append(f"rule {index} names {name}, which the schema does not declare")
    return found
