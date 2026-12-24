"""The one reader of "what table is on screen" for HOME's data preview, as pure code (HOME audit, demo slice 2; nothing on screen reads it yet).

Today the answer is spread over HOME's data choice: `_resolve_active_lf` (which table, original or audited), `_current_view_key` (the identity of the view for the filters),
`_audit_view_state` (audited or original, for the badge). The design of 2026-11-26 (`tmpAI/panel/header_strip_audit/DESIGN_FOR_THE_OWNER.md`) makes the preview in Audit mode follow the
place chosen in the lineage panel. This module is the one place that says, for a mode and a choice:

1. `viewed(...)`: what is on screen (`Viewed`): the mode, the tier, the table, the place, whether it is the default (Audit mode with no place chosen shows the table the open plot reads), and
   whether the open plot is built from it (a place outside the open plot: a step there does not change the figure, and the screen must say so).
2. `table_for(viewed, readers)`: the lazy table and its facts (`TableFacts`): its state (original, audited or trial), and in plain words why it is the original. The readers are handed in (`Readers`: the
   orchestrator's reads and the audit copy's reads), so this file imports no handler and no engine.
3. `view_identity(viewed, ...)`: the key of the view for the filters (`t3_audit_engine.view_key`, `viewed_table`), built from what is shown: two plots that read one place keep a filter built on it,
   another place clears it (D-0311, D-0505, D-0506, D-1466).

THE `from:` FORM (FROM-KEYWORD-FORMAT S5). A place is a node of the recipe graph: `T1:<table>`, `T2:<named T2>`, `T3:<named T3>`; a plot is the figure node `P:<plot>`, never a place (D-1456). The data choice
is resolved by `place_path.resolve` (`SRC`, `T1`, `T2:<id>`, `T3:<id>`, `T3` = the place the plot reads). A figure shown (Audit mode: the default, or a figure chosen in the lineage) draws the data of the place its
`from:` names (`Viewed.data_place`). The readers read a place by its node id (`Readers.place`, `audited_place`, `trial_place`).
4. `condition_fits(place, column, dtype, lineage)`: a condition built on the table shown fits another place only when the column is there with the same type, by the engine's plan
   (the lineage holds the plan's columns, D-0630).

RULES FROM THE DECISIONS (names only; read the ledger): the table shown in Audit mode is the AUDITED one where an audit step changes it and the original where none does, and the badge says
which (D-0622); a table no plot reads can be chosen in the lineage and is then shown (D-0457, D-0630); the metadata is never a place (D-0632); a filter belongs to the table it was built
on, not to the plot (D-0505, D-0506), and is cleared when the viewed table changes (D-0311).

THE PLACE ALONE DRIVES THE VIEW IN AUDIT MODE (owner, 2026-11-26): an open plot is not needed. A table no plot reads, a recipe with no plot at all and no plot open are all reachable: the place chosen in
"Path of the data" is shown (`from_open_plot` is None without an open plot; `no_plot_reads` says that no plot is built from it, from the lineage). With NO valid place: the table the open plot reads
(the default, as built); with no open plot either, the "nothing chosen" state (`Viewed.nothing_chosen`, `table` None, `note` "Choose a place in Path of the data to see a table."), never a table picked for the
user. PROVISIONAL: the owner allowed "the first table of the lineage" or an empty state; the empty state is the coordinator's choice because the app does not choose for the user.
EXPLORATION WITH NO OPEN PLOT: today's code takes the first plot of the recipe (`_resolve_active_spec`, home_theater.py:311-316) and shows its table; with a recipe with no plot, the T1, T2 and T3 choices read the
app's open anchor (`_resolve_t1_lf`, home_theater.py:341-342; `tier1_anchor`, server.py:178-191: an empty table when none is open, no table of the recipe) and the Source choice raises "The plot of this view is
not a plot of the open data analysis recipe" (`_read_source_lf`). `viewed` returns the table the first plot reads in the first case and the nothing-chosen state in the second (the anchor is no table of the recipe).

WORDS: the table a plot shows is "the table the plot reads (T1, T2 or T3)" (T3 is a named place of a table; the plot only draws); never "plot data", "the plot's table" or "Result data".

PROVISIONAL (the builder's choices, not decided by the owner): the words returned (plain, for the screen to show or reword); that with several places chosen the FIRST valid one in the order
given is shown and the others are counted (`others`), not shown (header-strip question 4 asks the owner to confirm "first clicked"); that a chosen place that is not valid is skipped and told
(`refused`) while the next valid one is shown, and the default is shown when none is valid; that `from_open_plot` is None when no plot is open; that in Exploration the identity keeps
today's rule (the data choice is in the key, so T1 and T2 of a table with no tier-2 steps are different views, which the contract marks PROVISIONAL); that the identity does not hold the state (original, audited, trial) but, when the caller gives the
columns of the table shown, a digest of them (a column drop changes the columns); that `condition_fits` takes the lineage (which already holds the plan's columns) and not the plan book; that a place
whose columns are not known answers "does not fit" with the reason.

Raises: `viewed` raises KeyError for an open plot the recipe does not have (a bug of the caller, as `source_tables_of_plot`); `table_for` raises what the readers raise (an audit step that cannot
run, a table that cannot be built: HOME shows it in the table's place, never a table of another tier in its stead), and `NothingToShow` only for a fault (a view with no table that is not the nothing-chosen state).

Pure of Shiny and of any engine: no reactive value, no file, no global state.

WHAT THE CALLER (SLICE 3) MUST DO
- `viewed` needs the graph and the lineage of the OPEN recipe; an open plot that is not in the recipe is a caller bug (KeyError).
- Pass the effective source table for the Source choice (`source_table`); with none, the value `nothing_chosen` with its note comes back (a plot that reads no source table).
- In Audit mode pass `columns` (the schema of the table shown) to `view_identity`, and `columns` (the table present at the place, in the state the step will meet) to `condition_fits`.
- The readers must raise for an audit step that cannot run, and the screen shows that error in the table's place: this module never turns an error into another table.
- Show `TableFacts.words` in the title, and `Viewed.note`, `no_plot_reads` and `from_open_plot` as the design says.

Consumed by: app/tests/test_audit_place_view_places.py (slice 3 wires it into app/handlers/home_theater.py). If deleted: nothing, until slice 3.

# @deps
# provides: function:step_place_refusal, const:NOT_A_STEP_PLACE, function:viewed, function:table_for, function:view_identity, function:condition_fits, class:Viewed, class:TableFacts, class:Readers, class:NothingToShow, constant:SOURCE
# consumes: libs/utils/src/utils/recipe_graph.py (RecipeGraph), libs/utils/src/utils/lineage_data.py (Lineage), app/modules/t3_audit_engine.py (view_key, viewed_table), app/modules/place_path.py (resolve, start_choice), app/modules/audit_places.py (plots_below)
# consumed_by: app/tests/test_audit_place_view_places.py
# doc: .claude/design/spaces/HOME.md sections 2 to 14, .claude/knowledge/decision_ledger.md (D-0311, D-0457, D-0505, D-0506, D-0622, D-0630, D-0632)
# @end_deps
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any, Callable, Optional, Sequence, Tuple

from app.modules.source_view import try_refusal as source_try_refusal
from app.modules import place_path
from app.modules.audit_places import plots_below
from app.modules.t3_audit_engine import view_key, viewed_table
from utils.place_names import place_name
from utils.lineage_data import Lineage
from utils.recipe_graph import RecipeGraph
from utils.recipe_tiers import NAMED_KINDS, PLACE_KINDS, PLOT_STEPS

SOURCE = "Source"
# The three states of a table or a plot on screen (the design study of 2026-11-26): the original, the audited (the applied steps) and the trial (a step being tried, not applied).
ORIGINAL, AUDITED, TRIAL = "original", "audited", "trial"
STATE_WORDS = {ORIGINAL: "Original Recipe",
               AUDITED: "Audited: Steps applied to Recipe",
               TRIAL: "TRIAL: Nothing applied, saved, nor exported."}   # PROVISIONAL words
NO_SOURCE_NOTE = "This plot reads no source table, so there is no file to show as read."   # PROVISIONAL words
CHOOSE_A_PLACE = "Choose a place in Path of the data to see a table."
STALE_CHOICE_NOTE = "That choice is not a place of this plot. Choose again in the data choice."   # PROVISIONAL words
NO_PLOT_NOTE = "The recipe has no plot, so there is no table to show here. In Audit mode, choose a place in Path of the data."
EXPLORATION = "exploration"
AUDIT = "audit"



class NothingToShow(LookupError):
    """No table can be named: no plot is open and no place is chosen. The message is plain."""


@dataclass(frozen=True)
class Viewed:
    """What is on screen.

    mode: "exploration" or "audit". tier: "Source", "T1", "T2" or "T3" (the kind of the node shown; a figure is "T3": the data a plot reads). table: the table the place belongs to (for Source, the
    source table); None when none can be named. place: the graph node shown (`T1:<table>`, `T2:<named T2>`, `T3:<named T3>`, `P:<plot>` for a figure, `DS:<table>` for a source file) in both modes; None
    when nothing can be named. data_place: the node whose DATA is on screen: the place itself, or for a figure the place its `from:` names; None for Source and for the nothing-chosen state. choice: the
    value of the data choice (Exploration) or the tier word (Audit), the part of the key of the view that a change of choice clears (D-0311). plot: the open plot. shown_plot: the plot whose figure is
    shown (a figure node shown, or in Exploration the open plot when the choice is a T3), else None. is_default: Audit mode with no valid place chosen (the figure of the open plot is shown).
    from_open_plot: True when the open plot is built from what is shown (always in Exploration and for the default), False when it is not (a step written there does not change the open figure),
    None when no plot is open. others: how many OTHER valid places are chosen and not shown. refused: (place id, plain reason) for every chosen place that is not valid, in the order given.
    no_plot_reads: True when no plot is built from what is shown (a table no plot reads, chosen in the lineage): the title can say so; computed from the graph, not from the open plot.
    nothing_chosen: the state "there is nothing to show yet" (Audit mode with no valid place and no open plot; Exploration with no plot in the recipe): `table` is None and `note` says what to do. It is a
    value, not an exception: the app does not choose a table for the user."""
    mode: str
    tier: str
    table: Optional[str]
    place: Optional[str]
    plot: Optional[str]
    shown_plot: Optional[str]
    is_default: bool
    from_open_plot: Optional[bool]
    others: int = 0
    refused: Tuple[Tuple[str, str], ...] = ()
    no_plot_reads: bool = False
    nothing_chosen: bool = False
    note: str = ""
    data_place: Optional[str] = None
    choice: str = ""


@dataclass(frozen=True)
class TableFacts:
    """What is true of the table `table_for` returned. state: "original", "audited" (the table of the audit copy: the applied steps) or "trial" (a step being tried, not applied); `words` is its plain
    sentence (`STATE_WORDS`). why_original: in plain words why it is the original (empty when audited or trial, and in Exploration where the original is the rule). mode, tier, table, place: as in `Viewed`."""
    mode: str
    tier: str
    table: Optional[str]
    place: Optional[str]
    state: str
    why_original: str
    no_plot_reads: bool = False

    @property
    def words(self) -> str:
        """The plain words of the state, for the title of the table."""
        return STATE_WORDS[self.state]


@dataclass(frozen=True)
class Readers:
    """The reads the caller hands in (so that this file imports no handler and no engine). Every one returns a lazy table; an error is raised, never turned into another table.

    source(table): the table as read from its file. place(node_id): the original table of a place (`T1:<table>`, `T2:<named T2>`, `T3:<named T3>`; a place with no steps is the table before it,
    as the orchestrator does). audited_place(node_id): the audit copy's table of that place, or None when no committed audit step changes it (`PlaceAudit.place_lazy`). committed_steps: how
    many audit steps are committed (for the words). trial_place(node_id): optional (None by default); when given and it returns a table, `table_for` returns it with the state "trial" (Audit mode
    only: a step being tried, not applied); when it returns None (the tried step does not change this item) the audited or the original answer is given as before. This module computes no trial:
    it only reads what it is handed. A figure is drawn from the data of the place its `from:` names, so there is no reader of a plot's own table (a plot owns none, D-1466).
    audited_plot(plot): optional; the table a plot reads in the audit copy (`PlaceAudit.plot_lazy`), or None when no step reaches it. A figure shown asks it, because a step for ONE plot
    is written at a place the audit made for that plot (D-1469), a place the original does not have, so the original place's audited table does not hold that step."""
    source: Callable[[str], Any]
    place: Callable[[str], Any]
    audited_place: Callable[[str], Optional[Any]]
    committed_steps: int = 0
    trial_place: Optional[Callable[[str], Optional[Any]]] = None
    audited_plot: Optional[Callable[[str], Optional[Any]]] = None


STEP_PLACE_PREFIXES = tuple(f"{kind}:" for kind in PLACE_KINDS)      # the only ids where an audit step can be written: the tier 1 of a table, a named T2, a named T3 (D-0632, D-0842, D-1456: never a plot)
NOT_A_STEP_PLACE = ("The item shown is not a place where an audit step can be written. "
                    "Show the tier 1 of a table, a named T2 or a named T3, then try the step. Nothing was tried.")   # PROVISIONAL words


def step_place_refusal(place: Optional[str]) -> Optional[str]:
    """None when `place` is empty (the caller says "nothing shown" in its own words) or a place a step can be written at; else ONE plain sentence. A source file (`DS:<table>`, D-0842) has its own sentence;
    any other id that is not `T1:`, `T2:` or `T3:` (a figure, `P:<plot>`, is a node that is only shown) is refused with the general one. The second guard of Try: `trial_places` and the step bar call it first,
    so a node that is only SHOWN can never be tried."""
    if not place:
        return None
    sentence = source_try_refusal(place)
    if sentence:
        return sentence
    if not str(place).startswith(STEP_PLACE_PREFIXES):
        return NOT_A_STEP_PLACE
    return None


def _refusal(graph: RecipeGraph, lineage: Lineage, place: str) -> Optional[str]:
    """None when `place` is a place of the lineage panel that can be chosen; else one plain sentence (never an exception: a stale id after a change of recipe is a normal case)."""
    ids = {n.id: n for n in lineage.nodes}
    if place.startswith(("DS:", "P:")) and graph.has_node(place):
        return None      # a source file or a figure can be SHOWN (read-only); neither is ever a place for a step (`graph.places()`, `chosen_places_problem`, D-1456)
    if place in ids:
        return None if ids[place].choosable else (ids[place].not_choosable_reason or "No audit step can be written at that place.")
    if not graph.has_node(place):
        return f"'{place}' is not a place of this recipe (it may belong to the recipe that was open before)."

    def named(node_id: str) -> str:      # HOME's name of a place (D-1766): a table from the lineage (it holds the shown name), a named place from the graph
        held = ids.get(node_id)
        return _where(held) if held is not None and held.tier == 1 else place_name(None, node_id, graph)

    node = graph.node(place)
    if node.kind in NAMED_KINDS and not node.steps and not graph.is_metadata_node(place):
        before = graph.parents(place)[0]
        return f"{named(place)} has no steps: it is the same as {named(before)}. Choose that place."
    problem = graph.chosen_places_problem([place], named)
    if problem:
        return problem
    return f"'{place}' is not a place of the path of the data."


def _figure(graph: RecipeGraph, plot: str) -> Tuple[str, str, str]:
    """(the figure node, the node whose data it draws, the table) of a plot: `P:<plot>`, the place its `from:` names, and the table of that place."""
    return f"P:{plot}", graph.plot_from(plot), graph.plot_table(plot)


def viewed(mode: str, data_view: str, source_table: Optional[str], open_plot: Optional[str], chosen_places: Sequence[str], graph: RecipeGraph, lineage: Lineage) -> Viewed:
    """What is on screen for HOME's mode, data choice (`data_view`: a value of `place_path`: "SRC", "T1", "T2:<id>", "T3:<id>" or "T3"; used in Exploration only), source table (the one the Source
    choice shows), open plot and the places chosen in the lineage panel, in the order they were chosen (used in Audit mode only). `graph` is `build_graph(raw)` and `lineage` is `lineage_of(raw, plans)` of
    the open recipe.

    Exploration: the data choice, resolved on the path of the open plot (`place_path.resolve`); a value that is not a place of that path (a place another recipe or plot had) shows nothing and says so,
    never another place. Audit: the first valid chosen place; with none, the figure of the open plot (is_default). Raises KeyError for an open plot that is not in the recipe."""
    if mode not in (EXPLORATION, AUDIT):
        raise ValueError(f"mode is '{EXPLORATION}' or '{AUDIT}', not {mode!r}")
    if open_plot is not None:
        if not graph.has_node(f"P:{open_plot}"):
            raise KeyError(f"The recipe has no plot '{open_plot}'.")
        open_node = f"P:{open_plot}"
    else:
        open_node = None
    if mode == EXPLORATION:
        if not place_path.is_choice(data_view):
            raise ValueError(f"data_view is SRC, T1, T3, T2:<id> or T3:<id>, not {data_view!r}")
        plot = open_plot
        if plot is None and graph.plots():
            plot = graph.plots()[0]          # what HOME does today with no tab open: `_resolve_active_spec` takes the first plot of the recipe
        if plot is None:
            return Viewed(EXPLORATION, SOURCE if data_view == place_path.SRC else "T3", None, None, None, None, False, None, nothing_chosen=True, note=NO_PLOT_NOTE, choice=data_view)
        if data_view == place_path.SRC:
            if not source_table:
                # a plot that reads no source table is a normal case (HOME says so in plain words today, `_read_source_lf`): a value, not an exception
                return Viewed(EXPLORATION, SOURCE, None, None, open_plot, None, False, True if open_plot else None, nothing_chosen=True, note=NO_SOURCE_NOTE, choice=data_view)
            return Viewed(EXPLORATION, SOURCE, source_table, None, open_plot, None, False, True if open_plot else None, choice=data_view)
        place = place_path.resolve(graph, plot, None, data_view)
        if place is None:
            return Viewed(EXPLORATION, "T3", None, None, open_plot, None, False, True if open_plot else None, nothing_chosen=True, note=STALE_CHOICE_NOTE, choice=data_view)
        kind = graph.node(place).kind
        return Viewed(EXPLORATION, kind, graph.node(place).table, place, open_plot, plot if kind in ("T3", "PS") else None, False, True if open_plot else None, data_place=place, choice=data_view)
    refused = []
    valid = []
    for place in dict.fromkeys(chosen_places):
        problem = _refusal(graph, lineage, place)
        (refused if problem else valid).append((place, problem) if problem else place)
    if not valid:
        if open_plot is None:
            return Viewed(AUDIT, "", None, None, None, None, False, None, 0, tuple(refused), nothing_chosen=True, note=CHOOSE_A_PLACE)
        figure, data, table = _figure(graph, open_plot)
        return Viewed(AUDIT, "T3", table, figure, open_plot, open_plot, True, True, 0, tuple(refused), data_place=data, choice="T3")
    place = valid[0]
    node = graph.node(place)
    if node.kind == "DS":
        # the file as read: shown, read-only; no plot "reads" it in the sense of a step place, and the open plot is not what it is built from
        return Viewed(AUDIT, SOURCE, node.name, place, open_plot, None, False, False, len(valid) - 1, tuple(refused), choice=SOURCE)
    from_open = None if open_node is None else (place == open_node or open_node in graph.below(place))
    if node.kind == "P":
        figure, data, table = _figure(graph, node.name)
        return Viewed(AUDIT, "T3", table, figure, open_plot, node.name, False, from_open, len(valid) - 1, tuple(refused), data_place=data, choice="T3")
    no_plot = not plots_below(graph, [place])
    return Viewed(AUDIT, node.kind, node.table, place, open_plot, None, False, from_open, len(valid) - 1, tuple(refused), no_plot_reads=no_plot, data_place=place, choice=node.kind)


def table_for(shown: Viewed, readers: Readers) -> Tuple[Any, TableFacts]:
    """The ONE reader: the lazy table of what is on screen and its facts.

    Exploration: the original of the data choice (Source, or the place the choice resolves to), as today. Audit: the TRIAL table when the caller hands in a trial reader that answers for this item,
    else the audit copy's table at the place where an applied audit step changes it, else the original; the facts say which (`state`) and why. A place with no steps is the place before it (the
    reader does it, as the orchestrator does). Raises what the readers raise, and `NothingToShow` only for a view that names no table although it is not the nothing-chosen state (a bug). For the
    nothing-chosen state it returns (None, facts) with the note in `why_original`."""
    if shown.nothing_chosen:
        return None, TableFacts(shown.mode, shown.tier, None, None, ORIGINAL, shown.note, False)
    if shown.table is None or (shown.tier != SOURCE and shown.data_place is None):
        raise NothingToShow("This view names no table although it is not the nothing-chosen state: a bug of the caller.")
    mode, tier, table, data = shown.mode, shown.tier, shown.table, shown.data_place

    def facts(state: str, why: str) -> TableFacts:
        return TableFacts(mode, tier, table, shown.place, state, why, shown.no_plot_reads)

    if tier == SOURCE:
        return readers.source(table), facts(ORIGINAL, "This is the file as read, before any step of the recipe.")
    if mode == EXPLORATION:
        return readers.place(data), facts(ORIGINAL, "In Exploration the tables are the originals: audit steps are only shown in Audit mode.")
    trial = readers.trial_place(data) if readers.trial_place is not None else None
    if trial is not None:
        return trial, facts(TRIAL, "")
    figure = shown.shown_plot if shown.place == f"P:{shown.shown_plot}" else None
    audited = readers.audited_plot(figure) if figure and readers.audited_plot is not None else readers.audited_place(data)
    if audited is not None:
        return audited, facts(AUDITED, "")
    why = ("No audit step has been added yet, so this is the original table." if readers.committed_steps <= 0
           else "No audit step changes this table, so this is the original table.")
    return readers.place(data), facts(ORIGINAL, why)


def columns_digest(columns: Sequence[Tuple[str, Any]]) -> str:
    """A stable digest of the names and types of a table's columns (type text as the engine prints it), independent of the order of the columns: the same columns in another order give the same digest."""
    pairs = sorted((str(name), str(kind)) for name, kind in columns)
    return hashlib.sha256(json.dumps(pairs).encode("utf-8")).hexdigest()[:16]


def view_identity(shown: Viewed, recipe_id: str, columns: Optional[Sequence[Tuple[str, Any]]] = None) -> tuple:
    """The key of the view for the filters (`t3_audit_engine.view_key`, built from what is shown): a filter is built on this table, and when it changes the filters are cleared (D-0311).

    It holds the PLACE whose data is shown (`viewed_table`), not the plot: two plots that read one place give the same key, so a filter built on it is kept (D-0505, D-0506, D-1466: a plot owns no table);
    another place, another data choice, another mode or the file as read gives another key. Two data choices that show the same table (T3 that equals T1, and T1) are different views, also
    when the table is the same (today's rule, PROVISIONAL in the contract, D-0311).

    THE COLUMNS. `columns` is the names and types of the table SHOWN, as the caller reads them from that table's schema (a sequence of (name, type) pairs). When it is given, the key holds a digest of
    them (`columns_digest`: sorted, so the order of the columns alone changes nothing), and a change of the shown table's columns or types gives another key, so the filters are cleared: an applied
    column drop removes a column from the audited table, and a filter row built on that column must not survive. When it is not given, the key is exactly HOME's `view_key` of today. Slice 3 passes
    `columns` in Audit mode, where the audit steps can change the columns; Exploration shows the original tables and passes nothing, so its key stays equal to HOME's current key.

    The key does NOT hold the state (original, audited or trial) by itself: an applied row filter leaves the columns as they are, so a filter built on the original stays valid when the audited table is
    shown, and nothing is cleared by the state alone. A step that changes the columns (a column drop) does change them, and then `columns` changes the key. The caller shows the state in the title
    (`TableFacts.words`)."""
    if shown.tier == SOURCE:
        key = view_key(recipe_id, shown.mode, "SRC", shown.table, None)
    else:
        key = view_key(recipe_id, shown.mode, shown.choice or shown.tier, None, viewed_table(shown.choice or shown.tier, shown.data_place))
    return key if columns is None else key + (columns_digest(columns),)


def _where(node) -> str:
    """HOME's name of the place of a lineage node (D-1766), for a caller that hands in no name of its own."""
    if node.kind == PLOT_STEPS:
        return f"T3: steps for this plot ({node.name})"
    return f"T{node.tier}: {node.shown}"


def condition_fits(place: str, column: str, dtype: Any, lineage: Lineage, columns: Optional[Sequence[Tuple[str, Any]]] = None,
                   name_of: Optional[Callable[[str], str]] = None) -> Tuple[bool, str]:
    """Whether a condition built on `column` (of type `dtype`, the text the engine prints or the type itself) fits `place`: the column must be there with the same type.

    `columns` (optional) is the names and types of the table actually present at that place in the state the step will meet (the schema of the audited or tried table, as the caller reads it): when
    given it decides. Without it the lineage decides, and the lineage holds the engine's plan of the ORIGINAL recipe: a column dropped by an applied or tried audit step still "fits" there. The caller
    must therefore pass `columns` whenever audit steps exist. Returns (True, "") or (False, one plain sentence): the place is not in the lineage, its columns are not known (the sentence says why), the
    column is not there, or it has another type (both types named)."""
    try:
        node = lineage.node(place)
    except KeyError:
        return False, f"'{place}' is not a place of the path of the data of this recipe."
    name = (lambda n: name_of(n.id)) if name_of else _where
    if columns is None:
        if node.columns is None:
            return False, f"The columns of {name(node)} are not known ({node.columns_note}), so the condition cannot be checked there."
        columns = node.columns
        where = name(node)
    else:
        where = f"{name(node)} as it is with the steps now applied or tried"
    found = {str(name): str(kind) for name, kind in columns}
    if column not in found:
        return False, f"The column {column} is not in {where}."
    if found[column] != str(dtype):
        return False, f"The column {column} holds {found[column]} in {where}, not {dtype} as in the table the condition was built on."
    return True, ""
