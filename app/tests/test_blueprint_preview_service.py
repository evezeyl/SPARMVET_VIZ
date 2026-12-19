"""BLUEPRINT's preview is HOME's build (slice BP-S13; design round 2, section 4; D-1137, D-1144, D-0009, D-0068, D-0968).

What this tests, and what the design expects (each run states it before it is made, agent principle 12):
1. The differential test of round 1, made permanent: on messy data (ids with spaces and case, NaN and missing values, ids missing from one table so the
   completion adds lines) and on a draft made broken on purpose (a column typo, a cast of a value that does not fit, an old action name, a tier-3 step on a
   missing column), the preview and HOME's build (`DataOrchestrator.materialize_tier1/2/3`) of the same files give the same table (rows, ordered columns with
   their types, the content hash of the golden baseline) or the same plain error at the same step, at tier 1 of a table, tier 1 of a join, tier 2 and the data
   of a plot. The same on every join, tier 2 and plot of the demo recipe. The design expects equality everywhere: one build (D-1137).
2. Break it once: a preview that skips the last step of a tier makes the differential test fail.
3. HOME's folders (`tables`, `sessions`, `audit_tables` of the app folder) are byte-identical, with the same modification times, before and after every kind of
   preview, and the preview writes only in `<session>/preview/` (D-1144); a preview folder that is a link to elsewhere is refused before anything is written.
4. Two sessions on one recipe never read or empty each other's `preview/`; a session's folder is emptied when its recipe text or its data change.
5. The words: a table with no data file (D-0968), an empty file, a file with only a header: plain words or an empty table, never an exception; a failing step is
   marked with the table after the step before it; a failure upstream says "not built"; a fault of the app is said as the app's, not the recipe's (D-0068).
6. No second executor: the service calls the shared parts themselves and defines none of them again.
None depends on a structure being replaced: the old BLUEPRINT (WrangleStudio) is not read.

Mutation index (each seen failing, 2026-12-12): M1 `_tier1` of a source table stores the table without its last step -> the messy-data and demo-recipe differential tests fail (`test_break_it_once` makes the same break through the shared part);
M2 `empty()` does nothing -> `test_the_folder_is_emptied_when_the_recipe_text_or_the_data_change` fails; M3 `_own_folder` accepts a link ->
`test_a_preview_folder_that_is_a_link_is_refused_and_nothing_is_written_there` fails; M4 `_failed` reports an unknown error as the recipe's -> the app-fault test fails.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_blueprint_preview_service.py -q

# @deps
# consumes: app/blueprint/preview_service.py, app/shared/build.py, app/modules/orchestrator.py (HOME's build, the reference), libs/blueprint_arch/src/blueprint_arch/draft_session.py, assets/scripts/golden_baseline.py (table_record)
# doc: .claude/design/spaces/BLUEPRINT.md (section 4, slice S13), .claude/knowledge/decision_ledger.md (D-1137, D-1144, D-0009, D-0068, D-0968)
# @end_deps
"""
import ast
import contextlib
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path

import polars as pl
import pytest

import app.blueprint.preview_service as preview_module
import app.shared.build as build
from app.blueprint.preview_service import APP_FAULT, HEAD_ROWS, Drawn, Place, Preview, PreviewFailed, PreviewService
from app.modules.app_root import FOLDERS
from app.modules.orchestrator import DataOrchestrator
from app.shared.build import TIER1_KEY_META, TIER2_KEY_META, TIER3_KEY_META, tier1_path_for, tier2_path_for, tier3_path_for
from blueprint_arch.draft_session import PREVIEW_DIR, DraftStore
from transformer.anchor import read_anchor_if_key
from utils.example_data import example_data_text
from utils.recipe_edit import SetValue
from utils.recipe_tiers import named_place_index
from utils.table_keys import clear_data_analysis_recipe_cache, load_data_analysis_recipe

ROOT = Path(__file__).resolve().parents[2]
DEMO = ROOT / "testing" / "recipes" / "1_test_data_ST22_dummy.yaml"


def _golden():
    spec = importlib.util.spec_from_file_location("golden_baseline", ROOT / "assets" / "scripts" / "golden_baseline.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


table_record = _golden().table_record      # "the same table" as the golden baseline says it: rows, ordered columns with types, content hash


def quiet(function, *args, **kwargs):
    with contextlib.redirect_stdout(io.StringIO()):
        return function(*args, **kwargs)


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


# -- the messy world -------------------------------------------------------------------------------------------------------------------------------------

# ids with a space and another case, NaN, missing values ("NA" and an empty cell), an id the metadata lacks (" s1") and one the data lacks ("s9")
T_DATA = ("sample_id\tgroup\tscore\n"
          " s1\tA\t1.5\nS2\tA\tNaN\ns3\tB\tNA\ns4\t\t4.0\ns5\tB\t\ns6\tC\t2.5\n")
M_DATA = "sample_id\tcountry\nS2\tNO\ns3\tSE\ns4\tNA\ns5\tDK\ns6\tNO\ns9\tFI\n"

KEEP_ALL = {"action": "modif_filter", "column": "sample_id", "op": "ne", "value": "never", "na": "keep"}
SORT_IDS = {"action": "polars_sort", "by": ["sample_id"], "maintain_order": True}
SORT_IDS_DOWN = {"action": "polars_sort", "by": ["sample_id"], "descending": True, "maintain_order": True}
JOIN_META = {"action": "polars_join", "right_ingredient": "metadata_schema", "on": ["sample_id"], "how": "left", "maintain_order": "left_right"}
SCORE_AT_LEAST = {"action": "modif_filter", "column": "score", "op": "ge", "value": 2.0, "na": "keep"}
NOT_GROUP_B = {"action": "modif_filter", "column": "group", "op": "ne", "value": "B", "na": "remove"}
DROP_NOPE = {"action": "polars_drop", "columns": ["no_such_column"]}
CAST_GROUP = {"action": "polars_cast", "columns": ["group"], "dtype": "Int64"}      # "A" does not fit
OLD_NAME = {"action": "mutate", "named_exprs": {"x": "pl.lit(1)"}}                 # an old action name, refused with the new one

CLEAN = dict(t1=[KEEP_ALL, SORT_IDS_DOWN], t2=[SCORE_AT_LEAST], c1=[JOIN_META, SORT_IDS], c2=[SCORE_AT_LEAST, SORT_IDS], p3=[NOT_GROUP_B])
BROKEN = {
    "a column typo in the tier 2 of the join": dict(CLEAN, c2=[SCORE_AT_LEAST, DROP_NOPE]),
    "a cast that does not fit in the tier 1 of the table": dict(CLEAN, t1=[KEEP_ALL, CAST_GROUP]),
    "a cast that does not fit in the tier 1 of the join": dict(CLEAN, c1=[JOIN_META, CAST_GROUP]),
    "an old action name in the tier 1 of the table": dict(CLEAN, t1=[KEEP_ALL, OLD_NAME]),
    "a tier-3 step on a missing column": dict(CLEAN, p3=[NOT_GROUP_B, DROP_NOPE]),
}


def _steps(steps) -> str:
    return json.dumps([{("'on'" if k == "on" else k): v for k, v in s.items()} for s in steps]).replace("\"'on'\"", "'on'")


def _place_text(label: str, source: str, steps) -> str:
    return f"{{ui_label: {label}, from: {source}, steps: {_steps(steps)}}}"


def recipe_text(t1=(), t2=(), c1=(), c2=(), p3=()) -> str:
    """The messy recipe in the form with `from:`: the named T2 t_clean on the table T, the named T2 c_clean and the named T3 c_final on the join C; the plot P reads c_final."""
    t_tier2 = f"    tier2:\n      t_clean: {_place_text('T clean', 'T', t2)}\n" if t2 else ""
    c_tier2 = f"    tier2:\n      c_clean: {_place_text('C clean', 'C', c2)}\n" if c2 else ""
    c_tier3 = f"    tier3:\n      c_final: {_place_text('C final', 'c_clean', p3)}\n" if p3 else ""
    source = "c_final" if p3 else ("c_clean" if c2 else "C")
    return f"""id: messy
info: {{ui_label: Messy}}
data_engine: python-polars
plot_engine: python-plotnine
data_schemas:
  T:
    ui_label: T
    source: {{type: local_tsv}}
    null_values: ["NA", ""]
    strip: false
    completion: {{marker: T_not_in_original_data, meaning: no result for this entity}}
    input_fields:
      sample_id: {{original_name: sample_id, type: String, ui_label: Sample, is_entity_id: true}}
      group: {{original_name: group, type: String, ui_label: Group}}
      score: {{original_name: score, type: Float64, ui_label: Score}}
    tier1: {{steps: {_steps(t1)}}}
{t_tier2}metadata_schema:
  ui_label: Metadata
  source: {{type: local_tsv}}
  null_values: []
  strip: false
  completion: {{marker: metadata_schema_not_in_original_data, meaning: no metadata for this entity}}
  input_fields:
    sample_id: {{original_name: sample_id, type: String, ui_label: Sample, is_entity_id: true}}
    country: {{original_name: country, type: String, ui_label: Country}}
  tier1: {{steps: []}}
joins:
  C:
    ui_label: C
    from: [T, metadata_schema]
    tier1: {{steps: {_steps(c1)}}}
{c_tier2}{c_tier3}analysis_groups:
  g:
    ui_label: G
    plots:
      P:
        ui_label: P
        from: {source}
        mapping: {{x: group}}
        layers:
          - name: plotnine_geom_bar
            params: {{}}
"""


def write_source(folder: Path, steps: dict, t_data: str = T_DATA, m_data: str = M_DATA, recipe_id: str = "messy") -> Path:
    """The recipe the user imports into BLUEPRINT: the recipe file, its example-data file and the data files beside it."""
    data = folder / "data"
    data.mkdir(parents=True, exist_ok=True)
    (data / "T.tsv").write_text(t_data)
    (data / "M.tsv").write_text(m_data)
    recipe = folder / f"{recipe_id}.yaml"
    recipe.write_text(recipe_text(**steps).replace("id: messy", f"id: {recipe_id}", 1))
    (folder / f"{recipe_id}.data.yaml").write_text(example_data_text(recipe_id, {"T": "data/T.tsv", "metadata_schema": "data/M.tsv"}))
    return recipe


def session_of(tmp_path: Path, steps: dict, store_root: Path | None = None, **data):
    source = write_source(tmp_path / "source", steps, **data)
    store = DraftStore(store_root or tmp_path / "app" / FOLDERS["blueprint"])
    return quiet(store.import_recipe, source).session


def home_of(session, anchors: Path) -> DataOrchestrator:
    """HOME's build on the files of the draft: the orchestrator HOME uses, where there are no sessions, reading the example-data file next to the recipe."""
    anchors.mkdir(parents=True, exist_ok=True)
    return DataOrchestrator(session.recipe_folder)


# the places of the comparison: (place, how HOME builds the same table)
def home_table(orch: DataOrchestrator, rid: str, anchors: Path, place: Place) -> pl.DataFrame:
    keys = orch.compute_data_analysis_recipe_keys(rid)
    if place.tier == 1:
        return orch.materialize_tier1(rid, place.name, tier1_path_for(anchors, rid, place.name), keys=keys).collect()
    table = named_place_index(load_data_analysis_recipe(orch.recipe_file(rid)).raw)[place.name][1]
    if place.tier == 2:
        return orch.materialize_tier2(rid, place.name, tier1_path_for(anchors, rid, table), keys=keys).collect()
    return orch.materialize_tier3(rid, place.name, anchors, keys=keys).collect()


def preview_table(service: PreviewService, result: Preview) -> pl.DataFrame:
    """The whole table the preview stored for a full tier (read under its key from `<session>/preview/`), else its first rows."""
    rid, place = service.session.recipe_id, result.place
    target = None
    if place.tier == 1:
        path, meta = tier1_path_for(service.folder, rid, place.name), TIER1_KEY_META
    else:
        index = named_place_index(load_data_analysis_recipe(service.session.recipe_file).raw)
        target = index[place.name][1]
        if place.tier == 2:
            path, meta = tier2_path_for(tier1_path_for(service.folder, rid, target), place.name), TIER2_KEY_META
        else:
            path, meta = tier3_path_for(service.folder, rid, target, place.name), TIER3_KEY_META
    stored = read_anchor_if_key(path, meta, result.key) if result.key else None
    if stored is None and place.tier >= 2:
        # no steps in this place: the table is the one it reads (nothing more stored, as HOME): a named T2 reads the tier 1 of its table, a named T3 its named T2
        reads = target if place.tier == 2 else index[place.name][2]["from"]
        below = quiet(service.preview, Place(reads, 1 if place.tier == 2 else 2))
        return preview_table(service, below)
    assert stored is not None or result.rows <= HEAD_ROWS, f"the full table of {place} is stored under its key"
    return stored.collect() if stored is not None else result.head


def differences(service: PreviewService, orch: DataOrchestrator, anchors: Path, places) -> list:
    """Every place where the preview and HOME's build differ: the table record, or the error and its step."""
    rid = service.session.recipe_id
    found = []
    for place in places:
        clear_data_analysis_recipe_cache()
        try:
            home, home_error = quiet(home_table, orch, rid, anchors, place), None
        except Exception as exc:        # noqa: BLE001 - HOME's error is the reference
            home, home_error = None, exc
        mine = quiet(service.preview, place)
        if home_error is not None:
            if not isinstance(mine, PreviewFailed):
                found.append(f"{place}: HOME refuses ({home_error}) but the preview shows {mine.rows} rows")
            elif mine.text not in str(home_error):
                found.append(f"{place}: another error.\n  HOME:    {home_error}\n  preview: {mine.text}")
            continue
        if isinstance(mine, PreviewFailed):
            found.append(f"{place}: HOME builds it but the preview says: {mine.text}")
            continue
        theirs, ours = table_record(home), table_record(preview_table(service, mine))
        if theirs != ours or mine.rows != home.height:
            found.append(f"{place}: another table. HOME {theirs}, preview {ours} ({mine.rows} rows)")
    return found


MESSY_PLACES = (Place("T", 1), Place("metadata_schema", 1), Place("C", 1), Place("t_clean", 2), Place("c_clean", 2), Place("c_final", 3))


# -- 1. the differential test --------------------------------------------------------------------------------------------------------------------------

def test_the_preview_and_homes_build_give_the_same_tables_on_messy_data(tmp_path):
    session = session_of(tmp_path, CLEAN)
    anchors = tmp_path / "home_anchors"
    service = PreviewService(session)
    assert differences(service, home_of(session, anchors), anchors, MESSY_PLACES) == []
    # the data are messy for real: the completion added lines, the ids keep their space and case, NaN and missing values stay what they are
    c = quiet(service.preview, Place("C", 1)).head
    assert " s1" in c["sample_id"].to_list() and "S2" in c["sample_id"].to_list() and "s9" in c["sample_id"].to_list()
    assert c["score"].is_nan().sum() == 1 and c["score"].is_null().sum() >= 2


@pytest.mark.parametrize("case", sorted(BROKEN))
def test_a_broken_draft_gives_homes_error_at_the_same_step(tmp_path, case):
    session = session_of(tmp_path, BROKEN[case])
    anchors = tmp_path / "home_anchors"
    service = PreviewService(session)
    assert differences(service, home_of(session, anchors), anchors, MESSY_PLACES) == []
    failed = [quiet(service.preview, p) for p in MESSY_PLACES]
    assert any(isinstance(f, PreviewFailed) and f.kind == "recipe" for f in failed), "the broken draft fails somewhere, as the recipe's fault"


@pytest.mark.xfail(strict=True, reason="S4: the shipped demo recipe is still written in the old form until slice S4 rewrites it")
def test_every_join_and_named_place_of_the_demo_recipe_is_homes_table(tmp_path):
    store = DraftStore(tmp_path / "blueprint")
    session = quiet(store.import_recipe, DEMO).session
    raw = session.recipe()[0]
    index = named_place_index(raw)
    places = [Place(j, 1) for j in raw["joins"]] + [Place(name, int(tier[-1])) for name, (tier, _table, _place) in index.items()]
    assert index, "the demo recipe holds named places (it does only once S4 has rewritten it)"
    anchors = tmp_path / "home_anchors"
    assert differences(PreviewService(session), home_of(session, anchors), anchors, places) == []


# -- 2. break it once ------------------------------------------------------------------------------------------------------------------------------------

def test_break_it_once_a_preview_that_skips_a_step_is_found(tmp_path, monkeypatch):
    session = session_of(tmp_path, CLEAN)
    anchors = tmp_path / "home_anchors"
    real = preview_module.ingredient_parts

    def skips_the_last_step(*args, **kwargs):
        lf, engine, steps = real(*args, **kwargs)
        return lf, engine, steps[:-1]

    monkeypatch.setattr(preview_module, "ingredient_parts", skips_the_last_step)
    found = differences(PreviewService(session), home_of(session, anchors), anchors, (Place("T", 1),))
    assert found and "another table" in found[0], found


# -- 3. HOME's folders untouched; only <session>/preview/ is written ------------------------------------------------------------------------------------

def snapshot(folder: Path, skip: Path | None = None) -> dict:
    found = {}
    for path in sorted(folder.rglob("*")):
        if skip is not None and (path == skip or skip in path.parents):
            continue
        if path.is_file():
            stat = path.stat()
            found[path.relative_to(folder).as_posix()] = (hashlib.sha256(path.read_bytes()).hexdigest(), stat.st_mtime_ns)
        elif path.is_dir():
            found[path.relative_to(folder).as_posix() + "/"] = None
    return found


def test_homes_folders_are_untouched_and_the_preview_writes_only_in_its_own_folder(tmp_path):
    app = tmp_path / "app"
    for key in ("tables", "sessions", "audit_tables", "audit_trial"):
        (app / FOLDERS[key]).mkdir(parents=True)
    session = session_of(tmp_path, CLEAN, store_root=app / FOLDERS["blueprint"])
    # HOME has built the same recipe into its own folder (the same file names: `<recipe id>@<table>.parquet`), and holds a session of its own
    orch = home_of(session, app / FOLDERS["tables"])
    for place in MESSY_PLACES:
        quiet(home_table, orch, session.recipe_id, app / FOLDERS["tables"], place)
    (app / FOLDERS["sessions"] / "s_1" / "data").mkdir(parents=True)
    (app / FOLDERS["sessions"] / "s_1" / "data" / "T.tsv").write_text(T_DATA)
    (app / FOLDERS["audit_tables"] / "messy@C.parquet").write_bytes(b"not a table")
    blueprint = app / FOLDERS["blueprint"]
    home_before = snapshot(app, skip=blueprint)
    session_before = snapshot(session.folder, skip=session.folder / PREVIEW_DIR)
    assert any(name.endswith(".parquet") for name in home_before), "HOME's folder holds tables of the same names"

    service = PreviewService(session)
    for place in MESSY_PLACES + (Place("C", 1, 1), Place("c_clean", 2, 1), Place("c_final", 3, 0)):
        assert isinstance(quiet(service.preview, place), Preview)
        quiet(service.step_rows, place)
    join_rows = quiet(service.step_rows, Place("C", 1))
    assert join_rows.failed is None and [n for n, _, _ in join_rows.rows] == [1, 2], "a join has a table from its first step on"
    for number, _, count in join_rows.rows:
        assert quiet(service.preview, Place("C", 1, number)).rows == count
    drawn = quiet(service.draw, "P")
    assert isinstance(drawn, Drawn)
    import matplotlib.pyplot as plt
    plt.close(drawn.figure)

    assert snapshot(app, skip=blueprint) == home_before, "HOME's folders are byte-identical, with the same times"
    assert snapshot(session.folder, skip=session.folder / PREVIEW_DIR) == session_before, "the recipe, its data and its journal are not written"
    stored = sorted(p.name for p in (session.folder / PREVIEW_DIR).iterdir())
    assert stored and all(name.startswith("messy@") and name.endswith(".parquet") for name in stored), stored


def test_a_preview_folder_that_is_a_link_is_refused_and_nothing_is_written_there(tmp_path):
    session = session_of(tmp_path, CLEAN)
    home_tables = tmp_path / "app" / FOLDERS["tables"]
    home_tables.mkdir(parents=True)
    (session.folder / PREVIEW_DIR).rmdir()
    os.symlink(home_tables, session.folder / PREVIEW_DIR)
    with pytest.raises(ValueError, match="does not lie inside the session's own folder"):
        PreviewService(session)
    assert list(home_tables.iterdir()) == [], "nothing was written in the folder the link points at"


# -- 4. two sessions; emptied when the recipe text or the data change ---------------------------------------------------------------------------------

def test_two_sessions_on_one_recipe_never_read_or_empty_each_others_preview(tmp_path):
    store_root = tmp_path / "app" / FOLDERS["blueprint"]
    a = session_of(tmp_path / "a", CLEAN, store_root=store_root)
    b = session_of(tmp_path / "b", CLEAN, store_root=store_root, t_data=T_DATA.replace("s6\tC\t2.5", "s6\tC\t9.5"))
    assert a.folder != b.folder and a.recipe_id == b.recipe_id
    one, two = PreviewService(a), PreviewService(b)
    first = quiet(one.preview, Place("C", 1))
    a_files = snapshot(a.folder / PREVIEW_DIR)
    second = quiet(two.preview, Place("C", 1))
    assert first.key != second.key and table_record(first.head) != table_record(second.head), "each session reads its own data"
    # session B's data change: B's folder is emptied, A's is not touched
    (b.recipe_folder / "data" / "T.tsv").write_text(T_DATA)
    quiet(two.preview, Place("T", 1))
    assert snapshot(a.folder / PREVIEW_DIR) == a_files
    assert table_record(quiet(one.preview, Place("C", 1)).head) == table_record(first.head)


def test_the_folder_is_emptied_when_the_recipe_text_or_the_data_change(tmp_path):
    session = session_of(tmp_path, CLEAN)
    service = PreviewService(session)
    folder = session.folder / PREVIEW_DIR
    quiet(service.preview, Place("c_clean", 2))
    c_file = tier1_path_for(folder, "messy", "C")
    assert c_file.is_file()
    # the data change: at the next look (another place) every stored table is gone, also the one of C
    data = session.recipe_folder / "data" / "M.tsv"
    data.write_text(M_DATA.replace("s9\tFI", "s9\tIS"))
    quiet(service.preview, Place("T", 1))
    assert not c_file.exists() and sorted(p.name for p in folder.iterdir()) == ["messy@T.parquet"]
    # the recipe text changes (a step value, written through the session as BLUEPRINT writes it): emptied again
    quiet(service.preview, Place("C", 1))
    quiet(session.apply, SetValue(("joins", "C", "tier2", "c_clean", "steps", 0, "value"), 3.0))
    quiet(service.preview, Place("T", 1))
    assert sorted(p.name for p in folder.iterdir()) == ["messy@T.parquet"]
    after = quiet(service.preview, Place("c_clean", 2))
    assert isinstance(after, Preview) and all(v is None or v >= 3.0 or v != v for v in after.head["score"].to_list())


def _count_listing_reads(monkeypatch):
    import app.blueprint.draft_reader as reader_module
    calls = []
    real = reader_module.read_example_data

    def counting(*args, **kwargs):
        calls.append(args)
        return real(*args, **kwargs)
    monkeypatch.setattr(reader_module, "read_example_data", counting)
    return calls


def test_one_look_reads_the_example_data_file_once_and_a_changed_file_is_read_again(tmp_path, monkeypatch):
    # the cause of the 67 reads of one look (review of BP-S13, point 5): the reader read the file at every table asked
    session = session_of(tmp_path, CLEAN)
    service = PreviewService(session)
    calls = _count_listing_reads(monkeypatch)
    assert isinstance(quiet(service.preview, Place("c_clean", 2)), Preview)
    assert len(calls) == 1
    quiet(service.draw, "P")
    assert len(calls) == 2                      # the next look reads again: nothing is served from an earlier look
    # the listing changes between two looks: the next look sees it (a table loses its file)
    listing = session.recipe_folder / f"{session.recipe_id}.data.yaml"
    listing.write_text(listing.read_text().replace("M.tsv", "missing_M.tsv"))
    failed = quiet(service.preview, Place("C", 1))
    assert isinstance(failed, PreviewFailed) and len(calls) > 2      # read again (the failure path reads once more to say why)


def test_the_data_check_of_a_draft_reads_the_example_data_file_once(tmp_path, monkeypatch):
    from app.blueprint.check_service import CheckService
    session = session_of(tmp_path, CLEAN)
    calls = _count_listing_reads(monkeypatch)
    quiet(CheckService(name_check=None).data_check, session.recipe_file)
    assert len(calls) == 1


# -- 5. the words ----------------------------------------------------------------------------------------------------------------------------------------

def test_a_table_with_no_data_file_says_so_in_plain_words(tmp_path):
    session = session_of(tmp_path, CLEAN)
    session.example_data_file.write_text(example_data_text("messy", {"T": "data/T.tsv"}))      # the metadata has no file in this session
    service = PreviewService(session)
    for place in (Place("metadata_schema", 1), Place("C", 1), Place("c_final", 3)):
        failed = quiet(service.preview, place)
        assert isinstance(failed, PreviewFailed) and failed.kind == "recipe", failed
        assert "The table 'metadata_schema' has no data file in this session" in failed.text and "Upload a file for it" in failed.tip, failed.text


def test_an_empty_file_and_a_file_with_only_a_header_raise_nothing(tmp_path):
    session = session_of(tmp_path, dict(CLEAN, t1=[], t2=[], c1=[JOIN_META], c2=[], p3=[]))
    service = PreviewService(session)
    (session.recipe_folder / "data" / "T.tsv").write_text("")
    empty = quiet(service.preview, Place("T", 1))
    assert isinstance(empty, PreviewFailed) and empty.kind == "recipe" and "T" in empty.text, empty
    (session.recipe_folder / "data" / "T.tsv").write_text("sample_id\tgroup\tscore\n")
    header = quiet(service.preview, Place("T", 1))
    assert isinstance(header, Preview), header
    # the metadata ids are added to the empty table by the completion (D-0613): the lines say they are missing in the original table
    assert header.head["T_not_in_original_data"].all() and header.columns[0] == ("sample_id", "String")


def test_a_failing_step_is_marked_with_the_table_after_the_step_before_it(tmp_path):
    session = session_of(tmp_path, dict(CLEAN, c2=[SCORE_AT_LEAST, DROP_NOPE]))
    service = PreviewService(session)
    failed = quiet(service.preview, Place("c_clean", 2))
    assert isinstance(failed, PreviewFailed) and not failed.not_built
    assert failed.failed_at == build.FailedAt("c_clean", 2, 2) and "step 2 ('polars_drop')" in failed.text and "no_such_column" in failed.text
    assert failed.before is not None and failed.before.place == Place("c_clean", 2, 1) and failed.before.rows == quiet(service.preview, Place("c_clean", 2, 1)).rows
    rows = quiet(service.step_rows, Place("c_clean", 2))
    assert [n for n, _, _ in rows.rows] == [0, 1] and rows.failed is not None and rows.failed.failed_at.step == 2
    assert isinstance(quiet(service.preview, Place("c_clean", 2, 1)), Preview), "the steps before the failing one still show"


def test_a_failure_upstream_says_the_place_is_not_built(tmp_path):
    session = session_of(tmp_path, dict(CLEAN, t1=[KEEP_ALL, CAST_GROUP]))
    failed = quiet(PreviewService(session).preview, Place("c_final", 3))
    assert isinstance(failed, PreviewFailed) and failed.not_built and failed.failed_at == build.FailedAt("T", 1, 2) and failed.before is None
    assert "tier 1 of the table 'T'" in failed.text and "step 2 ('polars_cast')" in failed.text


def test_a_tier_3_step_that_fails_is_marked(tmp_path):
    session = session_of(tmp_path, dict(CLEAN, p3=[NOT_GROUP_B, DROP_NOPE]))
    failed = quiet(PreviewService(session).preview, Place("c_final", 3))
    assert isinstance(failed, PreviewFailed) and failed.failed_at == build.FailedAt("c_final", 3, 2) and failed.before.place == Place("c_final", 3, 1)


def test_a_fault_of_the_app_is_not_shown_as_the_recipes(tmp_path, monkeypatch):
    session = session_of(tmp_path, CLEAN)

    def broken(*args, **kwargs):
        raise RuntimeError("a programming error")

    monkeypatch.setattr(preview_module, "tier2_parts", broken)
    failed = quiet(PreviewService(session).preview, Place("c_clean", 2))
    assert isinstance(failed, PreviewFailed) and failed.kind == "app" and failed.tip == APP_FAULT and "a programming error" in failed.text


def test_places_that_do_not_exist_are_told(tmp_path):
    service = PreviewService(session_of(tmp_path, CLEAN))
    for place, words in ((Place("nope", 1), "no table or join 'nope'"), (Place("C", 4), "tier 1, 2 or 3"), (Place("c_clean", 2, 9), "there is no step 9"),
                         (Place("nope", 3), "no named T3 'nope'"), (Place("C", 1, 0), "no table before its first step")):
        failed = quiet(service.preview, place)
        assert isinstance(failed, PreviewFailed) and words in failed.text, (place, failed)


def test_steps_rows_and_prefixes_agree_and_the_draw_is_homes(tmp_path):
    service = PreviewService(session_of(tmp_path, CLEAN))
    rows = quiet(service.step_rows, Place("c_clean", 2))
    assert rows.failed is None and [(n, a) for n, a, _ in rows.rows] == [(0, None), (1, "modif_filter"), (2, "polars_sort")]
    for number, _, count in rows.rows:
        assert quiet(service.preview, Place("c_clean", 2, number)).rows == count
    assert table_record(quiet(service.preview, Place("c_clean", 2, 0)).head) == table_record(quiet(service.preview, Place("C", 1)).head), "step 0 of tier 2 is tier 1"
    join_rows = quiet(service.step_rows, Place("C", 1))
    assert join_rows.failed is None and [n for n, _, _ in join_rows.rows] == [1, 2], "a join has a table from its first step on"
    for number, _, count in join_rows.rows:
        assert quiet(service.preview, Place("C", 1, number)).rows == count
    drawn = quiet(service.draw, "P")
    assert isinstance(drawn, Drawn) and drawn.figure is not None
    import matplotlib.pyplot as plt
    plt.close(drawn.figure)


# -- 6. no second executor ---------------------------------------------------------------------------------------------------------------------------------

def test_the_preview_calls_the_shared_parts_and_defines_none_of_them():
    for name in ("ingredient_parts", "join_parts", "tier2_parts", "tier3_parts", "tier3_frames", "store_table", "explain_table_failure", "explain_join_failure",
                 "explain_tier2_failure", "explain_tier3_failure", "draw_plot", "tier1_path_for", "tier2_path_for", "tier3_path_for"):
        assert getattr(preview_module, name) is getattr(build, name), name
    tree = ast.parse((ROOT / "app" / "blueprint" / "preview_service.py").read_text())
    defined = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    called = {n.func.attr if isinstance(n.func, ast.Attribute) else getattr(n.func, "id", None) for n in ast.walk(tree) if isinstance(n, ast.Call)}
    shared = {n.name for n in ast.parse((ROOT / "app" / "shared" / "build.py").read_text()).body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    assert not (defined & shared), defined & shared
    assert not (called & {"write_anchor", "first_failing_step", "computed_failure", "draw_checked", "ingest", "validate_read"}), called
