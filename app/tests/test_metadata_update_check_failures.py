"""The branches of the metadata-update check of Data Import that the happy-path tests do not reach (.claude/design/spaces/HOME.md section 16; session_register.md slices S7, S8; D-0985, D-0986, D-0763).

Same world as `test_metadata_update.py` (a recipe `w`: data table A, a metadata file, a join and a plot): the check is run on real files, and only the orchestrator's reading of the ids
or of the source files is made to fail. What matters is what the user is told and that a rule is never skipped in silence when it cannot be read.
"""
import pytest

from app.modules import data_import_check as dic
from app.tests.test_metadata_update import META, World, _fresh_cache  # noqa: F401 - the autouse fixture
from utils.errors import SPARMVET_Error


@pytest.fixture
def world(tmp_path):
    return World(tmp_path)


def test_ids_that_cannot_be_read_refuse_the_metadata_file_with_the_reason_and_the_way_out(world, monkeypatch):
    def broken(recipe_id, skip=()):
        raise ValueError("a data file is not readable as a table")
    monkeypatch.setattr(world.orch, "ids_as_read", broken)
    (verdict,) = world.check(world.upload(META.replace("NO\t2003", "FI\t2003")))
    assert not verdict.ok
    assert "The ids of the data this session reads now cannot be read, so the metadata update cannot be checked against them: a data file is not readable as a table" in verdict.error
    assert "Check the data files of the session, then upload the metadata again." in verdict.error


def test_a_file_that_is_not_the_metadata_is_not_judged_by_the_ids_that_cannot_be_read(world, monkeypatch):
    """The rule of the ids is the metadata's: another dataset is checked as before, whatever the ids."""
    def broken(recipe_id, skip=()):
        raise ValueError("unreadable")
    monkeypatch.setattr(world.orch, "ids_as_read", broken)
    (verdict,) = world.check(world.upload("sample_id\tvalue\ns1\tabc\n", ds_id="A", name="A.tsv"))
    assert not verdict.ok and "cannot be read, so the metadata update" not in verdict.error


def test_when_the_files_of_the_session_cannot_be_listed_the_metadata_update_is_refused_with_the_reason(world, monkeypatch):
    """The files can be listed for the check of the shared files and no longer when the rule of the ids reads them: the file is not checked as an ordinary one in silence."""
    listed = world.orch.get_source_files
    calls = []

    def once(recipe_id):
        calls.append(recipe_id)
        if len(calls) == 2:
            raise SPARMVET_Error("the session's files cannot be listed")
        return listed(recipe_id)
    monkeypatch.setattr(world.orch, "get_source_files", once)
    (verdict,) = world.check(world.upload(META + "s9\tNO\t2009\n"))
    assert not verdict.ok
    assert "The data files of this session cannot be listed, so the metadata update cannot be checked: " in verdict.error
    assert "the session's files cannot be listed" in verdict.error
    assert "Check the data files of the session, then upload the metadata again." in verdict.error


def test_a_recipe_with_no_metadata_participant_in_the_ids_refuses_the_update_never_lets_it_in_unchecked(world, monkeypatch):
    monkeypatch.setattr(world.orch, "ids_as_read", lambda recipe_id, skip=(): ([], {}))
    (verdict,) = world.check(world.upload(META + "s9\tNO\t2009\n"))
    assert not verdict.ok and "does not say which column of the metadata holds the ids" in verdict.error and "is_entity_id" in verdict.error


@pytest.mark.parametrize("other", ["", "no_such_dataset"])
def test_a_second_file_with_no_valid_dataset_is_refused_by_itself_and_the_metadata_is_still_judged_by_the_ids(world, other):
    """A file with no dataset (or an unknown one) is told so in its own words; it neither blocks nor lets through the metadata file beside it."""
    stray = world.upload("x\n1\n", ds_id=other, name="stray.tsv")
    bad_meta = world.upload(META + "s9\tNO\t2009\n")
    stray_verdict, meta_verdict = world.check(stray, bad_meta)
    assert not stray_verdict.ok and ("No dataset selected." in stray_verdict.error or "has no dataset 'no_such_dataset'" in stray_verdict.error)
    assert not meta_verdict.ok and "'s9'" in meta_verdict.error and "not ids of this session" in meta_verdict.error
    good_meta = world.upload(META.replace("NO\t2003", "FI\t2003"))
    assert world.check(stray, good_meta)[1].ok
