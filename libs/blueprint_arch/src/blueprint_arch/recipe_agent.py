"""The instructions of the recipe agent: the generated parts and the assembly (BLUEPRINT round 2, section 7.1; D-1138, D-1141, D-1150, D-1154).

The agent that helps one person write a recipe gets an instruction set in six parts, short first, detail last:

1 to 3. the CURATED text (what to return, good practice, data science and statistics): written by hand in `config/ui/agents/recipe_agent.md`;
         it names no action, no plot component and no key list, so it cannot disagree with the registries or the specification;
4. the recipe structure: every element of `recipe_spec.yaml` with its required and optional keys, the kind of each key, the tiers;
5. the list of what is allowed (D-1913): the actions (name, one-line summary, parameter names with the required ones marked, by category) and the plot
   components (names, by category). Without a place it holds every action the check accepts in some tier and every component, so that it is the same
   text for every message; at a place it holds the actions the check accepts there, and the components only at a plot or `plot_defaults`;
6. the full entry (description, parameters with kind, required and choices, example) of each action or component that is already at the place or
   that the person's message names. Without a place it is not part of the instructions: `named_details` gives it for the message, at most
   `MAX_NAMED_DETAILS`, and the caller puts it beside the message, which changes each time.

Parts 4 to 6 are GENERATED, never written by hand: from the specification (`utils.recipe_check.spec`), from the catalogues the checker gets (the
registries of actions and components, with their one-line `summary`), and from the checker's own rule of where an action may go
(`utils.recipe_check.actions_at`, D-1140). `generated_text` makes the committed file `config/ui/agents/recipe_agent.generated.md` (what a person
reads); a test fails until that file is made again, by `assets/scripts/build_recipe_agent_instructions.py`, when the specification, a registry or the
rule changes. At a place, `assemble` makes the same parts for the place (the index of the place, the detail of the place).

The app's part (1 to 6) comes first and is byte-identical whatever the additions; an addition (a deployment's, a person's) is placed after it
under a heading that says it does not change the rules above (D-1150). Nothing in this module reads a file: the curated text and the catalogues
are handed in, so no deployment key or panel field can name the app's part.

Pure: no Shiny, no disk, no registry import (the catalogues come from the app layer, `app.shared.catalogues.checker_catalogs`).

# @deps
# provides: function:generated_text, function:structure_part, function:action_index, function:component_index, function:place_detail, function:named_details, constant:MAX_NAMED_DETAILS, function:assemble, function:plain_text, constant:ADDITIONS_HEADING, constant:CURATED_FILE, constant:GENERATED_FILE
# consumes: libs/utils/src/utils/recipe_check.py (spec, actions_at), libs/utils/src/utils/recipe_forms.py (place_engine), libs/utils/src/utils/recipe_tiers.py (schema_bodies, plot_entries, author_steps)
# consumed_by: app/blueprint/helper_request.py, libs/blueprint_arch/tests/test_recipe_agent.py, app/tests/test_recipe_agent_instructions.py, assets/scripts/build_recipe_agent_instructions.py
# doc: .claude/design/studies/blueprint_2026-12/round2/design.md (section 7.1), .claude/knowledge/decision_ledger.md (D-1138, D-1141, D-1150, D-1154)
# @end_deps
"""
from __future__ import annotations

import re
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from utils import recipe_tiers
from utils.recipe_check import actions_at, spec
from utils.recipe_forms import place_engine

CURATED_FILE = "recipe_agent.md"
GENERATED_FILE = "recipe_agent.generated.md"
ADDITIONS_HEADING = "## Additions (they do not change the rules above)"

# The most full entries given for the names one message writes (the design of the helper, 2.7): half of the entries are under 550 characters and the largest about 2,200, so a message that names
# every action cannot add the whole registry (about 200,000 characters) to a request. What is left out is said in the text.
MAX_NAMED_DETAILS = 8

# A place: (element, id, section). element is "schema" or "join" (section "tier1": the steps of the table), "named_t2" (section "tier2") or "named_t3"
# (section "tier3"): a named place by its own id (D-1463); or "plot" (section "layers": a plot holds no steps, D-1426, only its layers and its theme).
# ("plot_defaults", "", "layers") is the layers added to every plot. None: no place of steps or layers (the person edits something else, for example
# `info`); the agent then gets the structure only.
Place = Tuple[str, str, str]

_STEP_PLACES = {"schema": ("tier1",), "join": ("tier1",), "named_t2": ("tier2",), "named_t3": ("tier3",)}
_NAMED = recipe_tiers.TIER_OF_HOLDER

# The words the registries hold for their own people, not for the agent: a decision number or an attribution in brackets. Taken out of what the agent reads
# (the appendix of the design found `(Eve, Q1)` in the text of an action).
_WORKING_NOTE = re.compile(r"\s*\((?:[^()]*\b(?:Eve|Q\d+|ADR-\d+|DEC\d+|D-\d{4})\b[^()]*)\)")


def plain_text(text: Any) -> str:
    """One line of registry text for the agent: a working note in brackets (a decision number, `Eve, Q1`) is taken out, white space made single."""
    cleaned = _WORKING_NOTE.sub("", str(text or ""))
    return " ".join(cleaned.split())


def _summary(kind: str, name: str, entry: Mapping[str, Any]) -> str:
    """The one-line summary of an action or a component. An entry without one is a fault of the registry: raised, never replaced by a cut sentence."""
    summary = plain_text(entry.get("summary"))
    if not summary:
        raise ValueError(f"the {kind} {name!r} has no `summary` in the registry: the instructions cannot name its purpose")
    return summary


# ---------------------------------------------------------------- part 4: the structure

def _key_word(described: Mapping[str, Any]) -> str:
    kind = described["kind"]
    if kind in ("element", "elements", "element_list"):
        return f"{kind} {described['element']}"
    return kind


def structure_part(spec_data: Optional[Mapping[str, Any]] = None) -> str:
    """Part 4: each element of the specification with its required and optional keys (each with its kind, one word) and the tiers of each element."""
    data = spec() if spec_data is None else spec_data
    lines = ["## Recipe structure (from recipe_spec.yaml)"]
    for name, body in data["elements"].items():
        if name == "tiers":
            continue
        keys = body["keys"]
        required = [f"{key} ({_key_word(keys[key])})" for key in body["required"]]
        optional = [f"{key} ({_key_word(keys[key])})" for key in body["optional"]]
        line = f"- {name}: required {', '.join(required) or '-'}; optional {', '.join(optional) or '-'}"
        if "types" in body:
            line += f"; types: {', '.join(body['types'])}"
        if body.get("free_form"):
            line += "; any other key is allowed"
        lines.append(line)
    steps = data["step_keys"]
    lines.append("- step: " + ", ".join(f"{key} ({_key_word(described)})" for key, described in steps.items())
                 + "; then the parameters of the action (the detail of an action gives them)")
    lines.append("- tiers: " + "; ".join(f"a {element} has {', '.join(tiers)}" for element, tiers in data["elements"]["tiers"].items()))
    used = {_key_word(described).split()[0] for body in data["elements"].values() if "keys" in body for described in body["keys"].values()}
    used |= {_key_word(described).split()[0] for described in steps.values()}
    meanings = [f"{kind} = {' '.join(str(meaning).split())}" for kind, meaning in data["key_kinds"].items() if kind in used]
    lines.append("- kinds of a key: " + "; ".join(meanings))
    return "\n".join(lines)


# ---------------------------------------------------------------- part 5: the index

def _data_engines(spec_data: Mapping[str, Any]) -> Sequence[str]:
    return tuple(spec_data["engines"]["data_engine"])


def _tiers(spec_data: Mapping[str, Any]) -> Tuple[str, ...]:
    found: List[str] = []
    for tiers in spec_data["elements"]["tiers"].values():
        for tier in tiers:
            if tier not in found:
                found.append(tier)
    return tuple(found)


def _where(name: str, accepted: Mapping[str, Iterable[str]]) -> Tuple[str, ...]:
    return tuple(tier for tier, names in accepted.items() if name in names)


def _by_category(names: Iterable[str], schemas: Mapping[str, Any]) -> Dict[str, List[str]]:
    grouped: Dict[str, List[str]] = {}
    for name in names:
        grouped.setdefault(str((schemas[name] or {}).get("category") or "other"), []).append(name)
    return dict(sorted(grouped.items()))


def action_index(catalogs: Mapping[str, Any], tier: Optional[str] = None, engine: Optional[str] = None,
                 spec_data: Optional[Mapping[str, Any]] = None) -> str:
    """Part 5, actions: name, one-line summary and parameter names (a `*` marks a required one), by category.

    With `tier` and `engine`: the actions the check accepts at that place (`actions_at`), nothing else. Without them: the actions of every place, each
    marked with the tiers it is accepted in when that is not all of them (the committed file, which a person reads). Reads the checker's rule only;
    the registry's own hint of where an action belongs (`context`) is never read (D-1140)."""
    data = spec() if spec_data is None else spec_data
    schemas = catalogs["actions"]
    if tier is not None:
        accepted = set(actions_at(tier, engine, dict(catalogs)))
        names = [name for name in schemas if name in accepted]
        heading = "## Actions (name, purpose and parameters, * = required; the detail of those at this place is below)"
        return heading + "\n" + _category_lines(names, schemas, {})
    heading = "## Actions (name, purpose and parameters; * = required; [only in ...] = the check accepts it in that tier only)"
    blocks = [heading]
    engines = _data_engines(data)
    for engine_name in engines:
        accepted = {t: set(actions_at(t, engine_name, dict(catalogs))) for t in _tiers(data)}
        names = [name for name in schemas if any(name in found for found in accepted.values())]
        marks = {}
        for name in names:
            where = _where(name, accepted)
            if len(where) != len(accepted):
                marks[name] = " [only in " + ", ".join(where) + "]"
        if len(engines) > 1:
            blocks.append(f"### Engine {engine_name}")
        blocks.append(_category_lines(names, schemas, marks))
    return "\n".join(blocks)


def _category_lines(names: Sequence[str], schemas: Mapping[str, Any], marks: Mapping[str, str]) -> str:
    lines: List[str] = []
    for category, group in _by_category(names, schemas).items():
        lines.append(f"### {category}")
        for name in group:
            lines.append(f"- {name}: {_summary('action', name, schemas[name])}{marks.get(name, '')}{_parameter_names(schemas[name])}")
    return "\n".join(lines)


def _parameter_names(entry: Mapping[str, Any]) -> str:
    params = entry.get("params") or {}
    if not params:
        return " (no parameters)"
    return " (" + ", ".join(key + ("*" if definition.get("required") else "") for key, definition in params.items()) + ")"


def component_index(catalogs: Mapping[str, Any]) -> str:
    """Part 5, plot components: names only, by category (there are over 200; a full entry is part 6)."""
    schemas = catalogs["component_schemas"]
    lines = ["## Plot components (names, by category)"]
    for category, group in _by_category(sorted(schemas), schemas).items():
        for name in group:
            _summary("plot component", name, schemas[name])   # a component with no summary is a fault of the registry, even if the index names it only
        lines.append(f"- {category}: " + ", ".join(group))
    return "\n".join(lines)


# ---------------------------------------------------------------- the committed file (parts 4 and 5)

def generated_text(catalogs: Mapping[str, Any], spec_data: Optional[Mapping[str, Any]] = None) -> str:
    """The content of `config/ui/agents/recipe_agent.generated.md`: parts 4 and 5 for every place, so that a person can read them whole."""
    data = spec() if spec_data is None else spec_data
    header = ("# Recipe agent: the generated parts (structure and list)\n\n"
              "Made by assets/scripts/build_recipe_agent_instructions.py from recipe_spec.yaml, the registries of actions and plot components and the "
              "checker's rule of where an action may go. Do not edit it by hand: change the source and run the script. With each question the app "
              "sends this structure and this list, the same for every message, and the full entry of the actions and components that the person's "
              "message names.")
    return "\n\n".join([header, structure_part(data), action_index(catalogs, spec_data=data), component_index(catalogs)]) + "\n"


# ---------------------------------------------------------------- part 6: the place

def _holder(recipe: Any, place: Place) -> Any:
    element, ident, _ = place
    if element == "schema":
        return recipe_tiers.schema_bodies(recipe).get(ident) if isinstance(recipe, dict) else None
    if element == "join":
        joins = recipe.get("joins") if isinstance(recipe, dict) else None
        return joins.get(ident) if isinstance(joins, dict) else None
    if element in _NAMED:
        found = recipe_tiers.named_place_index(recipe).get(ident) if isinstance(recipe, dict) else None
        return found[2] if found is not None and found[0] == _NAMED[element] else None
    if element == "plot":
        return recipe_tiers.plot_entries(recipe).get(ident) if isinstance(recipe, dict) else None
    return None


def _is_step_place(place: Optional[Place]) -> bool:
    return place is not None and place[0] in _STEP_PLACES and place[2] in _STEP_PLACES[place[0]]


def _is_layer_place(place: Optional[Place]) -> bool:
    return place is not None and (place == ("plot_defaults", "", "layers") or (place[0] == "plot" and place[2] == "layers"))


def _check_place(recipe: Any, place: Optional[Place]) -> None:
    if place is None:
        return
    if place == ("plot_defaults", "", "layers"):
        return
    if not _is_step_place(place) and not _is_layer_place(place):
        raise ValueError(f"{place!r} is not a place of steps: the places are {_STEP_PLACES}, ('plot', <id>, 'layers') and ('plot_defaults', '', 'layers')")
    if _holder(recipe, place) is None:
        raise ValueError(f"the recipe has no {place[0]} {place[1]!r}: there is no such place")


def _path_of(recipe: Any, place: Place) -> str:
    element, ident, section = place
    if element == "plot_defaults":
        return "plot_defaults.layers (layers added to every plot)"
    if element == "schema":
        for top in ("data_schemas", "additional_datasets_schemas"):
            if isinstance(recipe.get(top), dict) and ident in recipe[top]:
                return f"{top}.{ident}.{section} (a table's {section.replace('tier', 'tier ')})"
        return f"metadata_schema.{section} (the metadata table's {section.replace('tier', 'tier ')})"
    if element == "join":
        return f"joins.{ident}.{section} (a joined table's {section.replace('tier', 'tier ')})"
    if element in _NAMED:
        table = recipe_tiers.named_place_index(recipe)[ident][1]
        return f"{table}.{section}.{ident} (a named place of tier {section[-1]}: `ui_label`, `from`, `steps`)"
    for group_id, group in (recipe.get("analysis_groups") or {}).items():
        plots = group.get("plots") if isinstance(group, dict) else None
        if isinstance(plots, dict) and ident in plots:
            return f"analysis_groups.{group_id}.plots.{ident} (mapping, layers)"
    return f"plot {ident} (mapping, layers)"


def _steps_at(recipe: Any, place: Place) -> List[str]:
    holder = _holder(recipe, place)
    if place[0] in _NAMED:
        steps = recipe_tiers.author_steps({place[2]: holder}, place[2])
    else:
        steps = recipe_tiers.author_steps(holder, place[2])
    return [step["action"] for step in steps if isinstance(step, dict) and isinstance(step.get("action"), str)]


def _layer_names(recipe: Any, place: Place) -> List[str]:
    """The plot components already at the place: the `name` of each layer, and the `theme` a plot or `plot_defaults` names."""
    if place[0] == "plot_defaults":
        holder = recipe.get("plot_defaults") if isinstance(recipe, dict) else None
    else:
        holder = _holder(recipe, place)
    found: List[str] = []
    if isinstance(holder, dict):
        layers = holder.get("layers")
        for layer in layers if isinstance(layers, list) else []:
            if isinstance(layer, dict) and isinstance(layer.get("name"), str):
                found.append(layer["name"])
        if isinstance(holder.get("theme"), str):
            found.append(holder["theme"])
    return found


def _named_in(message: str, names: Iterable[str]) -> List[str]:
    """The registry names that the message writes, whole words only (a name is never found inside a longer one)."""
    found = []
    for name in names:
        if re.search(r"(?<![A-Za-z0-9_])" + re.escape(name) + r"(?![A-Za-z0-9_])", message):
            found.append(name)
    return found


def _unique(items: Iterable[str]) -> List[str]:
    seen: Dict[str, None] = {}
    for item in items:
        seen.setdefault(item)
    return list(seen)


def _param_line(key: str, definition: Mapping[str, Any]) -> Optional[str]:
    """One line for a parameter, or None when the line would say only its name (no kind beyond `any`, not required, no choices, no text): those are
    listed together on one line by `_detail`, so that nothing is lost and the names are not repeated line by line."""
    bits = [str(definition.get("widget") or "any")]
    if definition.get("required"):
        bits.append("required")
    options = definition.get("options")
    if options:
        bits.append("one of " + "/".join(str(option) for option in options))
    text = plain_text(definition.get("help")) or plain_text(definition.get("label"))
    if text == key:
        text = ""
    if bits == ["any"] and not text:
        return None
    return f"- {key} [{', '.join(bits)}]" + (f": {text}" if text else "")


def _detail(kind: str, name: str, entry: Mapping[str, Any]) -> str:
    lines = [f"### {name}", plain_text(entry.get("description")) or _summary(kind, name, entry)]
    params = entry.get("params") or {}
    lines.append("Parameters:" + ("" if params else " none"))
    bare = []
    for key, definition in params.items():
        line = _param_line(key, definition)
        if line is None:
            bare.append(key)
        else:
            lines.append(line)
    if bare:
        lines.append("- other parameters, no further description: " + ", ".join(bare))
    if entry.get("allow_extra_params"):
        lines.append("(it also takes the other arguments of the plotnine function of the same name)")
    example = str(entry.get("yaml_example") or "").strip()
    if example:
        lines.append("Example:\n" + example)
    return "\n".join(lines)


def place_detail(catalogs: Mapping[str, Any], recipe: Any = None, place: Optional[Place] = None, message: str = "") -> str:
    """Part 6: the full entry of each action and component at the place, and of those the message names (only those the check accepts there).

    "At the place" is what the recipe already holds there: the actions of its steps, and for a plot or `plot_defaults` its layers and its theme. A
    name the message writes is added when it is an action the check accepts at the place or, at a plot, a plot component. Nothing else is in this part."""
    if place is None:
        return ""
    _check_place(recipe, place)
    actions, components = catalogs["actions"], catalogs["component_schemas"]
    here_actions: List[str] = []
    allowed: List[str] = []
    if _is_step_place(place):
        here_actions = [name for name in _steps_at(recipe, place) if name in actions]
        allowed = list(actions_at(place[2], place_engine(recipe, place), dict(catalogs)))
    here_components = [name for name in _layer_names(recipe, place) if name in components] if _is_layer_place(place) else []
    named_actions = _named_in(message, allowed)
    named_components = _named_in(message, sorted(components)) if _is_layer_place(place) else []
    picked_actions = _unique(here_actions + [name for name in named_actions if name not in here_actions])
    picked_components = _unique(here_components + [name for name in named_components if name not in here_components])
    blocks = [f"## This place: {_path_of(recipe, place)}"]
    blocks.extend(_detail("action", name, actions[name]) for name in picked_actions)
    blocks.extend(_detail("plot component", name, components[name]) for name in picked_components)
    if len(blocks) == 1:
        blocks.append("No action or plot component is at this place yet.")
    return "\n\n".join(blocks)


def named_details(catalogs: Mapping[str, Any], message: str) -> str:
    """The full entry of each action and component the message writes, in the order it writes them, at most `MAX_NAMED_DETAILS`; "" when it names
    none. For a request without a place: it changes with the message, so it is not part of the instructions."""
    actions, components = catalogs["actions"], catalogs["component_schemas"]
    named = sorted(_named_in(message, [*actions, *components]), key=lambda name: (re.search(rf"(?<![A-Za-z0-9_]){re.escape(name)}(?![A-Za-z0-9_])",
                                                                                           message).start(), name))
    blocks = [_detail("action", name, actions[name]) if name in actions else _detail("plot component", name, components[name])
              for name in named[:MAX_NAMED_DETAILS]]
    if len(named) > MAX_NAMED_DETAILS:
        blocks.append(f"The message names {len(named)}; only the first {MAX_NAMED_DETAILS} are given in full. "
                      f"Not given: {', '.join(named[MAX_NAMED_DETAILS:])}.")
    return "\n\n".join(blocks)


# ---------------------------------------------------------------- the assembly

def assemble(curated: str, catalogs: Mapping[str, Any], *, recipe: Any = None, place: Optional[Place] = None, message: str = "",
             additions: Sequence[str] = ()) -> str:
    """The whole instruction set for one call: the curated text, the structure, the list of what is allowed, the detail of the place, then the additions.

    Without a `place` (the Claude tab gives none) the list holds every action and component and nothing depends on `message`, so the text is the same
    for every message and every recipe (`named_details` gives what the message names). With a place the list and the detail are those of the place.
    The app's part (everything before the additions) does not depend on `additions`; an addition is placed after it, whatever it says, under a heading
    that says it does not change the rules above (D-1150)."""
    if not str(curated).strip():
        raise ValueError("the curated text is empty: the recipe agent would run without its rules")
    data = spec()
    _check_place(recipe, place)
    parts = [str(curated).strip(), structure_part(data)]
    if place is None:
        parts += [action_index(catalogs, spec_data=data), component_index(catalogs)]
    if _is_step_place(place):
        parts.append(action_index(catalogs, place[2], place_engine(recipe, place), spec_data=data))
    if _is_layer_place(place):
        parts.append(component_index(catalogs))
    detail = place_detail(catalogs, recipe, place, message)
    if detail:
        parts.append(detail)
    app_part = "\n\n".join(parts)
    extra = [str(item).strip() for item in additions if str(item).strip()]
    if not extra:
        return app_part + "\n"
    return app_part + "\n\n" + ADDITIONS_HEADING + "\n\n" + "\n\n".join(extra) + "\n"
