"""The forms of a recipe as plain data, read from the recipe specification and the registries (D-1135, D-1140, D-1198).

A form is a list of fields, one per key the specification gives an element (`recipe_spec.yaml`, its `keys:` block: the kind of the
key, where its allowed values come from, one help line), or one per parameter of a step's action or of a layer's component (their
registry entry, `ui_schema`: widget, label, the optional `help`). Nothing here holds a rule of its own: the keys come from the
specification, the actions and components from the catalogues the checker gets (so a new engine brings its own, D-1198), and the
actions of a place from the checker's own rule (`utils.recipe_check.actions_at`, D-1140). The value of a key is judged by the
checker, never by the form: a field carries the checker's problems at its path when the caller gives them.

Pure: no Shiny, no disk, no registry import. A screen maps each kind (`key_kinds` of the specification) to one widget, and each
widget of a parameter to one of `utils.ui_schema.WIDGETS`.

# @deps
# provides: function:form_of, function:step_form, function:layer_form, function:place_actions, function:place_engine, function:choices, function:value_fits, function:sources_of, class:Field, class:Form
# consumes: libs/utils/src/utils/recipe_spec.yaml (keys, key_kinds, choice_sources, step_keys), libs/utils/src/utils/recipe_check.py (spec, actions_at), libs/utils/src/utils/recipe_tiers.py (schema_bodies, plot_entries, named_place_index: the source recipe.places), libs/utils/src/utils/polars_types.py (text_dtype_names, PARAMETER_KEYS), libs/utils/src/utils/ui_schema.py (WIDGETS)
# consumed_by: libs/utils/tests/test_recipe_forms.py, app/tests/test_recipe_forms_registries.py
# doc: .claude/design/studies/blueprint_2026-12/round2/design.md (sections 2.1 to 2.4)
# @end_deps
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from utils import recipe_tiers
from utils.polars_types import PARAMETER_KEYS, text_dtype_names
from utils.recipe_check import Problem, actions_at, spec
from utils.ui_schema import WIDGETS

_ABSENT = object()


@dataclass(frozen=True)
class Field:
    """One field of a form: a key of an element (`kind` from `key_kinds`), or a parameter of a step or a layer (`kind` is 'param', `widget` one
    of `WIDGETS`). `choices` is the resolved list of allowed values, or None when the source is not given (the form then offers free input and the
    checker judges it). `applies_to` names the dtypes a parameter key of a field is for (a field's `categories` is for Enum); None means always."""
    key: str
    kind: str
    required: bool
    help: str
    label: str = ""
    value: Any = None
    present: bool = False
    choices_from: Optional[str] = None
    choices: Optional[Tuple[Any, ...]] = None
    element: Optional[str] = None
    widget: Optional[str] = None
    multi: bool = False
    applies_to: Optional[Tuple[str, ...]] = None
    problems: Tuple[Problem, ...] = ()
    slot: str = ""      # a parameter whose box is followed by something of the screen that draws the form: its name (the `slot` of the registry)


@dataclass(frozen=True)
class Form:
    """The fields of one element, step or layer. `extra_keys` are keys of the value that the element does not have (the checker says what is
    wrong with each; a free key of a free-form element is a field, not an extra key). `problems` are the checker's problems at the form's own path."""
    element: str
    path: str
    fields: Tuple[Field, ...]
    extra_keys: Tuple[str, ...] = ()
    problems: Tuple[Problem, ...] = ()

    def field(self, key: str) -> Field:
        for item in self.fields:
            if item.key == key:
                return item
        raise KeyError(key)


def _elements() -> dict:
    return {name: body for name, body in spec()["elements"].items() if name != "tiers"}


def sources_of(recipe: Any = None, catalogs: Optional[Mapping[str, Any]] = None) -> Dict[str, Tuple[Any, ...]]:
    """{source name: allowed values} for every named source (`choice_sources`) that can be resolved from the specification, the recipe and the
    catalogues. A source that cannot be resolved (no recipe, no catalogues) is left out: its field gets no choices."""
    data = spec()
    found: Dict[str, Tuple[Any, ...]] = {
        "engines.data_engine": tuple(data["engines"]["data_engine"]),
        "engines.plot_engine": tuple(data["engines"]["plot_engine"]),
        "source.types": tuple(data["elements"]["source"]["types"]),
        "polars_text_types": tuple(text_dtype_names()),
        "gallery.terms": tuple((axis, tuple(data["gallery"]["terms"][axis])) for axis in data["gallery"]["axes"]),
    }
    if isinstance(recipe, dict):
        tables = tuple(recipe_tiers.schema_bodies(recipe))
        joins = recipe.get("joins")
        found["recipe.tables"] = tables
        found["recipe.tables_and_joins"] = tables + tuple(joins if isinstance(joins, dict) else ())
        found["recipe.places"] = found["recipe.tables_and_joins"] + tuple(recipe_tiers.named_place_index(recipe))   # one name space (D-1463)
    if catalogs:
        if catalogs.get("themes") is not None:
            found["catalogs.themes"] = tuple(sorted(catalogs["themes"]))
        if catalogs.get("components") is not None:
            found["catalogs.components"] = tuple(sorted(catalogs["components"]))
    return found


def choices(source: str, recipe: Any = None, catalogs: Optional[Mapping[str, Any]] = None,
            facts: Optional[Mapping[str, Sequence[Any]]] = None) -> Optional[Tuple[Any, ...]]:
    """The allowed values of one named source, or None when it cannot be resolved. `facts` (source name: values) gives what only the caller knows
    and wins over what is read here. For `gallery.terms` each value is a pair (axis, its terms), in the order of `gallery.axes`."""
    if source not in spec()["choice_sources"]:
        raise ValueError(f"{source!r} is not a named source of the specification (choice_sources)")
    if facts and source in facts:
        return tuple(facts[source])
    return sources_of(recipe, catalogs).get(source)


def _problems_at(problems: Iterable[Problem], path: str) -> Tuple[Problem, ...]:
    """The problems at `path` or below it (`path.key`, `path[1]`)."""
    return tuple(p for p in problems if p.path == path or p.path.startswith(path + ".") or p.path.startswith(path + "["))


def _join(path: str, key: str) -> str:
    return f"{path}.{key}" if path else key


def form_of(element: str, value: Any = None, *, recipe: Any = None, catalogs: Optional[Mapping[str, Any]] = None,
            facts: Optional[Mapping[str, Sequence[Any]]] = None, path: str = "", problems: Iterable[Problem] = ()) -> Form:
    """The form of one element of the specification (`top`, `info`, `schema`, `field`, `join`, `group`, `plot`, `tier`, `layer`, ...).

    One field per key of its `keys:` block, in that order, each with its kind, whether it is required, its help line, its value in `value` (when
    it is there) and its allowed values (`choices_from`, resolved from the specification, the recipe, the catalogues and `facts`). For the element
    `field` the parameter keys of a dtype carry the dtypes they are for (`utils.polars_types.PARAMETER_KEYS`, the list the checker reads). A free-form
    element (`info`) gets a text field for each free key of its value. `problems` are the checker's problems of the recipe; each field holds those
    at its path (`path` is the element's path in the checker's form, '' for the top).
    """
    elements = _elements()
    if element not in elements:
        raise ValueError(f"{element!r} is not an element of the specification (the elements: {', '.join(elements)})")
    body = elements[element]
    required = set(body["required"])
    problems = tuple(problems)
    mapping = value if isinstance(value, dict) else {}
    sources = sources_of(recipe, catalogs)
    if facts:
        sources.update({name: tuple(values) for name, values in facts.items()})
    fields: List[Field] = []
    for key, described in body["keys"].items():
        source = described.get("choices_from")
        present = key in mapping
        fields.append(Field(
            key=key, kind=described["kind"], required=key in required, help=described["help"], label=key,
            value=mapping.get(key) if present else None, present=present, choices_from=source,
            choices=sources.get(source) if source else None, element=described.get("element"),
            applies_to=tuple(PARAMETER_KEYS[key]) if element == "field" and key in PARAMETER_KEYS else None,
            problems=_problems_at(problems, _join(path, key))))
    known = set(body["keys"])
    free = [key for key in mapping if key not in known] if body.get("free_form") else []
    for key in free:
        fields.append(Field(key=str(key), kind="text", required=False, help=f"A free field of {element}", label=str(key),
                            value=mapping[key], present=True, problems=_problems_at(problems, _join(path, str(key)))))
    extra = tuple(str(key) for key in mapping if key not in known and key not in free)
    own = tuple(p for p in problems if p.path == path) if path else ()
    return Form(element, path, tuple(fields), extra, own)


def place_engine(recipe: Any, place: Tuple[str, str, str]) -> Any:
    """The data engine of the block of a place, as the checker reads it: the `data_engine` of the tier, else the recipe's."""
    body = _tier_body(recipe, place)
    if isinstance(body, dict) and body.get("data_engine") is not None:
        return body["data_engine"]
    return recipe.get("data_engine") if isinstance(recipe, dict) else None


_NAMED_TIER = recipe_tiers.TIER_OF_HOLDER


def _tier_body(recipe: Any, place: Tuple[str, str, str]) -> Any:
    """The block that holds the steps of a place `(element, id, tier)`: the tier of a table or a joined table (`schema`, `join`), or a named place (`named_t2`,
    `named_t3`: its own id and its tier, the id is looked up in the one name space of the recipe, D-1463). A plot is no place: it holds no steps (D-1426)."""
    element, ident, tier = place
    if element in _NAMED_TIER:
        if tier != _NAMED_TIER[element]:
            raise ValueError(f"{place!r} is not a place: a {element} is written under {_NAMED_TIER[element]}")
        found = recipe_tiers.named_place_index(recipe).get(ident) if isinstance(recipe, dict) else None
        if found is None or found[0] != tier:
            return None
        return found[2]
    tiers = spec()["elements"]["tiers"]
    if element not in tiers or tier not in tiers[element]:
        raise ValueError(f"{place!r} is not a place: the tiers of a {element} are {tiers.get(element, [])}")
    if not isinstance(recipe, dict):
        return None
    if element == "schema":
        holder = recipe_tiers.schema_bodies(recipe).get(ident)
    else:
        joins = recipe.get("joins")
        holder = joins.get(ident) if isinstance(joins, dict) else None
    return holder.get(tier) if isinstance(holder, dict) else None


def place_actions(recipe: Any, place: Tuple[str, str, str], catalogs: Mapping[str, Any]) -> Tuple[str, ...]:
    """The actions a form offers at a place `(element, id, tier)`, for example `('schema', 'FastP', 'tier1')`, `('named_t2', 'fastp_clean', 'tier2')`:
    the actions the checker accepts at that tier in the engine of the block (`utils.recipe_check.actions_at`)."""
    return actions_at(place[2], place_engine(recipe, place), dict(catalogs))


def step_form(action: str, step: Any = None, *, catalogs: Mapping[str, Any], path: str = "", problems: Iterable[Problem] = ()) -> Form:
    """The form of one step: one field per key of `step_keys` that a step may carry (`action`, `comment`), then one per parameter of the action's
    registry entry (`catalogs['actions'][action]`: widget, label, the optional `help`, required, `options`, `multi`). The action choice is
    filled by the caller with `place_actions`. Raises ValueError for an action the catalogues do not hold."""
    actions = catalogs.get("actions") or {}
    if action not in actions:
        raise ValueError(f"{action!r} is not a registered action")
    problems = tuple(problems)
    mapping = step if isinstance(step, dict) else {}
    fields: List[Field] = []
    for key, described in spec()["step_keys"].items():
        fields.append(Field(key=key, kind=described["kind"], required=key == "action", help=described["help"], label=key,
                            value=mapping.get(key), present=key in mapping, choices_from=described.get("choices_from"),
                            problems=_problems_at(problems, _join(path, key))))
    params = (actions[action] or {}).get("params", {})
    fields.extend(_param_fields(params, mapping, path, problems))
    known = set(spec()["step_keys"]) | set(params)
    extra = tuple(str(key) for key in mapping if key not in known)
    return Form("step", path, tuple(fields), extra, tuple(p for p in problems if p.path == path) if path else ())


def layer_form(name: str, layer: Any = None, *, catalogs: Mapping[str, Any], path: str = "", problems: Iterable[Problem] = ()) -> Form:
    """The form of the parameters of one layer: one field per argument of the component's registry entry (`catalogs['component_schemas'][name]`).

    Raises ValueError for a component the catalogues do not hold, or when they hold no registry entries of the components."""
    schemas = catalogs.get("component_schemas")
    if schemas is None:
        raise ValueError("the catalogues hold no component_schemas: the arguments of a layer come from the plot registry")
    if name not in schemas:
        raise ValueError(f"{name!r} is not a registered plot component")
    problems = tuple(problems)
    params_value = layer.get("params") if isinstance(layer, dict) and isinstance(layer.get("params"), dict) else {}
    params = (schemas[name] or {}).get("params", {})
    fields = _param_fields(params, params_value, _join(path, "params"), problems)
    extra = tuple(str(key) for key in params_value if key not in params)
    return Form("layer", path, tuple(fields), extra, tuple(p for p in problems if p.path == path) if path else ())


def _param_fields(params: Mapping[str, dict], value: Mapping[str, Any], path: str, problems: Tuple[Problem, ...]) -> List[Field]:
    fields = []
    for key, definition in params.items():
        widget = definition.get("widget")
        if widget not in WIDGETS:
            raise ValueError(f"parameter {key!r} has the widget {widget!r}, which is not one of {', '.join(WIDGETS)}")
        options = definition.get("options")
        fields.append(Field(key=key, kind="param", required=bool(definition.get("required")), help=definition.get("help", ""),
                            label=definition.get("label", key), value=value.get(key), present=key in value, widget=widget,
                            multi=bool(definition.get("multi")), choices=tuple(options) if options else None, slot=definition.get("slot", ""),
                            problems=_problems_at(problems, _join(path, key))))
    return fields


def value_fits(kind: str, value: Any) -> bool:
    """Whether a value has the FORM a kind stands for (text, a list, a mapping, ...), so that a form can show it; its content is the checker's to
    judge (a choice that names no table, a wrong type name). Used to prove that the kinds show every value the shipped recipes hold."""
    if kind not in spec()["key_kinds"]:
        raise ValueError(f"{kind!r} is not a kind of the specification (key_kinds)")
    if kind in ("free", "fixed"):
        return True
    if kind in ("text", "long_text"):
        return isinstance(value, str)
    if kind == "bool":
        return isinstance(value, bool)
    if kind == "whole_number":
        return isinstance(value, int) and not isinstance(value, bool)
    if kind == "choice":
        return isinstance(value, str)
    if kind in ("text_list", "line_list"):
        return isinstance(value, list) and all(isinstance(item, str) for item in value)
    if kind in ("mapping", "element", "elements", "completion", "taxonomy", "params"):
        return isinstance(value, dict)
    if kind == "element_list":
        return isinstance(value, list) and all(isinstance(item, dict) for item in value)
    if kind == "table_list":
        return isinstance(value, list) and all(isinstance(item, str) for item in value)
    if kind == "steps":
        return isinstance(value, list) and all(isinstance(item, dict) for item in value)
    raise ValueError(f"no form rule for the kind {kind!r}")   # a kind added to the specification without its rule here
