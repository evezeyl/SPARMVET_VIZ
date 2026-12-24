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


def test_a_new_register_gets_a_default_label_from_the_recipe_and_the_day_it_was_made(tmp_path):
    files = _files(tmp_path)
    reg = sr.new_register("cgmlst_demo", "r", files, recipe_name="cgMLST demo", now="2026-12-23T10:00:00+01:00")
    assert reg["label"] == "cgMLST demo (2026-12-23)", "recipe name and the day the session was made; no file name, no data file date (D-1707, D-1708)"
    assert "main.tsv" not in reg["label"]
    assert sr.new_register("cgmlst_demo", "r", files, now="2026-12-23T10:00:00+01:00")["label"] == "cgmlst_demo (2026-12-23)", "the recipe id when no name is given"
    assert sr.new_register("rec", "r", files, label="")["label"] == "", "a label the user left empty stays empty"
    assert sr.new_register("rec", "r", files, label="mine")["label"] == "mine"
    assert sr.new_register("rec", "r", files, label="mine", taken_labels=["mine"])["label"] == "mine", "a label the user gave is never changed by the app"


def test_the_date_of_the_label_is_the_day_made_not_the_date_of_a_data_file(tmp_path):
    files = _files(tmp_path)      # the files were just written: their date is today, the session is made on another day
    reg = sr.new_register("rec", "r", files, now="2030-05-05T23:59:59+01:00")
    assert reg["main_data"]["files"]["summary"]["date"] != "2030-05-05", "the data file has its own date"
    assert reg["label"] == "rec (2030-05-05)"      # MUTATION L1 (the file date) fails here


def test_the_long_form_and_its_threshold_are_gone():
    assert not hasattr(sr, "LABEL_LONG_FORM_CHARS")
    assert sr.default_label("recipe", "2026-12-23") == "recipe (2026-12-23)"


def test_labels_are_made_different_with_the_first_free_number():
    taken = ["recipe (2026-12-23)"]
    assert sr.default_label("recipe", "2026-12-23", taken) == "recipe (2026-12-23) (2)"
    taken.append("recipe (2026-12-23) (2)")
    assert sr.default_label("recipe", "2026-12-23", taken) == "recipe (2026-12-23) (3)"
    assert sr.default_label("recipe", "2026-12-24", taken) == "recipe (2026-12-24)", "another day: the same name is not taken"
    assert sr.default_label("other", "2026-12-23", taken) == "other (2026-12-23)", "another recipe name: not taken"
    # a gap left by a deleted session is filled by the next new one; an existing label is never renumbered
    assert sr.default_label("recipe", "2026-12-23", ["recipe (2026-12-23)", "recipe (2026-12-23) (3)"]) == "recipe (2026-12-23) (2)"


@pytest.mark.parametrize("typed,taken,want", [
    ("X (2)", ["X", "X (2)"], "X (3)"),                                  # continues "X": our counter
    ("X (3)", ["X (2)", "X (3)"], "X (4)"),                              # continues "X (2)"
    ("X (4)", ["X", "X (3)", "X (4)"], "X (2)"),                         # our counter; the next free number of the name
    ("X (3)", ["X", "X (3)"], "X (3) (2)"),                              # no "X (2)": it continues nothing, the typed name is kept whole
    ("X (2)", ["X (2)"], "X (2) (2)"),                                   # no "X"
    ("Trial (2019)", ["other"], "Trial (2019)"),                         # free: as typed
    ("Trial (2019)", ["Trial (2019)"], "Trial (2019) (2)"),
    ("Trial (2019)", ["Trial", "Trial (2019)"], "Trial (2019) (2)"),     # "Trial" alone does not make 2019 a counter
    ("X (1)", ["X", "X (1)"], "X (1) (2)"),                              # we never write " (1)"
    ("X (02)", ["X", "X (02)"], "X (02) (2)"),                           # nor a leading zero
])
def test_unique_label_counts_on_only_from_a_number_that_continues_a_row(typed, taken, want):
    assert sr.unique_label(typed, taken) == want


def test_unique_label_keeps_a_free_text_numbers_a_clash_and_leaves_an_empty_label():
    assert sr.unique_label("mine", ["other"]) == "mine"
    assert sr.unique_label("mine", ["mine"]) == "mine (2)"
    assert sr.unique_label("mine", ["mine", "mine (2)"]) == "mine (3)"
    assert sr.unique_label("", [""]) == ""


def test_a_long_recipe_name_is_cut_never_its_date_or_its_number():
    name = "R" * 300
    one = sr.default_label(name, "2026-12-23")
    assert len(one) == sr.LABEL_MAX and one.endswith("... (2026-12-23)")
    two = sr.default_label(name, "2026-12-23", [one])
    assert len(two) == sr.LABEL_MAX and two.endswith("... (2026-12-23) (2)") and two != one


def test_labels_under_lists_every_session_of_every_recipe_and_skips_a_broken_folder(tmp_path):
    files = _files(tmp_path)
    root = tmp_path / "sessions"
    for recipe in ("a", "b"):
        reg = sr.new_register(recipe, "r", files, now="2026-12-23T10:00:00+01:00")
        sr.write_register(root / reg["session_id"], reg)
    (root / "broken").mkdir()
    (root / "broken" / sr.REGISTER_FILE).write_text("not json")
    assert sorted(sr.labels_under(root)) == ["a (2026-12-23)", "b (2026-12-23)"]
    assert sr.labels_under(tmp_path / "missing") == []


def test_the_tooltip_holds_every_file_with_its_date():
    names = [f"file_{i}.tsv (2026-11-28)" for i in range(3)]
    tip = sr.label_tooltip(names)
    assert tip.splitlines() == names and sr.label_tooltip([]) == ""
