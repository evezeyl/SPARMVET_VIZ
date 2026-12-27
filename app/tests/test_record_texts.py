"""The texts the audit stores (the log and the steps go into a bundle byte for byte) name no folder of this computer; the app's own log keeps the full path.

# @deps
# consumes: app/modules/audit_log_use.py, app/modules/metadata_update.py, app/handlers/trial_handlers.py, app/shared/machine_text.py, app/tests/test_audit_log_first.py (the harness)
# @end_deps

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_record_texts.py -q
"""
import copy
import logging
from pathlib import Path
from types import SimpleNamespace

from app.shared.machine_text import app_texts_cleaned, bundle_text
from app.modules import audit_log as L
from app.modules.audit_log_use import record_not_done
from app.modules.audit_trial import TrialRefused
from app.modules.metadata_update import trial_try_step
from app.tests import test_trial_add_dependencies as T
from app.tests.test_audit_log_first import Asked, _log, _node, _setup, _write

IN_HOME = f"{Path.home()}/lab/x.tsv"
NODE = {"node_type": "filter_row", "place": "T1:a"}


def test_the_line_that_takes_a_step_back_names_no_folder_and_the_chain_holds(tmp_path, caplog):
    assert _write(tmp_path, [_node()]).written
    with caplog.at_level(logging.WARNING):
        said = record_not_done(tmp_path, {"session_id": "s_20261201T090000_abcdef"}, "r", [_node()], place_words=lambda n: "T", initials="AB", not_done=L.NOT_ADDED, why=f"cannot open {IN_HOME}")
    assert said.written and IN_HOME in caplog.text
    records = _log(tmp_path).read()      # the read checks the chain
    assert records[-1]["why"] == "cannot open x.tsv" and IN_HOME not in _log(tmp_path).path.read_text()


class _Trial:
    def __init__(self, result=None, removed=None):
        self.result, self.removed = result, removed

    def try_step(self, *args):
        if self.result is None:
            raise OSError(f"cannot open {IN_HOME}")
        return self.result

    def removed_ids(self, *args):
        raise OSError(f"cannot open {IN_HOME}")


def test_the_reasons_a_metadata_update_stores_name_no_folder(tmp_path):
    ran = SimpleNamespace(error="", effects=[SimpleNamespace(place="T1:a", rows_before=3, rows_after=1)])
    answers = [trial_try_step(trial, "r")([], dict(NODE))
               for trial in (_Trial(), _Trial(SimpleNamespace(error=f"cannot open {IN_HOME}", effects=[])), _Trial(ran))]
    assert answers[0] == answers[1] == "cannot open x.tsv"
    assert answers[2][2]["why"] == "not computed: cannot open x.tsv"


def test_confirm_and_add_writes_no_folder_into_the_log_of_the_step(monkeypatch, tmp_path, caplog):
    w = _setup(monkeypatch, tmp_path, Asked())
    monkeypatch.setattr(w.fake, "removed_ids", _Trial().removed_ids, raising=False)
    with caplog.at_level(logging.WARNING):
        T._click(w, 0, 0)
    [added] = [r for r in _log(tmp_path).read() if r["event"] == L.EVENT_ADDED]
    assert added["removed_ids"]["why"] == "not computed: cannot open x.tsv" and IN_HOME in caplog.text


def test_a_step_that_fails_after_its_line_is_taken_back_without_the_folder(monkeypatch, tmp_path):
    w = _setup(monkeypatch, tmp_path, Asked(), raises=TrialRefused(f"cannot write {IN_HOME}"))
    T._click(w, 0, 0)
    assert _log(tmp_path).read()[-1]["why"] == "cannot write x.tsv"


def test_the_copy_of_an_older_record_is_cleaned_and_what_the_user_typed_stays():
    home = str(Path.home() / "lab" / "names.tsv")
    stored = [{"why": f"could not open {home}", "reason": f"typed {home}", "removed_ids": {"why": f"no {home}"}, "figures": {"not_computed": f"no {home}"}},
              {"figures": [{"name": "f", "why": f"no {home}"}], "set_aside": {"reason": f"no {home}", "metadata_version": 2}}]
    before = copy.deepcopy(stored)
    cleaned = app_texts_cleaned(stored, bundle_text())
    assert stored == before, "the stored records are not changed"
    assert cleaned[0]["reason"] == f"typed {home}"
    cleaned[0].pop("reason")
    assert str(Path.home()) not in str(cleaned) and "names.tsv" in str(cleaned)
