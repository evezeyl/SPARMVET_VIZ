"""The session register (S1, `.claude/design/session_register.md`): create, read, write atomically, refuse a stale write, refuse another format, find by recipe and main data,
the audit link (`audit_of`, the data it was made on), a list of audits of any length, the data check."""
import json
from pathlib import Path

import pytest

from app.modules import session_register as sr


def _files(tmp_path, main="a\tb\n1\t2\n", meta="id\tx\n1\tfoo\n"):
    data = tmp_path / "data"
    data.mkdir(exist_ok=True)
    (data / "main.tsv").write_text(main)
    (data / "meta.tsv").write_text(meta)
    import hashlib
    sha = lambda s: hashlib.sha256(s.encode()).hexdigest()      # noqa: E731
    return {"summary": {"path": str(data / "main.tsv"), "sha256": sha(main)},
            "metadata_schema": {"path": str(data / "meta.tsv"), "sha256": sha(meta)}}


def test_new_register_has_a_stable_id_not_made_from_content(tmp_path):
    files = _files(tmp_path)
    a = sr.new_register("rec", "r" * 64, files)
    b = sr.new_register("rec", "r" * 64, files)
    assert a["session_id"] != b["session_id"]              # same recipe, same data: two ids (never derived from content)
    assert sr.valid_session_id(a["session_id"]) and ":" not in a["session_id"]
    assert a["schema_version"] == sr.SESSION_FORMAT_VERSION == 11
    assert a["revision"] == 0 and a["audits"] == [] and a["current_audit"] is None
    assert [e["kind"] for e in a["events"]] == ["created"]
    assert a["main_data"]["files"]["summary"]["stored"] is False and a["last_used"]      # shaped for the store of a later slice: nothing is kept yet
    folder = tmp_path / "sessions" / a["session_id"]
    assert sr.write_register(folder, a)["last_used"] >= a["created_at"]


def test_main_data_excludes_the_metadata_and_a_metadata_change_keeps_the_data_hash(tmp_path):
    files = _files(tmp_path)
    reg = sr.new_register("rec", "r", files)
    assert list(reg["main_data"]["files"]) == ["summary"]
    assert reg["current_metadata_version"] == "m1"
    other_meta = _files(tmp_path, meta="id\tx\n1\tbar\n")
    assert sr.main_data_hash_of(other_meta) == sr.main_data_hash_of(files)     # the metadata is not main data
    other_main = _files(tmp_path, main="a\tb\n9\t9\n")
    assert sr.main_data_hash_of(other_main) != sr.main_data_hash_of(files)


def test_write_is_atomic_counts_revisions_and_refuses_a_stale_write(tmp_path):
    reg = sr.new_register("rec", "r", _files(tmp_path))
    folder = tmp_path / "sessions" / reg["session_id"]
    written = sr.write_register(folder, reg)
    assert written["revision"] == 1
    assert [p.name for p in folder.iterdir()] == ["session.json"]            # no temporary file is left behind
    again = sr.write_register(folder, sr.read_register(folder))
    assert again["revision"] == 2
    with pytest.raises(sr.StaleRegister):                                     # a write made on revision 1 after revision 2 was written
        sr.write_register(folder, written)
    assert sr.read_register(folder)["revision"] == 2                          # nothing was written by the refused write


def test_a_new_register_cannot_overwrite_one_that_exists(tmp_path):
    reg = sr.new_register("rec", "r", _files(tmp_path))
    folder = tmp_path / reg["session_id"]
    sr.write_register(folder, reg)
    with pytest.raises(sr.StaleRegister):
        sr.write_register(folder, reg)                                       # revision 0 against a file at revision 1


def test_update_register_reads_again_after_a_stale_write(tmp_path):
    reg = sr.new_register("rec", "r", _files(tmp_path))
    folder = tmp_path / reg["session_id"]
    sr.write_register(folder, reg)
    calls = []

    def change(r):
        calls.append(r["revision"])
        if len(calls) == 1:                      # another tab writes between the read and our write
            sr.write_register(folder, sr.read_register(folder))
        sr.add_event(r, "restore")

    out, _ = sr.update_register(folder, change)
    assert calls == [1, 2] and out["revision"] == 3
    assert [e["kind"] for e in sr.read_register(folder)["events"]] == ["created", "restore"]


def test_an_older_or_newer_format_is_refused_as_a_whole(tmp_path):
    reg = sr.new_register("rec", "r", _files(tmp_path))
    folder = tmp_path / reg["session_id"]
    folder.mkdir()
    for version, word in ((9, "older"), (12, "newer"), (None, "older")):      # the format is 11 now (D-1460); format 9 is older, 12 is newer
        data = {**reg, "schema_version": version}
        (folder / "session.json").write_text(json.dumps(data))
        with pytest.raises(sr.LegacySessionError, match=word):
            sr.read_register(folder)
    (folder / "session.json").write_text("[1, 2]")
    with pytest.raises(ValueError, match="not a session file"):
        sr.read_register(folder)


def test_find_registers_by_recipe_and_main_data(tmp_path):
    root = tmp_path / "sessions"
    files = _files(tmp_path)
    a = sr.new_register("rec", "r", files)
    sr.write_register(root / a["session_id"], a)
    b = sr.new_register("other", "r", files)
    sr.write_register(root / b["session_id"], b)
    h = sr.main_data_hash_of(files)
    assert [r["session_id"] for r in sr.find_registers(root, "rec", h)] == [a["session_id"]]
    assert sr.find_registers(root, "rec", sr.main_data_hash_of(_files(tmp_path, main="x\n"))) == []     # other main data: no register


def test_find_registers_skips_unreadable_and_old_folders(tmp_path):
    root = tmp_path / "sessions"
    (root / "old").mkdir(parents=True)
    (root / "old" / "session.json").write_text(json.dumps({"schema_version": 3}))
    (root / "bad").mkdir()
    (root / "bad" / "session.json").write_text("{not json")
    assert sr.find_registers(root, "rec", "h") == []
    assert sr.find_registers(tmp_path / "nothing", "rec", "h") == []


def test_the_audit_links_to_its_original_session_and_to_its_data(tmp_path):
    reg = sr.new_register("rec", "r", _files(tmp_path))
    audit = sr.start_audit(reg)
    assert audit["audit_of"] == reg["session_id"]
    assert audit["main_data_hash"] == reg["main_data"]["data_hash"] and audit["metadata_version"] == "m1"
    assert reg["current_audit"] == audit["id"] == "a1" and audit["saves"] == [] and audit["name"] is None
    assert sr.audit_display_name(reg, audit) == f"Audit of {reg['label']}", "the name is derived at display, not stored twice"
    reg["label"] = "my run"
    assert sr.audit_display_name(reg, audit) == "Audit of my run"
    audit["name"] = "Strict"
    assert sr.audit_display_name(reg, audit) == "Strict"
    assert reg["events"][-1]["kind"] == "audit_started"


def test_a_register_with_two_audits_is_read_and_the_active_one_is_used(tmp_path):
    reg = sr.new_register("rec", "r", _files(tmp_path))
    sr.start_audit(reg)
    second = sr.start_audit(reg, name="Strict")
    reg["current_audit"] = "a1"
    folder = tmp_path / reg["session_id"]
    sr.write_register(folder, reg)
    back = sr.read_register(folder)                                          # a list of any length is accepted by the reader
    assert [a["id"] for a in back["audits"]] == ["a1", second["id"]]
    assert sr.current_audit(back)["id"] == "a1"                              # today's code works on the active one
    assert sr.audit_by_id(back, second["id"])["name"] == "Strict"
    assert all(a["audit_of"] == back["session_id"] for a in back["audits"])


def test_a_metadata_update_adds_a_version_and_an_event_and_nothing_else(tmp_path):
    files = _files(tmp_path)
    reg = sr.new_register("rec", "r", files)
    assert sr.note_metadata(reg, files) is False                              # same metadata: nothing recorded
    changed = _files(tmp_path, meta="id\tx\n1\tbar\n")
    assert sr.note_metadata(reg, changed) is True
    assert [v["id"] for v in reg["metadata_versions"]] == ["m1", "m2"] and reg["current_metadata_version"] == "m2"
    assert reg["events"][-1]["kind"] == "metadata_update" and reg["events"][-1]["from"] == "m1"
    assert reg["main_data"]["data_hash"] == sr.main_data_hash_of(changed)    # the data record is untouched
    no_meta = {"summary": changed["summary"]}
    assert sr.note_metadata(reg, no_meta) is True and sr.current_metadata(reg)["sha256"] is None      # a vanished metadata file is recorded, not hidden


def test_data_problem_names_the_tables_that_differ(tmp_path):
    files = _files(tmp_path)
    reg = sr.new_register("rec", "r", files)
    assert sr.data_problem(reg, files) is None
    assert sr.data_problem(reg, _files(tmp_path, meta="other\n")) is None     # only the metadata differs: not a data problem
    other = _files(tmp_path, main="a\tb\n7\t7\n")
    problem = sr.data_problem(reg, other)
    assert problem == {"reason": "differs", "tables": ["summary"]}
    assert sr.data_problem(reg, None)["reason"] == "missing"
    added = {**files, "extra": {"path": "x", "sha256": "abc"}}
    assert sr.data_problem(reg, added)["tables"] == ["extra"]


def test_data_problem_does_not_trust_an_edited_record(tmp_path):
    files = _files(tmp_path)
    reg = sr.new_register("rec", "r", files)
    reg["main_data"]["files"]["summary"]["sha256"] = "0" * 64                 # the per-file record was edited, the hash was not
    assert sr.data_problem(reg, files)["reason"] == "record"
    reg2 = sr.new_register("rec", "r", files)
    reg2["main_data"]["data_hash"] = "f" * 64                                  # the overall hash was edited
    assert sr.data_problem(reg2, files)["reason"] == "record"


def test_a_new_register_gets_a_default_label_from_what_the_user_knows(tmp_path):
    files = _files(tmp_path)
    reg = sr.new_register("cgmlst_demo", "r", files, recipe_name="cgMLST demo")
    assert reg["label"].startswith("cgMLST demo: main.tsv (") and ", " not in reg["label"], "the recipe's name and the main data file with its date; the metadata is not data"
    assert sr.new_register("cgmlst_demo", "r", files)["label"].startswith("cgmlst_demo: main.tsv"), "the recipe id when no name is given"
    assert sr.new_register("rec", "r", files, label="")["label"] == "", "a label the user left empty stays empty"
    assert sr.new_register("rec", "r", files, label="mine")["label"] == "mine"


def _f(name, date="2026-11-28"):
    return {"original_name": name, "date": date}


def test_the_default_label_normal_form_one_file_and_two_short_files():
    assert sr.default_label("recipe", {"t": _f("a.tsv")}) == "recipe: a.tsv (2026-11-28)"
    assert sr.default_label("recipe", {"t1": _f("a.tsv"), "t2": _f("b.tsv")}) == "recipe: a.tsv (2026-11-28), b.tsv (2026-11-28)"      # two short files: still the normal form
    assert sr.default_label("recipe", {}) == "recipe"


def test_many_files_give_the_long_form_with_the_newest_date_and_the_count():
    files = {f"t{i}": _f(f"a_very_long_file_name_{i}.tsv", f"2026-11-{10 + i:02d}") for i in range(10)}
    text = sr.default_label("recipe", files)
    assert text == "recipe, 2026-11-19, 10 files", "the date is always visible; MUTATION L1 (no long form) fails here"
    assert "a_very_long" not in text


def test_the_long_form_starts_exactly_above_the_threshold():
    """Two files: the normal form of exactly LABEL_LONG_FORM_CHARS characters stays normal, one character more gives the long form (the ONE threshold, a named constant)."""
    base = "r: a.tsv (2026-11-28), "      # 22 characters
    for name_len in (sr.LABEL_LONG_FORM_CHARS - len(base) - len(" (2026-11-28)"), sr.LABEL_LONG_FORM_CHARS - len(base) - len(" (2026-11-28)") + 1):
        files = {"t1": _f("a.tsv"), "t2": _f("b" * name_len)}
        normal = f"r: a.tsv (2026-11-28), {'b' * name_len} (2026-11-28)"
        got = sr.default_label("r", files)
        if len(normal) <= sr.LABEL_LONG_FORM_CHARS:
            assert got == normal and len(normal) == sr.LABEL_LONG_FORM_CHARS
        else:
            assert got == "r, 2026-11-28, 2 files" and len(normal) == sr.LABEL_LONG_FORM_CHARS + 1      # MUTATION L2 (>= instead of >) fails here


def test_one_file_never_takes_the_long_form_and_a_long_file_name_is_cut_not_its_date():
    files = {"t": _f("x" * 300, "2026-11-28")}
    text = sr.default_label("recipe", files)
    assert len(text) == sr.LABEL_MAX and text.startswith("recipe: xxx") and text.endswith("... (2026-11-28)"), text      # the date stays; MUTATION L3 (cut the whole text) fails here
    assert "files" not in text
    huge_recipe = sr.default_label("R" * 300, {"t": _f("a.tsv")})
    assert len(huge_recipe) == sr.LABEL_MAX and huge_recipe.endswith("...")


def test_the_long_form_with_no_date_says_so_and_the_tooltip_holds_every_file(tmp_path):
    files = {f"t{i}": {"original_name": f"file_with_a_long_name_{i}.tsv"} for i in range(4)}
    assert sr.default_label("recipe name", files) == "recipe name, no date, 4 files"
    names = [f"file_{i}.tsv (2026-11-28)" for i in range(3)]
    tip = sr.label_tooltip(names)
    assert tip.splitlines() == names and sr.label_tooltip([]) == ""
