"""The old-words audit (ADR-091) counts what it must and skips what it must."""
import importlib.util
import re
from pathlib import Path

_SPEC = importlib.util.spec_from_file_location(
    "audit_old_words", Path(__file__).resolve().parents[2] / "assets" / "scripts" / "audit_old_words.py"
)
audit = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(audit)


def _rx(*names):
    return {n: re.compile(audit.WORDS[n], re.IGNORECASE) for n in names}


def test_counts_word_in_path_and_content(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "persona_notes.md").write_text("persona_id and SPARMVET_PERSONA\nnothing\n")
    counts, hits, _ = audit.scan(["persona_notes.md"], _rx("persona"), False)
    assert counts[("persona", "path", "persona_notes.md")] == 1
    assert counts[("persona", "content", "persona_notes.md")] == 2
    assert [h[3] for h in hits if h[1] == "content"] == [1]


def test_the_current_meanings_are_not_counted(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "a.md").write_text("check_recipe(profile='audit'), the AI agent persona, VENDOR_MANIFEST.md\n")
    counts, _, _ = audit.scan(["a.md"], _rx("persona", "manifest", "profile"), False)
    assert not counts


def test_old_prose_uses_are_caught(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "a.md").write_text("pick a persona\nopen the manifest.yaml\ndefault_profile: x\nthe project config\n")
    counts, hits, _ = audit.scan(["a.md"], _rx("persona", "manifest", "profile", "project"), False)
    assert sorted(h[0] for h in hits) == ["manifest", "persona", "profile", "project"]


def test_the_profile_name_in_a_test_name_is_not_the_old_key(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "b.py").write_text("def test_the_profile_names_where():\n    x = run('profile_name')\n")
    counts, _, _ = audit.scan(["b.py"], _rx("profile"), False)
    assert not counts


def test_bare_word_recipe_is_not_a_retired_word():
    # D-1331: "recipe" is the accepted short form of "data analysis recipe".
    assert "recipe" not in audit.WORDS


def test_nothing_found_in_a_clean_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "clean.txt").write_text("deployment and app features only\n")
    counts, hits, _ = audit.scan(["clean.txt"], _rx("persona", "manifest", "profile"), False)
    assert not counts and not hits


def test_excluded_history_is_skipped_unless_asked(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    hist = tmp_path / ".claude" / "logs"
    hist.mkdir(parents=True)
    (hist / "old.md").write_text("persona_id\n")
    path = ".claude/logs/old.md"
    assert audit.is_excluded(path)
    counts, _, _ = audit.scan([path], _rx("persona"), False)
    assert not counts
    counts, _, _ = audit.scan([path], _rx("persona"), True)
    assert counts


def test_binary_file_is_skipped_not_crashed(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "b.bin").write_bytes(b"\xff\xfe\x00persona")
    counts, _, skipped = audit.scan(["b.bin"], _rx("persona"), False)
    assert skipped == 1 and not counts


def test_the_archive_of_outdated_files_is_excluded(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    arch = tmp_path / ".claude" / "outdated" / "design"
    arch.mkdir(parents=True)
    (arch / "old.md").write_text("persona\n")
    path = ".claude/outdated/design/old.md"
    assert audit.is_excluded(path)
    counts, _, _ = audit.scan([path], _rx("persona"), False)
    assert not counts


def test_no_retired_word_is_left_in_the_repository(monkeypatch):
    """The check of ADR-091 on the tracked files: a hit is a retired meaning outside the exclusions."""
    monkeypatch.chdir(Path(__file__).resolve().parents[2])
    words = {w: re.compile(rx, re.IGNORECASE) for w, rx in audit.WORDS.items()}
    counts, hits, _ = audit.scan(audit.git_files(False, False), words, False)
    assert not counts, "\n".join(f"[{w}] {p}:{n}: {t}" for w, _, p, n, t in hits[:20])
