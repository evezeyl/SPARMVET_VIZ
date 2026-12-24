# engine: python-plotnine (reads the parameter list of an exact plot component from plotnine)
"""The parameter list of an `exact` plot component, read from plotnine at registration (VIZ-STANDARD-1, ADR-106 V3).

An `exact` component only passes its parameters to the plotnine object of the same name, so its list is not written by
hand: it is what plotnine accepts. A hand-written list drifts (a parameter plotnine refuses, a parameter plotnine
accepts that the form never offers); a read list follows plotnine's releases and a test compares the two.

What is read, by what the component wraps (`wraps` of its schema):

- a plotnine geom or stat class: the aesthetics and the parameters of its geom and of its stat, and the layer arguments
  (`show_legend`, `inherit_aes`, `raster`); plotnine itself accepts exactly this set (`geom._verify_arguments`).
  plotnine spells every name with `color`. A geom also accepts `colour` anywhere in a name (`rename_aesthetics`); a stat
  accepts `colour` only as the aesthetic. The list holds the `color` spelling and `canonical_name` maps the other one onto it.
- any other plotnine function or class (scales, coords, facets, labs): its signature (`utils.signature_params`).

A small hand overlay (`overlay` of the schema, keyed by parameter name) adds what plotnine does not say: the label, a
widget more exact than the type of the default, the allowed values (`options`) and a hint. It never changes what is
accepted: it cannot add a name, and it cannot state a default or a requirement (both are read). What is not exposed is
listed with its reason (`not_exposed`), never left out silently. A parameter that cannot be read, an overlay that
names a parameter plotnine does not have, or a widget that contradicts the default is an error that names the component.

# @deps
# provides: function:list_only_parameters, function:exact_parameters, function:accepted_names, function:canonical_name, function:is_layer, function:is_geom, class:ComponentParameterError, constant:LAYER_ARGUMENTS
# consumes: libs/utils/src/utils/signature_params.py, plotnine
# consumed_by: libs/viz_factory/src/viz_factory/registry.py, libs/viz_factory/src/viz_factory/arguments.py, libs/viz_factory/tests/test_exact_parameters_equal_plotnine.py
# doc: .claude/design/decisions_2026-11-14/viz_plan_for_eve.md (V3, V4)
# @end_deps
"""
import builtins
import collections.abc
import dataclasses
import importlib
import inspect
import math
import re
import types
import typing
from typing import Any, Dict, Optional, Tuple

from plotnine import lims as _lims
from plotnine.geoms.geom import geom as _Geom
from plotnine.scales import limits as _plotnine_limits
from plotnine.stats.stat import stat as _Stat

from utils.signature_params import EMPTY, ParameterReadError, read_parameters

# Arguments of the layer itself, accepted by every geom and stat (plotnine `geom._verify_arguments`).
LAYER_ARGUMENTS = frozenset({"data", "mapping", "show_legend", "inherit_aes", "raster"})

# Accepted by plotnine, not offered in a recipe, and why (every `exact` layer component).
LAYER_NOT_EXPOSED = {
    "data": "the table of a layer is the plot's table (`target_dataset`); a recipe holds no table",
    "mapping": "the aesthetic mapping is written once, in the plot's `mapping:` (rules_gallery_standards section 4)",
}
# The same, by the name of a signature parameter: a Python function cannot be written in a recipe.
FUNCTION_ONLY = "takes a Python function; a recipe holds data, not code"
SIGNATURE_NOT_EXPOSED = {"rescaler": FUNCTION_ONLY, "oob": FUNCTION_ONLY}

# Keys an overlay entry may hold. `default` and `required` are not among them: plotnine says both. `help` is the optional help line of the parameter (D-1140).
OVERLAY_KEYS = frozenset({"widget", "label", "help", "options", "hint", "multi", "items", "value_widget", "min_items", "preview"})
SIMPLE_ANNOTATIONS = {"bool": "bool", "int": "number", "float": "number", "str": "string"}


class ComponentParameterError(ValueError):
    """The parameters of a component cannot be read or its overlay contradicts plotnine; the message names the component."""


def canonical_name(name: str) -> str:
    """plotnine's spelling of a layer parameter name: `colour` anywhere in the name becomes `color`."""
    return name.replace("colour", "color")


def _wrapped(component: str, schema: Dict[str, Any]):
    wraps = schema.get("wraps") or []
    if not wraps:
        raise ComponentParameterError(f"{component}: an `exact` component must say what it wraps (`wraps`), to read its parameters from plotnine")
    try:
        obj = importlib.import_module(wraps[0]["lib"])
        for attr in wraps[0]["attr_path"]:
            obj = getattr(obj, attr)
    except (ImportError, AttributeError) as exc:
        raise ComponentParameterError(f"{component}: `wraps` names {wraps[0]} that cannot be imported ({exc})") from exc
    return obj


def is_layer(wrapped: Any) -> bool:
    return inspect.isclass(wrapped) and issubclass(wrapped, (_Geom, _Stat))


def is_geom(wrapped: Any) -> bool:
    return inspect.isclass(wrapped) and issubclass(wrapped, _Geom)


def _plain(value: Any) -> Tuple[bool, Any]:
    """(True, value) when a default can be written in a recipe and stored as plain data, else (False, None)."""
    if isinstance(value, bool) or isinstance(value, str):
        return True, value
    if isinstance(value, int) or (isinstance(value, float) and math.isfinite(value)):
        return True, value
    if isinstance(value, (tuple, list)) and all(_plain(v)[0] for v in value):
        return True, list(value)
    return False, None


def _layer_definitions(component: str, wrapped: Any) -> Dict[str, dict]:
    """{name: definition} of a geom or stat: aesthetics and parameters of its geom and stat, and the layer arguments."""
    try:
        layer = wrapped().to_layer()
    except Exception as exc:  # noqa: BLE001 - whatever plotnine raises, the component is named
        raise ComponentParameterError(f"{component}: plotnine cannot build {wrapped.__name__}() to read its parameters ({exc})") from exc
    defaults: Dict[str, Any] = {}
    for source in (layer.stat.DEFAULT_AES, layer.stat.DEFAULT_PARAMS, layer.geom.DEFAULT_AES, layer.geom.DEFAULT_PARAMS):
        defaults.update(source)  # the geom wins over the stat, as in plotnine
    names = set(layer.geom.aesthetics()) | set(layer.geom.DEFAULT_PARAMS) | set(layer.stat.aesthetics()) | set(layer.stat.DEFAULT_PARAMS)
    names = {canonical_name(n) for n in names} | (LAYER_ARGUMENTS - {"data", "mapping"}) | set(LAYER_NOT_EXPOSED)
    definitions = {}
    for name in sorted(names):
        definition: Dict[str, Any] = {"widget": "bool" if isinstance(defaults.get(name), bool) else "any", "label": name, "required": False}
        ok, value = _plain(defaults.get(name))
        if ok:
            definition["default"] = value
        definitions[name] = definition
    return definitions


def _signature_definitions(component: str, wrapped: Any) -> Dict[str, dict]:
    definitions = {}
    for p in read_parameters(wrapped, component):
        if p.variadic:
            continue
        if p.positional_only:
            raise ComponentParameterError(f"{component}: parameter {p.name!r} of the plotnine object is positional only, so a recipe cannot pass it by name")
        # The widget follows the declared type only when it is one plain type: `expand: True` would otherwise become a
        # bool widget although plotnine also takes a pair of numbers there.
        widget = SIMPLE_ANNOTATIONS.get(str(p.annotation).replace("'", "").replace(" | None", "").strip(), "any")
        definition: Dict[str, Any] = {"widget": widget, "label": p.name, "required": p.required_by_signature}
        ok, value = _plain(p.default) if p.has_default else (False, None)
        if ok:
            definition["default"] = value
        definitions[p.name] = definition
    return definitions


def accepted_names(component: str, schema: Dict[str, Any]) -> Optional[frozenset]:
    """Every name plotnine accepts for the component, or None when it takes `**kwargs` (free-form)."""
    wrapped = _wrapped(component, schema)
    if is_layer(wrapped):
        return frozenset(_layer_definitions(component, wrapped))
    parameters = read_parameters(wrapped, component)
    if any(p.kind is inspect.Parameter.VAR_KEYWORD for p in parameters):
        return None
    return frozenset(p.name for p in parameters if not p.variadic)


def _check_overlay_entry(component: str, name: str, entry: Dict[str, Any], read: Dict[str, Any]) -> None:
    unknown = sorted(set(entry) - OVERLAY_KEYS)
    if unknown:
        hint = " (plotnine says the default and whether it is required; the overlay does not)" if {"default", "required"} & set(unknown) else ""
        raise ComponentParameterError(f"{component}: the overlay of {name!r} holds {unknown}, which an overlay does not carry{hint}")
    widget, default = entry.get("widget", read["widget"]), read.get("default")
    narrow = {"number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool), "bool": lambda v: isinstance(v, bool)}
    if default is not None and widget in narrow and not narrow[widget](default):
        raise ComponentParameterError(
            f"{component}: the overlay gives {name!r} the widget {widget!r}, but plotnine's default is {default!r}; "
            f"a form of that type would refuse a value plotnine accepts. Write the widget `any` or `string`")
    if widget == "enum" and default is not None and isinstance(default, str) and default not in entry.get("options", []):
        raise ComponentParameterError(f"{component}: the options of {name!r} do not contain plotnine's default {default!r}")


def exact_parameters(component: str, schema: Dict[str, Any]) -> Tuple[Dict[str, dict], Dict[str, str]]:
    """(params, not_exposed) of an `exact` component: every name plotnine accepts, minus what is not exposed, plus the overlay."""
    wrapped = _wrapped(component, schema)
    layer = is_layer(wrapped)
    try:
        read = _layer_definitions(component, wrapped) if layer else _signature_definitions(component, wrapped)
    except ParameterReadError as exc:
        raise ComponentParameterError(str(exc)) from exc
    not_exposed: Dict[str, str] = dict(LAYER_NOT_EXPOSED if layer else {k: v for k, v in SIGNATURE_NOT_EXPOSED.items() if k in read})
    for name, reason in (schema.get("not_exposed") or {}).items():
        key = canonical_name(name) if layer else name
        if key not in read:
            raise ComponentParameterError(f"{component}: `not_exposed` names {name!r}, which plotnine does not accept for it")
        if not isinstance(reason, str) or not reason.strip():
            raise ComponentParameterError(f"{component}: `not_exposed` for {name!r} needs a reason")
        not_exposed[key] = reason
    overlay: Dict[str, dict] = {}
    for name, entry in (schema.get("overlay") or {}).items():
        key = canonical_name(name) if layer else name
        if key not in read:
            raise ComponentParameterError(f"{component}: the overlay names {name!r}, which plotnine does not accept for it (accepted: {', '.join(sorted(read))})")
        if key in overlay:
            raise ComponentParameterError(f"{component}: the overlay names {key!r} twice (`color` and `colour` are one parameter)")
        _check_overlay_entry(component, key, entry, read[key])
        overlay[key] = entry
    params = {}
    for name, definition in read.items():
        if name in not_exposed:
            continue
        params[name] = {**definition, **overlay.get(name, {})}
    return params, not_exposed


# -- Where plotnine takes a list and no text (D-0051, ADR-106 V3 and V4): read from the annotation plotnine writes on the parameter.

_LIST_TYPES = (collections.abc.Sequence, collections.abc.Iterable, collections.abc.Collection, list, tuple, set, frozenset)


class _Unknown:
    """What a name of the annotation that cannot be resolved stands for: a type nobody can judge, so the parameter is not judged."""


class _Names(dict):
    """The names an annotation text of plotnine may use: typing, the aliases plotnine writes for scales at runtime, and the module of the object;
    any other name is `_Unknown` (plotnine.typing cannot always be imported at runtime, so a name only it defines is unknown here)."""

    def __missing__(self, name: str):
        return type(name, (_Unknown,), {})


def _namespace(wrapped: Any) -> dict:
    names = _Names(vars(builtins))
    names.update(vars(typing))
    names.update(vars(collections.abc))
    names.update({"dataclasses": dataclasses, "InitVar": dataclasses.InitVar})
    try:
        names.update({k: v for k, v in vars(importlib.import_module("plotnine.scales._runtime_typing")).items() if not k.startswith("__")})
    except ImportError:
        pass
    module = importlib.import_module(getattr(wrapped, "__module__", "plotnine"))
    names.update({k: v for k, v in vars(module).items() if not k.startswith("__")})
    return names


def _arms(annotation: Any) -> list:
    """The alternatives of an annotation, unions and optionals flattened, an `InitVar` and an `Annotated` opened."""
    if isinstance(annotation, dataclasses.InitVar):
        return _arms(annotation.type)
    origin = typing.get_origin(annotation)
    if origin in (typing.Union, types.UnionType):
        return [arm for a in typing.get_args(annotation) for arm in _arms(a)]
    if origin is typing.Annotated:
        return _arms(typing.get_args(annotation)[0])
    return [annotation]


def _takes_text(arm: Any) -> bool:
    """Whether an alternative is one a written text can be: `str`, a `Literal` that holds a text, anything open or unknown."""
    if arm is str or arm is typing.Any or arm is object or isinstance(arm, (typing.TypeVar, str)):
        return True
    if inspect.isclass(arm) and issubclass(arm, _Unknown):
        return True
    origin = typing.get_origin(arm)
    if origin is typing.Literal:
        return any(isinstance(v, str) for v in typing.get_args(arm))
    return False


def _is_list(arm: Any) -> bool:
    origin = typing.get_origin(arm) or arm
    return inspect.isclass(origin) and issubclass(origin, _LIST_TYPES) and not issubclass(origin, (str, bytes))


def _code_reads_text(wrapped: Any, name: str) -> bool:
    """Whether plotnine's own code for the object tests the parameter for a text (`isinstance(self.breaks, str)`): then a text is something it handles
    (a date scale takes a text such as `1 month` for its breaks) and the parameter is not list-only, whatever its annotation says."""
    pattern = re.compile(rf"isinstance\(\s*(?:self\.)?{re.escape(name)}\s*,\s*(?:\(\s*)?str\b")
    owners = inspect.getmro(wrapped) if inspect.isclass(wrapped) else (wrapped,)
    for owner in owners:
        if not str(getattr(owner, "__module__", "")).startswith("plotnine"):
            continue        # typing.Generic, ABC, object: no plotnine code
        try:
            if pattern.search(inspect.getsource(owner)):
                return True
        except (OSError, TypeError):
            return True        # the code cannot be read: not judged, so a text is not refused
    return False


def list_only_parameters(component: str, schema: Dict[str, Any]) -> frozenset:
    """The parameters of a signature-read component whose annotation takes a list (a sequence, a tuple) and no text, and whose code does not read a text
    either: there a text such as `abc` is not what plotnine means (it is taken letter by letter), so a recipe that writes one is refused (D-0051, ADR-106
    V3, V4). Read from plotnine, never from a list of names. NOT in the result: a parameter whose annotation has a text alternative (`str`, a `Literal` of
    words), an open one (`Any`) or one that cannot be resolved; one that also takes a single number (`float | list[float]`: a text may be a data value of a
    discrete axis, which the annotation does not say); one whose code tests for a text. A layer (geom or stat) has no such annotation: empty."""
    wrapped = _wrapped(component, schema)
    if is_layer(wrapped):
        return frozenset()
    if wrapped is _lims:
        # its arguments are free names (**kwargs), so there is no annotation: `lims` builds `<aesthetic>lim(value)`, a list of limits, from these classes
        return frozenset(n[:-len("lim")] for n in vars(_plotnine_limits) if n.endswith("lim") and n != "_lim")
    names = _namespace(wrapped)
    found = set()
    for p in read_parameters(wrapped, component):
        if p.variadic or p.annotation is EMPTY:
            continue
        annotation = p.annotation
        if isinstance(annotation, str):
            try:
                annotation = eval(annotation, {}, names)    # noqa: S307 - plotnine's own annotation text, names from typing and plotnine
            except Exception:  # noqa: BLE001 - an annotation that cannot be read is not judged
                continue
        arms = _arms(annotation)
        if (arms and any(_is_list(a) for a in arms) and not any(_takes_text(a) for a in arms)
                and not any(a in (int, float, complex) for a in arms) and not _code_reads_text(wrapped, p.source)):
            found.add(p.name)
    return frozenset(found)
