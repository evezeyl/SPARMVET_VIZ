"""`debug_config_loader.py` prints what a recipe holds now: tables, tier places, joins, groups and plots."""
from pathlib import Path

from libs.utils.tests import debug_config_loader as tool

ROOT = Path(__file__).resolve().parents[3]
DEMO = ROOT / "testing/recipes/1_test_data_ST22_dummy.yaml"


def test_the_demo_recipe_is_printed_with_its_places_and_plots(capsys):
    assert tool.main(["--yaml", str(DEMO)]) == 0
    printed = capsys.readouterr().out.splitlines()
    assert any(line.startswith("  Virulence_by_ST: ") and line.endswith(" tier 1 steps") for line in printed)
    assert any(line.startswith("    tier3 gene_share_grid: from gene_share_by_st, ") for line in printed)
    assert "    virulence_by_sequence_type: from gene_share_grid" in printed
    assert any(line.startswith("  MLST: ") and " input fields, " in line for line in printed)


def test_a_recipe_that_cannot_be_loaded_ends_with_an_error(tmp_path, capsys):
    assert tool.main(["--yaml", str(tmp_path / "missing.yaml")]) == 1
    captured = capsys.readouterr()
    assert "Cannot load " in captured.err
    assert "analysis_groups:" not in captured.out
