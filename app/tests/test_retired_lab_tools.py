"""The old TEST_LAB tools are gone (ID Reconciliation and the older dummy generator; D-1175, D-1187, D-1753 to D-1756, D-1779): no code, setting or documentation names them.

# @deps
# doc: .claude/design/spaces/TEST_LAB.md (section 12)
# @end_deps
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RETIRED = re.compile(r"id_reconciliation|IDReconciliation|ID Reconciliation|IdTransformation|aqua_?synth|synthetic_data_config|tl_recon|tl_synth|tl_reconcile", re.IGNORECASE)
TEXT = {".py", ".md", ".qmd", ".mmd", ".yaml", ".yml", ".toml", ".js", ".css", ".txt", ".json"}
# history or a model that is edited in its own tool, not a description of the app
NOT_CHECKED = {
    "docs/UML/app.mdj",             # edited in StarUML only; the tags to update are listed in the slice report
    "app/tests/test_retired_lab_tools.py",
    "app/tests/test_rename_context.py",   # the sample input of the rename script's rules
    "assets/scripts/rename_vocabulary_rules.yaml",   # the old and new words of the one-time vocabulary rename
}


TOPS = ("app", "libs", "docs", "config", "assets", "release", "scripts")


def _hits(root: Path):
    hits = []
    for top in TOPS:
        for path in (root / top).rglob("*"):
            rel = path.relative_to(root).as_posix()
            if not path.is_file() or path.suffix not in TEXT or rel in NOT_CHECKED or "/vendor/" in rel:
                continue
            if any(part.startswith(".") or part.endswith(".egg-info") or part in ("__pycache__", "_site", "_book", "build") for part in path.parts[len(root.parts):]):
                continue
            for n, text in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                if RETIRED.search(text):
                    hits.append(f"{rel}:{n}")
    return hits


def test_the_retired_lab_tools_are_named_nowhere():
    assert _hits(ROOT) == []
    assert not (ROOT / "libs/id_reconciliation").exists() or not list((ROOT / "libs/id_reconciliation").rglob("*.py"))


def test_the_walk_can_fail(tmp_path):
    for top in TOPS:
        (tmp_path / top).mkdir()
        (tmp_path / top / "x.md").write_text("use the AquaSynthesizer\n", encoding="utf-8")
    assert _hits(tmp_path) == [f"{top}/x.md:1" for top in TOPS]
