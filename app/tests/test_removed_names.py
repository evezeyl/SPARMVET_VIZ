"""The names of what an audit step removed: in the step card, `audit_steps.yaml`, the report and the audit log, never in a figure (D-2064).

Invented names only. Mutations seen failing: M1 `removed_of` gives no names; M2 the report shortens nothing; M3 the report line is not escaped; M4 the names are added to the remarks of the
figures; M5 the card draws no names.

# @deps
# consumes: app/modules/audit_steps_table.py, app/handlers/export_handlers.py, app/handlers/audit_stack.py, app/modules/audit_log.py
# @end_deps

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_removed_names.py -q
"""
import re
from html.parser import HTMLParser
from pathlib import Path
from unittest import mock

import yaml
from shiny import reactive

from app.handlers import audit_stack
import pytest

from app.modules import audit_log as L
from app.modules import metadata_update as mu
from app.modules.audit_log_use import record_steps_reapplied
from app.modules.app_root import app_folder
from app.modules.audit_add import NOTE_FIELD
from app.modules.audit_log import ID_DISPLAY
from app.modules.audit_steps_table import card_removed, removed_names_lines, step_facts
from app.modules.qmd_text import plain
from app.tests.live_session import live_session
from app.tests.test_audit_bin_check import OTHER, setup, world  # noqa: F401
from app.tests.test_audit_steps_table import SAMPLE, SESSION, _export, _fresh_cache, _logged, _record, _written  # noqa: F401

HOSTILE = ['Ola "O" Nordmann', "#7", "a|b", "*star*", "<b>x</b>", "Ærø-Åse", "=1+1", "two\nlines", "`{python} 1`"]
MANY = HOSTILE + [f"farm-{n:02d}" for n in range(ID_DISPLAY + 5 - len(HOSTILE))]


def _lost(ids):
    return {"column": "sample_id", "ids": ids, "distinct": len(ids), "why": ""}


def test_the_names_are_those_written_when_the_step_was_added_or_measured_again():
    [fact] = step_facts([_record()], _logged(_lost(["S2", "S9"])), SAMPLE)
    assert fact["removed_ids"] == ["S2", "S9"] and fact["samples_removed"] == 2
    again = {"rows_before": 50, "rows_after": 20, "samples_removed": 1, "samples_note": "by the column sample_id", "samples_removed_ids": ["S7"]}
    [new] = step_facts([{**_record(), "remeasured": again}], _logged(_lost(["S2", "S9"])), SAMPLE)
    assert new["removed_ids"] == ["S7"], "the names of the new data, never those of the day the step was added"


def test_where_no_names_can_be_given_it_is_said_and_no_empty_list_stands_in_for_it():
    no_column = {"column": None, "ids": None, "distinct": None, "why": "no entity id column at this place"}
    old_measure = {**_record(), "remeasured": {"rows_before": 50, "rows_after": 20, "samples_removed": 3, "samples_note": "by the column sample_id"}}
    cases = [(step_facts([_record()], [], SAMPLE), "no record of this step"), (step_facts([_record()], _logged(no_column), SAMPLE), "no entity id column"),
             (step_facts([old_measure], [], SAMPLE), "names were not kept")]
    for [fact], words in cases:
        assert fact["removed_ids"] is None and words in fact["names_why"], fact
        [line] = removed_names_lines([fact], SAMPLE)
        assert line.startswith("Step 1: no names can be given (") and words in line
        assert words in card_removed(fact, SAMPLE)[0] and card_removed(fact, SAMPLE)[1] == ""


def test_a_step_that_only_removes_lines_names_nobody_and_a_column_drop_has_no_line():
    [fewer] = step_facts([_record()], _logged(_lost([])), SAMPLE)
    assert removed_names_lines([fewer], SAMPLE) == ["Step 1: none"] and card_removed(fewer, SAMPLE) == ("No sample lost all its rows at this place.", "")
    [drop] = step_facts([_record(action="drop_column", params={"column": "w"}, rows=(40, 40))], [], SAMPLE)
    assert removed_names_lines([drop], SAMPLE) == []


def test_the_export_holds_every_name_in_the_steps_file_and_a_short_list_in_the_report_and_none_at_a_figure(tmp_path, monkeypatch):
    kept = _written("T1:T")
    members, archive = _export(tmp_path, monkeypatch, [kept], logged=[(kept, _lost(MANY))])
    [entry] = yaml.safe_load(members["audit_steps.yaml"])["steps_by_place"]
    assert entry["removed_ids"] == MANY, "every name, as written"
    report = members["report.qmd"].decode()
    [line] = [x for x in report.splitlines() if x.startswith("- Step 1:")]
    shown = ", ".join(" ".join(n.split()) for n in MANY[:ID_DISPLAY])
    assert line == "- " + plain(f"Step 1: {shown} and 5 more: the whole list is in audit_steps.yaml, removed_ids of step {entry['id']}"), line
    assert plain("farm-15") not in report, "the rest is in the steps file only"
    assert "Entities with no row left" in report.replace("\\", "")
    # audit_log.jsonl holds them all, audit_log.md the short list and the file
    assert all(n.replace("\n", "\\n").replace('"', '\\"') in members["audit_log.jsonl"].decode() for n in MANY)
    assert "and 5 more: see audit_log.jsonl" in members["audit_log.md"].decode()
    # nothing at a figure: not the pictures (their metadata included), not the notes file, not the line or the caption of the report
    figure_files = {n: data for n, data in members.items() if "/plots/" in n or n.startswith("plots/")}
    assert any(n.endswith(".png") for n in figure_files) and any(n.endswith("_notes.txt") for n in figure_files), list(members)
    for name, data in figure_files.items():
        for named in ("Nordmann", "farm-00", "Ærø-Åse"):
            assert named.encode() not in data, (name, named)
    assert report.count("Nordmann") == 1 and report.count("farm-00") == 1, "the names stand under the audit table only"


@pytest.mark.parametrize("stored", ["abc", 5, ["S1", 5], None, {"S1": 1}])
def test_a_value_of_a_session_file_that_is_not_a_list_of_names_gives_no_names(stored):
    again = {"rows_before": 50, "rows_after": 20, "samples_removed": 2, "samples_note": "by the column sample_id", "samples_removed_ids": stored}
    [fact] = step_facts([{**_record(), "remeasured": again}], [], SAMPLE)
    assert fact["removed_ids"] is None and fact["names_why"], fact
    assert card_removed(fact, SAMPLE)[0].startswith("No sample names can be given")
    assert removed_names_lines([fact], SAMPLE)[0].startswith("Step 1: no names can be given")


def test_each_step_takes_the_names_of_its_own_record_by_step_and_place():
    records = [{**_record(), "id": "abc", "place": "T1:T"}, {**_record(), "id": "def", "place": "T1:T"}, {**_record(), "id": "abc", "place": "T1:M"}]
    logged = [{"event": L.EVENT_ADDED, "step_id": i, "place": p, "removed_ids": _lost([name])} for i, p, name in (("abc", "T1:T", "S1"), ("def", "T1:T", "S2"), ("abc", "T1:M", "S3"))]
    assert [f["removed_ids"] for f in step_facts(records, logged, SAMPLE)] == [["S1"], ["S2"], ["S3"]]


def test_the_log_record_of_steps_applied_again_holds_the_names(tmp_path):
    live_session(tmp_path, SESSION)
    result = mu.ReapplyResult([], [mu.StepOutcome("abc", "T1:T", "applied", (4, 3), None, samples=1, samples_ids=["S9"])], "m2", "h")
    assert record_steps_reapplied(tmp_path, {"session_id": SESSION}, "tiny", result) is None
    last = L.AuditLog(L.log_path(app_folder(tmp_path, "audit_logs"), SESSION)).read()[-1]
    assert last["step_results"][0]["removed_ids"] == ["S9"] and "after_removal" not in last


def test_a_svg_picture_holds_no_name(tmp_path, monkeypatch):
    from app.tests import test_audit_steps_table as harness
    real = harness._download_function
    monkeypatch.setattr(harness, "_download_function", lambda *a, **k: real(*a, **{**k, "extra_values": {"export_plot_format": "svg"}}))
    kept = _written("T1:T")
    members, _ = _export(tmp_path, monkeypatch, [kept], logged=[(kept, _lost(MANY))])
    pictures = {n: d for n, d in members.items() if n.endswith(".svg")}
    assert pictures, list(members)
    assert not [n for n, d in pictures.items() if b"Nordmann" in d or b"farm-00" in d]


def _card(world, monkeypatch, removed, damaged=False, extra=None):
    node = {**OTHER, **(extra or {})}
    home, _, _ = setup(world, monkeypatch, [node])
    session = "s_20261214T090000_abcdef"
    if removed is not None:
        log = L.AuditLog(L.log_path(app_folder(world.root / "user", "audit_logs"), session))
        log.open_if_new(session, "tiny", "", "", "")
        log.append(L.EVENT_ADDED, L.step_added_record(node, what_words="x", place_words="T", initials="AB", removed_ids=removed))
    if damaged:
        L.log_path(app_folder(world.root / "user", "audit_logs"), session).write_text("cut\n")
    audit_stack.define_server(mock.MagicMock(), home._output, mock.MagicMock(), active_cfg=lambda: home.cfg, active_collection_id=lambda: "T", home_mode=home.mode, home_state=home.home_state,
                              session_manager=mock.MagicMock(), notification_log=reactive.Value([]), bootloader=home.bootloader, open_recipe=home.open_recipe)
    with reactive.isolate():
        home.home_state.set({**home.home_state.get(), "session_id": session})
        return str(home.outputs["audit_nodes_tier3"]())


def test_the_step_card_names_what_the_step_removed_and_says_where_the_whole_list_is(world, monkeypatch):  # noqa: F811
    html = _card(world, monkeypatch, _lost(MANY))
    assert f"{len(MANY)} entities with no row left at this place" in html
    assert "&lt;b&gt;x&lt;/b&gt;" in html and "<b>x</b>" not in html, "a name is text, never markup"
    assert "and 5 more: the whole list is in audit_steps.yaml of an export" in html and "farm-15" not in html


def test_the_step_card_of_a_step_with_no_record_says_so(world, monkeypatch):  # noqa: F811
    assert "No entity names can be given" in _card(world, monkeypatch, None)


def test_the_step_card_says_that_a_damaged_log_cannot_be_read(world, monkeypatch):  # noqa: F811
    assert "No entity names can be given: the app could not read the audit log." in _card(world, monkeypatch, _lost(["S1"]), damaged=True)


class _ByClass(HTMLParser):
    """The text of every element of the card that has the class."""

    def __init__(self, wanted):
        super().__init__()
        self.wanted, self.found, self.open = wanted, [], []

    def handle_starttag(self, tag, attrs):
        here = self.wanted in (dict(attrs).get("class") or "").split()
        if here:
            self.found.append("")
        self.open.append((tag, len(self.found) - 1 if here else None))

    def handle_endtag(self, tag):
        while self.open and self.open.pop()[0] != tag:
            pass

    def handle_data(self, data):
        for _, index in self.open:
            if index is not None:
                self.found[index] += data


@pytest.mark.parametrize("ids", [[], ["S1"]], ids=["no-name-line", "names-behind-a-fold"])
def test_on_a_step_card_only_the_reason_has_the_class_of_the_reason(world, monkeypatch, ids):  # noqa: F811
    html = _card(world, monkeypatch, _lost(ids), extra={"reason": "seeded reason", NOTE_FIELD: "seeded note"})

    def texts(css_class):
        parser = _ByClass(css_class)
        parser.feed(html)
        return [" ".join(t.split()) for t in parser.found]

    assert texts("spv-audit-reason") == ["Reason: seeded reason"]
    assert texts("spv-audit-note") == ["Note at this place: seeded note"]
    [removed] = texts("spv-audit-removed")
    assert ("S1" if ids else "No entity lost all its rows") in removed


def test_the_note_and_the_removed_names_look_as_the_reason_does():
    css = Path("config/ui/theme.css").read_text()
    [selectors] = re.findall(r"^([^\n{]*\.spv-audit-reason\b[^\n{]*)\{", css, flags=re.M)
    assert {s.strip() for s in selectors.split(",")} == {".spv-audit-reason", ".spv-audit-note", ".spv-audit-removed"}
