"""The texts that belong to a figure, outside its picture: one list for HOME, the report and the notes file beside an exported picture (D-1948, D-1961 to D-1964).

The list is the recipe's `figure_caption` and `figure_remarks`, then the sentences the app writes about the figure itself. A part of the app that has a sentence to say at a figure (rows that are
not drawn, grey categories, an empty figure, what a removal took away) only hands it in as `app_remarks`; nothing else is needed for it to appear in all three places. A sentence handed in
says numbers only, never the names of what was removed (FOR_EVE item 650).

The texts of a recipe come from other people: they are data here, never markup. Each reader writes them as text (the report escapes them, HOME puts them in text nodes, the notes file is plain).

No file, no engine call; Shiny only for the tags of the block under a figure. Consumed by: app/handlers/export_handlers.py (the report and `<plot>_notes.txt`), app/handlers/home_theater.py (under the figure). If deleted: the
figures lose their caption and remarks in the app and in the export.

# @deps
# provides: class:FigureNotes, function:figure_notes, function:notes_file_text, function:notes_block, function:plot_entry_of
# consumes: app/modules/audit_steps_table.py (readme_line: the one wording of an audit step), libs/utils/src/utils/entity_words.py (EntityWords)
# consumed_by: app/handlers/export_handlers.py, app/handlers/home_theater.py, app/tests/test_figure_notes.py, app/tests/test_figure_notes_browser.py
# doc: .claude/design/export_specification.md, .claude/design/recipe_format_spec.md section 7.7
# @end_deps
"""
from __future__ import annotations

import unicodedata
from dataclasses import dataclass

from shiny import ui
from typing import Any, Iterable, Mapping, Optional, Sequence

from app.modules.audit_steps_table import readme_line
from utils.entity_words import EntityWords

SHARE_WARNING = "This file holds the reasons of audit steps. Check it before you share it."   # PROVISIONAL words (D-1964)


@dataclass(frozen=True)
class FigureNotes:
    """What stands beside one figure: the caption for a publication ("" without one), then the remarks, the recipe's first and the app's after them."""
    caption: str = ""
    remarks: tuple = ()

    def __bool__(self) -> bool:
        return bool(self.caption or self.remarks)


def _clean(text: Any) -> str:
    """A text as written, without control characters (a line break stays) and without the blanks at its ends."""
    if not isinstance(text, str):
        return ""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return "".join(c if c == "\n" or unicodedata.category(c) != "Cc" else " " for c in text).strip()


def figure_notes(plot_entry: Any, app_remarks: Iterable[str] = ()) -> FigureNotes:
    """The one list of a figure: `figure_caption`, `figure_remarks` of the plot entry, then `app_remarks` in their order."""
    entry = plot_entry if isinstance(plot_entry, Mapping) else {}
    written = entry.get("figure_remarks")
    own = list(written) if isinstance(written, list) else []
    remarks = tuple(t for t in (_clean(r) for r in [*own, *app_remarks]) if t)
    return FigureNotes(caption=_clean(entry.get("figure_caption")), remarks=remarks)


def _items(lines: Sequence[str], none: str) -> list:
    """`- text` for each item, the further lines of an item indented under it; `none` when there is no item."""
    if not lines:
        return [none]
    return ["- " + line.replace("\n", "\n  ") for line in lines]


def notes_file_text(*, plot_id: str, label: str, recipe_id: str, version: Any, picture: Optional[str], refused: Optional[str], notes: FigureNotes,
                    steps: Sequence[Mapping[str, Any]], entity: EntityWords, warnings: Sequence[str] = (), warnings_unreadable: bool = False,
                    seeds: Sequence[Any] = ()) -> str:
    """The text of `<plot>_notes.txt`. `steps`: the step facts of the export (`audit_steps_table.step_facts`); only those whose `plots` hold `plot_id` are listed. `picture`: the file name of
    the picture, or None with `refused`, the reason why it was not drawn (the remarks stand with that reason, D-2027). Plain UTF-8, `\\n`, no markup (PROVISIONAL words)."""
    own = [fact for fact in steps if plot_id in fact.get("plots", ())]
    lines: list = [SHARE_WARNING, ""] if own else []
    lines.append(f"Figure: {_clean(label)}")
    lines.append(f"Recipe: {recipe_id}" + (f", version {_clean(str(version))}" if version not in (None, "") else ""))
    lines.append(f"Picture: {picture}" if refused is None else f"Not drawn: {_clean(' '.join(str(refused).split()))}")
    if notes.caption:
        lines += ["", "Caption", notes.caption]
    lines += ["", "Remarks", *_items(notes.remarks, "(none)")]
    lines += ["", "Audit steps that change this figure"]
    lines += [readme_line(number, fact, entity).strip() for number, fact in enumerate(own, 1)] or ["(none)"]
    if refused is None:
        said = [_clean(" ".join(w.split())) for w in warnings]
        if warnings_unreadable:
            said.append("The warnings of this figure could not be read.")
        lines += ["", "Warnings from the drawing", *_items(said, "(none)")]
        if seeds:
            lines += ["", "Random arrangement: seed " + ", ".join(dict.fromkeys(str(s) for s in seeds))]
    return "\n".join(lines) + "\n"


# -- the block under a figure in HOME ----------------------------------------------------------------------------------------------------------------
TRIAL_LINE = "The step being tried is not counted here yet."


def plot_entry_of(raw: dict, plot_id: str) -> dict:
    """The entry of a plot as the recipe writes it, from its group or the top-level `plots`; {} when there is none."""
    for group in (raw.get("analysis_groups") or {}).values():
        entry = ((group or {}).get("plots") or {}).get(plot_id)
        if entry is not None:
            return entry
    return (raw.get("plots") or {}).get(plot_id) or {}


def notes_block(notes: FigureNotes, *, label: str, trial: bool = False):
    """The caption and the remarks under a figure. Every text is a text node, so nothing in a recipe can act as HTML. An empty box when there is nothing to say."""
    if not notes:
        return ui.div()
    parts = [ui.tags.p(notes.caption, class_="spv-figure-caption")] if notes.caption else []
    if notes.remarks:
        parts.append(ui.tags.ul(*[ui.tags.li(text) for text in notes.remarks], class_="spv-figure-remarks"))
    if trial:
        parts.append(ui.tags.p(TRIAL_LINE, class_="spv-figure-trial"))
    return ui.div(*parts, class_="spv-figure-notes", role="note", aria_label=f"Caption and remarks of the figure {label}")

