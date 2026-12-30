"""Count the retired configuration words (ADR-091) in file paths and file contents.

Why it exists: the rename of persona, manifest, the old meanings of recipe and the
deployment "profile" must leave no old word in a live file. This audit prints a count per
word and per area so that every rename commit can show the count going down, and the final
screening can prove it reached zero outside the marked exclusions.

By default only files tracked by git are scanned. Use --include-untracked for files git
does not track yet and --include-ignored for git-ignored working files (tmp/, tmpAI/,
issue-drafts/, generated folders). The last screening of the rename uses both.

Exit code with --check: 0 when no word is found outside the exclusions, 1 otherwise.

Examples:
  .venv/bin/python assets/scripts/audit_old_words.py
  .venv/bin/python assets/scripts/audit_old_words.py --include-untracked --include-ignored --check
  .venv/bin/python assets/scripts/audit_old_words.py --word persona --list
  .venv/bin/python assets/scripts/audit_old_words.py --json tmpAI/rename/audit_now.json
"""

import argparse
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

from utils.audit_read import NotChecked

# Retired words. Each regex is matched case-insensitively against path and content.
# The bare word "recipe" is NOT retired: it is the accepted short form of "data analysis
# recipe" (D-1331). "project" and "profile" are counted and reviewed by meaning (ALLOWED_PHRASES).
# ADR-091 retires the WORDS persona and manifest (except the AI agent persona and other tools'
# own manifests, see ALLOWED_PHRASES) and the old MEANINGS of profile and project. The bare
# word "recipe" is NOT retired: it is the accepted short form of "data analysis recipe" (D-1331).
WORDS = {
    # ADR-091 :4423, :4443 (point 5): "persona" is retired for the application; it stays only for
    # the AI agent role files, written "AI agent persona".
    "persona": r"persona(?!l)",
    # ADR-091 :4421, :4446 (point 7): "manifest" was the old name of the data analysis recipe.
    "manifest": r"manifest",
    # ADR-091 :4423 (old name column) and Context 2: "profile" = deployment profile, connector
    # config. The checker profile (check_recipe(..., profile=...)), release/profile.toml and the
    # AMR profile are current words and are not matched.
    "profile": r"deployment[ _-]profiles?|connector[ _-]profiles?|SPARMVET_(?:DEPLOYMENT_)?PROFILE|config/profiles|\bprofiles/|\bdefault_profile\s*:|\bprofile:\s*(?:standalone|developer|advanced|simple|static|qa|pipeline)|(?<![\w\x22\x27])profile_(?:name|id)\b",
    # ADR-091 follow-up :4504-4513: "project" = the old second name of the data analysis recipe
    # (project_id, project_info, get_default_project, "project palette", project-independent).
    # Kept (:4512): the repository ("this project"), IRIDA's project, pyproject, project_root.
    # "project config" / "default project" name the recipe in old prose and are matched. "project
    # folder" is NOT matched: ADR-091 retires "project" only as a name of the recipe, and a folder
    # of a user's project (a tester guide) or of the repository is ordinary English.
    "project": r"project_(?:id|info|dir|keys)\b|get_default_project|project[ -]independent|project palette|project manifest|project file|project config\w*|default project",
    "app features template": r"ui/templates|(?:developer|qa|pipeline-[a-z-]+|standalone|project-independent|demo-vetinst|web-demo|<app[ _]features(?:_id)?>|\*)_template\.yaml|(?:developer|qa|pipeline-[a-z-]+|project-independent|demo-vetinst|web-demo)_template",
    "connector (deployment file)": r"connector_(?:config|path|template|cache)|sparmvet_connector|local_connector",
}

# History and the two AI agent files keep the old words on purpose (ADR-091 point 7).
# A path matches an exclusion when it starts with the prefix or equals the file.
EXCLUDED_PREFIXES = (
    ".git/",
    ".venv/",
    "docs/_freeze/",
    ".claude/logs/",
    ".claude/tasks/archives/",
    ".claude/tasks/outdated/",
    ".claude/tasks/tasks_archive_",
    ".claude/baselines/",
    ".claude/prompts/",
    "docs/presentations/",
    ".claude/knowledge/archive/",
    ".claude/knowledge/changelog.md",
    ".claude/tasks/outdated/project_word_mapping.md",
    ".claude/conversations/",
    ".claude/knowledge/architecture_decisions.md",
    ".claude/knowledge/decision_ledger.md",
    # copies and records of the ADR log and finished studies (history, D-0069); ongoing studies stay checked
    ".claude/design/consolidation/",
    ".claude/design/outdated/",
    ".claude/design/studies/scratch_records_2026-11/",
    ".claude/design/studies/whole_picture_2026-11/",
    ".claude/tasks/outdated/config_rename_strategy.md",
    "assets/scripts/audit_old_words.py",
    "app/modules/renamed_keys.py",
    "libs/utils/src/utils/legacy_keys.py",
    "assets/scripts/migrate_config_vocabulary.py",
    "app/tests/test_legacy_formats.py",
    "app/tests/test_audit_old_words.py",
    "app/tests/test_rename_context.py",
    "app/tests/test_dead_config_keys.py",
    "app/tests/test_shipped_deployments.py",
    "app/tests/test_bootloader_launch.py",
    "assets/scripts/rename_vocabulary.py",
    "assets/scripts/rename_vocabulary_rules.yaml",
    "assets/scripts/inventory_config_keys.py",
    ".claude/tasks/outdated/config_rename_mapping.md",
    ".claude/tasks/outdated/config_rename_inventory.md",
    ".claude/tasks/outdated/config_rename_review.md",
)
# Words allowed only in specific files (the AI agent role files may say persona).
MAX_FILE_BYTES = 2_000_000

# Phrases that keep a retired word on purpose (ADR-091): another meaning, or another tool's term.
# They are removed from a line before it is counted. A line can also carry the marker
# audit:allow-old-word (for a tombstone that names a removed setting).
ALLOWED_PHRASES = {
    # "project" stays for the repository itself, the Python packaging table and IRIDA's own projects.
    "project": [r"old words?[^\n]{0,160}", r"CLAUDE_PROJECT_DIR", r"project[_ ]root\w*", r"find_project_root", r"\[project[.\]]\w*", r"this project", r"the project\b(?! data| \w+ data| config)",
                r"IRIDA(?:'s)? project\w*", r"irida_project\w*", r"get_irida_project_id", r"project_id: 42",
                r"project[_ ]conventions", r"project venv", r"research project",
                r"SPARMVET(?:_VIZ)? project", r"project hygiene", r"project knowledge", r"at project end", r"PROJECT STATE",
                r"Project Rules", r"project scope", r"short-term project", r"LIMS project", r"scan_project", r"--project-root",
                r"project-manager", r"FULL PROJECT", r"^project:", r"execute-dir: project", r"metadata_research_project",
                r"Metadata Research Project", r"Hatch Project", r"Project FAQ", r"Major project", r"project managers",
                r"\.claude/projects", r"project authority", r"project scaffolding", r"project[ -]code", r"project tmp",
                r"which project library", r"/path/to/project", r"project[- ]relative", r"project directory", r"project logs", r"project assets", r"Project the frame", r"\$\{?PROJECT\}?", r"\"PROJECT\"", r"project structure", r"project paths", r"Project History", r"project stability", r"project library", r"project files", r"across the project", r"project-wide"],
    "persona": [r"old words?[^\n]{0,160}", r"AI agent persona", r"persona \d+ of", r"design_review_personas", r"personas? (?:file|review|method)", r"(?:Checker|Scientist|Data scientist|developer|Novice user / Teacher|architect|reviewer) personas?",
                r"-researcher <persona>", r"as the persona `<persona>`", r"review as <persona>", r"one persona", r"Proposed personas", r"Rules for every persona", r"design review by personas",
                r"\bpersonas?\b(?=\s+(?:reports|review|3\b))", r"not \"persona\""],
    "manifest": [r"outdated/manifests", r"manifest entr(?:y|ies)", r"manifest unchanged", r"the usual manifest", r"vendored with a manifest", r"repo manifest", r"old words?[^\n]{0,120}", r"retired words?[^\n]{0,120}", r"vendor[ _-]manifest", r"manifest\.json", r"author[ _-]manifest", r"picture manifest", r"in_the_manifest"],
    "profile": [r"old words?[^\n]{0,160}", r"(?:AMR|Plasmid|amr|plasmid)[ _]?[Pp]rofile\w*", r"Flavor Profile", r"[Rr]esistance profile",
                r"profiler", r"null-profile", r"distribution profiles", r"EVE_\w*Profile\w*"],
}
# A line can only hit a pattern if it holds this text (speed: most lines hold none of them).
KEYWORDS = {"persona": "persona", "manifest": "manifest", "profile": "profile", "project": "project",
            "app features template": "template", "connector (deployment file)": "connector"}
ALLOW_MARKER = "audit:allow-old-word"
# Files where one word keeps its meaning: the IRIDA connector speaks of IRIDA's own projects.
WORD_ALLOWED_PATHS = {"project": ("libs/connector/", "docs/workflows/connector.qmd"),
                      # third-party licence texts use the word in its own sense
                      "manifest": ("release/third_party/texts/", "uv.lock",
                                   # the picture manifest of the recipe pictures (a file of its own) and the vendor manifest check
                                   "assets/scripts/recipe_pictures.py", "app/tests/test_recipe_pictures.py",
                                   "app/tests/test_licence_release.py", "app/tests/test_dependency_register.py",
                                   # the from: migration writes a pending record of its own (a "manifest" of the files it replaces), a meaning that has nothing to do with the old name of the recipe
                                   "libs/utils/src/utils/from_migration.py", "libs/utils/tests/test_from_migration.py", "app/tests/test_migrate_from_keyword.py",
                                   "assets/scripts/migrate_from_keyword.py")}


def git_files(include_untracked: bool, include_ignored: bool) -> list[str]:
    """List files to scan: tracked, optionally untracked and ignored."""
    def run(args):
        out = subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout
        return [line for line in out.split("\n") if line]

    files = set(run(["ls-files"]))
    if include_untracked:
        files |= set(run(["ls-files", "--others", "--exclude-standard"]))
    if include_ignored:
        files |= set(run(["ls-files", "--others", "--ignored", "--exclude-standard"]))
    return sorted(f for f in files if Path(f).is_file())


def is_excluded(path: str) -> bool:
    return any(path == p or path.startswith(p) for p in EXCLUDED_PREFIXES)


def area_of(path: str) -> str:
    parts = Path(path).parts
    if parts[0] in ("app", "libs") and len(parts) > 1:
        return f"{parts[0]}/{parts[1]}"
    if parts[0] in (".claude", "config", "assets", "docs") and len(parts) > 2:
        return f"{parts[0]}/{parts[1]}"
    return parts[0]


_MASKS: dict[str, list[re.Pattern]] = {}


def _masked(word: str, text: str) -> str:
    if word not in _MASKS:
        _MASKS[word] = [re.compile(rx, re.I) for rx in ALLOWED_PHRASES.get(word, [])]
    for rx in _MASKS[word]:
        text = rx.sub(" ", text)
    return text


def scan(files: list[str], words: dict[str, re.Pattern], show_excluded: bool, not_checked: NotChecked | None = None):
    """Return counters keyed by (word, where, area) plus line hits for --list."""
    counts: Counter = Counter()
    hits: list[tuple[str, str, str, int, str]] = []
    skipped_binary = 0
    not_checked = NotChecked() if not_checked is None else not_checked
    for path in files:
        if is_excluded(path) and not show_excluded:
            continue
        for word, rx in words.items():
            if path.startswith(WORD_ALLOWED_PATHS.get(word, ("\0",))):
                continue
            n = len(rx.findall(_masked(word, path)))
            if n:
                counts[(word, "path", area_of(path))] += n
                hits.append((word, "path", path, 0, path))
        try:
            p = Path(path)
            if p.stat().st_size > MAX_FILE_BYTES:
                skipped_binary += 1
                continue
            data = p.read_bytes()
            if b"\0" in data:          # a binary file holds no words
                skipped_binary += 1
                continue
            text = data.decode("utf-8")
        except FileNotFoundError:       # listed by git, removed from the tree: nothing to look at
            continue
        except (UnicodeDecodeError, OSError) as exc:
            not_checked.add(path, exc)
            continue
        low = text.lower()
        active = {w: rx for w, rx in words.items() if KEYWORDS[w] in low}
        if not active:
            continue
        for lineno, line in enumerate(text.split("\n"), 1):
            if ALLOW_MARKER in line or "audit_old_words" in line:  # the audit naming itself
                continue
            lowline = line.lower()
            for word, rx in active.items():
                if KEYWORDS[word] not in lowline:
                    continue
                if path.startswith(WORD_ALLOWED_PATHS.get(word, ("\0",))):
                    continue
                if not rx.search(line):  # cheap pre-check: the allowed phrases only remove matches
                    continue
                n = len(rx.findall(_masked(word, line)))
                if n:
                    counts[(word, "content", area_of(path))] += n
                    hits.append((word, "content", path, lineno, line.strip()[:140]))
    return counts, hits, skipped_binary


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--include-untracked", action="store_true",
                    help="also scan files git does not track yet")
    ap.add_argument("--include-ignored", action="store_true",
                    help="also scan git-ignored working files (tmp/, tmpAI/, issue-drafts/ ...)")
    ap.add_argument("--word", choices=sorted(WORDS), action="append",
                    help="limit to one word (repeatable); default all")
    ap.add_argument("--list", action="store_true", help="print every hit (path:line: text)")
    ap.add_argument("--show-excluded", action="store_true",
                    help="count the excluded history files too (to see their size)")
    ap.add_argument("--json", metavar="PATH", help="write the counts to a JSON file")
    ap.add_argument("--check", action="store_true",
                    help="exit 1 when any word is found outside the exclusions")
    args = ap.parse_args()

    chosen = {w: re.compile(WORDS[w], re.IGNORECASE) for w in (args.word or WORDS)}
    # `git ls-files` lists only what lies under the current folder: from anywhere but the root it would pass unseen files.
    try:
        top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True,
                             encoding="utf-8", check=True).stdout.strip()
        if Path(top).resolve() != Path.cwd().resolve():
            print(f"COULD NOT CHECK: run it from the root of the repository ({top})", file=sys.stderr)
            return 2
        files = git_files(args.include_untracked, args.include_ignored)
    except (OSError, subprocess.CalledProcessError) as exc:
        print(f"COULD NOT CHECK: git did not list the files: {exc}", file=sys.stderr)
        return 2
    if not [f for f in files if args.show_excluded or not is_excluded(f)]:
        print("COULD NOT CHECK: no file to scan", file=sys.stderr)
        return 2
    not_checked = NotChecked()
    counts, hits, skipped = scan(files, chosen, args.show_excluded, not_checked)

    by_word: dict[str, Counter] = defaultdict(Counter)
    for (word, where, area), n in counts.items():
        by_word[word][where] += n
    print(f"files scanned: {len(files)}   skipped (binary or large): {skipped}")
    print(f"{'word':<10}{'in paths':>10}{'in content':>12}")
    for w in chosen:
        print(f"{w:<10}{by_word[w]['path']:>10}{by_word[w]['content']:>12}")
    print("\nby area (content + paths):")
    area_totals: Counter = Counter()
    for (word, where, area), n in counts.items():
        area_totals[(area, word)] += n
    for (area, word), n in sorted(area_totals.items(), key=lambda kv: (-kv[1], kv[0])):
        print(f"  {n:>6}  {word:<9} {area}")

    if args.list:
        print()
        for word, where, path, lineno, text in hits:
            loc = f"{path}:{lineno}" if lineno else path
            print(f"[{word}] {where}: {loc}: {text}")
    if args.json:
        out = {f"{w}|{wh}|{a}": n for (w, wh, a), n in sorted(counts.items())}
        Path(args.json).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json).write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    if args.check and counts:
        print("\nCHECK FAILED: retired words remain outside the exclusions.", file=sys.stderr)
    not_checked.tell()
    if not_checked:
        return 2
    return 1 if args.check and counts else 0


if __name__ == "__main__":
    sys.exit(main())
