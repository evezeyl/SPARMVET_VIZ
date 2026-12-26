"""`assets/scripts/check_launch_commands.py` also checks documented `python <script>.py --flag` commands.

A page once documented `generate_demo_data.py --out-dir` when the script takes `--out`.
"""
from pathlib import Path

from assets.scripts.check_launch_commands import check_script_command, script_commands_in

ROOT = Path(__file__).resolve().parents[2]
PAGE = ROOT / "docs" / "appendix" / "running_helper_scripts.qmd"


def _page(tmp_path: Path, text: str) -> Path:
    page = tmp_path / "page.md"
    page.write_text(text, encoding="utf-8")
    return page


def test_finds_a_command_over_several_lines_and_skips_prose(tmp_path):
    page = _page(tmp_path, "Run `assets/scripts/a.py --no` when needed.\n"
                           "```bash\n# ./.venv/bin/python a.py --commented\n"
                           "PYTHONPATH=. ./.venv/bin/python assets/scripts/a.py \\\n"
                           "    --out x --seed=3\n```\n")
    assert list(script_commands_in(page)) == [(4, "assets/scripts/a.py", ["--out", "--seed"])]


def test_an_unknown_flag_fails_and_is_named():
    ok, message = check_script_command("assets/scripts/generate_demo_data.py", ["--out-dir"], ROOT)
    assert not ok and "--out-dir" in message


def test_known_flags_and_aliases_pass():
    assert check_script_command("assets/scripts/generate_demo_data.py", ["--out", "--seed"], ROOT)[0]
    assert check_script_command("assets/scripts/create_data_analysis_recipe.py", ["--outfile"], ROOT)[0]


def test_a_missing_script_fails():
    ok, message = check_script_command("assets/scripts/no_such_script.py", [], ROOT)
    assert not ok and "not found" in message


def test_a_script_without_argparse_is_not_run(tmp_path):
    (tmp_path / "s.py").write_text("from pathlib import Path\nPath('ran').write_text('x')\n", encoding="utf-8")
    ok, message = check_script_command("s.py", [], tmp_path)
    assert not ok and "argparse" in message
    assert not (tmp_path / "ran").exists()


def test_every_script_command_of_the_helper_scripts_page_is_accepted():
    commands = list(script_commands_in(PAGE))
    assert len(commands) >= 6
    failed = [(n, path, check_script_command(path, flags, ROOT)) for n, path, flags in commands]
    assert [f for f in failed if not f[2][0]] == []
