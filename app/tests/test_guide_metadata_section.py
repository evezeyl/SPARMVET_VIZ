"""The section "Your metadata" of the guides of the shipped recipes (D-1911): its columns are the recipe's, its example is a file the app accepts, and what it says the app refuses
is refused. A metadata file that does not follow the recipe is refused, so a section that names other columns sends the user to a refusal.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_guide_metadata_section.py -q
"""
import contextlib
import csv
import io
import re
from pathlib import Path

import pytest

from app.modules.data_import_check import Candidate, check_candidates
from app.modules.orchestrator import DataOrchestrator
from utils import recipe_guide as rg
from utils.id_completion import METADATA_ID
from utils.table_keys import load_data_analysis_recipe

ROOT = Path(__file__).resolve().parents[2]
FOLDERS = (ROOT / "testing" / "recipes", ROOT / "config" / "data_analysis_recipes", ROOT / "assets" / "gallery_data")
HEADING = "### Your metadata"
# the words the section uses for the types of the recipe; a type that is not here fails the test until its plain word is chosen
TYPE_WORDS = {"String": "text", "Categorical": "text", "Int64": "whole number", "Float64": "number"}


def _metadata_recipes() -> dict[str, Path]:
    found = {}
    for folder in FOLDERS:
        for path in sorted(folder.rglob("*.yaml")):
            if re.search(r"^metadata_schema:", path.read_text(encoding="utf-8"), re.MULTILINE):
                found[path.parent.name if path.name == "data_analysis_recipe.yaml" else path.stem] = path
    return found


RECIPES = _metadata_recipes()
GUIDED = sorted(name for name, path in RECIPES.items() if rg.find_guide(path) is not None)


def test_the_shipped_recipes_with_metadata_are_those_looked_at():
    # a new recipe with metadata is added here on purpose: with a guide it is checked below; without one, say so
    assert sorted(RECIPES) == GUIDED == ["1_test_data_ST22_dummy", "figshare_integration"]


def _section(text: str) -> str:
    assert HEADING in text, f'the guide of a recipe with metadata has no section "{HEADING}"'
    return re.split(r"^#{1,3} ", text.split(HEADING, 1)[1], maxsplit=1, flags=re.MULTILINE)[0]


def _guide_section(name: str) -> str:
    return _section(rg.read_guide(rg.find_guide(RECIPES[name])).text)


def _columns_of_the_section(section: str) -> list[tuple[str, str]]:
    return re.findall(r"^\| `([^`]+)` \| ([^|]+?) \|", section, re.MULTILINE)


def _columns_of_the_recipe(name: str) -> list[tuple[str, str]]:
    fields = load_data_analysis_recipe(RECIPES[name]).raw["metadata_schema"]["input_fields"]
    return [(f.get("original_name") or slug, TYPE_WORDS[f["type"]]) for slug, f in fields.items()]


def _example(section: str) -> list[list[str]]:
    block = re.search(r"```text\n(.*?)```", section, re.DOTALL).group(1)
    return [line.split("\t") for line in block.rstrip("\n").split("\n")]


@pytest.mark.parametrize("name", GUIDED)
def test_the_section_names_the_columns_of_the_recipe_with_their_types(name):
    assert sorted(_columns_of_the_section(_guide_section(name))) == sorted(_columns_of_the_recipe(name))


@pytest.mark.parametrize("name", GUIDED)
def test_the_example_is_three_lines_under_the_columns_of_the_recipe(name):
    head, *lines = _example(_guide_section(name))
    assert sorted(head) == sorted(c for c, _ in _columns_of_the_recipe(name))
    assert len(lines) == 3 and all(len(line) == len(head) for line in lines)


class Upload:
    """The app's own check of a metadata file, on the example data of the recipe (nothing is kept). `rows` are lists of cells under `head`."""

    def __init__(self, name: str, work: Path):
        self.name, self.work, self.number = name, work, 0
        self.orch = DataOrchestrator(RECIPES[name].parent)
        with contextlib.redirect_stdout(io.StringIO()):
            path = self.orch.locate_dataset_file(name, METADATA_ID, self.orch.dataset_schemas(name)[METADATA_ID])
        with open(path, newline="", encoding="utf-8") as handle:
            self.head, *self.rows = list(csv.reader(handle, delimiter="\t"))

    def __call__(self, head, rows, file_name="m.tsv"):
        self.number += 1
        path = self.work / f"{self.number}_{file_name}"
        with open(path, "w", newline="", encoding="utf-8") as handle:
            csv.writer(handle, delimiter="\t", lineterminator="\n").writerows([head, *rows])
        with contextlib.redirect_stdout(io.StringIO()):
            (verdict,) = check_candidates(self.orch, self.name, [Candidate(file_name, path, METADATA_ID)])
        return verdict

    def changed(self, column: str, value: str):
        first = [value if h == column else v for h, v in zip(self.head, self.rows[0])]
        return self(self.head, [first, *self.rows[1:]])


@pytest.mark.parametrize("name", GUIDED)
def test_the_example_of_the_guide_is_accepted_by_the_app(name, tmp_path):
    """Made to fit: the three invented ids are replaced by three ids of the recipe's example data, because an update of the metadata keeps the ids of the session.
    The one warning left says that the other samples are not described."""
    upload = Upload(name, tmp_path)
    head, *lines = _example(_guide_section(name))
    at = head.index("sample_id")
    ids = [row[upload.head.index("sample_id")] for row in upload.rows[:3]]
    verdict = upload(head, [[ids[n] if i == at else v for i, v in enumerate(line)] for n, line in enumerate(lines)])
    assert verdict.ok, verdict.error
    assert len(verdict.warnings) == 1 and "NOT complete" in verdict.warnings[0]


@pytest.mark.parametrize("name", GUIDED)
def test_what_the_section_says_is_refused_or_warned_about_is(name, tmp_path):
    upload = Upload(name, tmp_path)
    head, rows = upload.head, upload.rows
    at = head.index("sample_id")
    for column, _ in _columns_of_the_recipe(name):      # "a column above is missing or spelled differently"
        i = head.index(column)
        assert not upload(head[:i] + head[i + 1:], [r[:i] + r[i + 1:] for r in rows]).ok, column
        assert not upload([h.swapcase() if h == column else h for h in head], rows).ok, column
    assert not upload(head, [*rows, rows[0]]).ok                                                          # twice
    assert not upload(head, [*rows, [("not_of_this_analysis" if i == at else v) for i, v in enumerate(rows[0])]]).ok
    assert not upload(head, rows, file_name="m.csv").ok
    accepted = upload(head, rows[1:])                                                                     # a sample not described
    assert accepted.ok and not accepted.ask and "NOT complete" in accepted.warnings[0]
    assert upload(head[::-1] + ["note"], [r[::-1] + ["x"] for r in rows]).ok                              # any order, other columns


def test_an_empty_cell_and_the_words_for_no_value_are_read_as_the_sections_say(tmp_path):
    demo = Upload("1_test_data_ST22_dummy", tmp_path)
    for value in ("NA", "-", "2024,0"):
        assert not demo.changed("Year", value).ok, value
    for column in ("Source", "Year", "Country"):
        assert demo.changed(column, "").ok, column
    figshare = Upload("figshare_integration", tmp_path)
    for column in figshare.head:
        if column != "sample_id":
            assert figshare.changed(column, "").ok, column


def test_na_means_no_value_only_in_the_column_of_the_diagnosis():
    recipe = load_data_analysis_recipe(RECIPES["figshare_integration"]).raw["metadata_schema"]
    own = {slug: field["null_values"] for slug, field in recipe["input_fields"].items() if "null_values" in field}
    assert recipe["null_values"] == [""] and own == {"final_diagnosis": ["", "NA", "n/a"]}
    demo = load_data_analysis_recipe(RECIPES["1_test_data_ST22_dummy"]).raw["metadata_schema"]
    assert demo["null_values"] == [""] and {s: f["null_values"] for s, f in demo["input_fields"].items() if "null_values" in f} == {"sample_id": ["", "-"]}


def _table(section: str) -> dict[str, list[str]]:
    """column -> [type, must the column be there, may a cell be empty, what it is]"""
    return {m[0]: [c.strip() for c in m[1].split("|")] for m in re.findall(r"^\| `([^`]+)` \|(.*)\|$", section, re.MULTILINE)}


@pytest.mark.parametrize("name", GUIDED)
def test_must_be_there_and_may_be_empty_are_what_the_app_does(name, tmp_path):
    upload = Upload(name, tmp_path)
    for column, (_, there, empty, _what) in _table(_guide_section(name)).items():
        i = upload.head.index(column)
        without = upload(upload.head[:i] + upload.head[i + 1:], [r[:i] + r[i + 1:] for r in upload.rows])
        assert there.startswith("yes") is (not without.ok), f"{column}: must the column be there"
        assert empty.startswith("yes") is upload.changed(column, "").ok, f"{column}: may a cell be empty"


@pytest.mark.parametrize("name", GUIDED)
def test_an_empty_line_at_the_end_is_refused_as_the_section_says(name, tmp_path):
    upload = Upload(name, tmp_path)
    assert "no empty line at the end of the file" in _guide_section(name)
    assert not upload(upload.head, [*upload.rows, []]).ok


def _places_that_keep_some_years(node, found: dict) -> dict:
    """place id -> (first year, last year), for every named place of the recipe whose steps keep the samples of some years only"""
    for key, value in node.items() if isinstance(node, dict) else []:
        for step in value.get("steps", []) if isinstance(value, dict) else []:
            if step.get("action") == "modif_filter" and step.get("column") == "year" and step.get("op") == "between":
                found[key] = tuple(step["value"])
        _places_that_keep_some_years(value, found)
    return found


@pytest.mark.parametrize("name", GUIDED)
def test_the_section_names_the_years_and_the_figures_that_keep_only_those(name):
    raw = load_data_analysis_recipe(RECIPES[name]).raw
    places = _places_that_keep_some_years(raw, {})
    plots = [plot for group in raw["analysis_groups"].values() for plot in group["plots"].values() if plot.get("from") in places]
    section = _guide_section(name)
    if not plots:
        assert "**Years:**" not in section
        return
    (first, last), = {places[plot["from"]] for plot in plots}
    line = next(line for line in section.split("\n") if line.startswith("**Years:**"))
    assert f"only {first} to {last} are shown in the " + " and the ".join(plot["ui_label"] for plot in plots) + "." in line
