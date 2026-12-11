"""One test walks every recipe that ships (testing/recipes and its retest folder, the folders the deployments name, the
Gallery examples) against the checker. The rules are read from the one place the checker uses; this file holds no copy of them.

What it guarantees: a recipe, fragment or Gallery example added to any recipe folder is checked without anyone editing this
file. Every recipe file (a top-level YAML of a recipe folder, the rule of `find_data_analysis_recipes` and of the bootloader)
gets the recipe check, the full validate and the data check; every folder a deployment names, and the Gallery, gets the set
check (code X5: a plot id is unique over the recipes shipped together). An empty or unreadable YAML file inside a recipe folder
fails. A recipe that exists to be refused is declared in the EXPECTED_REFUSALS.yml of its folder: the walk asserts the refusal (the
check, the place, the words) and fails when it stops or changes reason. Known exceptions are in ONE table (EXCUSES, empty today): an
excused check that starts to pass, or an excuse that names a file that is gone, fails the test, so the table cannot rot.

The Gallery examples' own data is read through the ingestion and compared with the file by
`app/tests/test_gallery_app_path.py` (all examples), so this file does not repeat it.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_every_recipe_follows_the_spec.py -q
"""
import shutil
from pathlib import Path

from app.tests.example_data_templates import has_example_data
import pytest
import yaml

import transformer.actions  # noqa: F401  (loads the registry the checker reads)
from app.modules.data_analysis_recipe_validator import find_data_analysis_recipes
from app.shared.gate import checker_problems, validate_data_analysis_recipe
from app.modules.home_data_check import validate_data_analysis_recipe_data
from app.shared.catalogues import checker_catalogs
from app.modules.gallery_examples import check_gallery
from utils.declared_plans import declared_plan_book
from utils.recipe_graph import build_graph
from utils.recipe_check import check_recipe_set
from utils.recipe_loader import check_recipe_file, load_recipe
from app.tests.listed_data import copy_recipes

ROOT = Path(__file__).resolve().parents[2]
RECIPES_ROOT = ROOT / "testing" / "recipes"
# the deployment files that ship: the templates and the Posit Connect one, and the testing ones (local, demo, retest, pipeline_test)
DEPLOYMENTS = (ROOT / "config" / "deployment", ROOT / "testing" / "deployments")
GALLERY = ROOT / "assets" / "gallery_data"
GALLERY_RECIPE = "data_analysis_recipe.yaml"

CHECKS = ("not_empty", "recipe_check", "validate", "data_check")

# Known exceptions: (file relative to the project, the checks it is excused from, plain reason, what removes the entry).
# There are none: a recipe that exists to be refused is not an exception, it is declared with its expected refusal in the file
# EXPECTED_REFUSALS.yml of its own folder (see `declared_refusals`). The table stays so that an exception can be written down with
# a reason that is a rule; the test fails when an excused check passes and when a file is gone.
EXCUSES = []
SET_EXCUSES = []
EXCUSED = {(file, check) for file, checks, _, _ in EXCUSES for check in checks}
SET_EXCUSED = {folder for folder, _, _ in SET_EXCUSES}
REFUSALS_FILE = "EXPECTED_REFUSALS.yml"


def rel(path: Path) -> str:
    return str(Path(path).resolve().relative_to(ROOT))


# -- discovery: nothing here names a recipe, a folder or a rule of the checker ---------------------------------------------

def deployment_recipe_folders(deployments: tuple = DEPLOYMENTS):
    """(folders that exist, deployment files whose folder is a documented placeholder).

    The folder is read the way the connector reads it: `locations.data_analysis_recipes`, under `project_root` when the path is
    relative, else under the project. A folder that does not exist is a placeholder when the deployment's `project_root` is one
    (it contains PLACEHOLDER or starts with PATH_TO, as the two template deployments write it); any other missing folder is
    returned in `missing` and fails the test."""
    found, placeholders, missing = [], [], []
    for deployment in sorted(p for folder in deployments for p in folder.rglob("*.yaml")):
        data = yaml.safe_load(deployment.read_text()) or {}
        name = (data.get("locations") or {}).get("data_analysis_recipes")
        if not name:
            continue
        project_root = data.get("project_root")
        folder = Path(name)
        if not folder.is_absolute():
            folder = (Path(project_root) if project_root else ROOT) / folder
        if folder.is_dir():
            found.append((deployment, folder.resolve()))
        elif project_root and ("PLACEHOLDER" in str(project_root) or str(project_root).startswith("PATH_TO")):
            placeholders.append(deployment)
        else:
            missing.append((deployment, folder))
    return found, placeholders, missing


def recipe_folders(recipes_root: Path = RECIPES_ROOT, deployments: tuple = DEPLOYMENTS):
    """Every folder that holds recipes: each folder directly in the recipes folder (the folder itself when it holds recipes), and each folder a deployment names."""
    folders = {d.resolve() for d in recipes_root.iterdir() if d.is_dir() and find_data_analysis_recipes(d)}
    if find_data_analysis_recipes(recipes_root):
        folders.add(recipes_root.resolve())
    folders |= {folder for _, folder in deployment_recipe_folders(deployments)[0]}
    return sorted(folders)


def fragment_files(folder: Path):
    """The YAML files below a recipe folder's own level (the included fragments); the recipes are the ones directly in it."""
    from utils.example_data import is_example_data_file
    top = set(find_data_analysis_recipes(folder))
    return sorted(p for p in Path(folder).rglob("*.yaml") if p not in top and not is_example_data_file(p))      # an example-data file (D-1022) is neither


def discovery_problems(folder: Path):
    """Plain messages for a YAML file of a recipe folder that cannot be a recipe or a fragment: empty, not YAML, no mapping or list."""
    messages = []
    for path in list(find_data_analysis_recipes(folder)) + fragment_files(folder):
        raw, problems = load_recipe(path)
        if path.stat().st_size == 0 or not path.read_text().strip():
            messages.append(f"{rel(path) if ROOT in path.resolve().parents else path} is empty: it is neither a recipe nor an included fragment")
        elif raw is None or problems:
            messages.append(f"{path.name} cannot be read: " + "; ".join(p.text(path.name) for p in problems) if problems
                            else f"{path.name} holds nothing")
        elif not isinstance(raw, (dict, list)):
            messages.append(f"{path.name} is neither a recipe nor an included fragment")
    return messages


def set_check_problems(files, **options):
    """The set check (X5) over the recipes at `files`; plain messages. `options` go to `check_recipe_set` (`named_copies_are_copies`, off by default)."""
    recipes = {}
    for path in files:
        raw, _ = load_recipe(path)
        if isinstance(raw, dict):
            recipes[Path(path).stem] = raw
    return [p.text("recipes") for p in check_recipe_set(recipes, **options)]


def declared_refusals(folders=None):
    """{(recipe file, check): entry} read from the EXPECTED_REFUSALS.yml of each recipe folder: the recipes that exist to be refused,
    with where and why the check must refuse them. The rule lives with the recipes; this file holds no recipe name."""
    found = {}
    for folder in (recipe_folders() if folders is None else folders):
        declaration = Path(folder) / REFUSALS_FILE
        if declaration.is_file():
            for entry in (yaml.safe_load(declaration.read_text()) or {}).get("refusals", []):
                found[(Path(folder) / f"{entry['recipe']}.yaml", entry["check"])] = entry
    return found


def refusal_verdict(errors, entry, recipe_name: str):
    """None when the check refused the recipe at the declared place for the declared reason; else the plain message."""
    if not errors:
        return "this recipe is declared as refused and the check now accepts it: it no longer shows the refusal it exists for"
    place = f"{recipe_name}: {entry['location']}:"
    wrong = [e for e in errors if not e.startswith(place) or not all(word in e for word in entry["contains"])]
    if wrong:
        return "refused for another reason than the declared one (location " + entry["location"] + ", words " + str(entry["contains"]) + "):\n" + "\n".join(wrong)
    return None


def run_check(check: str, path: Path):
    """The errors of one check of one recipe file, as plain messages (an empty list: it passes)."""
    path = Path(path)
    if check == "not_empty":
        raw, problems = load_recipe(path) if path.stat().st_size else (None, [])
        return [] if raw else [f"{path.name} is empty or holds no recipe"]
    if check == "recipe_check":
        return [str(p) for p in checker_problems(path, "run")]
    if check == "validate":
        return [str(p) for p in validate_data_analysis_recipe(path, name_check=None)]
    if check == "data_check":
        return [str(p) for p in validate_data_analysis_recipe_data(path)]
    raise ValueError(check)


def excuse_verdict(errors, excused: bool):
    """None when the result is as expected; else the plain message. An excused check that passes is itself a failure."""
    if excused and not errors:
        return "this check now passes: remove its entry from the table of known exceptions"
    if not excused and errors:
        return "\n".join(errors)
    return None


FOLDERS = recipe_folders()
RECIPE_FILES = [p for folder in FOLDERS for p in find_data_analysis_recipes(folder)]
CASES = [(p, check) for p in RECIPE_FILES for check in CHECKS if check != "data_check" or has_example_data(p)]      # a template with no example data names no data to check (D-1022)
REFUSALS = declared_refusals()
GALLERY_RECIPES = sorted(GALLERY.glob(f"*/{GALLERY_RECIPE}"))


def _case_id(case):
    path, check = case
    return f"{path.parent.name}/{path.stem}::{check}"


# -- the walk ----------------------------------------------------------------------------------------------------------------

def test_discovery_finds_something_everywhere_it_must():
    found, placeholders, missing = deployment_recipe_folders()
    assert found, "no deployment names an existing recipe folder"
    assert missing == [], "a deployment names a recipe folder that does not exist (and it is no documented placeholder): " + str(missing)
    for deployment, folder in found:
        assert find_data_analysis_recipes(folder), f"{rel(deployment)} names {folder}, which holds no recipe"
    assert RECIPE_FILES and GALLERY_RECIPES
    assert placeholders, "the template deployments are expected to be listed as placeholders"


@pytest.mark.parametrize("folder", FOLDERS, ids=lambda f: rel(f))
def test_no_yaml_file_of_a_recipe_folder_is_empty_or_unreadable(folder):
    messages = discovery_problems(folder)
    excused = tuple(file for file, checks, _, _ in EXCUSES if "not_empty" in checks)
    assert [m for m in messages if not m.startswith(excused)] == []


@pytest.mark.parametrize("case", CASES, ids=_case_id)
def test_the_recipe_follows_the_spec(case):
    path, check = case
    errors = run_check(check, path)
    entry = REFUSALS.get((path, check))
    verdict = refusal_verdict(errors, entry, path.name) if entry else excuse_verdict(errors, (rel(path), check) in EXCUSED)
    assert verdict is None, f"{rel(path)}: {check}: {verdict}"


@pytest.mark.parametrize("folder", [f for _, f in deployment_recipe_folders()[0]], ids=lambda f: rel(f))
def test_a_plot_id_is_unique_over_the_recipes_of_a_deployment_folder(folder):
    errors = set_check_problems(find_data_analysis_recipes(folder))
    verdict = excuse_verdict(errors, rel(folder) in SET_EXCUSED)
    assert verdict is None, f"{rel(folder)}: {verdict}"


def test_a_plot_id_is_unique_over_every_recipe_folder_shipped_together():
    """A recipe copied from one folder into another (a template into a deployment) must not clash: all the folders under the recipes folder are checked as one set."""
    errors = set_check_problems([p for folder in sorted(d for d in [RECIPES_ROOT, *RECIPES_ROOT.iterdir()] if d.is_dir()) for p in find_data_analysis_recipes(folder)])
    assert errors == [], "\n".join(errors)


def test_gallery_examples_pass_the_recipe_check_and_the_set_check():
    shipped = check_gallery(GALLERY)
    assert shipped.rejected == {}
    assert len(shipped.accepted) == len(GALLERY_RECIPES) >= 30
    assert set_check_problems(GALLERY_RECIPES) == []


@pytest.mark.parametrize("path", GALLERY_RECIPES, ids=lambda p: p.parent.name)
def test_each_gallery_example_has_no_error_in_the_gallery_profile(path):
    # the stem of a Gallery recipe is its folder's name, as `GalleryManager.check_examples` gives it
    result = check_recipe_file(path, "gallery", file_stem=path.parent.name, catalogs=checker_catalogs())
    assert {"structure", "actions", "components"} <= result.coverage
    assert [p.text(path.parent.name) for p in result.errors] == []


def _as_the_app_runs_it(path: Path, work: Path) -> Path:
    """A Gallery recipe as the app opens it: a copy named <example id>.yaml (the id of an example is its folder name, GP04) with its example-data file listing the
    bundle's example_data.tsv (W5: the recipe names no data file), by the very function `gallery_examples._build` uses."""
    from app.modules.gallery_examples import stage_example
    return stage_example(path.parent, work)[0]


def gallery_errors(path: Path, check: str, work: Path):
    """The errors of one check of one Gallery example, run on its copy named by the example id, through the functions the walk of the shipped recipes uses."""
    return run_check(check, _as_the_app_runs_it(path, work))


@pytest.mark.parametrize("check", ("recipe_check", "validate", "data_check"))
@pytest.mark.parametrize("path", GALLERY_RECIPES, ids=lambda p: p.parent.name)
def test_each_gallery_example_follows_the_spec_as_the_app_runs_it(path, check, tmp_path):
    errors = gallery_errors(path, check, tmp_path)
    assert errors == [], f"{rel(path)}: {check}: " + "\n".join(errors)


def test_a_gallery_example_with_a_broken_key_is_reported(tmp_path):
    source = GALLERY / "bar_simple" / GALLERY_RECIPE
    bundle = tmp_path / "bar_simple"
    bundle.mkdir()
    text = source.read_text()
    assert gallery_errors(source, "recipe_check", tmp_path / "ok") == []
    broken = bundle / GALLERY_RECIPE
    broken.write_text(text.replace("  ui_label:", "  ui_title:", 1))
    assert text != broken.read_text()
    errors = gallery_errors(broken, "recipe_check", tmp_path / "bad")
    assert errors, "a Gallery example with a key of the old form must fail the recipe check"


def test_every_declared_refusal_names_a_recipe_that_exists_and_says_why():
    assert len(REFUSALS) >= 2
    for (path, check), entry in REFUSALS.items():
        assert path in RECIPE_FILES, f"{REFUSALS_FILE} names {path.name}, which is no recipe of its folder: remove the entry"
        assert check in CHECKS and entry["location"] and entry["contains"] and entry["why"], entry


def test_the_table_of_known_exceptions_names_only_files_that_exist():
    for file, _, reason, removed_by in EXCUSES:
        assert (ROOT / file).is_file(), f"{file} is in the table of known exceptions and no longer exists: remove the entry"
        assert reason and removed_by
    for folder, reason, removed_by in SET_EXCUSES:
        assert (ROOT / folder).is_dir(), f"{folder} is in the table of known exceptions and no longer exists: remove the entry"
        assert reason and removed_by
    assert {rel(p) for p in RECIPE_FILES} >= {file for file, _, _, _ in EXCUSES}


def test_beeswarm_sina_is_accepted_and_listed():
    import json
    index = json.loads((GALLERY / "gallery_index.json").read_text())
    assert "beeswarm_sina" in check_gallery(GALLERY).accepted and "beeswarm_sina" in index["registry"]
    assert len(index["registry"]) == len(GALLERY_RECIPES)


# -- the test can fail: each guard is shown on copies, with the SAME functions the walk uses -------------------------------

def _copy_pipelines(tmp_path: Path) -> Path:
    work = tmp_path / "pipelines"
    copy_recipes(ROOT / "testing/recipes", work)
    return work


def test_a_recipe_with_a_required_key_removed_is_reported(tmp_path):
    target = _copy_pipelines(tmp_path) / "3_test_no_joins.yaml"
    assert run_check("recipe_check", target) == []
    lines = target.read_text().split("\n")
    first = next(i for i, line in enumerate(lines) if line.startswith("    ui_label:"))
    target.write_text("\n".join(lines[:first] + lines[first + 1:]))
    assert excuse_verdict(run_check("recipe_check", target), False) is not None


def test_two_recipes_with_the_same_plot_id_are_reported_by_the_set_check(tmp_path):
    work = _copy_pipelines(tmp_path)
    assert set_check_problems([work / "3_test_no_joins.yaml"]) == []
    shutil.copy(work / "3_test_no_joins.yaml", work / "3_copy.yaml")
    problems = set_check_problems([work / "3_test_no_joins.yaml", work / "3_copy.yaml"])
    assert problems and all("plot id" in p for p in problems)


def test_an_audit_recipe_beside_its_original_passes_the_check_and_is_a_copy_for_the_set_check(tmp_path):
    """The audit recipe as `audit_recipe_of` writes it (with a step at tier 1 of ResFinder) passes the recipe check with `info.audit_of`; the set check counts the plot ids it shares with its
    original as a clash by default (D-0534 stands), gives none with the exemption switched on explicitly, and with the key removed it clashes again (D-0354, D-0690)."""
    import yaml
    from app.modules.audit_places import audit_recipe_of
    from utils.table_keys import load_data_analysis_recipe
    from app.modules.session_manager import make_audit_step
    work = _copy_pipelines(tmp_path)
    original = work / "1_test_data_ST22_dummy.yaml"
    raw = load_data_analysis_recipe(original).raw
    node = make_audit_step("filter_row", {"column": "sample_id", "op": "ne", "value": "x", "na": "keep"}, reason="a test reason", place="T1:ResFinder",
                           started_from="subtab_amr_heatmap")
    recipe = audit_recipe_of(raw, [node], "1_test_data_ST22_dummy", "2026-11-26", declared_plan_book(build_graph(raw)))
    assert recipe["info"]["audit_of"] == "1_test_data_ST22_dummy"
    target = work / f"{recipe['id']}.yaml"
    target.write_text(yaml.safe_dump(recipe, sort_keys=False, allow_unicode=True), encoding="utf-8")
    assert run_check("recipe_check", target) == []
    # By default `info.audit_of` changes nothing: side by side in ONE folder the original and its audit recipe clash today (X5). That is the open question the later switch of the
    # recipe HOME reads (D-0690, parked) will answer; the exemption is built but off, and no caller turns it on.
    assert any("plot id" in p for p in set_check_problems([original, target]))
    assert set_check_problems([original, target], named_copies_are_copies=True) == []
    del recipe["info"]["audit_of"]
    target.write_text(yaml.safe_dump(recipe, sort_keys=False, allow_unicode=True), encoding="utf-8")
    assert any("plot id" in p for p in set_check_problems([original, target], named_copies_are_copies=True))


def test_an_empty_yaml_file_in_a_recipe_folder_is_reported(tmp_path):
    folder = tmp_path / "newfolder"
    (folder / "sub").mkdir(parents=True)
    assert discovery_problems(folder) == []
    (folder / "leftover.yaml").write_text("")
    (folder / "sub" / "fragment.yaml").write_text("   \n")
    messages = discovery_problems(folder)
    assert len(messages) == 2 and all("empty" in m for m in messages)
    assert run_check("not_empty", folder / "leftover.yaml") != []


def test_a_recipe_declared_as_refused_that_is_accepted_makes_the_guard_fail(tmp_path):
    target = _copy_pipelines(tmp_path) / "3_test_no_joins.yaml"
    entry = {"recipe": target.stem, "check": "recipe_check", "location": "data_schemas.X", "contains": ["word"], "why": "w"}
    assert "now accepts it" in refusal_verdict(run_check("recipe_check", target), entry, target.name)


def test_a_declared_refusal_for_another_reason_makes_the_guard_fail():
    entry = REFUSALS[(RECIPES_ROOT / "retest" / "retest_broken_header.yaml", "data_check")]
    errors = run_check("data_check", RECIPES_ROOT / "retest" / "retest_broken_header.yaml")
    assert refusal_verdict(errors, entry, "retest_broken_header.yaml") is None
    assert "another reason" in refusal_verdict(errors, {**entry, "location": "data_schemas.Other"}, "retest_broken_header.yaml")
    assert "another reason" in refusal_verdict(errors, {**entry, "contains": ["a word that is not there"]}, "retest_broken_header.yaml")
    assert "another reason" in refusal_verdict(["retest_broken_header.yaml: data_schemas.Genes: a disk error"], entry, "retest_broken_header.yaml")


def test_an_excused_check_that_passes_makes_the_guard_fail(tmp_path):
    target = _copy_pipelines(tmp_path) / "3_test_no_joins.yaml"
    assert run_check("recipe_check", target) == []
    assert "now passes" in excuse_verdict(run_check("recipe_check", target), True)
    assert excuse_verdict(["an error"], True) is None
