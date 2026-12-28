"""D1 of HOME-DEMO-UPLOAD, as decided on 2026-11-29 (D-0760, D-0763, D-0764, D-0766, D-0768): the check of a recipe is split.

The STRUCTURE check at app start decides whether a recipe is listed (a recipe with a bug is not). The DATA of a recipe never removes it from the list:
it is checked when the user chooses the recipe (`Bootloader.data_status`, no periodic check). A MISSING file is told as missing (waiting for an upload is
normal); a WRONG file is refused as a file with what is wrong; a table with no rows is valid with a plain warning (D-0745).
"""
import os
import shutil
from pathlib import Path

from app.tests.conftest import own_run_folder
import pytest
import yaml

from app.src.bootloader import Bootloader
from app.tests.test_data_analysis_recipe_load_gate import _deployment
from app.tests.tiny_recipe import tiny_recipe, write_tiny

REPO = Path(__file__).resolve().parents[2]
TINY = REPO / "testing" / "data" / "tiny" / "A.tsv"


@pytest.fixture(autouse=True)
def clean_launch_env(monkeypatch, tmp_path):
    for var in ("SPARMVET_DEPLOYMENT", "SPARMVET_APP_FEATURES", "SPARMVET_DATA_ANALYSIS_RECIPE"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    (tmp_path / "home").mkdir()
    monkeypatch.chdir(REPO)


@pytest.fixture
def data_dir(tmp_path):
    """A folder for the data files INSIDE the project; tmpAI is git-ignored scratch."""
    folder = own_run_folder("d1_gate_tests") / tmp_path.name
    folder.mkdir(parents=True)
    yield folder
    shutil.rmtree(folder, ignore_errors=True)


def _start(tmp_path, monkeypatch, data_file: Path, **extra):
    dep, root = _deployment(tmp_path, **extra)
    write_tiny(root / "data_analysis_recipes", tiny_recipe("late"), data_path="./" + os.path.relpath(data_file, REPO))   # example-data paths are written from the recipe's folder (D-1148) by `write_tiny`
    monkeypatch.setenv("SPARMVET_DEPLOYMENT", str(dep))
    return Bootloader(), root


def test_a_recipe_without_its_data_is_listed_and_its_status_says_which_file_is_missing(tmp_path, monkeypatch, data_dir):
    b, _ = _start(tmp_path, monkeypatch, data_dir / "later" / "A.tsv")
    assert "late" in b.available_data_analysis_recipes
    assert b.rejected_data_analysis_recipes == {}
    status = b.data_status("late")
    assert not status.usable and status.wrong == ()
    (missing,) = status.missing
    assert "A.tsv" in missing and "is needed for the table" in missing and "is not there" in missing


def test_a_recipe_with_its_data_has_a_usable_status(tmp_path, monkeypatch, data_dir):
    b, _ = _start(tmp_path, monkeypatch, TINY)
    assert "late" in b.available_data_analysis_recipes
    status = b.data_status("late")
    assert status.usable
    (warning,) = status.warnings    # A.tsv holds the line "x" twice: named (D-0747), and the recipe stays usable
    assert warning.startswith("Table 'A': 2 lines of the file are the same as another line in every column") and "(lines 2 and 4)" in warning


def test_nothing_checks_the_data_before_the_recipe_is_chosen(tmp_path, monkeypatch, data_dir):
    """D-0768: the data is checked when the user chooses the recipe, not at start: starting reads no data file."""
    b, _ = _start(tmp_path, monkeypatch, TINY)
    assert b._data_status_cache == {}


def test_the_status_follows_the_data_when_it_is_asked_again_with_no_restart_and_no_poll(tmp_path, monkeypatch, data_dir):
    data = data_dir / "later" / "A.tsv"
    b, _ = _start(tmp_path, monkeypatch, data)
    assert b.data_status("late").missing
    version = b.data_analysis_recipe_gate_version
    assert b.recheck_changed_data_analysis_recipes() == []          # no recipe file moved: nothing runs, the version stays
    assert b.data_analysis_recipe_gate_version == version
    data.parent.mkdir()
    shutil.copy(TINY, data)                                          # the data appears
    assert b.data_status("late").usable                               # asked again (the user chose the recipe again): the new file is seen
    assert "late" in b.available_data_analysis_recipes
    assert b.data_analysis_recipe_gate_version == version            # the listing never moved


def test_data_that_goes_away_again_is_missing_again(tmp_path, monkeypatch, data_dir):
    """Both directions: the test fails if only the way back were seen."""
    data = data_dir / "later" / "A.tsv"
    data.parent.mkdir()
    shutil.copy(TINY, data)
    b, _ = _start(tmp_path, monkeypatch, data)
    assert b.data_status("late").usable
    data.unlink()
    assert b.data_status("late").missing
    assert "late" in b.available_data_analysis_recipes


def test_a_data_file_with_bad_content_is_refused_as_a_file_and_the_recipe_is_not_unlisted(tmp_path, monkeypatch, data_dir):
    data = data_dir / "A.tsv"
    data.write_text("not_the_column\nx\n")
    b, _ = _start(tmp_path, monkeypatch, data)
    assert "late" in b.available_data_analysis_recipes and b.rejected_data_analysis_recipes == {}
    status = b.data_status("late")
    assert status.missing == () and not status.usable
    (wrong,) = status.wrong
    assert "'A.tsv'" in wrong and "is refused" in wrong and "table 'A'" in wrong        # which file, which table
    assert "not found" in wrong                                        # the engine's reason: the column expected and not found
    assert "misspelt header" in wrong                                                   # the pointer for what to fix
    assert "recipe is refused" not in wrong.lower() and "not available" not in wrong.lower()


def test_a_value_that_does_not_take_its_declared_type_is_told_as_a_problem_of_the_file(tmp_path, monkeypatch, data_dir):
    data = data_dir / "A.tsv"
    data.write_text("a\n1\nnot_a_number\n")
    dep, root = _deployment(tmp_path)
    recipe = tiny_recipe("late")
    recipe["data_schemas"]["A"]["input_fields"]["a"]["type"] = "Int64"
    write_tiny(root / "data_analysis_recipes", recipe, data_path="./" + os.path.relpath(data, REPO))
    monkeypatch.setenv("SPARMVET_DEPLOYMENT", str(dep))
    b = Bootloader()
    assert "late" in b.available_data_analysis_recipes
    status = b.data_status("late")
    assert status.missing == () and len(status.wrong) == 1
    assert "'A.tsv'" in status.wrong[0] and "not_a_number" in status.wrong[0]          # the value that does not fit, and the file


def test_a_table_with_no_rows_is_valid_with_a_plain_warning(tmp_path, monkeypatch, data_dir):
    data = data_dir / "A.tsv"
    data.write_text("a\n")                                           # the header and no row
    b, _ = _start(tmp_path, monkeypatch, data)
    assert "late" in b.available_data_analysis_recipes
    status = b.data_status("late")
    assert status.usable
    (warning,) = status.warnings
    assert "no rows" in warning and "wrong format" in warning


def test_the_warning_goes_when_rows_appear(tmp_path, monkeypatch, data_dir):
    data = data_dir / "A.tsv"
    data.write_text("a\n")
    b, _ = _start(tmp_path, monkeypatch, data)
    assert b.data_status("late").warnings
    data.write_text("a\nx\ny\n")
    assert b.data_status("late").warnings == ()


def test_the_status_is_kept_while_nothing_changed_and_made_again_when_a_file_changes(tmp_path, monkeypatch, data_dir):
    """The data is read when the recipe is chosen, not on every draw: only a change of a data file or of the recipe's files makes the check run again."""
    import app.src.bootloader as module
    data = data_dir / "A.tsv"
    data.write_text("a\nx\n")
    b, _ = _start(tmp_path, monkeypatch, data)
    calls = []
    real = module.check_data_analysis_recipe_data
    monkeypatch.setattr(module, "check_data_analysis_recipe_data", lambda *a, **k: calls.append(1) or real(*a, **k))
    first = b.data_status("late")
    assert b.data_status("late") is first and len(calls) == 1
    data.write_text("a\nx\ny\n")
    assert b.data_status("late").usable and len(calls) == 2


def test_a_recipe_that_fails_its_structure_is_rejected_and_has_no_data_status(tmp_path, monkeypatch, data_dir):
    dep, root = _deployment(tmp_path)
    (root / "data_analysis_recipes" / "broken.yaml").write_text("id: broken\n")
    monkeypatch.setenv("SPARMVET_DEPLOYMENT", str(dep))
    b = Bootloader()
    assert "broken" in b.rejected_data_analysis_recipes and "broken" not in b.available_data_analysis_recipes
    assert b.data_status("broken").usable      # a recipe that is not listed has no data status: its own reason is shown instead


def test_a_repaired_structure_and_missing_data_gives_a_listed_recipe_with_a_missing_file(tmp_path, monkeypatch, data_dir):
    """A recipe rejected for its structure, then saved fixed while its data is not there, comes back as listed and waiting."""
    dep, root = _deployment(tmp_path)
    folder = root / "data_analysis_recipes"
    (folder / "late.yaml").write_text("id: late\n")
    monkeypatch.setenv("SPARMVET_DEPLOYMENT", str(dep))
    b = Bootloader()
    assert "late" in b.rejected_data_analysis_recipes
    write_tiny(folder, tiny_recipe("late"), data_path="./" + os.path.relpath(data_dir / "none" / "A.tsv", REPO))
    assert b.recheck_changed_data_analysis_recipes() == ["late"]
    assert "late" in b.available_data_analysis_recipes and b.data_status("late").missing
    assert "late" not in b.rejected_data_analysis_recipes


def test_a_recipe_that_cannot_be_read_at_all_is_rejected_and_is_not_a_data_problem(tmp_path, monkeypatch):
    """A missing include or a YAML error is a problem of the recipe, not of its data: it unlists the recipe (found by test_shiny_gate_gap)."""
    dep, root = _deployment(tmp_path)
    folder = root / "data_analysis_recipes"
    write_tiny(folder, tiny_recipe("late"))
    path = folder / "late.yaml"
    good = path.read_text()
    monkeypatch.setenv("SPARMVET_DEPLOYMENT", str(dep))
    b = Bootloader()
    assert "late" in b.available_data_analysis_recipes
    path.write_text(good + "\nbroken: [unclosed: {\n")
    assert b.recheck_changed_data_analysis_recipes() == ["late"]
    assert "late" in b.rejected_data_analysis_recipes and "late" not in b.available_data_analysis_recipes
    assert b.data_status("late").usable        # not listed: no data status, its own reason is shown instead
    path.write_text(good)
    assert b.recheck_changed_data_analysis_recipes() == ["late"]
    assert "late" in b.available_data_analysis_recipes and "late" not in b.rejected_data_analysis_recipes


def test_the_named_recipe_stays_the_recipe_of_home_after_the_gate_drops_it(tmp_path, monkeypatch):
    """HOME says "this recipe is not available" for the recipe it was started on; the default must not become "no recipe chosen" then
    (found by test_shiny_gate_gap, hidden selector)."""
    dep, root = _deployment(tmp_path, default_data_analysis_recipe="late")
    folder = root / "data_analysis_recipes"
    write_tiny(folder, tiny_recipe("late"))
    path = folder / "late.yaml"
    good = path.read_text()
    monkeypatch.setenv("SPARMVET_DEPLOYMENT", str(dep))
    b = Bootloader()
    assert b.get_default_data_analysis_recipe() == "late"
    path.write_text(good + "\nbroken: [unclosed: {\n")
    b.recheck_changed_data_analysis_recipes()
    assert "late" in b.rejected_data_analysis_recipes
    assert b.get_default_data_analysis_recipe() == "late"


def test_a_replacement_with_the_same_size_and_modification_time_is_seen(tmp_path, monkeypatch, data_dir):
    """`cp -p` and `touch -r` keep the size and the modification time; the inode and the change time (set by the kernel) still differ."""
    data = data_dir / "A.tsv"
    data.write_text("a\nx\n")
    b, _ = _start(tmp_path, monkeypatch, data)
    assert b.data_status("late").usable
    before = data.stat()
    other = data_dir / "other.tsv"
    other.write_text("z\nx\n")                                       # same size, different content: the column 'a' is gone
    assert other.stat().st_size == before.st_size
    os.utime(other, ns=(before.st_atime_ns, before.st_mtime_ns))
    os.replace(other, data)                                          # a new inode with the old size and the old modification time
    assert data.stat().st_size == before.st_size and data.stat().st_mtime_ns == before.st_mtime_ns
    assert not b.data_status("late").usable


def test_asking_again_does_not_read_or_parse_the_recipe_again_until_a_file_changes(tmp_path, monkeypatch, data_dir):
    import app.src.bootloader as module
    data = data_dir / "A.tsv"
    data.write_text("a\nx\n")
    b, root = _start(tmp_path, monkeypatch, data)
    b.data_status("late")
    calls = []
    real = module.data_paths_of
    monkeypatch.setattr(module, "data_paths_of", lambda *a, **k: calls.append(1) or real(*a, **k))
    for _ in range(5):
        b.data_status("late")
    assert calls == []
    recipe = next((root / "data_analysis_recipes").glob("late.yaml"))
    recipe.write_text(recipe.read_text() + "\n# edited\n")
    b.data_status("late")
    assert len(calls) == 1


def test_s11_unused_metadata_is_refused_by_home_gate_only(tmp_path, monkeypatch, data_dir):
    """D-0773: a metadata table no joined table uses is refused in HOME (not listed, shown beneath the selector) and allowed in the generic check (BLUEPRINT, writers)."""
    import copy
    from app.shared.gate import validate_data_analysis_recipe
    dep, root = _deployment(tmp_path)
    folder = root / "data_analysis_recipes"
    recipe = tiny_recipe("unused_meta")
    recipe["metadata_schema"] = copy.deepcopy(recipe["data_schemas"]["A"])
    recipe["metadata_schema"]["completion"] = {"marker": "metadata_not_in_original_data", "meaning": "no metadata for this entity"}
    path = write_tiny(folder, recipe)
    monkeypatch.setenv("SPARMVET_DEPLOYMENT", str(dep))
    b = Bootloader()
    assert "unused_meta" in b.rejected_data_analysis_recipes and "unused_meta" not in b.available_data_analysis_recipes
    assert any("S11" in text for text in b.rejected_data_analysis_recipes["unused_meta"]["problems"])
    assert not any("S11" in str(p) for p in validate_data_analysis_recipe(path, name_check=None))
    assert any("S11" in str(p) for p in validate_data_analysis_recipe(path, home_gate=True, name_check=None))


def _two_table_recipe(data_a: Path, data_b: Path, joined: bool) -> dict:
    """A (text column a) and B (text columns a and b); with `joined`, a left join J of A with B on a, and the plot reads J."""
    from utils.recipe_factory import minimal_join, minimal_plot, minimal_recipe, minimal_schema
    schemas = {"A": minimal_schema({"a": {"type": "String"}}, label="A"),
               "B": minimal_schema({"a": {"type": "String"}, "b": {"type": "String"}}, label="B")}
    for s in schemas.values():
        s["description"] = "One row per a."
    joins = {"J": minimal_join(["A", "B"], [{"action": "polars_join", "right_ingredient": "B", "on": ["a"], "how": "left", "maintain_order": "left_right"}])} if joined else None
    plot = minimal_plot("J" if joined else "A", {"x": "a"}, [{"name": "plotnine_geom_bar", "params": {}}], label="P")
    plot["description"] = "Count."
    recipe = minimal_recipe("late", label="Two", schemas=schemas, joins=joins, plots={"p": plot})
    recipe["info"]["description"] = "Two tables."
    group = recipe["analysis_groups"].pop("main")
    group.update({"ui_label": "G", "description": "The one group."})
    recipe["analysis_groups"] = {"g": group}
    return recipe


def _start_two(tmp_path, monkeypatch, recipe, data_a: Path, data_b: Path):
    from utils.recipe_factory import write_recipe
    dep, root = _deployment(tmp_path)
    recipes = root / "data_analysis_recipes"
    rel = lambda p: Path(os.path.relpath(p, recipes)).as_posix()      # example-data paths are relative to the recipe's folder (D-1148)
    write_recipe(recipes / "late.yaml", recipe, data={"A": rel(data_a), "B": rel(data_b)})
    monkeypatch.setenv("SPARMVET_DEPLOYMENT", str(dep))
    return Bootloader()


@pytest.mark.parametrize("joined", [False, True])
def test_an_empty_table_beside_a_full_one_is_warned_about_by_name_and_refuses_nothing(tmp_path, monkeypatch, data_dir, joined):
    """D-0745: only the table with no rows is named; the recipe, the other table and a join that reads the empty table stay valid."""
    a, b_file = data_dir / "A.tsv", data_dir / "B.tsv"
    a.write_text("a\nx\ny\n")
    b_file.write_text("a\tb\n")                                      # header, no row
    b = _start_two(tmp_path, monkeypatch, _two_table_recipe(a, b_file, joined), a, b_file)
    assert "late" in b.available_data_analysis_recipes
    status = b.data_status("late")
    assert status.usable and status.missing == () and status.wrong == ()
    (warning,) = status.warnings
    assert "'B'" in warning and "no rows" in warning


def test_a_file_with_no_header_and_no_bytes_is_still_refused(tmp_path, monkeypatch, data_dir):
    """Nothing else changes: a zero-byte file is a wrong file, not an empty table (D-0745 only accepts a header with no rows)."""
    data = data_dir / "A.tsv"
    data.write_text("")
    b, _ = _start(tmp_path, monkeypatch, data)
    assert "late" in b.available_data_analysis_recipes
    status = b.data_status("late")
    assert not status.usable and status.wrong and "empty" in status.wrong[0]
