# engine: python-plotnine (writes a plot entry whose default layer is the plotnine geom_bar)
"""A minimal valid recipe in format version 1, and the one way to write recipe text (work order W8).

Two uses:
- a test or a script needs a small recipe and should not type the boilerplate: `minimal_recipe` returns a plain
  dictionary that passes `check_recipe`; the caller changes what the case is about;
- a program writes a recipe or a fragment to disk: `write_recipe`, `write_fragment` and `recipe_text` keep the order
  of the keys (the order of `analysis_groups` and of `plots` is the order of the tabs, spec section 5), never write a
  YAML anchor, and write `!include` for an `Include`.

Nothing here reads a data file or a registry: the factory spells no action name. The format version is read from the specification data (`recipe_spec.yaml`) and the engine
names from `utils/engines.py`, so they cannot go stale.

These writers are for NEW text. A tool that changes an existing recipe file edits its text, so that every comment of
the author is kept (spec 6.2); it does not load the file and write it again with this module.

# @deps
# provides: function:minimal_recipe, function:minimal_schema, function:minimal_join, function:minimal_plot, function:minimal_named_place, function:recipe_text, function:inline_text, function:write_recipe, function:write_fragment, class:Include
# consumes: libs/utils/src/utils/recipe_check.py (spec), libs/utils/src/utils/recipe_spec.yaml
# consumed_by: libs/utils/tests/test_recipe_factory.py, libs/utils/src/utils/recipe_edit.py, app/tests/test_writers_emit_format_one.py, assets/scripts/create_data_analysis_recipe.py, assets/scripts/SF_create_data_analysis_recipe.py
# doc: .claude/design/recipe_format_spec.md (sections 1, 3, 4, 5, 7), .claude/design/recipe_format_work_order.md (W8)
# @end_deps
"""
import copy
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Union

import yaml

from utils.component_names import old_name_sentence
from utils.recipe_check import spec
from utils.strict_yaml import PlainDumper

DEFAULT_GROUP_ID = "main"
_DEFAULT_SCHEMA_ID = "table"
_DEFAULT_COLUMNS = {"sample_id": "String", "value": "Float64"}


class Include:
    """A value that is written as `!include <path>`; the path is relative to the folder of the recipe."""

    def __init__(self, path: str) -> None:
        self.path = str(path)

    def __repr__(self) -> str:
        return f"Include({self.path!r})"

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Include) and other.path == self.path

    def __hash__(self) -> int:
        return hash(("Include", self.path))


class _RecipeDumper(PlainDumper):
    """Plain YAML in the order given; the same object used twice is written twice (no `&id001` anchor)."""


_RecipeDumper.add_representer(Include, lambda dumper, data: dumper.represent_scalar("!include", data.path, style=""))


# -- the dictionary

def minimal_schema(columns: Mapping[str, Union[str, Mapping[str, Any]]], *, label: Optional[str] = None,
                   entity_key: Optional[str] = None, null_values: Iterable[str] = (), strip: bool = False,
                   tier1: Iterable[dict] = (), tier2: Optional[Mapping[str, Mapping[str, Any]]] = None,
                   tier3: Optional[Mapping[str, Mapping[str, Any]]] = None,
                   source_type: str = "local_tsv", table_id: Optional[str] = None, completion: Optional[Mapping[str, str]] = None) -> dict:
    """One schema. `columns` maps a column to its Polars type name, or to its full field mapping. The schema names no data file (W5, D-0967): its
    source holds only the type; the file is named in the example-data file of the recipe (`write_recipe(..., data=...)`, D-1022).

    `label` is `table_id` (else "table") unless given. `null_values` and `strip` are written as given: by
    default no text means "missing" and no whitespace is stripped (the file is read as it is).

    `tier2` and `tier3` are the NAMED places of the table, written inside it (D-1452): {place id: the place as `minimal_named_place` makes it}. A list of
    steps is the old form and is refused (D-1450, F02); a named T3 on a table with no named T2 is refused by the check (D-1470).

    A schema with an entity id (`entity_key`, or a field that is written with `is_entity_id: true`) takes part in the completion of the ids and states what an added line means (`completion`, D-0574): the default block is
    the marker `<table_id>_not_in_original_data` and the starting sentence of the specification (`table_id` is the id of the table in its recipe, `metadata_schema`
    for the metadata; without it the marker is the bare suffix, which `minimal_recipe` prefixes with the schema's id); `completion` writes another. A schema with no entity id gets none (a block there is refused, E07).
    """
    fields: Dict[str, dict] = {}
    for column, definition in columns.items():
        fields[column] = copy.deepcopy(dict(definition)) if isinstance(definition, Mapping) else {"type": definition}
    if entity_key is not None:
        if entity_key not in fields:
            raise ValueError(f"entity_key {entity_key!r} is not one of the columns {list(fields)}")
        fields[entity_key]["is_entity_id"] = True
    schema: Dict[str, Any] = {
        "ui_label": label if label is not None else (table_id or "table"),
        "source": {"type": source_type},
        "null_values": list(null_values),
        "strip": strip,
        "input_fields": fields,
        "tier1": {"steps": copy.deepcopy(list(tier1))},
    }
    _named_places_into(schema, tier2, tier3)
    if any(isinstance(f, dict) and f.get("is_entity_id") is True for f in fields.values()):
        cspec = spec()["completion"]
        schema["completion"] = dict(completion) if completion is not None else {"marker": f"{table_id}_{cspec['marker_suffix']}" if table_id else cspec["marker_suffix"], "meaning": cspec["starting_meaning"]}
    return schema


def _named_places_into(holder: Dict[str, Any], tier2: Any, tier3: Any) -> None:
    """Write the named places `tier2` and `tier3` (mappings of id to place) into a table or a joined table. A list is the old single-tier form: refused in plain words."""
    for key, places in (("tier2", tier2), ("tier3", tier3)):
        if places is None:
            continue
        if not isinstance(places, Mapping):
            raise ValueError(f"{key} is {{place id: place}} (see minimal_named_place); a list of steps is the old form: write the steps as a named place with `ui_label` and `steps`")
        holder[key] = copy.deepcopy(dict(places))


def minimal_join(from_tables: Iterable[str], tier1: Iterable[dict], *, label: Optional[str] = None,
                 tier2: Optional[Mapping[str, Mapping[str, Any]]] = None, tier3: Optional[Mapping[str, Mapping[str, Any]]] = None,
                 labels: Optional[Mapping[str, str]] = None) -> dict:
    """One join, written `from: [A, B, ...]` (D-1454). `from_tables` are source table ids, the first is the base; `tier1` are its steps, in order.

    `label` is the table ids joined by " + " unless given. `tier2` and `tier3` are the named places of the joined table (see `minimal_schema`).
    """
    ids = list(from_tables)
    join: Dict[str, Any] = {
        "ui_label": label if label is not None else " + ".join(ids),
        "from": ids,
        "tier1": {"steps": copy.deepcopy(list(tier1))},
    }
    _named_places_into(join, tier2, tier3)
    if labels is not None:
        join["labels"] = dict(labels)
    return join


def minimal_named_place(kind: str, from_: str, steps: Iterable[dict], ui_label: str, *, why: Optional[str] = None) -> dict:
    """One named place of a table: `kind` is "T2" (written under `tier2:`, `from_` is the id of its own table, answer 264) or "T3" (written under
    `tier3:`, `from_` is a named T2 of the same table, D-1470). `ui_label` is required (D-1451, F07) and `steps` hold at least one step (F08, D-1419):
    the check judges both, nothing is filled in here. The id is the key it is stored under in the table, not part of the entry."""
    if kind not in ("T2", "T3"):
        raise ValueError(f"kind is 'T2' or 'T3', not {kind!r}")
    place: Dict[str, Any] = {"ui_label": ui_label}
    if why is not None:
        place["why"] = why
    place["from"] = from_
    place["steps"] = copy.deepcopy(list(steps))
    return place


def minimal_plot(from_: str, mapping: Mapping[str, str], layers: Optional[Iterable[dict]] = None, *, label: Optional[str] = None,
                 old_components: Optional[Mapping[str, str]] = None) -> dict:
    """One plot entry that reads `from_` (a table, a named T2 or a named T3, D-1425). A plot only draws: it holds no steps (D-1426). Without `layers` it is a
    bar chart (`plotnine_geom_bar`), which needs only `x`.

    `old_components` is the table old name -> new name of the plot components (the catalogue `old_components`, which the recipe check reads too); a layer written with
    an old name is refused with the new name, in the sentence of the check. Without the table nothing is known about old names. A name that is in neither is kept as it is.

    `label` is "Plot of <from_>" unless given; it is written as `ui_label` (D-0253). The content is written in the entry itself, with no `spec:` (D-0237).
    """
    if layers is not None:
        layers = list(layers)
        for k, layer in enumerate(layers):
            name = layer.get("name") if isinstance(layer, Mapping) else None
            new = (old_components or {}).get(name) if isinstance(name, str) else None
            if new:
                raise ValueError(f"layers[{k}].name: {old_name_sentence(name, new)}; write {new}")
    return {
        "ui_label": label if label is not None else f"Plot of {from_}",
        "from": from_,
        "mapping": dict(mapping),
        "layers": copy.deepcopy(list(layers)) if layers is not None else [{"name": "plotnine_geom_bar"}],
    }


def minimal_recipe(recipe_id: str = "minimal", *, label: Optional[str] = None,
                   schemas: Optional[Mapping[str, dict]] = None, joins: Optional[Mapping[str, dict]] = None,
                   steps: Optional[Iterable[dict]] = None, plots: Optional[Mapping[str, dict]] = None) -> dict:
    """A recipe in format 1 as a new dictionary (nothing is shared with the arguments or between two calls).

    - `recipe_id`: the id; the file must be named `<recipe_id>.yaml` (`write_recipe` checks it).
    - `schemas`: schema id -> schema (see `minimal_schema`). Without it: one schema `table` with the columns
      `sample_id` (String, the entity key) and `value` (Float64). No schema names its data file (D-0967): give the files to `write_recipe(data=...)`.
    - `joins`: join id -> join (see `minimal_join`). Without it the key `joins` is absent.
    - `steps`: the tier 1 steps of the only schema. With several schemas it is refused: say the place with
      `minimal_schema(tier1=...)` or `minimal_join`.
    - `plots`: plot id -> plot entry (see `minimal_plot`), put in one group `main`. Without it: one bar chart
      `<recipe_id>_plot` of the first column of the first join, or of the first schema when there is no join.
      `plots={}` writes `analysis_groups: {}`: a draft, valid in profile `build` only.
    """
    if schemas is None:
        schemas = {_DEFAULT_SCHEMA_ID: minimal_schema(_DEFAULT_COLUMNS, entity_key="sample_id", label=_DEFAULT_SCHEMA_ID)}
    schemas = copy.deepcopy(dict(schemas))
    joins = copy.deepcopy(dict(joins)) if joins is not None else None
    if steps is not None:
        if len(schemas) != 1:
            raise ValueError(f"steps were given for {len(schemas)} schemas, so their place is not said: "
                             "write them with minimal_schema(tier1=...) or minimal_join(...)")
        (only,) = schemas.values()
        only["tier1"]["steps"] = copy.deepcopy(list(steps))
    if plots is None:
        plots = {f"{recipe_id}_plot": _default_plot(schemas, joins)}
    format_spec = spec()
    recipe: Dict[str, Any] = {
        "id": recipe_id,
        "spec_version": format_spec["format_version"],
        "data_engine": format_spec["engines"]["data_engine"][0],
        "plot_engine": format_spec["engines"]["plot_engine"][0],
        "info": {"ui_label": label if label is not None else recipe_id},
        "data_schemas": schemas,
    }
    if joins is not None:
        recipe["joins"] = joins
    _distinct_markers(schemas)
    recipe["analysis_groups"] = {DEFAULT_GROUP_ID: {"ui_label": "Main", "plots": copy.deepcopy(dict(plots))}} if plots else {}
    return recipe


def _distinct_markers(schemas: Dict[str, dict]) -> None:
    """The marker of the `completion` block of a schema carries the schema's id: `<schema id>_not_in_original_data` (the owner's pattern; two tables never share a
    marker, E06). A schema written with the bare default marker gets the prefix; a marker that the caller wrote is never changed."""
    suffix = spec()["completion"]["marker_suffix"]
    for schema_id, schema in schemas.items():
        if (schema.get("completion") or {}).get("marker") == suffix:
            schema["completion"]["marker"] = f"{schema_id}_{suffix}"


def _default_plot(schemas: Mapping[str, dict], joins: Optional[Mapping[str, dict]]) -> dict:
    """A bar chart of the first column of the first join's base table, or of the first schema."""
    first_schema = next(iter(schemas))
    if joins:
        target = next(iter(joins))
        reads: List[str] = joins[target].get("from") or []
        source = reads[0] if reads else first_schema
    else:
        target = source = first_schema
    columns = list((schemas.get(source) or {}).get("input_fields") or {})
    if not columns:
        raise ValueError(f"the schema {source!r} has no column to draw: give plots=..., or plots={{}} for a draft without plots")
    return minimal_plot(target, {"x": columns[0]})


# -- the text

def recipe_text(value: Any, comment: Optional[str] = None) -> str:
    """The YAML text of a recipe or of a fragment, keys in the order given. `comment` becomes `#` lines at the top."""
    head = "".join(f"# {line}\n" if line else "#\n" for line in comment.splitlines()) if comment else ""
    return head + yaml.dump(value, Dumper=_RecipeDumper, sort_keys=False, default_flow_style=False, allow_unicode=True)


def inline_text(value: Any, *, flow: bool = False) -> str:
    """The one-line YAML text of a scalar, an `Include` or an empty collection, written by the same dumper as `recipe_text`.

    For the text edits of `utils.recipe_edit`, which place a new value into an existing line (`key: <value>`, `- <value>`).
    `flow=True` gives the text that is valid inside a flow collection (`[a, b]`, `{k: v}`): a value with a comma, a bracket
    or a brace is quoted there. A non-empty collection has no one-line form here: it is written with `recipe_text`."""
    if isinstance(value, (Mapping, list, tuple)) and len(value):
        raise ValueError("a non-empty collection is written with recipe_text, not on one line")
    # a text with a line break is written double-quoted with escapes, so that it stays on one line wherever it is placed
    style = '"' if isinstance(value, str) and ("\n" in value or "\r" in value) else None
    if flow:
        text = yaml.dump([value], Dumper=_RecipeDumper, sort_keys=False, default_flow_style=True, default_style=style, width=float("inf"), allow_unicode=True).strip()
        return text[1:-1]
    text = yaml.dump(value, Dumper=_RecipeDumper, sort_keys=False, default_flow_style=True, default_style=style, width=float("inf"), allow_unicode=True)
    if text.endswith("\n...\n"):
        text = text[:-5]
    return text.strip("\n")


def write_recipe(path: Union[str, Path], recipe: Mapping[str, Any], comment: Optional[str] = None, *,
                 data: Optional[Mapping[str, Union[str, Path]]] = None) -> Path:
    """Write a recipe file. The id of a recipe is its file name (spec section 4): another id is refused, nothing is written.

    `data` ({table: data file, as the example-data file writes it: relative to the recipe's own folder, D-1148}): also
    write the example-data file of the recipe, `<id>.data.yaml` next to it (W5: the recipe names no data file, D-0967, D-1022)."""
    path = Path(path)
    if not isinstance(recipe, Mapping) or recipe.get("id") != path.stem:
        found = recipe.get("id") if isinstance(recipe, Mapping) else None
        raise ValueError(f"the recipe id is {found!r} but the file is {path.stem!r}: the id of a recipe is its file name without .yaml")
    written = _write(path, recipe_text(dict(recipe), comment))
    if data is not None:
        from utils.example_data import example_data_file_of, example_data_text
        _write(example_data_file_of(path), example_data_text(str(recipe["id"]), {table: str(file) for table, file in data.items()}))
    return written


def write_fragment(path: Union[str, Path], value: Union[Mapping, list], comment: Optional[str] = None) -> Path:
    """Write an included file: the value itself (a mapping or a list), with no wrapper key (spec 6.1)."""
    if not isinstance(value, (Mapping, list)):
        raise ValueError(f"a fragment is a mapping or a list, not {type(value).__name__}")
    return _write(Path(path), recipe_text(dict(value) if isinstance(value, Mapping) else value, comment))


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path
