"""
@deps
provides: function:row_count_note, function:hidden_columns_note, const:PREVIEW_ROW_LIMIT, function:view_badge, function:plot_badge, function:has_tier2_steps, function:has_plot_steps, class:ViewBadge
consumes: libs/utils/src/utils/table_keys.py
consumed_by: app/handlers/home_theater.py, app/tests/test_view_badge.py
doc: https://github.com/evezeyl/SPARMVET_VIZ/issues/17, .claude/knowledge/architecture_decisions.md#adr-086
@end_deps

What a panel is showing, in short words (issue #17). Pure logic, no Shiny.

The Home header strip has the data choice (Source, T1, T2, T3; D-0310) and, with the audit switched on, the mode (Exploration or Audit).
Next to the data table a small badge says which table it shows ("Viewing: T2"), and when two views are the same data it says so, so that
"the button does nothing" is not a surprise:

  T2=T1       the table the plot reads has no tier-2 steps, so T2 is identical to T1
  T3=T2       the plot has no steps of its own in the recipe, so T3 is identical to T2
  T3=T2=T1    ... and T2 is itself identical to T1

A plot with tier-3 steps in the recipe reads its table plus those steps, so its T3 is NOT T2: the badge then says that instead of an
equality (PROVISIONAL words, the owner reads them):

  T3 = T2 plus this plot's own steps of the recipe          (the table has tier-2 steps)
  T3 = T2 = T1 plus this plot's own steps of the recipe     (it has none)

Exploration filters change the table only, never a plot (D-0311, ADR-098): the data badge and the plot badge both say so when filters are
on. In Audit mode T3, T1 and T2 are the audited tables when an audit step changes them (D-0622; the same tables the export writes); a table no step changes, and Source (the file as read), stay the original.

The badge is HTML next to the plot, never part of the image, so it is never exported.
"""
from dataclasses import dataclass
from typing import Optional

from utils.table_keys import tier2_steps, tier3_steps

# PROVISIONAL words (the owner reads them): T3 of a plot with tier-3 steps in the recipe
PLOT_STEPS_NOTE = "T3 = T2 plus this plot's own steps of the recipe"
PLOT_STEPS_NOTE_NO_TIER2 = "T3 = T2 = T1 plus this plot's own steps of the recipe"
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


@dataclass(frozen=True)
class ViewBadge:
    view: str                 # "SRC", "T1", "T2" or "T3" (a plot badge: "PLOT")
    label: str                # "Viewing: T2"
    notes: tuple              # short remarks such as ("T2=T1",)
    tone: str = "plain"       # "plain" (grey) or "audited" (amber: audited steps are on what is shown)


def has_tier2_steps(raw_config: dict, target_dataset: Optional[str]) -> bool:
    """True when the plot's collection has tier-2 steps: a join's, or the own tier-2 list of a schema the plot
    reads directly (issue #77). Without them T2 equals T1.
    """
    if not target_dataset:
        return False
    return bool(tier2_steps(raw_config, target_dataset))


def has_plot_steps(raw_config: dict, plot_id: Optional[str]) -> bool:
    """True when the recipe writes tier-3 steps for this plot: its table is its target's table plus those steps."""
    if not plot_id:
        return False
    return bool(tier3_steps(raw_config, plot_id))


def view_badge(view: str, has_tier2: bool, plot_has_steps: bool, preview_filters: int = 0, *, mode: str = "exploration",
               audited_steps: int = 0, source_table: Optional[str] = None, total_rows: Optional[int] = None, all_rows: bool = False,
               hidden_columns: int = 0, audit_view: Optional[bool] = None, trial_words: Optional[str] = None) -> ViewBadge:
    """The badge of the data table.

    view            "SRC" (Source), "T1", "T2" or "T3"
    has_tier2       the table the plot reads has tier-2 steps in the data analysis recipe
    plot_has_steps  the recipe writes tier-3 steps for this plot (`has_plot_steps`): its T3 is then not equal to T2
    preview_filters how many exploration filters are applied (they change the table only; none exist in Audit mode)
    mode            "exploration" or "audit"; in Audit mode T3 carries the audited steps of the plot
    audited_steps   how many audited steps the plot has (read only in Audit mode, on T3)
    source_table    the id of the source table shown (view "SRC")
    total_rows      rows of exactly the table the grid is cut from (None: unknown, no sentence); all_rows: the "All rows" switch (D-0488)
    hidden_columns  columns the column chooser hides from the grid (D-0488)
    audit_view      T1 or T2 in Audit mode (D-0622): True when the view shows the AUDITED table, False when it shows the original because no audit step changes this table; None otherwise
    trial_words     the words of a TRIAL (the step being tried, not applied) when the table shown IS the trial: the label is "TRIAL, not applied" and the note is these words, never "original" or "audited"
                    (walk 2026-12-05, finding 7: the note said "this is the original" beside the rows of the trial); None otherwise
    """
    if trial_words:
        notes = [trial_words]
        for extra in (row_count_note(total_rows, all_rows), hidden_columns_note(hidden_columns, mode == "audit")):
            if extra:
                notes.append(extra)
        return ViewBadge(view=view, label=TRIAL_LABEL, notes=tuple(notes), tone="trial")
    audited_mode_t3 = mode == "audit" and view == "T3"
    audited = audited_mode_t3 and audited_steps > 0
    label = f"Viewing: {SOURCE_LABELS.get(view, view)}" + (" (audited)" if audited else "")
    notes: list[str] = []
    audited_table = view in ("T1", "T2") and audit_view is True
    if view in ("T1", "T2") and audit_view is not None:
        label = f"Viewing: {view}, " + ("audited" if audit_view else "original")
        notes.append(AUDITED_VIEW_NOTE if audit_view else ORIGINAL_VIEW_NOTE)
    if view == "SRC":
        if source_table:
            notes.append(f"table '{source_table}'")
        notes.append(SOURCE_NOTE)
    elif view == "T2":
        if not has_tier2:
            notes.append("T2=T1")
    elif view == "T3":
        if audited:
            notes.append(AUDITED_TABLE_NOTE.format(n=audited_steps))
            if not has_tier2:
                notes.append("T2=T1")
        elif plot_has_steps:
            notes.append(PLOT_STEPS_NOTE if has_tier2 else PLOT_STEPS_NOTE_NO_TIER2)
        else:
            notes.append("T3=T2" if has_tier2 else "T3=T2=T1")
    if preview_filters and mode == "exploration":
        notes.append(f"{preview_filters} preview filter(s) on, not saved; they change this table only, never a plot")
    for extra in (row_count_note(total_rows, all_rows), hidden_columns_note(hidden_columns, mode == "audit")):
        if extra:
            notes.append(extra)
    return ViewBadge(view=view, label=label, notes=tuple(notes), tone="audited" if (audited or audited_table) else "plain")


def plot_badge(mode: str, plot_has_steps: bool, has_tier2: bool, preview_filters: int = 0, audited_steps: int = 0, upstream_steps: int = 0, table_changed: Optional[bool] = None) -> ViewBadge:
    """The badge of a plot. In Exploration the plot is the Result (D-0019, D-0180): never changed by an exploration filter. In Audit mode it
    is the audited plot: the Result plus the audit steps this plot is built from, at any tier (Apply-gated). `upstream_steps` are the ones of `audited_steps` that were written at a table
    the plot is built from, not at its own tier 3 (demo step 3; PROVISIONAL words); `table_changed` says whether the steps changed the table this plot reads (None: not told).""" 
    if mode == "audit":
        if audited_steps:
            notes = (f"{audited_steps} audited step(s) on this plot",) + ((f"{upstream_steps} of them written at a table this plot is built from",) if upstream_steps else ())
            if table_changed is not None:
                notes += (("its table changed" if table_changed else "its table is the same as the original (those steps remove nothing here)"),)
            return ViewBadge("PLOT", "Plot: Audited", notes, "audited")
        return ViewBadge("PLOT", "Plot: Audited", ("no audited step for this plot yet: identical to the Result",), "plain")
    notes: list[str] = []
    if plot_has_steps:
        notes.append("drawn from " + (PLOT_STEPS_NOTE if has_tier2 else PLOT_STEPS_NOTE_NO_TIER2))
    if preview_filters:
        notes.append(f"{preview_filters} preview filter(s) change the table only; this plot is not changed")
    return ViewBadge("PLOT", "Plot: Result", tuple(notes), "plain")
