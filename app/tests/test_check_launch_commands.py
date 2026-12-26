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
    ok, message = check_script_command("s.py", ["--x"], tmp_path)
    assert not ok and "argparse" in message
    assert not (tmp_path / "ran").exists()


def test_every_script_command_of_the_helper_scripts_page_is_accepted():
    commands = list(script_commands_in(PAGE))
    assert len(commands) >= 6
    failed = [(n, path, check_script_command(path, flags, ROOT)) for n, path, flags in commands]
    assert [f for f in failed if not f[2][0]] == []


def _commands(tmp_path, text):
    return [(script, flags) for _, script, flags in script_commands_in(_page(tmp_path, text))]


def test_options_after_dashes_and_in_a_substitution_belong_to_their_own_command(tmp_path):
    # the lines of rules_verification_testing.md and CONTRIBUTING.md that were wrongly refused
    text = ("```bash\n"
            "PYTHONPATH=. ./.venv/bin/python assets/scripts/run_capped.py --heavy -- ./.venv/bin/python -m pytest libs app/tests \\\n"
            "  $(./.venv/bin/python assets/scripts/list_browser_tests.py --headless-ignores) -n 3 -q\n"
            "PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python assets/scripts/run_capped.py --heavy -- "
            "./.venv/bin/python -m pytest $FILES -q --durations=10\n```\n")
    assert _commands(tmp_path, text) == [
        ("assets/scripts/list_browser_tests.py", ["--headless-ignores"]),
        ("assets/scripts/run_capped.py", ["--heavy"]), ("-m pytest", []),
        ("assets/scripts/run_capped.py", ["--heavy"]), ("-m pytest", ["--durations"])]


def test_table_rows_list_items_and_modules_are_seen_and_placeholders_are_not(tmp_path):
    text = ("| `x.py` | text | `./.venv/bin/python a.py --one \\| head` and `python -m test_lab.dummy --seed 1` |\n"
            "- Run: `python b.py --two && python c.py --three`\n"
            "python assets/scripts/<script>.py --help\n")
    assert _commands(tmp_path, text) == [("a.py", ["--one"]), ("-m test_lab.dummy", ["--seed"]),
                                         ("b.py", ["--two"]), ("c.py", ["--three"])]


def test_a_module_of_this_repository_is_checked_and_another_is_not():
    assert not check_script_command("-m test_lab.dummy", ["--no-such"], ROOT)[0]
    assert check_script_command("-m test_lab.dummy", ["--seed"], ROOT)[0]
    assert "not checked" in check_script_command("-m pytest", ["--durations"], ROOT)[1]


def test_an_option_of_a_subcommand_is_accepted_and_an_unknown_one_is_not():
    assert check_script_command("assets/scripts/decision_ledger.py", ["--status"], ROOT)[0]
    assert not check_script_command("assets/scripts/decision_ledger.py", ["--no-such"], ROOT)[0]


def test_a_script_without_argparse_named_without_options_only_has_to_exist(tmp_path):
    (tmp_path / "s.py").write_text("open('ran', 'w')\n", encoding="utf-8")
    assert check_script_command("s.py", [], tmp_path)[0]
    assert not (tmp_path / "ran").exists()


def test_a_script_beside_its_document_is_found(tmp_path):
    (tmp_path / "beside_the_page.py").write_text("", encoding="utf-8")
    assert _commands(tmp_path, "- `python beside_the_page.py`\n") == [(str(tmp_path / "beside_the_page.py"), [])]
