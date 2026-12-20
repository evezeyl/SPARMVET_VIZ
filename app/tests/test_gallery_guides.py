"""A Gallery example's guide is its `example_meta.md` (D-1662): no example is said to have no guide, and the text can be shown.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_gallery_guides.py -q

# @deps
# provides: test:gallery_guides
# consumes: libs/utils/src/utils/recipe_guide.py (find_guide, read_guide), assets/gallery_data
# consumed_by: CI
# doc: .claude/design/spaces/GALLERY.md
# @end_deps
"""
from __future__ import annotations

from pathlib import Path

import pytest

from utils.recipe_guide import GALLERY_GUIDE, GALLERY_RECIPE, find_guide, read_guide

EXAMPLES = sorted((Path(__file__).resolve().parents[2] / "assets" / "gallery_data").glob(f"*/{GALLERY_RECIPE}"))


def test_the_examples_are_found():
    assert len(EXAMPLES) >= 34


@pytest.mark.parametrize("recipe", EXAMPLES, ids=lambda p: p.parent.name)
def test_every_example_has_its_guidance_text_as_guide(recipe: Path):
    found = find_guide(recipe)
    assert found == recipe.with_name(GALLERY_GUIDE)
    guide = read_guide(found)
    assert guide.problem == "" and guide.text == found.read_text(encoding="utf-8")
