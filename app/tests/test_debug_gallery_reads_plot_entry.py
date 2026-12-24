"""debug_gallery.py reads each plot entry itself (no `spec:` key, rules_data_analysis_recipe_structure.md section 8).

Runs the assembler and the gallery script as the bioscientist workflow does, on a shipped recipe whose plots read
joined tables, and asserts that the plots render. Edge case covered: a plot that is not in the output is a failure, not a skip.
"""
import re
import subprocess
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RECIPE = PROJECT_ROOT / "testing/recipes/figshare_integration.yaml"
ASSEMBLER = PROJECT_ROOT / "libs/transformer/tests/debug_assembler.py"
GALLERY = PROJECT_ROOT / "libs/viz_factory/tests/debug_gallery.py"
SUMMARY = re.compile(r"GALLERY COMPLETE .* (\d+)/(\d+) rendered, (\d+) failed")


def _run(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, *args], capture_output=True, text=True, cwd=PROJECT_ROOT, timeout=600)


@pytest.mark.skipif(not RECIPE.exists(), reason="shipped figshare demo recipe not present")
def test_gallery_renders_plots_read_from_plot_entries(tmp_path):
    tmp_root = tmp_path / "assembled"
    out_root = tmp_path / "plots"
    assembled = _run([str(ASSEMBLER), "--data-analysis-recipe", str(RECIPE), "--tmp", str(tmp_root)])
    assert assembled.returncode == 0, assembled.stdout + assembled.stderr

    gallery = _run([str(GALLERY), "--data-analysis-recipe", str(RECIPE),
                    "--tmp", str(tmp_root), "--output_root", str(out_root)])
    assert gallery.returncode == 0, gallery.stdout + gallery.stderr
    found = SUMMARY.search(gallery.stdout)
    assert found, gallery.stdout
    rendered, total, failed = map(int, found.groups())
    # the figshare recipe has 3 plots, all reading the joined table figshare_triple_join: every one must render, none may be skipped for a missing `spec`
    assert total == 3
    assert rendered == 3 and failed == 0, gallery.stdout
    pngs = list(out_root.rglob("*.png"))
    assert len(pngs) == rendered


ALL_PLOTS_RECIPE = PROJECT_ROOT / "testing/recipes/1_test_data_ST22_dummy.yaml"


@pytest.mark.skipif(not ALL_PLOTS_RECIPE.exists(), reason="shipped ST22 demo recipe not present")
def test_gallery_renders_every_plot_including_those_on_source_tables(tmp_path):
    """The 22 plots of the 1_ recipe (item 460 adds resistance genes by sequence type, item 518 the disinfectant genes): 18 read joins, 4 read a source table directly (ResFinder, QA_year_types, QA_aggregated_no_key). Plots with their own tier3 steps (the
    amr_heatmap and the three plots that count samples) are drawn from the table with those steps applied."""
    tmp_root = tmp_path / "assembled"
    out_root = tmp_path / "plots"
    assembled = _run([str(ASSEMBLER), "--data-analysis-recipe", str(ALL_PLOTS_RECIPE), "--tmp", str(tmp_root)])
    assert assembled.returncode == 0, assembled.stdout + assembled.stderr
    gallery = _run([str(GALLERY), "--data-analysis-recipe", str(ALL_PLOTS_RECIPE),
                    "--tmp", str(tmp_root), "--output_root", str(out_root)])
    found = SUMMARY.search(gallery.stdout)
    assert found, gallery.stdout
    rendered, total, failed = map(int, found.groups())
    assert total == 22 and rendered == 22 and failed == 0, gallery.stdout
