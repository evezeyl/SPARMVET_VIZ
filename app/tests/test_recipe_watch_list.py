"""HOME's watch list of the files of a recipe (INCLUDE-WATCH-LIST-1): it holds every file the loader reads for the recipe, and no other.

`Bootloader._watch` is what HOME compares to decide whether a recipe changed (`recheck_changed_data_analysis_recipes`, `data_status`). The loader resolves every
`!include`, also a nested one, against the folder of the recipe (`recipe_format_spec.md` section 2.3, check T11).
"""
import os

import pytest

from app.src.bootloader import Bootloader
from utils.config_loader import ConfigManager
from utils.table_keys import files_signature


@pytest.fixture
def project(tmp_path):
    (tmp_path / "pyproject.toml").write_text("[project]\nname='x'\n", encoding="utf-8")
    (tmp_path / "recipes").mkdir()
    return tmp_path / "recipes"


def write(folder, name, text):
    path = folder / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def listed(recipe):
    return {os.path.realpath(f) for f in Bootloader._recipe_files(str(recipe))}


def real(*paths):
    return {os.path.realpath(p) for p in paths}


def noticed(recipe, fragment):
    """Does HOME see that `fragment` was edited?"""
    files, signature = Bootloader._watch(Bootloader.__new__(Bootloader), str(recipe))
    fragment.write_text(fragment.read_text(encoding="utf-8") + "# edited\nadded: 1\n", encoding="utf-8")
    return files_signature(files) != signature


CASES = {
    "a space, quoted": ("!include 'r/my part.yaml'", "r/my part.yaml"),
    "a space, unquoted": ("!include r/my part.yaml", "r/my part.yaml"),
    "a hash, quoted": ("!include 'r/part#1.yaml'", "r/part#1.yaml"),
    "a hash, unquoted": ("!include r/part#1.yaml", "r/part#1.yaml"),
    "a space in a flow mapping": ("{a: !include 'r/my part.yaml'}", "r/my part.yaml"),
}


@pytest.mark.parametrize("line, name", CASES.values(), ids=CASES.keys())
def test_an_included_path_is_watched_as_the_loader_reads_it(project, line, name):
    fragment = write(project, name, "a: 1\n")
    recipe = write(project, "r.yaml", f"thing: {line}\n")
    assert listed(recipe) == real(recipe, fragment)
    assert noticed(recipe, fragment)


def test_a_nested_include_is_resolved_against_the_folder_of_the_recipe_as_the_loader_does(project):
    nested = write(project, "shared/deeper.yaml", "b: 1\n")
    outer = write(project, "parts/outer.yaml", "inner: !include shared/deeper.yaml\n")
    recipe = write(project, "r.yaml", "thing: !include parts/outer.yaml\n")
    assert listed(recipe) == real(recipe, outer, nested)
    assert noticed(recipe, nested)


def test_an_include_in_a_comment_is_not_a_file_of_the_recipe(project):
    other = write(project, "other.yaml", "a: 1\n")
    recipe = write(project, "r.yaml", "# once: !include other.yaml\nthing: 1   # !include other.yaml\nnote: 'write !include other.yaml here'\n")
    assert listed(recipe) == real(recipe)
    assert not noticed(recipe, other)


def test_a_file_in_the_folder_of_the_same_name_that_nothing_includes_is_not_watched(project):
    used = write(project, "r/used.yaml", "a: 1\n")
    unused = write(project, "r/unused.yaml", "a: 1\n")
    recipe = write(project, "r.yaml", "thing: !include r/used.yaml\n")
    assert listed(recipe) == real(recipe, used)
    assert not noticed(recipe, unused)


def test_the_list_is_the_list_of_the_loader_that_builds_the_recipe(project):
    write(project, "r/source.yaml", "type: local_tsv\n")
    write(project, "r/fields.yaml", "sample: {type: String}\n")
    write(project, "r/my schema.yaml", "source: !include r/source.yaml\ninput_fields: !include 'r/fields.yaml'\n")
    recipe = write(project, "r.yaml", "# !include r/nowhere.yaml\ndata_schemas:\n  t: !include r/my schema.yaml\n")
    loaded = {os.path.realpath(f) for f in ConfigManager(recipe, require_plot=False).loaded_files}
    assert len(loaded) == 4
    assert listed(recipe) == loaded


def test_a_recipe_that_does_not_load_is_still_watched_and_seen_when_it_is_repaired(project):
    bad = write(project, "bad.yaml", "a: [unclosed\n")
    recipe = write(project, "r.yaml", "one: !include bad.yaml\ntwo: !include missing.yaml\n")
    assert listed(recipe) == real(recipe, bad, project / "missing.yaml")
    assert noticed(recipe, bad)
    broken_entry = write(project, "broken.yaml", "thing: [unclosed\n")
    assert listed(broken_entry) == real(broken_entry)


def test_a_fragment_that_is_not_text_does_not_stop_the_scan(project):
    (project / "binary.yaml").write_bytes(b"\xff\xfe\x00")
    recipe = write(project, "r.yaml", "thing: !include binary.yaml\n")
    assert listed(recipe) == real(recipe, project / "binary.yaml")


def test_a_fragment_that_includes_itself_does_not_stop_the_scan(project):
    itself = write(project, "loop.yaml", "again: !include loop.yaml\n")
    recipe = write(project, "r.yaml", "thing: !include loop.yaml\n")
    assert listed(recipe) == real(recipe, itself)


def test_a_file_that_the_edited_data_list_names_in_another_folder_is_watched(project):
    """The listing `<id>.data.yaml` edited in place (the folder of the recipe does not change): the files HOME watches follow it, so a later change of the newly listed file is seen."""
    recipe = write(project, "r.yaml", "data_schemas:\n  t:\n    source: {type: local_tsv}\n    input_fields: {sample_id: {type: String}}\n"
                   "analysis_groups:\n  g:\n    ui_label: G\n    plots:\n      p: {ui_label: P, target_dataset: t, mapping: {x: sample_id}, layers: [{name: geom_bar}]}\n")
    write(project, "f1.tsv", "sample_id\nS1\n")
    listing = write(project, "r.data.yaml", "recipe_id: r\ntables:\n  t:\n    path: f1.tsv\n")
    home = Bootloader.__new__(Bootloader)
    home._recipe_scan_cache, home.allowed_data_folders = {}, None

    def watched():
        return {os.path.realpath(f) for f in home._recipe_scan("r", str(recipe))[2]}

    assert watched() == real(project / "f1.tsv", listing)
    write(project, "r.data.yaml", "recipe_id: r\ntables:\n  t:\n    path: data/f2.tsv\n")
    assert watched() == real(project / "data" / "f2.tsv", listing)
