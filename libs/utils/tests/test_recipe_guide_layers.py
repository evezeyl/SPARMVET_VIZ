"""A guide in two layers (items 692 to 694): the quick guide and, under the heading "Details", what whoever wonders reads.

# @deps
# consumes: libs/utils/src/utils/recipe_guide.py (layers, form_notices, writer_advices, quick_words)
# doc: .claude/design/spaces/HOME.md (the guide of the recipe)
# @end_deps
"""
from utils import recipe_guide as rg

HEAD = f"Written for recipe version: 1\n\n{rg.FIRST_SENTENCE}\n\n"
QUESTION = "## The question this recipe answers\n\nHow many?\n\n"
DOS = "## Do\n\nRemove it in both columns.\n\n## Do not do\n\nRemove it in one.\n\n"
WARNING = f"{rg.OTHER_USES_WARNING}\n\n## What each figure counts\n\nOne line.\n\n"
DETAILS = "## Details\n\n### What was tried\n\nTwo removals.\n"
QUICK = HEAD + QUESTION + DOS + WARNING
OLD = HEAD + QUESTION + "## The data it expects\n\nFiles.\n\n## The steps and places, and what happens there\n\nSteps.\n"


def test_the_details_are_split_from_the_quick_guide_at_their_heading():
    parts = rg.layers(QUICK + DETAILS)
    assert parts.quick.rstrip().endswith("One line.") and parts.details.strip().startswith("### What was tried")
    assert (QUICK + DETAILS).splitlines()[parts.offset - 1] == "## Details"
    assert (QUICK + DETAILS).splitlines()[parts.offset] == parts.details.split("\n")[0]


def test_a_guide_without_details_or_without_do_not_do_is_not_split():
    for text in (QUICK, OLD, OLD + "\n## Details\n\nMore.\n", QUICK.replace("## Details", "") + "```\n## Details\n```\n"):
        assert rg.layers(text).details == "" and rg.layers(text).quick == text


def test_a_quick_guide_without_details_is_not_told_off_for_having_none():
    assert rg.form_notices(QUICK) == [] == rg.form_notices(QUICK + DETAILS)


def test_a_quick_guide_that_lacks_the_warning_is_told():
    [notice] = rg.form_notices(QUICK.replace(WARNING, ""))
    assert rg.OTHER_USES_WARNING in notice


def test_an_old_guide_is_told_what_it_was_told_before():
    assert rg.form_notices(OLD) == []
    assert rg.form_notices(HEAD + QUESTION) == ["The author wrote nothing under: The data it expects; The steps and places, and what happens there."]


def test_the_words_of_the_quick_guide_are_counted_without_the_version_line():
    assert rg.quick_words("Written for recipe version: 1\n\none two, 3 | --- |\n") == 3
    assert rg.quick_words("one two\n") == 2
    assert rg.quick_words(QUICK + DETAILS) == rg.quick_words(QUICK)


def test_the_writer_is_advised_of_what_the_quick_guide_lacks_and_of_its_length():
    assert rg.writer_advices(QUICK + DETAILS) == []
    assert [a for a in rg.writer_advices(OLD) if '"Do not do"' in a] and [a for a in rg.writer_advices(OLD) if '"Do"' in a]
    room = rg.QUICK_WORDS_MAX - rg.quick_words(QUICK)
    assert rg.writer_advices(QUICK + "word " * room) == []
    [advice] = rg.writer_advices(QUICK + "word " * (room + 1))
    assert str(rg.QUICK_WORDS_MAX + 1) in advice
    assert rg.writer_advices(QUICK + DETAILS + "word " * 2000) == []
