"""D-1283: run C of `assets/scripts/migrate_recipe_format.py` stops on a recipe file that is not UTF-8: one plain block on stderr, exit 1, no traceback, nothing deleted."""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "assets" / "scripts" / "migrate_recipe_format.py"

RECIPE = """id: r
data_schemas: {}
joins:
  J:
    ingredients: []
    steps: {tier1: []}
    final_contract: !include frag.yaml
analysis_groups: {}
"""


def test_run_c_refuses_a_file_that_is_not_utf8_and_exits_1(tmp_path):
    (tmp_path / "frag.yaml").write_text("sample_id: categorical\n", encoding="utf-8")
    (tmp_path / "r.yaml").write_text(RECIPE, encoding="utf-8")
    (tmp_path / "other.yaml").write_bytes("id: o\ninfo: {ui_label: København}\nx: !include frag.yaml\n".encode("latin-1"))
    env = {**os.environ, "PYTHONUTF8": "1", "PYTHONPATH": os.pathsep.join(filter(None, [str(ROOT), os.environ.get("PYTHONPATH", "")]))}
    done = subprocess.run([sys.executable, str(SCRIPT), "--run", "C", "--apply", str(tmp_path / "r.yaml")], capture_output=True, text=True, encoding="utf-8", env=env, timeout=120)
    assert done.returncode == 1
    assert "not UTF-8" in done.stderr and "TEST_LAB" in done.stderr and "other.yaml" in done.stderr
    assert "Traceback" not in done.stderr
    assert (tmp_path / "frag.yaml").exists()
