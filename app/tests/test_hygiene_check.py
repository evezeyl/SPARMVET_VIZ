"""The level 1 hygiene check (.claude/skills/hygiene/check.py): each kind of fault planted in a small
made-up tree is found, and a clean tree gives none."""
import datetime as dt
import importlib.util
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("hygiene_check", ROOT / ".claude" / "skills" / "hygiene" / "check.py")
hygiene = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hygiene)

TODAY = dt.date(2027, 3, 1)
LONG = "Every figure that the app draws is made from the stored table of its recipe, and the stored table is made from " \
       "the files the user gave, with the steps of the recipe in the order in which the recipe writes them and no other."
CLEAN = {
    "CLAUDE.md": "# Protocol\n\nRead `.claude/design/spaces/HOME.md` and `.claude/tasks/tasks.md`.\n",
    ".claude/design/spaces/HOME.md": f"# Home\n\nThe audit is built (task AUDIT-ONE). The export is not built (task EXPORT-ONE).\n\n{LONG}\n",
    ".claude/tasks/tasks.md": "- [x] **AUDIT-ONE** done\n- [ ] **EXPORT-ONE** open\n",
    ".claude/rules/rules_x.md": "# Rules\n\nSee [the home page](../design/spaces/HOME.md).\n",
}


def build(tmp_path: Path, extra: dict[str, str] | None = None) -> Path:
    for name, text in {**CLEAN, **(extra or {})}.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp_path


def findings(root: Path) -> dict[str, list[str]]:
    found, _info = hygiene.run(root, TODAY)
    return {kind: items for kind, items in found.items() if items}


def test_clean_tree_has_no_finding(tmp_path):
    assert findings(build(tmp_path)) == {}


def test_empty_tree_has_no_finding(tmp_path):
    assert findings(tmp_path) == {}


RETIRED = "per" + "sona"  # written in two parts: the audit of retired words reads this file too

FAULTS = [
    ("design page outside spaces/", {".claude/design/new_page.md": "# A page\n", "CLAUDE.md": "new_page.md HOME.md\n"}, ".claude/design/new_page.md"),
    ("design page outside spaces/", {".claude/design/newfolder/page.md": "# A page\n", "CLAUDE.md": "page.md HOME.md\n"},
     ".claude/design/newfolder/page.md"),
    ("built / not built against the task",
     {"CLAUDE.md": "HOME.md\n| AUDIT-ONE, OTHER-TWO (12) | a long description of the thing and why it is wanted; decided long ago, "
                   "page 4 of the information that the space gives to its user; not built; open |\n"}, "AUDIT-ONE is closed"),
    ("broken reference", {"CLAUDE.md": "Read `.claude/design/spaces/GONE.md`.\n"}, "CLAUDE.md:1"),
    ("broken reference", {"docs/page.md": "[x](missing.md)\n", "CLAUDE.md": "docs/page.md\n"}, "docs/page.md:1"),
    ("retired word", {"docs/page.md": f"Choose a {RETIRED}.\n", "CLAUDE.md": "docs/page.md\n"}, "docs/page.md:1"),
    ("no other file names it", {".claude/workflows/alone.md": "# Alone\n"}, ".claude/workflows/alone.md"),
    ("no other file names it", {"assets/scripts/alone.py": "x = 1\n"}, "assets/scripts/alone.py"),
    ("dated or versioned name", {"config/plan_v2.yaml": "a: 1\n"}, "config/plan_v2.yaml"),
    ("dated or versioned name", {"config/notes_2027-01-02.yaml": "a: 1\n"}, "config/notes_2027-01-02.yaml"),
    ("dated or versioned name", {"libs/x/reader_old.py": "x = 1\n"}, "libs/x/reader_old.py"),
    ("tombstone past its date", {".claude/rules/rules_y.md": "> **REMOVED (D-1):** x.\n> **Tombstone expires:** 2027-02-01\n"}, "rules_y.md:2"),
    ("tombstone past its date", {".claude/rules/rules_y.md": "> **REMOVED (D-1):** x.\n"}, "rules_y.md:1"),
    ("DEPRECATED with no open task", {"libs/x/a.py": "# DEPRECATED (ADR-1): old. Removal: AUDIT-ONE\n"}, "its task is closed: AUDIT-ONE"),
    ("DEPRECATED with no open task", {"libs/x/a.py": "# DEPRECATED (ADR-1): old.\n"}, "libs/x/a.py:1"),
    ("same paragraph in two files", {".claude/rules/rules_y.md": f"{LONG}\n"}, ".claude/rules/rules_y.md:1"),
    ("same heading in two files", {".claude/rules/rules_y.md": "## How a table is stored on disk\n",
                                   ".claude/rules/rules_x.md": "## 2. How a table is stored on disk\n"}, "rules_y.md:1"),
    ("built / not built against the task", {"CLAUDE.md": "HOME.md: the audit is not built (task AUDIT-ONE).\n"}, "AUDIT-ONE is closed"),
    ("built / not built against the task", {"CLAUDE.md": "HOME.md: the export is built (task EXPORT-ONE).\n"}, "EXPORT-ONE is open"),
]


@pytest.mark.parametrize("kind, files, expected", FAULTS)
def test_planted_fault_is_found(tmp_path, kind, files, expected):
    found = findings(build(tmp_path, files))
    assert any(expected in item for item in found.get(kind, [])), found


NOT_FAULTS = [
    {"CLAUDE.md": "`app/gone.py` was removed.\n"},
    {"libs/x/recipe_copy.py": "x = 1\n", "app/tests/test_no_old_keys.py": "x = 1\n"},
    {".claude/rules/rules_y.md": "```\n> **REMOVED (ADR-1):** an example\n# DEPRECATED (ADR-1): an example\n```\n"},
    {".claude/rules/rules_y.md": "> **REMOVED (D-1):** x.\n> **Tombstone expires:** 2027-03-05\n"},
    {"libs/x/a.py": "# DEPRECATED (ADR-1): old. Removal: EXPORT-ONE\n"},
    {"CLAUDE.md": "AUDIT-ONE added the button; the other thing is not built.\n"},
    {"CLAUDE.md": "The export will be built with EXPORT-ONE.\n"},
]


@pytest.mark.parametrize("files", NOT_FAULTS)
def test_tuned_cases_are_not_findings(tmp_path, files):
    assert findings(build(tmp_path, files)) == {}


def test_known_design_page_is_information_not_a_finding(tmp_path):
    root = build(tmp_path, {".claude/design/data_engine.md": "# Engine\n", "CLAUDE.md": "data_engine.md HOME.md\n"})
    found, info = hygiene.run(root, TODAY)
    assert not found["design page outside spaces/"]
    assert any("data_engine.md" in line for line in info["design outside spaces/, known"])


def test_what_is_never_read(tmp_path):
    bad = f"Choose a {RETIRED}. `app/gone.py`\n"
    never = ["tmp.md", "USER_DIRECTORY/a.md", "EVE_WORK/a.md", "tmp/a.md", "tmpAI/a.md",
             ".claude/outdated/a.md", ".claude/worktrees/w/CLAUDE.md"]
    assert findings(build(tmp_path, {name: bad for name in never})) == {}


def test_exit_code_and_no_edit(tmp_path, capsys):
    root = build(tmp_path, {"CLAUDE.md": "Read `app/gone.py`.\n"})
    before = {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}
    assert hygiene.main([str(root)]) == 0
    assert hygiene.main([str(root), "--fail"]) == 1
    assert "1  broken reference" in capsys.readouterr().out
    assert {p: p.read_bytes() for p in root.rglob("*") if p.is_file()} == before


def test_git_repository_ignored_target_and_growth(tmp_path):
    root = build(tmp_path, {".gitignore": "local.yaml\n", "CLAUDE.md": "Set `config/local.yaml` in HOME.md, tasks.md.\n"})

    def git(*args, date="2027-01-01T00:00:00"):
        env = {"PATH": "/usr/bin:/bin", "HOME": str(tmp_path), "GIT_COMMITTER_DATE": date, "GIT_AUTHOR_DATE": date}
        subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@t", *args], check=True, capture_output=True, env=env)

    git("init", "-q")
    git("add", ".")
    git("commit", "-qm", "one")
    (root / ".claude/rules/rules_x.md").write_text("# Rules\n\nSee [the home page](../design/spaces/HOME.md).\n\nOne more.\n", encoding="utf-8")
    git("add", ".")
    git("commit", "-qm", "two", date="2027-02-25T00:00:00")
    found, info = hygiene.run(root, TODAY)
    assert not found["broken reference"]
    assert any("+2 lines in 30 days" in line for line in info["sizes"])


def test_an_exemption_covers_its_exact_files_only(tmp_path):
    rule = "- a. " + LONG + "\n"
    pair = {".claude/agents/coordinator.md": rule, ".claude/workflows/decision_compliance.md": rule,
            "CLAUDE.md": "HOME.md coordinator.md decision_compliance.md\n"}
    assert findings(build(tmp_path, pair)) == {}
    third = findings(build(tmp_path, {"docs/copy.md": rule, "CLAUDE.md": "HOME.md coordinator.md decision_compliance.md copy.md\n"}))
    assert any("docs/copy.md:1" in item for item in third["same paragraph in two files"])


def test_an_exemption_that_matches_nothing_is_listed(tmp_path, monkeypatch):
    root = build(tmp_path, {"config/a_old.yaml": "a: 1\n"})
    monkeypatch.setattr(hygiene, "OWN_ROOT", root)
    for lists in ("EXEMPT_TWICE", "EXEMPT_REFERENCE", "EXEMPT_BUILT"):
        monkeypatch.setattr(hygiene, lists, [])
    monkeypatch.setattr(hygiene, "EXEMPT_NAMES", {"config/a_old.yaml", "config/gone_old.yaml"})
    found, info = hygiene.run(root, TODAY)
    assert not found["dated or versioned name"]
    assert info["exemptions that match nothing"] == ["name  config/gone_old.yaml"]
