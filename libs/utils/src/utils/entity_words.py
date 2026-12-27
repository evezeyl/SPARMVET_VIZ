"""The word for what is counted: the recipe's own (item 643, D-0512, item 653). A recipe names it in its section `entity` (`noun`, `plural`); without one the app says "entity" and
"entities". THE one place that reads the section for words and the one place that spells the default: no other text of the app has a fixed word for the counted thing.

The word comes from a recipe, so it is made one line of plain characters here; whoever shows it escapes it as any other text (the page, the report). Pure logic, no Shiny, no Polars.

# @deps
# provides: class:EntityWords, function:entity_words, constant:SHOWN_MAX
# consumed_by: app/handlers/audit_stack.py, app/handlers/home_theater.py, app/handlers/export_handlers.py, app/modules/incomplete_removal.py, app/modules/place_samples.py, app/modules/audit_steps_table.py, libs/utils/src/utils/recipe_check.py
# doc: .claude/design/recipe_format_spec.md section 7.2
# @end_deps
"""
from dataclasses import dataclass
from typing import Any

SHOWN_MAX = 30      # PROVISIONAL: the most characters of a word shown in the right panel; a longer one is cut there and given whole on hover


def _cut(word: str) -> str:
    return word if len(word) <= SHOWN_MAX else word[:SHOWN_MAX - 1] + "\u2026"


@dataclass(frozen=True)
class EntityWords:
    """The singular and the plural of what is counted."""
    noun: str = "entity"
    plural: str = "entities"

    def word(self, number: int) -> str:
        return self.noun if number == 1 else self.plural

    def counted(self, number: int) -> str:
        """"1 farm", "3 farms"."""
        return f"{number} {self.word(number)}"

    def title(self) -> str:
        """The plural at the start of a title. A first word that has a capital of its own ("mRNA", "pH") stays as the recipe writes it."""
        first = self.plural.split(" ", 1)[0]
        return self.plural[:1].upper() + self.plural[1:] if first == first.lower() else self.plural

    def short(self) -> "EntityWords":
        """The words as the panel shows them: a very long one is cut."""
        return EntityWords(_cut(self.noun), _cut(self.plural))

    def full_on_hover(self) -> "str | None":
        """"noun / plural" in full when `short` cuts one of them, else None: what a text with the cut words gives on hover."""
        return f"{self.noun} / {self.plural}" if self.short() != self else None


def _plain(value: Any) -> str:
    """`value` as one line of printable characters, "" when it is no text."""
    if not isinstance(value, str):
        return ""
    return " ".join("".join(c if c.isprintable() else " " for c in value).split())


def entity_words(recipe: Any) -> EntityWords:
    """The words of the recipe `recipe` (as it runs: the session's copy). "entity" and "entities" when it gives none, or does not give both."""
    section = recipe.get("entity") if isinstance(recipe, dict) else None
    if not isinstance(section, dict):
        return EntityWords()
    noun, plural = _plain(section.get("noun")), _plain(section.get("plural"))
    return EntityWords(noun, plural) if noun and plural else EntityWords()
