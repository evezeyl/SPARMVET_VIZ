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
