"""The limit on where a data file of an example-data list may lie (D-1596): the judge, and `read_example_data` with it.

Stated before the run: a file must end in the project folder, in a folder the caller hands in (the deployment's `locations`, the folder of the pipeline data file), after `..`, links
and `~` are followed; a path that ends outside is refused for its table with one plain line that names it; the list cannot widen the allowed folders; Windows rules (other drive,
network share, case, `\\`) are judged by the same function.

Mutation index (each made once, the named tests failed): M1 `judge_data_path` always True -> 11 tests (test_inside_outside_and_dotdot, the link, tilde, locations, pipeline);
M2 the realpath of the file replaced by its lexical form (`os.path.normpath`) -> test_a_link_that_leads_outside_is_refused.
Not testable here: a real Windows `realpath` (junctions, drive letters of this machine); only the comparison of resolved texts runs on Linux (PureWindowsPath).
"""
from __future__ import annotations

import os
from pathlib import Path

import pytest

from utils.data_folders import default_data_folders, folders_from, is_within, judge_data_path, refusal_line
from utils.example_data import read_example_data


def _listing(folder, **tables):
    body = "recipe_id: r\ntables:\n" + "".join(f"  {t}:\n    path: {p}\n" for t, p in tables.items())
    file = folder / "r.data.yaml"
    file.write_text(body, encoding="utf-8")
    return file


@pytest.fixture
def world(tmp_path, monkeypatch):
    project = tmp_path / "project"
    (project / "recipes").mkdir(parents=True)
    (project / "data").mkdir()
    (project / "data" / "a.tsv").write_text("x\n1\n", encoding="utf-8")
    outside = tmp_path / "elsewhere"
    outside.mkdir()
    (outside / "b.tsv").write_text("x\n1\n", encoding="utf-8")
    monkeypatch.chdir(project)
    return project, outside


def test_inside_outside_and_dotdot(world):
    project, outside = world
    listing = _listing(project / "recipes", A="../data/a.tsv", B="../../elsewhere/b.tsv", C=str(project / "data" / "a.tsv"), D=str(outside / "b.tsv"),
                       E="../data/../data/a.tsv", F="../../project2/x.tsv")
    got = read_example_data(listing, "r").entries
    assert {t: e.usable for t, e in got.items()} == {"A": True, "B": False, "C": True, "D": False, "E": True, "F": False}
    assert "lies outside the folders this app may read" in got["B"].problem and "../../elsewhere/b.tsv" in got["B"].problem
    assert got["B"].path is None and got["B"].from_project == ""
    assert "Suggestion:" in got["D"].problem


def test_a_folder_that_only_starts_with_the_same_letters_is_outside(tmp_path):
    (tmp_path / "proj").mkdir()
    (tmp_path / "proj2").mkdir()
    (tmp_path / "proj2" / "a.tsv").write_text("x\n", encoding="utf-8")
    assert not judge_data_path(str(tmp_path / "proj2" / "a.tsv"), [tmp_path / "proj"])
    assert judge_data_path(str(tmp_path / "proj" / "a.tsv"), [tmp_path / "proj"])
    assert judge_data_path(str(tmp_path / "proj"), [tmp_path / "proj"])


def test_a_link_that_leads_outside_is_refused(world):
    project, outside = world
    os.symlink(outside, project / "data" / "up")
    os.symlink(project / "data" / "a.tsv", project / "data" / "same.tsv")
    got = read_example_data(_listing(project / "recipes", A="../data/up/b.tsv", B="../data/same.tsv"), "r").entries
    assert not got["A"].usable and "lies outside" in got["A"].problem      # the link is followed: the file ends outside
    assert got["B"].usable                                                  # a link that stays inside is fine


def test_allowed_folders_are_handed_in_and_each_locations_folder_counts(world, tmp_path):
    project, outside = world
    user_data, raw, gallery = tmp_path / "ud", tmp_path / "raw", tmp_path / "gal"
    for f in (user_data, raw, gallery):
        f.mkdir()
        (f / "f.tsv").write_text("x\n", encoding="utf-8")
    listing = _listing(project / "recipes", U=str(user_data / "f.tsv"), R=str(raw / "f.tsv"), G=str(gallery / "f.tsv"), O=str(outside / "b.tsv"))
    locations = {"user_data": user_data, "data_analysis_recipes": project / "recipes", "gallery": gallery}
    got = read_example_data(listing, "r", allowed=folders_from(project, None, locations)).entries
    assert {t: e.usable for t, e in got.items()} == {"U": True, "R": False, "G": True, "O": False}


def test_the_folder_of_the_pipeline_data_file_counts_by_key_and_by_variable(world, tmp_path):
    project, outside = world
    pipeline_file = outside / "handoff.yaml"      # the operator names this file (the deployment key `pipeline_data` or the variable); its folder is allowed
    allowed = folders_from(project, None, {}, pipeline_file)
    assert outside in allowed
    got = read_example_data(_listing(project / "recipes", A=str(outside / "b.tsv")), "r", allowed=allowed).entries
    assert got["A"].usable
    # the same through the way the app reads both sources of the name
    from app.modules.pipeline_data import resolve_pipeline_data
    by_key = resolve_pipeline_data({"pipeline_data": str(pipeline_file)}, {}).path
    by_variable = resolve_pipeline_data({}, {"SPARMVET_PIPELINE_DATA": str(pipeline_file)}).path
    assert folders_from(project, None, {}, by_key) == folders_from(project, None, {}, by_variable) == allowed


def test_the_list_cannot_widen_the_folders(world):
    """A list that names its own folder, a `locations` key or a pipeline key as data is only a path: it is judged by the folders handed in, not by anything it says."""
    project, outside = world
    listing = project / "recipes" / "r.data.yaml"
    listing.write_text(f"recipe_id: r\nallowed: [{outside}]\nlocations: {{extra: {outside}}}\npipeline_data: {outside}/p.yaml\ntables:\n  A:\n    path: {outside}/b.tsv\n"
                       f"    allowed: [{outside}]\n", encoding="utf-8")
    assert not read_example_data(listing, "r").entries["A"].usable


def test_tilde_works_only_when_its_folder_is_allowed(world, monkeypatch):
    project, outside = world
    monkeypatch.setenv("HOME", str(outside))
    listing = _listing(project / "recipes", A="~/b.tsv")
    assert not read_example_data(listing, "r").entries["A"].usable
    assert read_example_data(listing, "r", allowed=(outside,)).entries["A"].usable
    monkeypatch.setenv("HOME", str(project / "data"))
    assert read_example_data(_listing(project / "recipes", A="~/a.tsv"), "r").entries["A"].usable      # the home folder is inside the project here


def test_a_file_that_is_missing_is_judged_by_where_it_would_be(world):
    project, outside = world
    got = read_example_data(_listing(project / "recipes", A="../data/none.tsv", B="../../elsewhere/none.tsv"), "r").entries
    assert "is not there" in got["A"].problem
    assert "lies outside" in got["B"].problem


def test_without_folders_the_project_folder_is_the_folder_the_app_runs_from(world):
    project, _ = world
    assert default_data_folders() == (project,) or os.path.realpath(default_data_folders()[0]) == os.path.realpath(project)


def test_the_refusal_names_the_path_and_the_way_out():
    without = refusal_line("/x/y.tsv")
    assert "/x/y.tsv" in without and "Suggestion:" in without and "Data Import" not in without and "deployment" not in without
    assert "ask the person who runs this app to allow its folder" in without
    with_import = refusal_line("/x/y.tsv", import_offered=True)
    assert "or load it with Data Import" in with_import and "deployment" not in with_import and "ask the person" not in with_import


def test_the_folder_the_app_is_started_from_is_not_allowed(world, tmp_path, monkeypatch):
    """`folders_from` names the folder of the app itself; the working folder (here the parent of everything) is not added, so a file beside the project is outside."""
    project, outside = world
    monkeypatch.chdir(tmp_path)      # started from a parent folder (it holds both the project and `elsewhere`)
    allowed = folders_from(project, None, {})
    assert allowed == (project,)
    got = read_example_data(_listing(project / "recipes", A="../data/a.tsv", B=str(outside / "b.tsv")), "r", allowed=allowed).entries
    assert got["A"].usable and not got["B"].usable
    # a script without a deployment keeps the working-folder default
    assert default_data_folders() == (tmp_path,)
    assert read_example_data(_listing(project / "recipes", A=str(outside / "b.tsv")), "r").entries["A"].usable


def test_the_judged_path_is_the_opened_path(world):
    """A link is judged where it ends; retargeting it afterwards cannot change what the entry opens (mutation: keep the lexical path in the entry -> this fails)."""
    project, outside = world
    link = project / "data" / "lnk.tsv"
    link.symlink_to(project / "data" / "a.tsv")
    entry = read_example_data(_listing(project / "recipes", A="../data/lnk.tsv"), "r", allowed=(project,)).entries["A"]
    assert entry.usable and entry.text == "../data/lnk.tsv"      # the user still sees the path as written
    (outside / "b.tsv").write_text("x\n2\n", encoding="utf-8")
    link.unlink()
    link.symlink_to(outside / "b.tsv")      # retargeted between the check and the read
    assert Path(entry.path).read_text(encoding="utf-8") == "x\n1\n"      # still the file that was judged, not the new target ("x\n2\n")


# ---- Windows rules, judged on the resolved texts with PureWindowsPath (runs on Linux)

@pytest.mark.parametrize("child,folder,expected", [
    (r"C:\proj\data\a.tsv", r"C:\proj", True),
    (r"c:\PROJ\Data\a.tsv", r"C:\proj", True),                       # letter case does not matter
    (r"D:\proj\data\a.tsv", r"C:\proj", False),                      # another drive
    (r"C:\proj2\a.tsv", r"C:\proj", False),                          # same start, not inside
    (r"\\server\share\a.tsv", r"C:\proj", False),                    # a network path
    (r"\\server\share\d\a.tsv", r"\\server\share", True),            # inside an allowed share
    (r"\\server\other\a.tsv", r"\\server\share", False),
])
def test_windows_other_drive_and_share_and_case(child, folder, expected):
    assert is_within(child, folder, windows=True) is expected


def test_windows_backslash_is_a_folder_separator_only_on_windows():
    assert is_within(r"C:\proj\a\b.tsv", r"C:\proj", windows=True)
    assert not is_within("/proj/a\\b.tsv", "/proj/other", windows=False)
    assert is_within("/proj/a\\b.tsv", "/proj", windows=False)      # on Linux the backslash is one character of a file name
