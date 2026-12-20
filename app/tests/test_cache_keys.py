"""Tests for the cache chain keys (ADR-089, fork issue evezeyl/SPARMVET_VIZ#9).

Each test builds a tiny data analysis recipe in a temporary folder, changes one thing, and checks which
keys move. The rules under test:
  - a change anywhere upstream changes every key after it (chain);
  - a change that touches only one stage leaves the earlier keys alone;
  - unknown data analysis recipe sections count as Tier 1 (fail-safe);
  - how the data analysis recipe is split into files, and comments, do not change the cache keys;
  - data_analysis_recipe_sha256 (the file set) does change when any file changes.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_cache_keys.py -q
"""
import json
import os
import shutil
from pathlib import Path

import pytest

from utils import table_keys
from utils.table_keys import (
    clear_data_analysis_recipe_cache, load_data_analysis_recipe, data_analysis_recipe_fileset_hash,
    place_key, tier1_key,
)
from utils.recipe_tiers import named_place_index

DATA_PATH = "/nonexistent/tiny.tsv"  # the data analysis recipe is only parsed here, the data is never read
FILTER_A = {"action": "filter_eq", "column": "group", "value": "A"}
FILTER_B = {"action": "filter_eq", "column": "group", "value": "B"}


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def _yaml_value(value) -> str:
    return json.dumps(value)  # JSON is valid YAML


BASE_STEP = {"action": "polars_sort", "by": ["sample_id"], "maintain_order": True}      # a named place with no step holds no key part (the checker refuses it, F08)


def make_data_analysis_recipe(root: Path, *, split=True, comment="", wrangling_tier1=(), steps_tier1=(),
                 steps_tier2=(BASE_STEP,), plot_label="P", extra_section=None) -> Path:
    """Write tiny.yaml (and, when split, its included fragments) under root; return the entry path."""
    root.mkdir(parents=True, exist_ok=True)
    # a tier is its own key; an include holds the content of the tier, `steps` (D-0250)
    t_tier1 = {"steps": list(wrangling_tier1)}
    c_tier1 = {"steps": list(steps_tier1)}
    c_tier2 = {"c2": {"ui_label": "C2", "from": "C", "steps": list(steps_tier2)}}      # a named T2 inside its table (D-1452), read by the plot
    if split:
        (root / "tiny" / "wrangling").mkdir(parents=True, exist_ok=True)
        (root / "tiny" / "wrangling" / "T_tier1.yaml").write_text(_yaml_value(t_tier1))
        (root / "tiny" / "wrangling" / "C_tier1.yaml").write_text(_yaml_value(c_tier1))
        (root / "tiny" / "wrangling" / "C_tier2.yaml").write_text(_yaml_value(c_tier2))
        t_tier1_text = "!include 'tiny/wrangling/T_tier1.yaml'"
        c_tier1_text = "!include 'tiny/wrangling/C_tier1.yaml'"
        c_tier2_text = "!include 'tiny/wrangling/C_tier2.yaml'"
    else:
        t_tier1_text = _yaml_value(t_tier1)
        c_tier1_text = _yaml_value(c_tier1)
        c_tier2_text = _yaml_value(c_tier2)
    extra = f"{extra_section}\n" if extra_section else ""
    entry = root / "tiny.yaml"
    entry.write_text(f"""{comment}id: tiny
info: {{ui_label: Tiny}}
data_schemas:
  T:
    source: {{type: local_tsv, path: {DATA_PATH}}}
    input_fields:
      sample_id: {{original_name: sample_id, type: categorical, ui_label: Sample, is_primary_key: true}}
      group: {{original_name: group, type: categorical, ui_label: Group}}
    tier1: {t_tier1_text}
joins:
  C:
    from: [T]
    tier1: {c_tier1_text}
    tier2: {c_tier2_text}
{extra}analysis_groups:
  g:
    ui_label: G
    plots:
      p:
        ui_label: {plot_label}
        from: c2
        mapping: {{x: group}}
        layers:
          - name: plotnine_geom_bar
            params: {{}}
""")
    return entry


def bump(path: Path) -> None:
    """Make the modification time differ, so a quick rewrite is seen by the size/mtime check."""
    st = os.stat(path)
    os.utime(path, ns=(st.st_atime_ns, st.st_mtime_ns + 10**9))


def keys_of(entry: Path, data_hash="d1", join_id="C"):
    """The loaded recipe, the Tier 1 key of the join and the key of its named T2 `c2`; `data_hash` is the content hash of the one source table T."""
    loaded = load_data_analysis_recipe(entry)
    t1 = tier1_key(loaded.table_parts[join_id], {"T": data_hash})
    t2 = place_key(loaded.raw, "c2", t1)
    return loaded, t1, t2


# --- chain: what moves when one thing changes ---------------------------------------------


def test_nothing_changes_gives_the_same_keys(tmp_path):
    entry = make_data_analysis_recipe(tmp_path)
    first = keys_of(entry)
    clear_data_analysis_recipe_cache()
    assert keys_of(entry)[1:] == first[1:]
    assert keys_of(entry)[0].data_analysis_recipe_sha256 == first[0].data_analysis_recipe_sha256


def test_data_change_moves_tier1_and_tier2(tmp_path):
    entry = make_data_analysis_recipe(tmp_path)
    _, t1a, t2a = keys_of(entry, data_hash="d1")
    _, t1b, t2b = keys_of(entry, data_hash="d2")
    assert t1a != t1b and t2a != t2b


def test_change_in_an_included_tier1_file_moves_tier1_and_tier2(tmp_path):
    entry = make_data_analysis_recipe(tmp_path)
    loaded_a, t1a, t2a = keys_of(entry)
    make_data_analysis_recipe(tmp_path, wrangling_tier1=[FILTER_A])
    bump(tmp_path / "tiny" / "wrangling" / "T_tier1.yaml")
    loaded_b, t1b, t2b = keys_of(entry)
    assert t1a != t1b and t2a != t2b
    assert loaded_a.data_analysis_recipe_sha256 != loaded_b.data_analysis_recipe_sha256


def test_change_in_the_entry_file_tier1_part_moves_tier1(tmp_path):
    entry = make_data_analysis_recipe(tmp_path)
    _, t1a, _ = keys_of(entry)
    text = entry.read_text().replace("type: categorical, ui_label: Group", "type: utf8, ui_label: Group")
    entry.write_text(text)
    bump(entry)
    _, t1b, _ = keys_of(entry)
    assert t1a != t1b


def test_tier2_only_change_keeps_tier1_and_moves_tier2(tmp_path):
    entry = make_data_analysis_recipe(tmp_path)
    loaded_a, t1a, t2a = keys_of(entry)
    make_data_analysis_recipe(tmp_path, steps_tier2=[FILTER_A])
    bump(tmp_path / "tiny" / "wrangling" / "C_tier2.yaml")
    loaded_b, t1b, t2b = keys_of(entry)
    assert t1a == t1b, "a Tier 2 step must not force a Tier 1 rebuild"
    assert t2a != t2b
    assert loaded_a.data_analysis_recipe_sha256 != loaded_b.data_analysis_recipe_sha256


def test_tier1_change_moves_tier2_even_when_tier2_steps_are_the_same(tmp_path):
    entry = make_data_analysis_recipe(tmp_path, steps_tier2=[FILTER_A])
    _, t1a, t2a = keys_of(entry)
    make_data_analysis_recipe(tmp_path, steps_tier1=[FILTER_B], steps_tier2=[FILTER_A])
    bump(tmp_path / "tiny" / "wrangling" / "C_tier1.yaml")
    _, t1b, t2b = keys_of(entry)
    assert t1a != t1b and t2a != t2b


def test_plot_only_change_keeps_tier1_and_tier2(tmp_path):
    entry = make_data_analysis_recipe(tmp_path, plot_label="P")
    _, t1a, t2a = keys_of(entry)
    make_data_analysis_recipe(tmp_path, plot_label="A different plot title")
    bump(entry)
    _, t1b, t2b = keys_of(entry)
    assert (t1a, t2a) == (t1b, t2b), "editing a plot must not rebuild Tier 1 or Tier 2"


def test_unknown_new_section_counts_as_tier1(tmp_path):
    entry = make_data_analysis_recipe(tmp_path)
    _, t1a, _ = keys_of(entry)
    make_data_analysis_recipe(tmp_path, extra_section="some_future_section: {a: 1}")
    bump(entry)
    _, t1b, _ = keys_of(entry)
    assert t1a != t1b, "fail-safe: an unknown section must invalidate Tier 1, never be ignored"


def test_engine_version_moves_the_keys(tmp_path, monkeypatch):
    entry = make_data_analysis_recipe(tmp_path)
    _, t1a, t2a = keys_of(entry)
    monkeypatch.setattr(table_keys, "ENGINE_CACHE_VERSION", "999")
    _, t1b, t2b = keys_of(entry)
    assert t1a != t1b and t2a != t2b


# --- what must NOT move the cache keys ------------------------------------------------------


def test_one_file_and_split_data_analysis_recipe_have_the_same_cache_key_material(tmp_path):
    split = make_data_analysis_recipe(tmp_path / "split", split=True, wrangling_tier1=[FILTER_A], steps_tier2=[FILTER_B])
    single = make_data_analysis_recipe(tmp_path / "single", split=False, wrangling_tier1=[FILTER_A], steps_tier2=[FILTER_B])
    loaded_split, t1_split, t2_split = keys_of(split)
    loaded_single, t1_single, t2_single = keys_of(single)
    assert (t1_split, t2_split) == (t1_single, t2_single)
    assert loaded_split.data_analysis_recipe_sha256 != loaded_single.data_analysis_recipe_sha256, "the file sets differ"


def test_a_comment_changes_the_file_set_hash_but_not_the_cache_keys(tmp_path):
    entry = make_data_analysis_recipe(tmp_path)
    loaded_a, t1a, t2a = keys_of(entry)
    make_data_analysis_recipe(tmp_path, comment="# a note for the next person\n")
    bump(entry)
    loaded_b, t1b, t2b = keys_of(entry)
    assert (t1a, t2a) == (t1b, t2b)
    assert loaded_a.data_analysis_recipe_sha256 != loaded_b.data_analysis_recipe_sha256


# --- the file set hash and the in-memory data analysis recipe -------------------------------------------


def test_loaded_files_lists_the_entry_and_every_include(tmp_path):
    entry = make_data_analysis_recipe(tmp_path)
    loaded = load_data_analysis_recipe(entry)
    names = sorted(Path(f).name for f in loaded.files)
    assert names == ["C_tier1.yaml", "C_tier2.yaml", "T_tier1.yaml", "tiny.yaml"]


def test_file_set_hash_does_not_depend_on_where_the_folder_is(tmp_path):
    a = make_data_analysis_recipe(tmp_path / "one")
    shutil.copytree(tmp_path / "one", tmp_path / "two")
    b = tmp_path / "two" / "tiny.yaml"
    assert load_data_analysis_recipe(a).data_analysis_recipe_sha256 == load_data_analysis_recipe(b).data_analysis_recipe_sha256


def test_file_set_hash_matches_the_documented_steps(tmp_path):
    entry = make_data_analysis_recipe(tmp_path)
    loaded = load_data_analysis_recipe(entry)
    assert loaded.data_analysis_recipe_sha256 == data_analysis_recipe_fileset_hash(loaded.files, tmp_path)


def test_data_analysis_recipe_in_memory_is_reused_when_nothing_changed(tmp_path):
    entry = make_data_analysis_recipe(tmp_path)
    assert load_data_analysis_recipe(entry) is load_data_analysis_recipe(entry)


def test_data_analysis_recipe_in_memory_is_reloaded_when_an_included_file_changed(tmp_path):
    entry = make_data_analysis_recipe(tmp_path)
    before = load_data_analysis_recipe(entry)
    make_data_analysis_recipe(tmp_path, steps_tier2=[FILTER_A])
    bump(tmp_path / "tiny" / "wrangling" / "C_tier2.yaml")
    after = load_data_analysis_recipe(entry)
    assert after is not before
    assert named_place_index(after.raw)["c2"][2]["steps"] == [FILTER_A]
