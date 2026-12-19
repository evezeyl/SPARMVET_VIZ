"""A step added after a Restore is saved into the session that was restored, addressed by its register id (S1; REGISTER-S1-BROWSER-FIXES).

The browser test `test_shiny_session_restore.py` cannot show this under the `qa` app features, where ghost save is off (`config/app_features/qa.yaml`): nothing is saved there, so its second
restore must put back only the step the session held. This headless test pins the cause: the view's `session_id` after a restore is the restored register, and `save_audit_session` writes the
steps of the view into the ACTIVE audit of exactly that register, never into another one.

Mutation seen failing: SAVE-1  `save_audit_session` writes into another session id than `state["session_id"]`.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_save_after_restore_goes_into_restored_session.py -q
"""
import hashlib

from app.modules.audit_session_save import save_audit_session
from app.modules.session_manager import SessionManager, make_audit_step
from app.tests.real_data_identity import seed_register


def _step(reason):
    return make_audit_step("filter_row", {"column": "a", "op": "eq", "value": 1, "dtype": "Int64"}, reason, place="T3:p")


def _seed(sm, tmp_path, name, steps=None):
    f = tmp_path / f"{name}.tsv"
    f.write_text(f"a\tb\n{name}\t2\n")
    files = {"t": {"path": str(f), "sha256": hashlib.sha256(f.read_bytes()).hexdigest()}}
    return seed_register(sm, "r1", files, label=name, steps=steps)


def _latest(sm, session_id):
    saves, _ = sm.scan_t3_ghosts(session_id)
    return [n.get("reason") for n in saves[0]["audit_pipeline"]] if saves else []


def test_a_step_added_after_a_restore_is_saved_into_the_restored_session_only(tmp_path):
    sm = SessionManager(tmp_path)
    restored = _seed(sm, tmp_path, "restored", steps=[_step("saved before")])
    other = _seed(sm, tmp_path, "other", steps=[_step("other session step")])
    steps_after_restore = sm.scan_t3_ghosts(restored)[0][0]["audit_pipeline"] + [_step("added after the restore")]
    state = {"session_id": restored, "audit_pipeline": steps_after_restore, "plot_overrides": {}}
    assert save_audit_session(state, sm) is None
    assert _latest(sm, restored) == ["saved before", "added after the restore"]
    assert _latest(sm, other) == ["other session step"]      # the other session is untouched


def test_a_view_with_no_session_id_saves_nothing_and_says_so(tmp_path):
    sm = SessionManager(tmp_path)
    restored = _seed(sm, tmp_path, "restored", steps=[_step("saved before")])
    warning = save_audit_session({"session_id": "", "audit_pipeline": [_step("x")]}, sm)
    assert warning and "not saved" in warning
    assert _latest(sm, restored) == ["saved before"]
