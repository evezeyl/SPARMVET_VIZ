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

VENV_DIR = ".venv"          # a folder name the migration skips, not a path a test starts a process from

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


# The one place the S0 mapping holds and the migration mapping cannot: `hits_no_hit_labelled` at the table ResFinder of the three staged equality copies. It was added by hand for the
# equality check (app/tests/equality/reference_1_test_data_ST22_dummy.py `hits_no_hit_labelled`, compared on clean, dirty and emptied data: it is the check that an empty gene of dirty data
# becomes "no hit") and has no source in the old form, so no mapping entry can take it from the old text.
_HAND_ADDED = ("named_t3", "ResFinder")
HAND_ADDED_PLACE_OF = {f"app/tests/equality/recipes::1_test_data_ST22_dummy{suffix}": _HAND_ADDED for suffix in ("_dirty", "_dirty_no_null_text", "_emptied")}


class TestMappingFile:
    def test_every_recipe_with_places_in_the_s0_mapping_has_the_same_places_in_the_new_one(self):
        new = yaml.safe_load(MAPPING.read_text(encoding="utf-8"))["recipes"]
        s0 = yaml.safe_load(S0_MAPPING.read_text(encoding="utf-8"))
        merged = {}
        for merge in s0.get("join_merges") or []:
            for table in merge["joins"]:
                merged[table] = merge["into"]
        used = set()
        for key, entry in s0["recipes"].items():
            wanted = sorted((p["kind"], merged.get(p["table"], p["table"])) for p in (entry.get("places") or {}).values() if p["kind"] != "none")
            got = sorted((p["kind"], p["table"]) for p in ((new.get(key) or {}).get("places") or {}).values())
            if key in HAND_ADDED_PLACE_OF:
                kind, table = HAND_ADDED_PLACE_OF[key]
                assert got.count((kind, table)) + 1 == wanted.count((kind, table)), f"{key}: the exception is no longer needed or hides more than one place"
                got.append((kind, table))
                got.sort()
                used.add(key)
            assert got == wanted, key
        assert used == set(HAND_ADDED_PLACE_OF), "an exception of HAND_ADDED_PLACE_OF names a recipe the S0 mapping does not hold"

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


def _remove_removed_display_keys(folder) -> int:
    """A later change of the format (commit a0e40279c) refuses a `ui_label` on an input field and `labels` on a joined table; the old text of these recipes has them. Take exactly
    those entries out of the copy, as the refusal asks, so that everything else the migration wrote is still judged. A field is a mapping that holds `original_name`."""
    removed = 0
    for path in folder.rglob("*.yaml"):
        text = path.read_text(encoding="utf-8")
        root = yaml.compose(text)
        spans, todo = [], [root]
        for key, joins in root.value if isinstance(root, yaml.MappingNode) else []:
            for _, join in joins.value if key.value == "joins" else []:
                for i, (name, value) in enumerate(join.value):
                    if name.value == "labels":      # the whole entry, up to the line of the next key
                        after = join.value[i + 1][0].start_mark if i + 1 < len(join.value) else None
                        end = after.index - after.column if after else value.end_mark.index
                        spans.append((name.start_mark.index - name.start_mark.column, end))
        while todo:
            node = todo.pop()
            if isinstance(node, yaml.SequenceNode):
                todo.extend(node.value)
            if not isinstance(node, yaml.MappingNode):
                continue
            todo.extend(value for _, value in node.value)
            entries = node.value
            if not any(key.value == "original_name" for key, _ in entries):
                continue
            for i, (key, value) in enumerate(entries):
                if key.value != "ui_label":
                    continue
                if not node.flow_style:      # the entry is a line of its own
                    assert not text[:key.start_mark.index].rpartition("\n")[2].strip() and value.end_mark.line == key.start_mark.line, f"{path.name}:{key.start_mark.line + 1}"
                    end = text.find("\n", value.end_mark.index)
                    spans.append((key.start_mark.index - key.start_mark.column, len(text) if end < 0 else end + 1))
                elif i + 1 < len(entries):      # `{ui_label: A, type: ...}`: up to the next key
                    spans.append((key.start_mark.index, entries[i + 1][0].start_mark.index))
                else:                           # `{..., ui_label: A}`: with the comma before it
                    spans.append((entries[i - 1][1].end_mark.index, value.end_mark.index))
        for start, end in sorted(spans, reverse=True):
            text = text[:start] + text[end:]
        if spans:
            path.write_text(text, encoding="utf-8")
            removed += len(spans)
    return removed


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
    _remove_removed_display_keys(folder)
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
        def spy(real):
            def spied(self, *a, **k):
                opened.append(str(self))
                return real(self, *a, **k)
            return spied
        for name in ("read_text", "read_bytes", "open"):
            monkeypatch.setattr(Path, name, spy(getattr(Path, name)))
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



class Crash(BaseException):
    """The machine stops here: nothing after it runs."""


def run_stopped(tmp_path: Path, monkeypatch, n: int, *args: str) -> None:
    """The script run in this process and stopped at its n-th rename (`os.replace`): a copy, the manifest or a file is in place, and the run goes no further."""
    real, calls = os.replace, {"n": 0}

    def stopping(src, dst):
        calls["n"] += 1
        if calls["n"] == n:
            raise Crash(f"stopped at rename {n}")
        return real(src, dst)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(os, "replace", stopping)
    with pytest.raises(Crash):
        cli.main(["--project-root", str(tmp_path), *args])
    monkeypatch.setattr(os, "replace", real)


class TestFinishTheRun:
    """M-1 and M-2: an interrupted run is finished only by the same command with the same mapping, and a run over several recipes is ONE unit."""

    ARGS = ("--only", "recipes/r1.yaml", "--only", "recipes/r2.yaml")

    def shared(self, tmp_path, label2="same"):
        TestRecipesTogether().shared(tmp_path)
        return TestRecipesTogether().mapping(tmp_path, label2)

    def both_right(self, tmp_path):
        from utils.recipe_loader import load_recipe
        for name in ("r1", "r2"):
            data, problems = load_recipe(tmp_path / "recipes" / f"{name}.yaml")
            assert problems == [] and data["data_schemas"]["A"]["tier2"]["first_rows"]["from"] == "A", name
            assert data["analysis_groups"]["g"]["plots"]["p"]["from"] == "first_rows", name

    # the files of the run: t2.yaml, r1.yaml, r2.yaml = 3 copies, 1 manifest, 3 files: 7 renames
    @pytest.mark.parametrize("n", range(1, 8))
    def test_m2_interrupted_at_every_rename_the_same_command_finishes_all_recipes(self, tmp_path, monkeypatch, n):
        mapping = self.shared(tmp_path)
        args = (*self.ARGS, "--mapping", str(mapping), "--apply")
        run_stopped(tmp_path, monkeypatch, n, *args)
        old = ["target_dataset" in (tmp_path / "recipes" / f"{name}.yaml").read_text(encoding="utf-8") for name in ("r1", "r2")]
        written = not all(old) or "from: A" in (tmp_path / "recipes" / "t2.yaml").read_text(encoding="utf-8")   # the new place lives in the included file
        assert written == (n > 5), "the files are written from the sixth rename on: without this the check below can never run"
        if written:
            assert any(old) and list((tmp_path / "recipes").glob("*.pending")), "some files are new and some old, and no manifest can finish them"
        done = run_cli(tmp_path, *args)
        assert done.returncode == 0, done.stdout + done.stderr
        self.both_right(tmp_path)
        assert not list((tmp_path / "recipes").glob("*.pending")) and not list((tmp_path / "recipes").glob("*.tmp"))
        assert "nothing to write" in run_cli(tmp_path, *args).stdout

    def test_m2_a_run_over_two_recipes_has_one_manifest(self, tmp_path, monkeypatch):
        mapping = self.shared(tmp_path)
        run_stopped(tmp_path, monkeypatch, 5, *self.ARGS, "--mapping", str(mapping), "--apply")
        assert len(list((tmp_path / "recipes").glob("*.pending"))) == 1

    def test_m2_the_next_command_naming_only_one_recipe_is_refused_with_the_command_that_finishes_the_run(self, tmp_path, monkeypatch):
        mapping = self.shared(tmp_path)
        run_stopped(tmp_path, monkeypatch, 5, *self.ARGS, "--mapping", str(mapping), "--apply")
        before = snapshot(tmp_path / "recipes")
        for extra in ((), ("--apply",)):
            done = run_cli(tmp_path, "--only", "recipes/r2.yaml", "--mapping", str(mapping), *extra)
            assert "REFUSED" in done.stdout and "this command names r2.yaml" in done.stdout and "Nothing was written" in done.stdout
            assert "--only recipes/r1.yaml --only recipes/r2.yaml" in done.stdout and "--finish-interrupted --apply" in done.stdout
            assert snapshot(tmp_path / "recipes") == before

    def test_m1_a_changed_mapping_is_not_used_silently_after_an_interruption(self, tmp_path, monkeypatch):
        mapping = self.shared(tmp_path)
        args = (*self.ARGS, "--mapping", str(mapping))
        run_stopped(tmp_path, monkeypatch, 6, *args, "--apply")                 # the 6th rename is the first file: t2.yaml is new, the recipes are old
        mapping.write_text(mapping.read_text(encoding="utf-8").replace("same", "a new label"), encoding="utf-8")
        before = snapshot(tmp_path / "recipes")
        for extra in ((), ("--apply",)):
            done = run_cli(tmp_path, *args, *extra)
            assert "REFUSED" in done.stdout and "your mapping has changed since" in done.stdout and "Nothing was written" in done.stdout
            assert "--finish-interrupted --apply" in done.stdout and "cp -p" in done.stdout and "rm " in done.stdout          # both ways out
            assert snapshot(tmp_path / "recipes") == before

    def test_m1_the_two_ways_out_work_as_printed(self, tmp_path, monkeypatch):
        mapping = self.shared(tmp_path)
        args = (*self.ARGS, "--mapping", str(mapping))
        run_stopped(tmp_path, monkeypatch, 6, *args, "--apply")
        old_text = mapping.read_text(encoding="utf-8")
        mapping.write_text(old_text.replace("same", "a new label"), encoding="utf-8")
        refusal = run_cli(tmp_path, *args, "--apply").stdout.splitlines()
        finish = next(line for line in refusal if "--finish-interrupted --apply" in line).strip()
        back = [line.strip() for line in refusal if line.strip().startswith(("cp -p", "rm "))]
        # 1. finish the old run with the old mapping: the new mapping file is not read
        copy_tree = tmp_path.parent / (tmp_path.name + "_copy")
        shutil.copytree(tmp_path, copy_tree, symlinks=True)
        done = subprocess.run(finish.replace("PYTHONPATH=. ./.venv/bin/python assets/scripts/migrate_from_keyword.py", f"{sys.executable} {SCRIPT} --project-root {tmp_path}"),
                              shell=True, capture_output=True, text=True, cwd=tmp_path, env=ENV)
        assert done.returncode == 0 and "finished the interrupted write" in done.stdout, done.stdout + done.stderr
        assert "ui_label: \"same\"" in (tmp_path / "recipes" / "t2.yaml").read_text(encoding="utf-8")           # the OLD label: the new mapping was not read
        # 2. go back and start again with the new mapping
        for line in back:
            subprocess.run(line, shell=True, check=True, cwd=copy_tree)
        assert not list((copy_tree / "recipes").glob("*.pending"))
        again = subprocess.run([sys.executable, str(SCRIPT), "--project-root", str(copy_tree), *args, "--apply"], capture_output=True, text=True, cwd=copy_tree, env=ENV)
        assert again.returncode == 0, again.stdout + again.stderr
        assert "ui_label: \"a new label\"" in (copy_tree / "recipes" / "t2.yaml").read_text(encoding="utf-8")

    def test_m1_the_same_command_with_the_same_mapping_still_finishes(self, tmp_path, monkeypatch):
        mapping = self.shared(tmp_path)
        args = (*self.ARGS, "--mapping", str(mapping))
        run_stopped(tmp_path, monkeypatch, 6, *args, "--apply")
        dry = run_cli(tmp_path, *args)
        assert "PENDING" in dry.stdout and "REFUSED" not in dry.stdout
        done = run_cli(tmp_path, *args, "--apply")
        assert done.returncode == 0 and "finished the interrupted write" in done.stdout, done.stdout + done.stderr
        self.both_right(tmp_path)

    def test_m1_finish_interrupted_does_not_read_the_mapping(self, tmp_path, monkeypatch):
        mapping = self.shared(tmp_path)
        run_stopped(tmp_path, monkeypatch, 5, *self.ARGS, "--mapping", str(mapping), "--apply")
        done = run_cli(tmp_path, *self.ARGS, "--mapping", str(tmp_path / "gone.yaml"), "--finish-interrupted", "--apply")        # a mapping that is not there
        assert done.returncode == 0 and "finished the interrupted write" in done.stdout, done.stdout + done.stderr
        self.both_right(tmp_path)


class TestSearchWholeProject:
    """M-3, L-1 and L-2: the other recipes are searched in the whole project, by bytes; what was not searched is said."""

    def above(self, tmp_path, other_bytes=None, other_dir="other"):
        """A recipe in `recipes/` and another in `other/` (or `other_dir`) that include the same tier 2 file in `common/`."""
        project(tmp_path)
        (tmp_path / "common").mkdir()
        (tmp_path / "common" / "t2.yaml").write_text("steps:\n  - action: polars_head\n    n: 2\n", encoding="utf-8")
        tier = "    tier1:\n      steps: []\n    tier2: !include '{}/common/t2.yaml'\n"
        (tmp_path / "recipes" / "r.yaml").write_text(OLD_RECIPE.replace("    tier1:\n      steps: []\n", tier.format("..")), encoding="utf-8")
        folder = tmp_path / other_dir
        folder.mkdir(parents=True)
        up = "/".join([".."] * len(Path(other_dir).parts))
        text = OLD_RECIPE.replace("id: r", "id: other").replace("    tier1:\n      steps: []\n", tier.format(up))
        (folder / "other.yaml").write_bytes(other_bytes(text) if other_bytes else text.encode("utf-8"))
        mapping = tmp_path / "m.yaml"
        mapping.write_text(yaml.safe_dump({"recipes": {"recipes::r": {"places": {"first_rows": {"kind": "named_t2", "table": "A", "ui_label": "x", "from": "A",
                                                                                              "take": {"tier2_of": "A"}}}}}}), encoding="utf-8")
        return mapping

    @pytest.mark.parametrize("how", ["plain", "bom", "latin1"])
    def test_m3_another_recipe_elsewhere_in_the_project_is_found_and_the_run_refused(self, tmp_path, how):
        encode = {"plain": None, "bom": lambda t: b"\xef\xbb\xbf" + t.encode("utf-8"), "latin1": lambda t: (t + "# caf\u00e9\n").encode("latin-1")}[how]
        mapping = self.above(tmp_path, encode)
        before = snapshot(tmp_path)
        args = ("--only", "recipes/r.yaml", "--mapping", str(mapping))
        for extra in ((), ("--apply",)):
            done = run_cli(tmp_path, *args, *extra)
            assert "REFUSED" in done.stdout and "t2.yaml" in done.stdout and "other.yaml" in done.stdout and "in one command" in done.stdout, done.stdout + done.stderr
            assert snapshot(tmp_path) == before and "Traceback" not in done.stderr

    def test_m3_the_output_says_which_folder_was_searched(self, tmp_path):
        mapping = self.above(tmp_path)
        out = run_cli(tmp_path, "--only", "recipes/r.yaml", "--mapping", str(mapping)).stdout
        line = next(line for line in out.splitlines() if line.startswith("SEARCHED"))
        assert str(tmp_path.resolve()) in line and "A recipe outside it was NOT checked" in line

    @pytest.mark.parametrize("skipped", [".git", ".claude", "tmpAI", "tmp", VENV_DIR, "node_modules"])
    def test_m3_the_folders_that_are_left_out_are_not_searched(self, tmp_path, skipped):
        mapping = self.above(tmp_path, other_dir=skipped + "/deep")
        done = run_cli(tmp_path, "--only", "recipes/r.yaml", "--mapping", str(mapping))
        assert "other.yaml" not in done.stdout and "CHANGES" in done.stdout
        (tmp_path / "visible").mkdir()
        shutil.move(str(tmp_path / skipped / "deep"), str(tmp_path / "visible" / "deep"))
        assert "other.yaml" in run_cli(tmp_path, "--only", "recipes/r.yaml", "--mapping", str(mapping)).stdout           # proves the recipe does include the file

    def test_m3_a_recipe_that_cannot_be_read_is_named_not_checked(self, tmp_path):
        mapping = self.above(tmp_path)
        other = tmp_path / "other" / "other.yaml"
        other.chmod(0)
        try:
            if os.access(other, os.R_OK):
                pytest.skip("this user can read a file with no rights")
            done = run_cli(tmp_path, "--only", "recipes/r.yaml", "--mapping", str(mapping))
        finally:
            other.chmod(0o644)
        assert "NOT CHECKED: the recipe(s) other.yaml cannot be read" in done.stdout

    def test_m3_a_folder_run_takes_a_recipe_with_a_byte_order_mark_like_any_other(self, tmp_path):
        project(tmp_path)
        (tmp_path / "recipes" / "r.yaml").write_bytes(b"\xef\xbb\xbf" + OLD_RECIPE.encode("utf-8"))
        done = run_cli(tmp_path, "recipes")
        assert "1 recipe file(s)" in done.stdout and "0 recipe file(s)" not in done.stdout

    def test_l1_the_not_checked_line_names_recipes_and_never_fragments_of_a_private_folder(self, tmp_path):
        mapping = TestThirdReviewCli().shared(tmp_path)
        (tmp_path / "recipes" / "r2.yaml").rename(tmp_path / "recipes" / "app_surveillance_n.yaml")
        folder = tmp_path / "recipes" / "app_surveillance_n" / "input_fields"
        folder.mkdir(parents=True)
        for name in ("Bracken_input_fields", "Summary_input_fields"):
            (folder / f"{name}.yaml").write_text("fields: []\n", encoding="utf-8")
        done = run_cli(tmp_path, "--only", "recipes/r1.yaml", "--mapping", str(mapping))
        line = next(line for line in done.stdout.splitlines() if line.startswith("NOT CHECKED"))
        assert "app_surveillance_n.yaml" in line and "Bracken" not in done.stdout and "Summary_input_fields" not in done.stdout

    def test_l1_a_private_folder_with_only_fragments_names_no_recipe_and_no_fragment(self, tmp_path):
        mapping = TestThirdReviewCli().shared(tmp_path)
        (tmp_path / "recipes" / "r2.yaml").unlink()
        folder = tmp_path / "recipes" / "app_surveillance_n"
        folder.mkdir()
        (folder / "Bracken_input_fields.yaml").write_text("fields: []\n", encoding="utf-8")
        done = run_cli(tmp_path, "--only", "recipes/r1.yaml", "--mapping", str(mapping))
        assert "Bracken" not in done.stdout and not any(line.startswith("NOT CHECKED: the private recipe") for line in done.stdout.splitlines())

    @staticmethod
    def opened_files(monkeypatch):
        """Every file that is read through Path.read_text or Path.read_bytes (a list that grows)."""
        opened = []

        def spy(real):
            def read(self, *a, **k):
                opened.append(str(self))
                return real(self, *a, **k)
            return read
        for name in ("read_text", "read_bytes"):
            monkeypatch.setattr(Path, name, spy(getattr(Path, name)))
        return opened

    def private_folder_recipe(self, tmp_path):
        """A recipe in a private-named folder whose own name is not private; it includes the file that the run rewrites."""
        return self.above(tmp_path, other_dir="recipes/app_surveillance_dir")

    def test_n1_a_recipe_in_a_private_folder_is_not_opened_and_is_named_as_not_checked_with_the_count(self, tmp_path, monkeypatch):
        mapping = self.private_folder_recipe(tmp_path)
        opened = self.opened_files(monkeypatch)
        monkeypatch.chdir(tmp_path)
        assert cli.main(["--project-root", str(tmp_path), "--only", "recipes/r.yaml", "--mapping", str(mapping)]) == 0
        assert any(p.endswith("r.yaml") for p in opened) and not any("app_surveillance_dir" in p for p in opened)

    def test_n1_the_not_checked_line_says_it_whenever_a_file_was_not_opened(self, tmp_path):
        mapping = self.private_folder_recipe(tmp_path)
        done = run_cli(tmp_path, "--only", "recipes/r.yaml", "--mapping", str(mapping))
        lines = [line for line in done.stdout.splitlines() if line.startswith("NOT CHECKED")]
        assert len(lines) == 1, done.stdout
        assert "1 file(s)" in lines[0] and "recipes/app_surveillance_dir" in lines[0] and "whether a recipe among them includes" in lines[0]
        assert "other.yaml" not in done.stdout                         # the file is counted, never named

    def test_n1_nothing_private_gives_no_not_checked_line(self, tmp_path):
        mapping = self.above(tmp_path)
        done = run_cli(tmp_path, "--only", "recipes/r.yaml", "--mapping", str(mapping))
        assert not any(line.startswith("NOT CHECKED") for line in done.stdout.splitlines()), done.stdout

    def test_n2_user_directory_is_not_opened_and_the_searched_line_says_what_was_left_out(self, tmp_path, monkeypatch):
        mapping = self.above(tmp_path, other_dir="USER_DIRECTORY/mine")
        opened = self.opened_files(monkeypatch)
        monkeypatch.chdir(tmp_path)
        assert cli.main(["--project-root", str(tmp_path), "--only", "recipes/r.yaml", "--mapping", str(mapping)]) == 0
        assert any(p.endswith("r.yaml") for p in opened) and not any("USER_DIRECTORY" in p for p in opened)
        out = run_cli(tmp_path, "--only", "recipes/r.yaml", "--mapping", str(mapping)).stdout
        line = next(line for line in out.splitlines() if line.startswith("SEARCHED"))
        for left_out in (".git", ".claude", "tmpAI", "tmp", VENV_DIR, "node_modules", "USER_DIRECTORY"):
            assert left_out in line, left_out
        assert "left out" in line and "other.yaml" not in out

    @pytest.mark.parametrize("where", ["recipe", "fragment"])
    def test_l2_a_file_that_is_not_utf8_gives_one_plain_line_never_a_traceback(self, tmp_path, where):
        project(tmp_path)
        recipe_path = tmp_path / "recipes" / "r.yaml"
        if where == "recipe":
            recipe_path.write_bytes((OLD_RECIPE + "# caf\u00e9\n").encode("latin-1"))
        else:
            (tmp_path / "recipes" / "t2.yaml").write_bytes("steps:\n  - action: polars_head\n    n: 2  # caf\u00e9\n".encode("latin-1"))
            recipe_path.write_text(OLD_RECIPE.replace("    tier1:\n      steps: []\n", "    tier1:\n      steps: []\n    tier2: !include 't2.yaml'\n"), encoding="utf-8")
        before = snapshot(tmp_path / "recipes")
        for extra in ((), ("--apply",)):
            done = run_cli(tmp_path, "--only", "recipes/r.yaml", *extra)
            assert "Traceback" not in done.stderr + done.stdout and "UnicodeDecodeError" not in done.stderr + done.stdout
            assert "is not saved as UTF-8 text" in done.stdout and ("r.yaml" if where == "recipe" else "t2.yaml") in done.stdout
            assert snapshot(tmp_path / "recipes") == before


def test_the_help_names_the_keys_that_stay_refused_after_the_migration():
    done = subprocess.run([sys.executable, str(SCRIPT), "--help"], capture_output=True, text=True, env=ENV)
    assert done.returncode == 0, done.stderr
    told = " ".join(done.stdout.split())
    for words in ("`ui_label` on a column of `input_fields` (FD01", "`labels` on a joined table (J01"):
        assert words in told, words
    recipe = {"spec_version": 1, "data_schemas": {"a": {"input_fields": {"s": {"type": "String", "ui_label": "S"}}}}, "joins": {"j": {"from": ["a"], "labels": {"s": "S"}}}}
    codes = {(p.code, p.path) for p in check_recipe(recipe).problems}
    assert {("FD01", "data_schemas.a.input_fields.s.ui_label"), ("J01", "joins.j.labels")} <= codes, codes
