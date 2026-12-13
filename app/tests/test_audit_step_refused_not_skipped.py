"""A step the app cannot apply is refused with a plain message, never skipped in silence (PLOT-TABLE-ORDER-1, review round 3).

# @deps
# consumes: app/modules/renamed_keys.py, app/modules/audit_places.py, app/modules/session_manager.py, app/modules/bundle_importer.py
# @end_deps

Eve's rule. A step is refused when its type is not one of the known ones (`filter_row`, `exclusion_row`, `drop_column`; the seed pin `random_seed` is known to the report and the bundle record),
or when it lacks what it needs
to run (the column, the operator, the value). Every entry point refuses it with the step (number, plot, what is missing)
and, first, what the user can do in the app; a maintainer's pointer to the file comes after. Entry points: the audit list
(`audit_copy_for`, the audit copy's one entry), a stored session file, an imported session zip, the `audit_steps.yaml` of an imported bundle.

Decided here (point 2 of the round): a step that is switched off (`active: false`) is refused all the same, in every entry
point. Nothing in the app creates an inactive step today (.claude/design/spaces/HOME.md sections 8, 11, 13, F-07: deletion is real removal),
so such a step can only come from a hand-edited or foreign file; one rule for list and files is the simpler one.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_audit_step_refused_not_skipped.py -q
"""
import io
import json
import zipfile

import polars as pl
import pytest
import yaml

from app.modules.bundle_importer import BundleImportError, import_bundle
from app.tests.register_seed import write_raw_save
from app.modules.session_manager import SESSION_FORMAT_VERSION, LegacySessionError, SessionManager
from app.modules.audit_places import audit_copy_for, place_nodes
from app.tests.test_audit_places import small
from utils.t3_translator import UntranslatableNode
from utils.audit_copy import AuditCopyError, all_audit_steps

REMOVED = "developer_" + "raw_yaml"
FRAME = pl.LazyFrame({"x": [1, 2, 3, 4], "y": ["a", "b", "c", "d"]})

GOOD_FILTER = {"id": "f1", "node_type": "filter_row", "params": {"column": "id", "op": "ge", "value": 2}, "reason": "keep high", "place": "T3:P"}
BAD_STEPS = {
    "an unknown type": {"id": "u", "node_type": "mystery_step", "params": {"column": "x"}, "reason": "r", "place": "T3:P"},
    "a name like the removed one": {"id": "s", "node_type": REMOVED + "2", "params": {}, "reason": "r", "place": "T3:P"},
    "a filter without a column": {"id": "n", "node_type": "filter_row", "params": {"op": "ge", "value": 2}, "reason": "r", "place": "T3:P"},
    "a filter without an operator": {"id": "o", "node_type": "filter_row", "params": {"column": "x", "value": 2}, "reason": "r", "place": "T3:P"},
    "a filter without a value": {"id": "v", "node_type": "filter_row", "params": {"column": "x", "op": "ge"}, "reason": "r", "place": "T3:P"},
    "an exclusion without a value": {"id": "e", "node_type": "exclusion_row", "params": {"column": "x", "op": "not_in"}, "reason": "r", "place": "T3:P"},
    "a drop without a column": {"id": "d", "node_type": "drop_column", "params": {}, "reason": "r", "place": "T3:P"},
    "a removed colour step": {"id": "c", "node_type": "aesthetic_override", "params": {"alpha": 0.5}, "reason": "r", "place": "T3:P"},
    "a step without a type": {"id": "t", "params": {"column": "x"}, "reason": "r", "place": "T3:P"},
}


# -- the audit list ---------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("name", sorted(BAD_STEPS))
def test_the_audit_list_refuses_a_step_it_cannot_apply(name):
    with pytest.raises((AuditCopyError, UntranslatableNode)) as caught:
        audit_copy_for(small(), [GOOD_FILTER, BAD_STEPS[name]])
    text = str(caught.value)
    if isinstance(caught.value, AuditCopyError):
        assert "The audit step 2" in text and "at Plot P (tier 3)" in text and "is refused" in text, text
        assert "Fix:" in text and "new session" in text, "the user is told what to do in the app"
    else:
        assert "not translatable" in text, text


def test_the_message_says_what_is_missing():
    with pytest.raises(AuditCopyError, match=r"needs the operator"):
        audit_copy_for(small(), [BAD_STEPS["a filter without an operator"]])
    with pytest.raises(AuditCopyError, match=r"needs the column"):
        audit_copy_for(small(), [BAD_STEPS["a drop without a column"]])
    with pytest.raises(AuditCopyError, match=r"the type 'mystery_step'"):
        audit_copy_for(small(), [BAD_STEPS["an unknown type"]])


def test_a_value_of_zero_or_false_is_a_value():
    step = {"id": "z", "node_type": "filter_row", "params": {"column": "id", "op": "ge", "value": 0}, "reason": "r", "place": "T3:P"}
    (written,) = all_audit_steps(audit_copy_for(small(), [step]).recipe)
    assert written.step["value"] == 0


def test_known_steps_pass_and_a_removed_style_step_is_never_skipped_in_silence():
    """D-1304: `aesthetic_override` is a removed type; it is refused like any step the app cannot apply."""
    style = BAD_STEPS["a removed colour step"]
    assert len(all_audit_steps(audit_copy_for(small(), [GOOD_FILTER]).recipe)) == 1
    with pytest.raises((AuditCopyError, UntranslatableNode), match="aesthetic_override"):
        audit_copy_for(small(), [style, GOOD_FILTER])


def test_a_switched_off_step_is_not_one_of_the_steps_the_audit_runs_and_a_bad_one_is_refused_where_files_are_read():
    off = {**BAD_STEPS["an unknown type"], "active": False}
    assert place_nodes([off, GOOD_FILTER]) == [GOOD_FILTER], "nothing runs a step that is off"
    # the entry points that READ a file refuse it (below): an inactive bad step is refused like any other


# -- a stored session file and an imported session zip ------------------------------------------------------------------

def _session(tmp_path, steps):
    sm = SessionManager(tmp_path)
    key = "s_20261115T100000_abc123"
    write_raw_save(sm, key, {"session_id": key, "saved_at": "2026-11-15T10:00:00", "schema_version": SESSION_FORMAT_VERSION, "audit_pipeline": steps})
    return sm, key


@pytest.mark.parametrize("name", sorted(BAD_STEPS))
def test_a_session_file_refuses_a_step_the_app_cannot_apply(tmp_path, name):
    sm, key = _session(tmp_path, [GOOD_FILTER, BAD_STEPS[name]])
    with pytest.raises(LegacySessionError) as caught:
        sm.list_t3_ghosts(key)
    text = str(caught.value)
    assert "audit step 2 (" in text, text
    assert text.index("new session") < text.index("`audit_pipeline`"), "the app action comes first, the maintainer's pointer after"


def test_a_session_file_with_good_steps_is_read(tmp_path):
    sm, key = _session(tmp_path, [GOOD_FILTER])
    assert len(sm.list_t3_ghosts(key)) == 1


def test_a_session_file_with_a_removed_colour_step_is_refused(tmp_path):
    sm, key = _session(tmp_path, [GOOD_FILTER, BAD_STEPS["a removed colour step"]])
    with pytest.raises(LegacySessionError, match="aesthetic_override"):
        sm.list_t3_ghosts(key)


def test_an_inactive_bad_step_in_a_session_file_is_refused_like_the_list(tmp_path):
    sm, key = _session(tmp_path, [{**BAD_STEPS["an unknown type"], "active": False}])
    with pytest.raises(LegacySessionError):
        sm.list_t3_ghosts(key)


@pytest.mark.parametrize("name", ["an unknown type", "a name like the removed one", "a filter without a column"])
def test_an_imported_session_zip_refuses_it_and_extracts_nothing(tmp_path, name):
    source, key = _session(tmp_path / "from", [BAD_STEPS[name]])
    target = SessionManager(tmp_path / "to")
    with pytest.raises(LegacySessionError, match="audit step 1"):
        target.import_session_zip(source.export_session_zip(key))
    assert not list(target.root.glob("*"))


# -- an imported bundle ------------------------------------------------------------------------------------------------

def _bundle(steps: list) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("b/effective_run.yaml", yaml.safe_dump({"audit_steps_sha256": "x"}))
        zf.writestr("b/audit_steps.yaml", yaml.safe_dump({"steps_by_place": steps}))
    return buf.getvalue()


BUNDLE_BAD = {
    "an unknown type": {"action": "mystery_step", "reason": "r"},
    "a name like the removed one": {"action": REMOVED + "2", "reason": "r"},
    "a filter without a column": {"action": "filter_row", "op": "ge", "value": 2, "reason": "r"},
    "a drop without a column": {"action": "drop_column", "reason": "r"},
    "a removed colour step": {"action": "aesthetic_override", "reason": ""},
}


@pytest.mark.parametrize("name", sorted(BUNDLE_BAD))
def test_an_imported_bundle_refuses_a_step_the_app_cannot_apply(name):
    good = {"action": "filter_row", "column": "x", "op": "ge", "value": 2, "reason": "r"}
    with pytest.raises(BundleImportError, match=r"audit step 2 \(") as caught:
        import_bundle(_bundle([good, BUNDLE_BAD[name]]), bootloader=None)
    assert "new session" in str(caught.value)


def test_a_bundle_record_may_hold_the_seed_pin():
    record = [{"action": "filter_row", "column": "x", "op": "ge", "value": 2, "reason": "r"},
              {"action": "random_seed", "seed": 5, "layers": [0], "reason": "pinned"}]
    with pytest.raises(BundleImportError, match="no reproducibility recipe"):   # it goes on to its own checks
        import_bundle(_bundle(record), bootloader=None)
