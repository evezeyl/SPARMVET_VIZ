"""The script `assets/scripts/migrate_from_keyword.py` and its mapping file (FROM-KEYWORD-FORMAT slice S3; DESIGN.md 11.4, 11.5).

The rules of the text edit itself are tested in `libs/utils/tests/test_from_migration.py`. Here: the script's safety (nothing is written without --apply,
never on dev or main, the report is a new file under tmpAI/, Eve's private recipes are skipped), the one table of old component names of `libs/viz_factory`,
the mapping file against the S0 mapping, and the shipped recipes migrated on COPIES and read by the app's checker.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_migrate_from_keyword.py -q
"""
import importlib.util
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from utils.from_migration import migrate_recipe
from utils.recipe_check import check_recipe
from viz_factory.old_names import old_component_names

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "assets" / "scripts" / "migrate_from_keyword.py"
MAPPING = ROOT / "app" / "tests" / "golden" / "from_migration_mapping.yaml"
S0_MAPPING = ROOT / "app" / "tests" / "golden" / "from_s0_mapping.yaml"


def _script():
    spec = importlib.util.spec_from_file_location("migrate_from_keyword", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


cli = _script()

OLD_RECIPE = """\
id: r
spec_version: 1
data_engine: python-polars
plot_engine: python-plotnine
data_schemas:
  A:
    ui_label: A
    source:
      type: local_tsv
    input_fields:
      k: {original_name: k, type: String}
    tier1:
      steps: []
analysis_groups:
  g:
    ui_label: G
    plots:
      p:
        ui_label: P
        target_dataset: A
        layers:
          - name: geom_col
"""


ENV = {**os.environ, "PYTHONPATH": os.pathsep.join([str(ROOT), *sorted(str(p) for p in (ROOT / "libs").glob("*/src"))])}


def project(tmp_path: Path, branch: str = "build") -> Path:
    """A git repository with one recipe in the old form, on the given branch."""
    subprocess.run(["git", "init", "-q", "-b", branch, str(tmp_path)], check=True)
    (tmp_path / "recipes").mkdir()
    (tmp_path / "recipes" / "r.yaml").write_text(OLD_RECIPE, encoding="utf-8")
    (tmp_path / "tmpAI").mkdir()
    return tmp_path


def run_cli(tmp_path: Path, *args: str):
    return subprocess.run([sys.executable, str(SCRIPT), "--project-root", str(tmp_path), *args],
                          capture_output=True, text=True, cwd=tmp_path, env=ENV)


class TestSafety:
    def test_help_works_and_says_what_it_does(self):
        done = subprocess.run([sys.executable, str(SCRIPT), "--help"], capture_output=True, text=True, env=ENV)
        assert done.returncode == 0 and "--apply" in done.stdout and "Without --apply nothing is written" in done.stdout

    def test_nothing_is_written_without_apply(self, tmp_path):
        project(tmp_path)
        done = run_cli(tmp_path, "recipes")
        assert done.returncode == 0 and "CHANGES" in done.stdout
        assert (tmp_path / "recipes" / "r.yaml").read_text(encoding="utf-8") == OLD_RECIPE

    def test_apply_writes_on_a_build_branch_and_a_second_run_changes_nothing(self, tmp_path):
        project(tmp_path)
        assert run_cli(tmp_path, "recipes", "--apply").returncode == 0
        text = (tmp_path / "recipes" / "r.yaml").read_text(encoding="utf-8")
        assert "target_dataset" not in text and "from: A" in text and "plotnine_geom_col" in text
        again = run_cli(tmp_path, "recipes", "--apply")
        assert "0 file(s) to write" in again.stdout

    @pytest.mark.parametrize("branch", ["dev", "main"])
    def test_apply_is_refused_on_dev_and_main(self, tmp_path, branch):
        project(tmp_path, branch)
        done = run_cli(tmp_path, "recipes", "--apply")
        assert done.returncode == 2 and "REFUSED" in done.stderr
        assert (tmp_path / "recipes" / "r.yaml").read_text(encoding="utf-8") == OLD_RECIPE

    def test_the_report_is_a_new_file_under_tmpai(self, tmp_path):
        project(tmp_path)
        assert run_cli(tmp_path, "recipes", "--report", str(tmp_path / "tmpAI" / "r.txt")).returncode == 0
        assert "CHANGES" in (tmp_path / "tmpAI" / "r.txt").read_text(encoding="utf-8")
        assert run_cli(tmp_path, "recipes", "--report", str(tmp_path / "tmpAI" / "r.txt")).returncode == 2           # exists: refused
        outside = run_cli(tmp_path, "recipes", "--report", str(tmp_path / "elsewhere.txt"))
        assert outside.returncode == 2 and not (tmp_path / "elsewhere.txt").exists()

    def test_a_private_recipe_is_skipped_by_name_and_never_read(self, tmp_path):
        project(tmp_path)
        private = tmp_path / "recipes" / "app_surveillance_private.yaml"
        private.write_text("id: app_surveillance_private\nSECRET: [unclosed\n", encoding="utf-8")       # unreadable on purpose: reading it would be refused
        done = run_cli(tmp_path, "recipes", "--apply")
        assert "SKIPPED app_surveillance_private.yaml" in done.stdout and "--only" in done.stdout and "--include-private" in done.stdout    # the message names the command
        assert "SECRET" not in done.stdout + done.stderr and private.read_text(encoding="utf-8").startswith("id: app_surveillance_private")

    def test_an_example_data_file_is_not_a_recipe(self, tmp_path):
        project(tmp_path)
        (tmp_path / "recipes" / "r.data.yaml").write_text("recipe_id: r\ntables: {}\n", encoding="utf-8")
        assert "1 recipe file(s)" in run_cli(tmp_path, "recipes").stdout

    def test_a_refused_recipe_is_listed_with_its_reason_and_not_written(self, tmp_path):
        project(tmp_path)
        text = OLD_RECIPE.replace("tier1:\n      steps: []\n", "tier1:\n      steps: []\n    tier2:\n      steps:\n        - action: polars_head\n          n: 2\n")
        (tmp_path / "recipes" / "r.yaml").write_text(text, encoding="utf-8")
        done = run_cli(tmp_path, "recipes", "--apply")
        assert "REFUSED" in done.stdout and "needs a name" in done.stdout
        assert (tmp_path / "recipes" / "r.yaml").read_text(encoding="utf-8") == text

    def test_the_mapping_key_of_a_recipe_and_a_gallery_example(self, tmp_path):
        assert cli.mapping_key(tmp_path / "testing" / "recipes" / "x.yaml", tmp_path) == "testing/recipes::x"
        assert cli.mapping_key(tmp_path / "assets" / "gallery_data" / "bar" / "data_analysis_recipe.yaml", tmp_path) == "assets/gallery_data::bar"


class TestComponentNames:
    """The names come from the ONE table of the registry; there is no second list."""

    def test_every_old_name_of_the_registry_is_renamed_to_its_new_name(self, tmp_path):
        old = old_component_names()
        assert len(old) > 150
        bad = []
        for name, new in sorted(old.items()):
            path = tmp_path / f"{name}.yaml"
            path.write_text(OLD_RECIPE.replace("geom_col", name), encoding="utf-8")
            out = migrate_recipe(path, None, old)
            text = out.files.get(path, "")
            if out.refused or f"name: {new}\n" not in text:
                bad.append((name, new, out.refused))
        assert bad == []

    def test_both_names_of_the_removed_coord_lims_become_the_exact_component(self):
        old = old_component_names()
        assert old["coord_lims"] == "plotnine_coord_cartesian" and old["step_coord_lims"] == "plotnine_coord_cartesian"

    def test_the_script_hands_in_the_registry_table_and_does_not_keep_one(self):
        source = SCRIPT.read_text(encoding="utf-8")
        assert "old_component_names" in source and "plotnine_geom_col" not in source


class TestMappingFile:
    def test_every_recipe_with_places_in_the_s0_mapping_has_the_same_places_in_the_new_one(self):
        new = yaml.safe_load(MAPPING.read_text(encoding="utf-8"))["recipes"]
        s0 = yaml.safe_load(S0_MAPPING.read_text(encoding="utf-8"))
        merged = {}
        for merge in s0.get("join_merges") or []:
            for table in merge["joins"]:
                merged[table] = merge["into"]
        for key, entry in s0["recipes"].items():
            wanted = sorted((p["kind"], merged.get(p["table"], p["table"])) for p in (entry.get("places") or {}).values() if p["kind"] != "none")
            got = sorted((p["kind"], p["table"]) for p in ((new.get(key) or {}).get("places") or {}).values())
            assert got == wanted, key

    def test_the_names_of_the_places_of_a_recipe_are_unique_and_inside_the_budget(self):
        new = yaml.safe_load(MAPPING.read_text(encoding="utf-8"))["recipes"]
        for key, entry in new.items():
            names = list(entry.get("places", {})) + [m["into"] for m in entry.get("join_merges", [])]
            assert len(names) == len(set(names)), key
            assert all(len(n) <= 60 for n in names), key                  # a T2 is stored in three folders: the name budget (PLACE_NAMES.md)


SHIPPED = ["testing/recipes/1_test_data_ST22_dummy", "testing/recipes/cgmlst_hamming", "testing/recipes/figshare_integration",
           "testing/recipes/retest/retest_tier2", "app/tests/equality/recipes/1_test_data_ST22_dummy_dirty"]


# The mapping file describes the recipes in the form BEFORE `from:`. The shipped recipes were rewritten once with it (commit 012a01b2a); their text today is
# already in the new form, and migrating that text changes nothing, so the test would not read the mapping at all. The old text is taken from the commit before.
OLD_FORM_COMMIT = "012a01b2a^"


def _old_form_copy(name, folder):
    """Put the recipe `name` and the folder it includes from, as they were before the rewrite, into `folder` (from git, not from the working copy)."""
    probe = subprocess.run(["git", "-C", str(ROOT), "cat-file", "-e", OLD_FORM_COMMIT + ":" + name + ".yaml"], capture_output=True, text=True)
    assert probe.returncode == 0, f"the old text of {name} is not in git ({OLD_FORM_COMMIT}); a clone without that history cannot run this test: " + probe.stderr.strip()
    paths = [name + ".yaml"]
    if subprocess.run(["git", "-C", str(ROOT), "cat-file", "-e", OLD_FORM_COMMIT + ":" + name], capture_output=True).returncode == 0:
        paths.append(name)
    archive = subprocess.run(["git", "-C", str(ROOT), "archive", OLD_FORM_COMMIT, *paths], capture_output=True, check=True).stdout
    unpacked = folder.parent / (folder.name + "_unpacked")
    unpacked.mkdir()
    subprocess.run(["tar", "-x", "-C", str(unpacked)], input=archive, check=True)
    shutil.copytree(unpacked / Path(name).parent, folder, dirs_exist_ok=True)


@pytest.mark.parametrize("name", SHIPPED)
def test_a_shipped_recipe_migrated_on_a_copy_is_read_and_checked_by_the_app(tmp_path, name):
    """The recipe in its old form (from git) is copied with the folder it includes from, migrated by the real mapping, loaded by the app's loader and judged by the checker: no error."""
    folder = tmp_path / Path(name).parent.name
    _old_form_copy(name, folder)
    source = ROOT / name
    mapping = yaml.safe_load(MAPPING.read_text(encoding="utf-8"))["recipes"]
    key = cli.mapping_key(ROOT / (name + ".yaml"), ROOT)
    copy = folder / (source.name + ".yaml")
    # it is the old form, not today's text: no file of the copy (the recipe or an included file) has the key `from:` at the start of a line
    assert all(re.search(r"^[ \t]*(- +)?from:", p.read_text(encoding="utf-8"), re.M) is None for p in folder.rglob("*.yaml")), name
    out = migrate_recipe(copy, mapping.get(key), old_component_names())
    assert out.refused is None
    for path, text in out.files.items():
        path.write_text(text, encoding="utf-8")
    # the checker of the format (the structure, the registries); the gate's second half, `engine_load_problems`, still reads the form before `from:` in
    # libs/transformer/data_wrangler.py:73 (S4: "a tier holds data_engine and steps only") and is not asked here
    from app.shared.gate import checker_problems
    problems = checker_problems(copy, "run", False)
    assert problems == [], [str(p)[:200] for p in problems]


class TestPrivateRecipe:
    """The recipe that is kept out of git: never opened by a normal run; migrated only when the person names that one file with --include-private."""

    PRIVATE = "app_surveillance_x.yaml"

    def private_project(self, tmp_path):
        project(tmp_path)
        (tmp_path / "recipes" / self.PRIVATE).write_text(OLD_RECIPE.replace("id: r", "id: app_surveillance_x"), encoding="utf-8")
        return tmp_path / "recipes" / self.PRIVATE

    def test_a_normal_run_never_opens_it(self, tmp_path, monkeypatch):
        private = self.private_project(tmp_path)
        opened = []
        real_open = open
        monkeypatch.setattr("builtins.open", lambda f, *a, **k: (opened.append(str(f)), real_open(f, *a, **k))[1])
        for name in ("read_text", "read_bytes", "open"):
            real = getattr(Path, name)
            monkeypatch.setattr(Path, name, lambda self, *a, _real=real, **k: (opened.append(str(self)), _real(self, *a, **k))[1])
        monkeypatch.chdir(tmp_path)
        cli.main(["--project-root", str(tmp_path), "--mapping", str(tmp_path / "none.yaml"), "recipes", "--apply"])
        cli.main(["--project-root", str(tmp_path), "--mapping", str(tmp_path / "none.yaml"), "--only", str(private)])
        assert any(path.endswith("r.yaml") for path in opened)                 # the proof works: the other recipe was opened
        assert not any(self.PRIVATE in path for path in opened)

    def test_include_private_needs_only(self, tmp_path):
        self.private_project(tmp_path)
        done = run_cli(tmp_path, "recipes", "--include-private")
        assert done.returncode == 2 and "--only" in done.stderr

    def test_named_with_the_flag_it_is_shown_side_by_side_and_changes_nothing_without_apply(self, tmp_path):
        private = self.private_project(tmp_path)
        done = run_cli(tmp_path, "--only", str(private), "--include-private")
        assert done.returncode == 0 and "old (left) | new (right)" in done.stdout and "target_dataset" in done.stdout and "from: A" in done.stdout
        assert "target_dataset" in private.read_text(encoding="utf-8")

    def test_applied_it_is_migrated_with_a_copy_of_the_original_beside_it_even_on_dev(self, tmp_path):
        subprocess.run(["git", "init", "-q", "-b", "dev", str(tmp_path)], check=True)
        (tmp_path / "recipes").mkdir()
        (tmp_path / "tmpAI").mkdir()
        private = tmp_path / "recipes" / self.PRIVATE
        private.write_text(OLD_RECIPE.replace("id: r", "id: app_surveillance_x"), encoding="utf-8")
        done = run_cli(tmp_path, "--only", str(private), "--include-private", "--apply")
        assert done.returncode == 0, done.stderr
        assert "from: A" in private.read_text(encoding="utf-8")
        assert (tmp_path / "recipes" / (self.PRIVATE + ".before-from")).read_text(encoding="utf-8").count("target_dataset") == 1

    def test_without_the_flag_the_one_named_file_is_skipped_with_the_command(self, tmp_path):
        private = self.private_project(tmp_path)
        done = run_cli(tmp_path, "--only", str(private), "--apply")
        assert done.returncode == 0 and "--include-private" in done.stdout and "target_dataset" in private.read_text(encoding="utf-8")


class TestRecipesTogether:
    def shared(self, tmp_path):
        project(tmp_path)
        (tmp_path / "recipes" / "r.yaml").unlink()
        tier = tmp_path / "recipes" / "t2.yaml"
        tier.write_text("steps:\n  - action: polars_head\n    n: 2\n", encoding="utf-8")
        for name in ("r1", "r2"):
            text = OLD_RECIPE.replace("id: r", f"id: {name}").replace("    tier1:\n      steps: []\n", "    tier1:\n      steps: []\n    tier2: !include 't2.yaml'\n")
            (tmp_path / "recipes" / f"{name}.yaml").write_text(text, encoding="utf-8")
        return tier

    def mapping(self, tmp_path, label2):
        entry = lambda label: {"places": {"first_rows": {"kind": "named_t2", "table": "A", "ui_label": label, "from": "A", "take": {"tier2_of": "A"}}}}
        path = tmp_path / "map.yaml"
        path.write_text(yaml.safe_dump({"recipes": {"recipes::r1": entry("same"), "recipes::r2": entry(label2)}}), encoding="utf-8")
        return path

    def test_an_included_file_that_would_get_two_different_texts_refuses_both_recipes(self, tmp_path):
        tier = self.shared(tmp_path)
        before = {p: p.read_text(encoding="utf-8") for p in (tmp_path / "recipes").glob("*.yaml")}
        done = subprocess.run([sys.executable, str(SCRIPT), "--project-root", str(tmp_path), "--mapping", str(self.mapping(tmp_path, "other")), "recipes", "--apply"],
                              capture_output=True, text=True, cwd=tmp_path, env=ENV)
        assert done.stdout.count("REFUSED") == 2 and "two different new texts" in done.stdout
        assert {p: p.read_text(encoding="utf-8") for p in (tmp_path / "recipes").glob("*.yaml")} == before

    def test_an_included_file_that_gets_the_same_text_from_both_is_written_once(self, tmp_path):
        self.shared(tmp_path)
        done = subprocess.run([sys.executable, str(SCRIPT), "--project-root", str(tmp_path), "--mapping", str(self.mapping(tmp_path, "same")), "recipes", "--apply"],
                              capture_output=True, text=True, cwd=tmp_path, env=ENV)
        assert done.returncode == 0 and "REFUSED" not in done.stdout, done.stdout + done.stderr

    def test_a_pending_write_is_reported_in_a_dry_run_and_finished_by_apply(self, tmp_path):
        project(tmp_path)
        from utils import from_migration as fm
        recipe_path = tmp_path / "recipes" / "r.yaml"
        out = migrate_recipe(recipe_path, None, old_component_names())
        real, calls = os.replace, {"n": 0}

        def stopping(src, dst):
            calls["n"] += 1
            if calls["n"] == 3:                                           # 1: the copy, 2: the manifest, 3: the recipe; a crash, not a disk error
                raise KeyboardInterrupt
            return real(src, dst)
        os.replace = stopping
        try:
            with pytest.raises(KeyboardInterrupt):
                fm.write_outcome(recipe_path, out.files, out.order)
        finally:
            os.replace = real
        assert fm.pending_file(recipe_path).exists() and "target_dataset" in recipe_path.read_text(encoding="utf-8")
        assert "PENDING" in run_cli(tmp_path, "recipes").stdout
        done = run_cli(tmp_path, "recipes", "--apply")
        assert done.returncode == 0 and "finished the interrupted write" in done.stdout
        assert "from: A" in recipe_path.read_text(encoding="utf-8") and not fm.pending_file(recipe_path).exists()


STARTER_RECIPE = """\
id: r
spec_version: 1
data_engine: python-polars
plot_engine: python-plotnine
data_schemas:
  S1:
    ui_label: S1
    source:
      type: local_tsv
    input_fields:
      a: {original_name: a, type: String}
    tier1:
      steps: []
joins:
  J:
    ui_label: J
    ingredients:
      - dataset_id: S1
    tier1:
      steps: []
    tier2:
      steps:
        - action: polars_unique
          subset: [a]
analysis_groups:
  g:
    ui_label: G
    plots:
      p1:
        ui_label: P1
        target_dataset: J
        tier3:
          steps:
            - action: polars_sort
              by: [a]
        layers:
          - name: geom_bar
      p2:
        ui_label: P2
        target_dataset: J
        tier3:
          steps:
            - action: polars_sort
              by: [a]
        layers:
          - name: geom_bar
      p3:
        ui_label: P3
        target_dataset: J
        tier3:
          steps:
            - action: polars_head
              n: 3
        layers:
          - name: geom_bar
"""


class TestStarterMapping:
    """`--write-mapping`: a recipe that needs names is refused with the command, and the command writes proposals Eve can edit."""

    def setup(self, tmp_path):
        project(tmp_path)
        (tmp_path / "recipes" / "r.yaml").write_text(STARTER_RECIPE, encoding="utf-8")
        return tmp_path / "recipes" / "r.yaml"

    def test_the_refusal_prints_the_command_that_writes_the_starter(self, tmp_path):
        recipe = self.setup(tmp_path)
        done = run_cli(tmp_path, str(recipe))
        assert "REFUSED" in done.stdout and "--write-mapping" in done.stdout and "--only" in done.stdout

    def test_the_starter_names_every_place_with_its_steps_and_shares_identical_steps(self, tmp_path):
        recipe = self.setup(tmp_path)
        done = run_cli(tmp_path, "--only", str(recipe), "--write-mapping", str(tmp_path / "start.yaml"))
        assert done.returncode == 0, done.stderr
        text = (tmp_path / "start.yaml").read_text(encoding="utf-8")
        assert "PROPOSAL" in text and "polars_sort" in text and "polars_head" in text and "why: ''" in text
        places = yaml.safe_load(text)["recipes"]["recipes::r"]["places"]
        assert len(places) == 3                                           # the tier 2, the steps shared by p1 and p2, the steps of p3 alone
        shared = [p for p in places.values() if p.get("same_as")]
        assert len(shared) == 1 and shared[0]["take"]["plot"] == "p1" and shared[0]["same_as"][0]["plot"] == "p2"

    def test_it_never_overwrites_a_file_and_needs_only(self, tmp_path):
        recipe = self.setup(tmp_path)
        (tmp_path / "start.yaml").write_text("mine\n", encoding="utf-8")
        done = run_cli(tmp_path, "--only", str(recipe), "--write-mapping", str(tmp_path / "start.yaml"))
        assert done.returncode == 2 and (tmp_path / "start.yaml").read_text(encoding="utf-8") == "mine\n"
        assert run_cli(tmp_path, str(recipe), "--write-mapping", str(tmp_path / "x.yaml")).returncode == 2

    def test_a_recipe_that_needs_no_name_writes_nothing(self, tmp_path):
        project(tmp_path)
        done = run_cli(tmp_path, "--only", str(tmp_path / "recipes" / "r.yaml"), "--write-mapping", str(tmp_path / "start.yaml"))
        assert "needs no name" in done.stdout and not (tmp_path / "start.yaml").exists()

    def test_an_empty_why_is_refused_and_a_filled_starter_migrates_the_recipe(self, tmp_path):
        recipe = self.setup(tmp_path)
        run_cli(tmp_path, "--only", str(recipe), "--write-mapping", str(tmp_path / "start.yaml"))
        empty = run_cli(tmp_path, "--only", str(recipe), "--mapping", str(tmp_path / "start.yaml"))
        assert "REFUSED" in empty.stdout and "why" in empty.stdout and "shared_" in empty.stdout
        filled = (tmp_path / "start.yaml").read_text(encoding="utf-8").replace("why: ''", "why: 'sorted once for two plots'")
        (tmp_path / "start2.yaml").write_text(filled, encoding="utf-8")
        done = run_cli(tmp_path, "--only", str(recipe), "--mapping", str(tmp_path / "start2.yaml"), "--apply")
        assert done.returncode == 0, done.stdout + done.stderr
        data = yaml.safe_load(recipe.read_text(encoding="utf-8"))
        plots = data["analysis_groups"]["g"]["plots"]
        assert set(plots) == {"p1", "p2", "p3"} and plots["p1"]["from"] == plots["p2"]["from"] != plots["p3"]["from"]
        assert (tmp_path / "recipes" / "r.yaml.before-from").exists()


class TestSecondReviewCli:
    """Points 1 to 3, 4 and 6 of the second review, through the script."""

    def test_a_named_mapping_file_that_does_not_exist_is_refused(self, tmp_path):
        project(tmp_path)
        done = run_cli(tmp_path, "--only", "recipes/r.yaml", "--mapping", "tipo.yaml")
        assert done.returncode == 2 and "tipo.yaml does not exist" in done.stderr and "Traceback" not in done.stderr

    def test_a_mapping_without_the_key_of_the_recipe_is_refused_with_the_keys_it_has(self, tmp_path):
        project(tmp_path)
        (tmp_path / "m.yaml").write_text("recipes:\n  recipes::typo:\n    places: {}\n", encoding="utf-8")
        done = run_cli(tmp_path, "--only", "recipes/r.yaml", "--mapping", "m.yaml")
        assert done.returncode == 2 and "recipes::r" in done.stderr and "recipes::typo" in done.stderr

    def test_broken_yaml_in_the_mapping_names_the_file_and_the_line_without_a_traceback(self, tmp_path):
        project(tmp_path)
        (tmp_path / "m.yaml").write_text("recipes:\n  a: [unclosed\n  b: 1\n", encoding="utf-8")
        done = run_cli(tmp_path, "--only", "recipes/r.yaml", "--mapping", "m.yaml")
        assert done.returncode == 2 and "m.yaml is not valid YAML: line" in done.stderr and "Traceback" not in done.stderr

    def test_a_mistyped_id_in_the_mapping_refuses_the_recipe_naming_it(self, tmp_path):
        project(tmp_path)
        (tmp_path / "m.yaml").write_text("recipes:\n  recipes::r:\n    plots:\n      pp:\n        from: A\n", encoding="utf-8")
        done = run_cli(tmp_path, "--only", "recipes/r.yaml", "--mapping", "m.yaml")
        assert "REFUSED" in done.stdout and "'pp'" in done.stdout

    def test_an_earlier_backup_refuses_in_the_dry_run_and_with_apply_and_nothing_changes(self, tmp_path):
        project(tmp_path)
        recipe = tmp_path / "recipes" / "r.yaml"
        (tmp_path / "recipes" / "r.yaml.before-from").write_text("older\n", encoding="utf-8")
        dry = run_cli(tmp_path, "recipes")
        assert "REFUSED" in dry.stdout and "r.yaml.before-from exists already" in dry.stdout
        done = run_cli(tmp_path, "recipes", "--apply")
        assert done.returncode == 1 and "nothing was written" in done.stdout
        assert recipe.read_text(encoding="utf-8") == OLD_RECIPE
        assert (tmp_path / "recipes" / "r.yaml.before-from").read_text(encoding="utf-8") == "older\n"

    def test_a_read_only_recipe_is_refused_plainly(self, tmp_path):
        project(tmp_path)
        recipe = tmp_path / "recipes" / "r.yaml"
        os.chmod(recipe, 0o444)
        try:
            if os.access(recipe, os.W_OK):
                pytest.skip("this account ignores file rights")
            done = run_cli(tmp_path, "recipes", "--apply")
            assert "read-only" in done.stdout and recipe.read_text(encoding="utf-8") == OLD_RECIPE
            assert not (tmp_path / "recipes" / "r.yaml.before-from").exists()
        finally:
            os.chmod(recipe, 0o644)

    def test_the_rights_of_a_private_recipe_stay_after_apply(self, tmp_path):
        project(tmp_path)
        recipe = tmp_path / "recipes" / "r.yaml"
        os.chmod(recipe, 0o600)
        assert run_cli(tmp_path, "recipes", "--apply").returncode == 0
        assert recipe.stat().st_mode & 0o777 == 0o600
        assert (tmp_path / "recipes" / "r.yaml.before-from").stat().st_mode & 0o777 == 0o600

    def test_the_closing_line_says_what_was_and_was_not_done(self, tmp_path):
        project(tmp_path)
        assert "written: 2 file(s)" not in run_cli(tmp_path, "recipes", "--apply").stdout
        again = run_cli(tmp_path, "recipes", "--apply")
        assert "nothing to write" in again.stdout and "written: 0" not in again.stdout


def snapshot(folder: Path) -> dict:
    """Every file under a folder (links too) with its bytes, its rights and its time of change: "byte for byte as before"."""
    return {str(p.relative_to(folder)): (os.readlink(p) if p.is_symlink() else p.read_bytes(), p.lstat().st_mode, p.lstat().st_mtime_ns)
            for p in sorted(folder.rglob("*")) if p.is_symlink() or p.is_file()}


class TestThirdReviewCli:
    """B1, B3 and L1 of the third review through the script: the dry run says every refusal the real run gives, and after every refusal the folder is byte
    for byte as before."""

    def shared(self, tmp_path):
        """Two recipes that include the same tier 2 file, and a mapping that writes it the same for both."""
        TestRecipesTogether().shared(tmp_path)
        return TestRecipesTogether().mapping(tmp_path, "same")

    def test_a_shared_file_with_the_other_recipe_outside_the_run_is_refused_in_the_dry_run_and_with_apply(self, tmp_path):
        mapping = self.shared(tmp_path)
        before = snapshot(tmp_path / "recipes")
        args = ["--only", "recipes/r1.yaml", "--mapping", str(mapping)]
        dry = run_cli(tmp_path, *args)
        assert "REFUSED" in dry.stdout and "t2.yaml" in dry.stdout and "r2.yaml" in dry.stdout and "in one command" in dry.stdout
        done = run_cli(tmp_path, *args, "--apply")
        assert done.returncode == 1 and "t2.yaml" in done.stdout and "r2.yaml" in done.stdout
        assert snapshot(tmp_path / "recipes") == before

    def test_named_together_in_one_command_both_recipes_are_right_afterwards(self, tmp_path):
        mapping = self.shared(tmp_path)
        done = run_cli(tmp_path, "--only", "recipes/r1.yaml", "--only", "recipes/r2.yaml", "--mapping", str(mapping), "--apply")
        assert done.returncode == 0, done.stdout + done.stderr
        from utils.recipe_loader import load_recipe
        for name in ("r1", "r2"):
            data, problems = load_recipe(tmp_path / "recipes" / f"{name}.yaml")
            assert problems == [] and data["data_schemas"]["A"]["tier2"]["first_rows"]["from"] == "A", name
            assert data["analysis_groups"]["g"]["plots"]["p"]["from"] == "first_rows"

    def test_a_shared_file_in_a_subfolder_with_the_other_recipe_there_is_found(self, tmp_path):
        project(tmp_path)
        (tmp_path / "recipes" / "frag").mkdir()
        (tmp_path / "recipes" / "frag" / "t2.yaml").write_text("steps:\n  - action: polars_head\n    n: 2\n", encoding="utf-8")
        (tmp_path / "recipes" / "sub").mkdir()
        tier = "    tier1:\n      steps: []\n    tier2: !include 'frag/t2.yaml'\n"
        (tmp_path / "recipes" / "r.yaml").write_text(OLD_RECIPE.replace("    tier1:\n      steps: []\n", tier), encoding="utf-8")
        (tmp_path / "recipes" / "sub" / "other.yaml").write_text(OLD_RECIPE.replace("id: r", "id: other").replace("    tier1:\n      steps: []\n",
                                                                 tier.replace("'frag/", "'../frag/")), encoding="utf-8")
        mapping = tmp_path / "m.yaml"
        mapping.write_text(yaml.safe_dump({"recipes": {"recipes::r": {"places": {"first_rows": {"kind": "named_t2", "table": "A", "ui_label": "x", "from": "A",
                                                                                                "take": {"tier2_of": "A"}}}}}}), encoding="utf-8")
        before = snapshot(tmp_path / "recipes")
        done = run_cli(tmp_path, "--only", "recipes/r.yaml", "--mapping", str(mapping), "--apply")
        assert "REFUSED" in done.stdout and "other.yaml" in done.stdout and snapshot(tmp_path / "recipes") == before

    def test_a_shared_file_that_one_recipe_of_the_run_cannot_migrate_refuses_both(self, tmp_path):
        self.shared(tmp_path)
        mapping = tmp_path / "half.yaml"                                  # r2 has no name for its tier 2: it is refused, so t2.yaml would be wrong for it
        mapping.write_text(yaml.safe_dump({"recipes": {"recipes::r1": {"places": {"first_rows": {"kind": "named_t2", "table": "A", "ui_label": "same",
                                                                                                  "from": "A", "take": {"tier2_of": "A"}}}},
                                                       "recipes::r2": {}}}), encoding="utf-8")
        before = snapshot(tmp_path / "recipes")
        done = run_cli(tmp_path, "--only", "recipes/r1.yaml", "--only", "recipes/r2.yaml", "--mapping", str(mapping), "--apply")
        assert done.stdout.count("REFUSED") >= 2 and "t2.yaml" in done.stdout and snapshot(tmp_path / "recipes") == before

    def test_a_private_neighbour_is_never_opened_by_the_search_and_is_named_as_not_checked(self, tmp_path, monkeypatch):
        mapping = self.shared(tmp_path)
        (tmp_path / "recipes" / "r2.yaml").rename(tmp_path / "recipes" / "app_surveillance_n.yaml")
        opened = []
        def spy(real):
            def read(self, *a, **k):
                opened.append(str(self))
                return real(self, *a, **k)
            return read
        for name in ("read_text", "read_bytes"):
            monkeypatch.setattr(Path, name, spy(getattr(Path, name)))
        monkeypatch.chdir(tmp_path)
        code = cli.main(["--project-root", str(tmp_path), "--only", "recipes/r1.yaml", "--mapping", str(mapping)])
        assert code == 0 and any(p.endswith("r1.yaml") for p in opened)
        assert not any("app_surveillance_n" in p for p in opened)

    def test_the_not_checked_line_names_the_private_neighbour(self, tmp_path):
        mapping = self.shared(tmp_path)
        (tmp_path / "recipes" / "r2.yaml").rename(tmp_path / "recipes" / "app_surveillance_n.yaml")
        dry = run_cli(tmp_path, "--only", "recipes/r1.yaml", "--mapping", str(mapping))
        assert "NOT CHECKED" in dry.stdout and "app_surveillance_n.yaml" in dry.stdout and "t2.yaml" in dry.stdout

    def test_a_recipe_that_includes_nothing_rewritten_is_not_refused_for_a_neighbour(self, tmp_path):
        project(tmp_path)
        (tmp_path / "recipes" / "other.yaml").write_text(OLD_RECIPE.replace("id: r", "id: other"), encoding="utf-8")
        done = run_cli(tmp_path, "--only", "recipes/r.yaml", "--apply")
        assert done.returncode == 0 and "REFUSED" not in done.stdout + done.stderr

    def linked(self, tmp_path):
        """A recipe whose included tier 2 file is a link to a file elsewhere."""
        project(tmp_path)
        (tmp_path / "elsewhere").mkdir()
        (tmp_path / "elsewhere" / "t2.yaml").write_text("steps:\n  - action: polars_head\n    n: 2\n", encoding="utf-8")
        os.symlink(tmp_path / "elsewhere" / "t2.yaml", tmp_path / "recipes" / "t2.yaml")
        (tmp_path / "recipes" / "r.yaml").write_text(OLD_RECIPE.replace("    tier1:\n      steps: []\n", "    tier1:\n      steps: []\n    tier2: !include 't2.yaml'\n"),
                                                     encoding="utf-8")
        mapping = tmp_path / "m.yaml"
        mapping.write_text(yaml.safe_dump({"recipes": {"recipes::r": {"places": {"first_rows": {"kind": "named_t2", "table": "A", "ui_label": "x", "from": "A",
                                                                                                "take": {"tier2_of": "A"}}}}}}), encoding="utf-8")
        return mapping

    def test_a_linked_file_is_refused_by_the_dry_run_and_by_the_real_run_alike(self, tmp_path):
        mapping = self.linked(tmp_path)
        before = snapshot(tmp_path)
        dry = run_cli(tmp_path, "--only", "recipes/r.yaml", "--mapping", str(mapping))
        assert "REFUSED" in dry.stdout and "t2.yaml is a link" in dry.stdout and "CHANGES" not in dry.stdout
        done = run_cli(tmp_path, "--only", "recipes/r.yaml", "--mapping", str(mapping), "--apply")
        assert done.returncode == 1 and "t2.yaml is a link" in done.stdout and "nothing was written" in done.stdout
        assert snapshot(tmp_path) == before

    def test_the_dry_run_says_when_apply_would_be_refused_for_the_branch(self, tmp_path):
        project(tmp_path, "dev")
        dry = run_cli(tmp_path, "recipes")
        assert "WITH --apply: REFUSED" in dry.stdout and "'dev'" in dry.stdout

    def interrupted(self, tmp_path):
        """A run of the script stopped after the manifest, before the recipe was written."""
        project(tmp_path)
        from utils import from_migration as fm
        recipe_path = tmp_path / "recipes" / "r.yaml"
        out = migrate_recipe(recipe_path, None, old_component_names())
        real = fm._fsync_folder
        calls = {"n": 0}

        def stopping(folder):
            real(folder)
            calls["n"] += 1
            if calls["n"] == 2:                                           # 1: the copy is in place; 2: the manifest is in place
                raise KeyboardInterrupt
        fm._fsync_folder = stopping
        try:
            with pytest.raises(KeyboardInterrupt):
                fm.write_outcome(recipe_path, out.files, out.order, originals=out.originals)
        finally:
            fm._fsync_folder = real
        assert fm.pending_file(recipe_path).exists() and recipe_path.read_text(encoding="utf-8") == OLD_RECIPE
        return recipe_path

    def test_after_going_back_and_editing_the_same_command_refuses_in_the_dry_run_and_with_apply(self, tmp_path):
        recipe_path = self.interrupted(tmp_path)
        shutil.copyfile(str(recipe_path) + ".before-from", recipe_path)  # "Going back", then her own line
        with open(recipe_path, "a", encoding="utf-8") as handle:
            handle.write("# a line I added\n")
        before = snapshot(tmp_path / "recipes")
        dry = run_cli(tmp_path, "recipes")
        assert "REFUSED" in dry.stdout and "r.yaml was changed after the interrupted run" in dry.stdout and "PENDING" not in dry.stdout
        done = run_cli(tmp_path, "recipes", "--apply")
        assert done.returncode == 1 and "r.yaml was changed" in done.stdout and "finished the interrupted write" not in done.stdout
        assert snapshot(tmp_path / "recipes") == before and "# a line I added" in recipe_path.read_text(encoding="utf-8")

    def test_the_same_command_again_finishes_an_untouched_interrupted_run(self, tmp_path):
        recipe_path = self.interrupted(tmp_path)
        dry = run_cli(tmp_path, "recipes")
        assert "PENDING" in dry.stdout and "every file was checked" in dry.stdout
        done = run_cli(tmp_path, "recipes", "--apply")
        assert done.returncode == 0 and "finished the interrupted write of r.yaml: 1 file(s)" in done.stdout
        assert "from: A" in recipe_path.read_text(encoding="utf-8") and (tmp_path / "recipes" / "r.yaml.before-from").read_text(encoding="utf-8") == OLD_RECIPE
        assert "nothing to write" in run_cli(tmp_path, "recipes", "--apply").stdout

