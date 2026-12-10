"""Every time the app writes in a session, an audit step, the audit log and an export is of ONE form: ISO 8601, local time, explicit offset, to the second (`libs/utils/src/utils/timestamps.py`; the review of
the audit entry redesign found the steps in UTC with no zone and the log in local time with an offset: one decision could show two hours).

What is proved: every writer gives the one form and the same offset; the sort follows the moment named, not the characters (two offsets, a clock that goes back); a time the user's clock showed is the
first 16 characters; an export (README, `effective_run.yaml`, `audit_steps.yaml`, the view of the log) writes the form everywhere.

Mutation index (each seen failing): MUTATION T1 `utils.timestamps.now_iso` goes back to UTC with no zone (a naive stamp); MUTATION T2 `sort_key` orders by the text.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_times_one_form.py -q
"""
import re
from datetime import datetime

import yaml

from app.modules import audit_log as L
from app.modules import session_register
from utils import timestamps
from app.modules.audit_add import stamp_added
from app.modules.session_manager import make_audit_step
from app.tests.test_export_audit_coverage import _Effect
from app.tests.test_export_audited_tables import export, step

FORM = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d[+-]\d\d:\d\d$")


def test_every_writer_gives_the_one_form_and_the_machines_offset(tmp_path):
    offset = datetime.now().astimezone().utcoffset()
    node = make_audit_step("filter_row", {"column": "c", "op": "eq", "value": 1, "dtype": "Int64"}, reason="r", place="T1:t")
    register = session_register.new_register("r", "a" * 64, {})
    record = L.AuditLog(tmp_path / "s.audit_log.jsonl").append("log_opened", {})
    for text in (timestamps.now_iso(), node["created_at"], register["created_at"], register["last_used"], record["time"]):
        assert FORM.match(text), text
        assert timestamps.parse(text).utcoffset() == offset, text


def test_the_first_sixteen_characters_are_the_wall_clock_the_user_saw():
    text = timestamps.now_iso()
    shown = datetime.strptime(text[:19], "%Y-%m-%dT%H:%M:%S")          # the characters before the offset, read as the clock of the machine
    assert abs((datetime.now() - shown).total_seconds()) < 5


def test_the_sort_follows_the_moment_not_the_characters():
    later_text_earlier_moment = "2026-12-01T10:00:00+02:00"        # 08:00 UTC
    earlier_text_later_moment = "2026-12-01T09:30:00+00:00"        # 09:30 UTC
    assert later_text_earlier_moment > earlier_text_later_moment, "the characters say the opposite"
    ordered = sorted([later_text_earlier_moment, earlier_text_later_moment], key=timestamps.sort_key)
    assert ordered == [later_text_earlier_moment, earlier_text_later_moment], "MUTATION T2 (order by the text) fails here"
    fall_back = sorted(["2026-10-25T02:30:00+01:00", "2026-10-25T02:10:00+02:00"], key=timestamps.sort_key)
    assert fall_back == ["2026-10-25T02:10:00+02:00", "2026-10-25T02:30:00+01:00"], "the hour the clock goes back is in the right order"


def test_text_that_is_not_a_time_sorts_first_and_never_raises():
    assert timestamps.parse("") is None and timestamps.parse(None) is None and timestamps.parse("yesterday") is None
    assert sorted(["2026-12-01T09:00:00+01:00", "", "x"], key=timestamps.sort_key)[-1] == "2026-12-01T09:00:00+01:00"
    assert timestamps.parse("2026-12-01T09:00:00").utcoffset() is not None, "a time with no offset is read as local"


def test_an_export_writes_the_form_in_every_file_that_holds_a_time(tmp_path, monkeypatch):
    moment = timestamps.now_iso()
    [node] = stamp_added([step("T1:T")], moment, "AB", ["T1:T"], {"T1:T": _Effect()})
    members, _ = export(tmp_path, monkeypatch, [node], in_audit=True)
    readme = members["README.txt"].decode()
    stamp = re.search(r"Timestamp\s*:\s*(\S+)", readme).group(1)
    assert FORM.match(stamp), stamp
    run = yaml.safe_load(members["effective_run.yaml"])
    assert FORM.match(str(run["generated"])), run["generated"]
    record = yaml.safe_load(members["audit_steps.yaml"])
    assert record["steps_by_place"][0]["verified_at"] == moment and FORM.match(record["steps_by_place"][0]["verified_at"])
    offsets = {timestamps.parse(x).utcoffset() for x in (stamp, run["generated"], moment)}
    assert len(offsets) == 1, f"one offset in the whole bundle: {offsets}"
