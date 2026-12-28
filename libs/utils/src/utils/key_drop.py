"""The drop of a key column is refused BY PLACE, in one rule (LBFB step 4; D-0358 modulates D-0297).

Eve, 2026-11-20 (D-0358): "it should be refused by place because eg. we can have aggregations by count in a plot where the key does not matter ... it will depends where - so its
a modulation of ealier decisions - worth case if a user removes the wrong column then the dependent steps wont work and there will be error / no plot". Before, `join_keys`
refused a column by its NAME for the whole recipe (every column that any join reads as a key, at every place). Now a drop of column `c` at place `p` (the end of the node `p`:
`T1:<table>`, `T2:<named T2>` or `T3:<named T3>`) is refused when a join step later, in a table built from `p`, reads that column as a key, the column being followed forward by the
links of the lineage walk (a rename, a key under another name and the suffix of a clash included, never the name alone: `LineageIndex.drop_facts`). Where no later join reads
it (a plot's own steps: nothing is built from a plot), the key rule allows the drop. A second rule (`later_use_problem`; D-0782 b, D-0927) refuses it when a later step or a plot READS the column:
by name, or as one of a set of columns (all of them, a pattern), because the run would then fail or give another result without a word. The app does not read the column names inside FORMULAS
(D-0356, D-0444, D-0927): a drop that only a formula may need is accepted with a warning (`drop_warning`, with the steps of `DropGate.formula_steps`); Try shows a failure or a change, and the check
is the user's. What the app knows and that is no reason to refuse is said as a note (`DropGate.notes`, D-0477).

ONE rule: `audit_copy.add_step`, `audit_copy.integrity_errors`, the checker (ST08, an audit step of an audit recipe; was AU04) and HOME's audit code ask this module; the walk of a drop asks the same `drop_facts`. The
rule needs the lineage of the columns: a caller that has the engine passes the engine's plan book of THE ORIGINAL recipe as `plans` (`app/shared/plan_composer.py`,
LBFB step 0b: what the audit run, the engine's own check of a copy, the session restore and HOME's column box do). The plan is the plan of the recipe WITHOUT its audit steps (an audit
step never changes which join reads which column; a plan composed with audit steps differs below them). A caller without the engine gets the lineage from the recipe alone
(`declared_plans.declared_plan_book`: names only): then a place behind a step the walk does not read (an unpivot, a fill of missing values, an explode: five places of the shipped
recipes, the review of 2026-11-20, finding F2) cannot be followed.

A drop the walk cannot follow to the end (`DropFacts.uncertain`: a step it does not read, a plan failure, a join it reaches only by an uncertain link, a join the app cannot YET follow: anti, right, full, a self-join; D-0452) is NOT written: the line is red and
cannot be ticked, and every path that shares this gate refuses it with ONE plain sentence (D-0460: "B of needed we try to.fimd a.solutiom later"; it replaces D-0449, which allowed
such a drop with a warning, and the review of 2026-11-21 shows why that was not kept: the owner wants no step written at a place the app cannot follow, D-0450: "do not get wrong
results because we did not select the correct scope"). The user chooses another place; a place becomes tickable when its step kind is followed. The sentence says which column, at
which place, the step where the app loses it and why, what the walk can still read downstream (a step that names the column, a plot that draws it, a same-named column of a join
that a plot would read under the same name: `LineageIndex.drop_consequences`), that the app cannot YET follow it (the capital YET is decided for the join, D-0454), and "Suggestion:" with what can be done IN FACT, from the places after it that the walk knows
(`DropGate.ways_out`: only the own table of a plot, where nothing is built after it, with its scope said; else that the app finds no place it can show; D-0450). It promises nothing about the build. The WHOLE sentence is PROVISIONAL (the builder's wording; the owner reads it, D-0297: plain words). What the engine does with such a
drop if it were written is proved in `app/tests/test_uncertain_drop_engine.py` (the table meant, a plain error, or a different table).

A declared entity key (`is_entity_id`) is not refused for being declared: it is dropped by place like any key, refused only where a later join reads it (D-0448, "Her answer: B"; D-0297
names join keys, D-0358 says by place); the facts carry it as information.

Pure: a recipe dictionary in, facts or a sentence out. No file, no data, no engine.

Consumed by: libs/utils/src/utils/audit_copy.py, libs/utils/src/utils/recipe_check.py, app/modules/session_manager.py (restore), app/handlers/filter_and_audit_handlers.py (HOME's drop).
If deleted: no caller can refuse the drop of a key column by place.

# @deps
# provides: function:DropGate.ways_out, function:DropGate.plain_refusal, function:DropGate.notes, function:DropGate.formula_steps, function:drop_warning, function:key_drop_problem, function:drop_facts, function:key_drop_sentence, function:key_drop_unfollowed_sentence, function:place_of_steps_path, class:DropGate, class:FaultSentence
# consumes: libs/utils/src/utils/recipe_fault.py (recipe_fault_words), libs/utils/src/utils/display_names.py (shown_names), libs/utils/src/utils/place_names.py (place_name: the one name of a place), libs/utils/src/utils/lineage_walk.py (LineageIndex.drop_facts, emptied_at), libs/utils/src/utils/lineage_sentences.py (join_phrase), libs/utils/src/utils/declared_plans.py, libs/utils/src/utils/recipe_graph.py, libs/utils/src/utils/recipe_tiers.py (without_audit_steps, audit_step_places, is_audit_step), libs/utils/src/utils/action_names.py (DROP), libs/utils/src/utils/step_effects.py (READS_ALL)
# consumed_by: libs/utils/src/utils/audit_copy.py, libs/utils/src/utils/recipe_check.py, app/modules/session_manager.py, app/handlers/filter_and_audit_handlers.py, app/handlers/trial_handlers.py (plain_refusal, notes, formula_steps, drop_warning), libs/utils/tests/test_key_drop.py, app/tests/test_drop_is_judged_as_it_runs.py
# doc: .claude/knowledge/decision_ledger.md (D-0358, D-0297, D-0322, D-0448, D-0460, D-0454, D-0450, D-0452, D-0477, D-0782, D-0927), .claude/design/home_audit_steps.md
# @end_deps
"""
from __future__ import annotations

from typing import Callable, Any, Dict, List, Mapping, Optional, Sequence, Tuple

from utils import action_names, recipe_tiers, step_effects as fx
from utils.plan_book import CAUSE_RECIPE
from utils.declared_plans import declared_plan_book
from utils.display_names import PLOT, TABLE, shown_name, shown_names
from utils.place_names import place_name
from utils.lineage_records import (
    BUILD_FAILS, CLASH_NO_LONGER, Consequence, DropFacts, FORMULA_NOT_READ, JOIN_NOT_YET_FOLLOWED, KeyNeed, PLAN_FAILED, PLOT_USES_COLUMN, STEP_NOT_READ, STEP_NAMES_COLUMN, STEP_READS_SET)
from utils.lineage_sentences import join_phrase
from utils.lineage_walk import OTHER, LineageIndex
from utils.plan_book import PlanBook
from utils.recipe_fault import recipe_fault_words
from utils.recipe_graph import RecipeGraph, RecipeGraphError, build_graph


LATER_USE_CODES = (STEP_NAMES_COLUMN, STEP_READS_SET, PLOT_USES_COLUMN, BUILD_FAILS)     # what the walk reads downstream of a drop that makes it a refusal at Try (D-0782 point b)

# What a step that reads EVERY column does with them, by action: (what the user calls the step, what it does, what removing one column changes). PROVISIONAL words.
ALL_COLUMNS_WORDS: Dict[str, Tuple[str, str, str]] = {
    action_names.UNIQUE: ("remove duplicates", "compares all columns", "which rows are kept"),
    action_names.DROP_NULLS: ("drop rows with missing values", "looks at all columns", "which rows are kept"),
    action_names.DROP_NANS: ("drop rows with NaN", "looks at all columns of decimal numbers", "which rows are kept"),
    action_names.PIVOT: ("pivot", "uses all columns that it does not name", "its rows or its columns"),
    action_names.UNPIVOT: ("unpivot", "stacks all columns that it does not name", "its rows"),
    action_names.UNNEST: ("open the struct columns", "opens all struct columns", "its columns"),
}


def _set_words(found: Consequence, where: str, action_name: Optional[str] = None) -> str:
    """The clause for a step that reads a set of columns that holds the dropped one (`STEP_READS_SET`): it gives another result and no error, so the reason is said in full. `where`: the table or plot; `action_name`: what the user calls the step, where the app knows it."""
    name, does, changes = ALL_COLUMNS_WORDS.get(str(found.get("action")), (action_name or str(found.get("action")), "uses all columns", "its result"))
    if found.get("how") == fx.READS_ALL:
        return f"the step '{name}' ({where}) {does}, so removing this one changes {changes}"
    return f"the step '{name}' ({where}) chooses its columns by a pattern and this one is among them, so it would work on other columns"


def _with_made_places(graph: RecipeGraph, plans: PlanBook) -> PlanBook:
    """The plan book of the recipe the gate judges: the caller's book (made for the ORIGINAL recipe) plus an entry for every place the audit made. A made place holds no step of the
    author's (the gate reads the recipe without its audit steps), so its table is the table of the place it reads: its entry is the last entry of its first parent. ONE source of truth for the
    columns (the engine's plans); nothing is composed again, and HOME's trial and the export ask the same gate."""
    entries = {}
    for nid in graph.nodes():
        steps = len(graph.node(nid).steps)
        for k in range(steps + 1):
            if plans.has(nid, k):
                entries[(nid, k)] = plans.get(nid, k)
            elif k == 0 and graph.parents(nid):
                parent = graph.parents(nid)[0]
                entries[(nid, 0)] = entries[(parent, len(graph.node(parent).steps))]
    return PlanBook(entries)


class DropGate:
    """The rule for one recipe: the graph and the lineage links are built once, then any number of drops are asked. The recipe is read without its audit steps (the rule
    is about the recipe the author wrote: an audit step never changes which join reads which column). `plans`: the engine's plan book of that recipe, when the caller has it;
    else the plan the recipe declares (names only). `action_labels`: the labels of the registered actions, for the sentences the user reads (`plain_refusal`); an action without one keeps its id."""

    def __init__(self, raw: Any, plans: Optional[PlanBook] = None, action_labels: Optional[Mapping[str, str]] = None, session_copy: bool = False) -> None:
        self.graph: Optional[RecipeGraph] = None
        self._session_copy = session_copy      # the recipe is a session's own copy: a sentence that says to correct the recipe says how (`utils.recipe_fault`)
        self.error: Optional[str] = None
        self._index: Optional[LineageIndex] = None
        self._with_plan = plans is not None
        self._shown = shown_names(raw) if isinstance(raw, dict) else {}
        self._raw = raw
        self._action_labels = dict(action_labels or {})
        self._written: Dict[str, List[str]] = {}                  # the columns that the audit steps of `raw` drop already, by place
        try:
            self.graph = build_graph(recipe_tiers.without_audit_steps(raw) if isinstance(raw, dict) else raw)
        except (RecipeGraphError, KeyError, TypeError, AttributeError) as error:
            self.error = str(error)
            return
        if recipe_tiers.audit_step_places(raw):
            audited = build_graph(raw)
            for nid in audited.nodes():
                for step in audited.node(nid).steps:
                    if recipe_tiers.is_audit_step(step) and step.get("action") == action_names.DROP and isinstance(step.get("columns"), list):
                        self._written.setdefault(nid, []).extend(step["columns"])
        self._index = LineageIndex(self.graph, _with_made_places(self.graph, plans) if plans is not None else declared_plan_book(self.graph))

    def place_of_steps_path(self, steps_path: str) -> Optional[str]:
        """The place (node id) whose step list is written at `steps_path` (for example `data_schemas.A.tier1.steps`), or None: the checker knows paths, the rule knows places."""
        if self.graph is None:
            return None
        return next((nid for nid in self.graph.nodes() if self.graph.node(nid).steps_path == steps_path), None)

    def has_place(self, place: str) -> bool:
        return self.graph is not None and self.graph.has_node(place)

    def facts(self, place: str, column: str) -> Optional[DropFacts]:
        """The facts of dropping `column` at the end of `place`; None when the recipe cannot be drawn or has no such place (nothing is judged then)."""
        if self._index is None or not self.has_place(place):
            return None
        return self._index.drop_facts(place, column)

    def problem(self, place: str, columns: Any) -> Optional[str]:
        """None, or the plain sentence that says why the audit may not drop these columns at this place: a join step later reads one as a key (`key_drop_sentence`), or the walk cannot
        follow one to the end (`key_drop_unfollowed_sentence`, D-0460: the drop is not written; PROVISIONAL wording). A certain need is said first and alone. `columns` is the list of
        a `polars_drop` step; anything that is not a list of names is not judged here (the checker reports it)."""
        if not isinstance(columns, list):
            return None
        every = [f for f in (self.facts(place, c) for c in columns if isinstance(c, str)) if f is not None]
        found = [f for f in every if f.refused]
        if found:
            return key_drop_sentence(found, self._node_name)
        unsure = [(f, self._index.drop_consequences(place, f.column) if self._index is not None else [], self.ways_out(place, f.column)) for f in every if f.uncertain]
        return key_drop_unfollowed_sentence(unsure, self._scope_clause([n for _, _, w in unsure for n, _ in w]), self._node_name, self._session_copy) if unsure else None

    def later_use_problem(self, place: str, columns: Any) -> Optional[str]:
        """D-0782 point b (built for NEW audit steps, at Try): None, or the plain sentence that says why the drop is refused because a LATER step or a plot reads the column: a step the walk reads
        that names it in an argument (a rename, a select, a filter), a step that reads a set of columns that holds it (all of them, a pattern: another result and no
        error), a step or a plot that would read the column of another table under the same name (a join had kept the two apart), or a plot that draws it. The join that needs it as a key and the column the app cannot follow have their own sentences
        (`problem`, asked first); a column that is followed to the end and that nothing later reads is not refused here (the app then shows a warning, never a silence: `drop_warning`).
        A step that holds a formula is no reason to refuse: the warning names it, and Try shows what fails or changes (D-0927). PROVISIONAL wording.
        This is NOT part of `problem`: a step already written (a restored session, a recipe's own steps, D-0371) is never judged again by it."""
        if self._index is None or not isinstance(columns, list):
            return None
        said: List[str] = []
        for column in (c for c in columns if isinstance(c, str)):
            facts = self.facts(place, column)
            if facts is None or facts.refused or facts.uncertain:
                continue
            read = [c for c in self._index.drop_consequences(place, column) if c.code in LATER_USE_CODES]
            if read:
                said.append(f"the column {column!r} at {self._node_name(place)}: " + "; ".join(dict.fromkeys(_consequence_sentence(c, self._node_name) for c in read)))
        if not said:
            return self._nothing_left(place, columns)
        return ("Cannot drop " + " and ".join(said) + ". A column that a later step or a plot reads cannot be dropped through the audit: the step or the plot would fail or give another result. "
                "Choose another place, after the step and the plot that read it, or drop it in the recipe itself.")

    def plain_refusal(self, place: str, columns: Any) -> Optional[str]:
        """None, or ONE short plain sentence for the user who tried the drop (the walk of Eve's demo, 2026-12-05, finding 7): the columns as they are called in the table, the place and the
        table, plot and step NAMES the user sees (never a node id such as `T1:J` or a number of a step), and the reason in a few words. It is the same decision as `problem` and then `later_use_problem`
        (a join key, a column the app cannot follow, a later step or plot that reads it): the rules of refusal are not changed, only the words; the long sentences stay for the checker, the audit
        copy and the restore. A certain join need is said first and alone, then a drop the app cannot follow, then a later use (the order of the two methods). PROVISIONAL wording."""
        if self._index is None or not isinstance(columns, list):
            return None
        every = [f for f in (self.facts(place, c) for c in columns if isinstance(c, str)) if f is not None]
        refused = [f for f in every if f.refused]
        if refused:
            parts = [(f.column, "is the key of a later join (" + _listed(self._node_name(n.step.node) for n in f.needs if n.certain) + ")") for f in refused]
            return self._refusal_sentence(place, parts)
        unsure = [f for f in every if f.uncertain]
        if unsure:
            fault = _recipe_fault_sentence([(f, (), ()) for f in unsure], self._node_name, self._session_copy)      # the same function as the audit copy and the export: one drop, one cause, the same words
            if fault is not None:
                return fault
            said = self._refusal_sentence(place, [(f.column, "cannot YET be followed to the end by the app: " + self._plain_why_not_followed(f)) for f in unsure])
            return said + self._plain_suggestion(place, unsure)
        parts = []
        for facts in every:
            read = [c for c in self._index.drop_consequences(place, facts.column) if c.code in LATER_USE_CODES]
            if not read:
                continue
            own = [c for c in read if c.get("left") != OTHER]
            steps = list(dict.fromkeys(self._node_name(c.step.node) for c in own if c.code == STEP_NAMES_COLUMN and c.step is not None))
            plots = list(dict.fromkeys(shown_name(self._shown, PLOT, str(c.get("plot"))) for c in own if c.code == PLOT_USES_COLUMN))
            why = list(dict.fromkeys(_set_words(c, self._node_name(c.step.node), self._action_labels.get(c.step.action)) for c in read if c.code == STEP_READS_SET and c.step is not None))
            if len(own) < len(read):                               # something reads the name that now holds the column of another table
                why += self._clash_words(place, facts.column)
            said = []
            if steps:
                said.append("read by a later step (" + _listed(steps) + ")")
            if plots:
                said.append("drawn by " + ("the plot " if len(plots) == 1 else "the plots ") + _listed(plots))
            if not said:
                said.append("used by a later step" if why else "needed by a later step, which would fail without it")
            parts.append((facts.column, "is " + " and ".join(said) + (": " + "; ".join(why) if why else "")))
        return self._refusal_sentence(place, parts) if parts else self._nothing_left(place, columns)

    def _nothing_left(self, place: str, columns: Sequence[Any]) -> Optional[str]:
        """The refusal of a drop that leaves a table with no column, at the place or later, together with the drops that the audit made already; None when every table keeps one. Such a table has no rows
        either, and the engine says nothing (review of 2026-12-20). PROVISIONAL words."""
        assert self._index is not None
        names = list(dict.fromkeys(c for c in columns if isinstance(c, str) and self.facts(place, c) is not None))
        if not names:
            return None
        emptied = self._index.emptied_at({**self._written, place: self._written.get(place, []) + names})
        if emptied is None:
            return None
        where = "there" if emptied == place else f"in {self._node_name(emptied)}, which is built from it"
        return (f"Cannot drop {', '.join(repr(c) for c in names)} at {self._node_name(place)}: no column would be left {where}. "
                "A table needs at least one column, so the last one cannot be dropped.")

    def _clash_words(self, place: str, column: str) -> List[str]:
        """For every join later that kept a column of another table apart from this one with a suffix: what the two names hold after the drop."""
        assert self._index is not None
        return list(dict.fromkeys(
            f"after the join in {self._node_name(c.step.node)} the name {c.get('name')!r} holds the column of {shown_name(self._shown, TABLE, str(c.get('table')))} "
            f"(before the drop it is called {c.get('was_called')!r} there)"
            for c in self._index.drop_consequences(place, column) if c.code == CLASH_NO_LONGER and c.step is not None))

    def notes(self, place: str, columns: Any) -> Tuple[str, ...]:
        """What the app knows about a drop that it ACCEPTS and that the user must know (D-0477: information, never a refusal): a join that no longer needs the suffix it gave the column of another
        table. Empty for a drop that is refused (the refusal says it) and for a drop that changes nothing but the column. PROVISIONAL words."""
        if self._index is None or not isinstance(columns, list) or self.plain_refusal(place, columns):
            return ()
        said: List[str] = []
        for column in (c for c in columns if isinstance(c, str) and self.facts(place, c) is not None):
            said += [f"Without {column!r}, {words}. No later step and no plot uses it." for words in self._clash_words(place, column)]
        return tuple(dict.fromkeys(said))

    def formula_steps(self, place: str, columns: Any) -> Optional[Tuple[str, ...]]:
        """The later steps that hold a formula and that the dropped columns reach, in the names the user sees, in the order the recipe runs: the app does not read the formulas (D-0356, D-0444), so each may
        need a dropped column. They go into `drop_warning`. None when nothing was judged (the recipe cannot be drawn, or it has no such place), which is not "no such step"."""
        if self._index is None or not self.has_place(place) or not isinstance(columns, list):
            return None
        found = [c.step for column in columns if isinstance(column, str) and self.facts(place, column) is not None
                 for c in self._index.drop_consequences(place, column) if c.code == FORMULA_NOT_READ and c.step is not None]
        assert self.graph is not None
        order = {nid: i for i, nid in enumerate(self.graph.nodes())}
        return tuple(dict.fromkeys(f"'{self._action_labels.get(s.action, s.action)}' ({self._node_name(s.node)})" for s in sorted(found, key=lambda s: (order[s.node], s.step))))

    def _plain_suggestion(self, place: str, unsure: Sequence[DropFacts]) -> str:
        """D-0460: the one extra sentence "Suggestion: ..." with where the drop CAN be written, from `ways_out` (only the own tables of plots, where nothing is built after); empty when no column has a
        place (the long text then says the app finds none; here nothing is promised and nothing is added). The same advice and scope as the long text, in the names the user sees."""
        advice = []
        for facts in unsure:
            ways = self.ways_out(place, facts.column)
            if not ways:
                continue
            shown = ", ".join(self._node_name(p) + (f" (the column is called {n!r} there)" if n != facts.column else "") for p, n in ways[:3])
            more = f" and {len(ways) - 3} more" if len(ways) > 3 else ""
            advice.append(f"for {facts.column!r} write the drop at the last place before a plot instead, for example {shown}{more}")
        return f" Suggestion: {'; '.join(advice)}. {self._scope_clause([n for f in unsure for n, _ in self.ways_out(place, f.column)])}" if advice else ""

    def _scope_clause(self, nodes: Sequence[str]) -> str:
        """What a drop written at `nodes` really removes the column from. A place read by ONE plot: that plot only (`SCOPE_CLAUSE`). A named place read by several plots: every plot that reads it, named
        (the drop is written once there and all of them see it); the column stays in the tables and plots that do not read it. The plots are asked of the graph, never assumed."""
        readers: List[str] = []
        for node in dict.fromkeys(nodes):
            if self.graph is None or not self.graph.has_node(str(node)):
                continue
            of_node = list(self.graph.plots_reading(str(node)))
            if len(of_node) >= 2:                                   # a place read by several plots: the "for that plot only" sentence would be false for it
                readers += [p for p in of_node if p not in readers]
        if not readers:
            return SCOPE_CLAUSE
        names = _listed([self._node_name(p if str(p).startswith("P:") else f"P:{p}") for p in readers], limit=4)
        return f"A drop written there removes the column for every plot that reads that place ({names}), not for one plot only; the column stays in the tables and plots that do not read it."

    def _node_name(self, node: str) -> str:
        """The name the user sees for a node id: a place as HOME names it ("T1: <table>", "T2: <label>", "T3: <label>", D-1766), a plot by its shown name, anything else by its table's name."""
        node = str(node)
        kind, _, ident = node.partition(":")
        if kind == "P":
            return shown_name(self._shown, PLOT, ident)
        if kind in recipe_tiers.PLACE_KINDS:
            return place_name(self._raw, node, self.graph)
        return shown_name(self._shown, TABLE, ident)

    def _refusal_sentence(self, place: str, parts: List[Tuple[str, str]]) -> str:
        where = self._node_name(place)
        names = ", ".join(repr(c) for c, _ in parts)
        if len(parts) == 1:
            return f"Cannot drop {names} at {where}: it {parts[0][1]}."
        return f"Cannot drop {names} at {where}: " + "; ".join(f"{c!r} {why}" for c, why in parts) + "."

    def _plain_why_not_followed(self, facts: DropFacts) -> str:
        """Why the walk cannot follow the column, in a few words and without a node id or a step number."""
        said: List[str] = []
        for reason in facts.unfollowed:
            if reason.code == JOIN_NOT_YET_FOLLOWED:
                said.append(f"it goes through a {reason.get('kind', 'join')} join, which the app does not follow")
            elif reason.code == STEP_NOT_READ:
                said.append(f"it reaches a step the app cannot read ({self._action_labels.get(str(reason.get('action')), reason.get('action', 'unknown action'))})")
            elif reason.code == PLAN_FAILED:
                said.append(f"the app could not work out the columns of {self._node_name(str(reason.get('node', facts.place)))}")
            else:
                said.append("the app could not follow it")
        said += [f"a join in {self._node_name(n.step.node)} may read it as a key" for n in facts.needs if not n.certain]
        return "; ".join(dict.fromkeys(said)) or "the app could not follow it"

    def ways_out(self, place: str, column: str) -> Tuple[Tuple[str, str], ...]:
        """The ONLY places the app can show that a drop works (D-0460, D-0450; PROVISIONAL): the own tables of plots built from `place`, `(place, the name of the column there)`. Nothing is
        built after a plot, so a drop there cannot break a later step; so no T1 or T2 place is ever offered. Needs the engine's plan
        (the plan a recipe declares is not proof enough: without it nothing is offered). The column must exist there under a name the walk links to the dropped column, the plot must not
        draw it, and the gate must accept the drop there."""
        if self._index is None or self.graph is None or not self._with_plan:
            return ()
        places: List[Tuple[str, str]] = []
        for nid, name in self._index.plot_places(place, column):
            there = self._index.drop_facts(nid, name)
            if there.refused or there.uncertain:
                continue
            if any(c.code in LATER_USE_CODES for c in self._index.drop_consequences(nid, name)):
                continue
            places.append((nid, name))
        return tuple(places)


def drop_warning(steps: Optional[Sequence[str]]) -> str:
    """The ONE warning of a column drop that the app accepts (D-0781, D-0927): the app cannot see whether a formula reads the column, what can happen and what to do; `steps`: the later steps that hold a
    formula (`DropGate.formula_steps`), all of them named; None when the later steps were not judged: nothing is then said about them. PROVISIONAL words."""
    known = list(dict.fromkeys(steps or ()))
    where = ("" if steps is None else "No later step with a formula was found. " if not known else
             f"These later steps hold a formula: {', '.join(known)}. " if len(known) > 1 else f"This later step holds a formula: {known[0]}. ")
    return ("The app cannot see whether a formula reads the dropped column: it does not read the formulas inside the steps. " + where +
            "The result can change or a step can fail. Look at the result of Try before you add the step. A step that is added can be removed again.")


def _listed(names: Any, limit: int = 2) -> str:
    """The names (distinct, in order): the first `limit`, then "and N more"."""
    found = list(dict.fromkeys(names))
    if len(found) <= limit:
        return " and ".join(found)
    return f"{', '.join(found[:limit])} and {len(found) - limit} more"


def drop_facts(raw: Any, place: str, column: str, plans: Optional[PlanBook] = None) -> Optional[DropFacts]:
    """The facts of dropping `column` at the end of the node `place` (None when the recipe cannot be drawn or has no such place)."""
    return DropGate(raw, plans).facts(place, column)


def key_drop_problem(raw: Any, place: str, columns: Any, plans: Optional[PlanBook] = None) -> Optional[str]:
    """None, or the plain sentence that says why a drop of these columns at `place` is refused: a join step later reads one of them as a key (D-0358, D-0297: "dropping a
    column that is a join key through the audit is refused, and the app says why in plain words", by place)."""
    return DropGate(raw, plans).problem(place, columns)


def _where(need: KeyNeed, name: Callable[[str], str]) -> str:
    called = f" (it is called {need.name!r} there)" if need.name else ""
    return f"step {need.step.step} of {name(need.step.node)}{called}"


def key_drop_sentence(found: Sequence[DropFacts], name: Callable[[str], str] = str) -> str:
    """The plain sentence for the refused drops: the column, the place, which join step needs it and what to do instead. PROVISIONAL wording (D-0297: plain words; the owner reads it)."""
    parts: List[str] = []
    for facts in found:
        joins = ", ".join(dict.fromkeys(_where(n, name) for n in facts.needs if n.certain))   # a table joined twice reaches one step by two sides: said once
        parts.append(f"the column {facts.column!r} at {name(facts.place)}: it is read as a join key by {joins}")
    return ("Cannot drop " + "; ".join(parts) + ". A join needs its key column, so a key column cannot be dropped before that join through the audit. "
            "Use a row filter or a removal by key instead, or drop the column after the join (a plot's own steps are after every join).")


_ENGINE_PLAN_MARKERS = ("Resolved plan until failure", "Error originated just after this operation", "This error occurred with the following context")


def _why_not_followed(facts: DropFacts, name: Callable[[str], str]) -> str:
    parts: List[str] = []
    for reason in facts.unfollowed:
        if reason.code == PLAN_FAILED:
            said = str(reason.get("sentence", ""))
            for marker in _ENGINE_PLAN_MARKERS:                          # the engine's own sentence, never its plan dump
                said = said.split(marker, 1)[0]
            said = " ".join(said.split()).rstrip(".")
            parts.append(f"the app could not work out the columns of {name(str(reason.get('node', facts.place)))}" + (f": {said}" if said else ""))
        elif reason.code == JOIN_NOT_YET_FOLLOWED:                      # the outer sentence already says the app cannot YET follow it (D-0454): here only which join
            parts.append(f"it goes through {join_phrase(reason, name)}, a join the app does not follow")
        elif reason.code == STEP_NOT_READ:
            parts.append(f"it reaches step {reason.get('step', '?')} of {name(str(reason.get('node', '?')))} ({reason.get('action', 'an unknown action')}), a step the app cannot read")
        else:
            parts.append(f"the app could not follow it ({reason.code})")
    parts += [f"step {n.step.step} of {name(n.step.node)} may read it as a join key" for n in facts.needs if not n.certain]
    return "; ".join(dict.fromkeys(parts)) or "the app could not follow it"


def _consequence_sentence(found: Consequence, name_of: Callable[[str], str]) -> str:
    """One thing the walk reads downstream of the column, in plain words and without a promise (PROVISIONAL wording): a step that names it, a plot that draws it, a same-named column of a join."""
    name = found.get("name")
    if found.code == STEP_NAMES_COLUMN:
        return f"step {found.step.step} of {name_of(found.step.node)} ({found.step.action}) names {name!r}"
    if found.code == STEP_READS_SET:
        return _set_words(found, f"step {found.step.step} of {name_of(found.step.node)}")
    if found.code == FORMULA_NOT_READ:
        return f"step {found.step.step} of {name_of(found.step.node)} ({found.step.action}) holds a formula, and the app cannot see whether it uses {name!r}"
    if found.code == PLOT_USES_COLUMN:
        return f"the plot {found.get('plot')!r} draws {name!r}"
    if found.code == CLASH_NO_LONGER:
        return (f"in step {found.step.step} of {name_of(found.step.node)} the column {name!r} of the table {found.get('table')} is called {found.get('was_called')!r} because this column is there; "
                f"after the drop it is called {name!r}, so a plot or a step that reads {name!r} after that step would read the column of the table {found.get('table')} under the name {name!r}")
    return f"the app reads this downstream: {found.code}"


def _way_out_sentence(column: str, ways: Sequence[Tuple[str, str]], name_of: Callable[[str], str]) -> str:
    """What can be done about one column, only from what the app can prove (D-0460, PROVISIONAL wording): the own tables of plots where the drop cannot break a later step, or the plain
    fact that the app finds no such place. It claims nothing else (not where the column goes, not that no other place exists)."""
    if not ways:
        return f"for {column!r} the app finds no place where it can show that this drop works, so none can be written for now"
    shown = ", ".join(name_of(p) + (f" (the column is called {n!r} there)" if n != column else "") for p, n in ways[:3])
    more = f" and {len(ways) - 3} more" if len(ways) > 3 else ""
    return f"for {column!r} write the drop at the table of a plot instead, for example {shown}{more}"


SCOPE_CLAUSE = "A drop written there removes the column for that plot only; the column stays in the other tables and plots."


class FaultSentence(str):
    """A sentence that says the recipe is at fault at `fault_place`, which cannot be built (`utils.recipe_fault`): it travels with the place."""
    fault_place: str = ""


def _recipe_fault_sentence(found, name_of: Callable[[str], str] = str, session_copy: bool = False) -> Optional[str]:
    """The sentence when EVERY reason the walk cannot follow the drop is that the engine could not give the columns of a place (the recipe does not build there): the recipe is the cause, not
    the drop, and not a join the app does not follow. None when any other reason takes part."""
    reasons = [(f, r) for f, _, _ in found for r in f.unfollowed]
    if not reasons or any(r.code != PLAN_FAILED or r.get("cause") != CAUSE_RECIPE for _, r in reasons):
        return None
    facts, reason = reasons[0]
    node = str(reason.get("node", facts.place))
    said = str(reason.get("sentence", ""))
    for marker in _ENGINE_PLAN_MARKERS:
        said = said.split(marker, 1)[0]
    said = " ".join(said.split()).rstrip(".") or "the engine gave no reason"
    columns = " and ".join(f"the column {f.column!r} at {name_of(f.place)}" for f, _, _ in found)
    text = FaultSentence(recipe_fault_words(name_of(node), [], said, judged=f"The drop of {columns}", session_copy=session_copy))
    text.fault_place = node
    return text


def key_drop_unfollowed_sentence(found: Sequence[Tuple[DropFacts, Sequence[Consequence], Sequence[Tuple[str, str]]]], scope_clause: str = SCOPE_CLAUSE, name_of: Callable[[str], str] = str,
                                 session_copy: bool = False) -> str:
    """Two short sentences for a drop the app cannot follow to the end (D-0460: the drop is not written; the line is red and cannot be ticked): the column and the place, the step where
    the app loses it and why, what the walk reads downstream, that the app cannot YET follow it (the capital word, D-0454); then "Suggestion:" with only what the app can prove
    (`DropGate.ways_out`: a plot's own table) and, when one is offered, that the drop there removes the column for that plot only (D-0450). No promise about the build. PROVISIONAL: the
    whole wording is the builder's; the owner reads it."""
    fault = _recipe_fault_sentence(found, name_of, session_copy)
    if fault is not None:
        return fault
    details: List[str] = []
    for facts, consequences, _ in found:
        text = f"{facts.column!r}: {_why_not_followed(facts, name_of)}"
        read = list(dict.fromkeys(_consequence_sentence(c, name_of) for c in consequences))
        details.append(text + ("; " + "; ".join(read) if read else ""))
    named = " and ".join(f"the column {f.column!r} at {name_of(f.place)}" for f, _, _ in found)
    advice = "; ".join(_way_out_sentence(f.column, ways, name_of) for f, _, ways in found)
    scope = " " + scope_clause if any(ways for _, _, ways in found) else ""
    return f"The app cannot YET follow {named} to the end ({'; '.join(details)}), so the drop is not written. Suggestion: {advice}.{scope}"


def place_of_steps_path(raw: Any, steps_path: str) -> Optional[str]:
    """`DropGate.place_of_steps_path` for one call."""
    return DropGate(raw).place_of_steps_path(steps_path)
