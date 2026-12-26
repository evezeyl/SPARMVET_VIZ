"""The sentence of a failed step names the true count of values that do not fit, the same at 1, 2 and 16 threads (HOME's build and BLUEPRINT's preview).

Polars computes a table in pieces and reports the first piece that fails only, so without the second run on the whole table the count is that of one piece and changes
with the number of threads. Each number of threads has a process of its own (`POLARS_MAX_THREADS` is read once); the process builds the table of every case with HOME's
build (`DataOrchestrator.materialize_tier1/2/3`) and with BLUEPRINT's preview, on a filtered table (in pieces).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_true_error_counts.py -q

# @deps
# consumes: app/shared/build.py, libs/utils/src/utils/build_failure.py, app/tests/blueprint_recipe_fixture.py, app/tests/subprocess_env.py
# doc: .claude/rules/rules_verification_testing.md
# @end_deps
"""
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from app.blueprint.preview_service import Place, PreviewFailed, PreviewService
from app.modules.app_root import FOLDERS
from app.tests.blueprint_recipe_fixture import CLEAN, JOIN_META, KEEP_ALL, write_source
from app.tests.subprocess_env import REPO, app_env
from blueprint_arch.draft_session import DraftStore
from utils.build_failure import NO_NUMBER

ROWS = 6000
CAST_GROUP = {"action": "polars_cast", "columns": ["group"], "dtype": "Int64"}
NOT_THE_FIRST = {"action": "modif_filter", "column": "sample_id", "op": "ne", "value": "s0", "na": "keep"}      # leaves the table in pieces
TWO_COLUMNS = {"action": "polars_cast", "columns": ["country", "group"], "dtype": "Int64"}
AS_DATE = {"action": "polars_with_columns", "named_exprs": {"day": "pl.col('group').str.to_date('%Y-%m-%d')"}}
AS_ENUM = {"action": "polars_with_columns", "named_exprs": {"kind": "pl.col('group').cast(pl.Enum(['x1']))"}}
AGGREGATE = {"action": "polars_group_by", "by": ["sample_id"], "maintain_order": True, "named_aggs": {"g": "pl.col('group').cast(pl.Int64).sum()"}}

KEPT = ROWS - 1                  # NOT_THE_FIRST removes s0, whose `group` is a number
WRONG = ROWS * 2 // 3            # two rows of three hold a letter
# case -> (the steps, the place that fails, the count the sentence must give or None for no number, the column named)
CASES = {
    "tier 1 of a table": (dict(CLEAN, t1=[NOT_THE_FIRST, CAST_GROUP]), Place("T", 1), (WRONG, KEPT), "group"),
    "tier 1 of a join": (dict(CLEAN, c1=[JOIN_META, NOT_THE_FIRST, CAST_GROUP]), Place("C", 1), (WRONG, KEPT), "group"),
    "tier 2": (dict(CLEAN, t1=[KEEP_ALL], c2=[NOT_THE_FIRST, CAST_GROUP]), Place("c_clean", 2), (WRONG, KEPT), "group"),
    "tier 3": (dict(CLEAN, c2=[KEEP_ALL], p3=[NOT_THE_FIRST, CAST_GROUP]), Place("c_final", 3), (WRONG, KEPT), "group"),
    "two columns that do not fit": (dict(CLEAN, c1=[JOIN_META, NOT_THE_FIRST, TWO_COLUMNS]), Place("C", 1), (KEPT, KEPT), "country"),
    "a date from text": (dict(CLEAN, t1=[NOT_THE_FIRST, AS_DATE]), Place("T", 1), (KEPT, KEPT), "group"),
    "an Enum": (dict(CLEAN, t1=[NOT_THE_FIRST, AS_ENUM]), Place("T", 1), (KEPT, KEPT), "group"),
    "a group_by": (dict(CLEAN, t1=[NOT_THE_FIRST, AGGREGATE]), Place("T", 1), None, "group"),
}


def tables() -> tuple[str, str]:
    """ROWS ids; `group` is a number on every third row and a letter on the two others; the metadata has the same ids, so the join adds no line."""
    data = "sample_id\tgroup\tscore\n" + "".join(f"s{i}\t{'1' if i % 3 == 0 else 'a' + str(i % 5)}\t1.5\n" for i in range(ROWS))
    metadata = "sample_id\tcountry\n" + "".join(f"s{i}\tNO\n" for i in range(ROWS))
    return data, metadata


def sentences(folder: Path) -> dict:
    """In a process of its own: for every case, the sentence of HOME's build and that of BLUEPRINT's preview, each made twice."""
    from app.tests.test_blueprint_preview_service import home_of, home_table
    from utils.table_keys import clear_data_analysis_recipe_cache

    data, metadata = tables()
    found = {}
    for number, (case, (steps, place, _count, _column)) in enumerate(CASES.items()):
        base = folder / str(number)
        source = write_source(base / "source", steps, t_data=data, m_data=metadata)
        said = []
        for run in range(2):
            session = DraftStore(base / f"app{run}" / FOLDERS["blueprint"]).import_recipe(source).session
            clear_data_analysis_recipe_cache()
            try:
                home_table(home_of(session, base / f"anchors{run}"), session.recipe_id, base / f"anchors{run}", place)
                said.append("HOME built it")
            except Exception as exc:        # noqa: BLE001 - the sentence is what is tested
                said.append(str(exc))
            clear_data_analysis_recipe_cache()
            preview = PreviewService(session).preview(place)
            said.append(preview.text if isinstance(preview, PreviewFailed) else "the preview built it")
        found[case] = said
    return found


@pytest.fixture(scope="module", params=["1", "2", "16"])
def at_threads(request, tmp_path_factory):
    folder = tmp_path_factory.mktemp(f"threads{request.param}")
    code = ("import contextlib, io, json, sys; from pathlib import Path; from app.tests.test_true_error_counts import sentences\n"
            "with contextlib.redirect_stdout(io.StringIO()):\n    found = sentences(Path(sys.argv[1]))\n"
            "import polars; print(json.dumps([polars.thread_pool_size(), found]))")
    done = subprocess.run([sys.executable, "-c", code, str(folder)], cwd=REPO, env=app_env(POLARS_MAX_THREADS=request.param), capture_output=True, text=True,
                          timeout=600)
    assert done.returncode == 0, done.stderr
    threads, found = json.loads(done.stdout.splitlines()[-1])
    assert threads == int(request.param)
    return found


@pytest.mark.parametrize("case", list(CASES))
def test_the_sentence_names_the_count_over_the_whole_column(at_threads, case):
    _steps, _place, count, column = CASES[case]
    for text in at_threads[case]:
        assert f"failed in column '{column}'" in text, text
        if count is None:
            assert NO_NUMBER in text and not re.search(r"\d+ out of \d+", text), text
        else:
            assert f"for {count[0]} out of {count[1]} values" in text, text
    home, preview, home_again, preview_again = at_threads[case]
    assert (home, preview) == (home_again, preview_again)
