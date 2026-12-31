"""Each rule of the short list of the Claude helper has its place on the good practice page, the one source (items 562, 564, 567, 569)."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAGE = ROOT / "docs" / "user_guide" / "good_practice_recipes.qmd"
AGENT = ROOT / "config" / "ui" / "agents" / "recipe_agent.md"


def section(path: Path, heading: str) -> str:
    text = path.read_text(encoding="utf-8")
    assert f"\n## {heading}\n" in text, f"{path.name} has no section {heading!r}"
    return text.split(f"\n## {heading}\n", 1)[1].split("\n## ", 1)[0]


def rules(text: str) -> list:
    return re.findall(r"^- \*\*(.+?)\*\*", text, re.M)


def test_the_short_list_has_its_place_on_the_page():
    short = rules(section(AGENT, "Good practice"))
    assert short == ["Say what the recipe can be used for.", "Do not fix the list of categories unless you need it.", "Leave room for error bars."]
    assert short == rules(section(PAGE, "Think about the limits of your recipe"))


# -- item 738: the five questions of each step, and what the helper says it did not do ---------------------------------------------------------------------------

QUESTIONS_PAGE = ROOT / "docs" / "user_guide" / "figures_after_a_removal.qmd"
# one phrase of each question, in the order of the page
ASKED = ("What is one line of this table", "when only one value is kept", "work out an answer from several lines", "fill in what is missing",
         "where nothing is left")


def test_the_helper_asks_the_five_questions_of_the_page():
    page = section(QUESTIONS_PAGE, "Questions to ask of each step")
    titles = rules(page.replace("\n1. ", "\n- ").replace("\n2. ", "\n- ").replace("\n3. ", "\n- ").replace("\n4. ", "\n- ").replace("\n5. ", "\n- "))
    assert len(titles) == len(ASKED) == 5, titles
    for phrase, title in zip(ASKED, titles):
        assert phrase in title, f"the page asks {title!r}: the helper's question has to follow it"
    short = section(AGENT, "Good practice")
    missing = [phrase for phrase in ASKED if phrase not in short]
    assert not missing and "ask the person" in short, missing


def test_the_helper_says_it_asked_and_did_not_test_and_recommends_a_test():
    short = section(AGENT, "Good practice")
    assert "what you did and did not do" in short and "you ran no step and tested nothing" in short and "Recommend testing the recipe" in short
