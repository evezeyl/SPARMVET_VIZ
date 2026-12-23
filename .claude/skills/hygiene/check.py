#!/usr/bin/env python3
"""Level 1 hygiene check of this repository: the same thing in two places, old text beside new.

It reads text only and never edits. Standard library only (git is asked which files are tracked
and ignored). Exit code 0; with --fail, 1 when there is a finding.

Broken references come from assets/scripts/check_doc_links.py and retired words from
assets/scripts/audit_old_words.py (both are called, not copied).

Never read: tmp.md, USER_DIRECTORY/, EVE_WORK, .claude/outdated/, .claude/worktrees/, tmp/, tmpAI/.

Every check reads words, not meaning: a finding is a place to look at, not a verdict, and a clean
result does not prove there is no contradiction (level 2, `/hygiene full`, reads for that).
Tune the lists at the top of this file when a finding is a false positive.

Usage:
  ./.venv/bin/python .claude/skills/hygiene/check.py [root] [--all] [--fail] [--today YYYY-MM-DD]
"""

import argparse
import contextlib
import datetime as dt
import importlib.util
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

# ---------------------------------------------------------------- lists to tune

# Never read, whether tracked or not.
NEVER_READ = re.compile(r"(^|/)tmp\.md$|(^|/)(USER_DIRECTORY|EVE_WORK|tmp|tmpAI)/|^\.claude/(outdated|worktrees)/")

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
                                "developer_workflow", "engine_boundary_map", "uml_model_plan", "ui_reachability_map"],
    "merges into the HOME pages": ["home_audit_what_is_true_now", "home_audit_steps", "home_preview_filters", "home_guardrails",
                                   "home_guardrail_gaps"],
    "leaves git": ["home_redesign_intent_and_consequences", "home_stage2_mechanism_spec", "home_audit_reading_guide",
                   "ui_panel_map_current", "functionality_dependency_map", "app_features_capability_matrix", "adr076_mvp"],
    "not judged yet": ["adr076_mvp2_backend_options", "adr_100_recipe_format_1_draft", "maps_advanced_geo",
                       "home_observations_and_future", "recipe_format_work_order", "recipe_review_st22_2026-11-11",
                       "viz_rename_impact_2026-11-15"],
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

# ---------------------------------------------------------------- checks


def design_pages(repo: Repo) -> tuple[list[str], list[str]]:
    known_of = {stem: what for what, stems in KNOWN_DESIGN.items() for stem in stems}
    new, known, folders = [], [], defaultdict(int)
    for f in repo.files:
        if not f.startswith(".claude/design/") or f.startswith(".claude/design/spaces/") or not f.endswith((".md", ".qmd")):
            continue
        parts = f.split("/")
        if len(parts) > 3:
            folders["/".join(parts[:3])] += 1
        elif Path(f).stem in known_of:
            known.append(f"{f}  ({known_of[Path(f).stem]})")
        else:
            new.append(f)
    known += [f"{folder}/  ({count} pages, folder outside the plan's page list)" for folder, count in sorted(folders.items())]
    return new, known


def broken_references(repo: Repo) -> list[str]:
    links = load_script(OWN_ROOT, "check_doc_links")
    found = links.find_problems(repo.root, repo.live_docs())
    targets = sorted({t for _f, _n, _k, t in found})
    ignored = set()
    if targets:  # a git-ignored path (a local or generated file) is missing in a clean checkout on purpose
        run = subprocess.run(["git", "-C", str(repo.root), "check-ignore", "--stdin"], input="\n".join(targets), capture_output=True, text=True)
        ignored = set(run.stdout.split("\n")) - {""}
    return [f"{f}:{n}  {t}" for f, n, _kind, t in found if t not in ignored and not MISSING_ON_PURPOSE.search(repo.lines(f)[n - 1])]


def old_words(repo: Repo) -> list[str]:
    audit = load_script(OWN_ROOT, "audit_old_words")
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


def versioned_names(repo: Repo) -> list[str]:
    return [f for f in repo.files
            if not RECORDS.search(f) and not DATED_OK.search(f) and VERSIONED_NAME.search(Path(f).name.split(".")[0])
            and Path(f).name.split(".")[0].removeprefix("test_") not in DOMAIN_NAMES]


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


def written_twice(repo: Repo) -> tuple[list[str], list[str]]:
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

    def show(found):
        rows = []
        for text, places in found.items():
            if len(places) > 1:
                rows.append(" = ".join(f"{f}:{n}" for f, n in sorted(places.items())) + f'  "{text[:60]}"')
        return sorted(rows)
    return show(headings), show(texts)


CLAUSE_END = re.compile(r";|\. ")


def built_against_tasks(repo: Repo) -> list[str]:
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
                found.update((task, says_not) for task in ids_in(near) & (closed_ids if says_not else open_ids))
            for task, says_not in sorted(found):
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


# ---------------------------------------------------------------- report


def run(root: Path, today: dt.date) -> tuple[dict[str, list[str]], dict[str, list[str]]]:
    """(findings by kind, information by kind)."""
    repo = Repo(root)
    new_pages, known_pages = design_pages(repo)
    tombstones, deprecated = marks(repo, today)
    headings, paragraphs_twice = written_twice(repo)
    findings = {
        "design page outside spaces/": new_pages,
        "broken reference": broken_references(repo),
        "retired word": old_words(repo),
        "no other file names it": orphans(repo),
        "dated or versioned name": versioned_names(repo),
        "tombstone past its date": tombstones,
        "DEPRECATED with no open task": deprecated,
        "same paragraph in two files": paragraphs_twice,
        "same heading in two files": headings,
        "built / not built against the task": built_against_tasks(repo),
    }
    info = {"design outside spaces/, known": known_pages, "sizes": sizes(repo, today)}
    return findings, info


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root", nargs="?", type=Path, default=OWN_ROOT, help="repository to check (default: the one of this file)")
    ap.add_argument("--all", action="store_true", help=f"print every finding (default: {SHOWN} of each kind)")
    ap.add_argument("--fail", action="store_true", help="exit 1 when there is a finding")
    ap.add_argument("--today", type=dt.date.fromisoformat, default=dt.date.today(), help="date for expiry and growth")
    args = ap.parse_args(argv)
    findings, info = run(args.root.resolve(), args.today)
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
