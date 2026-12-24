"""A session zip or a session folder from somebody else never reads, writes or deletes anything outside its own session folder, also later by Undo or
Redo (slice 1 of the BLUEPRINT sessions plan; the cases of the security review, Q4). Harmless files in tmp_path only: each test puts a sentinel file outside the
session, and after the refusal the sentinel is unchanged and the list of sessions is what it was.

Run: PYTHONPATH=<root and every lib's src> ./.venv/bin/python -m pytest libs/blueprint_arch/tests/test_session_hostile.py -q
"""
from __future__ import annotations

import hashlib
import json
import struct
import zipfile
from pathlib import Path

import pytest
import yaml

from blueprint_arch import draft_session
from blueprint_arch.draft_session import CARD, DraftStore, SessionRefused
from utils import recipe_edit
from utils.recipe_edit import Change, EditRefused, FileChange, Journal, SetValue

SECRET = b"secret: sentinel-3f9a\n"


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@pytest.fixture
def store(tmp_path):
    return DraftStore(tmp_path / "blueprint")


@pytest.fixture
def sentinel(tmp_path):
    path = tmp_path / "victim.txt"
    path.write_bytes(SECRET)
    return path


def _listed(store: DraftStore) -> list:
    return sorted(p.name for p in store.sessions.iterdir())


def _zip_of(store, tmp_path, *, members=None, replace=None, compression=zipfile.ZIP_DEFLATED) -> Path:
    """The export of a new session `r1`, with members replaced or added; the session is then the only one listed."""
    session = store.new("r1", "R")
    original = store.export_session(session.id, tmp_path / "good.zip")
    bad = tmp_path / "bad.zip"
    replace = replace or {}
    with zipfile.ZipFile(original) as src, zipfile.ZipFile(bad, "w", compression=compression) as dst:
        for info in src.infolist():
            if info.filename not in replace:
                dst.writestr(info.filename, src.read(info))
        for name, data in list(replace.items()) + list(members or []):
            dst.writestr(name, data)
    return bad


def _refused(store, archive, match=None, **kwargs) -> str:
    before = _listed(store)
    with pytest.raises(SessionRefused, match=match) as told:
        store.import_session(archive, **kwargs)
    assert _listed(store) == before
    assert "Nothing was written" in told.value.reason and "\n" not in told.value.reason
    return told.value.reason


def _change(files: dict, **more) -> str:
    return json.dumps({"event": "change", "n": 1, "time": "2026-12-23T10:00:00+01:00", "origin": "form", "what": "x", "files": files, **more}) + "\n"


def _recipe_sha(store) -> str:
    session = store.open(store.list()[0].id)
    return _sha(session.recipe_file.read_bytes())


# -- 1, 2, 3: what a journal in a zip may name

@pytest.mark.parametrize("key", ["../../../victim.txt", "ABSOLUTE", "r1/../../x.yaml", "./r1.yaml", "a\\b.yaml", "C:/x.yaml", ".", ""])
def test_01_a_journal_file_name_outside_the_recipe_folder_is_refused(store, tmp_path, sentinel, key):
    key = str(sentinel) if key == "ABSOLUTE" else key
    archive = _zip_of(store, tmp_path, members=[("journal/journal.jsonl", _change({key: [None, _sha(SECRET)]}))])
    _refused(store, archive, match="history")
    assert sentinel.read_bytes() == SECRET


def test_02_a_journal_text_name_that_is_a_path_is_refused(store, tmp_path, sentinel):
    archive = _zip_of(store, tmp_path, members=[("journal/journal.jsonl", _change({"r1.yaml": [str(sentinel), _sha(b"x")]}))])
    _refused(store, archive, match="history")
    assert sentinel.read_bytes() == SECRET


def test_02_a_journal_text_that_is_missing_or_not_what_its_name_says_is_refused(store, tmp_path):
    archive = _zip_of(store, tmp_path, members=[("journal/journal.jsonl", _change({"r1.yaml": [None, _sha(b"x")]}))])
    _refused(store, archive, match="history")
    other = tmp_path / "other"
    other.mkdir()
    store2 = DraftStore(other / "blueprint")
    archive = _zip_of(store2, other, members=[("journal/journal.jsonl", _change({"r1.yaml": [None, _sha(b"x")]})), (f"journal/texts/{_sha(b'x')}", "y")])
    _refused(store2, archive, match="history")


@pytest.mark.parametrize("folder", ["ABSOLUTE", "../../../empty"])
def test_03_a_journal_folder_outside_the_recipe_folder_is_refused(store, tmp_path, folder):
    empty = tmp_path / "empty"
    empty.mkdir()
    folder = str(empty) if folder == "ABSOLUTE" else folder
    archive = _zip_of(store, tmp_path, members=[("journal/journal.jsonl", _change({}, folders=[folder]))])
    _refused(store, archive, match="history")
    assert empty.is_dir()


# -- 4: the same written on disk into an existing session: Undo and Redo of every session use the guard

def _on_disk(tmp_path, line: str, *, undone: bool = False):
    """A recipe folder, a journal folder and a journal line written by hand (no session: the guard is the journal's own)."""
    root = tmp_path / "s" / "recipe"
    root.mkdir(parents=True)
    (root / "r.yaml").write_text("a: 1\n")
    journal_dir = tmp_path / "s" / "journal"
    (journal_dir / "texts").mkdir(parents=True)
    log = line + (json.dumps({"event": "undo", "n": 1, "time": "t"}) + "\n" if undone else "")
    (journal_dir / "journal.jsonl").write_text(log)
    return Journal(root, journal_dir), root


@pytest.mark.parametrize("key", ["../../victim.txt", "ABSOLUTE"])
def test_04_undo_never_deletes_a_file_outside(tmp_path, sentinel, key):
    key = str(sentinel) if key == "ABSOLUTE" else key
    journal, _ = _on_disk(tmp_path, _change({key: [None, _sha(SECRET)]}))
    with pytest.raises(EditRefused):
        journal.undo()
    assert sentinel.read_bytes() == SECRET


def test_04_redo_never_writes_a_file_outside(tmp_path, sentinel):
    journal, root = _on_disk(tmp_path, _change({"../../victim.txt": [_sha(SECRET), _sha(b"evil")]}), undone=True)
    (tmp_path / "s" / "journal" / "texts" / _sha(b"evil")).write_bytes(b"evil")
    with pytest.raises(EditRefused):
        journal.redo()
    assert sentinel.read_bytes() == SECRET


def test_04_undo_never_reads_a_text_from_a_path(tmp_path, sentinel):
    journal, root = _on_disk(tmp_path, _change({"r.yaml": [str(sentinel), _sha(b"a: 1\n")]}))
    with pytest.raises(EditRefused):
        journal.undo()
    assert (root / "r.yaml").read_bytes() == b"a: 1\n"


def test_04_undo_never_removes_a_folder_outside(tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir()
    journal, _ = _on_disk(tmp_path, _change({}, folders=[str(empty)]))
    with pytest.raises(EditRefused):
        journal.undo()
    assert empty.is_dir()


def test_04_a_link_inside_the_folders_does_not_lead_outside(tmp_path, sentinel):
    """A folder changed on disk: a link in the recipe folder, or the texts folder as a link, is judged at the place it leads to."""
    journal, root = _on_disk(tmp_path, _change({"link/victim.txt": [None, _sha(SECRET)]}))
    (root / "link").symlink_to(tmp_path, target_is_directory=True)
    with pytest.raises(EditRefused):
        journal.undo()
    assert sentinel.read_bytes() == SECRET

    other = tmp_path / "o"
    other.mkdir()
    journal, root = _on_disk(other, _change({"r.yaml": [_sha(SECRET), _sha(b"a: 1\n")]}))
    texts = other / "s" / "journal" / "texts"
    texts.rmdir()
    far = tmp_path / "far"
    far.mkdir()
    (far / _sha(SECRET)).write_bytes(SECRET)
    texts.symlink_to(far, target_is_directory=True)
    with pytest.raises(EditRefused):
        journal.undo()
    assert (root / "r.yaml").read_bytes() == b"a: 1\n"


def test_04_a_missing_text_stops_before_any_file_is_written(tmp_path):
    journal, root = _on_disk(tmp_path, _change({"r.yaml": [_sha(b"old"), _sha(b"a: 1\n")], "s.yaml": [_sha(b"gone"), _sha(b"b: 1\n")]}))
    (root / "s.yaml").write_bytes(b"b: 1\n")
    (tmp_path / "s" / "journal" / "texts" / _sha(b"old")).write_bytes(b"old")
    with pytest.raises(EditRefused):
        journal.undo()
    assert (root / "r.yaml").read_bytes() == b"a: 1\n" and (root / "s.yaml").read_bytes() == b"b: 1\n"


# -- 5, 6: the names of the members

@pytest.mark.parametrize("names", [["recipe/a", "recipe/./a"], ["recipe/a", "recipe//a"], ["recipe/a", "recipe/A"], ["recipe/\u00e5", "recipe/a\u030a"],
                                   ["recipe/a "], ["recipe/a."], ["recipe/d /x"], ["recipe/NUL.yaml"], ["recipe/com1/x"], ["recipe/a:b"], ["recipe/a?b"],
                                   ["recipe/a\nb"], ["recipe/a", "recipe/a/b"], ["recipe/A/b", "recipe/a"]])
def test_05_a_name_that_another_system_reads_differently_is_refused(store, tmp_path, names):
    archive = _zip_of(store, tmp_path, members=[(n, "x") for n in names])
    _refused(store, archive, match="refused")


@pytest.mark.parametrize("name", ["recipe", "journal", "journal/extra.txt", "journal/texts/abc", "session.yaml/x", "preview/x"])
def test_06_a_member_that_is_not_a_part_of_a_session_is_refused(store, tmp_path, name):
    archive = _zip_of(store, tmp_path, members=[(name, "x")])
    _refused(store, archive, match="not part of a session|also a folder")


# -- 7: a bad journal line never breaks the list of sessions

UNDO = json.dumps({"event": "undo", "n": 1, "time": "t"}) + "\n"
REDO = json.dumps({"event": "redo", "n": 1, "time": "t"}) + "\n"
BAD_LINES = {
    "a list": "[1]\n",
    "not JSON": "{\n",
    "undo first": UNDO,
    "redo first": REDO,
    "a repeated key": '{"event": "change", "event": "undo", "n": 1, "time": "t"}\n',
    "nesting": "[" * 100000 + "\n",
    "unknown event": '{"event": "erase", "n": 1, "time": "t"}\n',
    "files is a list": _change([]),
    "one sha": _change({"r1.yaml": [None]}),
    "two spellings": _change({"a.yaml": [None, None], "A.yaml": [None, None]}),
    "folders is a text": _change({}, folders="abc"),
}


@pytest.mark.parametrize("line", BAD_LINES.values(), ids=list(BAD_LINES))
def test_07_a_bad_journal_line_in_a_zip_is_refused(store, tmp_path, line):
    archive = _zip_of(store, tmp_path, members=[("journal/journal.jsonl", line)])
    _refused(store, archive, match="history")


@pytest.mark.parametrize("line", list(BAD_LINES.values()) + ["\udcff"], ids=list(BAD_LINES) + ["not UTF-8"])
def test_07_a_bad_journal_line_on_disk_leaves_the_list_and_the_other_sessions(store, line):
    good = store.new("r1", "Good")
    bad = store.new("r2", "Bad")
    (bad.folder / "journal").mkdir(exist_ok=True)
    (bad.folder / "journal" / "journal.jsonl").write_bytes(line.encode("utf-8", "surrogateescape"))
    entries = {e.id: e for e in store.list()}
    assert entries[good.id].problem is None
    assert "history" in entries[bad.id].problem and "\n" not in entries[bad.id].problem
    with pytest.raises(SessionRefused, match="history"):
        store.open(bad.id)
    with pytest.raises(EditRefused, match="history"):
        bad.apply(SetValue(("info", "ui_label"), "changed"))
    assert "changed" not in bad.recipe_file.read_text()                      # refused before the file is written
    store.delete(bad.id)


@pytest.mark.parametrize("card", ["created: 2026-13-45\n", "[" * 100000, "a: 1\na: 2\n"])
def test_07_a_card_that_cannot_be_read_never_breaks_the_list(store, card):
    good = store.new("r1", "Good")
    bad = store.new("r2", "Bad")
    (bad.folder / CARD).write_text(card)
    entries = {e.id: e for e in store.list()}
    assert entries[good.id].problem is None and entries[bad.id].problem


def test_07_a_line_separator_inside_a_text_of_a_change_is_not_a_new_line(store):
    session = store.new("r1", "R")
    session.apply(SetValue(("info", "ui_label"), "one\u2028two"))
    assert store.list()[0].problem is None
    store.open(session.id).undo()


# -- 8: counts and sizes, before anything is unpacked

def _limits(**kwargs):
    values = {"max_zip_bytes": 10**8, "max_unpacked_bytes": 10**8, "max_members": 1000, **kwargs}
    return draft_session.ImportLimits(**values)


def test_08_the_limits_of_an_import(store, tmp_path, monkeypatch):
    archive = _zip_of(store, tmp_path, members=[("recipe/big.txt", "0" * 100000)])
    opened = []
    real = zipfile.ZipFile.open
    monkeypatch.setattr(zipfile.ZipFile, "open", lambda self, *a, **k: opened.append(a) or real(self, *a, **k))
    _refused(store, archive, match="unpack", limits=_limits(max_unpacked_bytes=50000))
    _refused(store, archive, match="files", limits=_limits(max_members=2))
    _refused(store, archive, match="larger", limits=_limits(max_zip_bytes=100))
    assert opened == []                                                        # not one member was unpacked
    assert store.import_session(archive, limits=_limits()).notes


def test_08_the_default_limits_are_not_unlimited():
    limits = draft_session.IMPORT_LIMITS
    assert 0 < limits.max_zip_bytes < limits.max_unpacked_bytes and limits.max_members > 0


@pytest.mark.parametrize("compression", [zipfile.ZIP_BZIP2, zipfile.ZIP_LZMA])
def test_08_only_stored_and_deflated_members(store, tmp_path, compression):
    archive = _zip_of(store, tmp_path, compression=compression)
    _refused(store, archive, match="compress")


def test_08_a_member_that_lies_about_its_size_is_refused(store, tmp_path):
    archive = _zip_of(store, tmp_path, members=[("recipe/big.txt", "0" * 100000)])
    data = bytearray(archive.read_bytes())
    start = data.rfind(b"PK\x01\x02", 0, data.rfind(b"recipe/big.txt"))       # the entry of the member in the central directory
    data[start + 24:start + 28] = struct.pack("<I", 10)                        # its declared unpacked size
    archive.write_bytes(bytes(data))
    _refused(store, archive, limits=_limits(max_unpacked_bytes=50000))


# -- 9: includes that leave the recipe folder

MAIN = "id: r1\ninfo: {{ui_label: R}}\ndata_schemas:\n  A:\n    input_fields: !include {target}\n"


@pytest.mark.parametrize("target", ["ABSOLUTE", "../../../../victim.txt", "..\\..\\victim.txt"])
@pytest.mark.parametrize("nested", [False, True])
def test_09_an_include_outside_the_recipe_folder_is_refused_and_never_followed(store, tmp_path, sentinel, monkeypatch, target, nested):
    target = str(sentinel) if target == "ABSOLUTE" else target
    if nested:
        replace = {"recipe/r1.yaml": MAIN.format(target="r1/fields.txt"), "recipe/r1/fields.txt": f"x: !include '{target}'\n"}
    else:
        replace = {"recipe/r1.yaml": MAIN.format(target=f"'{target}'")}
    archive = _zip_of(store, tmp_path, replace=replace)
    called = []
    monkeypatch.setattr(recipe_edit, "include_places", lambda *a, **k: called.append(a))
    monkeypatch.setattr(draft_session, "include_places", lambda *a, **k: called.append(a))
    _refused(store, archive, match="include")
    assert called == []


def test_09_an_include_outside_kept_only_in_the_history_is_refused(store, tmp_path):
    """Undo would put this text back into the recipe."""
    old = MAIN.format(target="../../x.yaml").encode()
    new = b"id: r1\ninfo: {ui_label: R}\n"
    archive = _zip_of(store, tmp_path, replace={"recipe/r1.yaml": new},
                      members=[("journal/journal.jsonl", _change({"r1.yaml": [_sha(old), _sha(new)]})),
                               (f"journal/texts/{_sha(old)}", old), (f"journal/texts/{_sha(new)}", new)])
    _refused(store, archive, match="include")


@pytest.mark.parametrize("kept", [False, True])
def test_09_an_include_the_fast_parser_cannot_see_is_refused(store, tmp_path, kept):
    """The readers of the app use the Python YAML loader, which reads a `%YAML 1.3` file; the C loader stops at its first line."""
    hidden = "%YAML 1.3\n---\n" + MAIN.format(target="../../x.yaml")
    if kept:
        old, new = hidden.encode(), b"id: r1\ninfo: {ui_label: R}\n"
        archive = _zip_of(store, tmp_path, replace={"recipe/r1.yaml": new},
                          members=[("journal/journal.jsonl", _change({"r1.yaml": [_sha(old), _sha(new)]})),
                                   (f"journal/texts/{_sha(old)}", old), (f"journal/texts/{_sha(new)}", new)])
    else:
        archive = _zip_of(store, tmp_path, replace={"recipe/r1.yaml": hidden})
    _refused(store, archive, match="outside the recipe")


@pytest.mark.parametrize("content", [b"a: [1\n", b"a: \xff\n"])
@pytest.mark.parametrize("member", ["recipe/r1/part.yaml", "included", "kept"])
def test_09_a_file_the_include_check_cannot_read_is_refused(store, tmp_path, content, member):
    if member == "kept":
        new = b"id: r1\ninfo: {ui_label: R}\n"
        archive = _zip_of(store, tmp_path, replace={"recipe/r1.yaml": new},
                          members=[("journal/journal.jsonl", _change({"r1.yaml": [_sha(content), _sha(new)]})),
                                   (f"journal/texts/{_sha(content)}", content), (f"journal/texts/{_sha(new)}", new)])
    elif member == "included":
        archive = _zip_of(store, tmp_path, replace={"recipe/r1.yaml": MAIN.format(target="r1/fields.txt"), "recipe/r1/fields.txt": content})
    else:
        archive = _zip_of(store, tmp_path, members=[(member, content)])
    _refused(store, archive, match="include lines")


def test_04_a_change_after_a_lost_final_newline_stays_on_its_own_line(tmp_path):
    root = tmp_path / "s" / "recipe"
    root.mkdir(parents=True)
    (root / "r.yaml").write_bytes(b"a: 1\n")
    journal = Journal(root, tmp_path / "s" / "journal")
    journal.commit(Change("one", [FileChange(root / "r.yaml", b"a: 1\n", b"a: 2\n")]))
    log = tmp_path / "s" / "journal" / "journal.jsonl"
    log.write_bytes(log.read_bytes().rstrip(b"\n"))
    journal.commit(Change("two", [FileChange(root / "r.yaml", b"a: 2\n", b"a: 3\n")]))
    assert [json.loads(line)["what"] for line in log.read_text().splitlines()] == ["one", "two"]
    log.write_bytes(log.read_bytes().rstrip(b"\n"))
    journal.undo()
    journal.undo()
    assert (root / "r.yaml").read_bytes() == b"a: 1\n"


# -- 10 (the text sent to the Claude helper) is in app/tests/test_session_include_read_outside.py
# -- 11 (HOME) is in app/tests and libs/utils/tests/test_zip_check.py
