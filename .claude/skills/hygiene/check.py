#!/usr/bin/env python3
"""Level 1 hygiene check of this repository: the same thing in two places, old text beside new.

It reads text only and never edits. Standard library only (git is asked which files are tracked
and ignored). Exit code 0; with --fail, 1 when there is a finding.

Broken references come from assets/scripts/check_doc_links.py and retired words from
assets/scripts/audit_old_words.py (both are called, not copied).

Never read: tmp.md, USER_DIRECTORY/, EVE_WORK, .claude/worktrees/, tmp/, tmpAI/.
Read only with a switch (not tracked by git, on the machine of the user): --local reads
.claude/settings.local.json, the start pages in tmpAI/start/ and the MCP configuration; --memory
reads the memory folder of this project. From a settings or memory file only paths and names are
printed, never a value or a line of text.

Every check reads words, not meaning: a finding is a place to look at, not a verdict, and a clean
result does not prove there is no contradiction (level 2, `/hygiene full`, reads for that).
Tune the lists at the top of this file when a finding is a false positive.

Usage:
  ./.venv/bin/python .claude/skills/hygiene/check.py [root] [--all] [--fail] [--local] [--memory] [--today YYYY-MM-DD]
"""

import argparse
import contextlib
import datetime as dt
import importlib.util
import json
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

# ---------------------------------------------------------------- lists to tune

# Kept on purpose (FOR_EVE item 482): possible future features. No check here proposes to retire, move, merge or
# shorten them; the only finding inside them is a path that does not exist. Moving one needs the user's yes.
KEPT = (".claude/design/feature_extension/", ".claude/design/maps_advanced_geo.md", ".claude/design/spaces/FUTURE_SPACES.md")

# Things that were removed, and where to look now. Not the list of assets/scripts/audit_old_words.py: that one
# holds retired configuration WORDS with its own allowed phrases and exit code; these are file names.
REMOVED_NAMES = {
    "tree.txt": "removed: search with Grep, Glob or git ls-files",
    "audit_triage_protocol.md": "now .claude/workflows/audits.md",
    "audit_routine_registry.md": "now .claude/workflows/audits.md",
    "schedule_commands.md": "now .claude/workflows/audits.md",
    "ingestion_testing.md": "now rules_verification_testing.md section 3",
    "transformer_testing.md": "now rules_verification_testing.md section 3",
    "viz_factory_testing.md": "now rules_verification_testing.md section 3",
    "verification_protocol.md": "now rules_verification_testing.md section 3",
    "ui_data_analysis_recipe_integration_testing.md": "now rules_ui_dashboard.md section 6",
    "debug_runner.py": "removed: see libs/viz_factory/tests/README.md",
    "audit_phase_order.py": "removed",
    "audit_changelog_sync.py": "removed",
    "audit_parity_coverage.py": "removed: the registry tests of libs/ cover it",
    "audit_library_tests.py": "removed: pytest runs the test files of the libraries",
    "STATE_NOW.md": "now tmpAI/coordinator/progress_<date>.md",
    ".claude/INDEX.md": "removed: search with Grep or Glob",
}

BUILTIN_AGENTS = {"general-purpose", "explore", "plan", "fork", "claude"}
MODEL_NAMES = {"opus", "sonnet", "haiku", "fable"}
EXTERNAL_SKILLS = {"rapid-learning", "dataviz"}  # installed outside this repository
HOOK_EVENTS = {"PreToolUse", "PostToolUse", "PostToolUseFailure", "PermissionRequest", "PermissionDenied", "Notification",
               "UserPromptSubmit", "Stop", "StopFailure", "SubagentStart", "SubagentStop", "SessionStart", "SessionEnd",
               "PreCompact", "PostCompact", "Setup", "TeammateIdle", "TaskCompleted", "ConfigChange", "WorktreeCreate",
               "WorktreeRemove", "InstructionsLoaded", "Elicitation", "ElicitationResult"}
# Where instructions to agents stand.
AGENT_PLACES = re.compile(r"^(CLAUDE\.md|AGENT_GUIDE\.md|\.claude/(rules|workflows|agents|skills)/.*\.md)$")
MIN_INSTRUCTION = 80  # characters: the same instruction in two agent places

# Never read, whether tracked or not.
NEVER_READ = re.compile(r"(^|/)tmp\.md$|(^|/)(USER_DIRECTORY|EVE_WORK|tmp|tmpAI)/|^\.claude/worktrees/")

# Records of what was: not current text, so not checked (step 3 of the design plan decides their fate).
RECORDS = re.compile(
    r"^\.claude/(logs|conversations|baselines|prompts|tasks)/|(^|/)(outdated|archive|archives)/|"
    r"^\.claude/design/(studies|consolidation|exploration|decisions_[\d-]+|home_evidence|blueprint_revision|lab_revision)/|"
    r"^\.claude/knowledge/(decision_ledger|architecture_decisions|changelog)\.md$|^docs/(_freeze|_site|presentations)/|^FOR_EVE/")

# The live documents (references, "written twice", "not built").
LIVE_DOCS = re.compile(r"^(CLAUDE\.md|README\.md|AGENT_GUIDE\.md|CONTRIBUTING\.md)$|^(docs|\.claude)/.*\.(md|qmd)$|^(libs|app|assets|config)/.*README\.md$")

# Design pages outside spaces/ that the plan "one source of truth for the design" already covers.
KNOWN_DESIGN = {
    "moves to spaces/shared/": ["recipe_format_spec", "data_engine", "data_matching", "session_register", "session_workspace",
                                "export_specification", "design_t3_export_threading", "reproducible_export_design",
                                "plot_config_cascade", "plot_authoring_model", "app_features_scoping_guide", "current_limits",
                                "developer_workflow", "engine_boundary_map", "uml_model_plan", "ui_reachability_map", "screen_looks"],
    "merges into the HOME pages": ["home_audit_what_is_true_now", "home_audit_steps", "home_preview_filters", "home_guardrails",
                                   "home_guardrail_gaps"],
    "leaves git": ["home_redesign_intent_and_consequences", "home_stage2_mechanism_spec", "home_audit_reading_guide",
                   "ui_panel_map_current", "functionality_dependency_map", "app_features_capability_matrix", "adr076_mvp"],
    "not judged yet": ["adr076_mvp2_backend_options", "adr_100_recipe_format_1_draft",
                       "home_observations_and_future", "recipe_format_work_order", "recipe_review_st22_2026-11-11",
                       "viz_rename_impact_2026-11-15"],
}

# The folders under .claude/design/ that the plan counts as records (its step 3). A page in any other folder is reported.
KNOWN_DESIGN_FOLDERS = {"blueprint_revision", "consolidation", "decisions_2026-11-14", "exploration", "feature_extension",
                        "home_evidence", "lab_revision", "outdated", "studies"}

# Findings that were read and are not faults. Each names one exact place; a copy in another file is reported again.
# An entry that no longer matches anything is listed as information, to be removed.
_DESIGN = ".claude/design/"
_MOVED = [_DESIGN + n for n in ("app_features_scoping_guide.md", "data_engine.md", "data_matching.md", "export_specification.md",
                                "plot_config_cascade.md", "session_register.md", "spaces/GALLERY.md", "spaces/HOME.md")]
_MOVED_ALL = _MOVED + [_DESIGN + "recipe_format_spec.md", _DESIGN + "spaces/BLUEPRINT.md"]
_COORDINATOR = (".claude/agents/coordinator.md", ".claude/workflows/decision_compliance.md")  # kept equal on purpose (a test requires it)
EXEMPT_TWICE = [(frozenset(files), start) for files, start in [
    *((_COORDINATOR, f"- {letter}. ") for letter in "abcdefgh"),
    # an agent file is read alone, so the three viewpoints each carry the same line
    ([f".claude/agents/panel-{who}.md" for who in ("architect", "developer", "scientist")], "- what the user must be told to choose well"),
    # the same introduction over different content, in the pages the old rules files were moved to
    (_MOVED, "from uiimplementationcontract.md (moved"),
    ([_DESIGN + n for n in ("app_features_scoping_guide.md", "recipe_format_spec.md", "spaces/BLUEPRINT.md", "spaces/HOME.md")],
     "from rulesuidashboard.md (moved"),
    ([_DESIGN + "data_engine.md", _DESIGN + "recipe_format_spec.md"], "from rulesdataanalysisrecipestructure.md (moved"),
    (_MOVED_ALL, "code names and carried statements from the rules files"),
    # different content under one heading
    ([_DESIGN + "feature_extension/bioinformatics_viz.md", _DESIGN + "feature_extension/r_backend.md"], "what a spike would test"),
    ([_DESIGN + "home_audit_steps.md", _DESIGN + "home_preview_filters.md"], "the rule, in one sentence"),
    ([_DESIGN + "home_audit_steps.md", _DESIGN + "home_preview_filters.md"], "edge cases (each needs a test)"),
    ([".claude/rules/rules_app_features_flags.md", "docs/workflows/ui_app_features.qmd"], "group a — viewing"),
    ([".claude/rules/rules_app_features_flags.md", "docs/workflows/ui_app_features.qmd"], "group d — developer features"),
    (["libs/transformer/tests/README.md", "libs/viz_factory/tests/README.md"], "pytest — fast component contract check"),
    (["libs/viz_factory/README.md", "libs/viz_factory/tests/README.md"], "the example of each component is its test"),
]]
EXEMPT_REFERENCE = {  # a table of removed files, under its tombstone
    (_DESIGN + "spaces/BLUEPRINT.md", "app/handlers/blueprint_handlers.py"),
    (_DESIGN + "spaces/BLUEPRINT.md", "app/modules/blueprint_plot_view.py"),
}
EXEMPT_NAMES = {"libs/utils/tests/test_formula_refusals_2026_11_18.py"}  # the day is part of the name of one test file, not a copy
EXEMPT_BUILT = {  # (page, task): read, the words are true
    (_DESIGN + "current_limits.md", "BP-S19"),
    (_DESIGN + "export_specification.md", "EXPORT-2"),
    (_DESIGN + "spaces/HOME.md", "LINEAGE-NAMING-SPACING-1"),
    (_DESIGN + "spaces/TEST_LAB.md", "TB-D"),
}

# A line with one of these words names a file that is expected to be missing (history or a plan).
# Its cost: a stale pointer on such a line is not seen.
MISSING_ON_PURPOSE = re.compile(r"\b(removed|deleted|retired|is gone|are gone|no longer|absent|planned|not yet|not built)\b", re.I)

# Where a tombstone or a DEPRECATED mark is looked for.
MARK_SCOPE = re.compile(r"^(\.claude/(rules|knowledge|design|workflows)|docs|libs|app|config|assets|scripts)/")
DEPRECATED_MARK = re.compile(r"^\s*(?:[#>]\s*)?\**DEPRECATED\**\s*\(")
MARK_BLOCK = 8  # lines in which the task or the expiry date of a mark must stand

# Files that are read by their name or place, so nobody has to name them.
NOT_ORPHANS = re.compile(r"(^|/)(README|INDEX|SKILL|CLAUDE|MEMORY|__init__|conftest|index)\.\w+$|^\.claude/(agents|rules|hooks)/")
ORPHAN_SCOPE = re.compile(r"^(\.claude/(design|workflows|knowledge)|docs)/.*\.(md|qmd)$|^(assets/scripts|scripts)/.*\.(py|sh)$")

# A suffix at the end of the name (export_old.py, not test_no_old_keys.py), or a date anywhere.
VERSIONED_NAME = re.compile(r"_(v\d+|old|new|copy)$|(?<!\d)\d{4}[-_]\d{2}[-_]\d{2}(?!\d)", re.I)
# "copy" is a word of the app (recipe copy, audit copy): these names are not leftovers.
DOMAIN_NAMES = {"audit_copy", "recipe_copy", "export_copy", "session_flat_copy"}
# Data files and convention-dated folders.
DATED_OK = re.compile(r"^testing/data/|(^|/)(studies|outdated|archive|archives|decisions_[\d-]+|home_evidence)/")

# Paragraphs that are meant to be repeated (banners), and headings every study page has.
BANNERS = re.compile(r"^(historical, see |paused \()")
GENERIC_HEADINGS = {"proposed ledger marks (not made here)", "what nothing decides", "what i could not verify",
                    "purpose and rules that hold everywhere", "reasons behind the choices made"}

MIN_PARAGRAPH = 200  # characters, after normalising
MIN_HEADING_WORDS = 5
NEAR = 100  # characters between "built" or "not built" and the task id it speaks of
RULE_FILES = re.compile(r"^(CLAUDE\.md|\.claude/(rules|workflows|agents)/.*\.md)$")
GROWTH_DAYS = 30
TEXT_SUFFIXES = {".md", ".qmd", ".py", ".yaml", ".yml", ".toml", ".json", ".sh", ".txt", ".css", ".js", ".ini", ".cfg"}
MAX_BYTES = 3_000_000
SHOWN = 25

# ---------------------------------------------------------------- reading


def git(root: Path, *args: str) -> str:
    run = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return run.stdout if run.returncode == 0 else ""


def list_files(root: Path) -> list[str]:
    """The tracked files (all files when the folder is not a git repository), without what is never read."""
    names = [n for n in git(root, "ls-files", "-z").split("\0") if n]
    if not names:
        names = [p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file() and ".git" not in p.parts]
    return sorted(n for n in names if not NEVER_READ.search(n) and (root / n).is_file())


class Repo:
    def __init__(self, root: Path):
        self.root = root
        self.files = list_files(root)
        self._cache: dict[str, str] = {}

    def text(self, name: str) -> str:
        if name not in self._cache:
            path = self.root / name
            small = path.suffix in TEXT_SUFFIXES and path.stat().st_size <= MAX_BYTES
            self._cache[name] = path.read_text(encoding="utf-8", errors="ignore") if small else ""
        return self._cache[name]

    def lines(self, name: str) -> list[str]:
        return self.text(name).split("\n")

    def live_docs(self) -> list[str]:
        return [f for f in self.files if LIVE_DOCS.search(f) and not RECORDS.search(f)]


def load_script(root: Path, name: str):
    """A script of assets/scripts/ as a module, or None when the tree does not have it."""
    path = root / "assets" / "scripts" / f"{name}.py"
    if not path.is_file():
        return None
    spec = importlib.util.spec_from_file_location(f"hygiene_{name}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# The scripts that are called belong to the checkout that holds this file.
OWN_ROOT = Path(__file__).resolve().parents[3]
SCRIPTS_ROOT = OWN_ROOT  # apart, so that a test can point OWN_ROOT (where the exemptions apply) at a made-up tree

# ---------------------------------------------------------------- checks


def design_pages(repo: Repo) -> tuple[list[str], list[str]]:
    known_of = {stem: what for what, stems in KNOWN_DESIGN.items() for stem in stems}
    new, known, folders = [], [], defaultdict(int)
    for f in repo.files:
        if not f.startswith(".claude/design/") or f.startswith(".claude/design/spaces/") or not f.endswith((".md", ".qmd")):
            continue
        if f.startswith(KEPT):
            continue
        parts = f.split("/")
        if len(parts) > 3:
            if parts[2] in KNOWN_DESIGN_FOLDERS:
                folders["/".join(parts[:3])] += 1
            else:
                new.append(f)
        elif Path(f).stem in known_of:
            known.append(f"{f}  ({known_of[Path(f).stem]})")
        else:
            new.append(f)
    known += [f"{folder}/  ({count} pages, folder outside the plan's page list)" for folder, count in sorted(folders.items())]
    return new, known


def broken_references(repo: Repo, used: set) -> list[str]:
    links = load_script(SCRIPTS_ROOT, "check_doc_links")
    found = links.find_problems(repo.root, repo.live_docs())
    targets = sorted({t for _f, _n, _k, t in found})
    ignored = set()
    if targets:  # a git-ignored path (a local or generated file) is missing in a clean checkout on purpose
        run = subprocess.run(["git", "-C", str(repo.root), "check-ignore", "--stdin"], input="\n".join(targets), capture_output=True, text=True)
        ignored = set(run.stdout.split("\n")) - {""}
    used.update(("reference", f, t) for f, _n, _k, t in found if (f, t) in EXEMPT_REFERENCE)
    return [f"{f}:{n}  {t}" for f, n, _kind, t in found
            if t not in ignored and (f, t) not in EXEMPT_REFERENCE and not MISSING_ON_PURPOSE.search(repo.lines(f)[n - 1])]


def old_words(repo: Repo) -> list[str]:
    audit = load_script(SCRIPTS_ROOT, "audit_old_words")
    if audit is None:
        return []
    words = {w: re.compile(rx, re.I) for w, rx in audit.WORDS.items()}
    with contextlib.chdir(repo.root):
        _counts, hits, _skipped = audit.scan(repo.files, words, False)
    return [f"{path}:{line}  {word}" if line else f"{path}  {word} (in the path)" for word, _where, path, line, _text in hits]


def orphans(repo: Repo) -> list[str]:
    named: dict[str, set[str]] = defaultdict(set)
    for f in repo.files:
        if RECORDS.search(f) and not f.startswith(".claude/tasks/tasks.md"):
            continue
        for token in set(re.findall(r"[\w.\-]+", repo.text(f))):
            token = token.strip(".-")
            named[token].add(f)
    out = []
    for f in repo.files:
        if not ORPHAN_SCOPE.search(f) or NOT_ORPHANS.search(f) or RECORDS.search(f) or "/tests/" in f:
            continue
        path = Path(f)
        keys = [path.name]
        if path.suffix == ".py":  # imported or run as a module: named without the suffix
            keys.append(path.stem)
        if path.suffix == ".qmd":  # Quarto pages are also linked by their rendered name
            keys.append(f"{path.stem}.html")
        others = set().union(*(named.get(k, set()) for k in keys)) - {f}
        if not others and not any(token.endswith(f".{path.stem}") for token in named if path.suffix == ".py"):
            out.append(f)
    return out


def versioned_names(repo: Repo, used: set) -> list[str]:
    found = [f for f in repo.files
             if not RECORDS.search(f) and not DATED_OK.search(f) and VERSIONED_NAME.search(Path(f).name.split(".")[0])
             and Path(f).name.split(".")[0].removeprefix("test_") not in DOMAIN_NAMES]
    used.update(("name", f) for f in found if f in EXEMPT_NAMES)
    return [f for f in found if f not in EXEMPT_NAMES]


def task_states(repo: Repo) -> tuple[set[str], set[str]]:
    """(open task ids, closed task ids) from .claude/tasks/; an id with an open entry is open."""
    open_ids, closed_ids = set(), set()
    entry = re.compile(r"^\s*- \[(.)\]\s+\**([A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+)")
    for f in repo.files:
        if f.startswith(".claude/tasks/") and f.endswith(".md") and "/outdated/" not in f:
            for line in repo.lines(f):
                m = entry.match(line)
                if m:
                    (closed_ids if m.group(1).lower() == "x" else open_ids).add(m.group(2))
    return open_ids, closed_ids - open_ids


TASK_ID = re.compile(r"(?<![\w-])[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+(?![\w-])")


def ids_in(text: str) -> set[str]:
    """The words that have the form of a task id (decision numbers are not tasks)."""
    return {i for i in TASK_ID.findall(text) if not re.match(r"D-\d+$", i)}


def marks(repo: Repo, today: dt.date) -> tuple[list[str], list[str]]:
    """(tombstones past their date or without one, DEPRECATED marks without an open task)."""
    open_ids, closed_ids = task_states(repo)
    tombstones, deprecated = [], []
    for f in repo.files:
        if not MARK_SCOPE.search(f) or RECORDS.search(f) or "/tests/" in f:
            continue
        lines, fenced = repo.lines(f), False
        for n, line in enumerate(lines):
            if line.lstrip().startswith("```"):
                fenced = not fenced
            if fenced and f.endswith((".md", ".qmd")):
                continue  # an example of a mark, not a mark
            block = "\n".join(lines[n:n + MARK_BLOCK])
            expiry = re.search(r"Tombstone expires:?\**\s*(\d{4}-\d{2}-\d{2})", line)
            if expiry and dt.date.fromisoformat(expiry.group(1)) < today:
                tombstones.append(f"{f}:{n + 1}  expired {expiry.group(1)}")
            if re.match(r"^\s*(>\s*)?\**REMOVED\**\s*\(", line) and "Tombstone expires" not in block:
                tombstones.append(f"{f}:{n + 1}  REMOVED notice with no expiry date")
            if DEPRECATED_MARK.match(line) and not ids_in(block) & open_ids:
                closed = sorted(ids_in(line) & closed_ids)
                deprecated.append(f"{f}:{n + 1}" + (f"  its task is closed: {', '.join(closed)}" if closed else ""))
    return tombstones, deprecated


def paragraphs(lines: list[str]):
    """(first line number, normalised text) of each paragraph or list item outside code blocks."""
    start, parts, fenced = 0, [], False
    for n, line in enumerate(lines + [""], 1):
        stripped = line.strip()
        if stripped.startswith("```"):
            fenced, stripped = not fenced, ""
        elif fenced:
            stripped = ""
        breaks = not stripped or stripped.startswith(("#", "- ", "* ", "|")) or re.match(r"\d+\. ", stripped)
        if breaks and parts:
            yield start, " ".join(re.sub(r"[*_`>]", "", " ".join(parts)).lower().split())
            parts = []
        if stripped and not stripped.startswith("#"):
            start = start if parts else n
            parts.append(stripped)


def written_twice(repo: Repo, used: set) -> tuple[list[str], list[str]]:
    """(headings, paragraphs) that stand word for word in two or more live documents."""
    headings, texts = defaultdict(dict), defaultdict(dict)
    for f in repo.live_docs():
        lines, fenced = repo.lines(f), False
        for n, line in enumerate(lines, 1):
            if line.lstrip().startswith("```"):
                fenced = not fenced
            m = re.match(r"^#{1,6}\s+(.*)", line)
            if m and not fenced:
                title = " ".join(re.sub(r"^[\d.§]+[a-z]?\)?\s+|[*_`]", "", m.group(1)).lower().split())
                if len(title.split()) >= MIN_HEADING_WORDS and title not in GENERIC_HEADINGS:
                    headings[title].setdefault(f, n)
        for n, text in paragraphs(lines):
            if len(text) >= MIN_PARAGRAPH and not BANNERS.match(text):
                texts[text].setdefault(f, n)

    return twice(headings, used), twice(texts, used)


CLAUSE_END = re.compile(r";|\. ")


def built_against_tasks(repo: Repo, used: set) -> list[str]:
    open_ids, closed_ids = task_states(repo)
    phrase = re.compile(r"\b(not (?:yet )?)?built\b(?! differs)", re.I)
    hedge = re.compile(r"\b(partly|part|will|to be|being|branch|when|before|after|then|as|until|should|must|once|if)\W*(?:\w+\W+){0,2}$", re.I)
    out = []
    for f in repo.live_docs():
        for n, line in enumerate(repo.lines(f), 1):
            found = set()
            for m in phrase.finditer(line):
                says_not = bool(m.group(1))
                if not says_not and hedge.search(line[:m.start()]):
                    continue
                # only the clause of the phrase: a ";" or the end of a sentence starts another subject
                before = CLAUSE_END.split(line[max(0, m.start() - NEAR):m.start()])[-1]
                near = before + m.group(0) + CLAUSE_END.split(line[m.end():m.end() + NEAR])[0]
                if line.startswith("|"):  # in a table row the first cell names what the row speaks of
                    near += " | " + line.split("|")[1]
                found.update((task, says_not) for task in ids_in(near) & (closed_ids if says_not else open_ids))
            for task, says_not in sorted(found):
                if (f, task) in EXEMPT_BUILT:
                    used.add(("built", f, task))
                    continue
                out.append(f"{f}:{n}  says {'not built' if says_not else 'built'}, task {task} is {'closed' if says_not else 'open'}")
    return out


def sizes(repo: Repo, today: dt.date) -> list[str]:
    out = ["biggest tracked files:"]
    for f in sorted(repo.files, key=lambda f: -(repo.root / f).stat().st_size)[:10]:
        out.append(f"  {(repo.root / f).stat().st_size // 1000:6d} KB  {f}")
    rules = [f for f in repo.files if RULE_FILES.search(f)]
    now = {f: repo.text(f).count("\n") for f in rules}
    since = (today - dt.timedelta(days=GROWTH_DAYS)).isoformat()
    base = git(repo.root, "rev-list", "-1", f"--before={since}", "HEAD").strip()
    out.append(f"rule files (CLAUDE.md, rules, workflows, agents): {len(rules)} files, {sum(now.values())} lines")
    if base:
        then = {f: git(repo.root, "show", f"{base}:{f}").count("\n") for f in rules}
        out[-1] += f", {sum(now.values()) - sum(then.values()):+d} lines in {GROWTH_DAYS} days (files removed since then not counted)"
        for f in sorted(rules, key=lambda f: then[f] - now[f])[:5]:
            out.append(f"  {now[f] - then[f]:+5d} lines  {f}  (now {now[f]})")
    return out


# ---------------------------------------------------------------- what agents are told to use

COMMAND = re.compile(r"(?<![\w/.$-])(?:\./)?((?:scripts|assets/scripts|app|libs|\.claude/skills)/[\w./-]+\.(?:py|sh))(?!\w)([^`|;&\n]*)")


def commands(repo: Repo) -> list[str]:
    """A script, flag or run word that a document names and the script does not have. The scripts are read, not run."""
    links = load_script(SCRIPTS_ROOT, "check_doc_links")
    out = []
    for f in sorted({*repo.live_docs(), *(f for f in repo.files if AGENT_PLACES.search(f))}):
        fenced, carried = False, ""
        for n, line in enumerate(repo.lines(f), 1):
            if line.lstrip().startswith("```"):
                fenced = not fenced
            started = carried  # the lines before this one of a command continued with a backslash
            carried = f"{started}{line.rstrip()[:-1]} " if line.rstrip().endswith("\\") else ""
            if MISSING_ON_PURPOSE.search(line):
                continue
            for m in COMMAND.finditer(line):
                before = started + line[:m.start()]
                script, rest = m.group(1), m.group(2).split(" -- ")[0].split(" #")[0].split(")")[0]
                if re.search(r"\b(shiny run|pytest)\b[^`|;&]*$", before):
                    continue  # the script is an argument of another program, whose flags these are
                if "..." in script or (links and links.PLACEHOLDER.search(script)):
                    continue
                if not (repo.root / script).is_file():
                    run = fenced or re.search(r"(python[\d.]*|bash)\"?\s+(\./)?$", before) or " --" in rest
                    if run and f"`{script}`" not in line:  # that form is a broken reference already
                        out.append(f"{f}:{n}  {script}: no such script")
                    continue
                source = (repo.root / script).read_text(encoding="utf-8", errors="ignore")
                for flag in re.findall(r"(?<![\w-])--[a-z][\w-]*", rest):
                    there = flag == "--help" or (flag in source if script.endswith(".sh") else
                                                 f'"{flag}"' in source or f"'{flag}'" in source
                                                 or (flag.startswith("--no-") and "BooleanOptionalAction" in source))
                    if not there:
                        out.append(f"{f}:{n}  {script}: no flag {flag}")
                word = re.match(r" +([a-z]+)(?![\w./=-])", rest)
                closes = line[m.end():m.end() + 1] == "`" or fenced
                if script.endswith("run_audits.sh") and word and closes and not re.search(rf"\b{word.group(1)}[|)]", source):
                    out.append(f"{f}:{n}  {script}: no run word {word.group(1)}")
    return out


def removed_names(f: str, lines: list[str]) -> list[str]:
    out = []
    for n, line in enumerate(lines, 1):
        if MISSING_ON_PURPOSE.search(line) or re.search(r"\breplace[sd]?\b", line, re.I):
            continue
        out += [f"{f}:{n}  {name} ({now})" for name, now in REMOVED_NAMES.items()
                if re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", line)]
    return out


# Folders whose files are never committed: each grows without end, and a kept copy is read as current.
UNTRACKED_FOLDERS = (".claude/logs/audits/", ".claude/outdated/", "tmp/", "tmpAI/")


def should_not_be_tracked(repo: Repo) -> list[str]:
    """Tracked files of a folder that is never committed, and every CLAUDE.md beside the one of the project."""
    names = [n for n in git(repo.root, "ls-files", "-z").split("\0") if n] or repo.files
    out = [f"{n}  this folder is never committed" for n in names if n.startswith(UNTRACKED_FOLDERS)]
    out += [f"{n}  a second CLAUDE.md is read as instructions for its folder"
            for n in names if n.endswith("/CLAUDE.md")]
    return out


def unknown_names(repo: Repo) -> list[str]:
    """Agent, skill and hook event names that nothing defines."""
    agents = {Path(f).stem.lower() for f in repo.files if re.match(r"\.claude/agents/[^/]+\.md$", f)}
    skills = {f.split("/")[2] for f in repo.files if re.match(r"\.claude/skills/[^/]+/SKILL\.md$", f)}
    out = []
    for f in repo.files:
        if not AGENT_PLACES.search(f):
            continue
        for n, line in enumerate(repo.lines(f), 1):
            if MISSING_ON_PURPOSE.search(line):
                continue
            if agents:
                named = [a for group in re.findall(r"\bAgent\(([A-Za-z0-9_:, -]+)\)", line) for a in group.split(",")]
                named += re.findall(r"subagent_type[\"'=:\s]+[\"'`]?([A-Za-z][\w-]*)", line)
                named += re.findall(r"`([a-z][a-z0-9]*(?:-[a-z0-9]+)*)` agent\b", line)
                for name in (a.strip() for a in named):
                    if name and ":" not in name and name.lower() not in agents | BUILTIN_AGENTS | MODEL_NAMES:
                        out.append(f"{f}:{n}  agent {name}")
            if skills:
                for a, b in re.findall(r"`([a-z][a-z0-9-]+)` skill\b|\bskill `([a-z][a-z0-9-]+)`", line):
                    if (a or b) not in skills | EXTERNAL_SKILLS:
                        out.append(f"{f}:{n}  skill {a or b}")
            if re.search(r"\bhooks?\b", line, re.I):
                for event in re.findall(r"`((?:Pre|Post|Session|Subagent|UserPrompt|Permission)[A-Z]\w+)`", line):
                    if event not in HOOK_EVENTS:
                        out.append(f"{f}:{n}  hook event {event}")
    return out


def same_instruction(repo: Repo, used: set) -> list[str]:
    """A shorter instruction that stands word for word in two agent places (longer ones: the paragraph check)."""
    texts = defaultdict(dict)
    for f in repo.files:
        if AGENT_PLACES.search(f) and not RECORDS.search(f):
            for n, text in paragraphs(repo.lines(f)):
                if MIN_INSTRUCTION <= len(text) < MIN_PARAGRAPH and not BANNERS.match(text) and not text.startswith("|"):
                    texts[text].setdefault(f, n)
    return twice(texts, used)


def twice(found: dict, used: set) -> list[str]:
    rows = []
    for text, places in found.items():
        if len(places) < 2:
            continue
        exempt = [e for e in EXEMPT_TWICE if e[0] == frozenset(places) and text.startswith(e[1])]
        if exempt:
            used.update(("twice", e[0], e[1]) for e in exempt)
        else:
            rows.append(" = ".join(f"{f}:{n}" for f, n in sorted(places.items())) + f'  "{text[:60]}"')
    return sorted(rows)


# Only words of this shape are ever printed from a settings file: a file of the repository.
REPO_PATH = re.compile(r"(?<![\w.~/-])(?:\./)?((?:app|libs|config|docs|assets|scripts|\.claude)/[\w./-]+\.(?:py|sh|md|json|yaml|yml|toml))(?![\w*/])")


def load_json(path: Path, shown: str, out: list[str]) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        out.append(f"{shown}  cannot be read as JSON (contents not shown)")
        return {}
    return shaped(data, dict, shown, out)


def shaped(value, kind: type, shown: str, out: list[str]):
    """The value when it has the expected kind; else one line that names the file only, and an empty value."""
    if isinstance(value, kind):
        return value
    line = f"{shown}  has an unexpected shape (contents not shown)"
    if value is not None and line not in out:
        out.append(line)
    return kind()


def settings_file(path: Path, shown: str, root: Path) -> list[str]:
    """Paths and hook event names of a Claude settings file. No value of the file is printed."""
    out: list[str] = []
    if not path.is_file():
        return out
    data = load_json(path, shown, out)
    permissions = shaped(data.get("permissions"), dict, shown, out)
    hooks = shaped(data.get("hooks"), dict, shown, out)
    texts = [(f"permissions.{kind}[{i}]", rule) for kind in ("allow", "deny", "ask")
             for i, rule in enumerate(shaped(permissions.get(kind), list, shown, out))]
    for event, groups in hooks.items():
        if event not in HOOK_EVENTS:
            out.append(f"{shown}  hooks: unknown hook event (key number {list(hooks).index(event) + 1})")
        texts += [(f"hooks.{event if event in HOOK_EVENTS else '?'}", shaped(h, dict, shown, out).get("command", ""))
                  for g in shaped(groups, list, shown, out)
                  for h in shaped(shaped(g, dict, shown, out).get("hooks"), list, shown, out)]
    for key, text in texts:
        text = str(text).replace('"', "").replace(str(root) + "/", "")
        text = re.sub(r"\$\{?CLAUDE_PROJECT_DIR\}?/", "", text)
        out += [f"{shown}  {key}: {p} does not exist" for p in REPO_PATH.findall(text) if not (root / p).exists()]
    for i, folder in enumerate(shaped(permissions.get("additionalDirectories"), list, shown, out)):
        real = Path(str(folder)).expanduser()
        if not (real if real.is_absolute() else root / real).is_dir():
            out.append(f"{shown}  permissions.additionalDirectories[{i}]: no such folder")
    return out


def mcp_servers(servers, shown: str, known: list[str]) -> list[str]:
    """Server names whose command is an absolute path that does not exist."""
    out = []
    for name, spec in shaped(servers, dict, shown, out).items():
        known.append(name)
        command = str(shaped(spec, dict, shown, out).get("command", ""))
        if command.startswith("/") and not Path(command).exists():
            out.append(f"{shown}  MCP server {name}: its command does not exist")
    return out


def main_checkout(root: Path) -> Path:
    common = git(root, "rev-parse", "--path-format=absolute", "--git-common-dir").strip()
    return Path(common).parent if common.endswith(".git") else root


def pointers(root: Path, files: list[Path], label) -> list[str]:
    """Removed names and missing repository paths in files that are not tracked. Only the path is printed."""
    out = []
    for path in files:
        lines = path.read_text(encoding="utf-8", errors="ignore").split("\n")
        out += removed_names(label(path), lines)
        for n, line in enumerate(lines, 1):
            if not MISSING_ON_PURPOSE.search(line):
                out += [f"{label(path)}:{n}  {p} does not exist" for p in REPO_PATH.findall(line) if not (root / p).exists()]
    return out


def local_places(root: Path, user_config: Path) -> list[str]:
    main_root = main_checkout(root)
    out = settings_file(main_root / ".claude" / "settings.local.json", ".claude/settings.local.json", main_root)
    out += pointers(main_root, sorted((main_root / "tmpAI" / "start").glob("*.md")), lambda p: f"tmpAI/start/{p.name}")
    known: list[str] = []
    if (main_root / ".mcp.json").is_file():
        out += mcp_servers(load_json(main_root / ".mcp.json", ".mcp.json", out).get("mcpServers"), ".mcp.json", known)
    of_project = list(known)
    if user_config.is_file():
        config = load_json(user_config, "user MCP configuration", out)
        out += mcp_servers(config.get("mcpServers"), "user MCP configuration", known)
        projects = shaped(config.get("projects"), dict, "user MCP configuration", out)
        project = shaped(projects.get(str(main_root)), dict, "user MCP configuration", out)
        out += mcp_servers(project.get("mcpServers"), "user MCP configuration of this project", known)
    for shown in ("settings.json", "settings.local.json"):
        path = main_root / ".claude" / shown
        if path.is_file():
            enabled = load_json(path, f".claude/{shown}", out).get("enabledMcpjsonServers")
            for name in shaped(enabled, list, f".claude/{shown}", out):
                if re.fullmatch(r"[\w-]{1,40}", str(name)) and name not in of_project:
                    out.append(f".claude/{shown}  enables the MCP server {name}, which is not set up")
    return out


def memory_folder(root: Path) -> Path:
    return Path.home() / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(main_checkout(root))) / "memory"


def memory_places(root: Path, folder: Path) -> list[str]:
    if not folder.is_dir():
        return [f"memory folder not found: {folder}"]
    return pointers(main_checkout(root), sorted(folder.glob("*.md")), lambda p: f"memory/{p.name}")


def unnamed_design(repo: Repo) -> list[str]:
    """Study folders, design folders and loose design pages that no current page, task or open question names."""
    units = set()
    for f in repo.files:
        parts = f.split("/")
        if parts[:2] != [".claude", "design"] or f.startswith(KEPT) or parts[2] == "spaces":
            continue
        depth = 4 if parts[2] == "studies" and len(parts) > 4 else 3
        units.add("/".join(parts[:depth]) + ("/" if len(parts) > depth else ""))
    current = {*repo.live_docs(), *(f for f in repo.files if f in (".claude/tasks/tasks.md", "FOR_EVE/QUESTIONS.md"))}
    current = {f for f in current if not re.match(r"\.claude/design/(?!spaces/)[^/]+/", f)}
    out = []
    for unit in sorted(units - {".claude/design/studies/"}):
        name = Path(unit).name + ("/" if unit.endswith("/") else "")
        if not any(name in repo.text(f) for f in current if f != unit):
            out.append(unit)
    return out


# Section numbers: a rule file points to "`page.md`, section(s) 9a to 9g" of a design page, and a design page that takes its
# numbers from a rule file says so in a line "Section numbers of: `.claude/rules/x.md`".
SECTION = r"\d+(?:\.\d+)*[a-z]?"
SECTION_POINTER = re.compile(rf"([\w./-]+\.md)`?\)?,?\s+(?:sections?|\u00a7)\s*({SECTION}(?:(?:\s*,\s*(?:and\s+)?|\s+and\s+|\s+to\s+){SECTION}(?![\w.]\w))*)")
SECTION_HEADING = re.compile(rf"^(#{{1,6}})\s+({SECTION})(?=[.):]?\s)")
NUMBERS_OF = re.compile(r"^Section numbers of: `(\.claude/rules/[\w.-]+\.md)`")


def numbered_headings(lines: list[str]) -> list[tuple[int, int, str]]:
    """(line index, heading level, section number) of every numbered heading."""
    return [(i, len(m[1]), m[2]) for i, line in enumerate(lines) if (m := SECTION_HEADING.match(line))]


def named_sections(words: str) -> list[str]:
    """The numbers a pointer names; "9a to 9c" and "2 to 4" name every one between their ends."""
    out: list[str] = []
    for part in re.split(r"\s*,\s*(?:and\s+)?|\s+and\s+", words):
        ends = part.split()
        if len(ends) == 3 and ends[1] == "to":
            low, high = ends[0], ends[2]
            if low.isdigit() and high.isdigit():
                out += [str(n) for n in range(int(low), int(high) + 1)]
            elif low[:-1] == high[:-1] and low[-1].isalpha() and high[-1].isalpha():
                out += [low[:-1] + chr(c) for c in range(ord(low[-1]), ord(high[-1]) + 1)]
            else:
                out += [low, high]
        else:
            out += [w for w in ends if w != "to"]
    return out


def section_pointers(repo: Repo) -> list[str]:
    """A rule file and the design page it points to must find each other by section number."""
    out, files = [], set(repo.files)
    for f in repo.files:
        if not (f.startswith(".claude/rules/") and f.endswith(".md")):
            continue
        for n, line in enumerate(repo.lines(f), 1):
            for m in SECTION_POINTER.finditer(line):
                places = [p for p in (m[1].removeprefix("./"), f".claude/{m[1]}", f".claude/design/{m[1]}", f".claude/design/spaces/{m[1]}")
                          if p.startswith(".claude/design/") and p in files]
                if places:
                    there = {number for _i, _level, number in numbered_headings(repo.lines(places[0]))}
                    out += [f"{f}:{n}  {places[0]} has no section {x}" for x in named_sections(m[2]) if x not in there]
    for page in repo.files:
        if not (page.startswith(".claude/design/") and page.endswith(".md")):
            continue
        rule = next((m[1] for line in repo.lines(page) if (m := NUMBERS_OF.match(line))), None)
        if rule is None:
            continue
        if rule not in files:
            out.append(f"{page}  takes its section numbers from {rule}, which is not there")
            continue
        lines = repo.lines(rule)
        heads = numbered_headings(lines)
        for n, _level, number in numbered_headings(repo.lines(page)):
            top = re.match(r"\d+", number)[0]
            start = next(((i, level) for i, level, x in heads if x == top), None)
            if start is None:
                out.append(f"{page}:{n + 1}  {rule} has no section {top}")
                continue
            end = next((i for i, level, _x in heads if i > start[0] and level <= start[1]), len(lines))
            if Path(page).name not in "\n".join(lines[start[0]:end]):
                out.append(f"{page}:{n + 1}  section {top} of {rule} does not point to this page")
    return out


# ---------------------------------------------------------------- report


def run(root: Path, today: dt.date, local: bool = False, memory: Path | None = None,
        user_config: Path | None = None) -> tuple[dict[str, list[str]], dict[str, list[str]]]:
    """(findings by kind, information by kind)."""
    repo = Repo(root)
    used: set = set()
    new_pages, known_pages = design_pages(repo)
    tombstones, deprecated = marks(repo, today)
    headings, paragraphs_twice = written_twice(repo, used)
    findings = {
        "design page outside spaces/": new_pages,
        "broken reference": broken_references(repo, used),
        "section pointer that finds nothing": section_pointers(repo),
        "retired word": old_words(repo),
        "file that should not be tracked": should_not_be_tracked(repo),
        "no other file names it": orphans(repo),
        "dated or versioned name": versioned_names(repo, used),
        "tombstone past its date": tombstones,
        "DEPRECATED with no open task": deprecated,
        "same paragraph in two files": paragraphs_twice,
        "same heading in two files": headings,
        "built / not built against the task": built_against_tasks(repo, used),
        "command or flag that does not exist": commands(repo),
        "removed thing still named": [row for f in repo.live_docs() if not f.startswith(".claude/design/")
                                      for row in removed_names(f, repo.lines(f))],
        "unknown agent, skill or hook event": unknown_names(repo),
        "same instruction in two places": same_instruction(repo, used),
        "settings: path or name that does not exist": settings_file(repo.root / ".claude" / "settings.json",
                                                                    ".claude/settings.json", repo.root),
    }
    findings = {kind: items if kind == "broken reference" else [i for i in items if not any(k in i for k in KEPT)]
                for kind, items in findings.items()}
    if local:
        findings["untracked: settings, start pages, MCP configuration"] = local_places(
            repo.root, user_config or Path.home() / ".claude.json")
    if memory:
        findings["memory folder"] = memory_places(repo.root, memory)
    entries = [("twice", files, start) for files, start in EXEMPT_TWICE] + [("reference", *e) for e in EXEMPT_REFERENCE] \
        + [("name", e) for e in EXEMPT_NAMES] + [("built", *e) for e in EXEMPT_BUILT]
    unused = sorted("  ".join(", ".join(sorted(part)) if isinstance(part, frozenset) else part for part in e)
                    for e in entries if e not in used and repo.root == OWN_ROOT)
    info = {"design outside spaces/, known": known_pages, "kept on purpose, never retired (item 482)": list(KEPT),
            "design and study places nothing current names (read at level 2; not a list to remove)": unnamed_design(repo), "exemptions that match nothing": unused, "sizes": sizes(repo, today)}
    return findings, info


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root", nargs="?", type=Path, default=OWN_ROOT, help="repository to check (default: the one of this file)")
    ap.add_argument("--all", action="store_true", help=f"print every finding (default: {SHOWN} of each kind)")
    ap.add_argument("--fail", action="store_true", help="exit 1 when there is a finding")
    ap.add_argument("--today", type=dt.date.fromisoformat, default=dt.date.today(), help="date for expiry and growth")
    ap.add_argument("--local", action="store_true", help="also read the untracked settings, start pages and MCP configuration")
    ap.add_argument("--memory", action="store_true", help="also read the memory folder of this project (paths and names only)")
    args = ap.parse_args(argv)
    root = args.root.resolve()
    findings, info = run(root, args.today, local=args.local, memory=memory_folder(root) if args.memory else None)
    total = sum(map(len, findings.values()))
    print(f"Hygiene check (level 1): {total} findings")
    for kind, items in findings.items():
        print(f"  {len(items):5d}  {kind}")
    for kind, items in [*findings.items(), *info.items()]:
        if not items:
            continue
        shown = items if args.all or kind in info else items[:SHOWN]
        print(f"\n{kind}" + ("" if kind == "sizes" else f" ({len(items)})"))
        for item in shown:
            print(f"  {item}")
        if len(items) > len(shown):
            print(f"  ... {len(items) - len(shown)} more (--all)")
    return 1 if args.fail and total else 0


if __name__ == "__main__":
    sys.exit(main())
