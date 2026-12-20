"""The length rule counts the files an export writes from a plot id, in bytes (names study 2026-12-15, section 12.6; tasks NAME-BUDGET-EXPORT-MEMBERS).

A recipe that passes the check gives a bundle that extracts on Linux: the longest file name made from a plot id is `T3_data_<plot>_ERROR.txt` (the id plus 18 characters), so the largest plot id is
237 bytes. The same verdict is given in HOME (the gate) and in BLUEPRINT (`CheckService`, same `name_check`). The export itself is the real download generator of `export_handlers.py`.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_name_budget_export_members.py -q
"""
import io
import shutil
import subprocess
import zipfile

import pytest

from app.blueprint.check_service import CheckService
from app.modules import export_names, name_budget
from app.shared.gate import validate_data_analysis_recipe
from app.tests.test_cache_chain import World
from app.tests.test_export_download_path import _download_function, _run
from utils import portable_names
from utils.table_keys import clear_data_analysis_recipe_cache

EXPORT_LIMIT = portable_names.MAX_NAME_BYTES - name_budget._EXPORT_ADDS      # 245 bytes of plot id: the longest export member of a plot is `<id>_ERROR.txt`


def _raw(plot_id: str) -> dict:
    return {"data_schemas": {"T": {"tier1": {"steps": []}}}, "analysis_groups": {"g": {"plots": {plot_id: {"from": "T"}}}}}


def _largest_accepted(recipe_id: str) -> int:
    """The longest plot id (in 'p's) that the whole check accepts for this recipe id."""
    return max(n for n in range(1, 300) if name_budget.name_problem(_raw("p" * n), recipe_id) is None)


LIMIT = _largest_accepted("tiny")          # a plot has no stored file any more (S2): the longest export member decides


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def _world(tmp_path, plot_id: str) -> World:
    world = World(tmp_path)
    recipe = world.data_analysis_recipes_dir / "tiny.yaml"
    text = recipe.read_text()
    assert "      p:\n" in text
    recipe.write_text(text.replace("      p:\n", f"      {plot_id}:\n", 1))
    clear_data_analysis_recipe_cache()
    return world


def _problems(world: World):
    return [p for p in validate_data_analysis_recipe(world.data_analysis_recipes_dir / "tiny.yaml", home_gate=True, name_check=name_budget.name_problem) if p.location == "names"]


def _bundle_with(world: World, monkeypatch) -> zipfile.ZipFile:
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    yielded = _run(_download_function(world, view, [], monkeypatch, extra_values={}))
    assert len(yielded) == 1
    return zipfile.ZipFile(io.BytesIO(yielded[0]))


def test_the_longest_member_of_a_plot_is_the_id_plus_10():
    names = export_names.plot_member_names("p" * 10)
    assert max(len(n) for n in names) == 10 + name_budget._EXPORT_ADDS == 20
    assert "p" * 10 + "_ERROR.txt" in names and "p" * 10 + ".svg" in names


def test_a_plot_id_at_the_limit_passes_and_its_bundle_extracts(tmp_path, monkeypatch):
    world = _world(tmp_path, "p" * LIMIT)
    assert _problems(world) == []
    archive = _bundle_with(world, monkeypatch)
    assert any(n.endswith(f"plots/{'p' * LIMIT}.png") or n.endswith(f"plots/{'p' * LIMIT}.svg") for n in archive.namelist())
    out = tmp_path / "out"
    archive.extractall(out)                                    # raises OSError [Errno 36] on a member over 255 bytes
    assert any(out.rglob(f"plots/{'p' * LIMIT}.*")) and not any(out.rglob("*_ERROR.txt"))
    unzip = shutil.which("unzip")
    if unzip:
        target = tmp_path / "out_unzip"
        saved = tmp_path / "bundle.zip"
        saved.write_bytes(_zip_bytes(archive))
        assert subprocess.run([unzip, "-q", str(saved), "-d", str(target)], capture_output=True).returncode == 0


def _zip_bytes(archive: zipfile.ZipFile) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as out:
        for info in archive.infolist():
            out.writestr(info.filename, archive.read(info.filename))
    return buf.getvalue()


def test_a_plot_id_one_over_the_limit_is_refused_in_home_and_in_blueprint_with_the_same_verdict(tmp_path):
    world = _world(tmp_path, "p" * (LIMIT + 1))
    problems = _problems(world)
    assert len(problems) == 1
    text = problems[0].text()
    assert "p" * (LIMIT + 1) in text and "bytes" in text and "Shorten" in text
    path = world.data_analysis_recipes_dir / "tiny.yaml"
    seen = CheckService(name_check=name_budget.name_problem).home_would_say(path)
    assert seen.refused
    assert not CheckService(name_check=None).home_would_say(path).refused      # the verdict is the name rule's, not another check's


def test_the_export_members_alone_are_counted_at_245_bytes():
    assert name_budget.export_problem(_raw("p" * EXPORT_LIMIT)) is None
    problem = name_budget.export_problem(_raw("p" * (EXPORT_LIMIT + 1)))
    assert problem is not None and f"{EXPORT_LIMIT} bytes" in problem[1] and "_ERROR.txt" in problem[0]


def test_a_plot_holds_no_stored_table_so_only_the_export_members_judge_its_id():
    """FROM-KEYWORD-FORMAT S2: a plot holds no steps and no stored file (D-1426), so the plot id is limited by the export members alone (245 bytes)."""
    assert LIMIT == EXPORT_LIMIT
    assert name_budget.name_problem(_raw("p" * (LIMIT + 1)), "tiny") is not None


def test_an_accented_plot_id_is_counted_in_bytes():
    assert name_budget.export_problem(_raw("a" * 119 + "\u00f8")) is None                  # 120 characters, 121 bytes (+ 10)
    assert name_budget.export_problem(_raw("\u00f8" * 122)) is None                       # 122 characters, 244 bytes, + 10 = 254
    problem = name_budget.export_problem(_raw("\u00f8" * 123))                            # 123 characters, 246 bytes, + 10 = 256: under 255 characters, over 255 bytes
    assert problem is not None and "bytes" in problem[0] and "too long for the export" in problem[0]
    assert name_budget.name_problem(_raw("\u00f8" * 100), "r") is None
    assert name_budget.name_problem(_raw("\u00f8" * 118), "r") is None                    # D-1348: no room for an `_audit` name; the export refuses from 119 (above)


def test_an_over_long_id_that_has_no_tier3_steps_is_still_refused():
    raw = {"data_schemas": {"T": {"tier1": {"steps": []}}}, "analysis_groups": {"g": {"plots": {"p" * 250: {"from": "T"}}}}}
    assert name_budget.name_problem(raw, "r") is not None


def test_the_check_can_fail_when_the_export_members_are_not_counted(monkeypatch):
    raw = {"data_schemas": {"T": {"tier1": {"steps": []}}}, "analysis_groups": {"g": {"plots": {"p" * 250: {"from": "T"}}}}}
    monkeypatch.setattr(name_budget, "export_problem", lambda raw: None)
    monkeypatch.setattr(name_budget, "place_stored_names", lambda raw, recipe_id: [])
    assert name_budget.name_problem(raw, "r") is None            # the old gap: this is what let the long id through
    monkeypatch.undo()
    assert name_budget.name_problem(raw, "r") is not None
