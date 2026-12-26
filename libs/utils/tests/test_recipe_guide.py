"""The guide of a recipe: the file, the safe reading, the version line, the notices, the outline read from the recipe (RECIPE-GUIDE-BUILD; D-1634, D-1637, D-1655 to D-1663).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_recipe_guide.py -q

What is proved: the guide is found by the name alone beside the recipe, and `example_meta.md` counts for a Gallery example; a guide that is a link out of the folder, a folder, too long, empty,
not UTF-8 or not text is told in a sentence and its content is never given; only the FIRST line names the version; the versions are compared as text in every combination; the fixed
sentence, an empty heading and a missing heading are told, the optional one only when it is empty; nothing is ever refused and no file is written; the outline holds the recipe's own words only.
"""
import os

import lineage_fixtures as F
import pytest

from utils import recipe_guide as rg

GOOD = f"""{rg.VERSION_LINE} 1.8

{rg.FIRST_SENTENCE}

## 1. {rg.HEADINGS[0][0]}
Which samples?

## 2. {rg.HEADINGS[1][0]}
One table.

## {rg.HEADINGS[2][0]}
### A part
Weak hits go.

## {rg.HEADINGS[3][0]}
The counts.
"""


def _recipe(tmp_path, guide=None, name="r.yaml"):
    recipe = tmp_path / name
    recipe.write_text("id: r\n", encoding="utf-8")
    if guide is not None:
        (tmp_path / "r_readme.md").write_bytes(guide if isinstance(guide, bytes) else guide.encode("utf-8"))
    return recipe


# ---------------------------------------------------------------- the file

def test_the_guide_is_found_by_its_name_beside_the_recipe_and_by_nothing_else(tmp_path):
    recipe = _recipe(tmp_path)
    (tmp_path / "R_README.md").write_text("another name", encoding="utf-8")
    (tmp_path / "example_meta.md").write_text("not a Gallery example", encoding="utf-8")
    assert rg.find_guide(recipe) is None and rg.read_guide(rg.find_guide(recipe)) is None
    (tmp_path / "r_readme.md").write_text(GOOD, encoding="utf-8")
    assert rg.find_guide(recipe) == tmp_path / "r_readme.md" == rg.guide_file_of(recipe)
    guide = rg.read_guide(rg.find_guide(recipe))
    assert guide.text == GOOD and guide.problem == "" and guide.data == GOOD.encode("utf-8") and len(guide.sha256) == 64


def test_the_notes_of_a_gallery_example_are_its_guide_and_an_own_guide_comes_first(tmp_path):
    recipe = _recipe(tmp_path, name=rg.GALLERY_RECIPE)
    (tmp_path / rg.GALLERY_GUIDE).write_text("## Bar chart", encoding="utf-8")
    assert rg.find_guide(recipe) == tmp_path / rg.GALLERY_GUIDE
    own = tmp_path / "data_analysis_recipe_readme.md"
    own.write_text("own", encoding="utf-8")
    assert rg.find_guide(recipe) == own


@pytest.mark.parametrize("data, words", [
    (b"", "is empty"), (b" \n\n", "is empty"), (b"\xff\xfe\x00g", "not a text in UTF-8"), (b"a\x00b", "not a text file"), (b"x" * (rg.MAX_BYTES + 1), "longer than 200 kB"),
])
def test_a_guide_that_cannot_be_shown_says_why_in_one_sentence(tmp_path, data, words):
    guide = rg.read_guide(rg.find_guide(_recipe(tmp_path, data)))
    assert guide.text == "" and words in guide.problem and guide.name == "r_readme.md"


def test_a_byte_order_mark_is_not_part_of_the_first_line(tmp_path):
    guide = rg.read_guide(rg.find_guide(_recipe(tmp_path, b"\xef\xbb\xbf" + GOOD.encode("utf-8"))))
    assert rg.guide_version(guide.text) == "1.8"


def test_a_link_out_of_the_folder_is_not_read_and_a_link_inside_it_is(tmp_path):
    (tmp_path / "in").mkdir()
    secret = tmp_path / "secret.txt"
    secret.write_text("SECRET", encoding="utf-8")
    recipe = _recipe(tmp_path / "in")
    link = tmp_path / "in" / "r_readme.md"
    link.symlink_to(secret)
    guide = rg.read_guide(rg.find_guide(recipe))
    assert "outside the folder of the recipe" in guide.problem and guide.text == "" and guide.data == b"" and "SECRET" not in repr(guide)
    link.unlink()
    link.symlink_to(tmp_path / "in" / "gone.md")                  # a link to nothing is told, not passed over as "no guide"
    assert rg.read_guide(rg.find_guide(recipe)).problem
    link.unlink()
    (tmp_path / "in" / "text.md").write_text("inside", encoding="utf-8")
    link.symlink_to("text.md")
    assert rg.read_guide(rg.find_guide(recipe)).text == "inside"


def test_a_folder_of_that_name_is_told(tmp_path):
    recipe = _recipe(tmp_path)
    (tmp_path / "r_readme.md").mkdir()
    assert "is not a file" in rg.read_guide(rg.find_guide(recipe)).problem


@pytest.mark.skipif(not hasattr(os, "geteuid") or os.geteuid() == 0, reason="needs a user whose file permissions count")
def test_a_guide_with_no_right_to_read_is_told(tmp_path):
    recipe = _recipe(tmp_path, GOOD)
    (tmp_path / "r_readme.md").chmod(0)
    assert "cannot be read" in rg.read_guide(rg.find_guide(recipe)).problem


# ---------------------------------------------------------------- the version

@pytest.mark.parametrize("line, version", [
    ("Written for recipe version: 1.8", "1.8"), ("  written FOR recipe version 2025-03 draft  ", "2025-03 draft"), ("**Written for recipe version: `1.8`**", "1.8"),
    ("Written for recipe version:", ""), ("# My guide", ""), ("", ""), ("version 1.8", ""),
])
def test_the_first_line_names_the_version(line, version):
    assert rg.guide_version(f"{line}\nmore text") == version


def test_only_the_first_line_counts():
    assert rg.guide_version("# My guide\nWritten for recipe version: 1.8\n") == ""


@pytest.mark.parametrize("raw, version", [({"info": {"version": "1.8"}}, "1.8"), ({"info": {"version": 1.8}}, "1.8"), ({"info": {"version": " "}}, ""), ({"info": None}, ""), ({}, ""), (None, "")])
def test_the_version_of_a_recipe_is_its_label_as_text(raw, version):
    assert rg.version_of(raw) == version


def test_the_versions_are_compared_as_text_and_every_missing_one_is_told():
    assert rg.version_notice("1.8", "1.8") == ""
    for a, b in (("1.8", "1.9"), ("1.9", "1.8"), ("1.8", "1.80")):
        text = rg.version_notice(a, b)
        assert f"version {a} of the recipe" in text and f"the recipe is version {b}" in text and not any(w in text for w in ("older", "newer"))
    assert "the recipe names no version" in rg.version_notice("1.8", "")
    assert "does not name the version" in rg.version_notice("", "1.8") and "version 1.8" in rg.version_notice("", "1.8")
    assert rg.version_notice("", "").startswith("Neither")


# ---------------------------------------------------------------- the form

def test_a_guide_in_the_agreed_form_has_no_notice():
    assert rg.form_notices(GOOD) == []


def test_the_sentence_every_guide_begins_with_is_told_with_its_words_when_it_is_missing():
    notices = rg.form_notices(GOOD.replace(rg.FIRST_SENTENCE, ""))
    assert len(notices) == 1 and rg.FIRST_SENTENCE in notices[0]
    assert rg.form_notices(GOOD.replace("You choose those steps,", "You choose\nthose steps,")) == [], "a line break inside the sentence is the same sentence"


def test_an_empty_or_missing_heading_is_told_and_the_optional_one_only_when_it_is_empty():
    purpose, data, steps, figures = (h for h, _ in rg.HEADINGS)
    assert rg.form_notices(GOOD.replace("One table.", "")) == [f"The author wrote nothing under: {data}."]
    assert rg.form_notices(GOOD.replace(f"## 1. {purpose}\nWhich samples?\n", "")) == [f"The author wrote nothing under: {purpose}."]
    assert rg.form_notices(GOOD.replace("### A part\nWeak hits go.", "### A part")) != [], "a sub-heading alone is not a text"
    assert rg.form_notices(GOOD.replace(f"## {figures}\nThe counts.\n", "")) == [], "the fourth heading is optional"
    assert rg.form_notices(GOOD.replace("The counts.", "")) == [f"The author wrote nothing under: {figures}."]
    assert steps in rg.form_notices("text only")[1]


def test_a_heading_inside_a_code_block_is_not_a_heading():
    fenced = GOOD.replace("One table.", "").replace("Which samples?", f"```\n## {rg.HEADINGS[1][0]}\nx\n```")
    assert rg.form_notices(fenced) == [f"The author wrote nothing under: {rg.HEADINGS[1][0]}."]


# ---------------------------------------------------------------- the outline read from the recipe

def test_the_outline_holds_every_place_with_the_recipes_own_words_and_the_whole_formula():
    long = "pl.when((pl.col('identity') > 90) & (pl.col('overlap') > 80)).then(pl.lit('kept')).otherwise(pl.lit('not kept'))"
    steps = [{**F.keep("a", "gt", 90), "comment": "Weak  hits\n go."}, F.with_columns(kept=long)]
    raw = F.recipe({"a": F.schema(["sample_id", "a"], steps, keys=["sample_id"], why="Why a."), "b": F.schema(["sample_id", "b"], keys=["sample_id"])},
                   {"ab": F.join(["a", "b"], [F.join_step("b")], tier2=[])}, {"p": F.plot("ab", why="The question.")})
    found = {p.id: p for p in rg.outline_of(raw)}
    assert list(found)[:3] == ["T1:a", "T1:b", "T1:ab"] and "P:p" in found and not any(i.startswith("DS:") for i in found)
    a = found["T1:a"]
    assert a.title == "a (T1)" and a.why == "Why a." and a.reads == ("the data file of a",)
    assert a.steps[0] == ("Keeps rows where a is above 90; rows with no a records are kept", "Weak hits go.")
    assert f"kept = {long}" in a.steps[1][0] and a.steps[1][1] == "", "the threshold is not cut, and no reason is invented"
    assert found["T1:b"].steps == () and found["T1:b"].why == ""
    assert found[f"T2:{F.t2_id('ab')}"].steps == (), "a place with no step is listed too"
    assert found["P:p"].is_plot and found["P:p"].why == "The question." and len(found["P:p"].reads) == 1


def test_an_audit_step_of_the_file_is_under_no_heading_of_the_recipe():
    own = {**F.keep("a", "gt", 90), "ui_label": "Keep the good", "description": "Weak hits go."}
    audit = {**F.keep("a", "lt", 99), "id": "audit_0123abcd_1", "comment": "a reason"}
    raw = F.recipe({"a": F.schema(["sample_id", "a"], [own, audit], keys=["sample_id"])}, {}, {})
    groups = next(p for p in rg.outline_of(raw) if p.id == "T1:a").groups
    assert [(g.heading, g.sentence, g.start, g.end) for g in groups] == [("Keep the good", "Weak hits go.", 0, 1), ("Audit steps", "", 1, 2)]


def test_reading_and_checking_write_nothing(tmp_path):
    recipe = _recipe(tmp_path, "no version, no heading")
    before = {p.name: p.read_bytes() for p in tmp_path.iterdir()}
    guide = rg.read_guide(rg.find_guide(recipe))
    rg.form_notices(guide.text), rg.version_notice(rg.guide_version(guide.text), "1")
    assert {p.name: p.read_bytes() for p in tmp_path.iterdir()} == before


# -- a guide is text from somebody else: no line of it may take long to read (RECIPE-GUIDE-FIXES M1) -----------------------------------------------------------------------------------------
# Each case runs in its own process with a time limit, so that a pattern that takes minutes ends as a failed test, never as a hung run. The limit is generous (a loaded machine must give no false red);
# the time before the fix was 27 s for 2000 blanks on one heading line, and the same line at 1 MB did not end (the limit is now 200 kB; the cases are cut to it).
_HOSTILE = {
    "blanks after a heading": 'text = "# a" + " " * 990_000 + "x\\n"',
    "many blanks on many lines": 'text = ("# a" + " " * 40 + "x\\n") * 20_000',
    "a quarter of a million headings": 'text = "# a\\n" * 250_000',
    "headings with text, one title": 'text = "# a\\nxxxx\\n" * 110_000',
    "headings, all different": 'text = "".join(f"# h{i}\\n" for i in range(110_000))',
    "six levels, nested": 'text = "# a\\n## b\\n### c\\n#### d\\n##### e\\n###### f\\ntext\\n" * 22_000',
    "only hashes": 'text = "#" * 1_000_000',
    "hash, blank, hash": 'text = "# " * 500_000',
    "fence lines": 'text = "```\\n" * 250_000',
    "backticks": 'text = "`" * 1_000_000',
    "the version line with blanks": 'text = "Written for recipe version" + " " * 990_000 + "x"',
    "blanks, then more lines": 'text = (" " * 999 + "x\\n") * 1000',
}


@pytest.mark.parametrize("name", sorted(_HOSTILE))
def test_a_hostile_guide_near_the_limit_is_read_in_a_few_seconds(name):
    import subprocess
    import sys
    code = ("import time\nfrom utils import recipe_guide as rg\n" + _HOSTILE[name] + "\n"
            "text = text[:rg.MAX_BYTES]\nstart = time.perf_counter()\n"
            "guide = rg.guide_from_bytes('x', text.encode())\nrg.guide_version(text)\nnotices = rg.form_notices(text)\n"
            "assert notices, 'a hostile text has something to tell'\nprint(time.perf_counter() - start)\n")
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=10 + 5)      # 5 s of start-up on a loaded machine
    assert done.returncode == 0, done.stderr[-500:]
    assert float(done.stdout.strip()) < 10, f"{name}: {done.stdout.strip()} s"


def test_the_headings_are_read_as_before_the_pattern_was_taken_out():
    """The reading in code is the old pattern's reading: a title with blanks and closing hashes around it, a closing hash with no blank, an empty title, a line that is no heading."""
    text = "# one #\n##  two  ##  \n###three\n####### seven\n#\n# \n#\tfour\n"
    assert [(t, b) for t, b in rg._sections(text)] == [("one", "###three\n####### seven\n#"), ("two", "###three\n####### seven\n#"), ("", ""), ("four", "")]


def test_a_section_ends_at_the_next_heading_of_the_same_or_a_higher_level():
    text = "## a\nin a\n### b\nin b\n#### c\nin c\n### d\nin d\n## e\nin e\n# f\nin f\n"
    assert dict(rg._sections(text)) == {"a": "in a\nin b\nin c\nin d", "b": "in b\nin c", "c": "in c", "d": "in d", "e": "in e", "f": "in f"}


def test_a_version_written_as_a_number_is_told_to_the_recipe_maker_and_1_1_is_not_1_10():
    import yaml
    raw = yaml.safe_load("info:\n  version: 1.10\n")
    assert rg.version_of(raw) == "1.1" and rg.version_is_number(raw)
    differs = rg.version_notice("1.10", rg.version_of(raw), rg.version_is_number(raw))
    assert "version 1.10 of the recipe; the recipe is version 1.1" in differs, "the two labels are not made equal"
    assert differs.endswith(rg.QUOTE_THE_VERSION) and "between quotes" in differs
    assert rg.version_notice("1.1", "1.1", True) == "", "no notice, so no sentence"
    quoted = yaml.safe_load("info:\n  version: '1.10'\n")
    assert not rg.version_is_number(quoted) and rg.version_of(quoted) == "1.10"
    assert rg.version_notice("1.10", "1.10", False) == "" and rg.QUOTE_THE_VERSION not in rg.version_notice("1.2", "1.10", False)
    assert not rg.version_is_number({"info": {"version": True}}) and not rg.version_is_number({}) and not rg.version_is_number({"info": {"version": "2"}})


def test_a_long_version_is_cut_where_it_is_told_and_the_file_is_not_changed():
    long = "9" * 5000
    for notice in (rg.version_notice(long, "1.8"), rg.version_notice("1.8", long), rg.version_notice(long, ""), rg.version_notice("", long)):
        assert len(notice) < 600 and "9" * rg.VERSION_SHOWN + "..." in notice and "9" * (rg.VERSION_SHOWN + 1) not in notice
    assert rg.version_notice("a\nb  c", "1") .count("\n") == 0 and "version a b c " in rg.version_notice("a\nb  c", "1")
    assert rg.version_notice("1.8", "1.8") == "" and rg.version_notice(long, long) == "", "what is compared is the whole text"
    assert rg.version_notice(long, long[:-1]) != "", "a label cut at 80 characters is still told as different"
