"""EXPORT-AS-SESSION, slice ES-3: the ONE reader of every import (`app/modules/session_import.py`; design page section 3, rows 1 to 12b).

A real export bundle is made by the real download generator, headless (`test_session_part_writer.export` on the recipe of `test_export_unread_tables.Wide`), and a real session zip by
`SessionManager.export_session_zip`. Each is changed in ONE place and imported into an EMPTY app folder.

What is proved (decisions: D-0950, D-0961, D-0971 to D-0973, D-0983, D-1290, D-1296, D-1298, D-1313, D-1317, D-1324, D-1325, D-1330):
- one test per refusal of rows 1 to 12b and of the fingerprint check (question 223, option A, PROVISIONAL): the first refusal is ONE plain line and NOTHING was written (no file under the app folder);
- the reader reads either zip (`expect=None`): the bundle and the session zip of the same session give the same stored session (same files, byte for byte);
- an old bundle is recognised and refused with its own line; a bundle with two sessions or none too;
- the round trip on an export with two audit steps: export, import into an empty app folder, restore the way Restore reads the session, export again: every `T3_data_<plot>.tsv` and every
  `*_audited.tsv` equals the file of the first zip (it replaces `test_audit_recipe_runs_alone`); the other computer's own data is different, so only the session's own copies can give the result;
- the event `imported` names the export and the hashes of its run record; the id log copy is restored; the audit log copy is restored and continued only when the zip holds one (ES-4);
- a failed write removes everything it made, and a failed replace puts the stored session back.

Mutation index (each seen failing, see tmpAI/reports/es3.md): MUTATION I1 the reader skips the fingerprint check; MUTATION I2 the reader skips row 9; MUTATION I3 the reader reads the whole zip (the results are
unpacked into the session); MUTATION I4 the duplicate check ignores the audit steps; MUTATION I5 no rollback; MUTATION I6 the id log copy is not restored.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_session_import_one_reader.py -q
"""
import hashlib
import io
import json
import zipfile
from pathlib import Path

import pytest
import yaml

from app.modules import recipe_copy, session_register as sr
from app.modules.app_root import app_folder
from app.modules.audit_log import EVENT_IMPORTED, AuditLog
from app.modules.session_import import imported_line, session_zip_layout
from app.modules.session_manager import LegacySessionError, SessionIdExists, SessionImportLimits, SessionImportRefused, SessionManager, SessionSameRegister, make_audit_step
from app.tests.register_seed import data_files, tiny_recipe_text
from app.tests.audit_export_harness import audit_kwargs
from app.tests.test_session_part_writer import export, make_session, step
from app.tests.listed_data import list_data
from app.tests.test_cache_chain import bump
from app.tests.test_export_unread_tables import Wide
from utils.id_log import log_path as id_log_path
from utils.table_keys import audit_steps_hash, clear_data_analysis_recipe_cache

BIG = SessionImportLimits(10**9, 10**10, "the test")
LEGACY_OR_REFUSED = (SessionImportRefused, LegacySessionError)


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


# ---- the zips of the tests -----------------------------------------------------------------------------------------------------------------------------------------------------------

def made(tmp_path, monkeypatch, nodes=None, saves=2):
    """`(bundle zip bytes, session zip bytes, session id, the exporting manager, world)`: one real session exported both ways."""
    world = Wide(tmp_path / "exporting")
    nodes = [step("T1:T")] if nodes is None else nodes
    manager, sid = make_session(world, nodes, saves=saves)
    session_zip = manager.export_session_zip(sid)      # made before the export: the export adds its own event to the register only after the bundle is made
    _members, yielded = export(world, monkeypatch, nodes, manager, sid)
    return yielded[0], session_zip, sid, manager, world


def names_of(data):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        return z.namelist()


def full_name(data, suffix):
    found = [n for n in names_of(data) if n.endswith(suffix)]
    if len(found) > 1:      # a name that is both an output file and a copy inside the session part: the output file (one folder down)
        found = [n for n in found if "/session/" not in n]
    assert len(found) == 1, (suffix, found)
    return found[0]


def rewrite(data, changes=None, extra=()):
    """The zip with the member `name` (exact, or the one that ends with it) replaced by bytes, or removed when the value is None; `extra`: (name, bytes) to add."""
    changes = dict(changes or {})
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(data)) as zin, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            key = next((k for k in changes if info.filename == k or info.filename.endswith("/" + k) or info.filename.endswith(k) and "/" not in k), None)
            if key is not None:
                if changes[key] is None:
                    continue
                zout.writestr(info, changes[key])
            else:
                zout.writestr(info, zin.read(info.filename))
        for name, content in extra:
            zout.writestr(name, content)
    return out.getvalue()


def edit_json(data, suffix, change):
    name = full_name(data, suffix)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        doc = json.loads(z.read(name))
    change(doc)
    return rewrite(data, {name: json.dumps(doc, indent=2).encode()})


def edit_member(data, suffix, change):
    name = full_name(data, suffix)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        content = z.read(name)
    return rewrite(data, {name: change(content)})


def save_name(data):
    saves = sorted(n for n in names_of(data) if "/audits/" in n and n.endswith(".json"))
    return saves[-1].split("/audits/", 1)[1]


def empty_app(tmp_path, label="importing"):
    return SessionManager(tmp_path / label)


def tree_of(manager):
    """Every file and folder under the whole app folder of the importing computer."""
    app = manager.root.parent
    return sorted(p.relative_to(app.parent).as_posix() for p in app.rglob("*")) if app.exists() else []


def assert_refused(manager, data, *fragments, on_exists=None, limits=BIG):
    """The import is refused with ONE plain line that holds every fragment, and NOTHING was written under the app folder."""
    before = tree_of(manager)
    with pytest.raises(LEGACY_OR_REFUSED) as err:
        manager.import_session_zip(data, limits=limits, on_exists=on_exists)
    text = str(err.value)
    for fragment in fragments:
        assert fragment in text, (fragment, text)
    assert "\n" not in text.strip().split("Suggestion")[0].strip(), "one plain line"
    assert tree_of(manager) == before, "nothing was written"
    return text


def sha(data):
    return hashlib.sha256(data).hexdigest()


# ---- each button takes only its own kind (D-1342) -----------------------------------------------------------------------------------------------------------------------------------

def test_each_button_takes_only_its_own_kind_and_the_other_is_refused_with_nothing_written(tmp_path, monkeypatch):
    bundle, session_zip, sid, _manager, _world = made(tmp_path, monkeypatch)
    for_bundle, for_session = empty_app(tmp_path, "kb"), empty_app(tmp_path, "ks")
    before_b, before_s = tree_of(for_bundle), tree_of(for_session)
    with pytest.raises(SessionImportRefused) as err:
        for_bundle.import_session_zip(session_zip, limits=BIG, expect="bundle")
    assert "session zip" in str(err.value) and "Session panel" in str(err.value) and "Import session" in str(err.value), str(err.value)
    with pytest.raises(SessionImportRefused) as err:
        for_session.import_session_zip(bundle, limits=BIG, expect="session")
    assert "reproducibility bundle" in str(err.value) and "Reproducibility bundle panel" in str(err.value) and "Import bundle" in str(err.value), str(err.value)
    assert tree_of(for_bundle) == before_b and tree_of(for_session) == before_s, "nothing was written"
    assert for_bundle.import_session_zip(bundle, limits=BIG, expect="bundle") == sid
    assert for_session.import_session_zip(session_zip, limits=BIG, expect="session") == sid


def test_an_unknown_expected_kind_is_a_bug_not_a_default(tmp_path, monkeypatch):
    bundle, *_ = made(tmp_path, monkeypatch)
    with pytest.raises(ValueError):
        empty_app(tmp_path, "kx").import_session_zip(bundle, limits=BIG, expect="either")


# ---- both zips are read by the reader ----------------------------------------------------------------------------------------------------------------------------------------------------------

def test_the_reader_reads_a_bundle_and_a_session_zip_and_stores_the_same_session(tmp_path, monkeypatch):
    bundle, session_zip, sid, _manager, _world = made(tmp_path, monkeypatch)
    from_bundle, from_session = empty_app(tmp_path, "a"), empty_app(tmp_path, "b")
    assert from_bundle.import_session_zip(bundle, limits=BIG) == sid
    assert from_session.import_session_zip(session_zip, limits=BIG) == sid

    def files(manager):
        folder = manager.root / sid
        return {p.relative_to(folder).as_posix(): p.read_bytes() for p in sorted(folder.rglob("*")) if p.is_file() and p.name != sr.REGISTER_FILE}

    assert files(from_bundle) == files(from_session), "the same files, byte for byte (the register differs by its event)"
    assert any(n.startswith("audits/") for n in files(from_bundle)) and any(n.startswith("data/") for n in files(from_bundle))
    for manager in (from_bundle, from_session):
        register = manager.read_register(sid)
        assert register["session_id"] == sid and register["events"][-1]["kind"] == "imported"


def test_the_import_reads_only_the_session_part_and_never_opens_the_session(tmp_path, monkeypatch):
    """C6 and D-0950. MUTATION I3 (the whole zip is unpacked) fails here."""
    bundle, _s, sid, _m, _w = made(tmp_path, monkeypatch)
    manager = empty_app(tmp_path)
    manager.import_session_zip(bundle, limits=BIG)
    stored = sorted(p.relative_to(manager.root / sid).as_posix() for p in (manager.root / sid).rglob("*") if p.is_file())
    assert not [n for n in stored if n.endswith((".tsv", ".png", ".svg", ".qmd", ".html", ".txt", "effective_run.yaml")) and not n.startswith("data/")], stored
    assert sorted(p.name for p in manager.root.iterdir()) == [sid, "index.json"] or sorted(p.name for p in manager.root.iterdir()) == [sid], "one session folder, no scratch left"
    assert "imported" in imported_line(manager, sid, sessions_offered=True).lower() or "Imported" in imported_line(manager, sid, sessions_offered=True)
    assert "press Restore" in imported_line(manager, sid, sessions_offered=True)


def test_the_event_imported_names_the_export_and_the_hashes_of_its_run_record(tmp_path, monkeypatch):
    bundle, session_zip, sid, _m, _w = made(tmp_path, monkeypatch)
    members = {n.split("/", 1)[1]: zipfile.ZipFile(io.BytesIO(bundle)).read(n) for n in names_of(bundle) if not n.endswith("/")}
    run = yaml.safe_load(members["effective_run.yaml"])
    manager = empty_app(tmp_path)
    manager.import_session_zip(bundle, limits=BIG)
    event = manager.read_register(sid)["events"][-1]
    assert event["kind"] == "imported" and event["from_session_id"] == sid
    assert event["from_export"] == names_of(bundle)[0].split("/")[0]
    assert event["export_run"] == {"effective_run_sha256": sha(members["effective_run.yaml"]), "recipe_sha256": run["data_analysis_recipe_sha256"],
                                   "data_batch_hash": run["data_batch_hash"], "audit_steps_sha256": run["audit_steps_sha256"]}
    other = empty_app(tmp_path, "other")
    other.import_session_zip(session_zip, limits=BIG)
    assert "from_export" not in other.read_register(sid)["events"][-1], "a session zip has no export"


def test_the_id_log_copy_is_restored_and_the_audit_log_copy_is_restored_not_stored_in_the_folder(tmp_path, monkeypatch):
    """D-0983 restored; the audit log copy is restored in the app folder and continued (test_session_import_audit_log.py, ES-4). MUTATION I6 (the id log is not restored) fails here."""
    world = Wide(tmp_path / "exporting")
    nodes = [step("T1:T")]
    manager, sid = make_session(world, nodes)
    idl = id_log_path(app_folder(world.root / "user", "id_logs"), sid)
    idl.parent.mkdir(parents=True, exist_ok=True)
    idl.write_text("checks: [one]\n", encoding="utf-8")
    _m, yielded = export(world, monkeypatch, nodes, manager, sid)
    for data in (yielded[0], manager.export_session_zip(sid)):
        importing = empty_app(tmp_path, f"imp{len(data)}")
        importing.import_session_zip(data, limits=BIG)
        restored = id_log_path(app_folder(importing.location_4, "id_logs"), sid)
        assert restored.read_text(encoding="utf-8") == "checks: [one]\n"
        inside = [p.name for p in (importing.root / sid).rglob("*") if p.is_file()]
        assert not any(n.endswith(".id_log.yaml") or n.endswith(".audit_log.jsonl") for n in inside), inside
        from app.modules.audit_log import AuditLog, EVENT_IMPORTED, log_path as audit_log_path
        records = AuditLog(audit_log_path(app_folder(importing.location_4, "audit_logs"), sid)).read()      # the export wrote a log; it is restored and continued (ES-4)
        assert records and records[-1]["event"] == EVENT_IMPORTED


# ---- row 1: the file ------------------------------------------------------------------------------------------------------------------------------------------------------------------

def test_row_1_a_file_that_is_not_a_zip(tmp_path):
    assert_refused(empty_app(tmp_path), b"this is not a zip", "not a readable zip")


def test_row_1_a_zip_over_the_size_limit_names_the_kind_of_zip(tmp_path, monkeypatch):
    bundle, session_zip, *_ = made(tmp_path, monkeypatch)
    small = SessionImportLimits(2000, 10**9, "the test")
    assert_refused(empty_app(tmp_path, "a"), bundle, "imported bundle zip", limits=small)
    assert_refused(empty_app(tmp_path, "b"), session_zip, "imported session zip", limits=small)
    tiny_unpacked = SessionImportLimits(10**9, 1000, "the test")
    assert_refused(empty_app(tmp_path, "c"), bundle, "would unpack to", limits=tiny_unpacked)


@pytest.mark.parametrize("bad", ["../escape.txt", "/abs/escape.txt", "C:/escape.txt", "x\\y.txt"])
def test_row_1_an_unsafe_member_name_in_a_bundle_or_a_session_zip(tmp_path, monkeypatch, bad):
    bundle, session_zip, *_ = made(tmp_path, monkeypatch)
    for kind, data in (("bundle", bundle), ("session", session_zip)):
        text = assert_refused(empty_app(tmp_path, kind), rewrite(data, extra=[(bad, b"x")]), "nothing was written")
        assert bad in text


def test_row_1_a_link_member(tmp_path, monkeypatch):
    bundle, *_ = made(tmp_path, monkeypatch)
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(bundle)) as zin, zipfile.ZipFile(out, "w") as zout:
        for info in zin.infolist():
            zout.writestr(info, zin.read(info.filename))
        link = zipfile.ZipInfo(f"{names_of(bundle)[0].split('/')[0]}/link")
        link.external_attr = 0o120777 << 16
        zout.writestr(link, "target")
    assert_refused(empty_app(tmp_path), out.getvalue(), "a link or a special file")


# ---- rows 2 and 2b: one session folder ----------------------------------------------------------------------------------------------------------------------------------------

def test_row_2_a_zip_with_no_session(tmp_path):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.writestr("export/effective_run.yaml", "a: 1\n")
        z.writestr("export/T1.tsv", "a\n1\n")
    assert_refused(empty_app(tmp_path), out.getvalue(), "holds no session", "nothing was written")


def test_row_2_a_bundle_with_two_sessions(tmp_path, monkeypatch):
    bundle, _s, sid, *_ = made(tmp_path, monkeypatch)
    top = names_of(bundle)[0].split("/")[0]
    register = zipfile.ZipFile(io.BytesIO(bundle)).read(f"{top}/session/{sid}/session.json")
    two = rewrite(bundle, extra=[(f"{top}/session/s_other/session.json", register)])
    assert_refused(empty_app(tmp_path), two, "2 sessions")


def test_row_2b_an_old_bundle_is_recognised_and_refused_not_read(tmp_path):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.writestr("20261101_120000_old/effective_run.yaml", "a: 1\n")
        z.writestr("20261101_120000_old/data_analysis_recipes_reproducibility/tiny.yaml", "id: tiny\n")
        z.writestr("20261101_120000_old/data_reproducibility/T.tsv", "a\n1\n")
    text = assert_refused(empty_app(tmp_path), out.getvalue(), "older version of the app", "reproducibility recipe, not a session", "cannot be imported")
    assert "holds no session" not in text, "its own line, not the line of row 2"


# ---- rows 3 to 8: the session folder ------------------------------------------------------------------------------------------------------------------------------------------

def test_row_3_a_register_or_a_save_with_another_format_number(tmp_path, monkeypatch):
    bundle, session_zip, *_ = made(tmp_path, monkeypatch)
    for kind, data in (("bundle", bundle), ("session", session_zip)):
        assert_refused(empty_app(tmp_path, f"r{kind}"), edit_json(data, "session.json", lambda d: d.update(schema_version=1)), "older version of the app")
        assert_refused(empty_app(tmp_path, f"s{kind}"), edit_json(data, "/audits/" + save_name(data), lambda d: d.update(schema_version=1)), "older version of the app")


def test_row_3_a_save_with_a_step_the_app_cannot_apply_is_refused_in_both_zips_and_nothing_is_written(tmp_path, monkeypatch):
    """A step of a type the app does not know is refused where the files are read (it replaces the audit-record checks of the old bundle importer)."""
    bundle, session_zip, *_ = made(tmp_path, monkeypatch)
    for kind, data in (("bundle", bundle), ("session", session_zip)):
        def add_unknown(doc):
            doc["audit_pipeline"].append({"id": "n9", "node_type": "mystery_step", "params": {"column": "a"}, "place": "T3:p", "reason": "r", "created_at": "2026-12-14"})
        bad = data
        for name in [n for n in names_of(data) if "/audits/" in n and n.endswith(".json")]:
            bad = edit_json(bad, name, add_unknown)
        text = assert_refused(empty_app(tmp_path, kind), bad, "a kind of step this app does not know", "Nothing was imported")
        _assert_way_out_of(kind, text)


def _assert_way_out_of(kind, text):
    """The way out fits what was imported: nothing is stored, so nothing is deleted; only a bundle holds audit_steps.yaml."""
    assert "new session from the template" in text and "Delete" not in text and "delete" not in text and "Rename" not in text, (kind, text)
    assert ("audit_steps.yaml" in text) == (kind == "bundle"), (kind, text)


def test_row_3_keys_from_before_the_rename_get_the_way_out_of_what_was_imported(tmp_path, monkeypatch):
    bundle, session_zip, *_ = made(tmp_path, monkeypatch)
    for kind, data in (("bundle", bundle), ("session", session_zip)):
        old = edit_json(data, "session.json", lambda d: d.update(manifest_id="x"))  # audit:allow-old-word
        text = assert_refused(empty_app(tmp_path, kind), old, "configuration rename", "'manifest_id' is now", "Nothing was imported")  # audit:allow-old-word
        _assert_way_out_of(kind, text)


def test_row_4_a_session_made_with_other_software(tmp_path, monkeypatch):
    bundle, session_zip, *_ = made(tmp_path, monkeypatch)
    for kind, data in (("bundle", bundle), ("session", session_zip)):
        def other(doc):
            doc["versions"] = {**doc["versions"], "polars": "0.0.1"}
        bad = edit_json(data, "session.json", other)
        for name in [n for n in names_of(data) if "/audits/" in n and n.endswith(".json")]:
            bad = edit_json(bad, name, other)
        assert_refused(empty_app(tmp_path, kind), bad, "polars version 0.0.1")


def test_row_5_the_folder_name_is_not_the_session_id_inside(tmp_path, monkeypatch):
    bundle, session_zip, *_ = made(tmp_path, monkeypatch)
    for kind, data in (("bundle", bundle), ("session", session_zip)):
        assert_refused(empty_app(tmp_path, kind), edit_json(data, "session.json", lambda d: d.update(session_id="s_other")), "The two must be the same")


def test_row_5_a_stored_session_that_would_look_the_same_on_the_screen(tmp_path, monkeypatch):
    _b, session_zip, sid, *_ = made(tmp_path, monkeypatch)
    manager = empty_app(tmp_path)
    (manager.root / sid.replace("_", ":", 1)).mkdir(parents=True)
    assert_refused(manager, session_zip, "would look the same on the screen")


def test_row_6_a_copy_the_register_names_is_missing_or_changed(tmp_path, monkeypatch):
    bundle, session_zip, sid, *_ = made(tmp_path, monkeypatch)
    for kind, data in (("bundle", bundle), ("session", session_zip)):
        data_member = next(n for n in names_of(data) if "/data/" in n and n.endswith(".tsv"))
        assert_refused(empty_app(tmp_path, f"gone{kind}"), rewrite(data, {data_member: None}), "does not hold")
        assert_refused(empty_app(tmp_path, f"changed{kind}"), rewrite(data, {data_member: b"changed\n1\n"}), "is not the file the session recorded")
        recipe_member = next(n for n in names_of(data) if n.endswith("tiny.yaml"))
        assert_refused(empty_app(tmp_path, f"recipe{kind}"), rewrite(data, {recipe_member: b"id: tiny\n"}), "is not the file the session recorded")


def test_row_7_audit_steps_that_do_not_match_their_checksum_or_have_none(tmp_path, monkeypatch):
    bundle, session_zip, *_ = made(tmp_path, monkeypatch)
    for kind, data in (("bundle", bundle), ("session", session_zip)):
        def reason(doc):
            doc["audit_pipeline"][0]["reason"] = "changed by hand"
        assert_refused(empty_app(tmp_path, f"a{kind}"), edit_json(data, "/audits/" + save_name(data), reason), "do not match their recorded checksum", "do not edit the files")
        assert_refused(empty_app(tmp_path, f"b{kind}"), edit_json(data, "/audits/" + save_name(data), lambda d: d.pop("audit_steps_sha256")), "does not record a checksum of its audit steps")
        assert_refused(empty_app(tmp_path, f"c{kind}"), edit_json(data, "/audits/" + save_name(data), lambda d: d.update(audit_steps_sha256="")), "does not record a checksum of its audit steps")


def test_row_8_a_save_made_on_another_recipe_copy_or_on_other_data(tmp_path, monkeypatch):
    bundle, session_zip, *_ = made(tmp_path, monkeypatch)
    for kind, data in (("bundle", bundle), ("session", session_zip)):
        assert_refused(empty_app(tmp_path, f"r{kind}"), edit_json(data, "/audits/" + save_name(data), lambda d: d.update(data_analysis_recipe_sha256="0" * 64)), "another recipe copy")
        assert_refused(empty_app(tmp_path, f"d{kind}"), edit_json(data, "/audits/" + save_name(data), lambda d: d.update(main_data_hash="f" * 64)), "other data")


def copy_changed(data, change):
    """The zip whose recipe copy is `change(text)` with the register and the saves made to agree with it, so that only the content of the copy is judged."""
    name = full_name(data, "tiny.yaml")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        text = z.read(name).decode("utf-8")
    new = change(text)
    flat = recipe_copy.FlatCopy("tiny", new)

    def register(doc):
        doc["recipe_copy"]["content_sha256"] = flat.content_sha256
        doc["recipe_copy"]["file_sha256"] = flat.file_sha256
        doc["recipe_copy"]["sha256"] = flat.sha256
        doc["data_analysis_recipe_sha256"] = flat.sha256

    changed = rewrite(edit_json(data, "session.json", register), {name: new.encode("utf-8")})
    for save in [n for n in names_of(changed) if "/audits/" in n and n.endswith(".json")]:
        changed = edit_json(changed, save, lambda d: d.update(data_analysis_recipe_sha256=flat.sha256))
    return changed


# ---- rows 10 and 11: the recipe copy ------------------------------------------------------------------------------------------------------------------------------------------

def test_row_10_a_recipe_copy_that_holds_audit_steps_is_not_an_original(tmp_path, monkeypatch):
    _b, session_zip, *_ = made(tmp_path, monkeypatch)
    def mark(text):      # the copy is the author's text (item 667): the key is put in as data, not by a change of its letters
        doc = yaml.safe_load(text)
        doc.setdefault("info", {})["audit_of"] = "tiny_original"
        return yaml.safe_dump(doc, sort_keys=False)

    audited = copy_changed(session_zip, mark)
    assert_refused(empty_app(tmp_path), audited, "holds audit steps written into it", "kept apart, in audits/")


def test_row_11_a_recipe_copy_that_HOME_cannot_load(tmp_path, monkeypatch):
    _b, session_zip, *_ = made(tmp_path, monkeypatch)
    broken = copy_changed(session_zip, lambda text: text.replace("data_engine: python-polars", "data_engine: no-such-engine"))
    text = assert_refused(empty_app(tmp_path), broken, "nothing was written")
    assert "no-such-engine" in text or "engine" in text


def test_the_recipe_check_with_the_profile_audit_is_run_on_the_copy(tmp_path, monkeypatch):
    """D-1313, through the one reader (bundle and session zip alike)."""
    bundle, session_zip, *_ = made(tmp_path, monkeypatch)
    for kind, data in (("bundle", bundle), ("session", session_zip)):
        removed_key = copy_changed(data, lambda text: text + "audit_steps: []\n")
        assert_refused(empty_app(tmp_path, kind), removed_key, "does not pass the recipe check")


# ---- row 9 and the fingerprints: a bundle -------------------------------------------------------------------------------------------------------------------------------------

def edit_run(data, change):
    return edit_member(data, "effective_run.yaml", lambda raw: yaml.safe_dump((lambda d: (change(d), d)[1])(yaml.safe_load(raw)), sort_keys=False).encode())


def test_row_9_the_session_is_not_the_one_the_results_were_made_from(tmp_path, monkeypatch):
    """MUTATION I2 (row 9 skipped) fails here."""
    bundle, session_zip, *_ = made(tmp_path, monkeypatch)
    assert_refused(empty_app(tmp_path, "d"), edit_run(bundle, lambda r: r["session"].update(main_data_hash="0" * 64)), "not the one its results were made from", "data differs from effective_run.yaml")
    assert_refused(empty_app(tmp_path, "r"), edit_run(bundle, lambda r: r["session"].update(recipe_sha256="0" * 64)), "recipe differs from effective_run.yaml")
    assert_refused(empty_app(tmp_path, "s"), edit_run(bundle, lambda r: r.update(audit_steps_sha256="0" * 64)), "audit steps differs from effective_run.yaml")
    empty_app(tmp_path, "ok").import_session_zip(bundle, limits=BIG)      # the control: the untouched export is imported
    empty_app(tmp_path, "ok2").import_session_zip(session_zip, limits=BIG)      # a session zip has no run record to compare


def test_a_bundle_with_no_run_record_is_refused(tmp_path, monkeypatch):
    bundle, *_ = made(tmp_path, monkeypatch)
    assert_refused(empty_app(tmp_path), rewrite(bundle, {"effective_run.yaml": None}), "holds no effective_run.yaml")


@pytest.mark.parametrize("member", ["README.txt", "report.qmd", "audit_steps.yaml", "audit_log.jsonl"])
def test_the_fingerprint_of_an_output_file_that_does_not_match_refuses_the_import_and_names_the_file(tmp_path, monkeypatch, member):
    """Question 223 (OPEN), option A built (PROVISIONAL). MUTATION I1 (the fingerprint check skipped) fails here."""
    bundle, *_ = made(tmp_path, monkeypatch, nodes=[step("T1:T"), step("T1:C", reason="drop s2", value="B")])
    changed = edit_member(bundle, member, lambda raw: raw + b"\nchanged by hand\n")
    assert_refused(empty_app(tmp_path), changed, f"the file {member} of this export does not match its fingerprint")


def test_the_fingerprint_of_a_table_and_of_a_plot_file_too(tmp_path, monkeypatch):
    bundle, *_ = made(tmp_path, monkeypatch, nodes=[step("T1:T"), step("T1:C", reason="drop s2", value="B")])
    table = next(n.split("/", 1)[1] for n in names_of(bundle) if n.endswith(".tsv") and "/session/" not in n)
    assert_refused(empty_app(tmp_path, "t"), edit_member(bundle, table, lambda raw: raw + b"x\n"), f"the file {table}")
    plot = next(n.split("/", 1)[1] for n in names_of(bundle) if n.endswith((".png", ".svg")))
    assert_refused(empty_app(tmp_path, "p"), edit_member(bundle, plot, lambda raw: raw + b" "), f"the file {plot}")


def test_a_recorded_file_that_is_missing_and_a_run_record_without_fingerprints_are_refused(tmp_path, monkeypatch):
    bundle, *_ = made(tmp_path, monkeypatch)
    assert_refused(empty_app(tmp_path, "m"), rewrite(bundle, {"README.txt": None}), "the file README.txt of this export is missing")
    assert_refused(empty_app(tmp_path, "f"), edit_run(bundle, lambda r: r.pop("fingerprints")), "records no fingerprints")


def test_a_fingerprint_of_a_session_file_is_checked_too(tmp_path, monkeypatch):
    """A file of the session part changed AND its fingerprint left as it was: refused by the first check that sees it (the data copy is checked by its recorded hash, row 6)."""
    bundle, *_ = made(tmp_path, monkeypatch)
    log = next(n for n in names_of(bundle) if n.endswith(".audit_log.jsonl"))
    changed = rewrite(bundle, {log: b"{}\n"})
    assert_refused(empty_app(tmp_path), changed, "does not match its fingerprint", "the file session/s_")


# ---- rows 12 and 12b: duplicates ---------------------------------------------------------------------------------------------------------------------------------------------

def test_row_12_the_same_recipe_data_and_audit_steps_is_a_duplicate_and_names_the_stored_session(tmp_path, monkeypatch):
    bundle, session_zip, sid, *_ = made(tmp_path, monkeypatch)
    for data in (bundle, session_zip):
        manager = empty_app(tmp_path, f"m{len(data)}")
        manager.import_session_zip(data, limits=BIG)
        before = tree_of(manager)
        with pytest.raises(SessionSameRegister) as err:
            manager.import_session_zip(data, limits=BIG)
        assert "already have a session for this template on this data with the same audit steps" in err.value.text and err.value.stored_session_id == sid
        assert tree_of(manager) == before, "nothing was written"


def test_row_12b_the_same_recipe_and_data_with_other_audit_steps_can_be_kept_both(tmp_path, monkeypatch):
    """D-1325. MUTATION I4 (the audit steps are not compared) fails here: the second zip would be refused as a duplicate."""
    world = Wide(tmp_path / "exporting")
    first = [step("T1:T")]
    manager, sid = make_session(world, first)
    zip_one = manager.export_session_zip(sid)
    manager.write_t3_ghost(sid, first + [step("T1:C", reason="drop s2", value="B")], {})
    zip_two = manager.export_session_zip(sid)
    importing = empty_app(tmp_path)
    assert importing.import_session_zip(zip_one, limits=BIG) == sid
    with pytest.raises(SessionIdExists):      # the same id with other content: the user is asked (replace, keep both, cancel)
        importing.import_session_zip(zip_two, limits=BIG)
    kept = importing.import_session_zip(zip_two, limits=BIG, on_exists="keep_both")
    assert kept != sid and kept.startswith(f"{sid}_imported_")
    assert {r["session_id"] for r in (importing.read_register(sid), importing.read_register(kept))} == {sid, kept}
    assert len(importing.list_t3_ghosts(sid)[0]["audit_pipeline"]) == 1 and len(importing.list_t3_ghosts(kept)[0]["audit_pipeline"]) == 2
    with pytest.raises(SessionSameRegister):      # the kept copy holds exactly these steps now: a third copy of them is a duplicate
        importing.import_session_zip(zip_two, limits=BIG, on_exists="replace")
    other = empty_app(tmp_path, "second")
    other.import_session_zip(zip_one, limits=BIG)
    assert other.import_session_zip(zip_two, limits=BIG, on_exists="replace") == sid
    assert len(other.list_t3_ghosts(sid)[0]["audit_pipeline"]) == 2


def test_row_12b_other_audit_steps_under_another_id_are_stored_without_a_question(tmp_path, monkeypatch):
    world = Wide(tmp_path / "exporting")
    first = [step("T1:T")]
    manager, sid = make_session(world, first)
    zip_one = manager.export_session_zip(sid)
    manager.write_t3_ghost(sid, first + [step("T1:C", reason="drop s2", value="B")], {})
    zip_two = manager.export_session_zip(sid)
    other_id = sid + "x"
    renamed = _rename_session(zip_two, sid, other_id)
    importing = empty_app(tmp_path)
    importing.import_session_zip(zip_one, limits=BIG)
    assert importing.import_session_zip(renamed, limits=BIG) == other_id


def _rename_session(data, old, new):
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(data)) as zin, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            content = zin.read(info.filename)
            if info.filename.endswith(".json"):
                doc = json.loads(content)
                if doc.get("session_id") == old:
                    doc["session_id"] = new
                content = json.dumps(doc, indent=2).encode()
            zout.writestr(info.filename.replace(old, new), content)
    return out.getvalue()


# ---- all or nothing ---------------------------------------------------------------------------------------------------------------------------------------------------------------

def test_a_failure_while_writing_removes_everything_that_was_made(tmp_path, monkeypatch):
    """MUTATION I5 (no rollback) fails here. The id log folder cannot be made: a FILE stands where it must be."""
    world = Wide(tmp_path / "exporting")
    nodes = [step("T1:T")]
    manager, sid = make_session(world, nodes)
    idl = id_log_path(app_folder(world.root / "user", "id_logs"), sid)
    idl.parent.mkdir(parents=True, exist_ok=True)
    idl.write_text("checks: []\n", encoding="utf-8")
    data = manager.export_session_zip(sid)
    importing = empty_app(tmp_path)
    blocked = app_folder(importing.location_4, "id_logs")
    blocked.parent.mkdir(parents=True, exist_ok=True)
    blocked.write_text("a file where the folder of the id logs must be")
    before = tree_of(importing)
    with pytest.raises(OSError):
        importing.import_session_zip(data, limits=BIG)
    assert tree_of(importing) == before, "the session folder that was moved in is removed again, and no scratch folder is left"


def test_a_failed_replace_puts_the_stored_session_back(tmp_path, monkeypatch):
    world = Wide(tmp_path / "exporting")
    first = [step("T1:T")]
    manager, sid = make_session(world, first)
    idl = id_log_path(app_folder(world.root / "user", "id_logs"), sid)
    idl.parent.mkdir(parents=True, exist_ok=True)
    idl.write_text("checks: []\n", encoding="utf-8")
    zip_one = manager.export_session_zip(sid)
    manager.write_t3_ghost(sid, first + [step("T1:C", reason="drop s2", value="B")], {})
    zip_two = manager.export_session_zip(sid)
    importing = empty_app(tmp_path)
    importing.import_session_zip(zip_one, limits=BIG)
    stored = {p.relative_to(importing.root).as_posix(): p.read_bytes() for p in sorted(importing.root.rglob("*")) if p.is_file()}
    logs = app_folder(importing.location_4, "id_logs")
    for p in logs.iterdir():
        p.unlink()
    logs.rmdir()
    logs.write_text("a file where the folder of the id logs must be")
    with pytest.raises(OSError):
        importing.import_session_zip(zip_two, limits=BIG, on_exists="replace")
    assert {p.relative_to(importing.root).as_posix(): p.read_bytes() for p in sorted(importing.root.rglob("*")) if p.is_file()} == stored, "the stored session is as it was"
    assert not [p for p in importing.root.iterdir() if p.name.startswith(".")], "no scratch or backup folder is left"


# ---- the layout finder -------------------------------------------------------------------------------------------------------------------------------------------------------------

def test_the_layout_of_each_zip(tmp_path, monkeypatch):
    bundle, session_zip, sid, *_ = made(tmp_path, monkeypatch)
    top = names_of(bundle)[0].split("/")[0]
    layout = session_zip_layout([n for n in names_of(bundle) if not n.endswith("/")])
    assert (layout.kind, layout.session_id, layout.prefix) == ("bundle", sid, f"{top}/session/{sid}/")
    layout = session_zip_layout([n for n in names_of(session_zip) if not n.endswith("/")])
    assert (layout.kind, layout.session_id, layout.prefix) == ("session", sid, f"{sid}/")
    assert session_zip_layout(["a/b.txt"]) is None


# ---- the round trip -----------------------------------------------------------------------------------------------------------------------------------------------------------------

def restored_export(world, manager, sid, nodes, monkeypatch):
    """The export a Restore of the stored session `sid` gives on the importing computer: the view reads the session's OWN files and copy of the recipe (as `session_handlers` sets them),
    with the audit steps of the newest save."""
    from app.modules.session_data import session_files_of_register
    register = manager.read_register(sid)
    folder = manager.folder_of(sid)
    saves = manager.list_t3_ghosts(sid)
    assert saves or not nodes, "the import brought the saves"
    wanted = session_files_of_register(register, folder, saves[0].get("metadata_version") if saves else None)
    copy = recipe_copy.read_kept(folder, sr.copy_record(register))
    run = recipe_copy.run_on_session(folder, copy, sr.copy_record(register), sid)
    world.orch.set_session_files("tiny", wanted)
    world.orch.set_recipe_run("tiny", run)
    steps = saves[0]["audit_pipeline"] if saves else []
    return export(world, monkeypatch, steps, manager, sid, overrides=saves[0].get("plot_overrides") if saves else None)[0]


def test_the_round_trip_export_import_restore_gives_the_same_audited_tables(tmp_path, monkeypatch):
    """The audit steps of an export come back on an empty app folder of another computer and rebuild the very tables of the first zip (it replaces `test_audit_recipe_runs_alone`).
    The other computer's own data file is different on purpose: only the session's own copies can give the result. Two steps, in two saves (the second save is the newest)."""
    world = Wide(tmp_path / "first")
    t1, t3 = step("T1:T"), step("T1:C", reason="drop s2", value="B")
    manager, sid = make_session(world, [t1], saves=1)
    manager.write_t3_ghost(sid, [t1, t3], {})
    first_members, yielded = export(world, monkeypatch, [t1, t3], manager, sid)
    audited = sorted(n for n in first_members if n.endswith("_audited.tsv"))
    assert any(n.endswith("C/T1_audited.tsv") for n in audited) and any(n.endswith("T/T1_audited.tsv") for n in audited), audited
    originals = {n: first_members[n] for n in first_members if n.endswith("T1.tsv")}
    assert first_members[next(n for n in audited if n.endswith("T1_audited.tsv"))] != originals[next(n for n in originals)], "the audit really changed a table"

    second_world = Wide(tmp_path / "second")
    (second_world.data_dir / "T.tsv").write_text("sample_id\tgroup\nz1\tZ\nz2\tZ\n")      # the other computer's own file for this table: not the data of the session
    importing = SessionManager(second_world.root / "user")
    assert importing.import_session_zip(yielded[0], limits=BIG) == sid
    rebuilt = restored_export(second_world, importing, sid, [t1, t3], monkeypatch)
    for name in audited:
        assert rebuilt[name] == first_members[name], f"{name} is the file of the first zip"
    assert {n for n in rebuilt if n.endswith("_audited.tsv")} == {n for n in first_members if n.endswith("_audited.tsv")}
    control = yaml.safe_load(first_members["effective_run.yaml"]), yaml.safe_load(rebuilt["effective_run.yaml"])
    assert control[0]["audit_steps_sha256"] == control[1]["audit_steps_sha256"] and control[0]["data_batch_hash"] == control[1]["data_batch_hash"]


class TwoPlots(Wide):
    """Wide with a second plot `q` that reads the same join C as `p`: a step written for `p` alone must not reach `q`."""

    def write_data_analysis_recipe(self, **kw) -> None:
        super().write_data_analysis_recipe(**kw)
        entry = self.data_analysis_recipes_dir / "tiny.yaml"
        entry.write_text(entry.read_text().rstrip("\n") + """
      q:
        ui_label: Q
        from: C
        mapping: {x: group}
        layers:
          - name: plotnine_geom_bar
            params: {}
""")
        bump(entry)


def test_the_round_trip_of_a_step_for_one_plot_gives_the_same_audited_plot_and_leaves_the_other_plot(tmp_path, monkeypatch):
    """A step written for the plot `p` alone (at the join C that `q` reads too) is made a place of its own in the audit copy (D-1612, D-1614). Exported, imported on an empty app folder
    and exported again from the restored session, the same audited table of `p` comes back (same bytes), and no audited file stands for `q` or for the shared C (the step never reached them)."""
    world = TwoPlots(tmp_path / "first")
    node = step("T1:C", reason="drop group B for p only", value="B")
    node["for_plot"] = "p"
    manager, sid = make_session(world, [node], saves=1)
    first_members, yielded = export(world, monkeypatch, [node], manager, sid)
    audited = sorted(n for n in first_members if n.endswith("_audited.tsv"))
    assert audited and not any(n.endswith("C/T1_audited.tsv") for n in audited), "the shared table C is not changed: the step is for p only"
    assert any("audit_for_p" in n for n in audited), audited
    assert not any("audit_for_q" in n for n in first_members), "nothing is made for q"
    assert "drop group B for p only" in first_members["audit_steps.yaml"].decode()

    second_world = TwoPlots(tmp_path / "second")
    (second_world.data_dir / "T.tsv").write_text("sample_id\tgroup\nz1\tZ\nz2\tZ\n")      # the other computer's own file: only the session's own copies can give the result
    importing = SessionManager(second_world.root / "user")
    assert importing.import_session_zip(yielded[0], limits=BIG) == sid
    rebuilt = restored_export(second_world, importing, sid, [node], monkeypatch)
    assert {n for n in rebuilt if n.endswith("_audited.tsv")} == set(audited)
    for name in audited:
        assert rebuilt[name] == first_members[name], f"{name} is the file of the first zip"


def test_the_round_trip_through_a_session_zip_gives_the_same_tables_too(tmp_path, monkeypatch):
    world = Wide(tmp_path / "first")
    t1 = step("T1:T")
    manager, sid = make_session(world, [t1], saves=1)
    first_members, _y = export(world, monkeypatch, [t1], manager, sid)
    session_zip = manager.export_session_zip(sid)
    second_world = Wide(tmp_path / "second")
    (second_world.data_dir / "T.tsv").write_text("sample_id\tgroup\nz1\tZ\n")
    importing = SessionManager(second_world.root / "user")
    importing.import_session_zip(session_zip, limits=BIG)
    rebuilt = restored_export(second_world, importing, sid, [t1], monkeypatch)
    for name in [n for n in first_members if n.endswith("_audited.tsv")]:
        assert rebuilt[name] == first_members[name], name


def test_an_edit_of_the_audit_steps_in_a_save_is_never_applied(tmp_path, monkeypatch):
    """The checksum covers the steps and the Reshuffle pins (D-1330): a pin changed by hand is refused like a step."""
    bundle, session_zip, *_ = made(tmp_path, monkeypatch)
    for kind, data in (("bundle", bundle), ("session", session_zip)):
        assert_refused(empty_app(tmp_path, kind), edit_json(data, "/audits/" + save_name(data), lambda d: d.update(plot_overrides={"p": {"random_state": 9}})), "do not match their recorded checksum")
        assert audit_steps_hash([], {"p": {"random_state": 9}}) != audit_steps_hash([], {})


def test_a_recipe_record_that_names_another_content_than_the_copy_says_is_refused(tmp_path, monkeypatch):
    """Item 667: the file hash and the hash of what the recipe says are two; the import judges both, as the read of a kept copy does."""
    _b, session_zip, *_ = made(tmp_path, monkeypatch)
    other = edit_json(session_zip, "session.json", lambda d: d["recipe_copy"].update(content_sha256="0" * 64))
    assert_refused(empty_app(tmp_path), other, "not the recipe its record names")


def made_with_the_clock_set_back(tmp_path, monkeypatch):
    """A session of two saves with other steps, the earlier one stamped LATER (the computer's clock was set back between them). `(bundle, session zip, id, exporting manager)`."""
    from utils import timestamps
    world = Wide(tmp_path / "exporting")
    first, last = step("T1:T"), {**step("T1:T"), "reason": "a second decision"}
    with monkeypatch.context() as clock:
        clock.setattr(timestamps, "now_iso", lambda: "2099-01-01T00:00:00+00:00")
        manager, sid = make_session(world, [first])
    manager.write_t3_ghost(sid, [last], {})
    session_zip = manager.export_session_zip(sid)
    _members, yielded = export(world, monkeypatch, [last], manager, sid)
    return yielded[0], session_zip, sid, manager


def test_the_newest_save_is_the_one_restore_reads_whatever_the_clock_said(tmp_path, monkeypatch):
    """D-2112: a genuine export is neither broken nor different, so it is not refused. The newest save is the last one the register names (as Restore reads it), not the latest time."""
    bundle, session_zip, sid, _manager = made_with_the_clock_set_back(tmp_path, monkeypatch)
    for kind, data in (("bundle", bundle), ("session", session_zip)):
        assert empty_app(tmp_path, kind).import_session_zip(data, limits=BIG) == sid


def test_the_duplicate_rule_compares_the_save_restore_reads_whatever_the_clock_said(tmp_path, monkeypatch):
    _bundle, session_zip, _sid, manager = made_with_the_clock_set_back(tmp_path, monkeypatch)
    before = tree_of(manager)
    with pytest.raises(SessionSameRegister):
        manager.import_session_zip(session_zip, limits=BIG)
    assert tree_of(manager) == before


@pytest.mark.parametrize("change, fragment", [
    (lambda d: d["recipe_copy"].update(sha256="0" * 64), "not the recipe its record names"),
    (lambda d: d["recipe_copy"].update(recipe_id="another"), "not the recipe its record names"),
    (lambda d: d.pop("recipe_copy"), "no copy of its template"),
    (lambda d: d["main_data"].update(data_hash="0" * 64), "record of its data"),
    (lambda d: d["main_data"].pop("data_hash"), "record of its data"),
], ids=["recipe hash", "recipe id", "no recipe copy", "data hash", "no data hash"])
def test_a_register_that_restore_would_always_refuse_is_refused_at_import(tmp_path, monkeypatch, change, fragment):
    """D-2112: an import refuses what is broken; it does not store a session that can never be restored. (A session with no save: nothing else would notice.)"""
    _b, session_zip, *_ = made(tmp_path, monkeypatch, saves=0)
    assert_refused(empty_app(tmp_path), edit_json(session_zip, "session.json", change), fragment)


# ---- what an import only shows (D-2112) -----------------------------------------------------------------------------------------------------------------------------------------------

NO_LOG_SENTENCE = "The zip holds no audit log, so the history of who did what before is not there."


def line_after(tmp_path, data, label="importing"):
    manager = empty_app(tmp_path, label)
    return imported_line(manager, manager.import_session_zip(data, limits=BIG), sessions_offered=True), manager


def test_a_session_zip_without_an_audit_log_says_so_in_the_line_of_the_import(tmp_path, monkeypatch):
    _bundle, session_zip, sid, _manager, _world = made(tmp_path, monkeypatch)
    line, _ = line_after(tmp_path, session_zip)
    assert line.endswith("press Restore. " + NO_LOG_SENTENCE), line
    log = (sid + "/" + sid + ".audit_log.jsonl", _chain_of_one(tmp_path))
    line, _ = line_after(tmp_path, rewrite(session_zip, extra=[log]), "with_log")
    assert "audit log" not in line, line


@pytest.mark.parametrize("saves", [0, 1], ids=["never_saved", "saved_with_no_step"])
def test_a_session_zip_of_a_session_never_audited_says_nothing_about_an_audit_log(tmp_path, monkeypatch, saves):
    _bundle, session_zip, _sid, _manager, _world = made(tmp_path, monkeypatch, nodes=[], saves=saves)
    line, _ = line_after(tmp_path, session_zip)
    assert "audit log" not in line, line


def test_a_session_zip_whose_register_names_a_save_it_does_not_hold_says_there_is_no_audit_log(tmp_path, monkeypatch):
    _bundle, session_zip, _sid, _manager, _world = made(tmp_path, monkeypatch, saves=1)
    line, _ = line_after(tmp_path, rewrite(session_zip, {save_name(session_zip): None}))
    assert NO_LOG_SENTENCE in line, line


def test_a_copy_path_that_names_a_folder_of_the_template_s_own_name_is_refused_in_plain_words(tmp_path, monkeypatch):
    _bundle, session_zip, sid, _manager, _world = made(tmp_path, monkeypatch, saves=0)
    with zipfile.ZipFile(io.BytesIO(session_zip)) as z:
        copy = z.read(f"{sid}/tiny.yaml")

    def nest(doc):
        doc["recipe_copy"]["copy_path"] = "tiny.yaml/tiny.yaml"
    changed = rewrite(edit_json(session_zip, "session.json", nest), {f"{sid}/tiny.yaml": None}, extra=[(f"{sid}/tiny.yaml/tiny.yaml", copy)])
    assert_refused(empty_app(tmp_path), changed, "its copy of the template is at a place the app cannot read")


def _chain_of_one(tmp_path):
    log = AuditLog(tmp_path / "one.audit_log.jsonl")
    log.append(EVENT_IMPORTED, {})
    return log.path.read_bytes()


def test_the_files_of_a_bundle_the_export_did_not_record_are_counted_and_named(tmp_path, monkeypatch):
    bundle, _zip, sid, _manager, _world = made(tmp_path, monkeypatch)
    top = names_of(bundle)[0].split("/")[0]
    line, _ = line_after(tmp_path, bundle, "clean")
    assert "not recorded" not in line, line      # effective_run.yaml is the record itself
    extra = [(f"{top}/notes/f.txt", b"1"), (f"{top}/b.txt", b"2"), (f"{top}/c.txt", b"3"), (f"{top}/d.txt", b"4"), (f"{top}/e.txt", b"5"), (f"{top}/session/{sid}/inside.txt", b"6")]
    line, manager = line_after(tmp_path, rewrite(bundle, extra=extra))
    assert "6 files in the zip were not recorded by the export and were not brought in: b.txt, c.txt, d.txt and 3 more." in line, line
    assert not list(manager.root.parent.rglob("b.txt")) and not list(manager.root.parent.rglob("inside.txt"))      # the sentence is true


def test_an_unrecorded_save_or_log_in_the_session_folder_of_a_bundle_is_left_out_and_not_read(tmp_path, monkeypatch):
    bundle, _zip, sid, _manager, _world = made(tmp_path, monkeypatch)
    top = names_of(bundle)[0].split("/")[0]
    extra = [(f"{top}/session/{sid}/audits/a1/audit_99999999T000000000000.json", b"{}"), (f"{top}/session/{sid}/data/extra.tsv", b"x")]
    line, manager = line_after(tmp_path, rewrite(bundle, extra=extra))
    assert "2 files in the zip were not recorded by the export and were not brought in" in line, line
    assert not list(manager.root.parent.rglob("audit_99999999*")) and not list(manager.root.parent.rglob("extra.tsv")) and len(manager.list_t3_ghosts(sid)) == 2


def test_a_file_name_from_the_zip_is_shown_as_one_line_of_text_cut_and_without_its_folders(tmp_path, monkeypatch):
    bundle, _zip, _sid, _manager, _world = made(tmp_path, monkeypatch)
    top = names_of(bundle)[0].split("/")[0]
    line, _ = line_after(tmp_path, rewrite(bundle, extra=[(f"{top}/secretfolder/bad\nname\u202e" + "n" * 90, b"1")]))
    assert "bad?name?nnn" in line and "... (shortened)" in line, line
    assert "secretfolder" not in line and "\n" not in line and "\u202e" not in line and "n" * 80 not in line, line


# ---- a key column dropped: Restore would take the step away, so the zip is refused (D-2112) --------------------------------------------------------------------------------------------

JOINED = """  M:
    ui_label: M
    source: {type: local_tsv}
    null_values: []
    strip: false
    completion: {marker: M_not_in_original_data, meaning: no result for this entity}
    input_fields:
      sample_id: {original_name: sample_id, type: Categorical, is_entity_id: true}
      extra: {original_name: extra, type: String}
    tier1: {steps: []}
joins:
  C:
    ui_label: C
    from: [T, M]
    tier1:
      steps:
        - {action: polars_join, right_ingredient: M, how: left, 'on': [sample_id], maintain_order: left_right}
"""


def joined_session_zip(tmp_path, place, column, joined=JOINED):
    """A session zip made by hand: a copy of a recipe whose join reads `sample_id` as its key, and one save that drops `column` at `place`."""
    text = tiny_recipe_text("tiny")
    start, end = text.index("joins:"), text.index("analysis_groups:")
    manager = empty_app(tmp_path, "writing")
    register = manager.ensure_register("tiny", data_files(tmp_path / "data"), copy=recipe_copy.FlatCopy(recipe_id="tiny", text=text[:start] + joined + text[end:]))
    sid = register["session_id"]
    manager.write_t3_ghost(sid, [make_audit_step("drop_column", {"column": column}, reason="not wanted", place=place)], {})
    return manager.export_session_zip(sid)


def test_a_save_that_drops_the_key_of_a_later_join_is_refused_with_the_reason(tmp_path):
    assert_refused(empty_app(tmp_path), joined_session_zip(tmp_path, "T1:T", "sample_id"), "Cannot drop 'sample_id'", "key of a later join")


def test_a_save_that_drops_another_column_of_a_joined_table_is_imported(tmp_path):
    manager = empty_app(tmp_path)
    assert manager.import_session_zip(joined_session_zip(tmp_path, "T1:T", "group"), limits=BIG)


def test_an_authors_own_drop_of_a_key_in_the_recipe_of_the_zip_is_not_refused(tmp_path):
    """The key rule is asked about audit steps only (D-0358): the recipe itself drops `sample_id` once its join is done, and the save drops another column."""
    authored = JOINED + "        - {action: polars_drop, columns: [sample_id]}\n"
    manager = empty_app(tmp_path)
    assert manager.import_session_zip(joined_session_zip(tmp_path, "T1:T", "group", joined=authored), limits=BIG)


def test_a_recipe_copy_that_ends_the_program_when_it_is_read_gives_the_plain_refusal(tmp_path, monkeypatch):
    """ConfigManager ends the program on a contradictory recipe, and that would end the user's session. The checks before this read refuse such a recipe, so the exit is put in by
    hand at the read the import makes itself."""
    from app.modules import data_analysis_recipe_validator, session_import

    def ends_the_program(*_args, **_kwargs):
        raise SystemExit(1)

    data = joined_session_zip(tmp_path, "T1:T", "group")
    monkeypatch.setattr(data_analysis_recipe_validator, "ConfigManager", ends_the_program)
    monkeypatch.setattr(session_import, "ConfigManager", ends_the_program, raising=False)
    assert_refused(empty_app(tmp_path), data, "the recipe of this session could not be loaded")


# ---- an export made with no session open: the session built at export is the one the run record names ------------------------------------------------------------------------------------


@pytest.mark.parametrize("steps", [True, False], ids=["with_steps", "without_steps"])
@pytest.mark.parametrize("how", ["no_session", "deleted", "deleted_but_still_named", "no_register_can_be_written", "register_cannot_be_read"])
def test_an_export_made_with_no_session_can_be_imported_and_gives_the_same_tables(tmp_path, monkeypatch, how, steps):
    world = Wide(tmp_path / "first")
    nodes = [step("T1:T")] if steps else []
    manager, sid = None, ""
    if how.startswith("deleted"):
        manager, stored = make_session(world, nodes)
        manager.delete_session(stored)
        sid = stored if how == "deleted_but_still_named" else ""
    elif how == "no_register_can_be_written":
        (tmp_path / "a_file").write_text("")
        manager = SessionManager(tmp_path / "a_file")
        assert not manager.writable
    elif how == "register_cannot_be_read":
        manager, sid = make_session(world, nodes)

        def broken(*_args, **_kwargs):
            raise KeyError("register")
        monkeypatch.setattr(manager, "read_register", broken)
    first, yielded = export(world, monkeypatch, nodes, manager, sid)
    if how.startswith("deleted"):
        assert not [p for p in (tmp_path / "first").rglob("*") if stored in p.name], "the export makes no file of the deleted session again (D-0982)"

    run = yaml.safe_load(first["effective_run.yaml"])
    assert "recipe_sha256" not in run["session"] and "main_data_hash" not in run["session"], run["session"]      # nothing is claimed of a session that was not read
    assert run["session_part"]["built_at_export"] and run["session_part"]["recipe_sha256"] and run["session_part"]["main_data_hash"], run["session_part"]

    second_world = Wide(tmp_path / "second")
    (second_world.data_dir / "T.tsv").write_text("sample_id\tgroup\nz1\tZ\nz2\tZ\n")      # not the data of the export
    importing = SessionManager(second_world.root / "user")
    imported = importing.import_session_zip(yielded[0], limits=BIG, expect="bundle")
    saves = importing.list_t3_ghosts(imported)
    assert [n["id"] for save in saves for n in save["audit_pipeline"]] == [n["id"] for n in nodes]
    rebuilt = restored_export(second_world, importing, imported, nodes, monkeypatch)
    tables = {n for n in first if n.endswith(".tsv") and not n.startswith("session/")}
    assert any(n.endswith("T1.tsv") for n in tables) and any(n.endswith("_audited.tsv") for n in tables) == steps, tables
    assert {n for n in rebuilt if n.endswith(".tsv") and not n.startswith("session/")} == tables
    for name in tables:
        assert rebuilt[name] == first[name], name


@pytest.mark.parametrize("key", ["session_part", "session"])
def test_a_block_of_the_run_record_that_is_not_a_mapping_is_refused_in_plain_words(tmp_path, monkeypatch, key):
    """A hand edit of the run record gets the plain refusal, never a raw error of the code."""
    bundle, _zip, _sid, _manager, _world = made(tmp_path, monkeypatch)
    edited = edit_member(bundle, "effective_run.yaml", lambda text: yaml.safe_dump({**yaml.safe_load(text), key: "written by hand"}))
    assert_refused(empty_app(tmp_path), edited, "is not a record", f"'{key}'")
