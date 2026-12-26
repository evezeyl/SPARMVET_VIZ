"""The two layers of a guide as the app shows them, and the shipped guides in that form (items 692 to 694).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_guide_layers.py -q

# @deps
# provides: test:guide_layers
# consumes: app/shared/guide_page.py, app/blueprint/guide_tab.py, libs/utils/src/utils/recipe_guide.py, testing/recipes/1_test_data_ST22_dummy_readme.md, testing/recipes/cgmlst_hamming_readme.md
# doc: .claude/design/spaces/HOME.md (the guide of the recipe), .claude/design/spaces/BLUEPRINT.md (the tab Guide)
# @end_deps
"""
import html
import re
from pathlib import Path

import pytest

from app.blueprint import guide_tab
from app.shared import guide_page
from app.tests.test_blueprint_used_lists import model  # noqa: F401 - `model` is a fixture
from utils import recipe_guide as rg
from utils.recipe_loader import load_recipe

RECIPES = Path(__file__).resolve().parents[2] / "testing" / "recipes"
SHIPPED = ("1_test_data_ST22_dummy", "cgmlst_hamming")
NEW = ("Written for recipe version: 1\n\n## The question this recipe answers\n\nHow many?\n\n## Do not do\n\nquick words\n\n"
       "## Details\n\n### What was tried\n\ndetail words 90\n")


def _page(text, mark=None):
    return str(guide_page.guide_page_ui(guide_page.GuideView("x", "x_readme.md", text=text), mark=mark))


def _fold(markup):
    """(the markup before the fold of the details, the opening tag of the fold, the markup from it on)."""
    fold = re.search(r'<details[^>]*class="spv-guide-details"[^>]*>', markup)
    return markup[:fold.start()], fold.group(0), markup[fold.start():]


def test_the_quick_guide_is_open_and_the_details_are_folded():
    before, tag, after = _fold(_page(NEW))
    assert "quick words" in before and "detail words" not in before and "detail words" in after and "open" not in tag
    assert "<summary>" in after and "quick words" not in after


def test_a_sentence_framed_in_the_details_opens_them_and_one_in_the_quick_guide_does_not():
    line = NEW.splitlines().index("detail words 90") + 1
    before, tag, after = _fold(_page(NEW, mark=(line, "90")))
    assert "open" in tag and "spv-guide-here" in after and "<mark>90</mark>" in after and "spv-guide-here" not in before
    before, tag, _ = _fold(_page(NEW, mark=(NEW.splitlines().index("quick words") + 1, "quick")))
    assert "open" not in tag and "<mark>quick</mark>" in before


def test_an_old_guide_is_shown_as_before():
    old = "# A guide\n\nAll of it.\n\n## Details\n\nStill all of it.\n"
    markup = _page(old)
    assert "spv-guide-details" not in markup and guide_page.guide_text_html(old) in markup


@pytest.mark.parametrize("name", SHIPPED)
def test_a_shipped_guide_is_a_quick_guide_with_details(name):
    text = rg.read_guide(rg.find_guide(RECIPES / f"{name}.yaml")).text
    raw = load_recipe(RECIPES / f"{name}.yaml")[0]
    parts = rg.layers(text)
    headings = [title for _, level, title in rg._headings(parts.quick.split("\n")) if level == 2]
    assert headings == [part for part, heading in rg.QUICK_FORM if heading] + [rg.MORE_HEADING]
    assert parts.details and rg.quick_words(text) <= rg.QUICK_WORDS_MAX
    assert parts.quick.index("## Do not do") < parts.quick.index("## Do\n") < parts.quick.index(rg.OTHER_USES_WARNING) < parts.quick.index("## What each figure counts")
    assert rg.form_notices(text) == [] == rg.writer_advices(text)
    assert rg.version_notice(rg.guide_version(text), rg.version_of(raw)) == ""
    [(words, table)] = re.findall(r"## Do not do\n\n([^|]*?)\n\n(\|.*?)\n\n", parts.quick, re.DOTALL)
    assert "Audit mode steps" in words, "the words of the app are explained before their first use, above the table"
    assert 1 <= len(table.split("\n")) - 2 <= 10
    assert "### What was tried" in parts.details


def test_the_tab_guide_of_blueprint_advises_the_writer_and_refuses_nothing(model):
    rg.find_guide(model.session.recipe_file).write_text(NEW.replace("## Do not do", "## Do") + "", encoding="utf-8")
    markup = str(guide_tab.guide_tab_ui(model)[0])
    assert "Do not do" in markup.split("spv-guide-advice", 1)[1].split("</div>")[0] and "quick words" in markup
    rg.find_guide(model.session.recipe_file).write_text(NEW.replace("## Do not do", "## What each figure counts\n\nx\n\n## Do not do\n\nx\n\n## Do"), encoding="utf-8")
    assert "spv-guide-advice" not in str(guide_tab.guide_tab_ui(model)[0])


def test_the_template_page_writes_the_form_the_app_knows():
    page = (RECIPES.parents[1] / "docs" / "user_guide" / "good_practice_recipes.qmd").read_text(encoding="utf-8")
    example = page.split("## Write a guide for the reader", 1)[1].split("```markdown\n", 1)[1].split("```", 1)[0]
    headings = [title for _, level, title in rg._headings(example.split("\n")) if level == 2]
    assert headings == [part for part, heading in rg.QUICK_FORM if heading] + [rg.MORE_HEADING, rg.DETAILS_HEADING]
    order = [example.index(f"## {part}\n" if heading else part) for part, heading in rg.QUICK_FORM]
    assert order == sorted(order)


def test_a_draft_with_no_guide_is_told_the_quick_guide_form(model):
    rg.find_guide(model.session.recipe_file).unlink()
    markup = html.unescape(str(guide_tab.guide_tab_ui(model)[0]))
    at = [markup.index(f'"{part}"') for part, _ in rg.QUICK_FORM]
    assert at == sorted(at) and f'"{rg.DETAILS_HEADING}"' in markup and "The data it expects" not in markup.split("What a user of this recipe")[0]
