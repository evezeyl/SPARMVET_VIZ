"""The texts that belong to a figure, outside its picture: one list for HOME, the report and the notes file beside an exported picture (D-1948, D-1961 to D-1964).

The list is the recipe's `figure_caption` and `figure_remarks`, then the sentences the app writes about the figure itself. A part of the app that has a sentence to say at a figure (rows that are
not drawn, grey categories, an empty figure, what a removal took away) only hands it in as `app_remarks`; nothing else is needed for it to appear in all three places. A sentence handed in
says numbers only, never the names of what was removed (FOR_EVE item 650).

The texts of a recipe come from other people: they are data here, never markup. Each reader writes them as text (the report escapes them, HOME puts them in text nodes, the notes file is plain).

No file, no engine call; Shiny only for the tags of the block under a figure. Consumed by: app/handlers/export_handlers.py (the report and `<plot>_notes.txt`), app/handlers/home_theater.py (under the figure). If deleted: the
figures lose their caption and remarks in the app and in the export.

# @deps
# provides: class:FigureNotes, function:figure_notes, function:step_lines, function:notes_file_text, function:notes_block, function:plot_entry_of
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
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\u2028", "\n").replace("\u2029", "\n")      # the last two break a line in many editors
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


def _hang(text: str, indent: str) -> str:
    """The further lines of a text stand indented, so that no line of a caption, a label or a reason can be read as a heading or an entry of the file. No text is lost."""
    return _clean(text).replace("\n", "\n" + indent)


def step_lines(plot_id: str, label: str, steps: Sequence[Mapping[str, Any]], seed_steps: Mapping[str, Sequence[Mapping[str, Any]]], entity: EntityWords) -> list:
    """Every audit step that changes the figure (D-1964), from the two lists the export writes in `audit_steps.yaml` and the report: the step facts (`steps_by_place`) and the seed pins of the
    plots (`plot_seeds`, the Reshuffle step), with the numbers the report's table of audit steps gives them."""
    lines = [readme_line(number, fact, entity).strip() for number, fact in enumerate(steps, 1) if plot_id in fact.get("plots", ())]
    pins = [(p_id, node) for p_id, nodes in seed_steps.items() for node in nodes]
    for number, (p_id, node) in enumerate(pins, len(steps) + 1):
        if p_id != plot_id:
            continue
        params = "; ".join(f"{k}={v}" for k, v in (node.get("params") or {}).items())
        date = str(node.get("created_at") or "")[:10] or "not recorded"
        lines.append(f"{number}. {node.get('node_type', '?')} {params} -- where: Plot {label} -- why: {node.get('reason') or '(no reason)'} -- rows removed: none (the picture only)"
                     f" -- {entity.plural} removed: none (the picture only) -- date: {date}")
    return [_hang(line, "   ") for line in lines]


def notes_file_text(*, plot_id: str, label: str, recipe_id: str, version: Any, picture: Optional[str], refused: Optional[str], notes: FigureNotes,
                    steps: Sequence[Mapping[str, Any]], entity: EntityWords, seed_steps: Mapping[str, Sequence[Mapping[str, Any]]] | None = None,
                    warnings: Sequence[str] = (), warnings_unreadable: bool = False, seed_line: Optional[str] = None) -> str:
    """The text of `<plot>_notes.txt`. `steps` and `seed_steps`: the step facts and the seed pins of the export (`step_lines`). `seed_line`: the seed and where it comes from, as HOME says it
    (`plot_seeds.seed_caption`). `picture`: the file name of
    the picture, or None with `refused`, the reason why it was not drawn (the remarks stand with that reason, D-2027). Plain UTF-8, `\\n`, no markup (PROVISIONAL words)."""
    own = step_lines(plot_id, label, steps, seed_steps or {}, entity)
    lines: list = [SHARE_WARNING, ""] if own else []
    lines.append(f"Figure: {_hang(label, '  ')}")
    lines.append(f"Recipe: {_hang(str(recipe_id), '  ')}" + (f", version {_hang(str(version), '  ')}" if version not in (None, "") else ""))
    lines.append(f"Picture: {picture}" if refused is None else f"Not drawn: {_clean(' '.join(str(refused).split()))}")
    if notes.caption:
        lines += ["", "Caption", "  " + _hang(notes.caption, "  ")]
    lines += ["", "Remarks", *_items(notes.remarks, "(none)")]
    lines += ["", "Audit steps that change this figure"]
    lines += own or ["(none)"]
    if refused is None:
        said = [_clean(" ".join(w.split())) for w in warnings]
        if warnings_unreadable:
            said.append("The warnings of this figure could not be read.")
        lines += ["", "Warnings from the drawing", *_items(said, "(none)")]
        if seed_line:
            lines += ["", f"Random arrangement: {seed_line}"]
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

