"""
@deps
provides: function:row_count_note, function:hidden_columns_note, function:filters_target, const:PREVIEW_ROW_LIMIT, function:view_badge, function:plot_badge, class:ViewBadge
consumes: app/modules/place_path.py (Choice.equals: the words of an equality)
consumed_by: app/handlers/home_theater.py, app/tests/test_view_badge.py
doc: https://github.com/evezeyl/SPARMVET_VIZ/issues/17, .claude/knowledge/architecture_decisions.md#adr-086
@end_deps

What a panel is showing, in short words (issue #17). Pure logic, no Shiny.

The Home header strip has the data choice (Source, T1, `T2: <ui_label>`, `T3: <ui_label>`, `T3`; D-0310, D-1461) and, with the audit switched on, the mode (Exploration or Audit).
Next to the data table a small badge says which table it shows ("Viewing: T2: One row per sample"), and when two views are the same data it says so, so that "the button does nothing" is
not a surprise. In the `from:` form every table has T1, T2 and T3 as data, and a tier with no steps equals the one before it (259.5a): a plot that reads a table or a named T2 starts on
the choice `T3`, which is that place. Its badge says it with the words of the place (`place_path.Choice.equals`, PROVISIONAL words, the owner reads them):

  T3 = T1                       the plot reads the table itself
  T3 = T2: One row per sample   the plot reads a named T2

A plot reads a place and holds no step of its own (D-1426), so a plot never has "its own steps" in its badge; a named T2 or a named T3 is a table of its own and is named by its `ui_label`.

Exploration filters change the table only, never a plot (D-0311, ADR-098): the data badge and the plot badge both say so when filters are
on. In Audit mode T3, T1 and T2 are the audited tables when an audit step changes them (D-0622; the same tables the export writes); a table no step changes, and Source (the file as read), stay the original.

The badge is HTML next to the plot, never part of the image, so it is never exported.
"""
from dataclasses import dataclass
from typing import Optional


# PROVISIONAL words (slice B, P-B7): the Source view and the audited table
SOURCE_NOTE = "as read from its file, before any recipe step"
# PROVISIONAL words (D-0622): the T1 and T2 views in Audit mode
AUDITED_VIEW_NOTE = "the table after the audit steps that reach it; the original is unchanged"
TRIAL_LABEL = "TRIAL, not applied"
ORIGINAL_VIEW_NOTE = "no audit step changes this table: this is the original"
AUDITED_TABLE_NOTE = "the table the audited plot is drawn from: T3 plus {n} audited step(s)"

# D-0488: one number for the cut of the preview, its title and its sentence. PROVISIONAL words below (the owner reads them).
PREVIEW_ROW_LIMIT = 100


def row_count_note(total_rows: Optional[int], all_rows: bool) -> Optional[str]:
    """How many rows the table has, and how many of them the grid shows. None when the count is not known (the table could not be built:
    its error is shown in the table's place and this sentence must not hide or repeat it)."""
    if total_rows is None:
        return None
    if not all_rows and total_rows > PREVIEW_ROW_LIMIT:
        return f"Showing {PREVIEW_ROW_LIMIT} of {total_rows} rows"
    return f"{total_rows} row" + ("" if total_rows == 1 else "s")


def filters_target(tier_words: str, table_label: str) -> str:
    """What follows the word "Filters" in the heading of the left panel: the place and the table the filters act on (ADR-099: "the Filters panel header names what it acts on"). "" when no
    table is shown. `tier_words` are the words of the data choice "Table to view" (Source, T1, "T2: <ui_label>" ...), `table_label` the shown name of the table, never its id. PROVISIONAL words."""
    return f": {tier_words} of {table_label}" if tier_words and table_label else ""


def filters_places(names: list) -> str:
    """The heading of the Filters panel when a Try writes at more than one chosen place: both names when there are two, else the first and the count of the others (order as chosen). PROVISIONAL words."""
    return f": {names[0]} and {names[1]}" if len(names) == 2 else f": {names[0]} and {len(names) - 1} other chosen places"


def filters_only_plot(plot_label: str) -> str:
    """The heading of the Filters panel when "This step reaches" holds one plot only: the step acts on the data of that plot, wherever it is written. PROVISIONAL words."""
    return f": only the data of {plot_label}"


def hidden_columns_note(hidden: int, audit_t3: bool) -> Optional[str]:
    """How many columns the column chooser hides from the grid. In Audit mode on T3 an unselected column is a candidate for an audit drop:
    it is not shown, but it is not dropped until it is sent to audit."""
    if hidden <= 0:
        return None
    n = f"{hidden} column" + ("" if hidden == 1 else "s")
    if audit_t3:
        return f"{n} not shown, not dropped; add {'it' if hidden == 1 else 'them'} back in the column chooser or send {'it' if hidden == 1 else 'them'} to audit as a drop"
    return f"{n} hidden; add {'it' if hidden == 1 else 'them'} back in the column chooser"


SOURCE_LABELS = {"SRC": "Source", "T1": "T1", "T2": "T2", "T3": "T3"}
TRIER_VIEWS = ("T1", "T2", "T3")


@dataclass(frozen=True)
class ViewBadge:
    view: str                 # "SRC", "T1", "T2" or "T3" (a plot badge: "PLOT")
    label: str                # "Viewing: T2"
    notes: tuple              # short remarks such as ("T2=T1",)
    tone: str = "plain"       # "plain" (grey) or "audited" (amber: audited steps are on what is shown)


def view_badge(view: str, equals: str = "", preview_filters: int = 0, *, mode: str = "exploration",
               audited_steps: int = 0, source_table: Optional[str] = None, total_rows: Optional[int] = None, all_rows: bool = False,
               hidden_columns: int = 0, audit_view: Optional[bool] = None, trial_words: Optional[str] = None, place_text: str = "") -> ViewBadge:
    """The badge of the data table.

    view            "SRC" (Source), "T1", "T2" or "T3": the tier of the choice (`place_path.Choice.tier`)
    equals          for the choice `T3` that equals the place a plot reads: the words of that place ("T1" or "T2: One row per sample", `place_path.Choice.text` of the place); "" for every other view
    preview_filters how many exploration filters are applied (they change the table only; none exist in Audit mode)
    mode            "exploration" or "audit"; in Audit mode the table of a plot (`T3` that equals a place) carries the audited steps of the plot
    audited_steps   how many audited steps reach the plot (read only in Audit mode, on the `T3` that equals a place)
    source_table    the id of the source table shown (view "SRC")
    total_rows      rows of exactly the table the grid is cut from (None: unknown, no sentence); all_rows: the "All rows" switch (D-0488)
    hidden_columns  columns the column chooser hides from the grid (D-0488)
    audit_view      a table or a named place in Audit mode (D-0622): True when the view shows the AUDITED table, False when it shows the original because no audit step changes this table; None otherwise
    trial_words     the words of a TRIAL (the step being tried, not applied) when the table shown IS the trial: the label is "TRIAL, not applied" and the note is these words, never "original" or "audited"
                    (walk 2026-12-05, finding 7: the note said "this is the original" beside the rows of the trial); None otherwise
    place_text      the name of a named place ("T2: One row per sample"): the label says it instead of the bare tier
    """
    if trial_words:
        notes = [trial_words]
        for extra in (row_count_note(total_rows, all_rows), hidden_columns_note(hidden_columns, mode == "audit")):
            if extra:
                notes.append(extra)
        return ViewBadge(view=view, label=TRIAL_LABEL, notes=tuple(notes), tone="trial")
    named = view in TRIER_VIEWS and bool(place_text)
    shown = place_text if named else SOURCE_LABELS.get(view, view)
    audited_equal = mode == "audit" and view == "T3" and bool(equals) and audited_steps > 0
    label = f"Viewing: {shown}" + (" (audited)" if audited_equal else "")
    notes: list[str] = []
    audited_table = view in TRIER_VIEWS and audit_view is True
    if view in TRIER_VIEWS and audit_view is not None and not equals:
        label = f"Viewing: {shown}, " + ("audited" if audit_view else "original")
        notes.append(AUDITED_VIEW_NOTE if audit_view else ORIGINAL_VIEW_NOTE)
    if view == "SRC":
        if source_table:
            notes.append(f"table '{source_table}'")
        notes.append(SOURCE_NOTE)
    elif view == "T3" and equals:
        if audited_equal:
            notes.append(AUDITED_TABLE_NOTE.format(n=audited_steps))
        notes.append(f"T3 = {equals}")
    if preview_filters and mode == "exploration":
        notes.append(f"{preview_filters} preview filter(s) on, not saved; they change this table only, never a plot")
    for extra in (row_count_note(total_rows, all_rows), hidden_columns_note(hidden_columns, mode == "audit")):
        if extra:
            notes.append(extra)
    return ViewBadge(view=view, label=label, notes=tuple(notes), tone="audited" if (audited_equal or audited_table) else "plain")


def plot_badge(mode: str, preview_filters: int = 0, audited_steps: int = 0, upstream_steps: int = 0, table_changed: Optional[bool] = None, reads: str = "") -> ViewBadge:
    """The badge of a plot. In Exploration the plot is the Result (D-0019, D-0180): never changed by an exploration filter. In Audit mode it
    is the audited plot: the Result plus the audit steps this plot is built from, at any tier (Apply-gated). `upstream_steps` are the ones of `audited_steps` that were written at a table
    the plot is built from, not at its own tier 3 (demo step 3; PROVISIONAL words); `table_changed` says whether the steps changed the table this plot reads (None: not told).
    `reads` is the place the plot reads, named as the rest of the screen names it (`place_path.place_text_with_table`: "T3: <ui_label>"); the badge says it instead of the word "Result", which no recipe uses.""" 
    if mode == "audit":
        if audited_steps:
            notes = (f"{audited_steps} audited step(s) on this plot",) + ((f"{upstream_steps} of them written at a table this plot is built from",) if upstream_steps else ())
            if table_changed is not None:
                notes += (("its table changed" if table_changed else "its table is the same as the original (those steps remove nothing here)"),)
            return ViewBadge("PLOT", "Plot: Audited", notes, "audited")
        return ViewBadge("PLOT", "Plot: Audited", (f"no audited step for this plot yet: identical to {reads or 'the plot as the recipe draws it'}",), "plain")
    notes: list[str] = []
    if preview_filters:
        notes.append(f"{preview_filters} preview filter(s) change the table only; this plot is not changed")
    return ViewBadge("PLOT", f"Plot reads {reads}" if reads else "Plot", tuple(notes), "plain")
