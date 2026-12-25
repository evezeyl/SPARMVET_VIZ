"""S0 of the `from:` keyword study: the mapping file (old plot id -> new place id and kind) of the shipped recipes and the equality copies.

`app/tests/golden/from_s0_mapping.yaml` says, for every plot of every tracked recipe (testing/recipes, its retest folder, the equality copies, the fixture)
and of the 34 Gallery bundles, where the plot's steps go and what the plot reads after the migration (study `.claude/design/studies/from_keyword_2026-12/DESIGN.md`
5.1, 5.5 ii, 11.1). The place names are PLACEHOLDERS (the study's, PROVISIONAL): the real names come later (D-1465). This test checks the file against the recipes
as they are today; nothing here changes a recipe.

This is a check of the SHAPE (the kind of place and the table each plot reads). That a plot reads the RIGHT place of one table is held by the golden pictures and the equality tests, not here.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_from_s0_mapping.py -q
"""
import contextlib
import copy
import io
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from utils.config_loader import ConfigManager

ROOT = Path(__file__).resolve().parents[2]
MAPPING = ROOT / "app" / "tests" / "golden" / "from_s0_mapping.yaml"
FOLDERS = ["testing/recipes", "testing/recipes/retest", "app/tests/equality/recipes", "app/tests/fixtures"]
GALLERY = "assets/gallery_data"
MULTI = ("multi_resistance_by_country", "multi_resistance_by_source")
SHARED = "samples_one_row"
KINDS = {"named_t2", "named_t3", "none"}


class _UniqueKeys(yaml.SafeLoader):
    """A loader that refuses a repeated key: a plot written twice must not pass as written once."""


def _mapping_of(loader, node, deep=False):
    seen = set()
    for key_node, _ in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in seen:
            raise yaml.constructor.ConstructorError(None, None, f"repeated key {key!r}", key_node.start_mark)
        seen.add(key)
    return yaml.SafeLoader.construct_mapping(loader, node, deep)


_UniqueKeys.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _mapping_of)


def _load():
    return yaml.load(MAPPING.read_text(encoding="utf-8"), Loader=_UniqueKeys)


def _tracked(pattern: str) -> list[str]:
    out = subprocess.run(["git", "ls-files", pattern], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return out.split()


def _raw(path: str) -> dict:
    with contextlib.redirect_stdout(io.StringIO()):
        return ConfigManager(str(ROOT / path)).raw_config


def _graph(path: str):
    """The recipe graph of a migrated recipe: the nodes T1:<table>, T2:<id>, T3:<id> and P:<plot> (the `from:` format, D-1424 to D-1426)."""
    from utils.recipe_graph import build_graph
    from utils.recipe_loader import load_recipe
    raw, _ = load_recipe(str(ROOT / path))
    assert raw, f"{path} loads as no recipe"
    return build_graph(raw)


def _merged(mapping: dict, key: str, table: str) -> str:
    """The table after the join merges the study names (cgmlst_hamming: typing_qc and pairs became pairs_with_information, D-1462, D-1464)."""
    for merge in mapping.get("join_merges") or []:
        if merge["recipe"] == key and table in merge["joins"]:
            return merge["into"]
    return table


def _tracked_recipes() -> dict[str, str]:
    """{mapping key: file path} of every tracked recipe: a private, git-excluded recipe is never listed, so never read."""
    found = {}
    for folder in FOLDERS:
        for path in _tracked(f"{folder}/*.yaml"):
            if path.endswith(".data.yaml"):
                continue
            if Path(path).parent.as_posix() != folder:
                continue
            found[f"{folder}::{Path(path).stem}"] = path
    for path in _tracked(f"{GALLERY}/*/data_analysis_recipe.yaml"):
        found[f"{GALLERY}::{Path(path).parent.name}"] = path
    return found


def _gate():
    """The gate script `assets/scripts/golden_vs_s0.py`: it names once the deliberate changes of a recipe made after S0 was recorded (plots removed or added, named T2
    added) and the recipes left out of the comparison. The S0 mapping is a frozen record of the old form: it is not edited for them; what they add is taken from the recipe, what they remove is left out of the comparison."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("golden_vs_s0_gate", ROOT / "assets" / "scripts" / "golden_vs_s0.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_GATE = _gate()          # read once at import: a test may point ROOT elsewhere
CHANGED_AFTER_S0 = _GATE.CHANGED_AFTER_S0
LEFT_OUT = _GATE.LEFT_OUT          # not compared any more (item 529), each with its reason


def problems(mapping: dict) -> list[str]:
    """Every way in which the migrated recipes disagree with the mapping of the study (empty list: they agree).

    The mapping was written before the migration (old plot id -> where its steps go, what the plot reads). The place names in it were placeholders and the real
    names came with the migration, so the names are not compared: what is compared is the structure the mapping decided: which plots exist, what KIND of place each
    plot reads (a table, a named T2, a named T3), on which table, and how many named T2 and named T3 each recipe has per table."""
    out: list[str] = []
    recipes = _tracked_recipes()
    entries = mapping["recipes"]
    if set(entries) != set(recipes):
        out.append(f"recipes differ: only in the mapping {sorted(set(entries) - set(recipes))}, only in the repository {sorted(set(recipes) - set(entries))}")
    for key, path in recipes.items():
        if key not in entries or key.replace("::", " ") in LEFT_OUT:
            continue
        graph = _graph(path)
        entry = entries[key]
        places, plots = entry["places"], entry["plots"]
        changed = CHANGED_AFTER_S0.get(key.replace("::", " "), {})
        left_out = set(changed.get("removed_plots", ())) | set(changed.get("new_plots", ()))
        if set(plots) - left_out != set(graph.plots()) - left_out:
            out.append(f"{key}: plots differ: mapping {sorted(plots)} recipe {sorted(graph.plots())}")
        wanted = sorted((v["kind"], _merged(mapping, key, v["table"])) for v in places.values())
        have = sorted(({"T2": "named_t2", "T3": "named_t3"}[graph.node(n).kind], graph.node(n).table) for n in graph.nodes()
                      if graph.node(n).kind in ("T2", "T3") and n.split(":", 1)[1] not in changed.get("new_t2", ()))
        if wanted != have:
            out.append(f"{key}: named places differ: mapping {wanted}, recipe {have}")
        for plot_id, row in plots.items():
            if plot_id not in graph.plots():
                continue
            if row["kind"] not in KINDS:
                out.append(f"{key}: {plot_id} has kind {row['kind']}")
                continue
            read = graph.plot_from(plot_id)
            kind = read.split(":")[0]
            table = _merged(mapping, key, row["table"])
            if row["kind"] == "named_t3":
                if kind != "T3":
                    out.append(f"{key}: {plot_id} must read a named T3 (rule 5.1), it reads {read}")
                else:
                    parent = graph.parents(read)[0]
                    if row.get("moved_by") == "D-1469" and not parent.startswith("T2:"):
                        out.append(f"{key}: {plot_id} must read a named T3 on a named T2 (D-1469), its T3 reads {parent}")
            elif row["kind"] == "named_t2":
                if kind != "T2":
                    out.append(f"{key}: {plot_id} must read a named T2 (rule 5.1), it reads {read}")
            else:
                want = "T1" if row["from"] == row["table"] else "T2"          # no own steps: the table, or the table's named T2
                if kind != want:
                    out.append(f"{key}: {plot_id} has no steps and must read a {want} place, it reads {read}")
            if graph.node(read).table != table:
                out.append(f"{key}: {plot_id} reads {read}, which is on {graph.node(read).table}, the mapping says {table}")
        # the move of D-1469: both multi-resistance plots read a named T3, written on the one shared named T2 of their table
        multi_here = [p for p in MULTI if p in graph.plots()]
        if len(multi_here) == 2:
            parents = {graph.parents(graph.plot_from(p))[0] for p in multi_here}
            if len(parents) != 1 or not next(iter(parents)).startswith("T2:"):
                out.append(f"{key}: the two multi-resistance plots must read named T3 on ONE shared named T2 (D-1469), they read {sorted(parents)}")
            else:
                shared = graph.node(next(iter(parents)))
                if shared.table != "ResFinder_with_metadata" or shared.steps[0].get("action") != "polars_unique":
                    out.append(f"{key}: the shared named T2 must be the polars_unique step of ResFinder_with_metadata (D-1469)")
    return out


def _plot_entry(raw: dict, plot_id: str) -> dict:
    for group in (raw.get("analysis_groups") or {}).values():
        if plot_id in (group.get("plots") or {}):
            return group["plots"][plot_id]
    raise KeyError(plot_id)


@pytest.fixture(scope="module")
def mapping():
    return _load()


# -- the mapping agrees with the recipes as they are today -------------------------------------

def test_the_mapping_agrees_with_every_recipe(mapping):
    assert problems(mapping) == []


def test_every_plot_is_present_once(mapping):
    """77 plots: 28 of testing/recipes, 5 retest, 9 equality copies, 1 fixture, 34 Gallery; a repeated key would not load."""
    counts = {}
    for key, entry in mapping["recipes"].items():
        counts[key.split("::")[0]] = counts.get(key.split("::")[0], 0) + len(entry["plots"])
    assert counts == {"testing/recipes": 28, "testing/recipes/retest": 5, "app/tests/equality/recipes": 9, "app/tests/fixtures": 1, GALLERY: 34}


def test_the_counts_of_the_places(mapping):
    """The recount of study 11.1: shipped recipes 13 named T2 and 7 named T3; equality copies 9 and 9 (per copy: 3 named T2, ResFinder's and the 2 from the plots, and 3 named T3: the 2 on the shared one and the
    ResFinder one that the table body of the staged copy carries without a plot reading it, D-1424)."""
    def count(folder_prefix):
        t2 = t3 = 0
        for key, entry in mapping["recipes"].items():
            if key.split("::")[0] == folder_prefix:
                t2 += sum(1 for p in entry["places"].values() if p["kind"] == "named_t2")
                t3 += sum(1 for p in entry["places"].values() if p["kind"] == "named_t3")
        return t2, t3
    shipped = [count("testing/recipes"), count("testing/recipes/retest")]
    assert (sum(c[0] for c in shipped), sum(c[1] for c in shipped)) == (13, 7)
    assert count("app/tests/equality/recipes") == (9, 9)
    assert count("app/tests/fixtures") == (0, 0) and count(GALLERY) == (0, 0)


def test_the_move_of_d_1469(mapping):
    for key in ("testing/recipes::1_test_data_ST22_dummy", "app/tests/equality/recipes::1_test_data_ST22_dummy_dirty",
                "app/tests/equality/recipes::1_test_data_ST22_dummy_dirty_no_null_text", "app/tests/equality/recipes::1_test_data_ST22_dummy_emptied"):
        entry = mapping["recipes"][key]
        assert entry["places"][SHARED]["kind"] == "named_t2"
        for plot_id in MULTI:
            row = entry["plots"][plot_id]
            assert (row["kind"], row["place_from"], row["moved_by"]) == ("named_t3", SHARED, "D-1469")
            assert entry["places"][row["place"]]["from"] == SHARED
        assert entry["plots"]["plasmid_by_country"]["kind"] == "named_t2"


def test_the_mapping_names_only_tracked_recipes(mapping):
    """A private, git-excluded recipe is not tracked, so it is not in the mapping (the recipe sets are equal, see problems())."""
    assert set(mapping["recipes"]) == set(_tracked_recipes())
    assert "user_directory" not in MAPPING.read_text(encoding="utf-8").casefold()


# -- the check can fail (a test that cannot fail proves nothing) ----------------------------------

def _mutated(mapping, change):
    other = copy.deepcopy(mapping)
    change(other)
    return problems(other)


def test_a_missing_named_place_in_a_copy_is_seen(mapping):
    def change(m):
        del m["recipes"]["app/tests/equality/recipes::1_test_data_ST22_dummy_dirty"]["places"]["ResFinder_prepared"]
    assert any("named places differ" in line for line in _mutated(mapping, change))


def test_a_wrong_kind_is_seen(mapping):
    def change(m):
        m["recipes"]["testing/recipes::stress_test_master"]["plots"]["stress_species_amr"]["kind"] = "named_t2"
    assert any("stress_species_amr" in line and "named T2" in line for line in _mutated(mapping, change))


def test_a_missing_plot_is_seen(mapping):
    def change(m):
        del m["recipes"]["testing/recipes::figshare_integration"]["plots"]["plot_b_genotype_bar"]
    assert any("plots differ" in line for line in _mutated(mapping, change))


def test_a_plot_on_the_wrong_table_is_seen(mapping):
    def change(m):
        m["recipes"]["testing/recipes::1_test_data_ST22_dummy"]["plots"]["miaou"]["table"] = "ResFinder"
    assert any("miaou" in line for line in _mutated(mapping, change))


def test_a_plot_that_reads_a_table_in_the_mapping_but_a_place_in_the_recipe_is_seen(mapping):
    def change(m):
        row = m["recipes"]["testing/recipes::1_test_data_ST22_dummy"]["plots"]["multi_resistance_by_source"]
        row["kind"], row["from"] = "none", row["table"]
    assert any("multi_resistance_by_source" in line for line in _mutated(mapping, change))


def test_a_recipe_whose_plots_do_not_share_the_named_t2_is_seen(tmp_path, monkeypatch, mapping):
    """The move of D-1469 is checked on the recipe: break the shared named T2 of a copy and the check says so."""
    import shutil
    key = "app/tests/equality/recipes::1_test_data_ST22_dummy_emptied"
    source = ROOT / "app/tests/equality/recipes/1_test_data_ST22_dummy_emptied.yaml"
    text = source.read_text(encoding="utf-8")
    assert "one_row_per_sample" in text
    copy_path = tmp_path / source.name
    shutil.copy(source, copy_path)
    copy_path.write_text(text.replace("action: polars_unique", "action: polars_head"), encoding="utf-8")
    monkeypatch.setattr(sys.modules[__name__], "_tracked_recipes", lambda: {key: str(copy_path)})
    monkeypatch.setattr(sys.modules[__name__], "ROOT", Path("/"))
    only = {"recipes": {key: mapping["recipes"][key]}, "join_merges": []}
    assert any("shared named T2" in line for line in problems(only))


def test_a_repeated_plot_key_does_not_load(tmp_path):
    bad = tmp_path / "bad.yaml"
    bad.write_text("a:\n  p: 1\n  p: 2\n", encoding="utf-8")
    with pytest.raises(yaml.constructor.ConstructorError):
        yaml.load(bad.read_text(encoding="utf-8"), Loader=_UniqueKeys)
