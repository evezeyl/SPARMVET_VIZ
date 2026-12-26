"""The demo recipe writes how it rounds a percentage: one decimal, an exact half away from zero (`round(1, mode='half_away_from_zero')`). Without the rule Polars rounds an
exact half to the even number (6.25 to 6.2), which is a choice the reader of a figure cannot see. The demo data have no exact half, so this test makes one: 1 of 16 samples is 6.25 %.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/equality/test_rounding_of_an_exact_half.py -q
"""
import contextlib
import io
import re
from pathlib import Path

import polars as pl
import yaml

import transformer.actions  # noqa: F401  (loads the registry)
from app.tests.equality import reference_1_test_data_ST22_dummy as reference
from transformer.data_assembler import DataAssembler
from utils.recipe_loader import load_recipe

ROOT = Path(__file__).resolve().parents[3]
RECIPES = ROOT / "testing/recipes"
DEMO = "1_test_data_ST22_dummy"
FOLDER = RECIPES / DEMO
SAMPLES = [f"s{i:02d}" for i in range(16)]


def _run(table: pl.DataFrame, steps: list) -> pl.DataFrame:
    with contextlib.redirect_stdout(io.StringIO()):
        return DataAssembler({"t": table.lazy()}, recipe_id="t", join_id="t").assemble(steps).collect()


def _recipe() -> dict:
    raw, problems = load_recipe(str(RECIPES / f"{DEMO}.yaml"))
    assert not problems, problems
    return raw


def test_every_rounding_of_the_recipe_says_the_number_of_decimals_and_the_rule():
    written = [(path, found) for path in [RECIPES / f"{DEMO}.yaml", *sorted(FOLDER.rglob("*.yaml"))]
               for found in re.findall(r"\.round\([^)]*\)", path.read_text(encoding="utf-8"))]
    assert written, "the recipe rounds percentages"
    assert {found for _, found in written} == {".round(1, mode='half_away_from_zero')"}, written


def test_the_label_of_the_multidrug_figure_rounds_an_exact_half_away_from_zero():
    table = pl.DataFrame({"sample_id": SAMPLES, "country": "Norway", "source": "Layer", "predicted_mdr": ["Yes"] + ["No"] * 15})
    steps = _recipe()["joins"]["ResFinder_with_metadata"]["tier3"]["predicted_mdr_per_country"]["steps"]
    made = _run(table, steps)
    label = made.filter(pl.col("predicted_mdr") == "Yes")["group_label"].item()
    assert label.startswith("Norway\n1 of 16 predicted MDR\n6.3%\n(95% CI "), label
    assert label == reference.sample_counts_table("predicted_mdr_by_country", table)["group_label"][-1]


def test_the_plasmid_figure_rounds_an_exact_half_away_from_zero():
    lines = pl.DataFrame({"sample_id": SAMPLES, "country": "Norway", "plasmid_name": ["IncX"] + [None] * 15})
    recipe = _recipe()["joins"]["PlasmidFinder_with_metadata"]
    counted = _run(lines, recipe["tier2"]["plasmid_counts"]["steps"])
    shares = _run(counted, recipe["tier3"]["plasmid_share_by_country"]["steps"])
    want = {"IncX": 6.3, "no plasmid reported": 93.8}
    assert dict(shares.select("plasmid_name", "share_of_samples_pct").rows()) == want
    assert dict(reference.plasmid_share(lines).select("plasmid_name", "share_of_samples_pct").rows()) == want


def test_the_two_figures_by_sequence_type_round_an_exact_half_away_from_zero():
    virulence = pl.DataFrame({"sample_id": SAMPLES, "sequence_type": "1", "Selected_Virulence_Genes": ["hlyF"] + [None] * 15})
    shares = _run(virulence, yaml.safe_load((FOLDER / "wrangling/Virulence_by_ST_tier2.yaml").read_text())["steps"])
    assert dict(shares.select("Selected_Virulence_Genes", "share_of_samples_pct").rows()) == {"hlyF": 6.3, "None of the 11 preselected genes reported": 93.8}
    resistance = pl.DataFrame({"sample_id": SAMPLES, "sequence_type": "1", "gene": ["tet(A)"] + [None] * 15, "amr_category": ["Tetracyclines"] + [None] * 15})
    shares = _run(resistance, yaml.safe_load((FOLDER / "wrangling/ResFinder_by_ST_tier2.yaml").read_text())["steps"])
    assert dict(shares.select("gene", "share_of_samples_pct").rows()) == {"tet(A)": 6.3, "No AMR gene reported": 93.8}
