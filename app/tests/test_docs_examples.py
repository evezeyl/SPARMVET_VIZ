"""An example in the documentation that fails when a reader copies it fails a test (CLINE-DOCS-EXAMPLES-GATE).

Why: examples of the user pages were refused by the recipe check when a reader copied them, and nobody noticed
(`tmpAI/reports/s8_docs_review.md`). This test reads the YAML blocks of the user-facing pages at run time (`docs/**/*.qmd`,
`README.md`, `libs/*/README.md`, `libs/*/tests/README.md`, and the rule files
that agents write recipes from, `.claude/rules/*.md`; a `{{< include file >}}` line is expanded from the real file; the
`correct:` steps and the `plot_defaults` text of `docs/appendix/data_analysis_recipe_structure.yaml`), not from a fixed list,
and sorts every block into one of three kinds:

1. A complete recipe (it has every required top-level key): `check_recipe` must give no error.
2. A part of a recipe whose place is clear (a list of steps, a list of layers, a plot entry, a join, a table, a tier,
   a named tier 2 or tier 3, the groups, `plot_defaults`): the test puts it into a small recipe it makes itself (one table `A`, one plot), and the check must
   give no error. Every layer, alone or in a plot entry, is also DRAWN once with small invented data (the check does not
   see wrong layer parameters).
3. Shown on purpose as not a recipe (a deployment file, the app features, a tutorial on YAML) or as refused (an old form).
   The block is marked by ONE HTML comment on the line just before its opening fence, which a reader of the page does not see:

       <!-- example: not a recipe -->
       <!-- example: refused F02 -->

   A refused example must really be refused with the code it names; a not-a-recipe block must not be a complete recipe.

A block that cannot be sorted fails with its page, its line and what to do. The check runs in profile `run` with the registries
of the actions and of the plot components (`checker_catalogs`): no browser, no network, a few rows of invented data.

The marks (rule of `rules_documentation_aesthetics.md`, section 2, item 328): `not a recipe` is for a block that is a deployment file, an
app features file or a tutorial on YAML, never for a recipe; `refused <code>` is for an old form shown on purpose as refused. A mark is
never added only to make the test pass: when the app refuses an example, correct the page, never silence the test.

Not seen by this test: a column name written in a fragment (the data check does it), a step that fails only when it runs on data,
the text around a block.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_docs_examples.py -q
"""
import functools
import re
import sys
import tempfile
from pathlib import Path

import matplotlib
import polars as pl
import pytest
import yaml

from app.shared.catalogues import checker_catalogs
from utils.recipe_factory import Include, minimal_plot, minimal_recipe, minimal_schema, write_recipe
from utils.recipe_loader import check_recipe_file
from utils.strict_yaml import _StrictLoader, dump_plain
from viz_factory.viz_factory import VizFactory

matplotlib.use("Agg")

ROOT = Path(__file__).resolve().parents[2]
FENCE = re.compile(r"^(\s*)(`{3,})\s*(\w*)")
INCLUDE_LINE = re.compile(r"^\s*\{\{<\s*include\s+(\S+)\s*>\}\}\s*$")
MARK = re.compile(r"^\s*<!--\s*example:\s*(not a recipe|refused\s+([A-Z]+\d+))\s*-->\s*$")
STRUCTURE_FILE = "docs/appendix/data_analysis_recipe_structure.yaml"

# Pages whose blocks are not sorted yet: page -> why. A ratchet: the entry must be removed when its page is brought in
# (test_a_page_that_is_not_checked_yet_still_has_a_block_that_fails). Empty: every page is checked.
NOT_CHECKED_YET: dict = {}

RECIPE_KEYS = {"id", "spec_version", "data_engine", "plot_engine", "info", "data_schemas", "analysis_groups", "entity",
               "additional_datasets_schemas", "metadata_schema", "joins", "plot_defaults"}
SCHEMA_KEYS = {"null_values", "strip", "input_fields", "source", "completion", "ui_label"}
# The kinds of block that carry layers: only these are drawn (a list of steps or a table does not change the plot of the small recipe).
DRAWN_KINDS = {"layers", "plot", "plot part", "part", "recipe"}
PLACE_KEYS = {"ui_label", "from", "steps", "description", "why", "data_engine"}      # a named tier 2 or tier 3 in its own file
PLOT_PART_KEYS = {"layers", "mapping", "theme", "palette", "facet_by", "labels", "guides", "filters", "taxonomy"}


class _Include:
    """What `!include file` stands for in a block: the file is not shown, so the block is judged with a small stand-in."""

    def __init__(self, path):
        self.path = path


class _BlockLoader(_StrictLoader):
    """The strict reader of recipes (no YAML shortcut, no repeated key), with `!include` kept as a marker."""


_BlockLoader.add_multi_constructor("!", lambda loader, suffix, node: _Include(loader.construct_scalar(node)))


class Block:
    def __init__(self, page: str, line: int, text: str, mark):
        self.page, self.line, self.text, self.mark = page, line, text, mark

    @property
    def where(self) -> str:
        return f"{self.page}:{self.line}"


# -- finding the blocks (at run time)

def _pages():
    pages = sorted(str(p.relative_to(ROOT)) for p in (ROOT / "docs").rglob("*.qmd"))
    pages += ["README.md"] + sorted(str(p.relative_to(ROOT)) for p in ROOT.glob("libs/*/README.md"))
    pages += sorted(str(p.relative_to(ROOT)) for p in ROOT.glob("libs/*/tests/README.md"))
    pages += sorted(str(p.relative_to(ROOT)) for p in ROOT.glob(".claude/rules/*.md"))
    return pages


def _blocks_of_page(page: str):
    lines = (ROOT / page).read_text(encoding="utf-8").splitlines()
    found, i = [], 0
    while i < len(lines):
        m = FENCE.match(lines[i])
        if not (m and m.group(3) == "yaml"):
            i += 1
            continue
        end = i + 1
        while end < len(lines) and not lines[end].strip().startswith(m.group(2)):
            end += 1
        indent = len(m.group(1))
        body = [ln[indent:] if not ln[:indent].strip() else ln for ln in lines[i + 1:end]]
        mark = MARK.match(lines[i - 1]) if i else None
        text = "\n".join(body)
        if len(body) == 1 and INCLUDE_LINE.match(body[0]):
            target = (ROOT / page).parent / INCLUDE_LINE.match(body[0]).group(1)
            text = target.read_text(encoding="utf-8") if target.is_file() else "{{ the included file is missing: " + str(target) + " }}"
        found.append(Block(page, i + 1, text, (mark.group(2) or "not a recipe") if mark else None))
        i = end + 1
    return found


def _blocks_of_structure_file():
    """The examples of the structure page that are YAML text inside the file: the `correct:` steps and the `plot_defaults` block."""
    data = yaml.safe_load((ROOT / STRUCTURE_FILE).read_text(encoding="utf-8"))
    found = []

    def walk(node):
        if isinstance(node, dict):
            for key, value in node.items():
                if key == "correct" and isinstance(value, str) and value.startswith("- action:") and "<" not in value:
                    found.append(Block(STRUCTURE_FILE, 0, value, None))
                walk(value)

    walk(data)
    text = data["analysis_groups_structure"]["plot_defaults_block"]
    found.append(Block(STRUCTURE_FILE, 0, text[text.index("plot_defaults:"):].split("\n\n")[0], None))
    for i, block in enumerate(found):
        block.line = i + 1       # the number of the example in the file (it is not a page with fences)
    return found


def all_blocks():
    blocks = [b for page in _pages() for b in _blocks_of_page(page)]
    return blocks + _blocks_of_structure_file()


BLOCKS = all_blocks()


@functools.lru_cache(maxsize=1)
def _catalogs():
    return checker_catalogs()


# -- sorting a block and putting it into a small recipe

STEP = {"action": "polars_sort", "by": ["a"], "maintain_order": True}
ENTITY = {"type": "String", "is_entity_id": True}
ELIDED = "..."


def _stand_in(node, key=None, parent=None):
    """The block with every `!include` replaced by the smallest valid content of the key it stands under (the file is not on the page),
    and every elided value (`...`) taken out: an excerpt that says it leaves something out is judged on what it shows."""
    if isinstance(node, _Include):
        if key == "tier1":
            return {"steps": [dict(STEP)]}
        if key == "input_fields":
            return {"a": {"type": "String"}}
        if parent == "plots":
            return minimal_plot("A", {"x": "a"})
        if parent in ("tier2", "tier3"):
            return {"ui_label": "Place", "from": "A", "steps": [dict(STEP)]}
        return {}
    if isinstance(node, dict):
        done = {k: _stand_in(v, k, key) for k, v in node.items() if v != ELIDED}
        if isinstance(node.get("tier1"), _Include) and isinstance(node.get("from"), list) and len(node["from"]) > 1:
            done["tier1"] = {"steps": [{"action": "polars_join", "right_ingredient": other, "on": ["sample_id"], "how": "left", "maintain_order": "left_right"}
                                       for other in node["from"][1:]]}   # a join that reads several tables joins each of them
        return done
    if isinstance(node, list):
        return [_stand_in(v, key, parent) for v in node if v != ELIDED]
    return node


def _schema(table_id: str, columns=()) -> dict:
    """A complete table: the entity column `sample_id`, the column `a`, and the columns a join of the block names."""
    fields = {"sample_id": dict(ENTITY), "a": {"type": "String"}}
    fields.update({name: {"type": "String"} for name in columns if name not in fields})      # a join key that is the entity column stays it (S13)
    return minimal_schema(fields, label=table_id, table_id=table_id)


def _base() -> dict:
    schema = _schema("A", ("x", "y"))
    schema["input_fields"]["x"] = {"type": "Float64"}
    schema["input_fields"]["y"] = {"type": "Float64"}
    return minimal_recipe("m", label="M", schemas={"A": schema}, plots={"p": minimal_plot("A", {"x": "a"})})


def _plot_of(recipe: dict) -> dict:
    return recipe["analysis_groups"]["main"]["plots"]["p"]


def _places(recipe: dict) -> set:
    ids = set(recipe["data_schemas"]) | set(recipe.get("joins") or {}) | ({"metadata_schema"} & set(recipe))
    for table in [*recipe["data_schemas"].values(), *(recipe.get("joins") or {}).values()]:
        for tier in ("tier2", "tier3"):
            if isinstance(table, dict) and isinstance(table.get(tier), dict):
                ids |= set(table[tier])
    return ids


def _join_columns(recipe: dict) -> set:
    """The columns the steps of the joins write as keys: the stand-in tables must hold them."""
    names = set()
    for join in (recipe.get("joins") or {}).values():
        for step in ((join or {}).get("tier1") or {}).get("steps") or []:
            for key in ("on", "left_on", "right_on"):
                value = step.get(key) if isinstance(step, dict) else None
                names |= set(value if isinstance(value, list) else [value] if isinstance(value, str) else [])
    return names


def _stub_table(recipe: dict, table_id, columns=()) -> None:
    """A table the part names but does not show (a join reads tables, a plot reads a table): a small complete stand-in."""
    if isinstance(table_id, str) and table_id not in _places(recipe):
        if table_id == "metadata_schema":
            recipe["metadata_schema"] = _schema(table_id, columns)
        else:
            recipe["data_schemas"][table_id] = _schema(table_id, columns)


def _name_the_sources(recipe: dict) -> None:
    columns = _join_columns(recipe)
    for join in (recipe.get("joins") or {}).values():
        if isinstance(join, dict) and isinstance(join.get("from"), list):
            for source in join["from"]:
                _stub_table(recipe, source, columns)
    for group in (recipe.get("analysis_groups") or {}).values():
        for plot in ((group or {}).get("plots") or {}).values():
            if isinstance(plot, dict):
                _stub_table(recipe, plot.get("from"))


def _with_an_entity(schema: dict) -> dict:
    """A part of a schema that shows columns keeps the entity column the stand-in needs for its `completion` block."""
    fields = schema.get("input_fields")
    if isinstance(fields, dict) and not any(isinstance(f, dict) and f.get("is_entity_id") for f in fields.values()):
        fields["entity_stand_in"] = dict(ENTITY)
    return schema


def _with_a_geom(layers: list) -> list:
    """A list of layers that adds to a plot (a theme, a scale, a label) is put after a point layer: the check wants one drawing layer."""
    if any(isinstance(layer, dict) and re.match(r"plotnine_(geom|stat)_", str(layer.get("name"))) for layer in layers):
        return list(layers)
    return [{"name": "plotnine_geom_point"}, *layers]


def _groups_with_plots(groups: dict) -> dict:
    """`analysis_groups` of a part: a group and a plot that show only some keys are completed with the keys a reader leaves out."""
    done = {}
    for group_id, group in groups.items():
        if not isinstance(group, dict):
            done[group_id] = group
            continue
        plots = {}
        for plot_id, entry in (group.get("plots") or {}).items():
            if isinstance(entry, dict):
                entry = {**minimal_plot("A", {"x": "a"}), **entry}
                entry["layers"] = _with_a_geom(entry["layers"]) if isinstance(entry.get("layers"), list) else entry.get("layers")
            plots[plot_id] = entry
        done[group_id] = {"ui_label": group_id, **group, "plots": plots}
    return done


def _fill(recipe: dict, part: dict) -> None:
    """Put the top-level keys of a part into the recipe; a table or a group that shows only some keys is completed."""
    for key, value in part.items():
        if key == "data_schemas" and isinstance(value, dict):
            recipe[key] = {**recipe[key], **{t: _with_an_entity({**_schema(t), **s}) if isinstance(s, dict) else s for t, s in value.items()}}
        elif key == "analysis_groups" and isinstance(value, dict):
            recipe[key] = _groups_with_plots(value)
        else:
            recipe[key] = value
    _name_the_sources(recipe)


def put_into_recipe(part):
    """(recipe, kind) for a block read as `part`; (None, why) when its place in a recipe is not clear."""
    recipe = _base()
    if isinstance(part, list):
        if part and all(isinstance(s, dict) and "action" in s for s in part):
            recipe["data_schemas"]["A"]["tier1"]["steps"] = part
            return recipe, "steps"
        if part and all(isinstance(s, dict) and "name" in s for s in part):
            _plot_of(recipe)["layers"] = _with_a_geom(part)
            return recipe, "layers"
        return None, "a list that is neither steps (`action:`) nor layers (`name:`)"
    if not isinstance(part, dict) or not part:
        return None, "neither a mapping nor a list (or empty)"
    keys = set(part)
    if "id" in keys or {"data_schemas", "analysis_groups"} <= keys:
        recipe.update(part)
        return recipe, "recipe"
    if keys <= RECIPE_KEYS:
        _fill(recipe, part)
        return recipe, "part"
    if keys <= {"data_engine", "steps"} and "steps" in keys:
        recipe["data_schemas"]["A"]["tier1"] = part
        return recipe, "tier"
    if keys <= {"tier1", "tier2", "tier3"}:
        if "tier2" not in keys and "tier3" in keys:
            return None, "a tier 3 alone: its table and its named tier 2 are not shown"
        places = part.get("tier2")
        host = next((p.get("from") for p in places.values() if isinstance(p, dict) and isinstance(p.get("from"), str)), "A") if isinstance(places, dict) else "A"
        _stub_table(recipe, host)
        (recipe["data_schemas"].get(host) or recipe["data_schemas"]["A"]).update(part)
        return recipe, "tier"
    if keys <= SCHEMA_KEYS | {"tier1"}:
        schema = recipe["data_schemas"]["A"]
        schema.update({k: v for k, v in part.items() if k != "input_fields"})
        schema["input_fields"].update(part.get("input_fields") or {})
        _with_an_entity(schema)
        return recipe, "schema"
    if {"ui_label", "from", "steps"} <= keys <= PLACE_KEYS:
        _stub_table(recipe, part["from"])
        (recipe["data_schemas"].get(part["from"]) or recipe["data_schemas"]["A"])["tier2"] = {"place": part}
        return recipe, "place"
    if {"ui_label", "from"} <= keys:
        recipe["analysis_groups"]["main"]["plots"]["p"] = {**minimal_plot("A", {"x": "a"}), **part}
        _stub_table(recipe, part["from"])
        _plot_of(recipe)["layers"] = _with_a_geom(_plot_of(recipe)["layers"])
        return recipe, "plot"
    if keys <= PLOT_PART_KEYS:
        _plot_of(recipe).update(part)
        _plot_of(recipe)["layers"] = _with_a_geom(_plot_of(recipe)["layers"])
        return recipe, "plot part"
    if all(isinstance(v, dict) and "type" in v for v in part.values()):
        recipe["data_schemas"]["A"]["input_fields"].update(part)
        _with_an_entity(recipe["data_schemas"]["A"])
        return recipe, "fields"
    return None, "its top-level keys (" + ", ".join(map(str, list(keys)[:4])) + ") are not those of a recipe or of a part of one"


def _check_as_a_file(recipe: dict):
    """The check as the app runs it on a file: the recipe is written and read again, so the file-level checks (a boolean key, T07) see it too."""
    with tempfile.TemporaryDirectory() as folder:
        name = recipe["id"] if isinstance(recipe.get("id"), str) and re.fullmatch(r"[\w-]+", recipe["id"]) else "m"
        path = Path(folder) / f"{name}.yaml"
        path.write_text(dump_plain(recipe, sort_keys=False, allow_unicode=True), encoding="utf-8")
        return check_recipe_file(path, "run", catalogs=_catalogs())


def _wrapper_check(block_text: str, key: str):
    """T13: the block is the content of a file that a recipe includes under `key`; the check reads the file as the app does."""
    recipe = _base()
    with tempfile.TemporaryDirectory() as folder:
        (Path(folder) / "fragment.yaml").write_text(block_text, encoding="utf-8")
        recipe["data_schemas"]["A"][key] = Include("fragment.yaml")
        path = write_recipe(Path(folder) / "m.yaml", recipe)
        return check_recipe_file(path, "run", catalogs=_catalogs())


def judge(block: Block):
    """(error codes, kind, the recipe it was put into, the errors as text). The kind is `?` when the block cannot be sorted."""
    try:
        part = yaml.load(block.text, Loader=_BlockLoader)
    except yaml.YAMLError as error:
        return [], "?", None, f"is not valid YAML ({' '.join(str(error).split())[:160]})"
    if block.mark == "T13" and isinstance(part, dict) and len(part) == 1:
        result = _wrapper_check(block.text, next(iter(part)))
        return [p.code for p in result.errors], "fragment", None, "\n".join(p.text(block.where) for p in result.errors)
    recipe, kind = put_into_recipe(_stand_in(part))
    if recipe is None:
        return [], "?", None, kind
    result = _check_as_a_file(recipe)
    return [p.code for p in result.errors], kind, recipe, "\n".join(p.text(block.where) for p in result.errors)


# -- drawing the layers once, with small invented data

MAPPINGS = ({"x": "g", "y": "n", "fill": "g", "colour": "g", "label": "g", "group": "g", "ymin": "n", "ymax": "m", "xend": "m", "yend": "m"},
            {"x": "n", "y": "m", "fill": "g", "colour": "g", "label": "g", "group": "g", "ymin": "n", "ymax": "m", "xend": "m", "yend": "m"},
            {"x": "n", "y": "m"}, {"x": "g"}, {"x": "n"},
            # a figure is refused for a column its layers cannot show, so each shape of layer has a mapping with its own looks only
            {"x": "g", "y": "n"}, {"x": "g", "ymin": "n", "ymax": "m"}, {"x": "n", "y": "m", "xend": "m", "yend": "m"}, {"x": "n", "y": "m", "label": "g"})
MAPPINGS = tuple(m for one in MAPPINGS for m in ([one, {a: c for a, c in one.items() if a != "fill"}] if "fill" in one else [one]))   # a text or a line has no fill
FRAME = {"g": ["u", "v", "u", "v"], "n": [1.0, 2.0, 3.0, 4.0], "m": [2.0, 1.0, 4.0, 3.0]}


def _facet_columns(plot: dict) -> list:
    """The columns a facet layer of the plot names in its parameters: the layer alone cannot say that the data holds them."""
    names = []
    for layer in plot.get("layers") or []:
        if isinstance(layer, dict) and "facet" in str(layer.get("name")):
            for value in (layer.get("params") or {}).values():
                names += [v for v in (value if isinstance(value, list) else [value]) if isinstance(v, str) and v.isidentifier()]
    return names


def draw_failures(recipe: dict) -> list:
    """What does not draw in the plots of a recipe. A plot is drawn with each of a few invented mappings over the columns `g`
    (text) and `n` (numbers), because a layer alone does not say its columns; it passes when one of them draws. A plot that
    writes its own mapping is tried with it first, its columns named `n` when they are numbers in the base recipe."""
    failures = []
    for group in (recipe.get("analysis_groups") or {}).values():
        for plot_id, plot in ((group or {}).get("plots") or {}).items():
            if not isinstance(plot, dict) or not isinstance(plot.get("layers"), list):
                continue
            own = plot.get("mapping") if isinstance(plot.get("mapping"), dict) and plot["mapping"] else None
            tries = ([{aes: ("n" if column in ("x", "y") else "g") for aes, column in own.items()}] if own else []) + list(MAPPINGS)
            errors = []
            for mapping in tries:
                spec = {**{k: v for k, v in plot.items() if k != "mapping"}, "mapping": mapping, "from": "d"}
                frame = pl.DataFrame({**{column: FRAME[column] for column in set(mapping.values())}, **{name: FRAME["g"] for name in _facet_columns(plot)}})
                try:
                    VizFactory().render(frame, {"plots": {plot_id: spec}}, plot_id).draw()
                    errors = []
                    break
                except Exception as error:   # noqa: BLE001 - whatever the factory or plotnine says is the finding
                    errors.append(" ".join(str(error).split())[:300])
            if errors:
                # the tries that lack a column or an aesthetic say nothing about the layer: tell the first error that is about the layer itself
                about_the_layer = [e for e in errors if "needs the aesthetic" not in e and "is not a column" not in e]
                failures.append(f"plot {plot_id}: {(about_the_layer or errors)[0]}")
    return failures



# -- the tests

def _id(block):
    return block.where


def _is_a_complete_recipe(block: Block) -> bool:
    try:
        part = yaml.load(block.text, Loader=_BlockLoader)
    except yaml.YAMLError:
        return False
    return isinstance(part, dict) and {"data_schemas", "analysis_groups"} <= set(part)


def test_the_blocks_are_found_on_the_pages():
    pages = {b.page for b in BLOCKS}
    assert len(BLOCKS) > 150, f"only {len(BLOCKS)} YAML blocks found: the search of the pages found too little"
    assert {"README.md", STRUCTURE_FILE, "docs/user_guide/blueprint_data_analysis_recipe_authoring.qmd",
            "docs/appendix/transformer_actions.qmd",
            ".claude/rules/rules_data_analysis_recipe_structure.md", ".claude/rules/rules_agent_role_bioscientist.md"} <= pages


@pytest.mark.parametrize("block", [b for b in BLOCKS if b.page not in NOT_CHECKED_YET], ids=_id)
def test_a_documentation_example_is_what_its_page_says(block):
    codes, kind, recipe, problems = judge(block)
    if block.mark == "not a recipe":
        assert not _is_a_complete_recipe(block), f"{block.where}: marked `not a recipe` but it is a complete recipe: remove the mark"
        return
    if block.mark:
        assert not kind.startswith("?"), (f"{block.where}: marked `refused {block.mark}` but it cannot be placed in a recipe ({problems}): "
                                          "mark it `not a recipe`, or show a part with a clear place")
        assert block.mark in codes, (f"{block.where}: marked `refused {block.mark}` but the recipe check gives "
                                     f"{sorted(set(codes)) or 'no error'}: write the code the check gives in the mark, or correct the example")
        return
    assert not kind.startswith("?"), (f"{block.where}: this block cannot be sorted: {problems}. Make it a part of a recipe with a clear place, "
                                      "or mark it on the line before the fence: `<!-- example: not a recipe -->` (a deployment file, a tutorial) "
                                      "or `<!-- example: refused <code> -->` (an old form shown as wrong)")
    assert not codes, f"{block.where}: copied into a recipe this example is refused. Correct the page, or mark it as wrong on purpose.\n{problems}"
    failures = draw_failures(recipe) if kind in DRAWN_KINDS else []
    assert not failures, f"{block.where}: the recipe check passes but a layer does not draw: " + "; ".join(failures) + ". Correct the layer on the page."


def test_a_page_that_is_not_checked_yet_still_has_a_block_that_fails():
    for page, why in NOT_CHECKED_YET.items():
        failing = [b for b in BLOCKS if b.page == page and not b.mark and (judge(b)[0] or judge(b)[1] == "?")]
        assert failing, f"{page} has no failing block now: remove it from NOT_CHECKED_YET ({why})"


def test_every_page_in_not_checked_yet_is_a_page_with_blocks():
    assert set(NOT_CHECKED_YET) <= {b.page for b in BLOCKS}



# -- the sorting itself, on small blocks written here (it must be able to fail)

def _block(text, mark=None):
    return Block("page.qmd", 7, text, mark)


def test_a_wrong_key_is_found_with_the_page_and_the_line():
    codes, kind, _, problems = judge(_block("- action: polars_sort\n  by: [a]\n  maintain_order: true\n  bogus_key: 1\n"))
    assert kind == "steps" and "ST03" in codes and "page.qmd:7" in problems


def test_a_correct_step_list_has_no_error():
    codes, kind, _, _ = judge(_block("- action: polars_sort\n  by: [a]\n  maintain_order: true\n"))
    assert kind == "steps" and codes == []


def test_a_named_place_is_checked_as_a_place_and_a_plot_with_steps_as_a_plot():
    place = "ui_label: Counts\nfrom: Genes\nsteps:\n  - action: polars_group_by\n    by: [a]\n    maintain_order: true\n    %s: {n: pl.len()}\n"
    assert judge(_block(place % "named_aggs"))[:2] == ([], "place")
    assert judge(_block(place % "agg"))[0], "a wrong key in a step of the place is refused"
    codes, kind, _recipe, _text = judge(_block(place % "named_aggs" + "mapping: {x: a}\n"))
    assert kind == "plot" and "F06" in codes


def test_a_wrong_layer_parameter_does_not_draw_although_the_check_passes():
    codes, kind, recipe, _ = judge(_block("- name: plotnine_geom_point\n  params:\n    size: big\n"))
    assert codes == [] and kind == "layers"
    assert draw_failures(recipe), "the wrong parameter `size: big` should not draw"


def test_a_correct_layer_draws():
    codes, kind, recipe, _ = judge(_block("- name: plotnine_geom_point\n  params:\n    size: 3\n"))
    assert codes == [] and kind == "layers" and draw_failures(recipe) == []


def test_a_wrong_layer_name_is_refused_by_the_check():
    assert judge(_block("- name: plotnine_geom_pointt\n"))[0]


def test_an_old_form_is_refused_with_its_code():
    assert "F02" in judge(_block("tier2:\n  steps:\n    - action: polars_sort\n      by: [a]\n      maintain_order: true\n"))[0]


def test_a_wrapper_in_an_included_file_is_refused_with_T13():
    assert "T13" in judge(_block("input_fields:\n  a:\n    type: String\n", mark="T13"))[0]
    assert "T13" in judge(_block("tier1:\n  steps: []\n", mark="T13"))[0], "the wrapper of a tier file is refused too"


def test_a_deployment_file_cannot_be_sorted():
    _, kind, _, problems = judge(_block("deployment_type: local\nlocations:\n  user_data: /x\n"))
    assert kind == "?" and "top-level keys" in problems


def test_an_empty_block_and_a_damaged_block_cannot_be_sorted():
    assert judge(_block(""))[1] == "?"
    assert judge(_block("a: [1, 2\n"))[1] == "?"
    assert judge(_block("- 1\n- 2\n"))[1] == "?"


def test_a_repeated_key_in_a_block_cannot_be_sorted():
    assert judge(_block("layers:\n  - name: plotnine_geom_bar\nlayers: []\n"))[1] == "?"


def test_a_complete_recipe_is_taken_as_it_is():
    recipe = _base()
    codes, kind, _, _ = judge(_block(yaml.safe_dump(recipe, sort_keys=False)))
    assert kind == "recipe" and codes == [], codes
    del recipe["analysis_groups"]["main"]["ui_label"]
    codes, kind, _, _ = judge(_block(yaml.safe_dump(recipe, sort_keys=False)))
    assert kind == "recipe" and "G01" in codes


def test_the_mark_is_read_only_on_the_exact_comment():
    lines = {"<!-- example: refused F02 -->": "F02", "<!-- example: not a recipe -->": "not a recipe", "  <!-- example: refused T13 -->  ": "T13",
             "<!-- example: refused f02 -->": None, "<!-- example: wrong -->": None, "<!-- note -->": None, "example: refused F02": None}
    for line, expected in lines.items():
        found = MARK.match(line)
        assert ((found.group(2) or "not a recipe") if found else None) == expected, line


def test_a_mark_on_the_line_before_the_fence_marks_the_block(tmp_path, monkeypatch):
    page = tmp_path / "docs" / "p.qmd"
    page.parent.mkdir()
    page.write_text("text\n\n<!-- example: refused F02 -->\n```yaml\na: 1\n```\n\n```yaml\nb: 2\n```\n\n<!-- example: not a recipe -->\n\n```yaml\nc: 3\n```\n",
                    encoding="utf-8")
    monkeypatch.setattr(sys.modules[__name__], "ROOT", tmp_path)
    marks = [(b.line, b.mark) for b in _blocks_of_page("docs/p.qmd")]
    assert marks == [(4, "F02"), (8, None), (14, None)], "a mark must stand on the line just before the fence"

