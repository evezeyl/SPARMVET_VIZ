"""The template is made into one text once per CONTENT of its files, not once per reader (`recipe_copy.import_template`).

With several sessions on the same data every output of HOME asks for the template again; each making of the one text costs more than a second on the demo.
MUTATIONS each test was seen to fail with: no memory at all; a key without the file contents; a memory that keeps the fallback after an error; no check of the files after the making; the fallback
of a content that cannot hold its comments built again at every call.
"""
from __future__ import annotations

import os
import threading
import time
from pathlib import Path

import pytest

import app.modules.recipe_copy as rc
import utils.recipe_flat_text as flat_text
from app.modules.flat_recipe import flat_recipe_of, recipe_text
from utils.recipe_flat_text import Unplaced, one_text
from utils.table_keys import load_data_analysis_recipe

ROOT = Path(__file__).resolve().parents[2]
SHIPPED = sorted(p for p in [*ROOT.glob("testing/recipes/*.yaml"), *ROOT.glob("testing/recipes/retest/retest_*.yaml"),
                             *ROOT.glob("assets/gallery_data/*/data_analysis_recipe.yaml"), *ROOT.glob("config/data_analysis_recipes/**/*.yaml")]
                 if not p.name.endswith(".data.yaml"))

FRAGMENT = """steps:
  # first comment
  - action: polars_sort
    by: [a]
    maintain_order: true
"""
TEMPLATE = """# the template
info:
  ui_label: Small
data_schemas:
  t:
    source: {type: TSV}
    input_fields:
      a: {type: String}
    tier1: !include part.yaml
analysis_groups:
  g:
    ui_label: G
    plots:
      p:
        ui_label: P
        from: t
        mapping: {x: a}
        layers:
          - name: plotnine_geom_bar
"""


@pytest.fixture(autouse=True)
def forgotten():
    rc.forget_made_texts()
    yield
    rc.forget_made_texts()


@pytest.fixture()
def made(monkeypatch):
    """The templates whose one text was built, one entry for each building."""
    built: list = []
    real = rc.one_text

    def counting(path, recipe=None):
        built.append(Path(path).name)
        return real(path, recipe)

    monkeypatch.setattr(rc, "one_text", counting)
    return built


@pytest.fixture()
def template(tmp_path):
    (tmp_path / "part.yaml").write_text(FRAGMENT, encoding="utf-8")
    path = tmp_path / "small.yaml"
    path.write_text(TEMPLATE, encoding="utf-8")
    return path


def test_every_shipped_recipe_and_example_gives_byte_for_byte_the_text_built_directly():
    assert len(SHIPPED) > 30
    compared = 0
    for path in SHIPPED:
        try:
            loaded = load_data_analysis_recipe(path)
        except Exception:      # noqa: BLE001 - not a loadable recipe (a fragment, a planned fault): refused below in the same way
            with pytest.raises(rc.TemplateUnreadable):
                rc.import_template(path)
            continue
        recipe = flat_recipe_of(loaded.raw)
        try:
            expected = one_text(path, recipe)
        except Unplaced:
            expected = recipe_text(recipe)
        first, second = rc.import_template(path), rc.import_template(path)
        assert first.text.encode() == second.text.encode() == expected.encode(), path
        assert second.content_sha256 == rc.FlatCopy(path.stem, expected).content_sha256, path
        compared += 1
    assert compared > 30


def test_a_second_opening_with_unchanged_files_does_not_build_the_text_again(template, made):
    first = rc.import_template(template)
    second = rc.import_template(template)
    assert made == ["small.yaml"]
    assert second.text == first.text and "# first comment" in second.text and second is not first
    assert second.content_sha256 == first.content_sha256


@pytest.mark.parametrize("name, old, new", [
    ("part.yaml", "# first comment", "# other comment"),      # the same size: a comment of an included file
    ("part.yaml", "by: [a]", "by: [ a ]"),
    ("small.yaml", "# the template", "# our template"),
])
def test_a_change_of_any_file_of_the_template_gives_a_new_text_at_once(template, made, name, old, new):
    rc.import_template(template)
    changed = template.parent / name
    stat = changed.stat()
    changed.write_text(changed.read_text(encoding="utf-8").replace(old, new), encoding="utf-8")
    os.utime(changed, ns=(stat.st_atime_ns, stat.st_mtime_ns))      # the time of the file does not say it
    assert new in rc.import_template(template).text
    assert len(made) == 2


def test_the_guide_is_read_as_it_is_now(template, made):
    guide = template.with_name("small_readme.md")
    assert rc.import_template(template).guide is None
    guide.write_text("first", encoding="utf-8")
    assert rc.import_template(template).guide.data == b"first"
    guide.write_text("other", encoding="utf-8")
    assert rc.import_template(template).guide.data == b"other"


def test_what_a_caller_changes_in_what_it_was_given_is_not_remembered(template):
    first = rc.import_template(template)
    first.raw["info"]["ui_label"] = "changed by the caller"
    first.__dict__["content_sha256"] = "changed"
    second = rc.import_template(template)
    assert second.raw["info"]["ui_label"] == "Small" and second.content_sha256 != "changed"


def test_the_recipe_of_a_remembered_text_is_not_read_again_and_is_the_callers_own(template, monkeypatch):
    rc.import_template(template)
    read: list = []
    real = rc.load_no_shortcuts
    monkeypatch.setattr(rc, "load_no_shortcuts", lambda text: (read.append(1), real(text))[1])
    copy_given = rc.import_template(template)
    one, two = copy_given.raw, copy_given.raw
    assert read == [] and one == two == real(copy_given.text)
    one["data_schemas"]["t"]["input_fields"]["a"]["type"] = "Int64"
    assert rc.import_template(template).raw["data_schemas"]["t"]["input_fields"]["a"]["type"] == "String"


def test_a_template_that_cannot_be_read_is_asked_again(template, made):
    good = (template.parent / "part.yaml").read_text(encoding="utf-8")
    (template.parent / "part.yaml").unlink()
    for _ in range(2):
        with pytest.raises(rc.TemplateUnreadable):
            rc.import_template(template)
    (template.parent / "part.yaml").write_text(good, encoding="utf-8")
    assert "# first comment" in rc.import_template(template).text


def test_the_fallback_after_a_file_that_could_not_be_read_is_not_remembered(template, monkeypatch):
    real, calls = rc.one_text, []

    def fails_once(path, recipe=None):
        calls.append(path)
        if len(calls) == 1:
            raise Unplaced("a file cannot be read (made up)", may_pass=True)
        return real(path, recipe)

    monkeypatch.setattr(rc, "one_text", fails_once)
    assert rc.import_template(template).comments_problem.startswith("a file cannot be read")
    again = rc.import_template(template)
    assert again.comments_problem == "" and "# first comment" in again.text


def test_a_template_whose_comments_cannot_be_placed_is_built_once_per_content(template, made):
    part = template.parent / "part.yaml"
    part.write_text(FRAGMENT + "    on: [a]\n", encoding="utf-8")      # the loader reads the key as 'on', the one text would hold the key True
    first, second = rc.import_template(template), rc.import_template(template)
    assert made == ["small.yaml"]
    assert first.comments_problem and second.comments_problem == first.comments_problem and "#" not in second.text
    assert second.text == first.text and second.content_sha256 == first.content_sha256 and second is not first
    part.write_text(FRAGMENT, encoding="utf-8")      # corrected: the comments are there at once
    corrected = rc.import_template(template)
    assert made == ["small.yaml"] * 2 and corrected.comments_problem == "" and "# first comment" in corrected.text


def test_a_file_that_cannot_be_read_while_the_text_is_built_is_asked_again(template, monkeypatch):
    real = flat_text._read

    def refuses(path):
        if path.endswith("part.yaml"):
            raise PermissionError(13, "Permission denied", path)
        return real(path)

    monkeypatch.setattr(flat_text, "_read", refuses)
    assert rc.import_template(template).comments_problem.startswith("a file cannot be read")
    monkeypatch.setattr(flat_text, "_read", real)
    assert rc.import_template(template).comments_problem == ""


def test_a_file_that_changes_while_the_text_is_built_is_not_remembered(template, monkeypatch):
    real, calls = rc.one_text, []
    part = template.parent / "part.yaml"

    def changes_under_the_hand(path, recipe=None):
        calls.append(path)
        text = real(path, recipe)
        if len(calls) == 1:
            part.write_text(FRAGMENT.replace("# first", "# later"), encoding="utf-8")
        return text

    monkeypatch.setattr(rc, "one_text", changes_under_the_hand)
    rc.import_template(template)
    part.write_text(FRAGMENT, encoding="utf-8")      # back to what the loader had read: nothing made in between may be served for it
    rc.import_template(template)
    assert len(calls) == 2


def test_the_memory_is_bounded(tmp_path, made, monkeypatch):
    monkeypatch.setattr(rc, "MADE_MAX", 2)
    paths = []
    for n in range(3):
        folder = tmp_path / str(n)
        folder.mkdir()
        (folder / "part.yaml").write_text(FRAGMENT, encoding="utf-8")
        (folder / "small.yaml").write_text(TEMPLATE, encoding="utf-8")
        paths.append(folder / "small.yaml")
    for path in paths:
        rc.import_template(path)
    assert len(rc._MADE) == 2
    rc.import_template(paths[2])
    assert len(made) == 3
    rc.import_template(paths[0])      # the oldest one left
    assert len(made) == 4


def test_two_windows_that_ask_at_the_same_time_build_it_once(template, made, monkeypatch):
    load_data_analysis_recipe(template)
    real = rc.one_text

    def slow(path, recipe=None):
        time.sleep(0.2)
        return real(path, recipe)

    monkeypatch.setattr(rc, "one_text", slow)
    got: list = []
    threads = [threading.Thread(target=lambda: got.append(rc.import_template(template).text)) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(got) == 4 and len(set(got)) == 1 and made == ["small.yaml"]
