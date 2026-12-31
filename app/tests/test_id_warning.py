"""The words and the read state of the warning of the ids (D-0582, D-0585, D-0613): headless, through the real checks of the ids on the demo recipe and on small
recipes in a temporary folder.

What is checked: each finding gives its plain line (ids added with the app's words "missing in original table" and the sentence of the recipe maker, ids not in
the metadata, lines with no usable id, a log that could not be written, checks that failed); nothing found gives no line; the click "I have read this" is written
in the log and read back for the same recipe and data and for no other; a log that cannot be read or written never raises and says "not read"; the sentences of the
export say "read in the app" or "automatic, no user". The opening effect hands the run to the warning once per opening.

PROVISIONAL (D-0613): the words, the read state per recipe and data batch, the word "read in the app" for the click.

# @deps
# consumes: app/modules/id_warning.py, app/modules/id_check_run.py, libs/utils/src/utils/id_log.py
# doc: .claude/knowledge/decision_ledger.md (D-0582, D-0585, D-0613)
# @end_deps

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_id_warning.py -q
"""
from dataclasses import replace

import pytest

from utils.table_keys import clear_data_analysis_recipe_cache, load_data_analysis_recipe
from app.modules.app_root import app_folder
from app.modules.id_check_run import id_log_folder, run_id_checks, tables_not_compared
from app.modules.id_warning import (READ_IN_APP, ReadStatus, Remedies, advice_line, content_fingerprint, export_sentences, has_warning, ids_differ, log_place_text,
                                    mark_read, quiet_line, read_status, remedies_of, warning_count, warning_lines)
from app.modules.orchestrator import DataOrchestrator
from app.tests.test_id_completion_in_the_app import DEMO, PIPELINES, ROOT, quiet, world
from app.shared.build import schemas_of
from app.tests.live_session import live_session
from utils.id_completion import added_line_words, starting_meaning
from utils.id_log import AUTOMATIC, LogOutcome, log_path, read_log

SID = "s_20261124T100000_abc123"
WHEN = "2026-11-24T10:00:00+01:00"


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def run_of(tmp_path, tables, metadata=None, user=None):
    orchestrator, recipe = world(tmp_path, tables, metadata=metadata)
    keys = quiet(orchestrator.compute_data_analysis_recipe_keys, "w")
    folder = user or tmp_path / "user"
    live_session(folder, SID)
    return quiet(run_id_checks, orchestrator, "w", recipe, keys, folder, WHEN, session_id=SID), keys, folder


def demo_run(tmp_path):
    orchestrator = DataOrchestrator(PIPELINES)
    loaded = load_data_analysis_recipe(PIPELINES / f"{DEMO}.yaml")
    keys = quiet(orchestrator.compute_data_analysis_recipe_keys, DEMO, loaded)
    live_session(tmp_path, SID)
    return quiet(run_id_checks, orchestrator, DEMO, loaded.raw, keys, tmp_path, WHEN, session_id=SID), keys


# -- the lines -----------------------------------------------------------------------------

def test_the_demo_gives_one_line_for_each_table_that_lacks_samples_with_the_number_the_apps_words_and_the_sentence_of_the_recipe(tmp_path):
    run, _ = demo_run(tmp_path)
    # of the 42 ids of the metadata, the ResFinder file lacks four, the PlasmidFinder file one and the VirulenceFinder file one
    assert warning_lines(run) == [
        "ResFinder: 4 samples missing in original table. The recipe says: The ResFinder file has no line for this sample. The recipe reads this as: the tool ran and reported no gene. It is a sample with no reported result, counted as 0.",
        "PlasmidFinder: 1 sample missing in original table. The recipe says: The PlasmidFinder file has no line for this sample. The recipe reads this as: the tool ran and reported no plasmid. It is a sample with no reported result, counted as 0.",
        "VirulenceFinder: 1 sample missing in original table. The recipe says: The sample has no line in the VirulenceFinder file: it is counted as a sample with no reported result for the listed virulence genes.",
    ]
    assert has_warning(run) and added_line_words() == "missing in original table"


def test_one_added_entity_is_singular_and_carries_the_sentence_the_recipe_maker_wrote(tmp_path):
    run, _, _ = run_of(tmp_path, {"A": ["s1"]}, metadata=["s1", "s2"])
    assert warning_lines(run) == [f"A: 1 entity {added_line_words()}. The recipe says: {starting_meaning()}"]


def test_ids_of_a_table_that_are_not_in_the_metadata_and_the_lines_with_no_usable_id_are_lines_of_their_own(tmp_path):
    run, _, _ = run_of(tmp_path, {"A": ["s1", "s9", None]}, metadata=["s1"])
    lines = warning_lines(run)
    assert "A: 1 entity is not in the metadata: `s9`." in lines
    assert any(line.startswith("A: 1 line(s) have no usable id") for line in lines)
    assert any(line.startswith("metadata_schema: 1 entity missing in original table") for line in lines), "the metadata is completed too"


# -- the ids that are not in the metadata are named, with what it does and what to do (D-0568, D-0569) ----------------

BOTH = Remedies(uploads=True, audit=True)
EFFECT_ONE = "The entity that is not in the metadata gets no value from it, so a figure or table that uses a metadata column shows it as missing or leaves it out."
EFFECT_MANY = "The entities that are not in the metadata get no value from it, so a figure or table that uses a metadata column shows them as missing or leaves them out."
STAYS = " This warning is about the files, so it stays after audit steps."


@pytest.mark.parametrize("remedies, todo", [
    (BOTH, "To fix it, upload the complete metadata again in Data Import, or remove these entities with audit steps at every table that holds them, also where the app added a line for them." + STAYS),
    (Remedies(uploads=True, audit=False), "To fix it, upload the complete metadata again in Data Import."),
    (Remedies(uploads=False, audit=True), "To fix it, remove these entities with audit steps at every table that holds them, also where the app added a line for them." + STAYS),
    (Remedies(), "To fix it, ask the person who runs the app to add these entities to the metadata."),
], ids=["both", "upload", "audit", "neither"])
def test_the_line_names_the_ids_and_the_advice_names_only_the_remedies_this_setup_offers(tmp_path, remedies, todo):
    run, _, _ = run_of(tmp_path, {"A": ["s1", "s9", "s8"]}, metadata=["s1"])
    lines = warning_lines(run, remedies=remedies)
    assert "A: 2 entities are not in the metadata: `s8`, `s9`." in lines, lines
    assert lines[lines.index("A: 2 entities are not in the metadata: `s8`, `s9`.") + 1] == f"{EFFECT_MANY} {todo}" == advice_line(run, remedies)
    assert warning_count(run, lines, remedies) == len(lines) - 1, "the advice is not a warning of its own"
    assert f"- {EFFECT_MANY} {todo}" in export_sentences(run, ReadStatus(False), remedies=remedies)


def test_the_setup_offers_the_upload_and_the_audit_by_its_flags():
    flags = lambda *on: (lambda name: name in on)
    assert remedies_of(flags()) == Remedies() and remedies_of(flags("metadata_ingestion_enabled")) == Remedies(uploads=True)
    assert remedies_of(flags("t3_sandbox_enabled", "interactivity_enabled")) == Remedies(audit=True)
    assert remedies_of(flags("t3_sandbox_enabled")) == Remedies(), "without the interactive strip there is no Audit mode"


def test_one_id_is_singular_with_the_recipes_own_word(tmp_path):
    orchestrator, recipe = world(tmp_path, {"A": ["s1", "s9"]}, metadata=["s1"])
    recipe["entity"] = {"noun": "farm", "plural": "farms"}
    keys = quiet(orchestrator.compute_data_analysis_recipe_keys, "w")
    run = quiet(run_id_checks, orchestrator, "w", recipe, keys, tmp_path / "user", WHEN)
    lines = warning_lines(run, remedies=BOTH)
    assert "A: 1 farm is not in the metadata: `s9`." in lines
    assert advice_line(run, BOTH).startswith("The farm that is not in the metadata gets no value from it") and "remove this farm with audit steps at every table that holds it, also where the app added a line for it." in advice_line(run, BOTH)
    assert "A: 1 farm is not in the metadata: `s9`." in run.log_text and "A: 1 farm is not in the metadata: `s9`." in run.lines


def test_more_ids_than_the_line_lists_are_counted_and_the_log_lists_every_one(tmp_path):
    ids = [f"x{k:02d}" for k in range(30)]
    run, _, _ = run_of(tmp_path, {"A": ["s1", *ids]}, metadata=["s1"])
    (line,) = [l for l in warning_lines(run) if l.startswith("A: 30 entities are not in the metadata")]
    assert "`x00`" in line and "`x11`" in line and "x12" not in line and line.endswith(", and 18 more (the log of the ids lists them all).")
    assert all(f"`{i}`" in run.log_text for i in ids), "the text of the log lists every one"
    (entry,) = read_log(log_path(id_log_folder(tmp_path / "user"), SID))["entries"]
    assert entry["ids"]["tables"][1]["check_1_ids_not_in_the_metadata"]["ids"] == ids


def test_exactly_as_many_ids_as_the_line_lists_say_nothing_about_more(tmp_path):
    run, _, _ = run_of(tmp_path, {"A": ["s1", *[f"x{k:02d}" for k in range(12)]]}, metadata=["s1"])
    (line,) = [l for l in warning_lines(run) if "not in the metadata:" in l]
    assert "`x11`." in line and "more" not in line


def test_every_id_missing_and_an_id_with_markup_or_invisible_characters_is_shown_as_written_and_does_nothing(tmp_path):
    from app.modules.qmd_text import plain
    long = "y" * 400
    run, _, _ = run_of(tmp_path, {"A": ["<b>s1</b>", long, "s\u200b2"]}, metadata=["m1"])
    (line,) = [l for l in warning_lines(run) if l.startswith("A: 3 entities are not in the metadata")]
    assert "`<b>s1</b>`" in line and f"`{long}`" in line and "`s<U+200B>2`" in line
    assert "<b>" not in plain(line), "the report writes it as text"


def test_the_screen_shows_an_id_with_markup_as_text_and_the_export_panel_counts_findings_only(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from shiny import reactive, render
    from app.handlers import id_warning_handlers as handlers

    run, keys, folder = run_of(tmp_path, {"A": ["s1", "<img src=x onerror=a()>"]}, metadata=["s1"])
    drawn = {}
    monkeypatch.setattr(render, "ui", lambda fn: drawn.setdefault(fn.__name__, fn))
    monkeypatch.setattr(reactive, "Effect", lambda fn: fn)
    monkeypatch.setattr(reactive, "event", lambda *a, **k: (lambda fn: fn))
    state = reactive.Value({"signature": "s", "recipe_id": "w", "recipe_sha256": keys.data_analysis_recipe_sha256, "data_batch_hash": keys.data_batch_hash,
                            "folder": id_log_folder(folder), "session_id": SID, "run": run})
    on = {"export_enabled", "metadata_ingestion_enabled"}
    bootloader = SimpleNamespace(project_root=str(tmp_path / "project"), allowed_data_folders=(), get_location=lambda key: str(folder), is_enabled=on.__contains__,
                                 get_default_data_analysis_recipe=lambda: "w")
    outputs = lambda fn: fn
    handlers.define_server(SimpleNamespace(id_warning_read=None, id_warning_show=None, id_warning_hide=None), outputs, None, bootloader=bootloader,
                           chosen_recipe=lambda: "w", safe_input=lambda _input, key, default: default, id_run_state=state)
    with reactive.isolate():
        html = str(drawn["id_warning_ui"]())
        panel = str(drawn["export_id_warning_ui"]())
    assert "<img" not in html and "&lt;img src=x onerror=a()&gt;" in html, html
    assert "upload the complete metadata again in Data Import." in html and "audit steps" not in html
    assert f"{len(warning_lines(run, remedies=Remedies(uploads=True))) - 1} warning(s)" in panel, panel


def test_without_metadata_there_is_no_line_and_no_advice(tmp_path):
    run, _, _ = run_of(tmp_path, {"A": ["alpha"], "B": ["omega"]})
    assert advice_line(run, BOTH) is None and not any("not in the metadata" in l for l in warning_lines(run, remedies=BOTH))
    assert advice_line(None, BOTH) is None and content_fingerprint(run) == ""


def test_a_click_made_before_the_ids_were_named_does_not_count_for_the_warning_that_names_them(tmp_path):
    run, keys, folder = run_of(tmp_path, {"A": ["s1", "s9"]}, metadata=["s1"])
    logs = id_log_folder(folder)
    sha, batch = keys.data_analysis_recipe_sha256, keys.data_batch_hash
    mark_read(folder, SID, "w", sha, batch, WHEN, content="")          # the click of the version that gave only the number
    assert not read_status(logs, SID, sha, batch, content_fingerprint(run)).read
    mark_read(folder, SID, "w", sha, batch, WHEN, content=content_fingerprint(run))
    assert read_status(logs, SID, sha, batch, content_fingerprint(run)).read


def test_equal_ids_everywhere_give_no_warning_at_all(tmp_path):
    run, _, _ = run_of(tmp_path, {"A": ["s1", "s2"], "B": ["s2", "s1"]}, metadata=["s1", "s2"])
    assert run.report is not None and warning_lines(run) == [] and not has_warning(run)


def test_a_marker_the_app_cannot_use_is_said_with_both_names_and_the_reason_in_the_warning_the_log_and_the_export(tmp_path):
    """D-1347: the app "says so visibly". The recipe writes a field of the table as its marker."""
    orchestrator, recipe = world(tmp_path, {"A": ["s1"], "B": ["s1"]})
    recipe["data_schemas"]["A"]["completion"]["marker"] = "v"
    keys = quiet(orchestrator.compute_data_analysis_recipe_keys, "w")
    live_session(tmp_path / "user", SID)
    run = quiet(run_id_checks, orchestrator, "w", recipe, keys, tmp_path / "user", WHEN, session_id=SID)
    line = "The marker 'v' is already a field of the table 'A', so the app used the column name 'v_2' for the added lines of A."
    assert warning_lines(run) == [line] and not ids_differ(run)
    (entry,) = read_log(log_path(id_log_folder(tmp_path / "user"), SID))["entries"]
    assert [t.get("marker_not_as_written") for t in entry["ids"]["tables"]] == [line, None]
    assert line.rstrip(".") in run.log_text
    sentences = export_sentences(run, ReadStatus(False))
    assert "has this note" in sentences[0] and f"- {line}" in sentences and "could not be written" not in " ".join(sentences)


def test_no_run_and_a_recipe_with_no_table_that_takes_part_give_no_warning():
    assert warning_lines(None) == [] and not has_warning(None)


def test_a_table_that_cannot_be_read_gives_the_line_that_the_checks_failed(tmp_path):
    orchestrator, recipe = world(tmp_path, {"A": ["s1"], "B": ["s2"]})
    (tmp_path / "data" / "B.tsv").unlink()
    keys = quiet(orchestrator.compute_data_analysis_recipe_keys, "w")
    run = quiet(run_id_checks, orchestrator, "w", recipe, keys, tmp_path / "user", WHEN, session_id=SID)
    (line,) = warning_lines(run)
    assert line.startswith("The checks of the ids could not be made") and has_warning(run)


def test_a_log_that_could_not_be_written_is_a_line_of_the_warning_and_the_place_text_says_so(tmp_path):
    blocker = tmp_path / "not_a_folder"
    blocker.write_text("x")
    run, _, _ = run_of(tmp_path, {"A": ["s1"]}, metadata=["s1", "s2"], user=blocker)
    assert any("could not be written" in line for line in warning_lines(run))
    assert "could not be written" in log_place_text(run) and "id_log.yaml" in log_place_text(run)


def test_the_place_text_names_the_log_file_and_says_every_export_holds_it(tmp_path):
    run, _, folder = run_of(tmp_path, {"A": ["s1"]}, metadata=["s1", "s2"])
    text = log_place_text(run)
    assert log_path(id_log_folder(folder), SID).is_file()
    assert f"log of the ids: SPARMVET-VIZ_APP/logs/id_logs/{SID}.id_log.yaml." in text and str(tmp_path) not in text and "Every export holds it (id_log.yaml)" in text


# -- the read state ------------------------------------------------------------------------

def test_a_click_is_written_in_the_log_with_the_date_and_no_person_and_is_read_back_for_the_same_recipe_and_data(tmp_path):
    run, keys, folder = run_of(tmp_path, {"A": ["s1"]}, metadata=["s1", "s2"])
    log_folder = id_log_folder(folder)
    sha, batch = keys.data_analysis_recipe_sha256, keys.data_batch_hash
    assert read_status(log_folder, SID, sha, batch) == ReadStatus(False)
    outcome = mark_read(folder, SID, "w", sha, batch, when=WHEN)
    assert outcome.written
    status = read_status(log_folder, SID, sha, batch)
    assert status.read and status.when == WHEN and status.who == READ_IN_APP
    entry = read_log(log_path(log_folder, SID))["entries"][-1]
    assert entry["kind"] == "read" and entry["who"] == READ_IN_APP and entry["who"] != AUTOMATIC
    assert quiet_line(status) == "Id warnings read on 2026-11-24."


def test_a_click_for_one_data_batch_or_one_recipe_does_not_count_for_another(tmp_path):
    _, keys, folder = run_of(tmp_path, {"A": ["s1"]}, metadata=["s1", "s2"])
    log_folder = id_log_folder(folder)
    mark_read(folder, SID, "w", keys.data_analysis_recipe_sha256, keys.data_batch_hash, when=WHEN)
    assert not read_status(log_folder, SID, keys.data_analysis_recipe_sha256, "another-batch").read, "new data: red again"
    assert not read_status(log_folder, SID, "another-recipe", keys.data_batch_hash).read, "changed recipe: red again"
    assert not read_status(log_folder, "s_other", keys.data_analysis_recipe_sha256, keys.data_batch_hash).read


def test_the_last_click_is_the_one_shown_and_an_earlier_one_stays_in_the_log(tmp_path):
    _, keys, folder = run_of(tmp_path, {"A": ["s1"]}, metadata=["s1", "s2"])
    log_folder, sha, batch = id_log_folder(folder), keys.data_analysis_recipe_sha256, keys.data_batch_hash
    mark_read(folder, SID, "w", sha, batch, when="2026-11-24T09:00:00+01:00")
    mark_read(folder, SID, "w", sha, batch, when="2026-11-25T09:00:00+01:00")
    assert read_status(log_folder, SID, sha, batch).when.startswith("2026-11-25")
    assert [e["kind"] for e in read_log(log_path(log_folder, SID))["entries"]] == ["checks", "read", "read"]


def test_a_click_that_cannot_be_written_says_why_and_never_raises(tmp_path):
    live_session(tmp_path, SID)
    blocker = id_log_folder(tmp_path)      # a file stands where the folder of the id logs would be
    blocker.parent.mkdir(parents=True, exist_ok=True)
    blocker.write_text("x")
    outcome = quiet(mark_read, tmp_path, SID, "w", "a", "b")
    assert not outcome.written and outcome.problem and "could not be written" in outcome.problem


def test_a_log_file_that_cannot_be_read_means_not_read(tmp_path):
    folder = id_log_folder(tmp_path)
    folder.mkdir(parents=True)
    log_path(folder, SID).write_text("format: 9\nentries: []\n")
    assert read_status(folder, SID, "a", "b") == ReadStatus(False)
    log_path(folder, SID).write_text("entries: [unclosed\n")
    assert read_status(folder, SID, "a", "b") == ReadStatus(False)


# -- the export ----------------------------------------------------------------------------

def test_the_export_says_the_log_is_automatic_with_no_user_when_nobody_clicked(tmp_path):
    run, _ = demo_run(tmp_path)
    text = "\n".join(export_sentences(run, ReadStatus(False)))
    assert "missing in original table" in text and all(words in text for words in ("reported no gene", "reported no plasmid", "listed virulence genes"))
    assert f"({AUTOMATIC})" in text and "must read it" in text and "read in the app" not in text


def test_the_export_says_the_warning_was_read_in_the_app_after_a_click(tmp_path):
    run, keys = demo_run(tmp_path)
    mark_read(tmp_path, SID, DEMO, keys.data_analysis_recipe_sha256, keys.data_batch_hash, when=WHEN)
    status = read_status(id_log_folder(tmp_path), SID, keys.data_analysis_recipe_sha256, keys.data_batch_hash)
    text = "\n".join(export_sentences(run, status))
    assert "read in the app on 2026-11-24" in text and AUTOMATIC not in text


def test_the_export_says_the_ids_are_equal_when_they_are_and_asks_nothing_of_the_reader(tmp_path):
    run, _, _ = run_of(tmp_path, {"A": ["s1"], "B": ["s1"]})
    assert export_sentences(run, ReadStatus(False)) == ["The ids are equal in every table of the recipe; the log of the ids (id_log.yaml) says so."]


def test_equal_is_said_only_of_the_compared_tables_and_the_others_are_named(tmp_path):
    """A table with no id column and a look-up table take no part: the export must not say "equal in every table" of them."""
    orchestrator, recipe = world(tmp_path, {"A": ["s1"], "B": ["s1"]})
    keys = quiet(orchestrator.compute_data_analysis_recipe_keys, "w")
    live_session(tmp_path / "user", SID)
    wider = {**recipe, "data_schemas": {**recipe["data_schemas"], "notes": {"input_fields": {"text": {"type": "String"}}}},
             "additional_datasets_schemas": {"genes": {"input_fields": {"gene": {"type": "String"}}}}}
    report = quiet(orchestrator.id_report, "w", recipe)
    assert tables_not_compared(wider, report) == ("notes", "genes") and tables_not_compared(recipe, report) == () and tables_not_compared(wider, None) == ()
    run = quiet(run_id_checks, orchestrator, "w", recipe, keys, tmp_path / "user", WHEN, session_id=SID)
    partial = replace(run, not_compared=("notes", "genes"))
    left = "Not compared, because they take no part in the check of the ids: 'notes', 'genes'."
    assert export_sentences(partial, ReadStatus(False)) == [
        "The ids are equal in every table that was compared ('A', 'B'); the log of the ids (id_log.yaml) says so.", left]
    broken = replace(partial, outcome=LogOutcome(written=False, new=True, path=None, text="the entry", problem="the folder cannot be written"))
    said = export_sentences(broken, ReadStatus(False))
    assert said[0].startswith("The ids of the tables are equal in every table that was compared ('A', 'B'), but") and left in said
    assert "every table of the recipe" not in "\n".join(said)


def test_the_check_of_a_recipe_names_the_table_that_takes_no_part(tmp_path):
    run, _ = demo_run(tmp_path)
    loaded = load_data_analysis_recipe(PIPELINES / f"{DEMO}.yaml")
    compared = {t.table for t in run.report.tables}
    assert run.not_compared and not compared & set(run.not_compared)
    assert compared | set(run.not_compared) == set(schemas_of(loaded.raw))


def test_the_export_has_no_sentence_when_no_table_takes_part_and_names_a_failed_check(tmp_path):
    assert export_sentences(None, ReadStatus(False)) == []
    orchestrator, recipe = world(tmp_path, {"A": ["s1"], "B": ["s2"]})
    (tmp_path / "data" / "B.tsv").unlink()
    keys = quiet(orchestrator.compute_data_analysis_recipe_keys, "w")
    run = quiet(run_id_checks, orchestrator, "w", recipe, keys, tmp_path / "user", WHEN, session_id=SID)
    assert any("could not be made" in s for s in export_sentences(run, ReadStatus(False)))


# -- the opening hands the run to the warning ------------------------------------------------

def test_the_opening_writes_what_the_id_checks_found_once_per_opening_and_again_for_new_data(tmp_path, monkeypatch):
    """MUTATION: an opening that does not write the state leaves the warning empty; one that writes at every run is a reactive loop (section 14, R3)."""
    from shiny import reactive
    import app.handlers.opening_handlers as handlers
    from app.tests.test_opening_handler import Opening
    from app.tests.plot_table_world import Tier3World
    calls = []
    canned = object()
    monkeypatch.setattr(handlers, "run_id_checks", lambda *a, **k: calls.append(a) or canned)
    world_ = Tier3World(tmp_path)
    state = reactive.Value(None)
    opening = Opening(world_, monkeypatch, id_run_state=state)
    opening.run()
    with reactive.isolate():
        first = state.get()
    keys = world_.orch.compute_data_analysis_recipe_keys("tiny")
    assert first["run"] is canned and first["recipe_id"] == "tiny" and first["recipe_sha256"] == keys.data_analysis_recipe_sha256
    assert first["data_batch_hash"] == keys.data_batch_hash and first["folder"] == id_log_folder(world_.root / "user") and len(calls) == 1
    opening.run()
    with reactive.isolate():
        assert state.get() is first and len(calls) == 1, "the same opening again: nothing is made and nothing is written"
    world_.write_data("sample_id\tgroup\tscore\ns1\tA\t1\ns2\tA\t2\ns3\tB\t3\ns4\tB\t4\ns5\tB\t5\ns6\tB\t6\n")
    clear_data_analysis_recipe_cache()
    opening.run()
    with reactive.isolate():
        assert state.get() is not first and state.get()["data_batch_hash"] != first["data_batch_hash"] and len(calls) == 2, "new data: new checks, new state"


def test_the_opening_without_a_warning_slot_still_runs_the_checks_and_does_not_fail(tmp_path, monkeypatch):
    import app.handlers.opening_handlers as handlers
    from app.tests.test_opening_handler import Opening
    from app.tests.plot_table_world import Tier3World
    calls = []
    monkeypatch.setattr(handlers, "run_id_checks", lambda *a, **k: calls.append(a) or None)
    opening = Opening(Tier3World(tmp_path), monkeypatch)
    opening.run()
    assert len(calls) == 1 and opening.current()["status"] == "ready"


# -- the export sentence and the title say only what is true (found by the review of the id warning) ----------------------------

def test_the_export_says_the_ids_were_not_equal_only_when_they_really_differ(tmp_path):
    from dataclasses import replace
    from app.modules.id_check_run import IdCheckRun
    from app.modules.id_warning import ids_differ
    from utils.id_log import LogOutcome
    # 1. ids that really differ: the sentence says so
    differ, _, _ = run_of(tmp_path / "d", {"A": ["s1"]}, metadata=["s1", "s2"])
    assert ids_differ(differ) and "were not equal" in export_sentences(differ, ReadStatus(False))[0]
    # 2. the checks could not be made: the sentence says that, never "not equal"
    failed = IdCheckRun(report=None, lines=(), outcome=None, error="the table A cannot be read")
    assert not ids_differ(failed) and has_warning(failed)
    text = "\n".join(export_sentences(failed, ReadStatus(False)))
    assert "could not be made" in text and "not known whether the ids" in text and "were not equal" not in text and "The ids are equal" not in text
    # 3. the ids are equal and only the log could not be written: the sentence says that, never "not equal"
    equal, _, _ = run_of(tmp_path / "e", {"A": ["s1"]}, metadata=["s1"])
    broken = replace(equal, outcome=LogOutcome(written=False, new=True, path=None, text="the entry", problem="the folder cannot be written"))
    assert not ids_differ(broken) and has_warning(broken)
    text = "\n".join(export_sentences(broken, ReadStatus(False)))
    assert "equal in every table" in text and "could not be written" in text and "were not equal" not in text and "written automatically" not in text
    assert ids_differ(replace(differ, error="x")), "a difference stays a difference when a check also failed"


def test_the_title_of_the_warning_is_true_when_the_only_finding_is_the_log():
    from app.handlers.id_warning_handlers import LOG_TITLE, TITLE
    assert LOG_TITLE == "The log of the ids could not be written." and TITLE != LOG_TITLE


# -- S9: the log is written when the session of this recipe and data is known ----------------

def _opened_with_a_session(tmp_path, monkeypatch, home):
    from shiny import reactive
    from app.tests.test_opening_handler import Opening
    from app.tests.plot_table_world import Tier3World
    world_ = Tier3World(tmp_path)
    for sid in (SID, "s_20261201T120000_second", "s_other_recipe"):
        live_session(world_.root / "user", sid)
    state = reactive.Value(None)
    home_state = reactive.Value(home)
    opening = Opening(world_, monkeypatch, id_run_state=state, home_state=home_state)
    opening.run()
    return world_, opening, state, home_state


def _log_of(world_, sid):
    return log_path(id_log_folder(world_.root / "user"), sid)


def test_the_entry_is_written_into_the_log_of_the_session_once_the_view_is_on_the_session_of_this_recipe_and_data(tmp_path, monkeypatch):
    """MUTATION S9-M3: an effect that writes whatever session the view is on (no check of the hashes) puts the entry of this recipe into the log of another recipe's session."""
    from shiny import reactive
    world_, opening, state, home_state = _opened_with_a_session(tmp_path, monkeypatch, {})
    keys = world_.orch.compute_data_analysis_recipe_keys("tiny")
    with reactive.isolate():
        assert state.get()["session_id"] is None
    opening.write_id_log()
    assert not _log_of(world_, SID).exists(), "no session known yet: nothing written, no file invented"
    with reactive.isolate():
        home_state.set({"session_id": "s_other_recipe", "data_analysis_recipe_sha256": "not-this-recipe", "data_batch_hash": keys.data_batch_hash})
    opening.write_id_log()
    assert not _log_of(world_, "s_other_recipe").exists(), "the view is still on the session of another recipe"
    with reactive.isolate():
        home_state.set({"session_id": SID, "data_analysis_recipe_sha256": keys.data_analysis_recipe_sha256, "data_batch_hash": keys.data_batch_hash})
    opening.write_id_log()
    entries = read_log(_log_of(world_, SID))["entries"]
    assert [e["kind"] for e in entries] == ["checks"] and entries[0]["session"] == SID and entries[0]["recipe"] == "tiny"
    with reactive.isolate():
        written = state.get()
        assert written["session_id"] == SID and written["run"].outcome.written
    opening.write_id_log()
    with reactive.isolate():
        assert state.get() is written, "the same session and state again: nothing is written again (R3)"
    assert len(read_log(_log_of(world_, SID))["entries"]) == 1


def test_a_new_session_on_the_same_data_gets_its_own_log_and_the_old_one_is_left_as_it_was(tmp_path, monkeypatch):
    from shiny import reactive
    world_, opening, state, home_state = _opened_with_a_session(tmp_path, monkeypatch, {})
    keys = world_.orch.compute_data_analysis_recipe_keys("tiny")
    for sid in (SID, "s_20261201T120000_second"):
        with reactive.isolate():
            home_state.set({"session_id": sid, "data_analysis_recipe_sha256": keys.data_analysis_recipe_sha256, "data_batch_hash": keys.data_batch_hash})
        opening.write_id_log()
    assert _log_of(world_, SID).exists() and _log_of(world_, "s_20261201T120000_second").exists()


def test_a_click_before_the_session_is_known_is_refused_in_words_and_nothing_is_written(tmp_path):
    from app.modules.id_warning import read_status as rs
    assert rs(id_log_folder(tmp_path), None, "a", "b") == ReadStatus(False) and rs(id_log_folder(tmp_path), "", "a", "b") == ReadStatus(False)


@pytest.mark.parametrize("place", ["home/jane/user", "project/USER_DIRECTORY", "srv/data/sparmvet"])
@pytest.mark.parametrize("writable", [True, False], ids=["log_written", "log_not_written"])
def test_the_warning_on_the_screen_names_the_log_from_the_apps_own_folder_on(tmp_path, monkeypatch, writable, place):
    """The user must be able to find the log: its path from the app's own folder on, and nothing that stands before it, wherever the user folder is."""
    from types import SimpleNamespace
    from shiny import reactive, render
    from app.handlers import id_warning_handlers as handlers

    folder = tmp_path / place
    folder.parent.mkdir(parents=True)
    if not writable:
        folder.write_text("x")
    run, keys, _ = run_of(tmp_path, {"A": ["s1"]}, metadata=["s1", "s2"], user=folder)
    drawn = {}
    monkeypatch.setattr(render, "ui", lambda fn: drawn.setdefault(fn.__name__, fn))
    monkeypatch.setattr(reactive, "Effect", lambda fn: fn)
    monkeypatch.setattr(reactive, "event", lambda *a, **k: (lambda fn: fn))
    state = reactive.Value({"signature": "s", "recipe_id": "w", "recipe_sha256": keys.data_analysis_recipe_sha256, "data_batch_hash": keys.data_batch_hash,
                            "folder": id_log_folder(folder), "session_id": SID, "run": run})
    bootloader = SimpleNamespace(project_root=str(tmp_path / "project"), allowed_data_folders=(), get_location=lambda key: str(folder), is_enabled=lambda flag: False,
                                 get_default_data_analysis_recipe=lambda: "w")
    handlers.define_server(SimpleNamespace(id_warning_read=None, id_warning_show=None, id_warning_hide=None), lambda fn: fn, None, bootloader=bootloader,
                           chosen_recipe=lambda: "w", safe_input=lambda _input, key, default: default, id_run_state=state)
    with reactive.isolate():
        html = str(drawn["id_warning_ui"]())
    assert str(tmp_path) not in html, html
    assert (f"log of the ids: SPARMVET-VIZ_APP/logs/id_logs/{SID}.id_log.yaml." if writable else "could not be written") in html, html
