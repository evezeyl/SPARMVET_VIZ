"""BLUEPRINT's export of a recipe for HOME (slice BP-S15; design 6.2; D-1142, D-1148, D-1134, D-1022).

What each test holds:
- A recipe HOME would open is exported into `<target>/<id>_YYYY-MM-DD/`; the folder, copied alone into a fresh recipe folder, passes HOME's gate
  (`validate_data_analysis_recipe` with HOME's `name_check`) and its tables read and build from the example data it carries (the shared build, as the check service reads them).
- A recipe HOME would refuse writes nothing (the target folder is not even made), and the sentence is the one of design 6.2. A draft with errors is never blocked from being built.
- An id clash with a recipe in the target folder warns and names the file; a folder that is already there is refused and its bytes stay.
- Data files outside the draft's folder and outside the project are copied; the example-data file names `data/<file>` (paths from the recipe's folder, D-1148).
- The draft is never written (SHA-256 of every file before and after); the exported `id:` equals the new file name; fragments keep their relative paths.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_blueprint_export_service.py -q

# @deps
# consumes: app/blueprint/export_service.py, app/blueprint/check_service.py, app/blueprint/draft_reader.py, app/shared/gate.py, app/modules/name_budget.py
# doc: .claude/design/spaces/BLUEPRINT.md (6.2), .claude/knowledge/decision_ledger.md (D-1142, D-1148, D-1134, D-1022)
# @end_deps
"""
import hashlib
import shutil
from datetime import date
from pathlib import Path

import pytest

from app.blueprint import export_service as ex
from app.blueprint.check_service import CheckService
from app.blueprint.draft_reader import DraftTableReader
from app.modules.name_budget import name_problem
from app.shared import gate
from utils.recipe_factory import minimal_recipe, write_recipe
from utils.recipe_loader import load_recipe

ROOT = Path(__file__).resolve().parents[2]
DAY = date(2026, 12, 12)
TSV = "sample_id\tvalue\ns1\t1.5\ns2\t2.5\n"


@pytest.fixture
def check(tmp_path):
    # D-1596: the folder the test world lives in is a folder the deployment allows (named as the app names the folders of a deployment)
    return CheckService(name_check=name_problem, data_folders=(tmp_path, ROOT))


def _tree(folder: Path) -> dict:
    return {p.relative_to(folder).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(folder.rglob("*")) if p.is_file()}


def _draft(tmp_path: Path, recipe_id: str = "d", *, with_data: bool = True, data_at: str = "../elsewhere/x.tsv") -> Path:
    """A draft recipe in `tmp_path/session/recipe/` whose data lies outside the draft's folder (and outside any project)."""
    folder = tmp_path / "session" / "recipe"
    folder.mkdir(parents=True)
    recipe = minimal_recipe(recipe_id)
    table = next(iter(recipe["data_schemas"]))
    if with_data:
        data = tmp_path / "session" / "elsewhere"
        data.mkdir()
        (data / "x.tsv").write_text(TSV, encoding="utf-8")
    return write_recipe(folder / f"{recipe_id}.yaml", recipe, data={table: data_at} if with_data else None)


def _break(draft: Path) -> None:
    """A fault HOME refuses: an action name that is not registered."""
    text = draft.read_text(encoding="utf-8")
    draft.write_text(text.replace("action: polars_select", "action: polars_no_such_action", 1) if "action: polars_select" in text else text + "\nstray_key_that_is_refused: 1\n", encoding="utf-8")


def _fresh_copy(exported: Path, tmp_path: Path) -> Path:
    """The user moves the folder by hand: its contents are copied to an empty recipe folder with nothing else in it."""
    fresh = tmp_path / "fresh_home_folder"
    shutil.copytree(exported, fresh)
    return fresh


def test_an_exported_recipe_passes_homes_gate_from_a_fresh_folder_and_builds(tmp_path, check):
    draft = _draft(tmp_path)
    result = ex.export_for_home(draft, tmp_path / "exports", DAY, check=check)
    assert isinstance(result, ex.Exported), result
    assert result.folder == tmp_path / "exports" / "d_2026-12-12" and result.recipe_id == "d"
    assert result.id_change.startswith("The recipe id stays d;") and "2026-12-12" in result.id_change
    fresh = _fresh_copy(result.folder, tmp_path)
    recipe = fresh / "d.yaml"
    assert gate.validate_data_analysis_recipe(recipe, "run", True, name_check=name_problem) == []
    raw, problems = load_recipe(recipe)
    assert not problems and raw["id"] == "d" and raw["info"]["exported_date"] == "2026-12-12"
    # builds with its example data: the shared build reads the table from the copy inside the folder
    reader = DraftTableReader(recipe)
    table = next(iter(raw["data_schemas"]))
    assert reader.entries()[table].usable
    assert reader.prepare_ingredient(table, raw["data_schemas"][table], raw["id"], raw).collect().height == 2
    assert check.home_would_say(recipe).refused is False and check.home_would_say(recipe).data_problems == ()


def test_data_outside_the_project_is_copied_and_named_from_the_recipes_folder(tmp_path, check):
    draft = _draft(tmp_path)
    result = ex.export_for_home(draft, tmp_path / "exports", DAY, check=check)
    assert result.data_files == ("data/x.tsv",)
    listing = (result.folder / "d.data.yaml").read_text(encoding="utf-8")
    assert "recipe_id: d" in listing and "path: data/x.tsv" in listing and str(tmp_path) not in listing
    assert (result.folder / "data" / "x.tsv").read_text(encoding="utf-8") == TSV
    # the original lies where it was and the folder does not point at it
    assert (tmp_path / "session" / "elsewhere" / "x.tsv").read_text(encoding="utf-8") == TSV


def test_data_given_by_an_absolute_path_is_copied_too(tmp_path, check):
    other = tmp_path / "abs_place"
    other.mkdir()
    (other / "y.tsv").write_text(TSV, encoding="utf-8")
    draft = _draft(tmp_path, data_at=str(other / "y.tsv"))
    result = ex.export_for_home(draft, tmp_path / "exports", DAY, check=check)
    assert isinstance(result, ex.Exported) and result.data_files == ("data/y.tsv",)
    assert str(other) not in (result.folder / "d.data.yaml").read_text(encoding="utf-8")


def test_a_recipe_without_example_data_is_not_exported_unless_the_data_is_left_out(tmp_path, check):
    """Item 670: no export for HOME while a table has no example data; leaving the data out (item 696) writes no data check of the folder."""
    draft = _draft(tmp_path, with_data=False)
    result = ex.export_for_home(draft, tmp_path / "exports", DAY, check=check)
    assert isinstance(result, ex.Refused) and any("no data file" in p for p in result.problems)
    assert not (tmp_path / "exports").exists()
    left_out = ex.export_for_home(draft, tmp_path / "exports", DAY, check=check, with_data=False)
    assert isinstance(left_out, ex.Exported) and left_out.data_files == ()


def test_the_data_left_out_is_not_written_into_the_folder(tmp_path, check):
    draft = _draft(tmp_path)
    result = ex.export_for_home(draft, tmp_path / "exports", DAY, check=check, with_data=False)
    assert isinstance(result, ex.Exported) and result.data_files == ()
    assert not (result.folder / "data").exists() and not (result.folder / "d.data.yaml").exists()


def test_a_listed_file_outside_the_allowed_folders_is_told_and_not_copied(tmp_path):
    """D-1596: the export reads the draft's list through the same judge; a file that ends outside is not copied and the warning names it."""
    draft = _draft(tmp_path)
    result = ex.export_for_home(draft, tmp_path / "exports", DAY, check=CheckService(name_check=name_problem))
    assert isinstance(result, ex.Refused)
    assert any("lies outside the folders this app may read" in p and "../elsewhere/x.tsv" in p for p in result.problems)
    assert not (tmp_path / "exports").exists()


def test_a_listed_file_that_is_not_there_is_told_and_left_out(tmp_path, check):
    draft = _draft(tmp_path, data_at="../elsewhere/gone.tsv")
    result = ex.export_for_home(draft, tmp_path / "exports", DAY, check=check)
    assert isinstance(result, ex.Refused)
    assert any("it was not copied" in p for p in result.problems)
    assert not (tmp_path / "exports").exists()


def test_a_recipe_that_home_would_refuse_writes_nothing(tmp_path, check):
    draft = _draft(tmp_path)
    _break(draft)
    assert check.home_would_say(draft).refused, "the fault must be one that HOME refuses"
    before = _tree(tmp_path / "session")
    target = tmp_path / "exports"
    result = ex.export_for_home(draft, target, DAY, check=check)
    assert isinstance(result, ex.Refused) and result.problems
    assert result.text.startswith("Not exported: HOME would refuse this recipe (") and "Export session" in result.text
    assert not target.exists(), "nothing was written, not even the target folder"
    assert _tree(tmp_path / "session") == before


def test_the_refusal_names_the_number_of_errors_and_keeps_an_existing_target_clean(tmp_path, check):
    draft = _draft(tmp_path)
    _break(draft)
    target = tmp_path / "exports"
    target.mkdir()
    (target / "keep.txt").write_text("x", encoding="utf-8")
    result = ex.export_for_home(draft, target, DAY, check=check)
    assert f"({len(result.problems)} error" in result.text
    assert sorted(p.name for p in target.iterdir()) == ["keep.txt"], "no hidden staging folder is left behind"


def test_a_draft_with_errors_is_never_blocked_from_being_built_only_from_being_exported(tmp_path, check):
    draft = _draft(tmp_path)
    _break(draft)
    assert check.build_check(draft).errors, "the build check informs"
    assert isinstance(ex.export_for_home(draft, tmp_path / "e", DAY, check=check), ex.Refused)


def test_an_id_clash_in_the_target_folder_warns_with_the_name_of_the_file(tmp_path, check):
    draft = _draft(tmp_path)
    target = tmp_path / "home_like"
    target.mkdir()
    clashing = write_recipe(target / "d.yaml", minimal_recipe("d"))
    other = target / "other_name.yaml"
    other.write_text("id: d\n", encoding="utf-8")
    before = (clashing.read_bytes(), other.read_bytes())
    result = ex.export_for_home(draft, target, DAY, check=check)
    assert isinstance(result, ex.Exported)
    clash = [w for w in result.warnings if w.startswith("A recipe with the id d is already there")]
    assert len(clash) == 1 and "d.yaml" in clash[0] and "other_name.yaml" in clash[0] and "Nothing was overwritten" in clash[0]
    assert (clashing.read_bytes(), other.read_bytes()) == before and (result.folder / "d.yaml").is_file()


def test_two_exports_of_one_recipe_on_two_days_are_both_kept_and_the_second_is_told(tmp_path, check):
    draft = _draft(tmp_path)
    first = ex.export_for_home(draft, tmp_path / "exports", DAY, check=check)
    first_bytes = _tree(first.folder)
    assert not [w for w in first.warnings if "already there" in w]
    second = ex.export_for_home(draft, tmp_path / "exports", date(2026, 12, 13), check=check)
    assert isinstance(second, ex.Exported) and second.recipe_id == first.recipe_id
    told = [w for w in second.warnings if "A recipe with the id d is already there" in w]
    assert len(told) == 1 and "d_2026-12-12/d.yaml" in told[0]
    assert _tree(first.folder) == first_bytes, "the first export is not touched"
    assert "exported_date: '2026-12-13'" in (second.folder / "d.yaml").read_text(encoding="utf-8") or "exported_date: 2026-12-13" in (second.folder / "d.yaml").read_text(encoding="utf-8")


def test_the_date_is_written_into_info_even_when_the_recipe_has_none_or_already_has_the_key(tmp_path, check):
    draft = _draft(tmp_path)
    again = ex.export_for_home(ex.Path(draft), tmp_path / "e1", DAY, check=check)
    # the exported recipe, exported again on another day, keeps one key with the new day
    re_exported = ex.export_for_home(again.recipe_file, tmp_path / "e2", date(2026, 12, 20), check=check)
    assert isinstance(re_exported, ex.Exported)
    raw, problems = load_recipe(re_exported.recipe_file)
    assert not problems and raw["info"]["exported_date"] == "2026-12-20"
    assert (re_exported.recipe_file.read_text(encoding="utf-8")).count("exported_date") == 1


def test_no_clash_no_warning_about_ids(tmp_path, check):
    draft = _draft(tmp_path)
    target = tmp_path / "home_like"
    target.mkdir()
    write_recipe(target / "another.yaml", minimal_recipe("another"))
    result = ex.export_for_home(draft, target, DAY, check=check)
    assert not [w for w in result.warnings if "already there" in w]


def test_an_existing_folder_is_refused_and_not_touched(tmp_path, check):
    draft = _draft(tmp_path)
    first = ex.export_for_home(draft, tmp_path / "exports", DAY, check=check)
    marker = first.folder / "mine.txt"
    marker.write_text("do not overwrite", encoding="utf-8")
    before = _tree(first.folder)
    second = ex.export_for_home(draft, tmp_path / "exports", DAY, check=check)
    assert isinstance(second, ex.Refused)
    assert second.text == "A folder named d_2026-12-12 is already there. Nothing was written. Choose another name or folder."
    assert _tree(first.folder) == before
    # another day, or another folder, is fine
    assert isinstance(ex.export_for_home(draft, tmp_path / "exports", date(2026, 12, 13), check=check), ex.Exported)
    assert isinstance(ex.export_for_home(draft, tmp_path / "elsewhere_exports", DAY, check=check), ex.Exported)


def test_the_draft_is_never_written(tmp_path, check):
    draft = _draft(tmp_path)
    before = _tree(tmp_path / "session")
    ex.export_for_home(draft, tmp_path / "exports", DAY, check=check)
    assert _tree(tmp_path / "session") == before


def test_included_files_keep_their_relative_paths(tmp_path, check):
    src = ROOT / "testing/recipes/3_test_no_joins.yaml"
    folder = tmp_path / "session" / "recipe"
    folder.mkdir(parents=True)
    shutil.copy(src, folder / "d.yaml")
    mirror = ROOT / "testing/recipes/1_test_data_ST22_dummy"
    shutil.copytree(mirror, folder / "1_test_data_ST22_dummy")
    (folder / "d.yaml").write_text((folder / "d.yaml").read_text(encoding="utf-8").replace("id: 3_test_no_joins", "id: d"), encoding="utf-8")
    shutil.copy(ROOT / "testing/recipes/3_test_no_joins.data.yaml", folder / "d.data.yaml")
    (folder / "d.data.yaml").write_text((folder / "d.data.yaml").read_text(encoding="utf-8").replace("3_test_no_joins", "d").replace("../data", str(ROOT / "testing/data")), encoding="utf-8")
    result = ex.export_for_home(folder / "d.yaml", tmp_path / "exports", DAY, check=check)
    assert isinstance(result, ex.Exported), result
    exported, original = _tree(result.folder), _tree(folder)
    fragments = [rel for rel in exported if rel.startswith("1_test_data_ST22_dummy/")]
    assert fragments, "the included files came along"
    assert all(exported[rel] == original[rel] for rel in fragments), "at the same relative path, same bytes"
    assert len(fragments) < len([r for r in original if r.startswith("1_test_data_ST22_dummy/")]), "only what the recipe includes, not the whole folder"
    assert result.data_files and (result.folder / result.data_files[0]).is_file()
    assert gate.validate_data_analysis_recipe(result.folder / "d.yaml", "run", True, name_check=name_problem) == []
    # a machine path would tell others the folder names of the user's computer: no text file of the bundle holds the absolute root of the project
    holding = [rel for rel in exported if rel.endswith((".yaml", ".md", ".txt", ".json")) and str(ROOT) in (result.folder / rel).read_text(encoding="utf-8", errors="replace")]
    assert holding == []


def test_the_exported_copy_is_judged_again_by_homes_name_rule_in_the_stage(tmp_path):
    """HOME's rule of the stored names is asked of the staged copy too, not only of the draft; a refusal there writes nothing."""
    draft = _draft(tmp_path)
    calls = []

    def strict(raw, recipe_id, budget=None):
        calls.append(recipe_id)
        return ("the names are too long", "shorten") if len(calls) > 1 else None

    svc = CheckService(name_check=strict)
    result = ex.export_for_home(draft, tmp_path / "exports", DAY, check=svc)
    assert isinstance(result, ex.Refused) and len(calls) >= 2
    assert not (tmp_path / "exports").exists()


@pytest.mark.parametrize("name", ["not_a_recipe.txt", "d.data.yaml", "missing.yaml"])
def test_what_is_not_a_recipe_file_is_refused(tmp_path, check, name):
    (tmp_path / "d.data.yaml").write_text("x: 1\n", encoding="utf-8")
    (tmp_path / "not_a_recipe.txt").write_text("x", encoding="utf-8")
    result = ex.export_for_home(tmp_path / name, tmp_path / "exports", DAY, check=check)
    assert isinstance(result, ex.Refused) and "is not a recipe file" in result.text
    assert not (tmp_path / "exports").exists()


def test_an_include_outside_the_recipes_folder_refuses_and_writes_nothing(tmp_path, check):
    """Inside a project (a pyproject.toml above) an include may leave the recipe's folder; the export cannot keep its relative path."""
    (tmp_path / "pyproject.toml").write_text("[project]\nname='x'\n", encoding="utf-8")
    src = ROOT / "testing/recipes/3_test_no_joins.yaml"
    folder = tmp_path / "session" / "recipe"
    folder.mkdir(parents=True)
    shared = tmp_path / "shared"
    shutil.copytree(ROOT / "testing/recipes/1_test_data_ST22_dummy", shared)
    text = src.read_text(encoding="utf-8").replace("id: 3_test_no_joins", "id: d").replace("'1_test_data_ST22_dummy/", "'../../shared/")
    (folder / "d.yaml").write_text(text, encoding="utf-8")
    assert "../../shared/" in text
    target = tmp_path / "exports"
    result = ex.export_for_home(folder / "d.yaml", target, DAY, check=check)
    assert isinstance(result, ex.Refused) and "outside its own folder" in result.text and result.text.endswith("Nothing was written.")
    assert not target.exists()


def _dead_pid() -> int:
    import subprocess
    import sys
    proc = subprocess.Popen([sys.executable, "-c", "pass"])
    proc.wait()
    return proc.pid


@pytest.mark.skipif(__import__("os").name != "posix", reason="the check of a running process is POSIX only")
def test_a_stale_staging_folder_of_a_dead_process_is_removed_and_nothing_else(tmp_path, check):
    import os
    draft = _draft(tmp_path)
    target = tmp_path / "exports"
    target.mkdir()
    stale = target / f".export-{_dead_pid()}-abc"
    (stale / "x").mkdir(parents=True)
    alive = target / f".export-{os.getpid()}-abc"
    alive.mkdir()
    others = [target / ".export-notapid-abc", target / ".hidden_other", target / "visible"]
    for o in others:
        o.mkdir()
    assert isinstance(ex.export_for_home(draft, target, DAY, check=check), ex.Exported)
    assert not stale.exists(), "a leftover of a dead process is removed when it is detected"
    assert alive.exists() and all(o.exists() for o in others)


def test_the_demo_recipe_exports_without_the_date_in_its_id_and_passes_homes_gate(tmp_path, check):
    """D-1382: with the date in the id, the demo recipe's stored names were too long for Windows and the export was refused; now the id is the one HOME already opens."""
    folder = tmp_path / "session" / "recipe"
    folder.mkdir(parents=True)
    name = "1_test_data_ST22_dummy"
    shutil.copy(ROOT / f"testing/recipes/{name}.yaml", folder / f"{name}.yaml")
    shutil.copytree(ROOT / f"testing/recipes/{name}", folder / name)
    listing = (ROOT / f"testing/recipes/{name}.data.yaml").read_text(encoding="utf-8").replace("../data", str(ROOT / "testing/data"))
    listing = listing.replace("../../config", str(ROOT / "config"))
    (folder / f"{name}.data.yaml").write_text(listing, encoding="utf-8")
    assert not check.home_would_say(folder / f"{name}.yaml").refused
    result = ex.export_for_home(folder / f"{name}.yaml", tmp_path / "exports", DAY, check=check)
    assert isinstance(result, ex.Exported), result
    assert result.folder.name == f"{name}_2026-12-12" and result.recipe_file.name == f"{name}.yaml"
    assert gate.validate_data_analysis_recipe(result.recipe_file, "run", True, name_check=name_problem) == []
    raw, problems = load_recipe(result.recipe_file)
    assert not problems and raw["id"] == name and raw["info"]["exported_date"] == "2026-12-12"
