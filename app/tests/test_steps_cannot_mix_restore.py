"""Steps cannot mix across datasets, at RESTORE (S1; Eve 2026-11-28: "A restore should use data that were used"; M727: a register per main dataset).

A Restore of a session made on OTHER MAIN DATA is refused: nothing of the session reaches the state (no steps, no overrides, no ghost file name); one error says what the session's data were
and what the data now loaded are, and what the user can do. The rule is the pure function `session_data_refusal` over the register (tested first, headless); the handler is tested through
the same screen harness as the other Restore tests. Successor of `test_restore_on_other_data_refused.py` (the interim guard of the key-named session).

THE METADATA IS DIFFERENT (Eve 2026-11-28): the table `metadata_schema` is updatable; when only it differs the Restore goes on, with one notice.

Mutation index (each seen failing):
  MUTATION G1a  `session_data_refusal` returns None for other main data (the old warning-only behaviour)
  MUTATION G1b  the handler ignores the refusal and goes on (the steps are applied again)
  MUTATION G1c  a missing comparison is taken as "same" (the careful answer is to refuse)
  MUTATION G1d  the metadata is treated as data (a metadata-only difference is refused)
  MUTATION G1e  an edited record (hash that does not follow from its per-file hashes) is trusted

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_steps_cannot_mix_restore.py -q
"""
import hashlib

from shiny import reactive

from app.modules.import_switch import Uploads
from app.modules import session_register as sr
from app.modules.session_manager import session_data_refusal, session_metadata_change
from app.tests.register_seed import data_files
from app.tests.test_session_errors_visible import KEY, RESTORE, Screen
from app.tests.test_session_unreadable_files_told import _save


def _register(tmp_path, **kw):
    files = data_files(tmp_path / "first", **kw)
    return sr.new_register("tiny", "a" * 64, files, session_id=KEY), files


# -- the pure rule ------------------------------------------------------------------------------------------------------

def test_the_same_data_is_allowed(tmp_path):
    register, files = _register(tmp_path)
    assert session_data_refusal(register, files, uploads=Uploads(True, True)) is None


def test_other_main_data_is_refused_and_names_the_table_that_differs_on_both_sides(tmp_path):
    register, files = _register(tmp_path)
    other = data_files(tmp_path / "second", main="sample_id\tgene\nS9\tmecA\n")
    text = session_data_refusal(register, other, uploads=Uploads(True, True))            # MUTATION G1a fails here
    assert text and "was made on other data" in text and "not restored" in text
    assert f"amr (amr.tsv, " in text and f", hash {files['amr']['sha256'][:8]})" in text and f", hash {other['amr']['sha256'][:8]})" in text, text
    assert text.index("amr.tsv") < text.index(files['amr']['sha256'][:8]), "the name first, the short hash after it"
    assert len(__import__("re").findall(r"amr \(amr\.tsv, \d{4}-\d\d-\d\d, hash ", text)) == 2, "the date is there on both sides"
    assert "metadata_schema" not in text, "a table that did not change is not listed"
    assert ". Suggestion: upload the same data files again" in text and "start a new session" in text
    assert "carry" not in text.lower(), "nothing promises a later feature"


def test_a_table_added_or_missing_is_refused_and_named(tmp_path):
    register, files = _register(tmp_path)
    without = {k: v for k, v in files.items() if k != "amr"}
    assert "amr (" in session_data_refusal(register, without, uploads=Uploads(True, True)) and "no such file" in session_data_refusal(register, without, uploads=Uploads(True, True))
    more = {**files, "extra": {"path": "/x/extra.tsv", "sha256": "9" * 64}}
    assert "extra (extra.tsv, no date, hash 99999999)" in session_data_refusal(register, more, uploads=Uploads(True, True))


def test_a_comparison_that_cannot_be_made_is_refused(tmp_path):
    register, files = _register(tmp_path)
    for current in (None, {}):
        text = session_data_refusal(register, current, uploads=Uploads(True, True))         # MUTATION G1c fails here
        assert text and "could not be compared" in text and "load the recipe and its data" in text, text


def test_an_edited_record_is_not_trusted_even_when_the_files_look_equal(tmp_path):
    """The reviewer's note: the overall hash differing while every per-file hash is equal must not pass as 'the metadata only'."""
    register, files = _register(tmp_path)
    register["main_data"]["data_hash"] = hashlib.sha256(b"edited").hexdigest()      # the record's hash no longer follows from its files
    text = session_data_refusal(register, files, uploads=Uploads(True, True))               # MUTATION G1e fails here
    assert text and "not consistent" in text and "delete the session" in text, text


# -- the metadata is updatable (Eve 2026-11-28) ---------------------------------------------------------------------------

def test_only_the_metadata_differs_is_not_refused_and_the_change_is_named(tmp_path):
    register, files = _register(tmp_path)
    now = data_files(tmp_path / "second", meta="sample_id\tspecies\nS1\tdog\nS2\tcat\n")
    now["amr"] = files["amr"]
    assert session_data_refusal(register, now, uploads=Uploads(True, True)) is None          # MUTATION G1d fails here
    old, new = session_metadata_change(register, now)
    assert old == files["metadata_schema"]["sha256"][:8] and new == now["metadata_schema"]["sha256"][:8]


def test_a_data_file_and_the_metadata_both_differ_is_refused_and_lists_the_data_only(tmp_path):
    register, files = _register(tmp_path)
    now = data_files(tmp_path / "second", main="sample_id\tgene\nS9\tmecA\n", meta="sample_id\tspecies\nS1\tdog\n")
    text = session_data_refusal(register, now, uploads=Uploads(True, True))
    assert text and "amr (" in text and "metadata_schema" not in text, text


def test_the_metadata_missing_now_is_a_metadata_change_not_a_refusal(tmp_path):
    register, files = _register(tmp_path)
    now = {k: v for k, v in files.items() if k != "metadata_schema"}
    assert session_data_refusal(register, now, uploads=Uploads(True, True)) is None
    assert session_metadata_change(register, now)[1] == "no metadata file"


def test_no_metadata_change_when_the_metadata_is_the_same(tmp_path):
    register, files = _register(tmp_path)
    assert session_metadata_change(register, files) is None


# -- the handler --------------------------------------------------------------------------------------------------------

def _restore(tmp_path, monkeypatch, files):
    screen = Screen(tmp_path, monkeypatch, {RESTORE: 1})
    _save(screen.manager, "steps made on the first data")
    with reactive.isolate():
        screen.home_state.set({"data_analysis_recipe_sha256": "a" * 64, "data_files": files})
    screen.run("_handle_session_actions")
    with reactive.isolate():
        return screen, screen.home_state.get()


def test_restore_on_other_data_is_refused_and_nothing_reaches_the_state(tmp_path, monkeypatch):
    other = data_files(tmp_path / "second", main="sample_id\tgene\nS9\tmecA\n")
    screen, state = _restore(tmp_path, monkeypatch, other)
    errors = screen.texts("error")
    assert len(errors) == 1 and "other data" in errors[0], screen.notes
    assert not state.get("audit_pipeline") and "t3_ghost_file" not in state and "session_id" not in state, "MUTATION G1b fails here: nothing of the session is applied"
    assert screen.texts("message") == [], "no 'Session restored'"


def test_restore_on_the_same_data_applies_the_steps_without_a_data_warning(tmp_path, monkeypatch):
    """The control."""
    screen = Screen(tmp_path, monkeypatch, {RESTORE: 1})
    _save(screen.manager, "steps")
    screen.run("_handle_session_actions")
    assert screen.texts("warning") == [] and screen.texts("error") == []
    with reactive.isolate():
        state = screen.home_state.get()
    assert len(state["audit_pipeline"]) == 1 and state["session_id"] == KEY, "the view is on the restored session: the next save goes there"


def test_the_handler_restores_when_only_the_metadata_differs_and_says_so_once(tmp_path, monkeypatch):
    screen = Screen(tmp_path, monkeypatch, {RESTORE: 1})
    _save(screen.manager, "kept steps")
    now = {**screen.files, **data_files(tmp_path / "meta2", meta="sample_id\tspecies\nS1\tdog\n")}      # the metadata is completed
    now["amr"] = screen.files["amr"]
    with reactive.isolate():
        screen.home_state.set({"data_analysis_recipe_sha256": "a" * 64, "data_files": now})
    screen.run("_handle_session_actions")
    warnings = screen.texts("warning")
    assert len(warnings) == 1 and "other metadata" in warnings[0], screen.notes
    with reactive.isolate():
        assert len(screen.home_state.get()["audit_pipeline"]) == 1, "the steps are restored"
    assert screen.texts("error") == []
