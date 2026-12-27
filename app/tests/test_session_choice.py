"""The list of the sessions of the chosen template (D-1058; D-1057, D-1059, D-1062): the rules of `app/modules/session_choice.py`, without a browser.

What the design expects (stated before the run, D-0561): sessions of the template are listed with their label, data files and dates, metadata version, audit steps and last use; a session
whose copy was taken from another content of the template than the template has now is marked; sessions of another template are not listed; a session refused (another format or app
version) is counted, not listed; nothing is listed while the view holds a file of the template, after "start a new session", with no session, with no sessions folder, in a pipeline
deployment or when sessions are not enabled.

Run: PYTHONPATH=.:$(ls -d libs/*/src | tr '\\n' ':') ./.venv/bin/python -m pytest app/tests/test_session_choice.py -q
"""
from __future__ import annotations

from types import SimpleNamespace

from app.modules import session_choice as sc

RID = "tmpl"


def _s(sid, rid=RID, **kw):
    base = {"session_id": sid, "data_analysis_recipe_id": rid, "data_names": ["a.tsv (2026-12-01)"], "metadata_version": "metadata m1: m.tsv (2026-12-01)", "step_count": 2,
            "latest_t3_saved_at": "2026-12-06T11:00:37+01:00", "last_used": "", "label": ""}
    base.update(kw)
    return base


def _reg(content):
    return {"recipe_copy": {"content_sha256": content}} if content is not None else {}


class Manager:
    writable = True

    def __init__(self, sessions, registers):
        self._s, self._r = sessions, registers

    def list_all_sessions(self):
        return self._s

    def read_register(self, sid):
        return self._r[sid]


class Orch:
    pipeline_data = None

    def __init__(self, files=None, chosen=False):
        self._files, self._chosen = files or {}, chosen

    def session_files(self, rid):
        return dict(self._files)

    def held_run(self, rid):
        return SimpleNamespace(session_id="s_on") if self._files else None      # a view that holds data is on its session

    def new_session_chosen(self, rid):
        return self._chosen


def _pending(manager, orch=None, enabled=True, now="NOW", monkeypatch=None):
    return sc.pending(manager, orch or Orch(), RID, enabled)


def test_rows_carry_every_fact_and_mark_an_older_template():
    rows, refused = sc.rows_for([_s("s1", label="Run A"), _s("s2", step_count=0, latest_t3_saved_at="", last_used="2026-11-30T09:00:00+01:00"), _s("sx", rid="other")],
                                {"s1": _reg("old"), "s2": _reg("new")}, RID, "new")
    assert refused == 0 and [r.session_id for r in rows] == ["s1", "s2"], rows
    a, b = rows
    assert (a.label, a.data, a.steps, a.last_used, a.older_template) == ("Run A", ("a.tsv (2026-12-01)",), 2, "2026-12-06 11:00", True)
    assert (b.label, b.steps, b.last_used, b.older_template) == ("s2", 0, "2026-11-30 09:00", False)
    text = " ".join(sc.row_lines(a))
    assert "a.tsv (2026-12-01)" in text and "etadata m1" in text and "Audit steps: 2" in text and "made on an older version of this template: continuing runs its own copy" in text.lower()
    assert "older version" not in " ".join(sc.row_lines(b))


def test_the_row_says_who_last_changed_it_and_when():
    rows, _ = sc.rows_for([_s("s1", last_changed_at="2026-12-07T08:15:00+01:00", last_changed_by="not recorded"), _s("s2", last_changed_by="AB")], {}, RID, "")
    assert "Last changed: 2026-12-07 08:15 (who: not recorded)" in sc.row_lines(rows[0])
    assert "by AB" in " ".join(sc.row_lines(rows[1]))


def test_no_mark_without_a_recorded_content_or_with_an_unreadable_template():
    rows, _ = sc.rows_for([_s("s1"), _s("s2")], {"s1": _reg(None), "s2": None}, RID, "new")
    assert [r.older_template for r in rows] == [False, False]
    rows, _ = sc.rows_for([_s("s1")], {"s1": _reg("old")}, RID, "")
    assert rows[0].older_template is False


def test_a_refused_session_is_counted_and_not_listed():
    rows, refused = sc.rows_for([_s("s1"), _s("s2", legacy_problem="another app version")], {"s1": _reg("c")}, RID, "c")
    assert [r.session_id for r in rows] == ["s1"] and refused == 1
    assert "1 stored session(s)" in sc.NOT_OPENABLE.format(n=refused)


def test_pending_lists_when_nothing_is_loaded(monkeypatch):
    monkeypatch.setattr("app.modules.recipe_copy.template_content_sha256", lambda o, r: "new")
    rows, refused = _pending(Manager([_s("s1"), _s("s2", rid="other")], {"s1": _reg("old")}))
    assert [r.session_id for r in rows] == ["s1"] and rows[0].older_template and refused == 0


def test_pending_is_empty_in_every_other_state(monkeypatch):
    monkeypatch.setattr("app.modules.recipe_copy.template_content_sha256", lambda o, r: "new")
    m = Manager([_s("s1")], {"s1": _reg("new")})
    assert _pending(m)[0], "control: this one lists"
    assert _pending(m, Orch(files={"t": 1}))[0] == [], "the view holds a data file: nothing is listed"
    assert _pending(m, Orch(chosen=True))[0] == [], "start a new session was chosen"
    assert _pending(m, enabled=False)[0] == [], "sessions are not enabled"
    assert _pending(Manager([], {}))[0] == [], "no session"
    assert _pending(Manager([_s("s1", rid="other")], {}))[0] == [], "only sessions of another template"
    assert _pending(Manager([_s("s1", legacy_problem="x")], {}))[0] == [], "only refused sessions: nothing to continue"
    assert _pending(SimpleNamespace(writable=False))[0] == [], "no sessions folder"
    assert _pending(None)[0] == []
    pipe = Orch()
    pipe.pipeline_data = "p.yaml"
    assert _pending(m, pipe)[0] == [], "a pipeline deployment hands its data in"
    assert sc.pending(m, Orch(), "", True) == ([], 0)


def test_orchestrator_remembers_the_choice_only_while_the_template_stays_chosen():
    from app.modules.orchestrator import DataOrchestrator
    o = DataOrchestrator.__new__(DataOrchestrator)
    o._new_session_chosen, o._wants_new, o._on_session, o._recipe_runs, o._awaiting_choice = set(), set(), {"a": "s_old"}, {"a": object()}, {}
    o.choose_new_session("a")
    assert o.new_session_chosen("a") and not o.new_session_chosen("b") and not o.new_session_chosen(None)
    assert o.wants_new_session("a") and o.session_of("a") is None and o.held_run("a") is None, "the view left the session it was on (item 633)"
    o.forget_chosen(keep="a")
    assert o.new_session_chosen("a")
    o.forget_chosen(keep="b")
    assert not o.new_session_chosen("a")
