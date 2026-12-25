"""`load_recipe` with a `RecipeReadCache` (BP-S12): the same recipe and the same problems as without it, and a file is parsed
again exactly when its bytes, or the bytes of a file it includes, changed.

Run: PYTHONPATH=<root and every lib's src> ./.venv/bin/python -m pytest libs/utils/tests/test_recipe_loader_cache.py -q
"""
from __future__ import annotations

from pathlib import Path

import pytest

from utils.example_data import is_example_data_file
from utils.recipe_loader import RecipeReadCache, load_recipe

ROOT = Path(__file__).resolve().parents[3]
SHIPPED = sorted(p for pattern in ("testing/recipes/*.yaml", "assets/gallery_data/*/data_analysis_recipe.yaml",
                                   "config/data_analysis_recipes/**/*.yaml")
                 for p in ROOT.glob(pattern) if not is_example_data_file(p))


def test_there_are_shipped_recipes():
    assert len(SHIPPED) > 30


@pytest.mark.parametrize("path", SHIPPED, ids=lambda p: p.relative_to(ROOT).as_posix())
def test_the_cache_gives_the_same_recipe_and_problems(path):
    plain = load_recipe(path)
    cache = RecipeReadCache()
    cold = load_recipe(path, cache=cache)
    warm = load_recipe(path, cache=cache)
    assert plain[0] == cold[0] == warm[0]
    assert repr(plain[1]) == repr(cold[1]) == repr(warm[1])


def _write(folder: Path, files: dict) -> Path:
    for name, text in files.items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(text)
    return folder / "r.yaml"


def test_a_file_is_parsed_again_when_it_or_a_file_it_includes_changed(tmp_path):
    recipe = _write(tmp_path, {
        "r.yaml": "id: r\na: !include f/a.yaml\nb: !include f/b.yaml\n",
        "f/a.yaml": "x: !include f/inner.yaml\n",
        "f/b.yaml": "y: 2\n",
        "f/inner.yaml": "z: 1\n",
    })
    cache = RecipeReadCache()
    assert load_recipe(recipe, cache=cache)[0] == {"id": "r", "a": {"x": {"z": 1}}, "b": {"y": 2}}
    assert (cache.parsed, cache.reused) == (3, 0)
    load_recipe(recipe, cache=cache)
    assert (cache.parsed, cache.reused) == (3, 2)
    (tmp_path / "f" / "inner.yaml").write_text("z: 9\n")            # a file two levels down
    assert load_recipe(recipe, cache=cache)[0]["a"] == {"x": {"z": 9}}
    assert cache.parsed == 5                                         # inner and a; b reused
    (tmp_path / "f" / "b.yaml").write_text("y: [\n")
    raw, problems = load_recipe(recipe, cache=cache)
    assert raw["b"] == {} and [p.code for p in problems] == ["T01"]
    assert [p.code for p in load_recipe(recipe, cache=cache)[1]] == ["T01"]   # the problem comes back with the reused entry


def test_a_missing_file_that_appears_is_read(tmp_path):
    recipe = _write(tmp_path, {"r.yaml": "id: r\na: !include f/a.yaml\n"})
    cache = RecipeReadCache()
    assert [p.code for p in load_recipe(recipe, cache=cache)[1]] == ["T02"]
    _write(tmp_path, {"f/a.yaml": "x: 1\n"})
    raw, problems = load_recipe(recipe, cache=cache)
    assert raw["a"] == {"x": 1} and problems == []


def test_two_places_that_include_one_file_get_two_separate_values(tmp_path):
    recipe = _write(tmp_path, {"r.yaml": "a: !include f.yaml\nb: !include f.yaml\n", "f.yaml": "x: [1]\n"})
    cache = RecipeReadCache()
    load_recipe(recipe, cache=cache)
    raw, _ = load_recipe(recipe, cache=cache)
    raw["a"]["x"].append(2)
    assert raw["b"] == {"x": [1]} and load_recipe(recipe, cache=cache)[0]["a"] == {"x": [1]}


@pytest.mark.parametrize("which", ["main", "include"])
def test_a_file_that_is_not_utf8_is_named_in_a_plain_problem(tmp_path, which):
    main = tmp_path / "r.yaml"
    part = tmp_path / "part.yaml"
    main.write_text("id: r\nx: !include part.yaml\n", encoding="utf-8")
    part.write_text("a: 1\n", encoding="utf-8")
    bad = main if which == "main" else part
    bad.write_bytes("id: r\nname: café\n".encode("latin-1"))
    raw, problems = load_recipe(main)
    assert any(bad.name in p.message and "not UTF-8" in p.message for p in problems), [p.message for p in problems]
