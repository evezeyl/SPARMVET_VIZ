"""One test walks every recipe that ships (testing/recipes and its retest folder, the folders the deployments name, the
Gallery examples) against the checker. The rules are read from the one place the checker uses; this file holds no copy of them.

What it guarantees: a recipe, fragment or Gallery example added to any recipe folder is checked without anyone editing this
file. Every recipe file (a top-level YAML of a recipe folder, the rule of `find_data_analysis_recipes` and of the bootloader)
gets the recipe check, the full validate and the data check. There is no check across the recipes of a folder: a plot id is
unique within its recipe only, and two recipes may use the same one (D-0771, D-1168). An empty or unreadable YAML file inside a
recipe folder fails. A recipe that exists to be refused is declared in the EXPECTED_REFUSALS.yml of its folder: the walk asserts the refusal (the
check, the place, the words) and fails when it stops or changes reason. Known exceptions are in ONE table (EXCUSES, empty today): an
excused check that starts to pass, or an excuse that names a file that is gone, fails the test, so the table cannot rot.

The Gallery examples' own data is read through the ingestion and compared with the file by
`app/tests/test_gallery_app_path.py` (all examples), so this file does not repeat it.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_every_recipe_follows_the_spec.py -q
"""
import re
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
from utils import recipe_guide
from utils.declared_plans import declared_plan_book
from utils.recipe_graph import build_graph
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
EXCUSED = {(file, check) for file, checks, _, _ in EXCUSES for check in checks}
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
    placed = f"({entry['location']}."          # a problem with a file and line holds its path of keys in brackets at the end (D-0342)
    wrong = [e for e in errors if not (e.startswith(place) or (e.startswith(f"{recipe_name}: ") and placed in e)) or not all(word in e for word in entry["contains"])]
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
CASE_PARAMS = CASES
REFUSALS = declared_refusals()
GALLERY_RECIPES = sorted(GALLERY.glob(f"*/{GALLERY_RECIPE}"))
GALLERY_PARAMS = GALLERY_RECIPES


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


# -- the empty text in `null_values`: what keeps the shipped results as they are -------------------------------------------
# A shipped recipe names "" in every `null_values` list it writes, so that an empty cell of a shipped table stays "no value" (D-1855). An exception is one line
# here: (file relative to the project, why an empty cell is an empty text there). There are none.
WITHOUT_EMPTY_TEXT: dict[str, str] = {}


class _AnyTag(yaml.SafeLoader):
    """Reads one recipe file on its own: an `!include` is left out, the file it names is read in its turn."""


_AnyTag.add_multi_constructor("!", lambda loader, suffix, node: None)


def null_value_lists(node):
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "null_values":
                yield value
            yield from null_value_lists(value)
    elif isinstance(node, list):
        for value in node:
            yield from null_value_lists(value)


def files_without_the_empty_text(files) -> list:
    """The files that write a `null_values` list without "" (a value that is not a list is the recipe check's to refuse)."""
    found = []
    for path in files:
        try:
            raw = yaml.load(path.read_text(encoding="utf-8"), Loader=_AnyTag)
        except yaml.YAMLError:
            continue      # an unreadable file of a recipe folder fails `test_no_yaml_file_of_a_recipe_folder_is_empty_or_unreadable`
        if any(isinstance(words, list) and "" not in words for words in null_value_lists(raw)):
            found.append(path)
    return found


def shipped_yaml_files() -> list:
    return sorted({p for folder in FOLDERS for p in folder.rglob("*.yaml")} | set(GALLERY_RECIPES))


def test_every_shipped_recipe_names_the_empty_text_in_every_null_values_list():
    files = shipped_yaml_files()
    assert sum(1 for p in files if "null_values" in p.read_text(encoding="utf-8")) > 40
    assert [rel(p) for p in files_without_the_empty_text(files)] == sorted(WITHOUT_EMPTY_TEXT)


def test_a_list_without_the_empty_text_is_reported_for_a_table_and_for_a_field(tmp_path):
    for name, body in (("table", 'null_values: []\n'), ("field", 'null_values: [""]\ninput_fields: {a: {type: String, null_values: ["NA"]}}\n'),
                       ("kept", 'null_values: ["NA", ""]\nsteps: !include other.yaml\n')):
        (tmp_path / f"{name}.yaml").write_text(body)
    assert [p.stem for p in files_without_the_empty_text(sorted(tmp_path.glob("*.yaml")))] == ["field", "table"]


@pytest.mark.parametrize("case", CASE_PARAMS, ids=_case_id)
def test_the_recipe_follows_the_spec(case):
    path, check = case
    errors = run_check(check, path)
    entry = REFUSALS.get((path, check))
    verdict = refusal_verdict(errors, entry, path.name) if entry else excuse_verdict(errors, (rel(path), check) in EXCUSED)
    assert verdict is None, f"{rel(path)}: {check}: {verdict}"


def test_gallery_examples_pass_the_recipe_check():
    shipped = check_gallery(GALLERY)
    assert shipped.rejected == {}
    assert len(shipped.accepted) == len(GALLERY_RECIPES) >= 30


@pytest.mark.parametrize("path", GALLERY_PARAMS, ids=lambda p: p.parent.name)
def test_each_gallery_example_has_no_error_in_the_gallery_profile(path):
    # the stem of a Gallery recipe is its folder's name, as `GalleryManager.check_examples` gives it
    result = check_recipe_file(path, "gallery", file_stem=path.parent.name, catalogs=checker_catalogs())
    assert {"structure", "actions", "components"} <= result.coverage
    assert [p.text(path.parent.name) for p in result.errors] == []


def _as_the_app_runs_it(path: Path, work: Path) -> Path:
    """A Gallery recipe as the app opens it: a copy named <example id>.yaml (the id of an example is its folder name, GP04) with its example-data file listing the
    bundle's example_data.tsv (W5: the recipe names no data file), by the very function `gallery_examples._build` uses."""
    from app.modules.gallery_examples import stage_example
    return stage_example(path.parent, work)


def gallery_errors(path: Path, check: str, work: Path):
    """The errors of one check of one Gallery example, run on its copy named by the example id, through the functions the walk of the shipped recipes uses."""
    return run_check(check, _as_the_app_runs_it(path, work))


@pytest.mark.parametrize("path,check", [(p, c) for p in GALLERY_RECIPES for c in ("recipe_check", "validate", "data_check")],
                         ids=lambda v: v.parent.name if isinstance(v, Path) else v)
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


def test_two_recipes_with_the_same_plot_id_in_one_folder_both_pass_every_check(tmp_path):
    """D-0771, D-1168: a plot id is unique within its recipe; a copy of a recipe under another id, in the same folder, keeps its plot ids and passes the recipe check,
    the full validate and the data check like the original."""
    work = _copy_pipelines(tmp_path)
    original = work / "3_test_no_joins.yaml"
    copy = work / "3_copy.yaml"
    copy.write_text(original.read_text().replace("id: 3_test_no_joins", "id: 3_copy", 1))
    listing = work / "3_test_no_joins.data.yaml"
    if listing.exists():
        (work / "3_copy.data.yaml").write_text(listing.read_text().replace("recipe_id: 3_test_no_joins", "recipe_id: 3_copy", 1))
    import yaml
    plots = lambda path: {p for g in yaml.safe_load(path.read_text().replace("!include", ""))["analysis_groups"].values() for p in g["plots"]}
    assert plots(original) and plots(original) == plots(copy), "the copy uses the same plot ids"
    for path in (original, copy):
        for check in ("recipe_check", "validate"):
            assert run_check(check, path) == [], (path.name, check)
        if has_example_data(path):
            assert run_check("data_check", path) == [], (path.name, "data_check")


def test_an_audit_recipe_beside_its_original_is_refused_by_the_recipes_folder_check(tmp_path):
    """An audit recipe (the audit copy of HOME, `audit_places.audit_copy_for`, with a step at tier 1 of ResFinder, under the id `<id>_audit` and `info.audit_of`; the export writes no such file any more, ADR-108) is an audit recipe, and the recipes folder holds templates only (D-1290): the check of the
    folder refuses it (AU05) at the key and at the step, and its original passes. It keeps the original's plot ids, which is no clash: a plot id is unique per recipe (D-0771, D-1168)."""
    import yaml
    from app.modules.audit_places import audit_copy_for
    from app.modules.flat_recipe import flat_recipe_of
    from utils.table_keys import load_data_analysis_recipe
    from app.modules.session_manager import make_audit_step
    work = _copy_pipelines(tmp_path)
    original = work / "1_test_data_ST22_dummy.yaml"
    raw = load_data_analysis_recipe(original).raw
    node = make_audit_step("filter_row", {"column": "sample_id", "op": "ne", "value": "x", "na": "keep"}, reason="a test reason", place="T1:ResFinder",
                           started_from="subtab_amr_heatmap")
    recipe = flat_recipe_of(audit_copy_for(raw, [node], declared_plan_book(build_graph(raw))).recipe)      # the one-file form, without the loader's root-level `plots` mirror
    recipe["id"] = "1_test_data_ST22_dummy_audit"
    recipe["info"] = {**(recipe.get("info") or {}), "audit_of": "1_test_data_ST22_dummy"}
    target = work / f"{recipe['id']}.yaml"
    target.write_text(yaml.safe_dump(recipe, sort_keys=False, allow_unicode=True), encoding="utf-8")
    refused = run_check("recipe_check", target)
    assert len(refused) == 2 and all("AU05" in line for line in refused), refused
    assert run_check("recipe_check", original) == []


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


# -- what a removal in the audit can make false (item 628) ------------------------------------------------------------------
# A recipe that completes combinations, joins from the left or fills empty values can turn a removed result into a result that says "none", or keep a number worked out
# before the removal. Every such recipe has a case: the test that removes results from it and checks what its figures say, or the reason why there is none yet.

REMOVAL_CASES = {
    "testing/recipes/1_test_data_ST22_dummy.yaml": "app/tests/test_demo_removal_cases.py",
    "testing/recipes/cgmlst_hamming.yaml": "app/tests/test_cgmlst_removal_cases.py",
    "testing/recipes/3_test_no_joins.yaml": "a test recipe of the engine: it fills one missing sequence type and draws no figure from results",
    "testing/recipes/figshare_integration.yaml": "app/tests/test_figshare_figures_equal_the_data.py",
}


def _nodes(node):
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from _nodes(value)
    elif isinstance(node, list):
        for value in node:
            yield from _nodes(value)
    else:
        yield node


def removal_sensitive(raw) -> set:
    """The constructs of a recipe that can make a removal say something false: completed combinations, left (right, full) joins, filled empty values."""
    found = set()
    for node in _nodes(raw):
        if isinstance(node, str) and (".fill_null(" in node or ".fill_nan(" in node):
            found.add("a fill of empty values in an expression")
        if not isinstance(node, dict):
            continue
        action = node.get("action")
        if action in ("step_complete", "polars_fill_null", "polars_fill_nan", "polars_interpolate"):
            found.add(action)
        if action in ("polars_join", "polars_join_asof", "modif_join_where") and node.get("how") in ("left", "right", "full"):
            found.add(f"{action} how: {node['how']}")
    return found


def shipped_recipe_files() -> list:
    return [p for folder in recipe_folders() for p in find_data_analysis_recipes(folder)] + sorted(GALLERY.rglob(GALLERY_RECIPE))


def missing_cases(files, cases) -> list:
    """One plain message for each recipe that needs a removal case and has none, and for each entry that is no longer needed."""
    messages, seen = [], set()
    for path in files:
        raw, _ = load_recipe(path)
        found = removal_sensitive(raw)
        name = rel(path)
        if not found:
            continue
        seen.add(name)
        if name not in cases:
            messages.append(f"{name} uses {', '.join(sorted(found))}: after a removal in the audit its figures can say something false. Write a test that removes results from "
                            f"it and checks what its figures then say (as app/tests/test_demo_removal_cases.py does), and add it to REMOVAL_CASES in {Path(__file__).name}.")
    messages += [f"{name} is in REMOVAL_CASES and needs no case: take the entry out" for name in cases if name not in seen]
    messages += [f"{name}: the case file {case} of REMOVAL_CASES does not exist" for name, case in cases.items() if case.endswith(".py") and not (ROOT / case).is_file()]
    return messages


def test_every_recipe_that_can_say_something_false_after_a_removal_has_a_case():
    assert missing_cases(shipped_recipe_files(), REMOVAL_CASES) == []


def test_a_new_recipe_with_a_left_join_or_a_completion_and_no_case_is_named():
    files = shipped_recipe_files()
    messages = missing_cases(files, {k: v for k, v in REMOVAL_CASES.items() if not k.endswith("1_test_data_ST22_dummy.yaml")})
    assert len(messages) == 1 and "1_test_data_ST22_dummy.yaml uses" in messages[0] and "step_complete" in messages[0] and "REMOVAL_CASES" in messages[0]
    assert removal_sensitive({"steps": [{"action": "polars_join", "how": "inner"}, {"action": "polars_select"}]}) == set()
    assert removal_sensitive({"steps": [{"action": "polars_with_columns", "named_exprs": {"a": "pl.col('a').fill_null(0)"}}]}) != set()


# A shipped recipe does not say that something was looked for and is absent: after a removal the same words would be false (item 630).
ABSENCE_WORDS = re.compile(r"\bno[- ]hits?\b|\bnot found\b|\bhas none\b", re.IGNORECASE)


def absence_claims(path: Path) -> list:
    """The places of a recipe (every value and key, the comments of the steps included) and of its guide that claim an absence."""
    raw, _ = load_recipe(path)
    texts = [str(node) for node in _nodes(raw) if isinstance(node, str)]
    texts += [str(key) for node in _nodes(raw) if isinstance(node, dict) for key in node]
    guide = recipe_guide.find_guide(path)
    if guide is not None and guide.name.endswith(recipe_guide.GUIDE_SUFFIX):
        texts += guide.read_text(encoding="utf-8").splitlines()
    return [text for text in texts if ABSENCE_WORDS.search(text)]


def test_no_shipped_recipe_says_that_something_is_absent():
    found = {rel(path): claims[:5] for path in shipped_recipe_files() if (claims := absence_claims(path))}
    assert found == {}


@pytest.mark.parametrize("text", ["no hit", "a no-hit line", "The gene was Not Found.", "the sample has none of the listed genes"])
def test_the_words_of_absence_are_recognised(tmp_path, text):
    recipe = tmp_path / "r.yaml"
    recipe.write_text(yaml.safe_dump({"id": "r", "tier1": {"steps": [{"action": "polars_select", "comment": text}]}}), encoding="utf-8")
    assert absence_claims(recipe) == [text]
    (tmp_path / "r_guide.md").write_text(f"In the guide: {text}\n", encoding="utf-8")
    assert len(absence_claims(recipe)) == 2
