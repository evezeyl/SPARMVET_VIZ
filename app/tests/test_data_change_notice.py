"""The sentence HOME shows when a data file changed says what really happens (STALE-KEY-STORE-1, "case D").

Before it said "re-assembling". The first test runs the situation the sentence describes and checks every claim of the
words against the real behaviour; the others check the form Eve asked for (what happened, then "Suggestion: ...").

Mutation index (grep "MUTATION"): M10 = the branch "the tables follow the data" of the notice is always true
(`notice_after_data_change` returns the "follows" sentence whatever the keys) -> test_the_view_follows_the_data_only_when_...

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_data_change_notice.py -q
"""
import re
from pathlib import Path

import pytest

from app.handlers.export_handlers import changed_since_view
from utils.table_keys import clear_data_analysis_recipe_cache
from app.modules.data_change_notice import data_files_changed_notice, notice_after_data_change
from app.shared.build import inputs_changed_during_build_notice
from app.tests.test_cache_chain import World

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def test_the_words_of_a_data_file_changed_after_the_page_loaded_are_true(tmp_path):
    w = World(tmp_path)
    view = w.orch.compute_data_analysis_recipe_keys("tiny")
    assert len(w.orch.materialize_tier1("tiny", "C", w.anchor, keys=view).collect()) == 3
    w.write_data("sample_id\tgroup\ns1\tA\ns2\tA\ns3\tB\ns4\tA\n")             # a pipeline replaces the file
    # "the tables and plots on screen can still come from the earlier file"
    assert len(w.orch.materialize_tier1("tiny", "C", w.anchor, keys=view).collect()) == 3
    # "the export is refused until the page is reloaded": the export compares the keys of the view with the keys now
    now = w.orch.compute_data_analysis_recipe_keys("tiny")
    assert changed_since_view(view, now) == ["the data files"]
    # "reload the page to read the current files": a new page computes new keys and reads the new file
    assert len(w.orch.materialize_tier1("tiny", "C", w.anchor, keys=now).collect()) == 4
    assert changed_since_view(now, w.orch.compute_data_analysis_recipe_keys("tiny")) == []


@pytest.mark.parametrize("follows", [True, False])
def test_the_sentence_says_what_happened_then_a_suggestion(follows):
    text = data_files_changed_notice(follows)
    happened, _, suggestion = text.partition(" Suggestion: ")
    assert happened.startswith("A source data file of this project changed") and suggestion
    assert "re-assembl" not in text.lower(), "nothing is re-assembled by HOME; the old word must not come back"


def test_the_sentence_after_an_outside_change_names_the_reload_and_the_export():
    text = data_files_changed_notice(False)
    assert "reload" in text and "export is refused" in text and "earlier file" in text
    assert "rebuilt" not in text, "the tables are not rebuilt in this case, so the words must not say so"


def test_the_sentence_after_an_import_of_this_session_says_the_tables_are_rebuilt():
    text = data_files_changed_notice(True)
    assert "rebuilt from the new files" in text and "export is refused" not in text


def test_the_view_follows_the_data_only_when_its_keys_describe_the_files_on_disk():
    """MUTATION M10: the decision HOME takes (home_theater.py, `_sync_session_provenance`) is this function; always-true must fail here."""
    assert notice_after_data_change("hash-now", "hash-now") == data_files_changed_notice(True)       # after an import of this session
    assert notice_after_data_change("hash-before", "hash-now") == data_files_changed_notice(False)   # changed from outside
    assert notice_after_data_change(None, "hash-now") == data_files_changed_notice(False)            # keys unreadable: the careful answer
    assert notice_after_data_change("", "") == data_files_changed_notice(True), "no data files on both sides is the same state"


@pytest.mark.parametrize("what", ["the data files changed", "the data analysis recipe changed",
                                  "the data analysis recipe can no longer be read (a line of the file is broken)"])
def test_the_notice_of_a_table_built_while_its_inputs_changed_says_what_then_a_suggestion(what):
    text = inputs_changed_during_build_notice(what)
    happened, _, suggestion = text.partition(" Suggestion: ")
    assert what in happened and "may not match the files" in happened and happened.startswith("While a table was being built")
    assert "reload the page (F5)" in suggestion


def test_home_tells_the_notice_when_the_orchestrator_reports_a_change():
    """The handler passes `_tell_inputs_changed` at every place where HOME builds a table: the one reader of a place (`_original_place_lf`: tier 1, a named T2, a named T3, the table a plot reads,
    D-1466) and two reads of a tier 1 (the open table and the data check). The count of the calls to `materialize_*` equals the count of the tells, so a new build that forgets it fails here."""
    source = (ROOT / "app" / "handlers" / "home_theater.py").read_text()
    builds = len(re.findall(r"orchestrator\.materialize_(?:tier1|tier2|tier3|plot_table)\(", source))
    assert builds == 6 and source.count("on_inputs_changed=_tell_inputs_changed") == builds
    assert "def _audit_readers" in source and source.index("def _audit_readers") < source.rindex("on_inputs_changed=_tell_inputs_changed"), "the readers of the item shown tell the change too"
    assert "data_change_notice_for(cur.get(\"data_files\"), new_data_files, view_dbh, new_dbh)" in source and "view_dbh = _data_analysis_recipe_keys().data_batch_hash" in source
    assert "inputs_changed_during_build_notice(change.text)" in source and "after_flush_then_flush(session, show)" in source


# -- walk W6: a hash that differs is not always a file that changed -----------------------------------------------------------------------------------------------------
def _files(**tables):
    return {t: {"path": p, "sha256": h} for t, (p, h) in tables.items()}


SESSION = _files(amr=("user/session_1/amr.tsv", "aaa"), meta=("user/session_1/meta.tsv", "bbb"))


def test_no_file_read_now_says_no_file_changed():
    """After "Delete session" the view reads no file until the example-data question is answered: the old sentence "A source data file changed ... rebuilt from the new files" was untrue."""
    from app.modules.data_change_notice import NO_DATA, data_change, data_change_notice_for
    assert data_change(SESSION, {}) == NO_DATA
    assert data_change_notice_for(SESSION, {}, "old", "") is None


def test_other_files_with_the_same_content_change_nothing_and_say_nothing():
    """The session's copy and the recipe's own file hold the same bytes: no result changes, so no notice (the case that must stay silent)."""
    from app.modules.data_change_notice import SAME, data_change, data_change_notice_for
    template = _files(amr=("testing/data/amr.tsv", "aaa"), meta=("testing/data/meta.tsv", "bbb"))
    assert data_change(SESSION, template) == SAME
    assert data_change_notice_for(SESSION, template, "old", "new") is None


def test_other_files_with_other_content_are_told_in_true_words():
    from app.modules.data_change_notice import OTHER_DATA, data_change, data_change_notice_for
    template = _files(amr=("testing/data/amr.tsv", "zzz"), meta=("testing/data/meta.tsv", "bbb"))
    assert data_change(SESSION, template) == OTHER_DATA
    words = data_change_notice_for(SESSION, template, "old", "new")
    assert "other data files" in words and "amr" in words and "1 of its 2 table" in words and "Suggestion:" in words
    assert "A source data file of this project changed" not in words, "no file of this project changed: the view reads other files"
    assert "for example" not in words and "recipe" not in words, "the cause is not one case: an upload, a metadata update and a Restore reach this sentence too"


def test_other_files_say_the_view_is_behind_when_its_keys_are_those_of_the_earlier_files():
    """A pipeline hands in a file at another path while the page is open: the keys of the view are still the earlier ones, so the tables on screen are too (the same test as for an edited file)."""
    from app.modules.data_change_notice import data_change_notice_for
    other = _files(amr=("pipeline/amr.tsv", "zzz"), meta=("user/session_1/meta.tsv", "bbb"))
    behind = data_change_notice_for(SESSION, other, "old", "new")
    assert "reload the page (F5)" in behind and "export is refused" in behind and "can still come from the earlier files" in behind
    assert data_change_notice_for(SESSION, other, None, "new") == behind, "keys unreadable: the careful answer"
    follows = data_change_notice_for(SESSION, other, "new", "new")
    assert "reload" not in follows and "built from these files" in follows


def test_a_missing_file_is_named_and_not_told_as_a_changed_file():
    """HOME's gate names a missing file only when a recipe is chosen (`Bootloader.data_status`); when a file goes while the recipe is open nothing else speaks, and the tables on screen are stale."""
    from app.modules.data_change_notice import MISSING_FILE, data_change, data_change_notice_for
    gone = _files(amr=("user/session_1/amr.tsv", "MISSING:amr"), meta=("user/session_1/meta.tsv", "bbb"))
    assert data_change(SESSION, gone) == MISSING_FILE
    behind = data_change_notice_for(SESSION, gone, "old", "new")
    assert "A data file of this project is missing: amr (user/session_1/amr.tsv)." in behind and "meta" not in behind
    assert "earlier file" in behind and "export is refused" in behind and "reload the page (F5)" in behind and "rebuilt" not in behind
    follows = data_change_notice_for(SESSION, gone, "new", "new")
    assert "cannot be built" in follows and "export is refused" not in follows and "amr (user/session_1/amr.tsv)" in follows


def test_the_same_file_with_other_content_keeps_the_old_notice_that_protects_the_result():
    """A file edited in place under the view: exactly the case the notice was made for (it is not silenced)."""
    from app.modules.data_change_notice import EDITED, data_change, data_change_notice_for
    edited = _files(amr=("user/session_1/amr.tsv", "zzz"), meta=("user/session_1/meta.tsv", "bbb"))
    assert data_change(SESSION, edited) == EDITED
    assert data_change_notice_for(SESSION, edited, "old", "new").startswith("A source data file of this project changed")


def test_nothing_known_about_the_earlier_files_keeps_the_careful_old_notice():
    from app.modules.data_change_notice import EDITED, data_change
    assert data_change(None, SESSION) == EDITED and data_change({}, SESSION) == EDITED


def test_another_set_of_tables_is_other_data():
    from app.modules.data_change_notice import OTHER_DATA, data_change, read_other_data_notice
    fewer = _files(amr=("user/session_1/amr.tsv", "aaa"))
    assert data_change(SESSION, fewer) == OTHER_DATA
    words = read_other_data_notice(SESSION, fewer)
    assert "1 table(s) are not read any more: meta" in words and "hold other content" not in words      # the table that is still read is not counted as different
