"""What README.txt, report.qmd and audit_steps.yaml say of each audit step (ES-5; D-1292, D-1320, D-1335, D-1296, D-1290).

Proved, in words a person can check:
- every step is listed with what, where (the place), why (the reason), rows removed, samples removed, the plots affected by name and the date, in the README, the report and `audit_steps.yaml`;
- a row condition at tier 1 that removes some rows of a sample and keeps others shows rows removed > 0 and samples removed 0 (the two counts are not the same thing); a sample that lost all its rows counts;
- where the number cannot be given the table says why in plain words (a column drop, a place with no sample id column, a step the audit log has no record of); no number is made up;
- no text of the bundle names `audit_recipe` or the recipes folder, and there is no "Recipe as run" listing; the README says the session folder is not to be edited by hand;
- the report renders in HTML and Word (and in PDF when a LaTeX engine is installed).

Mutation index (each seen failing): MUTATION S1 `step_facts` reads samples from the rows (`rows_removed`) instead of the log; MUTATION S2 the README line leaves out the samples; MUTATION S3 the report table drops the
Samples removed column; MUTATION S4 the README lacks the "do not edit" session paragraph.

Run: PYTHONPATH=.:$(ls -d libs/*/src | tr '\\n' ':') ./.venv/bin/python -m pytest app/tests/test_audit_steps_table.py -q
"""
import io
import shutil
import subprocess
import zipfile

import polars as pl
import pytest
import yaml

from utils.entity_words import EntityWords
from app.tests.live_session import live_session
from app.modules.program_run import run_group
from app.modules import audit_log as L
from app.modules.app_root import app_folder
from app.modules.audit_add import stamp_added
from app.modules.audit_run import removed_ids
from app.modules.audit_steps_table import NO_LOG, NOT_REMEASURED_NOTE, readme_line, samples_removed_words, step_facts
from app.tests.audit_export_harness import FLAGS, audit_kwargs
from app.tests.test_export_unread_tables import Wide
from app.tests.test_cache_chain import bump
from app.tests.test_no_fixed_sample_word import WORD
from app.tests.test_export_download_path import _download_function, _run
from utils.table_keys import clear_data_analysis_recipe_cache
from app.tests.program_said import said

SESSION = "s_20261214T090000_abcdef"


SAMPLE = EntityWords("sample", "samples")      # these recipes count samples; the app takes the word from the recipe (`utils.entity_words`)


def step(place, reason="keep group A"):
    """A row filter on the column `group` of the export world `Wide` (T, read by the join C, plotted by p)."""
    from app.modules.session_manager import make_audit_step
    return make_audit_step("filter_row", {"column": "group", "op": "eq", "value": "A", "dtype": "String", "na": "remove"}, reason=reason, place=place, started_from="subtab_p")


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


class _Effect:
    rows_before, rows_after, columns_before, columns_after = 40, 12, 5, 5


def _record(place="T1:T", rows=(40, 12), action="filter_row", params=None, reason="keep A"):
    return {"id": "abc", "place": place, "place_words": "Table T (tier 1)", "action": action, "params": params or {"column": "group", "op": "eq", "value": "A", "dtype": "String", "na": "remove"},
            "reason": reason, "committed_at": "2026-12-14T10:00:00", "plots": ["p"], "rows_before": rows[0], "rows_after": rows[1]}


def _logged(removed, place="T1:T"):
    return [{"event": L.EVENT_ADDED, "step_id": "abc", "place": place, "removed_ids": removed}]


def test_some_rows_of_a_sample_removed_and_others_kept_is_rows_removed_and_no_sample():
    before = pl.LazyFrame({"sample_id": ["S1", "S1", "S2"], "group": ["A", "B", "A"]})
    after = before.filter(pl.col("group") == "A")
    lost = removed_ids(before, after, ["sample_id"])           # the audit log's own computation: S1 keeps a row, S2 keeps its row
    assert lost["distinct"] == 0
    [fact] = step_facts([_record(rows=(3, 2))], _logged(lost), SAMPLE)
    assert fact["rows_removed"] == 1 and fact["samples_removed"] == 0


def test_a_sample_that_lost_all_its_rows_is_counted():
    before = pl.LazyFrame({"sample_id": ["S1", "S1", "S2"], "group": ["B", "B", "A"]})
    lost = removed_ids(before, before.filter(pl.col("group") == "A"), ["sample_id"])
    [fact] = step_facts([_record(rows=(3, 1))], _logged(lost), SAMPLE)
    assert fact["rows_removed"] == 2 and fact["samples_removed"] == 1, "MUTATION S1: samples read from the rows would say 2"


def test_where_the_number_cannot_be_given_the_row_says_why():
    [none_logged] = step_facts([_record()], [], SAMPLE)
    assert none_logged["samples_removed"] is None and none_logged["samples_note"] == NO_LOG and none_logged["rows_removed"] == 28
    [no_column] = step_facts([_record()], _logged({"column": None, "ids": None, "distinct": None, "why": "no entity id column at this place"}), SAMPLE)
    assert no_column["samples_removed"] is None and "no entity id column at this place" in samples_removed_words(no_column)
    [drop] = step_facts([_record(action="drop_column", params={"column": "weight"}, rows=(40, 40))], [], SAMPLE)
    assert drop["rows_removed"] == 0 and drop["samples_removed"] == 0 and "a column drop removes no row" in samples_removed_words(drop)
    [unknown_rows] = step_facts([{k: v for k, v in _record().items() if k not in ("rows_before", "rows_after")}], _logged({"column": "sample_id", "ids": [], "distinct": 0, "why": ""}), SAMPLE)
    assert unknown_rows["rows_removed"] is None, "no rows stored: not invented"


def test_the_note_of_the_place_follows_the_reason_and_the_line_holds_every_field():
    [fact] = step_facts([{**_record(), "place_note": "second plate"}], _logged({"column": "sample_id", "ids": ["S1"], "distinct": 1, "why": ""}), SAMPLE)
    assert fact["why"] == "keep A Note at this place: second plate"
    line = readme_line(1, fact, SAMPLE)
    for part in ("Table T (tier 1)", "keep A", "rows removed: 28", "samples removed: 1", "plots affected: p", "date: 2026-12-14"):
        assert part in line, (part, line)


# ---- the real export -------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def _export(tmp_path, monkeypatch, nodes, logged=None, fmt=None, entity="", twin=""):
    world = Wide(tmp_path)
    if entity or twin:
        recipe = world.data_analysis_recipes_dir / "tiny.yaml"
        recipe.write_text(recipe.read_text().rstrip("\n") + "\n" + twin + entity)      # `twin`: one more plot, at the end of the last group
        bump(recipe)
        clear_data_analysis_recipe_cache()
    kwargs = audit_kwargs(world, nodes, in_audit=True)
    kwargs["home_state"].get()["session_id"] = live_session(world.root / "user", SESSION)
    if logged is not None:
        log = L.AuditLog(L.log_path(app_folder(world.root / "user", "audit_logs"), SESSION))
        log.open_if_new(SESSION, "tiny", "", "", "")
        for node, removed in logged:
            log.append(L.EVENT_ADDED, L.step_added_record(node, what_words="x", place_words="Table T (tier 1)", initials="AB", removed_ids=removed))
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    extra = {"extra_values": {"export_report_format": fmt}} if fmt else {}
    yielded = _run(_download_function(world, view, [], monkeypatch, flags=FLAGS, **extra, **kwargs))
    archive = zipfile.ZipFile(io.BytesIO(yielded[0]))
    assert "EXPORT_NOT_CREATED.txt" not in archive.namelist(), archive.namelist()
    return {n.split("/", 1)[-1]: archive.read(n) for n in archive.namelist()}, archive


def _written(place, reason="keep group A"):
    # make_audit_step stamps created_at with the real clock, and the date of the README line is read from it: pin it, or the test only passes on the day it was written
    [node] = stamp_added([{**step(place, reason=reason), "created_at": "2026-12-14T09:00:00"}], "2026-12-14T09:00:00", "AB", [place], {place: _Effect()})
    return node


def test_the_report_table_tells_two_plots_with_one_label_apart(tmp_path, monkeypatch):
    """Two plots with one `ui_label` get their id in brackets, as the panel "Samples" names them (`display_names`); the steps file keeps the ids."""
    kept = _written("T1:T")
    twin = "      p2:\n        ui_label: P\n        from: C\n        mapping: {x: group}\n        layers:\n          - name: plotnine_geom_bar\n            params: {}\n"
    members, _ = _export(tmp_path, monkeypatch, [kept], logged=[(kept, {"column": "sample_id", "ids": [], "distinct": 0, "why": ""})], twin=twin)
    row = next(line for line in members["report.qmd"].decode().splitlines() if line.startswith("| 1 |"))
    assert "| P (plot), P (p2) |" in row, row
    [entry] = yaml.safe_load(members["audit_steps.yaml"])["steps_by_place"]
    assert entry["plots_built_from_it"] == ["p", "p2"]


def test_the_readme_the_report_and_the_steps_file_name_every_step_with_its_counts(tmp_path, monkeypatch):
    kept = _written("T1:T", "keep group A")
    members, _ = _export(tmp_path, monkeypatch, [kept], logged=[(kept, {"column": "sample_id", "ids": [], "distinct": 0, "why": ""})])
    readme, report = members["README.txt"].decode(), members["report.qmd"].decode()
    assert "T1: T" in readme and "why: keep group A" in readme and "rows removed: 28" in readme and "entities removed: 0 (by the column sample_id)" in readme
    assert "plots affected: P (p)" in readme and "date: 2026-12-14" in readme, "MUTATION S2: a README line without the counts fails here"
    assert "| Step | What | Where | Why | Rows removed | Entities removed | Plots affected | Date |" in report, "MUTATION S3"
    row = next(line for line in report.splitlines() if line.startswith("| 1 |"))
    assert "T1: T" in row and "keep group A" in row and "| 28 |" in row and "0 (by the column sample_id)" in row and "| P |" in row and "2026-12-14" in row, "MUTATION S5: the report names a plot by its ui_label (D-0409)"
    [entry] = yaml.safe_load(members["audit_steps.yaml"])["steps_by_place"]
    assert entry["written_at"] == "T1:T" and entry["reason"] == "keep group A" and entry["rows_removed"] == 28 and entry["samples_removed"] == 0
    assert entry["plots_built_from_it"] == ["p"] and entry["date"] == "2026-12-14" and entry["what"]


def test_the_report_and_the_readme_count_in_the_word_of_the_recipe(tmp_path, monkeypatch):
    kept = _written("T1:T", "keep group A")
    members, _ = _export(tmp_path, monkeypatch, [kept], logged=[(kept, {"column": "sample_id", "ids": [], "distinct": 0, "why": ""})],
                         entity="\nentity:\n  noun: farm\n  plural: farms\n  population: T\n")
    readme, report = members["README.txt"].decode(), members["report.qmd"].decode()
    assert "farms removed: 0 (by the column sample_id)" in readme and "| Rows removed | Farms removed |" in report
    for text in (readme, report):
        assert not WORD.search(text), [line for line in text.splitlines() if WORD.search(line)]


def test_a_step_with_no_log_record_says_why_samples_are_not_given(tmp_path, monkeypatch):
    members, _ = _export(tmp_path, monkeypatch, [_written("T1:T")], logged=[])
    assert NO_LOG in members["README.txt"].decode() and NO_LOG in members["report.qmd"].decode()
    [entry] = yaml.safe_load(members["audit_steps.yaml"])["steps_by_place"]
    assert entry["samples_removed"] is None and entry["samples_removed_note"] == NO_LOG and entry["rows_removed"] == 28


def test_no_text_names_the_audit_recipe_or_the_recipes_folder_and_the_readme_says_do_not_edit_the_session(tmp_path, monkeypatch):
    members, _ = _export(tmp_path, monkeypatch, [_written("T1:T")], logged=[])
    for name in ("README.txt", "report.qmd", "audit_steps.yaml"):
        text = members[name].decode().lower()
        for banned in ("audit_recipe", "recipes folder", "recipe as run"):
            assert banned not in text, (name, banned)
    readme = members["README.txt"].decode()
    assert "Do not edit any file of this folder by hand" in readme, "MUTATION S4"


@pytest.mark.skipif(not shutil.which("quarto"), reason="rendering the report needs Quarto")
def test_the_report_with_the_steps_table_renders_in_html_word_and_pdf(tmp_path, monkeypatch):
    """One marked test (a render takes a minute or more): HTML and Word always, PDF when a LaTeX engine is installed (the table has eight columns)."""
    kept = _written("T1:T", "a long reason " * 6)
    members, archive = _export(tmp_path / "w", monkeypatch, [kept], logged=[(kept, {"column": "sample_id", "ids": [], "distinct": 0, "why": ""})], fmt="pdf")
    work = tmp_path / "render"
    (work / "_render").mkdir(parents=True)
    for plot in (n for n in archive.namelist() if "/plots/" in n and n.endswith(".png")):
        (work / "_render" / plot.rsplit("/", 1)[-1]).write_bytes(archive.read(plot))
    for name, data in members.items():
        if name.endswith((".lua", ".scss")):
            (work / name).write_bytes(data)
    (work / "report.qmd").write_bytes(members["report.qmd"])
    monkeypatch.undo()
    forms = ["html", "docx"] + (["pdf"] if (shutil.which("lualatex") or shutil.which("xelatex")) else [])
    for form in forms:
        result = run_group(["quarto", "render", "report.qmd", "--no-execute", "--to", form], cwd=work, encoding="utf-8", timeout=600)
        assert (work / f"report.{form}").exists(), (form, said(result))
    assert "Entities removed" in (work / "report.html").read_text(encoding="utf-8")


def test_a_remeasured_step_gives_both_counts_of_the_new_data_and_never_the_old_samples():
    """D-1338: after a metadata update the rows AND the distinct samples are the ones measured again (`remeasured`); the count of the day the step was added is not used and carries no note."""
    logged = _logged({"column": "sample_id", "ids": ["S1", "S2", "S3"], "distinct": 3, "why": ""})
    again = {"rows_before": 50, "rows_after": 20, "metadata_version": "v2", "samples_removed": 1, "samples_note": "by the column sample_id"}
    [fact] = step_facts([{**_record(rows=(40, 12)), "remeasured": again}], logged, SAMPLE)
    assert fact["rows_removed"] == 30, "the new rows, not 28 of the old measure"
    assert fact["samples_removed"] == 1, "the new samples, not the 3 of the step_added record (MUTATION R1: read the log)"
    assert samples_removed_words(fact) == "1 (by the column sample_id)" and "before the metadata update" not in samples_removed_words(fact)
    [zero] = step_facts([{**_record(rows=(40, 12)), "remeasured": {**again, "samples_removed": 0}}], logged, SAMPLE)
    assert zero["samples_removed"] == 0, "a re-measure that removes no sample says 0, not the old 3"
    [no_column] = step_facts([{**_record(rows=(40, 12)), "remeasured": {**again, "samples_removed": None, "samples_note": "not given: no entity id column at this place"}}], logged, SAMPLE)
    assert no_column["samples_removed"] is None and "no entity id column" in samples_removed_words(no_column)
    [old] = step_facts([{**_record(rows=(40, 12)), "remeasured": {"rows_before": 50, "rows_after": 20}}], logged, SAMPLE)
    assert old["samples_removed"] is None and old["samples_note"] == NOT_REMEASURED_NOTE.format(plural="samples"), "a re-measure with no samples is never filled from the old log"
    [plain] = step_facts([_record(rows=(40, 12))], logged, SAMPLE)
    assert plain["samples_removed"] == 3 and "before the metadata update" not in samples_removed_words(plain)
    [drop] = step_facts([{**_record(action="drop_column", params={"column": "w"}, rows=(40, 40)), "remeasured": {"rows_before": 50, "rows_after": 50}}], [], SAMPLE)
    assert drop["samples_removed"] == 0 and "a column drop removes no row" in samples_removed_words(drop)


def test_a_reason_of_several_lines_stays_on_its_own_line_of_the_readme(tmp_path, monkeypatch):
    """Nothing a person typed may look like another line of README.txt: the words stay, the line ends go. `audit_steps.yaml` keeps the reason as typed."""
    typed = "keep group A\n  9. forged step -- why: none\r\nforged\u2028heading"
    kept = _written("T1:T", typed)
    members, _ = _export(tmp_path, monkeypatch, [kept], logged=[(kept, {"column": "sample_id", "ids": [], "distinct": 0, "why": ""})])
    lines = members["README.txt"].decode().splitlines()
    step_line, = [line for line in lines if line.startswith("  1. ")]
    assert "why: keep group A   9. forged step -- why: none forged heading -- rows removed: 28" in step_line, step_line
    assert not [line for line in lines if line.lstrip().startswith(("9.", "forged", "heading"))], lines
    assert yaml.safe_load(members["audit_steps.yaml"])["steps_by_place"][0]["reason"] == typed
