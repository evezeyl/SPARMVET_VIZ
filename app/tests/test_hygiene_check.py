"""The level 1 hygiene check (.claude/skills/hygiene/check.py): each kind of fault planted in a small
made-up tree is found, and a clean tree gives none."""
import datetime as dt
import importlib.util
import json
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
    ("file that should not be tracked", {".claude/logs/audits/audit_x.md": "Status: PROCESSED\n"}, ".claude/logs/audits/audit_x.md"),
    ("file that should not be tracked", {".claude/outdated/a.md": "old\n"}, ".claude/outdated/a.md"),
    ("file that should not be tracked", {"docs/copy/CLAUDE.md": "# Protocol\n"}, "docs/copy/CLAUDE.md"),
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


# A rule file and the design page it points to, and the faults that break the pointer in each direction.
KIND = "section pointer that finds nothing"
PAGE_NAME, RULE_NAME = ".claude/design/spaces/looks.md", ".claude/rules/rules_looks.md"
RULE = ("# Looks\n\n## 9. Surfaces\n\nDecide the type first.\n\nLooks: `.claude/design/spaces/looks.md`, sections 9a to 9c.\n\n"
        "## 13. Mode row\n\nLooks: `spaces/looks.md`, section 13.\n")
PAGE = (f"# The looks\n\nSection numbers of: `{RULE_NAME}`\n\n## 9. Looks: surfaces\n\n### 9a. One\n\n### 9b. Two\n\n### 9c. Three\n\n"
        "## 13. Looks: mode row\n")
PAIR = {PAGE_NAME: PAGE, RULE_NAME: RULE, "CLAUDE.md": "HOME.md rules_looks.md looks.md\n"}


def test_a_rule_and_its_page_that_find_each_other_give_no_finding(tmp_path):
    assert KIND not in findings(build(tmp_path, PAIR))


BREAKS = [
    (PAGE_NAME, "### 9b. Two\n\n", "", "has no section 9b"),  # a section inside a range is gone from the page
    (PAGE_NAME, "## 13. Looks: mode row\n", "## 14. Looks: mode row\n", "has no section 13"),  # renumbered in the page
    (RULE_NAME, "## 13. Mode row", "## 14. Mode row", "rules_looks.md has no section 13"),  # renumbered in the rule file
    (RULE_NAME, "Looks: `spaces/looks.md`, section 13.", "", "section 13 of .claude/rules/rules_looks.md does not point"),  # pointer lost
    (PAGE_NAME, f"`{RULE_NAME}`", "`.claude/rules/rules_gone.md`", "which is not there"),
]


@pytest.mark.parametrize("name, old, new, expected", BREAKS)
def test_a_broken_section_pointer_is_found(tmp_path, name, old, new, expected):
    assert PAIR[name].count(old) == 1
    found = findings(build(tmp_path, {**PAIR, name: PAIR[name].replace(old, new)}))
    assert any(expected in item for item in found.get(KIND, [])), found


NOT_FAULTS = [
    {"CLAUDE.md": "`app/gone.py` was removed.\n"},
    {".claude/logs/audit_2027-01-02.md": "a session log\n"},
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
             ".claude/worktrees/w/CLAUDE.md"]
    assert findings(build(tmp_path, {name: bad for name in never})) == {}


@pytest.mark.parametrize("name", ["tmp/a.md", "tmpAI/reports/a.md"])
def test_a_tracked_scratch_file_is_found(tmp_path, name):
    """These folders are never read, so only git says that a file of theirs is tracked."""
    root = build(tmp_path, {name: "scratch\n"})
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
    assert any(name in item for item in findings(root).get("file that should not be tracked", []))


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


# ---------------------------------------------------------------- what agents are told to use (item 480)

SCRIPT = "import argparse\nap = argparse.ArgumentParser()\nap.add_argument('--only')\n"
RUNNER = "case $1 in\n  friday|all) ;;\nesac\n"
TOOLS = {"assets/scripts/tool.py": SCRIPT, "scripts/run_audits.sh": RUNNER,
         ".claude/agents/scout.md": "# Scout\n", ".claude/skills/tidy/SKILL.md": "# Tidy\n"}
NAMES = "CLAUDE.md HOME.md tasks.md tool.py run_audits.sh scout.md\n"

GOOD_USE = ("`assets/scripts/tool.py --only x --help`, `scripts/run_audits.sh friday`, the `scout` agent, the `tidy` skill, "
            "the `PreToolUse` hook, Agent(scout), a `opus` agent.\n```bash\n./.venv/bin/python -m pytest \\\n"
            "  assets/scripts/tool.py --ignore=x\n./.venv/bin/python assets/scripts/tool.py --only a -- other --flag\n```\n")


def test_named_things_that_exist_give_nothing(tmp_path):
    assert findings(build(tmp_path, {**TOOLS, ".claude/rules/rules_x.md": GOOD_USE, "CLAUDE.md": NAMES})) == {}


USES = [
    ("command or flag that does not exist", "`assets/scripts/tool.py --gone`\n", "no flag --gone"),
    ("command or flag that does not exist", "```\npython assets/scripts/nothing.py\n```\n", "assets/scripts/nothing.py: no such script"),
    ("command or flag that does not exist", "`scripts/run_audits.sh monday`\n", "no run word monday"),
    ("removed thing still named", "Read tree.txt first.\n", "tree.txt"),
    ("unknown agent, skill or hook event", "Ask the `helper` agent.\n", "agent helper"),
    ("unknown agent, skill or hook event", "tools: Agent(scout, ghost)\n", "agent ghost"),
    ("unknown agent, skill or hook event", "Run the `shine` skill.\n", "skill shine"),
    ("unknown agent, skill or hook event", "The `PreToolRun` hook.\n", "hook event PreToolRun"),
]


@pytest.mark.parametrize("kind, text, expected", USES)
def test_a_named_thing_that_does_not_exist_is_found(tmp_path, kind, text, expected):
    found = findings(build(tmp_path, {**TOOLS, ".claude/rules/rules_y.md": text, "CLAUDE.md": NAMES + "rules_y.md\n"}))
    assert any(expected in item for item in found.get(kind, [])), found


def test_the_same_short_instruction_in_two_agent_places(tmp_path):
    line = "- Run the tests of the changed files before you report, and say the result in one line of the block.\n"
    assert 80 <= len(line) < hygiene.MIN_PARAGRAPH
    two = findings(build(tmp_path, {".claude/agents/a.md": line, ".claude/rules/rules_x.md": line, "CLAUDE.md": "HOME.md tasks.md\n"}))
    assert any(".claude/agents/a.md:1" in item for item in two["same instruction in two places"])


# ---------------------------------------------------------------- kept pages (item 482)


def test_the_kept_pages_are_these_and_only_a_missing_path_is_said_of_them(tmp_path):
    assert hygiene.KEPT == (".claude/design/feature_extension/", ".claude/design/maps_advanced_geo.md",
                            ".claude/design/spaces/FUTURE_SPACES.md")
    assert not any(Path(k).stem in stems for k in hygiene.KEPT for stems in hygiene.KNOWN_DESIGN.values())
    bad = f"Read tree.txt. Choose a {RETIRED}. See `app/gone.py`.\n\n{LONG}\n"
    pages = {".claude/design/feature_extension/idea_2027-01-02.md": bad, ".claude/design/maps_advanced_geo.md": bad,
             ".claude/design/spaces/FUTURE_SPACES.md": bad}
    found = findings(build(tmp_path, pages))
    kept = {kind: [i for i in items if any(k in i for k in hygiene.KEPT)] for kind, items in found.items()}
    assert [kind for kind, items in kept.items() if items] == ["broken reference"], found


def test_design_places_nothing_names_are_candidates_not_findings(tmp_path):
    root = build(tmp_path, {".claude/design/studies/lost/a.md": "x\n", ".claude/design/studies/used/a.md": "x\n",
                            ".claude/tasks/tasks.md": CLEAN[".claude/tasks/tasks.md"] + "Source: studies/used/\n"})
    found, info = hygiene.run(root, TODAY)
    listed = info["design and study places nothing current names (read at level 2; not a list to remove)"]
    assert listed == [".claude/design/studies/lost/"]
    assert not any("studies/lost" in item for items in found.values() for item in items)


# ---------------------------------------------------------------- settings, start pages, MCP configuration, memory

SECRET = "hunter2-planted-secret"
SETTINGS = {
    "env": {"TOKEN": SECRET},
    "permissions": {"allow": [f"Bash(TOKEN={SECRET} python scripts/gone.py)", "Bash(ls *)", "Read(libs/**/*.py)"],
                    "additionalDirectories": [f"/{SECRET}/nowhere"]},
    "hooks": {"PreToolUse": [{"hooks": [{"command": f"X={SECRET} python \"$CLAUDE_PROJECT_DIR\"/.claude/hooks/gone.py"}]}],
              SECRET: []},
}


def test_settings_give_paths_and_names_and_never_a_value(tmp_path, capsys):
    root = build(tmp_path / "repo", {".claude/settings.json": json.dumps(SETTINGS)})
    rows = findings(root)["settings: path or name that does not exist"]
    assert [r.split("  ", 1)[1] for r in rows] == [
        "hooks: unknown hook event (key number 2)",
        "permissions.allow[0]: scripts/gone.py does not exist",
        "hooks.PreToolUse: .claude/hooks/gone.py does not exist",
        "permissions.additionalDirectories[0]: no such folder"]
    hygiene.main([str(root), "--all"])
    assert SECRET not in capsys.readouterr().out


@pytest.mark.parametrize("content", [
    [SECRET],
    {"permissions": SECRET},
    {"permissions": {"allow": 5, "additionalDirectories": True}},
    {"hooks": [SECRET]},
    {"hooks": {"PreToolUse": [SECRET]}},
    {"hooks": {"PreToolUse": [{"hooks": [SECRET]}]}},
])
def test_a_settings_file_of_a_wrong_shape_is_said_without_a_value(tmp_path, capsys, content):
    root = build(tmp_path, {".claude/settings.json": json.dumps(content)})
    rows = findings(root)["settings: path or name that does not exist"]
    assert any("unexpected shape" in row for row in rows)
    hygiene.main([str(root), "--all"])
    assert SECRET not in capsys.readouterr().out


@pytest.mark.parametrize("content", [[SECRET], {"mcpServers": [SECRET]}, {"mcpServers": {"a": SECRET}}])
def test_an_mcp_file_of_a_wrong_shape_is_said_without_a_value(tmp_path, content):
    (tmp_path / ".mcp.json").write_text(json.dumps(content))
    rows = hygiene.local_places(tmp_path, tmp_path / "none.json")
    assert any("unexpected shape" in row for row in rows)
    assert SECRET not in "\n".join(rows)


def test_a_broken_settings_file_is_said_without_its_text(tmp_path, capsys):
    root = build(tmp_path, {".claude/settings.json": "{" + SECRET})
    assert "cannot be read" in findings(root)["settings: path or name that does not exist"][0]
    hygiene.main([str(root), "--all"])
    assert SECRET not in capsys.readouterr().out


def test_untracked_places_are_read_only_with_their_switch(tmp_path):
    root = build(tmp_path / "repo", {
        ".claude/settings.local.json": json.dumps({"permissions": {"allow": ["Bash(python app/gone.py)"]},
                                                   "enabledMcpjsonServers": ["tracker"], "env": {"K": SECRET}}),
        "tmpAI/start/START.md": f"{SECRET} read `app/old_page.md`\n"})
    config = tmp_path / "user.json"
    config.write_text(json.dumps({"mcpServers": {"tracker": {"command": "/nowhere/x", "env": {"K": SECRET}}}}), encoding="utf-8")
    assert findings(root) == {}
    found, _info = hygiene.run(root, TODAY, local=True, user_config=config)
    rows = found["untracked: settings, start pages, MCP configuration"]
    assert rows == [".claude/settings.local.json  permissions.allow[0]: app/gone.py does not exist",
                    "tmpAI/start/START.md:1  app/old_page.md does not exist",
                    "user MCP configuration  MCP server tracker: its command does not exist",
                    ".claude/settings.local.json  enables the MCP server tracker, which is not set up"]
    assert SECRET not in "".join(rows)


def test_memory_is_read_only_with_its_switch_and_no_text_is_copied(tmp_path):
    root = build(tmp_path / "repo")
    memory = tmp_path / "memory"
    memory.mkdir()
    (memory / "note.md").write_text(f"{SECRET}: see tree.txt and `libs/gone.py`\n", encoding="utf-8")
    assert findings(root) == {}
    found, _info = hygiene.run(root, TODAY, memory=memory)
    assert [r.split(" (")[0] for r in found["memory folder"]] == ["memory/note.md:1  tree.txt", "memory/note.md:1  libs/gone.py does not exist"]
    assert SECRET not in "".join(found["memory folder"])
    assert (memory / "note.md").read_text(encoding="utf-8").startswith(SECRET)

