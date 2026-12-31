"""HOME's warning about ids that look alike (slice TL2, task ID-LOOKALIKE-WARN-1; D-1287, D-1205, D-1178 (its rule that HOME changes no id), D-1190, D-0951, D-0996).

What is checked, through the real engine path on small recipes and on every shipped recipe:
- the id report holds every kind of look-alike of `utils.value_variants` and the screen lines say each kind once, strongest section first (Sure, Likely, Possible check,
  Similar spelling, Excel date), each closed by the pointer to TEST_LAB only where the deployment offers it ("Correct them at the source" otherwise);
- HOME changes no id: the tables the build reads and the data files have the same bytes with and without the warning;
- the shipped recipes (the example data of the repository) hold no look-alike ids, so their id logs do not change; a log entry with groups carries them;
- the warning blocks nothing and is part of "the ids differ".

PROVISIONAL: every word of the lines (listed in the report of the slice).

# @deps
# consumes: app/modules/id_warning.py, app/modules/id_check_run.py, libs/utils/src/utils/id_completion.py, libs/utils/src/utils/id_log.py, libs/utils/src/utils/value_variants.py
# doc: .claude/knowledge/decision_ledger.md (D-1287, D-1205, D-1178, D-1190)
# @end_deps

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_id_lookalike_warning.py -q
"""
import hashlib

import yaml
from pathlib import Path

import pytest

from app.modules import id_warning
from app.modules.id_check_run import IdCheckRun, id_log_folder
from app.tests.live_session import live_session
from app.modules.id_warning import POINTER_SOURCE, POINTER_TEST_LAB, ReadStatus, export_sentences, has_warning, ids_differ, warning_lines
from app.modules.orchestrator import DataOrchestrator
from app.tests.test_id_completion_in_the_app import PIPELINES, SHIPPED, quiet, table_of, world
from utils import value_variants as vv
from utils.id_completion import lookalike_lines, report_lines
from utils.id_log import build_entry, entry_text
from utils.table_keys import clear_data_analysis_recipe_cache, load_data_analysis_recipe

ZW = "\u200b"
NFD = "A\u030a7"
NFC = "\u00c57"
META = ["S010", "S-009", "S01", "S001", "Sx01", "2-Sep", NFC]
AMR = ["s010", "S009", "S001", NFD]


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def run_of(report):
    return IdCheckRun(report, tuple(report_lines(report)), None)


def the_world(tmp_path, tables=None, metadata=None):
    orchestrator, recipe = world(tmp_path, tables or {"A": AMR}, metadata=META if metadata is None else metadata)
    return orchestrator, recipe, quiet(orchestrator.id_report, "w", recipe)


def sha(frame):
    return hashlib.sha256(frame.write_csv().encode("utf-8")).hexdigest()


# ---- the report holds every kind

def test_the_report_holds_every_kind_of_the_shared_function(tmp_path):
    _, _, report = the_world(tmp_path)
    kinds = {g.kind for g in report.lookalikes}
    assert kinds == {"invisible_or_form", "capitals", "separator_missing", "leading_zeros", "similar_spelling", "excel_date"}
    assert [vv.ALL_KINDS.index(g.kind) for g in report.lookalikes] == sorted(vv.ALL_KINDS.index(g.kind) for g in report.lookalikes), "strongest kind first"
    assert report.check3_ok, "the look-alike ids do not disturb the three checks of the ids"


def test_each_group_names_its_tables(tmp_path):
    _, _, report = the_world(tmp_path)
    capitals = next(g for g in report.lookalikes if g.kind == "capitals")
    assert {(m.value, m.places) for m in capitals.members} == {("S010", (("metadata_schema", None),)), ("s010", (("A", None),))}


def test_a_recipe_with_equal_ids_has_no_group_and_no_line(tmp_path):
    _, _, report = the_world(tmp_path, {"A": ["S1", "S2"]}, ["S1", "S2"])
    assert report.lookalikes == () and report.lookalikes_skipped is None and lookalike_lines(report, "x") == []
    assert "lookalike_ids" not in report.as_dict()


def test_a_look_alike_inside_one_table_is_found(tmp_path):
    # S1 and S1<ZW> are two ids of the metadata, not a repeat: only the groups see it
    _, _, report = the_world(tmp_path, {"A": ["S1"]}, ["S1", "S1" + ZW])
    assert [g.kind for g in report.lookalikes if {m.value for m in g.members} == {"S1", "S1" + ZW}] == ["invisible_or_form"]


# ---- one line per kind, strongest section first, with the pointer where TEST_LAB is offered

def test_one_line_per_kind_strongest_section_first(tmp_path):
    _, _, report = the_world(tmp_path)
    lines = [line for line in warning_lines(run_of(report), True) if line.split(":")[0] in {"Sure", "Likely", "Possible, check", "Similar spelling", "Excel date (possible, check)"}]
    sections = [line.split(":")[0] for line in lines]
    assert sections == ["Sure", "Sure", "Possible, check", "Possible, check", "Similar spelling", "Excel date (possible, check)"]
    assert len(lines) == len({g.kind for g in report.lookalikes}), "one line per kind of detection, none for a kind that was not found"


def test_one_group_that_holds_another_still_has_its_own_line(tmp_path):
    _, _, report = the_world(tmp_path, {"A": ["s1"]}, ["S1", "S1" + ZW])
    lines = warning_lines(run_of(report), True)
    assert any(l.startswith("Sure: These look the same") for l in lines) and any(l.startswith("Sure: Only capitals differ") for l in lines)


def test_the_pointer_to_test_lab_only_where_the_deployment_offers_it(tmp_path):
    _, _, report = the_world(tmp_path)
    with_lab = [l for l in warning_lines(run_of(report), True) if "look" in l or "capitals" in l or "Excel" in l]
    without = [l for l in warning_lines(run_of(report), False) if "look" in l or "capitals" in l or "Excel" in l]
    assert with_lab and all(l.endswith(POINTER_TEST_LAB) for l in with_lab) and not any("Test Lab" in l for l in without)
    assert without and all(l.endswith(POINTER_SOURCE) for l in without) and "Correct them at the source" in without[0]
    assert POINTER_TEST_LAB.startswith("HOME changes no id.") and POINTER_SOURCE.startswith("HOME changes no id.")


def test_the_warning_is_part_of_the_ids_differ_and_blocks_nothing(tmp_path):
    _, _, report = the_world(tmp_path, {"A": ["S1"]}, ["S1", "s1"])
    run = run_of(report)
    assert has_warning(run) and ids_differ(run)
    text = "\n".join(export_sentences(run, ReadStatus(False), True))
    assert "were not equal" in text and "Only capitals differ" in text and POINTER_TEST_LAB in text
    assert "Correct them at the source" in "\n".join(export_sentences(run, ReadStatus(False), False))


def test_too_many_ids_to_compare_is_said_and_nothing_else_is_lost(tmp_path, monkeypatch):
    monkeypatch.setattr(vv, "SIMILAR_CAP", 1)
    _, _, report = the_world(tmp_path, {"A": ["S1", "S2"]}, ["S1", "S3", "S4", "S5"])
    assert report.lookalikes_skipped and any("similar spellings were not looked for" in l for l in warning_lines(run_of(report), True))
    assert report.as_dict()["lookalike_ids_not_looked_for"] == report.lookalikes_skipped


# ---- HOME changes no id

def test_the_frames_and_the_files_are_the_same_with_and_without_the_warning(tmp_path):
    names = {"A": AMR, "B": ["S010", "S001"]}
    # one world without the warning: the tables are read, the report is never made
    quiet_dir = tmp_path / "without"
    quiet_dir.mkdir()
    o1, r1 = world(quiet_dir, names, metadata=META)
    before = {n: sha(table_of(o1, r1, n)) for n in ["metadata_schema", "A", "B"]}
    files1 = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (quiet_dir / "data").iterdir()}
    # the same world, with the warning made first, read after it
    loud_dir = tmp_path / "with"
    loud_dir.mkdir()
    o2, r2 = world(loud_dir, names, metadata=META)
    report = quiet(o2.id_report, "w", r2)
    assert warning_lines(run_of(report), True) and report.lookalikes
    after = {n: sha(table_of(o2, r2, n)) for n in ["metadata_schema", "A", "B"]}
    files2 = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (loud_dir / "data").iterdir()}
    assert after == before, "the warning changed a table the build reads"
    assert files2 == files1, "the warning changed a data file"


def test_every_look_alike_id_is_still_there_as_written_in_the_tables_the_build_reads(tmp_path):
    o, r, report = the_world(tmp_path)
    meta = table_of(o, r, "metadata_schema")["sample_id"].to_list()
    assert meta[: len(META)] == META and all(i in meta for i in ["S010", "S-009", "2-Sep", NFC])
    a = table_of(o, r, "A")["sample_id"].to_list()
    assert a[: len(AMR)] == AMR and NFD in a, "an id in another Unicode form is not changed to the one-letter form"


# ---- the log

def test_a_log_entry_carries_the_groups_in_plain_words_and_as_data(tmp_path):
    _, _, report = the_world(tmp_path)
    entry = build_entry(report, "w", "r" * 64, "d" * 64, when="2026-12-12T10:00:00+01:00")
    kinds = [k["kind"] for k in entry["ids"]["lookalike_ids"]]
    assert kinds == [k for k in vv.ALL_KINDS if k in kinds] and "capitals" in kinds and "excel_date" in kinds
    capitals = next(k for k in entry["ids"]["lookalike_ids"] if k["kind"] == "capitals")
    assert capitals["section"] == "Sure" and capitals["members"] == [[{"id": "S010", "tables": ["metadata_schema"]}, {"id": "s010", "tables": ["A"]}]]
    text = entry_text(entry)
    assert "Look-alike ids, Sure: Only capitals differ" in text and "Look-alike ids, Excel date (possible, check)" in text
    assert "A<U+030A>7" in text, "an invisible or separate character is written out in the log"


def test_the_log_lines_say_home_changes_no_id_and_name_no_test_lab(tmp_path):
    _, _, report = the_world(tmp_path)
    mine = [l for l in report_lines(report) if l.startswith(("Sure", "Possible", "Similar", "Excel"))]
    assert mine and all(l.endswith("HOME changes no id.") for l in mine) and not any("Test Lab" in l for l in mine)


# ---- the shipped recipes

@pytest.mark.parametrize("recipe_id", SHIPPED)
def test_a_shipped_recipe_holds_no_look_alike_id_so_its_id_log_does_not_change(recipe_id):
    """The example data of the repository: no group of any kind. The id log of such a recipe has no `lookalike_ids` key (it is added only when a group exists), so what a
    person reads of the shipped recipes is unchanged by this slice. If this fails after a change of the data or of a kind: look at the group, then update the list here."""
    orchestrator = DataOrchestrator(PIPELINES)
    raw = load_data_analysis_recipe(PIPELINES / f"{recipe_id}.yaml").raw
    report = quiet(orchestrator.id_report, recipe_id, raw)
    if report is None:
        return
    assert report.lookalikes == () and report.lookalikes_skipped is None, [(g.kind, [m.value for m in g.members]) for g in report.lookalikes]
    assert "lookalike_ids" not in report.as_dict() and "lookalike_ids_not_looked_for" not in report.as_dict()


# ---- the read state is for the content that was seen (D-0582, PROVISIONAL, D-0613): HOME never hides a warning the user has not seen

def read_once(tmp_path, run, when="2026-12-12T10:00:00+01:00"):
    from app.modules.id_warning import content_fingerprint, mark_read
    live_session(tmp_path, "s_one")
    return mark_read(tmp_path, "s_one", "w", "r" * 64, "d" * 64, when, content_fingerprint(run))


def status(tmp_path, run):
    from app.modules.id_warning import content_fingerprint, read_status
    return read_status(id_log_folder(tmp_path), "s_one", "r" * 64, "d" * 64, content_fingerprint(run))


def test_the_same_content_stays_read(tmp_path):
    _, _, report = the_world(tmp_path / "w")
    run = run_of(report)
    assert not status(tmp_path, run).read
    assert read_once(tmp_path, run).written
    assert status(tmp_path, run).read, "the same look-alike lines: the quiet line"


def test_a_warning_with_other_look_alike_lines_is_red_again_until_read_again(tmp_path):
    _, _, first = the_world(tmp_path / "a", {"A": ["S1"]}, ["S1", "s1"])
    _, _, second = the_world(tmp_path / "b", {"A": ["S1"]}, ["S1", "s1", "S2", "s2"])
    assert read_once(tmp_path, run_of(first)).written and status(tmp_path, run_of(first)).read
    assert not status(tmp_path, run_of(second)).read, "new look-alike lines: the user has not seen them"
    assert read_once(tmp_path, run_of(second)).written and status(tmp_path, run_of(second)).read


def test_a_click_made_before_the_look_alike_lines_counts_only_for_a_warning_without_them(tmp_path):
    from app.modules.id_warning import mark_read, read_status
    live_session(tmp_path, "s_one")
    mark_read(tmp_path, "s_one", "w", "r" * 64, "d" * 64, "2026-12-01T10:00:00+01:00")      # the old click: no fingerprint written
    entry = yaml.safe_load(next(id_log_folder(tmp_path).glob("*.id_log.yaml")).read_text())["entries"][0]
    assert "lookalike_fingerprint" not in entry
    _, _, with_lookalikes = the_world(tmp_path / "w")
    _, _, without = the_world(tmp_path / "x", {"A": ["S1"]}, ["S1"])
    assert read_status(id_log_folder(tmp_path), "s_one", "r" * 64, "d" * 64, "").read, "a warning without look-alike lines: the old click holds"
    from app.modules.id_warning import content_fingerprint
    assert not read_status(id_log_folder(tmp_path), "s_one", "r" * 64, "d" * 64, content_fingerprint(run_of(with_lookalikes))).read
    assert content_fingerprint(run_of(without)) == ""


def test_the_fingerprint_does_not_depend_on_the_order_the_tables_are_read(tmp_path):
    from app.modules.id_warning import content_fingerprint
    _, _, a = the_world(tmp_path / "a")
    _, _, b = the_world(tmp_path / "b")
    assert content_fingerprint(run_of(a)) == content_fingerprint(run_of(b)) != ""


def test_other_words_for_the_same_kinds_and_members_still_count_as_read(tmp_path):
    import copy
    from app.modules.id_warning import content_fingerprint
    from utils.id_log import lookalike_fingerprint
    _, _, report = the_world(tmp_path / "w")
    ids = report.as_dict()
    reworded = copy.deepcopy(ids)
    for entry in reworded["lookalike_ids"]:
        entry["words"] = "another wording of the same finding"
        entry["section"] = "another section label"
    assert lookalike_fingerprint(reworded) == lookalike_fingerprint(ids) != ""
    # the member ids are what counts: another id gives another fingerprint
    changed = copy.deepcopy(ids)
    changed["lookalike_ids"][0]["members"][0][0]["id"] += "X"
    assert lookalike_fingerprint(changed) != lookalike_fingerprint(ids)
    run = run_of(report)
    read_once(tmp_path, run)
    assert status(tmp_path, run).read and content_fingerprint(run) == lookalike_fingerprint(ids) + "+ids_named"      # these data also lack ids in the metadata


# ---- item 473: ids that differ only in their numbers

def test_an_id_with_no_match_that_differs_only_in_its_numbers_is_reported_and_no_similar_one_is_offered(tmp_path):
    _, _, report = the_world(tmp_path, tables={"A": ["VET-2023-001", "VET-2023-052"]}, metadata=["VET-2023-001", "VET-2023-003"])
    table = next(t for t in report.tables if t.table == "A")
    assert table.not_in_metadata == ("VET-2023-052",)
    assert report.lookalikes == ()
    lines = "\n".join(warning_lines(run_of(report), False))
    assert "A: 1 entity is not in the metadata: `VET-2023-052`." in lines and "similar" not in lines.lower()
    assert "VET-2023-052" in "\n".join(report_lines(report))


def test_a_likely_typing_error_in_the_numbers_is_guessed_and_the_limit_is_said_once(tmp_path):
    _, _, report = the_world(tmp_path, tables={"A": ["VET-2023-001", "VET-2023-002", "VET-2023-021"]},
                             metadata=["VET-2023-001", "VET-2023-003", "VET-2023-012"])
    lines = warning_lines(run_of(report), False)
    assert sum(1 for g in report.lookalikes if g.kind == "similar_spelling") >= 2
    assert lines.count(id_warning.NUMBERS_LIMIT) == 1


def test_no_limit_line_when_no_guess_is_about_numbers(tmp_path):
    _, _, report = the_world(tmp_path, tables={"A": ["oslo-7"]}, metadata=["osol-7"])
    assert report.lookalikes and id_warning.NUMBERS_LIMIT not in warning_lines(run_of(report), False)
