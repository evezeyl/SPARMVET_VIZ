"""The guide of the demo recipe `1_test_data_ST22_dummy` (RECIPE-GUIDE-BUILD; D-1634, D-1659, D-1661, D-1663): the facts in it are those of the recipe.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_example_guide.py -q

What is proved: it has the agreed form and the version of its recipe; every place it names in bold is a place of the recipe, under the name HOME shows; every figure is named (the canaries as
their group); each limit of the recipe is in the guide, and where the recipe gives no reason the guide says "no justification given"; it travels with every release that ships its recipe.
What a test cannot judge: whether a reader understands it (the acceptance test of D-1661, done by a person).
"""
import re
import tomllib
from pathlib import Path

import pytest

from utils import recipe_guide as rg
from utils.recipe_loader import load_recipe

ROOT = Path(__file__).resolve().parents[2]
RECIPE = ROOT / "testing" / "recipes" / "1_test_data_ST22_dummy.yaml"


@pytest.fixture(scope="module")
def guide():
    found = rg.read_guide(rg.find_guide(RECIPE))
    assert found is not None and not found.problem
    return found.text


@pytest.fixture(scope="module")
def raw():
    return load_recipe(RECIPE)[0]


def test_it_has_the_agreed_form_and_the_version_of_its_recipe(guide, raw):
    assert rg.form_notices(guide) == []
    assert rg.version_notice(rg.guide_version(guide), rg.version_of(raw)) == ""
    assert [ln for ln in guide.splitlines() if ln.strip()][1] == rg.FIRST_SENTENCE


def test_every_place_it_names_in_bold_is_a_place_of_the_recipe(guide, raw):
    titles = {p.title for p in rg.outline_of(raw)}
    named = re.findall(r"\*\*([^*]+\(T[123]\))\.?\*\*", guide)
    assert len(named) >= 15
    assert [n for n in named if n not in titles] == []


def test_every_figure_is_named_and_the_canaries_by_their_group(guide, raw):
    figures = guide.split(rg.HEADINGS[3][0])[1]
    missing = []
    for group in raw["analysis_groups"].values():
        if group["ui_label"].startswith("QA canaries"):
            assert "QA Canaries" in guide
            continue
        for plot in group["plots"].values():
            words = re.sub(r"[^\w\s-]", "", plot["ui_label"]).strip()
            named = words in figures or (words == "Predicted MDR by Source" and "Predicted MDR by Country, by Source" in figures)
            missing += [] if named else [words]
    assert missing == []


def test_every_limit_of_the_recipe_is_in_the_guide_with_its_reason_or_the_words_that_none_is_given(guide, raw):
    steps = "\n".join(s for p in rg.outline_of(raw) for s, _ in p.steps)
    for in_recipe, in_guide in [("pl.col('identity') > 90", "identity is above 90"), ("pl.col('overlap') > 80", "overlap is above 80"), ("pl.col('categories_per_sample') >= 3", "from **3 categories**"),
                                ("year is between 2023 and 2025 (both ends included)", "**2023 to 2025**"), ("pl.col('year') < 2024", "Early before 2024"), ("1.96", "z = 1.96"), ("== 'Susceptible'", "`Susceptible` counts 0")]:
        assert in_recipe in steps and in_guide in guide, (in_recipe, in_guide)
        line = next(ln for ln in guide.splitlines() if in_guide in ln)
        assert "no justification given" in line or "doi 10.1111" in line, line


def test_a_release_that_ships_a_recipe_ships_its_guide():
    copies = {c["src"]: c["dest"] for c in tomllib.loads((ROOT / "release" / "profile.toml").read_text(encoding="utf-8"))["copy"]}
    shipped = [s for s in copies if s.startswith("testing/recipes/") and s.endswith(".yaml") and not s.endswith(".data.yaml")]
    assert "testing/recipes/1_test_data_ST22_dummy.yaml" in shipped
    for src in shipped:
        own = rg.guide_file_of(src)
        if (ROOT / own).is_file():
            assert copies.get(own.as_posix()) == rg.guide_file_of(copies[src]).as_posix()


def test_what_no_reported_result_means_is_said_in_one_place_with_the_columns_that_tell_the_two_cases_apart(guide, raw):
    """ResFinder and PlasmidFinder: a sample with no reported result has two causes without a step; the marker of the table tells them apart; both facts are in the recipe."""
    section = guide.split("**What `no reported result` means")[1].split("## 3.")[0]
    tables = raw["data_schemas"]
    for table, marker in [("ResFinder", "ResFinder_not_in_original_data"), ("PlasmidFinder", "PlasmidFinder_not_in_original_data")]:
        assert tables[table]["completion"]["marker"] == marker and marker in section
    steps = "\n".join(s for p in rg.outline_of(raw) for s, _ in p.steps)
    assert "ResFinder_not_in_original_data" in steps and "PlasmidFinder_not_in_original_data" in steps, "the recipe itself reads the marker"
    assert "(a)" in section and "(b)" in section and "confirm it with the person who ran the tool" in section


def test_the_names_the_guide_gives_to_groups_and_places_are_the_recipes_own(guide, raw):
    steps = "\n".join(s for p in rg.outline_of(raw) for s, _ in p.steps)
    for word in ("no country", "no source", "no plasmid reported"):
        assert word in steps and word in guide, word
    places = {p.title: p for p in rg.outline_of(raw)}
    assert "QC Reads Anchor (T1)" in places["QC Reads Horizontal Barplot"].reads
    assert all("Quast with metadata (T1)" in places[name].reads for name in ("Assembly Quality Dotplot", "Miaou 🐈"))
    assert places["Phenotype Genome Length Fragmentation"].reads == ("Summary phenotype length fragmentation (T1)",)
    assert places["Summary phenotype length fragmentation (T1)"].reads == ("Summary (T1)", "Summary quality (T1)")
    assert places["Summary (T1)"].reads == ("the data file of Summary",) and places["Summary quality (T1)"].reads == ("the data file of Summary quality",), "no metadata: no country, source or year to filter on"
    for place in ("QC Reads Anchor (T1)", "Quast with metadata (T1)"):
        assert place in guide.split("### Where to put your own filter")[1]


def test_the_two_lists_hold_no_sample_id_and_the_guide_says_so(guide, raw):
    for table in ("APEC_STEC_virulence_genes", "AMR_phenotype_reference"):
        assert "sample_id" not in raw["additional_datasets_schemas"][table]["input_fields"]
    assert "sample_id" in raw["data_schemas"]["ResFinder"]["input_fields"]
    assert "Every table of samples has the column `sample_id`" in guide and "The two lists" in guide
