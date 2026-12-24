"""The branches of the metadata-update check of Data Import that the happy-path tests do not reach (.claude/design/spaces/HOME.md section 16; session_register.md slices S7, S8; D-0985, D-0986, D-0763).

Same world as `test_metadata_update.py` (a recipe `w`: data table A, a metadata file, a join and a plot): the check is run on real files, and only the orchestrator's reading of the ids
or of the source files is made to fail. What matters is what the user is told and that a rule is never skipped in silence when it cannot be read.
"""
import pytest
import yaml

from app.modules import data_import_check as dic
from app.tests.test_metadata_update import META, World, _fresh_cache  # noqa: F401 - the autouse fixture
from utils.errors import SPARMVET_Error
from utils.recipe_check import check_recipe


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


def test_a_recipe_with_no_metadata_participant_in_the_ids_has_a_context_that_says_nothing_was_compared(world, monkeypatch):
    monkeypatch.setattr(world.orch, "ids_as_read", lambda recipe_id, skip=(): ([], {}))
    context = dic._metadata_update_context(world.orch, "w", [world.upload(META)], world.orch.dataset_schemas("w"), {})
    assert context.no_id and not context.problem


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


# -- METADATA-UPDATE-ID-CHECK-SKIPPED: a metadata update whose ids cannot be compared is accepted, never without a word --------------------------------------------------

def _unmark_metadata_id(world):
    """The recipe `w` with no `is_entity_id` on the metadata (and so no `completion`): the recipe check accepts it, and the app cannot know which ids the metadata holds."""
    path = world.recipes / "w.yaml"
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    for field in raw["metadata_schema"]["input_fields"].values():
        field.pop("is_entity_id", None)
    raw["metadata_schema"].pop("completion", None)
    path.write_text(yaml.safe_dump(raw, sort_keys=False), encoding="utf-8")
    assert [f for f in check_recipe(yaml.safe_load(path.read_text(encoding="utf-8"))).problems if f.severity == "E"] == []


def test_a_metadata_update_whose_ids_cannot_be_checked_is_accepted_and_says_so(world):
    _unmark_metadata_id(world)
    (verdict,) = world.check(world.upload(META + "s9\tNO\t2009\n"))      # a new id: refused when the ids can be read
    assert verdict.ok, verdict.error
    assert len(verdict.warnings) == 1, verdict.warnings
    assert "The ids in 'meta_v2.tsv' were NOT compared with your data" in verdict.warnings[0]
    assert "is_entity_id" in verdict.warnings[0]


def test_the_warning_of_unchecked_ids_is_not_given_to_another_table(world):
    _unmark_metadata_id(world)
    (verdict,) = world.check(world.upload("sample_id\tvalue\ns1\t5\ns2\t2\ns3\t3\n", ds_id="A", name="A.tsv"))
    assert verdict.ok and verdict.warnings == ()
