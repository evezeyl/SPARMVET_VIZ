"""S0 of the `from:` keyword study: the mapping file (old plot id -> new place id and kind) of the shipped recipes and the equality copies.

`app/tests/golden/from_s0_mapping.yaml` says, for every plot of every tracked recipe (testing/recipes, its retest folder, the equality copies, the fixture)
and of the 34 Gallery bundles, where the plot's steps go and what the plot reads after the migration (study `.claude/design/studies/from_keyword_2026-12/DESIGN.md`
5.1, 5.5 ii, 11.1). The place names are PLACEHOLDERS (the study's, PROVISIONAL): the real names come later (D-1465). This test checks the file against the recipes
as they are today; nothing here changes a recipe.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_from_s0_mapping.py -q
"""
import contextlib
import copy
import io
import subprocess
from pathlib import Path

import pytest
import yaml

from utils.config_loader import ConfigManager
from utils.recipe_tiers import step_list, tier2_steps, tier3_steps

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


def _plots(raw: dict) -> list[tuple[str, str]]:
    found = []
    for group in (raw.get("analysis_groups") or {}).values():
        for plot_id, entry in (group.get("plots") or {}).items():
            found.append((plot_id, entry.get("target_dataset")))
    return found


def _collections(raw: dict) -> set:
    """Every table of the recipe: data tables, look-up tables, the metadata, the joins, and what a plot targets."""
    found = set((raw.get("joins") or {}).keys())
    found |= set((raw.get("data_schemas") or {}).keys())
    found |= set((raw.get("additional_datasets_schemas") or {}).keys())
    if raw.get("metadata_schema"):
        found.add("metadata_schema")
    found |= {t for _, t in _plots(raw)}
    return found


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


def problems(mapping: dict) -> list[str]:
    """Every way in which the mapping disagrees with the recipes as they are today (empty list: it agrees)."""
    out: list[str] = []
    recipes = _tracked_recipes()
    entries = mapping["recipes"]
    if set(entries) != set(recipes):
        out.append(f"recipes differ: only in the mapping {sorted(set(entries) - set(recipes))}, only in the repository {sorted(set(recipes) - set(entries))}")
    for key, path in recipes.items():
        if key not in entries:
            continue
        raw = _raw(path)
        entry = entries[key]
        places, plots = entry["places"], entry["plots"]
        today = dict(_plots(raw))
        if set(plots) != set(today):
            out.append(f"{key}: plots differ: mapping {sorted(plots)} recipe {sorted(today)}")
        names = {c.casefold() for c in _collections(raw)}
        for place_id, place in places.items():
            if place["kind"] not in ("named_t2", "named_t3"):
                out.append(f"{key}: place {place_id} has kind {place['kind']}")
            if place_id.casefold() in names:
                out.append(f"{key}: place {place_id} clashes with a table or join id (one name space, D-1463)")
            if place["table"] not in _collections(raw):
                out.append(f"{key}: place {place_id} is on {place['table']}, which is no table of the recipe")
            if place["kind"] == "named_t3":
                parent = places.get(place["from"])
                if not parent or parent["kind"] != "named_t2" or parent["table"] != place["table"]:
                    out.append(f"{key}: named T3 {place_id} must read a named T2 of its own table (D-1470), it reads {place['from']!r}")
            elif place["from"] != place["table"]:
                out.append(f"{key}: named T2 {place_id} must write from: {place['table']} (the T1 of its table, Eve answer 264), it has {place['from']!r}")
        # every table that has tier-2 steps today has exactly one named T2 for them (study 11.1)
        for table in sorted(_collections(raw)):
            if tier2_steps(raw, table):
                named = [p for p, v in places.items() if v["table"] == table and v["kind"] == "named_t2" and v["origin"] == "tier2 of the table today"]
                if len(named) != 1:
                    out.append(f"{key}: table {table} has tier-2 steps today and {len(named)} named T2 for them")
        multi_here = [p for p in MULTI if p in today]
        for plot_id, target in today.items():
            if plot_id not in plots:
                continue
            row = plots[plot_id]
            if row["table"] != target:
                out.append(f"{key}: {plot_id} reads {target} today, the mapping says {row['table']}")
            if row["kind"] not in KINDS:
                out.append(f"{key}: {plot_id} has kind {row['kind']}")
                continue
            own = bool(tier3_steps(raw, plot_id))
            has_t2 = bool(tier2_steps(raw, target))
            expected_read = "T3 own" if own else ("T2" if has_t2 else "T1")
            if row["reads_today"] != expected_read:
                out.append(f"{key}: {plot_id} reads {expected_read} today, the mapping says {row['reads_today']}")
            moved = row.get("moved_by") == "D-1469"
            if not own:
                expected_kind = "none"
            elif moved:
                expected_kind = "named_t3"          # D-1469: a table with only a T1, the shared step first
            else:
                expected_kind = "named_t3" if has_t2 else "named_t2"          # rule 5.1 (D-1450)
            if row["kind"] != expected_kind:
                out.append(f"{key}: {plot_id} must be {expected_kind} by rule 5.1, the mapping says {row['kind']}")
            if moved != (own and plot_id in multi_here and len(multi_here) == 2):
                out.append(f"{key}: {plot_id}: the move of D-1469 is {'set' if moved else 'missing'} against the recipe")
            if row["kind"] == "none":
                if row["place"] is not None:
                    out.append(f"{key}: {plot_id} has no steps and names a place")
                table_t2 = [p for p, v in places.items() if v["table"] == target and v["origin"] == "tier2 of the table today"]
                want = table_t2[0] if has_t2 and table_t2 else target
                if row["from"] != want:
                    out.append(f"{key}: {plot_id} must read {want}, the mapping says {row['from']}")
            else:
                place = places.get(row["place"])
                if not place or place["kind"] != row["kind"] or row["from"] != row["place"]:
                    out.append(f"{key}: {plot_id}: place {row['place']!r} is missing or of another kind")
                elif place["from"] != row["place_from"]:
                    out.append(f"{key}: {plot_id}: place_from {row['place_from']!r} differs from the place's from {place['from']!r}")
        # the move of D-1469: both plots, the same step 2 today, one shared named T2 first
        if len(multi_here) == 2:
            a, b = (step_list(_plot_entry(raw, p), "tier3") for p in MULTI)
            if a[1] != b[1] or a[1].get("action") != "polars_unique":
                out.append(f"{key}: step 2 of the two multi-resistance plots is not the same polars_unique")
            shared = places.get(SHARED)
            if not shared or shared["kind"] != "named_t2" or shared["table"] != "ResFinder_with_metadata":
                out.append(f"{key}: the shared named T2 {SHARED} is missing (D-1469)")
            for p in MULTI:
                row = plots.get(p, {})
                if row.get("kind") != "named_t3" or row.get("place_from") != SHARED or row.get("moved_by") != "D-1469":
                    out.append(f"{key}: {p} must be a named T3 on {SHARED} (D-1469)")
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
    """The recount of study 11.1: shipped recipes 13 named T2 and 7 named T3; equality copies 9 and 6 (3 per copy: ResFinder's table tier 2, plus the 2 from the plots)."""
    def count(folder_prefix):
        t2 = t3 = 0
        for key, entry in mapping["recipes"].items():
            if key.split("::")[0] == folder_prefix:
                t2 += sum(1 for p in entry["places"].values() if p["kind"] == "named_t2")
                t3 += sum(1 for p in entry["places"].values() if p["kind"] == "named_t3")
        return t2, t3
    shipped = [count("testing/recipes"), count("testing/recipes/retest")]
    assert (sum(c[0] for c in shipped), sum(c[1] for c in shipped)) == (13, 7)
    assert count("app/tests/equality/recipes") == (9, 6)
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


def test_a_missing_table_tier_two_place_in_a_copy_is_seen(mapping):
    def change(m):
        del m["recipes"]["app/tests/equality/recipes::1_test_data_ST22_dummy_dirty"]["places"]["ResFinder_prepared"]
    assert any("ResFinder has tier-2 steps today" in line for line in _mutated(mapping, change))


def test_a_named_t2_without_its_table_as_from_is_seen(mapping):
    def change(m):
        m["recipes"]["testing/recipes::1_test_data_ST22_dummy"]["places"]["ResFinder_prepared"]["from"] = None
    assert any("ResFinder_prepared" in line and "from:" in line for line in _mutated(mapping, change))


def test_a_wrong_kind_is_seen(mapping):
    def change(m):
        m["recipes"]["testing/recipes::cgmlst_hamming"]["plots"]["pct_typed"]["kind"] = "named_t2"
    assert any("pct_typed" in line and "rule 5.1" in line for line in _mutated(mapping, change))


def test_a_missing_plot_is_seen(mapping):
    def change(m):
        del m["recipes"]["testing/recipes::cgmlst_hamming"]["plots"]["pct_typed"]
    assert any("plots differ" in line for line in _mutated(mapping, change))


def test_a_missing_move_of_d_1469_is_seen(mapping):
    def change(m):
        row = m["recipes"]["testing/recipes::1_test_data_ST22_dummy"]["plots"]["multi_resistance_by_source"]
        row["kind"], row["place_from"] = "named_t2", None
        row.pop("moved_by")
    assert any("multi_resistance_by_source" in line for line in _mutated(mapping, change))


def test_a_plot_that_reads_the_wrong_place_is_seen(mapping):
    def change(m):
        m["recipes"]["testing/recipes::1_test_data_ST22_dummy"]["plots"]["miaou"]["from"] = "ResFinder"
    assert any("miaou" in line for line in _mutated(mapping, change))


def test_a_repeated_plot_key_does_not_load(tmp_path):
    bad = tmp_path / "bad.yaml"
    bad.write_text("a:\n  p: 1\n  p: 2\n", encoding="utf-8")
    with pytest.raises(yaml.constructor.ConstructorError):
        yaml.load(bad.read_text(encoding="utf-8"), Loader=_UniqueKeys)
