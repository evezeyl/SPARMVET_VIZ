"""The controller of the BLUEPRINT screen, without Shiny (slice BP-S18; design BLUEPRINT.md sections 2, 2.5, 3, 5, 8).

One `ScreenModel` holds one open draft session (`DraftSession`) with its check service and its preview service. It answers what the screen shows (the tree of the
recipe, the steps of a tier, the input fields of a table, the form of an element, the check line, the problems, the text of the recipe files, the preview of a place) and
makes each change the user asks for as ONE edit of the session (one undo): add, edit, move and delete a step; change the type of an input field, delete it, propose the
fields of a table that has none; set a value of an element; replace the text of a file (only with the flag of the settings); upload a data file for a table; undo and redo.

Rules kept here, none of them new:
- the model decides no rule: the actions of a place are `utils.recipe_forms.place_actions` (the checker's own rule), the forms are `utils.recipe_forms`, every change is judged
  by the checker and shown as information, never as a block (D-0009); only a change that cannot be placed so that the file reads as intended is refused (nothing is written);
- an edit of a shared file is NOT applied silently: `Shared` is returned with the places, and the screen asks (design 8.2, "Shared file");
- the words are those of design section 8.2 as they are (D-1367);
- "Add a table from a data file" (`add_table`, D-1381) is ONE edit: the schema and the listing of its data file; the copied bytes are not part of undo;
- a data file the user uploads is copied into the session (`recipe/data/`, by SHA-256) and listed in the example-data file; it is not part of undo (told in the words below).

# @deps
# provides: class:ScreenModel, class:Selection, class:TreeNode, class:Shared, class:Refused, class:Done, class:DeleteQuestion, method:ScreenModel.rename_place, method:ScreenModel.delete_place, method:ScreenModel.delete_question, method:ScreenModel.rename_readers, function:build_step, method:ScreenModel.alert_lines (the Alerts lines with the key of their place, D-1407)
# consumes: app/blueprint/form_model.py, app/blueprint/scaffold.py, app/blueprint/settings.py, app/blueprint/export_service.py, app/blueprint/check_service.py, app/blueprint/preview_service.py, app/blueprint/draft_reader.py, app/shared/catalogues.py, libs/blueprint_arch/src/blueprint_arch/draft_session.py, libs/utils/src/utils/recipe_edit.py, libs/utils/src/utils/recipe_forms.py, libs/utils/src/utils/recipe_tiers.py, libs/utils/src/utils/recipe_branch.py, libs/utils/src/utils/field_suggest.py, libs/utils/src/utils/example_data.py
# consumed_by: app/blueprint/screen.py, app/blueprint/map_panel.py, app/blueprint/new_recipe_flow.py, app/tests/test_blueprint_screen_model.py, app/tests/test_blueprint_add_table.py, app/tests/test_blueprint_one_table_branch.py
# doc: .claude/design/spaces/BLUEPRINT.md (sections 2, 2.5, 3, 5, 8, 14.2; the marks of D-1405)
# note: TreeNode.problems counts errors (severity E), TreeNode.infos the advices (severity A); consumed by map_panel.problem_places and screen.tree_view
# @end_deps
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from dataclasses import dataclass, field, replace
from pathlib import Path
import copy
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple, Union

import yaml

from datetime import date

from app.blueprint import words
from app.blueprint.open_forms import CHANGED_MEANWHILE, is_there, mark, value_at
from app.blueprint.check_service import BuildReport, CheckService, HomeVerdict
from app.blueprint.complete_run import RunLine, RunReport, no_data_report, refused_report, report_of, with_data_problems
from app.blueprint.draft_reader import DraftTableReader
from app.blueprint.form_text import (Control, coerce_param, element_control, format_yaml, palette_control, param_control, param_value, parse_lines, parse_list,
                                     untouched)
from app.blueprint.export_service import Exported, Refused as ExportRefused, export_for_home
from app.blueprint.form_model import KEYS_WITH_A_PART, FormParts, Part, Row, element_value, problem_line, problem_texts
from app.blueprint import join_ids
from app.blueprint.preview_service import (APP_FAULT, COUNT_ROWS_LIMIT, MACHINE_FAULT, Drawn, Place, Preview, PreviewFailed, PreviewService, StepRows,
                                           marker_columns)
from app.blueprint.scaffold import KIND_ADDITIONAL, KIND_DATA, KIND_METADATA, ScaffoldRefused, TableChoice, table_schema
from app.blueprint.settings import BlueprintSettings
from app.shared.file_check import name_refusal
from app.shared.catalogues import checker_catalogs
from app.shared.engines import PlotEngines
from app.shared.failure_kind import MACHINE, RECIPE
from blueprint_arch.draft_session import DATA_DIR, DraftSession
from app.shared.build import schemas_of
from utils import action_names, join_keys, recipe_branch, recipe_tiers
from utils.entity_words import entity_words
from utils.recipe_graph import build_graph
from utils.column_notes import column_notes
from utils.fix_text import with_fix
from utils.id_completion import added_line_words, declared_id_columns
from utils.step_texts import COLUMN_TEXTS, HEADING, SENTENCE, STEP_WORD_KEYS
from utils.example_data import example_data_text, read_example_data
from utils.field_suggest import columns_not_imported, not_imported_sentence, read_text_table
from utils.polars_types import text_dtype_names
from utils.portable_names import id_problem
from utils.recipe_guide import guide_name
from utils.recipe_edit import (AddFile, AddKey, Compound, EditRefused, InsertItem, MoveItem, RemoveItem, RemoveKey, ReplaceFile, SetValue, SharedFragment, SplitInclude,
                               delete_field, prefill_input_fields, same_recipe, set_field_format, set_field_scale, set_field_type)
from utils.recipe_check import actions_at, spec
from utils.recipe_forms import Form, choices, form_of, place_actions, place_engine, step_form
from utils.recipe_uses import RIGHT_TABLE_PARAMS, RecipeUses, whole_table_actions
from utils.step_words import Known
from viz_factory.label_pairing import gives_names

TIERS_OF = {"schema": ("tier1",), "join": ("tier1",), **{holder: (tier,) for holder, tier in recipe_tiers.TIER_OF_HOLDER.items()}}
NAMED_HOLDERS = tuple(recipe_tiers.TIER_OF_HOLDER)
SECTIONS = ("data_schemas", "additional_datasets_schemas")
DATA_LEFT_OUT = "This recipe was run completely with example data that is not included."     # offered for the guide, never written (item 696, D-1663)
KINDS_EDITED_IN_A_FORM = ("text", "long_text", "bool", "whole_number", "choice", "text_list", "line_list")

ADVICE_NOTE = "Correct it, or explain it in the guide of the recipe: users of HOME do not see this advice."      # PROVISIONAL words
STEP_MARK = "#step:"      # ends the key of an Alerts line about one step (item 660)

# -- what the model answers ---------------------------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Selection:
    """What the user chose in the tree. `kind`: top, info, entity, defaults, table, fields, join, group, plot or tier. `element`: the element of the specification the form is
    made from (None for `fields`, which has its own view). `path`: the path of the element in the resolved recipe (the path of an edit). `tier`: the key of the tier of a `tier`
    selection. `holder`: for a tier, `schema` or `join` (tier 1), or `named_t2` / `named_t3` (a named place, `path` ends at the place and `element` is the same word); `ident`: the id of the table, join, group,
    plot or named place. `there`: whether the part was written in the recipe when it was chosen (False only for plot defaults not written yet)."""
    key: str
    kind: str
    label: str
    element: Optional[str]
    path: Tuple[Any, ...]
    ident: Optional[str] = None
    holder: Optional[str] = None
    tier: Optional[str] = None
    there: bool = True

    @property
    def place(self) -> Optional[Tuple[str, str, str]]:
        """`(element, id, tier)` as `utils.recipe_forms.place_actions` wants it; None for a selection that has no steps."""
        if self.kind != "tier":
            return None
        return (self.holder, self.ident, self.tier)

    @property
    def steps_path(self) -> Tuple[Any, ...]:
        """Where the steps are written: tier 1 is `<table>.tier1.steps`; a named place holds its steps itself (`<table>.tier2.<id>.steps`), so its path already ends at the place."""
        if self.holder in NAMED_HOLDERS:
            return self.path + ("steps",)
        return self.path + (self.tier, "steps")


@dataclass(frozen=True)
class TreeNode:
    """One line of the recipe tree. `problems`: how many problems of the check sit at or below this node's path. `note`: a few words after the label (the number of steps)."""
    key: str
    label: str
    depth: int
    kind: str
    problems: int = 0
    note: str = ""
    infos: int = 0


@dataclass(frozen=True)
class Done:
    """A change was made (one undo). `what`: the plain sentence; `notes`: sentences for the user that came with it."""
    what: str
    notes: Tuple[str, ...] = ()


@dataclass(frozen=True)
class Refused:
    """The change was not made (nothing was written); `text` says why in plain words."""
    text: str


@dataclass(frozen=True)
class Shared:
    """The file the change would write is read at more than one place; `places` names them (plain words), `file` is its name, `own_copy_for` the place that could get its
    own copy first (a path of the recipe), `new_file` the name that copy would get. The screen asks which (design 8.2, "Shared file")."""
    file: str
    places: Tuple[str, ...]
    own_copy_for: Optional[Tuple[Any, ...]]
    new_file: str
    text: str


@dataclass(frozen=True)
class DeleteQuestion:
    """What the screen asks before a named place is deleted. `readers`: the places that read it (plain words, one each). `text`: the question in plain words. `can_rewire`: whether the answer "delete it and
    let them read what it read" is offered (`rewire_label` is that answer's button); it is offered whenever something reads the place. `breaks`: what the recipe check would report after the delete
    (a warning, never a refusal: Eve item 297, 2026-12-21). With no reader the only answer is the plain delete."""
    readers: Tuple[str, ...]
    text: str
    can_rewire: bool
    rewire_label: str = ""
    breaks: Tuple[str, ...] = ()


Result = Union[Done, Refused, Shared]


def dotted(path: Sequence[Any]) -> str:
    """The path in the form the checker prints it: `data_schemas.Summary.tier1.steps[3]`, steps counted from 1 (`utils.recipe_check.Problem.path`)."""
    out = ""
    for part in path:
        if isinstance(part, int) and not isinstance(part, bool):
            out += f"[{part + 1}]"
        else:
            out += f".{part}" if out else str(part)
    return out


def _plural(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


# -- the form values -> the value of a step -------------------------------------------------------------------------------------------------------------------

def build_step(action: str, values: Dict[str, Any], *, comment: str = "", heading: str = "", sentence: str = "", params: Dict[str, dict]) -> dict:
    """The step `{action: ..., <parameter>: ...}` from what the form holds. `params`: the registry entry's parameters (`catalogs['actions'][action]['params']`); `values` maps a
    parameter to its text or list. A parameter with nothing written is left out; so is an empty comment, heading or sentence."""
    step: Dict[str, Any] = {"action": action}
    for key, definition in params.items():
        got = coerce_param(definition.get("widget", "string"), bool(definition.get("multi")), values.get(key))
        if got is not None:
            step[key] = got
    if comment and comment.strip():
        step["comment"] = comment.strip()
    for key, text in ((HEADING, heading), (SENTENCE, sentence)):
        if text and text.strip():
            step[key] = text.strip()
    return step


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# -- the model ----------------------------------------------------------------------------------------------------------------------------------------------

# the keys of a step that are words for the maker or the reader and no argument of its action
NOTE_KEYS = ("comment",) + STEP_WORD_KEYS      # the words of a step for the reader; the last holds {column: explanation}

_KIND_WORDS = {KIND_DATA: "a data table", KIND_ADDITIONAL: "additional data", KIND_METADATA: "the metadata"}


# the order of the sections of a recipe as the scaffold writes them: data_schemas, metadata_schema, additional_datasets_schemas, joins, analysis_groups
_AFTER_ADDITIONAL = ("joins", "analysis_groups")
_AFTER_METADATA = ("additional_datasets_schemas",) + _AFTER_ADDITIONAL


def _section_before(raw: dict, followers: tuple) -> Optional[str]:
    """The first key of the recipe that comes after the new section in the scaffold's order (the new section is written just before it), None when the recipe has none."""
    return next((k for k in raw if k in followers), None)


def _time_and_size(path: Path) -> Tuple[Optional[int], Optional[int]]:
    """When the file was written and its size; (None, None) when it is not there."""
    try:
        stat = os.stat(path)
    except OSError:
        return None, None
    return stat.st_mtime_ns, stat.st_size


def added_lines_words(added: Optional[int], rows: int) -> str:
    """What a join line says about the lines the completion of the ids added: they are no match between the files (`added` None: the number is not known).
    PROVISIONAL words."""
    marked = f'("{added_line_words()}")'
    if added is None:
        return f"The count may include lines added for ids that a table lacks {marked}: those are not matches between the files."
    return (f"{added} of the {rows} {'line' if rows == 1 else 'lines'} {'holds' if added == 1 else 'hold'} a line added for an id that a table lacks {marked}: "
            f"not a match between the files.")


def step_count_lines(counts: StepRows) -> list:
    """The rows at each step of a tier, one sentence a step. A join step says how many lines became how many (D-1811, numbers only; words PROVISIONAL); a count
    that is not known is not said."""
    before, out = counts.start, []
    for number, action, rows in counts.rows:
        if number:
            said = f"Step {number} ({action}): "
            if action in action_names.TIER1_ONLY and before is not None:      # the joins
                said += f"{before} {'line' if before == 1 else 'lines'} became {rows} at this join."
                if number in counts.added:
                    said += " " + added_lines_words(counts.added[number], rows)
            elif before is not None and before >= rows:
                said += f"{before} rows before, {rows} after ({before - rows} removed)."
            else:
                said += f"{rows} rows after."
            out.append(said)
        before = rows
    return out


class ScreenModel(FormParts):
    """The screen's view of one open draft session."""

    def __init__(self, session: DraftSession, settings: BlueprintSettings) -> None:
        self.session = session
        self.settings = settings
        self.check = CheckService(name_check=settings.name_check, data_folders=session.data_folders)
        self.preview_service = PreviewService(session, plot_engines=settings.plot_engines)
        self.reader = DraftTableReader(session.recipe_file, session.data_folders)
        self.catalogs = checker_catalogs()
        self._cache: Dict[str, tuple] = {}
        self._join_counts: Dict[tuple, join_ids.KeyCounts] = {}      # the last counts of matching ids, by what they were counted over
        self._run: Optional[tuple] = None         # (stamp, the report of the complete run): only when the maker asked ("See why", Export for HOME)

    # -- reading the draft ---------------------------------------------------------------------------------------------------------------------------------
    def raw(self) -> Optional[dict]:
        return self.session.recipe()[0]

    def read_problems(self) -> list:
        return list(self.session.recipe()[1])

    def _stamp(self) -> tuple:
        """What identifies the files of the draft as they are now (name, time, size of every text file of the recipe's folder and of its guide, and of every data file the
        example-data file names, there or not): the checks are kept until it changes, so a redraw of the screen does not run them again, and a changed data file is checked again."""
        folder = self.session.recipe_folder
        found = []
        guide = guide_name(self.session.recipe_id)      # read again from outside (the tab Guide): the list of old sentences follows
        for path in folder.rglob("*"):
            if path.is_file() and (path.suffix in (".yaml", ".yml") or path.name == guide):
                stat = path.stat()
                found.append((path.relative_to(folder).as_posix(), stat.st_mtime_ns, stat.st_size))
        for entry in DraftTableReader(self.session.recipe_file, self.session.data_folders).entries().values():
            if entry.path is not None:
                found.append((str(entry.path), *_time_and_size(entry.path)))
        return tuple(sorted(found, key=str))

    def _kept(self, name: str, make):
        stamp = self._stamp()
        held = self._cache.get(name)
        if held is not None and held[0] == stamp:
            return held[1]
        value = make()
        self._cache[name] = (stamp, value)
        return value

    def report(self) -> BuildReport:
        """The check of the draft as it reads now (the build profile, information only)."""
        return self._kept("report", lambda: self.check.build_check(self.session.recipe_file))

    def check_line(self) -> str:
        """Design 8.2, "Check line": '2 errors, 3 warnings. You can keep building. HOME would refuse this recipe.' The last sentence is the verdict of HOME's gate on the
        draft (asked here with the data check left out, which is on request)."""
        report = self.report()
        line = report.line
        return line

    def check_sentence(self) -> str:
        """Design 8.2, "Check line": '2 errors, 3 warnings. You can keep building. HOME would refuse this recipe.' (building is never blocked, D-0009)."""
        report = self.report()
        refused = self.home_says().refused
        tail = "HOME would refuse this recipe." if refused else "HOME would open this recipe."
        return f"{report.line}. You can keep building. {tail}" if report.findings else f"{report.line}. {tail}"

    def alert_lines(self) -> List[Tuple[str, str, str]]:
        """The lines of BLUEPRINT's Alerts panel for the findings of the check: (text, type, key). `key` is the tree key of the place that fixes the problem (D-1407), "" when the check gave
        no place (the line then stays plain text). Errors and advices both count (D-1405). With any advice, one line at the end says that HOME does not show it."""
        lines = []
        for f in self.report().findings:
            kind = "error" if f.severity == "error" else "warning"
            lines.append((f"BLUEPRINT, {kind}: {f.text()}", kind, self.alert_key(f.node) if f.node is not None else ""))
        if any(f.severity != "error" for f in self.report().findings):
            lines.append((f"BLUEPRINT: {ADVICE_NOTE}", "warning", ""))
        return lines

    def alert_key(self, node: Any) -> str:
        """The key an Alerts line carries: that of the place; for a problem of a step of a tier also the step, so that the line opens its form (item 660)."""
        key, path = self.key_of_node(node), tuple(getattr(node, "path", ()) or ())
        step = self._at(self.raw(), path) if key.startswith("tier:") and getattr(node, "element", "") == "step" and path and isinstance(path[-1], int) else None
        if isinstance(step, dict) and step.get("action") in (self.catalogs.get("actions") or {}):      # an action with no form: the place only
            return f"{key}{STEP_MARK}{path[-1]}"
        return key

    def key_of_node(self, node: Any) -> str:
        """The tree key of the form node a finding opens (`problem_form.FormNode`): the nearest element of the tree at or above its path."""
        path = tuple(getattr(node, "path", ()) or ())
        return self.key_of_path(path)

    def key_of_path(self, path: Sequence[Any]) -> str:
        raw = self.raw() or {}
        keys = {n.key for n in self.tree()}
        if not path:
            return "top"
        head = path[0]
        if head in SECTIONS and len(path) >= 2 and f"table:{path[1]}" in keys:
            ident = path[1]
            if len(path) >= 3 and path[2] == "input_fields":
                return f"fields:{ident}"
            return self._owner_key("schema", ident, path[2:], keys)
        if head == recipe_tiers.METADATA_SCHEMA and f"table:{recipe_tiers.METADATA_SCHEMA}" in keys:
            if len(path) >= 2 and path[1] == "input_fields":
                return f"fields:{recipe_tiers.METADATA_SCHEMA}"
            return self._owner_key("schema", recipe_tiers.METADATA_SCHEMA, path[1:], keys)
        if head == "joins" and len(path) >= 2 and f"join:{path[1]}" in keys:
            return self._owner_key("join", path[1], path[2:], keys)
        if head == "analysis_groups" and len(path) >= 2:
            if len(path) >= 4 and path[2] == "plots" and f"plot:{path[3]}" in keys:
                return f"plot:{path[3]}"
            if f"group:{path[1]}" in keys:
                return f"group:{path[1]}"
        if head == "info" and "info" in keys:
            return "info"
        if head == "entity" and "entity" in keys:
            return "entity"
        if head == "plot_defaults" and "defaults" in keys:
            return "defaults"
        return "top"

    @staticmethod
    def _owner_key(holder: str, ident: str, rest: Sequence[Any], keys: set) -> str:
        """The key of the node a path below a table or a joined table belongs to: tier 1, a named place when the path names one (`tier2.<id>`, `tier3.<id>`) and the tree has it, else the table or join."""
        node = f"table:{ident}" if holder == "schema" else f"join:{ident}"
        if rest and rest[0] == "tier1":
            return f"tier:{holder}:{ident}:tier1"
        if len(rest) >= 2 and rest[0] in ("tier2", "tier3") and isinstance(rest[1], str):
            named = f"tier:named_t{rest[0][-1]}:{rest[1]}:{rest[0]}"
            if named in keys:
                return named
        return node

    def home_says(self) -> HomeVerdict:
        return self._kept("home", lambda: self.check.home_would_say(self.session.recipe_file))

    def metadata_id_lines(self) -> Tuple[str, ...]:
        """The sentences about ids of the example data that are not in the metadata, for "What HOME would say"; none when HOME would refuse the recipe."""
        if self.home_says().refused:
            return ()
        return self._kept("ids", lambda: self.check.metadata_id_lines(self.session.recipe_file))

    def missing_data(self) -> Dict[str, str]:
        """{table: why} for the tables read from a file (data, look-up and metadata) with no usable example data (item 670): nothing listed, or the listed file is
        refused or not there."""
        raw = self.raw() or {}
        tables = [name for section in recipe_tiers.SCHEMA_SECTIONS for name in (raw.get(section) or {})]
        if raw.get(recipe_tiers.METADATA_SCHEMA) is not None:
            tables.append(recipe_tiers.METADATA_SCHEMA)
        entries = DraftTableReader(self.session.recipe_file, self.session.data_folders).entries()
        out: Dict[str, str] = {}
        for table in tables:
            entry = entries.get(table)
            if entry is None:
                out[table] = "no data file is listed for it."
            elif not entry.usable:
                named = "" if entry.text in entry.problem else f"the listed file '{entry.text}': "
                out[table] = f"{named}{entry.problem}."
        return out

    def run_complete(self, progress: Optional[Callable[[int, int, int, int], None]] = None) -> RunReport:
        """Every table built and every figure drawn, as HOME does when it opens a recipe. Run once for one state of the recipe and data (a run stopped by the machine
        or the app is run again). Not tried when HOME would not get that far: refused, a table with no data, data it cannot read."""
        self.session.reread()      # another window may have written the draft
        stamp = self._stamp()
        if self._run is not None and self._run[0] == stamp and not self._run[1].stopped:
            return self._run[1]
        verdict = self.home_says()
        missing = self.missing_data()
        if verdict.refused:
            report = refused_report("HOME would refuse the recipe.")
        elif missing:
            report = no_data_report([RunLine(f"Table {t}: {why}", self._key_of_table(t, 1)) for t, why in missing.items()], test_lab_offered=self.settings.test_lab_offered)
        else:
            # the run is made also when HOME's data check finds a fault: the run names the table and the step, which the check's sentence does not
            report = report_of(self.preview_service.opening(progress), self._key_of_failure)
            if verdict.data_problems:
                report = with_data_problems(report, [(p.table or "", RunLine(f"Table {p.table}: {p.text()}" if p.table else p.text(),
                                                                              self._key_of_table(p.table, 1) if p.table else "")) for p in verdict.data_problems])
        self._run = (stamp, report)
        return report

    def run_report(self) -> Optional[RunReport]:
        """The report of the recipe as it is now; None when it was not run."""
        return self._run[1] if self._run is not None and self._run[0] == self._stamp() else None

    def _key_of_table(self, table: str, tier: int, ident: Optional[str] = None) -> str:
        """The tree key of the tier 1 of a table or joined table, or of its named place `ident`."""
        raw = self.raw() or {}
        if table in (raw.get("joins") or {}):
            path: Tuple[Any, ...] = ("joins", table)
        elif table == recipe_tiers.METADATA_SCHEMA:
            path = (recipe_tiers.METADATA_SCHEMA,)
        else:
            section = next((s for s in recipe_tiers.SCHEMA_SECTIONS if table in (raw.get(s) or {})), "data_schemas")
            path = (section, table)
        return self.key_of_path((*path, "tier1") if tier == 1 else (*path, f"tier{tier}", ident))

    def _key_of_failure(self, failure) -> str:
        if failure.kind == "plot":
            return self.key_of_path(("analysis_groups", next((g for g, body in ((self.raw() or {}).get("analysis_groups") or {}).items()
                                                            if failure.ident in ((body or {}).get("plots") or {})), ""), "plots", failure.ident))
        key = self._key_of_table(failure.target, failure.tier, failure.ident)
        return f"{key}{STEP_MARK}{failure.step - 1}" if failure.step and key.startswith("tier:") else key

    def check_opening(self, progress: Optional[Callable[[int, int, int, int], None]] = None) -> None:
        """The complete run, asked by "See why"."""
        self.run_complete(progress)

    def opening_words(self) -> Tuple[str, Tuple[str, ...]]:
        """(sentence, one line per problem) about the figures, for "What HOME would say". Words PROVISIONAL."""
        verdict = self.home_says()
        report = self.run_report()
        if verdict.refused:
            return "The figures were not drawn: HOME would not get that far.", ()
        if report is None:
            if verdict.data_problems or self.missing_data():
                return "The figures were not drawn: HOME would not get that far.", ()
            return "The figures of the recipe as it is now are not checked. Click 'See why' to close this and again to check them.", ()
        lines = tuple(line.text for line in report.lines)
        if report.stopped or not report.complete and not report.lines:
            return report.summary, lines
        if report.complete:
            return f"{report.summary} Its tables were built and its figures drawn as HOME does when it opens a recipe: no problem.", lines
        n = len(lines)
        return (f"{report.summary} HOME would report {n} problem{'s' if n != 1 else ''}. "
                "The recipe or the data file can be wrong."), lines

    # -- the tree ------------------------------------------------------------------------------------------------------------------------------------------
    def _problem_counts(self, severity: str = "error") -> Dict[str, int]:
        """Findings per path of one severity: "error" (a problem, mark "!") or "warning" (an advice, mark "i"; D-1405)."""
        counts: Dict[str, int] = {}
        for finding in self.report().findings:
            if finding.severity == severity:
                counts[finding.path] = counts.get(finding.path, 0) + 1
        return counts

    def _below(self, counts: Dict[str, int], prefix: str) -> int:
        return sum(n for path, n in counts.items() if path == prefix or path.startswith(prefix + ".") or path.startswith(prefix + "["))

    def tree(self) -> List[TreeNode]:
        """The elements of the recipe as the specification lists them; under each table "Fields" and "Tier 1", under each join "Tier 1", and under each of them its named T2
        places, each with the named T3 places that read it. A plot has no steps of its own (F06): it has no tier node. A named place is made from the end of a tier
        (design 3, D-1450); an empty tier 1 is a node too: it is where the first tier 1 step can be added."""
        raw = self.raw()
        if not isinstance(raw, dict):
            return []
        errors = self._tree_nodes(raw, self._problem_counts("error"))
        advices = {n.key: n.problems for n in self._tree_nodes(raw, self._problem_counts("warning"))}
        return [replace(n, infos=advices.get(n.key, 0)) for n in errors]

    def _tree_nodes(self, raw: dict, counts: Dict[str, int]) -> List[TreeNode]:
        nodes: List[TreeNode] = [TreeNode("top", f"Recipe {raw.get('id', self.session.recipe_id)}", 0, "top", self._below(counts, "id") + self._below(counts, "data_engine")
                                          + self._below(counts, "plot_engine")),
                                 TreeNode("info", "Info card", 1, "info", self._below(counts, "info"))]
        nodes.append(TreeNode("entity", "Entity", 1, "entity", self._below(counts, "entity"), "" if isinstance(raw.get("entity"), dict) else "not written"))
        nodes.append(TreeNode("h:tables", "Tables", 1, "heading"))
        for section, body in self._table_items(raw):
            path = dotted(section)
            ident = section[-1]
            nodes.append(TreeNode(f"table:{ident}", ident, 2, "table", self._below(counts, path)))
            fields = body.get("input_fields") if isinstance(body, dict) else None
            nodes.append(TreeNode(f"fields:{ident}", "Fields", 3, "fields", self._below(counts, path + ".input_fields"),
                                  _plural(len(fields), "column", "columns") if isinstance(fields, dict) else "none yet"))
            steps = recipe_tiers.step_list(body, "tier1")
            nodes.append(TreeNode(f"tier:schema:{ident}:tier1", "Tier 1", 3, "tier", self._below(counts, path + ".tier1"),
                                  _plural(len(steps), "step", "steps") if steps else "empty"))
            nodes.extend(self._named_nodes(raw, counts, ident, path))
        joins = raw.get("joins")
        nodes.append(TreeNode("h:joins", "Joins", 1, "heading"))
        for ident, body in (joins.items() if isinstance(joins, dict) else []):
            path = f"joins.{ident}"
            nodes.append(TreeNode(f"join:{ident}", ident, 2, "join", self._below(counts, path)))
            steps = recipe_tiers.step_list(body, "tier1")
            nodes.append(TreeNode(f"tier:join:{ident}:tier1", "Tier 1", 3, "tier", self._below(counts, path + ".tier1"),
                                  _plural(len(steps), "step", "steps") if steps else "empty"))
            nodes.extend(self._named_nodes(raw, counts, ident, path))
        nodes.append(TreeNode("h:plots", "Groups and plots", 1, "heading"))
        groups = raw.get("analysis_groups")
        for gid, group in (groups.items() if isinstance(groups, dict) else []):
            nodes.append(TreeNode(f"group:{gid}", str((group or {}).get("ui_label") or gid) if isinstance(group, dict) else str(gid), 2, "group",
                                  self._below(counts, f"analysis_groups.{gid}") - sum(self._below(counts, f"analysis_groups.{gid}.plots.{p}")
                                                                                       for p in ((group or {}).get("plots") or {}) if isinstance(group, dict))))
            plots = group.get("plots") if isinstance(group, dict) else None
            for pid, plot in (plots.items() if isinstance(plots, dict) else []):
                path = f"analysis_groups.{gid}.plots.{pid}"
                nodes.append(TreeNode(f"plot:{pid}", pid, 3, "plot", self._below(counts, path)))
        nodes.append(TreeNode("defaults", "Plot defaults", 1, "defaults", self._below(counts, "plot_defaults"), "" if isinstance(raw.get("plot_defaults"), dict) else "not written"))
        return nodes

    def _named_nodes(self, raw: dict, counts: Dict[str, int], owner_id: str, owner_path: str) -> List[TreeNode]:
        """The named T2 places written in table or join `owner_id`, each followed by the named T3 places that read it (a named T3 whose `from:` is no named T2 of this owner
        comes last, so it is still in the tree and its problem can be opened)."""
        index = recipe_tiers.named_place_index(raw)
        mine = {pid: (tier, place) for pid, (tier, table, place) in index.items() if table == owner_id}

        def node(pid: str, tier: str, place: dict, depth: int) -> TreeNode:
            steps = recipe_tiers.place_steps(raw, pid)
            return TreeNode(f"tier:named_t{tier[-1]}:{pid}:{tier}", str(place.get("ui_label") or pid), depth, "tier",
                            self._below(counts, f"{owner_path}.{tier}.{pid}"), _plural(len(steps), "step", "steps") if steps else "empty")

        found: List[TreeNode] = []
        shown: set = set()
        for pid, (tier, place) in mine.items():
            if tier != "tier2":
                continue
            found.append(node(pid, tier, place, 3))
            for qid, (qtier, qplace) in mine.items():
                if qtier == "tier3" and qplace.get("from") == pid:
                    found.append(node(qid, qtier, qplace, 4))
                    shown.add(qid)
        for qid, (qtier, qplace) in mine.items():
            if qtier == "tier3" and qid not in shown:
                found.append(node(qid, qtier, qplace, 3))
        return found

    @staticmethod
    def _table_items(raw: dict) -> List[Tuple[Tuple[str, ...], Any]]:
        found: List[Tuple[Tuple[str, ...], Any]] = []
        for section in SECTIONS:
            body = raw.get(section)
            for ident, table in (body.items() if isinstance(body, dict) else []):
                found.append(((section, ident), table))
        if isinstance(raw.get(recipe_tiers.METADATA_SCHEMA), dict):
            found.append(((recipe_tiers.METADATA_SCHEMA,), raw[recipe_tiers.METADATA_SCHEMA]))
        return found

    def first_key(self) -> str:
        """The node chosen when a session opens: tier 1 of the first table, else the info card."""
        for node in self.tree():
            if node.kind == "tier":
                return node.key
        return "info"

    def selection(self, key: str) -> Optional[Selection]:
        """The selection a key of the tree stands for, or None when the recipe has no such node (it was deleted, or the key is old)."""
        raw = self.raw()
        if not isinstance(raw, dict) or not isinstance(key, str):
            return None
        head, _, rest = key.partition(":")
        if head == "top":
            return Selection(key, "top", f"Recipe {raw.get('id', '')}", "top", ())
        if head == "info":
            return Selection(key, "info", "Info card", "info", ("info",))
        if head == "entity":
            return Selection(key, "entity", "Entity", "entity", ("entity",))
        if head == "defaults":
            return Selection(key, "defaults", "Plot defaults", "plot_defaults", ("plot_defaults",), there=is_there(raw, ("plot_defaults",)))
        if head in ("table", "fields"):
            for path, _body in self._table_items(raw):
                if path[-1] == rest:
                    label = rest if head == "table" else f"Fields of table {rest}"
                    return Selection(key, head, label, "schema" if head == "table" else None, path, rest, "schema")
            return None
        if head == "join":
            joins = raw.get("joins")
            if isinstance(joins, dict) and rest in joins:
                return Selection(key, "join", f"Join {rest}", "join", ("joins", rest), rest, "join")
            return None
        if head == "group":
            groups = raw.get("analysis_groups")
            if isinstance(groups, dict) and rest in groups:
                return Selection(key, "group", f"Group {rest}", "group", ("analysis_groups", rest), rest)
            return None
        if head == "plot":
            try:
                path = recipe_branch.plot_path(raw, rest)
            except EditRefused:
                return None
            return Selection(key, "plot", f"Plot {rest}", "plot", tuple(path), rest, "plot")
        if head == "tier":
            holder, _, more = rest.partition(":")
            ident, _, tier = more.rpartition(":")
            if holder not in TIERS_OF or tier not in TIERS_OF[holder]:
                return None
            if holder in NAMED_HOLDERS:
                found_place = recipe_tiers.named_place_index(raw).get(ident)
                if found_place is None or found_place[0] != tier:
                    return None
                owner = self._owner_path(raw, found_place[1])
                if owner is None:
                    return None
                return Selection(key, "tier", f"Named T{tier[-1]} {ident}", holder, owner + (tier, ident), ident, holder, tier)
            if holder == "join":
                joins = raw.get("joins")
                if not (isinstance(joins, dict) and ident in joins):
                    return None
                path, words = ("joins", ident), f"Tier 1 of join {ident}"
            else:
                found = [p for p, _b in self._table_items(raw) if p[-1] == ident]
                if not found:
                    return None
                path, words = found[0], f"Tier 1 of table {ident}"
            return Selection(key, "tier", words, None, tuple(path), ident, holder, tier)
        return None

    def _owner_path(self, raw: dict, owner_id: str) -> Optional[Tuple[Any, ...]]:
        """The path of the table or the joined table a named place is written in (a join is looked for after the tables, as the index lists them)."""
        for path, _body in self._table_items(raw):
            if path[-1] == owner_id:
                return tuple(path)
        joins = raw.get("joins")
        if isinstance(joins, dict) and owner_id in joins:
            return ("joins", owner_id)
        return None

    # -- the steps of a tier -------------------------------------------------------------------------------------------------------------------------------
    def column_notes_at(self, node_id: str, *, sel: Optional[Selection] = None, after: Optional[int] = None) -> Dict[str, List[str]]:
        """{column: the lines of its explanation} at a place of the draft (items 645, 649). With `after`, the place `sel` is read as it is after that many steps, as the preview shows it."""
        raw = self.raw()
        if raw is None:
            return {}
        if after is not None and sel is not None:
            raw = copy.deepcopy(raw)
            steps = self._at(raw, sel.steps_path)
            if isinstance(steps, list):
                del steps[after:]
        return column_notes(raw).get(node_id, {})

    def steps(self, sel: Selection) -> List[dict]:
        raw = self.raw()
        body = self._at(raw, sel.path)
        if sel.kind != "tier":
            return []
        held = recipe_tiers.place_steps(raw, sel.ident) if sel.holder in NAMED_HOLDERS else recipe_tiers.step_list(body, sel.tier)
        return [s for s in held if isinstance(s, dict)]

    @staticmethod
    def _at(raw: Any, path: Sequence[Any]) -> Any:
        value = raw
        for part in path:
            try:
                value = value[part]
            except (KeyError, IndexError, TypeError):
                return None
        return value

    def actions_here(self, sel: Selection) -> Tuple[str, ...]:
        """The actions the checker accepts at this tier (`utils.recipe_forms.place_actions`: one rule with the checker)."""
        return place_actions(self.raw(), sel.place, self.catalogs)

    def action_label(self, action: str) -> str:
        entry = (self.catalogs.get("actions") or {}).get(action) or {}
        return f"{action}: {entry.get('summary') or entry.get('label') or ''}".rstrip(": ")

    def step_form_of(self, sel: Selection, action: str, step: Optional[dict] = None, index: Optional[int] = None) -> Form:
        """The form of a step; `index`: the place in the list of the step it changes, so that its boxes show what the check says about it."""
        problems = tuple(self.report_problems()) if index is not None else ()
        path = "" if index is None else dotted((*sel.steps_path, index))
        return step_form(action, step, catalogs=self.catalogs, path=path, problems=problems)

    def whole_step_problems(self, sel: Selection, action: str, index: Optional[int]) -> Tuple[str, ...]:
        """What the check says about step `index` that no box of its form shows (a problem of the step as a whole, or of a key that has no box), in the words of the list of problems.
        Empty for a new step and for the form of another action than the one written."""
        form, existing, controls = self.step_controls(sel, action, index)
        if existing is None:
            return ()
        path = dotted((*sel.steps_path, index))
        at_boxes = {problem for f in form.fields if f.key in controls for problem in f.problems}
        return tuple(problem_line(p, with_fix(f"[{p.code}] {p.message}", p.fix)) for p in self.report_problems()
                     if (p.path == path or p.path.startswith((path + ".", path + "["))) and p not in at_boxes)

    def report_problems(self):
        """The problems of the check as `utils.recipe_check.Problem` objects, for the forms (a finding is the screen's view of the same)."""
        from utils.recipe_check import check_recipe
        from app.shared.gate import graph_of
        raw = self.raw()
        if raw is None:
            return []
        return self._kept("problems", lambda: list(check_recipe(raw, "build", file_stem=self.session.recipe_file.stem, catalogs=self.catalogs, graph=graph_of(raw),
                                                                home_gate=False).problems))

    def columns_here(self, sel: Selection) -> Tuple[str, ...]:
        """The columns of the table at the end of the tier as it is now (the preview's when it can be built, else none): the choice of a column of a new step."""
        if sel.kind != "tier":
            return ()
        shown = self.preview(sel)
        if isinstance(shown, Preview):
            return tuple(name for name, _ in shown.columns)
        if isinstance(shown, PreviewFailed) and shown.before is not None:
            return tuple(name for name, _ in shown.before.columns)
        return ()

    def _declared(self) -> RecipeUses:
        return self._kept("uses", lambda: RecipeUses(self.raw(), whole_table_actions(self.catalogs.get("actions") or {})))

    def columns_of_table(self, table_id: str) -> Known:
        """The columns at the end of the tier 1 of a table or a joined table: the preview's when it can be built, else those the recipe declares."""
        shown = self.preview_service.preview(Place(table_id, 1, None))
        if isinstance(shown, Preview):
            return Known(tuple(name for name, _ in shown.columns), True)
        return self._declared().columns_of(table_id) or Known((), False)

    def columns_for_step(self, sel: Selection, index: Optional[int]) -> Known:
        """The columns a step at `index` of this tier reads (None: a new step, at the end): those of the table BEFORE it. The preview's when the steps before it can be built on
        the data, else those the recipe declares (`utils.recipe_uses`); `complete` False when there may be columns neither can name."""
        place = self.graph_place(sel)
        if place is None:
            return Known((), False)
        count = len(self.steps(sel))
        at = count if index is None or index > count else index
        shown = self.preview(sel, at)
        if isinstance(shown, Preview):
            return Known(tuple(name for name, _ in shown.columns), True)
        if sel.holder == "join" and at == 0:      # before the first step of a join there is only its first table
            body = self._at(self.raw(), sel.path)
            first = recipe_tiers.join_from(body) if isinstance(body, dict) else []
            if first:
                return self.columns_of_table(first[0])
        uses = self._declared()
        known = uses.columns_before(place, at) or uses.columns_before(f"PS:{sel.ident}", at)      # a named place "steps for this plot" is a node of its own kind
        return known or Known((), False)

    def right_columns(self, sel: Selection, table_id: Optional[str]) -> Known:
        """The columns of the table a join step brings in (`right_on`, `by_right`). Before that table is chosen: the columns of every other table, none of them certain."""
        if table_id:
            return self.columns_of_table(table_id)
        raw = self.raw()
        names: List[str] = []
        for section, _ in self._table_items(raw):
            if section[-1] != sel.ident:
                names += [n for n in self.columns_of_table(section[-1]).names if n not in names]
        return Known(tuple(names), False)

    def join_id_lines(self, sel: Selection, index: Optional[int], step: Mapping[str, Any]) -> List[str]:
        """The lines of the join form on the ids that match (D-1791): the values of the key of the table BEFORE step `index` of this tier (None: a new step, at the end) found in the
        second table, and the reverse, on the example data. `step`: the step as the form stands. Never raises; a table that cannot be built gives one line that says why."""
        if sel.kind != "tier" or step.get("action") not in join_keys.JOIN_ACTIONS:
            return []
        if step.get("action") != action_names.JOIN:
            return ["Matching ids are counted for a polars_join only: this kind of join does not match equal values alone."]
        right_id = step.get("right_ingredient")
        left_keys, right_keys = join_keys.key_columns(step)
        raw = self.raw()
        if raw is None or not isinstance(right_id, str) or not right_id or not left_keys or not right_keys:
            return ["Choose the second table and the key columns to see how many ids match."]
        count = len(self.steps(sel))
        at = count if index is None or index > count else index
        try:
            return self._count_ids(sel, at, step, right_id, left_keys, right_keys, raw)
        except join_ids.ENGINE_ERROR:       # a value that fails only when all rows are computed; no engine text here, the Table tab explains it
            return ["Not counted: a table cannot be built from the example data. Its Table tab says why."]
        except Exception as error:  # noqa: BLE001 - the count is information: whatever stops it is said, the form stays
            return [f"Not counted: the count could not be made ({type(error).__name__}). {APP_FAULT}"]

    @staticmethod
    def _not_built(subject: str, failed: PreviewFailed) -> str:
        """Why no count: `subject` cannot be built, with the failing step, in the app's words (the engine's sentence is on the Table tab)."""
        if failed.kind == MACHINE:
            return f"Not counted: {MACHINE_FAULT}"
        if failed.kind != RECIPE:
            return f"Not counted: {subject} could not be made. {APP_FAULT}"
        at = failed.failed_at
        step = f": step {at.step} of tier {at.tier} of {at.name} fails" if at is not None and at.step else ""
        return f"Not counted: {subject} cannot be built{step}. Its Table tab says why."

    def _count_ids(self, sel: Selection, at: int, step: Mapping[str, Any], right_id: str, left_keys: list, right_keys: list, raw: dict) -> List[str]:
        schemas = schemas_of(raw)
        joins = raw.get("joins") if isinstance(raw.get("joins"), dict) else {}
        if right_id not in schemas and right_id not in joins:
            return [f"Not counted: the recipe has no table or join '{right_id}'."]
        owner = sel.ident if sel.holder in ("schema", "join") else recipe_tiers.named_place_index(raw)[sel.ident][1]
        first = (recipe_tiers.join_from(joins[owner]) or [None])[0] if owner in joins else owner
        if sel.holder == "join" and at == 0:
            left_place = Place(first, 1, None)            # before the first step of a join there is only its first table
        else:
            left_place = Place(sel.ident, int(sel.tier[-1]), at)
        equal = bool(step.get("nulls_equal"))
        entity_ids = {column for schema in schemas.values() for column in declared_id_columns(schema)}
        is_entity_key = len(left_keys) == 1 and left_keys[0] in entity_ids and right_keys[0] in entity_ids

        right_name = f"the metadata ({right_id})" if right_id == recipe_tiers.METADATA_SCHEMA else right_id      # as the rest of BLUEPRINT calls it

        def said(counts: join_ids.KeyCounts) -> List[str]:
            return join_ids.count_lines(counts, left_keys, right_name, entity_words(raw), is_entity_key, nulls_equal=equal)

        keys = self.preview_service.count_keys_of(left_place, right_id)
        chosen = None if keys is None else (keys, sel.key, at, right_id, tuple(left_keys), tuple(right_keys), equal)
        if chosen in self._join_counts:
            return said(self._join_counts[chosen])
        # the tables the left one is made of so far: its first table and those joined before this step
        own = list(recipe_tiers.step_list(joins[owner] if owner in joins else schemas[owner], "tier1"))
        if sel.holder in ("schema", "join"):
            own = own[:at]
        else:
            own += self.steps(sel)[:at]

        def joined_in(ids: list, seen: frozenset = frozenset()) -> list:
            """The source tables in the tables `ids`, a table once for each time it is joined in."""
            found: list = []
            for ident in ids:
                if ident in joins and ident not in seen:
                    held = [s.get("right_ingredient") for s in recipe_tiers.step_list(joins[ident], "tier1") if isinstance(s, dict)]
                    found += joined_in([*recipe_tiers.join_from(joins[ident])[:1], *(h for h in held if isinstance(h, str))], seen | {ident})
                elif ident in schemas:
                    found.append(ident)
            return found

        brought = [s["right_ingredient"] for s in own if isinstance(s, dict) and isinstance(s.get("right_ingredient"), str)]
        left_joined = joined_in([first, *brought]) if first else []
        right_joined = joined_in([right_id])
        rows = self.preview_service.data_rows(left_joined + right_joined)
        if rows > COUNT_ROWS_LIMIT:
            return [join_ids.too_large_line(rows, COUNT_ROWS_LIMIT)]
        left = self.preview_service.frame(left_place)
        if isinstance(left, PreviewFailed):
            return [self._not_built("the table before this step", left)]
        right = self.preview_service.frame(Place(right_id, 1, None))
        if isinstance(right, PreviewFailed):
            return [self._not_built(right_name, right)]
        problem = join_ids.key_problem(left, right, left_keys, right_keys, right_name)
        if problem:
            return [problem]
        markers = self.preview_service.added_markers(left_joined + right_joined)
        _, left_markers = marker_columns(left.collect_schema(), left_joined, markers, own)
        _, right_markers = marker_columns(right.collect_schema(), right_joined, markers, recipe_tiers.step_list(joins[right_id] if right_id in joins else schemas[right_id], "tier1"))
        counts = join_ids.count_keys(left, right, left_keys, right_keys, nulls_equal=equal, left_markers=left_markers, right_markers=right_markers)
        if chosen is not None:
            while len(self._join_counts) >= 20:
                del self._join_counts[next(iter(self._join_counts))]
            self._join_counts[chosen] = counts
        return said(counts)

    def _tier_edit_for_new(self, sel: Selection, step: dict, index: Optional[int]):
        raw = self.raw()
        body = self._at(raw, sel.path)
        if sel.holder in NAMED_HOLDERS:
            steps = body.get("steps") if isinstance(body, dict) else None
            if steps is None:
                return AddKey(sel.path, "steps", [step])
            if not isinstance(steps, list):
                raise EditRefused(f"The steps of the {sel.label.lower()} are not a list; change them in the recipe text.")
            at = len(steps) if index is None else max(0, min(index, len(steps)))
            return InsertItem(sel.steps_path, at, step)
        held = body.get(sel.tier) if isinstance(body, dict) else None
        if held is None:
            return AddKey(sel.path, sel.tier, {"steps": [step]})
        if not isinstance(held, dict):
            raise EditRefused(f"The {sel.label.lower()} is not written as a mapping with steps; change it in the recipe text.")
        steps = held.get("steps")
        if steps is None:
            return AddKey(sel.path + (sel.tier,), "steps", [step])
        if not isinstance(steps, list):
            raise EditRefused(f"The steps of the {sel.label.lower()} are not a list; change them in the recipe text.")
        at = len(steps) if index is None else max(0, min(index, len(steps)))
        return InsertItem(sel.steps_path, at, step)

    def gone(self, sel: Selection) -> bool:
        """True when the table, join, plot, place or block of plot defaults that something would be added to was there when `sel` was chosen and is not in the recipe any
        more (deleted or renamed by another writer): adding would bring it back. Plot defaults not written yet are no loss; the first addition writes them."""
        return sel.there and not is_there(self.raw(), sel.path)

    def add_step(self, sel: Selection, step: dict, *, index: Optional[int] = None, change_shared: bool = False) -> Result:
        """Add one step to the tier (one edit, one undo): at the end, or at `index` (0-based)."""
        if sel.kind != "tier":
            return Refused("Choose a tier or a named place of a table or a join to add a step to.")
        if self.gone(sel):
            return Refused(CHANGED_MEANWHILE)
        try:
            edit = self._tier_edit_for_new(sel, step, index)
        except EditRefused as error:
            return Refused(error.reason)
        return self._apply(edit, f"Add step {step.get('action', '')} to {sel.label[0].lower() + sel.label[1:]}", change_shared)

    def replace_step(self, sel: Selection, index: int, step: dict, *, change_shared: bool = False) -> Result:
        """Change one step. Only the keys that differ are written (one edit, one undo): the other lines of the step stay as they are written, comments included."""
        steps = self.steps(sel)
        if not 0 <= index < len(steps):
            return Refused(f"The {sel.label.lower()} has {_plural(len(steps), 'step', 'steps')}; there is no step {index + 1}.")
        path = sel.steps_path + (index,)
        old = steps[index]
        what = f"Change step {index + 1} of {sel.label[0].lower() + sel.label[1:]}"
        if not isinstance(old, dict) or old.get("action") != step.get("action"):
            return self._apply(SetValue(path, step), what, change_shared)
        edits: List[Any] = [RemoveKey(path + (k,)) for k in old if k not in step]
        for k, v in step.items():
            if k not in old:
                edits.append(AddKey(path, k, v))
            elif not same_recipe(old[k], v):
                edits.append(SetValue(path + (k,), v))
        if not edits:
            return Done("Nothing changed.")
        return self._apply(edits[0] if len(edits) == 1 else Compound(tuple(edits), what), what, change_shared)

    def formula_columns(self, sel: Selection, action: str, index: Optional[int]) -> Dict[str, Known]:
        """{box key: the columns of the table before the step} for the boxes of the step form that hold formulas (the registry's `expression`); the page offers these names
        while one is typed. `modif_join_where` has none: its formulas read both tables, and the names a clash gets are not known here."""
        if action == action_names.JOIN_WHERE:
            return {}
        params = ((self.catalogs.get("actions") or {}).get(action) or {}).get("params") or {}
        keys = [key for key, one in params.items() if "expression" in (one.get("widget"), one.get("value_widget"))]
        if not keys:
            return {}
        known = self.columns_for_step(sel, index)
        return {key: known for key in keys}

    def step_controls(self, sel: Selection, action: str, index: Optional[int]) -> Tuple[Form, Optional[dict], Dict[str, Control]]:
        """The form of a step, the step it changes (None: a new one) and one control per box of the form, by key."""
        steps = self.steps(sel)
        existing = steps[index] if index is not None and index < len(steps) else None
        if existing is not None and existing.get("action") != action:
            existing = None
        form = self.step_form_of(sel, action, existing, index if existing is not None else None)
        columns = right = None
        controls: Dict[str, Control] = {}
        for f in form.fields:
            if f.kind == "param" and f.key == "right_ingredient":
                tables = [path[-1] for path, _ in self._table_items(self.raw()) if path[-1] != sel.ident]
                controls[f.key] = param_control("enum", False, f.value, tables)      # the table a join brings in is one of the recipe's tables
            elif f.kind == "param":
                known = Known((), False)
                if f.widget == "column_selector":
                    if f.key in RIGHT_TABLE_PARAMS:
                        right = right or self.right_columns(sel, (existing or {}).get("right_ingredient"))
                        known = right
                    else:
                        columns = columns or self.columns_for_step(sel, index)
                        known = columns
                controls[f.key] = param_control(f.widget, f.multi, f.value, f.choices or (), known.names, complete=known.complete)
            elif f.key == COLUMN_TEXTS:
                controls[f.key] = Control("textarea", format_yaml(f.value) if f.value else "", "yaml")
            elif f.key in NOTE_KEYS:
                text = str(f.value or "")
                controls[f.key] = Control("textarea" if "\n" in text else "text", text, "text")
        return form, existing, controls

    def step_from_form(self, sel: Selection, action: str, index: Optional[int], got: Mapping[str, Any]) -> dict:
        """The step the form stands for. `got`: {key: what the box holds}; a key that is not there, or a box that still shows what it showed, leaves the step as
        it is written."""
        form, existing, controls = self.step_controls(sel, action, index)
        widgets = {f.key: (f.widget, f.multi) for f in form.fields if f.kind == "param"}
        step: Dict[str, Any] = dict(existing) if existing is not None else {"action": action}
        for key, control in controls.items():
            if key not in got or untouched(control, got[key]):
                continue
            text = got[key]
            if key == COLUMN_TEXTS:
                value: Any = param_value(control, "mapping", False, text) if str(text or "").strip() else None
            elif key in NOTE_KEYS:
                value = str(text or "").strip() or None
            else:
                value = param_value(control, *widgets[key], text)
            if value is None:
                step.pop(key, None)
            else:
                step[key] = value
        return step

    def delete_step(self, sel: Selection, index: int, *, change_shared: bool = False) -> Result:
        steps = self.steps(sel)
        if not 0 <= index < len(steps):
            return Refused(f"The {sel.label.lower()} has {_plural(len(steps), 'step', 'steps')}; there is no step {index + 1}.")
        return self._apply(RemoveItem(sel.steps_path, index), f"Delete step {index + 1} of {sel.label[0].lower() + sel.label[1:]}", change_shared)

    def move_step(self, sel: Selection, index: int, to: int, *, change_shared: bool = False) -> Result:
        steps = self.steps(sel)
        if not (0 <= index < len(steps) and 0 <= to < len(steps)):
            return Refused(f"The {sel.label.lower()} has {_plural(len(steps), 'step', 'steps')}; a step cannot move there.")
        if index == to:
            return Done("Nothing to move.")
        return self._apply(MoveItem(sel.steps_path, index, to), f"Move step {index + 1} of {sel.label[0].lower() + sel.label[1:]} to place {to + 1}", change_shared)

    # -- the elements: forms and values --------------------------------------------------------------------------------------------------------------------
    def element_form(self, sel: Selection) -> Optional[Form]:
        """The generated form of an element (`utils.recipe_forms.form_of`), with the checker's problems at each key."""
        if sel.element is None:
            return None
        raw = self.raw()
        value = self._at(raw, sel.path) if sel.path else raw
        return form_of(sel.element, value, recipe=raw, catalogs=self.catalogs, path=dotted(sel.path), problems=self.report_problems())

    def element_controls(self, sel: Selection) -> List[Tuple[Any, Optional[Control]]]:
        """[(field, control)] of the form of an element; the control is None for a key that no box edits."""
        form = self.element_form(sel)
        if form is None:
            return []
        recipe = self.raw()
        out: List[Tuple[Any, Optional[Control]]] = []
        for f in form.fields:
            control = None
            if f.key == "palette" and sel.element in ("plot", "plot_defaults"):
                engines = self.settings.plot_engines or PlotEngines()
                control = palette_control(f.value, engines.palettes())
            elif f.kind in KINDS_EDITED_IN_A_FORM and not (sel.holder == "named_t2" and f.key == "from"):
                options = f.choices or (choices(f.choices_from, recipe, self.catalogs) if f.choices_from else None) or ()
                control = element_control(f.kind, f.value, options)
            out.append((f, control))
        return out

    def changed_values(self, sel: Selection, got: Mapping[str, Any]) -> List[Tuple[str, str, Any]]:
        """[(key, kind, value)] of the boxes the user changed, in the order of the form. `got`: {key: what the box holds}."""
        out = []
        for f, control in self.element_controls(sel):
            if control is None or f.key not in got or untouched(control, got[f.key]):
                continue
            value = got[f.key]
            if control.read == "list":
                value = parse_list(str(value or ""))
            elif control.read == "lines":
                value = parse_lines(str(value or ""))
            elif value is None:
                value = ""
            out.append((f.key, f.kind, value))
        return out

    def keys_part(self, sel: Selection) -> Part:
        """The single keys of an element as one part: one Save, one change. Keys that have a part or a view of their own are left out."""
        rows = []
        for f, control in self.element_controls(sel):
            if f.key in KEYS_WITH_A_PART or (f.key == "from" and (sel.element == "join" or sel.holder == "named_t2")):
                continue
            required = f.key in spec()["elements"].get(sel.element or "", {}).get("required", ())
            rows.append(Row(f.key, f.key, sel.path + (f.key,), control,
                            lambda got, kind=f.kind, c=control, need=required: element_value(kind, c, got, required=need),
                            help=f.help, text="" if control is not None else ("kept as written. Change it in the recipe text." if f.present else "not set."),
                            problems=problem_texts(f.problems)))
        return Part("keys", sel.label, tuple(rows))

    def set_value(self, sel: Selection, key: str, kind: str, text: Any, *, change_shared: bool = False) -> Result:
        """Set one key of an element from what the form holds. Only the kinds a text field can hold (`KINDS_EDITED_IN_A_FORM`) are written here; the others are edited as
        steps, fields or in the recipe text. An empty text removes an optional key that is there."""
        if key == "palette" and sel.element in ("plot", "plot_defaults"):
            kind = "choice"                                          # a list of the palettes (`palette_control`)
        if kind not in KINDS_EDITED_IN_A_FORM:
            return Refused(f"The key {key} is not edited in a form (it is a {kind}); change it in its own part of the tree or in the recipe text.")
        raw = self.raw()
        body = self._at(raw, sel.path) if sel.path else raw
        present = isinstance(body, dict) and key in body
        if kind in ("bool", "whole_number") and str(text if text is not None else "").strip() == "":
            value: Any = ""                                         # nothing chosen: the key is taken away, never written as false
        elif kind == "bool":
            value = text if isinstance(text, bool) else str(text).strip().lower() in ("true", "yes", "1", "on")
        elif kind == "whole_number":
            try:
                value = int(str(text).strip())
            except ValueError:
                return Refused(f"The key {key} is a whole number; '{text}' is not.")
        elif kind == "text_list":
            value = text if isinstance(text, list) else parse_list(str(text))
        elif kind == "line_list":
            value = text if isinstance(text, list) else parse_lines(str(text))
        else:
            value = str(text) if text is not None else ""
        path = sel.path + (key,)
        required = key in spec()["elements"].get(sel.element or "", {}).get("required", ())
        if value == [] and present and required and kind == "text_list":
            edit: Any = SetValue(path, value)                       # a required list that is cleared is "none", not a missing key
            what = f"Change {key} of {sel.label[0].lower() + sel.label[1:]}"
        elif (value == "" or value == []) and present and kind in ("text", "long_text", "text_list", "line_list", "choice", "bool", "whole_number"):
            return self.remove_key_at(path, f"Remove {key} of {sel.label[0].lower() + sel.label[1:]}", change_shared=change_shared)
        elif present:
            if same_recipe(body.get(key), value):
                return Done("Nothing changed.")
            edit, what = SetValue(path, value), f"Change {key} of {sel.label[0].lower() + sel.label[1:]}"
        elif value == "" or value == []:
            return Done("Nothing changed.")
        else:
            edit, what = AddKey(sel.path, key, value), f"Add {key} to {sel.label[0].lower() + sel.label[1:]}"
        return self._apply(edit, what, change_shared)

    # -- the input fields of a table (design 2.5) ---------------------------------------------------------------------------------------------------------
    def fields_of(self, sel: Selection) -> List[Dict[str, Any]]:
        """One row per input field: its name, type, the header in the file when it differs, whether it marks the entity id."""
        body = self._at(self.raw(), sel.path)
        fields = body.get("input_fields") if isinstance(body, dict) else None
        rows = []
        for name, spec_ in (fields.items() if isinstance(fields, dict) else []):
            spec_ = spec_ if isinstance(spec_, dict) else {}
            rows.append({"name": str(name), "type": str(spec_.get("type", "")), "format": spec_.get("format"), "scale": spec_.get("scale"), "original_name": spec_.get("original_name"), "is_entity_id": spec_.get("is_entity_id") is True})
        return rows

    def type_names(self) -> Tuple[str, ...]:
        return tuple(text_dtype_names())

    def set_field_type(self, sel: Selection, name: str, type_name: str, *, change_shared: bool = False) -> Result:
        try:
            edit = set_field_type(sel.path, name, type_name)
        except EditRefused as error:
            return Refused(error.reason)
        return self._apply(edit, f"Set the type of {name} in table {sel.ident} to {type_name}", change_shared)

    def set_field_format(self, sel: Selection, name: str, form: str, *, change_shared: bool = False) -> Result:
        row = next((r for r in self.fields_of(sel) if r["name"] == name), None)
        if row is None:
            return Refused(f"The table {sel.ident} has no field {name}. Nothing was changed.")
        body = self._at(self.raw(), sel.path)["input_fields"][name]
        present = isinstance(body, dict) and "format" in body
        try:
            edit = set_field_format(sel.path, name, form, present=present)
        except EditRefused as error:
            return Refused(error.reason + ". Nothing was changed.")
        return self._apply(edit, f"Set the format of {name} in table {sel.ident}", change_shared)

    def set_field_scale(self, sel: Selection, name: str, scale: str, *, change_shared: bool = False) -> Result:
        row = next((r for r in self.fields_of(sel) if r["name"] == name), None)
        if row is None:
            return Refused(f"The table {sel.ident} has no field {name}. Nothing was changed.")
        body = self._at(self.raw(), sel.path)["input_fields"][name]
        present = isinstance(body, dict) and "scale" in body
        try:
            edit = set_field_scale(sel.path, name, scale, present=present)
        except EditRefused as error:
            return Refused(error.reason + ". Nothing was changed.")
        return self._apply(edit, f"Set the scale of {name} in table {sel.ident}", change_shared)

    def data_decimals(self, sel: Selection, name: str) -> Optional[int]:
        """The most digits after the point that the data file holds in the column of the field `name`; None when the file or a value does not give one answer
        (no file, no value, a value that is not a plain number). A proposal for the box only: nothing is written from it."""
        row = next((r for r in self.fields_of(sel) if r["name"] == name), None)
        path = self.table_file(sel.ident)
        if row is None or path is None:
            return None
        header = row["original_name"] or name
        try:
            cells = read_text_table(path)[header].to_list()
        except Exception:  # noqa: BLE001 - no file that can be read, or no such column: no proposal (the data check reports the file)
            return None
        texts = [str(c).strip() for c in cells if c is not None and str(c).strip()]
        parts = [re.fullmatch(r"[+-]?(?:\d+(?:\.(\d*))?|\.(\d+))", text) for text in texts]
        if not parts or any(part is None for part in parts):
            return None
        return max(len((part.group(1) or part.group(2) or "").rstrip("0")) for part in parts)

    def delete_field(self, sel: Selection, name: str, *, change_shared: bool = False) -> Result:
        return self._apply(delete_field(sel.path, name), f"Delete the field {name} of table {sel.ident}", change_shared)

    def table_file(self, table_id: str) -> Optional[Path]:
        """The data file the example data lists for a table, when it is usable."""
        entry = self.reader.entries().get(table_id)
        return Path(entry.path) if entry is not None and entry.usable else None

    def can_propose_fields(self, sel: Selection) -> bool:
        """The proposal is offered only for a table that has no field (BP-FIELDS-PROPOSE-ONLY-EMPTY, D-1200): never a button or a message for a table that has fields."""
        return sel.kind == "fields" and not self.fields_of(sel) and self.table_file(sel.ident) is not None

    def propose_fields(self, sel: Selection) -> Result:
        """Give a table with no field the fields the data file suggests (one edit, one undo): one field per column with the type the rule gives, as text where a number would
        change a value. Nothing is guessed silently: the types are shown in the list and are corrected there."""
        if self.gone(sel):
            return Refused(CHANGED_MEANWHILE)
        file = self.table_file(sel.ident)
        if file is None:
            return Refused(f"Table {sel.ident} has no data file in this session. Upload one, or name it in the example data.")
        try:
            edit = prefill_input_fields(self.session.recipe_file, sel.path, file)
        except EditRefused as error:
            return Refused(error.reason)
        return self._apply(edit, f"Propose the fields of table {sel.ident} from {file.name}", False)

    def not_imported_line(self, sel: Selection) -> str:
        """The preview's line for columns of the file that no field names (design 2.5; HOME's ingestion does not import them either): empty when there is none."""
        file = self.table_file(sel.ident)
        body = self._at(self.raw(), sel.path)
        if file is None or not isinstance(body, dict) or not body.get("input_fields"):
            return ""
        try:
            header = list(read_text_table(file).columns)
        except Exception:  # noqa: BLE001 - a file that does not read is told by the preview, not here
            return ""
        wanted = {str((v or {}).get("original_name") or k) if isinstance(v, dict) else str(k): v for k, v in body["input_fields"].items()}
        missing = columns_not_imported(header, wanted)
        return not_imported_sentence(missing) if missing else ""

    # -- a data file for a table ---------------------------------------------------------------------------------------------------------------------------
    def listed_data(self, table_id: str) -> str:
        """The data file listed for the table in the example-data file as it is now, "" when none."""
        listing = self.session.example_data_file
        if not listing.is_file():
            return ""
        found = read_example_data(listing, self.session.recipe_id, allowed=tuple(self.session.data_folders))
        entry = found.entries.get(table_id)
        return "" if entry is None else entry.text

    def add_data_file(self, table_id: str, file_name: str, data: bytes, drawn: Optional[str] = None) -> Result:
        """Copy an uploaded file into the session (`recipe/data/`, by its SHA-256; a file of that name with other bytes gets another name) and list it for the table in the
        example-data file. The file is not part of undo: an undo changes the recipe, not the data (said in the words). `drawn`: what `listed_data` gave when the upload
        box was shown; another file listed since (another window) is not replaced."""
        if drawn is not None and self.listed_data(table_id) != drawn:
            self.session.reread()
            return Refused(CHANGED_MEANWHILE)
        raw = self.raw()
        if not isinstance(raw, dict) or table_id not in recipe_tiers.schema_bodies(raw):
            return Refused(f"The recipe has no table {table_id}.")
        name = Path(file_name).name
        if not name or name.startswith("."):
            return Refused("The file has no usable name.")
        wrong_name = name_refusal(name, test_lab_offered=self.settings.test_lab_offered)        # the rule of HOME, by the name (only `.tsv`); a refused file is not copied and the list does not change
        if wrong_name:
            return Refused(wrong_name)
        target, _ = self._copy_data_file(name, data)
        self._list_data_file(table_id, f"{DATA_DIR}/{target.name}")
        self.preview_service.empty()
        return Done(f"Data file {target.name} is the data of table {table_id} in this session. A data file is not part of undo.")

    def _copy_data_file(self, name: str, data: bytes) -> Tuple[Path, bool]:
        """Copy the bytes into `recipe/data/` under `name` (a name already there with other bytes gets another name); returns the file and whether this call created it."""
        data_folder = self.session.recipe_folder / DATA_DIR
        data_folder.mkdir(parents=True, exist_ok=True)
        target = data_folder / name
        stem, suffix, n = target.stem, target.suffix, 1
        while target.exists() and _sha(target.read_bytes()) != _sha(data):
            n += 1
            target = data_folder / f"{stem}_{n}{suffix}"
        created = not target.exists()
        if created:
            tmp = target.with_name(target.name + ".part")
            tmp.write_bytes(data)
            os.replace(tmp, target)
        return target, created

    def _listing_text(self, table_id: str, path_text: str) -> Optional[str]:
        """The text of the example-data file with `table_id` listed at `path_text` (the other entries and their comments kept)."""
        listing = self.session.example_data_file
        recipe_id = self.session.recipe_id
        found = read_example_data(listing, recipe_id, allowed=tuple(self.session.data_folders)) if listing.is_file() else None
        entries: Dict[str, str] = {}
        comments: Dict[str, str] = {}
        if found is not None:
            for table, entry in found.entries.items():
                entries[table] = entry.text
                if entry.comment:
                    comments[table] = entry.comment
        entries[table_id] = path_text
        return example_data_text(recipe_id, entries, comments, relative_to="the recipe's folder")

    def has_metadata(self) -> bool:
        raw = self.raw()
        return isinstance(raw, dict) and recipe_tiers.METADATA_SCHEMA in raw

    def metadata_needs_join(self) -> bool:
        """True while the recipe has a metadata table that no join step brings in (a left `polars_join` in the tier 1 of a join): what HOME's gate still refuses (S11, J17)."""
        raw = self.raw()
        if not isinstance(raw, dict) or recipe_tiers.METADATA_SCHEMA not in raw:
            return False
        joins = raw.get("joins")
        return not any(isinstance(step, dict) and step.get("action") == action_names.JOIN and step.get("right_ingredient") == recipe_tiers.METADATA_SCHEMA and step.get("how") == "left"
                       for body in (joins.values() if isinstance(joins, dict) else []) for step in recipe_tiers.step_list(body, "tier1"))

    def add_table(self, choice: TableChoice, kind: str = KIND_DATA) -> Result:
        """"Add a table from a data file" to the open recipe (D-1381): the file is checked as for a new recipe and gets the schema of the one scaffold (`scaffold.table_schema`);
        ONE edit (one undo) adds the table to its section (`data_schemas`, `additional_datasets_schemas` or `metadata_schema`, by `kind`, D-1404) and lists its data file in the example-data file; the file's bytes are copied into the session first and
        are not part of undo (said in the words). A refusal writes nothing (a copy this call made is removed again)."""
        raw = self.raw()
        if not isinstance(raw, dict):
            return Refused("The recipe does not read, so a table cannot be added to it. Nothing was changed.")
        try:
            table_id, schema, notes = table_schema(choice, kind)
        except ScaffoldRefused as error:
            return Refused(error.reason[0].upper() + error.reason[1:] + ". Nothing was changed.")
        if kind == KIND_METADATA:
            if self.has_metadata():
                return Refused("This recipe already has a metadata table: a recipe has only one. Nothing was changed.")
        else:
            problem = id_problem(table_id, kind="table id")
            if problem:
                return Refused(problem[0].upper() + problem[1:] + ". Nothing was changed.")
        taken = set(recipe_tiers.schema_bodies(raw)) | set(raw.get("joins") or {}) | {recipe_tiers.METADATA_SCHEMA}
        if kind != KIND_METADATA and table_id in taken:
            return Refused(f"The id '{table_id}' is already used in this recipe: choose another. Nothing was changed.")
        file = Path(choice.file)
        data = file.read_bytes()
        target, created = self._copy_data_file(Path(file.name).name, data)
        listing = self.session.example_data_file
        text = self._listing_text(table_id, f"{DATA_DIR}/{target.name}")
        if kind == KIND_METADATA:
            edits: List[Any] = [AddKey((), recipe_tiers.METADATA_SCHEMA, schema, before=_section_before(raw, _AFTER_METADATA))]
        elif kind == KIND_ADDITIONAL:
            edits = [AddKey(("additional_datasets_schemas",), table_id, schema)] if isinstance(raw.get("additional_datasets_schemas"), dict) \
                else [AddKey((), "additional_datasets_schemas", {table_id: schema}, before=_section_before(raw, _AFTER_ADDITIONAL))]
        else:
            edits = [AddKey(("data_schemas",), table_id, schema)]
        edits.append(ReplaceFile(listing.name, text) if listing.is_file() else AddFile(listing.name, text))
        what = f"Add table {table_id} from {file.name}"
        try:
            change = self.session.change(Compound(tuple(edits), what, (f"Table {table_id} is added ({_KIND_WORDS[kind]}) with the types shown. The data file {target.name} is copied into this session; a data file is not part of undo.",) + notes))
            self.session.commit(change)
        except EditRefused as error:
            if created:
                target.unlink(missing_ok=True)
            return Refused(error.reason + ". Nothing was changed.")
        except OSError as error:
            if created:
                target.unlink(missing_ok=True)
            return Refused(f"The computer could not write the change ({error.strerror}). Nothing was changed.")
        self.preview_service.empty()
        return Done(what + ".", tuple(change.notes))

    def _list_data_file(self, table_id: str, path_text: str) -> None:
        listing = self.session.example_data_file
        tmp = listing.with_name(listing.name + ".part")
        tmp.write_text(self._listing_text(table_id, path_text), encoding="utf-8")
        os.replace(tmp, listing)

    # -- the recipe text ----------------------------------------------------------------------------------------------------------------------------------
    def files(self) -> List[Tuple[str, str]]:
        """The text files of the recipe (the main file and its fragments, then the example-data file): [(path from the recipe's folder, text)]."""
        folder = self.session.recipe_folder
        found: List[Tuple[str, str]] = []
        for path in sorted(folder.rglob("*")):
            if path.is_file() and path.suffix in (".yaml", ".yml") and "data" not in path.relative_to(folder).parts[:1]:
                found.append((path.relative_to(folder).as_posix(), path.read_text(encoding="utf-8")))
        main = f"{self.session.recipe_id}.yaml"
        found.sort(key=lambda f: (f[0] != main, f[0].endswith(".data.yaml"), f[0]))
        return found

    def replace_file(self, name: str, text: str, drawn: Optional[str] = None) -> Result:
        """Replace the text of one file (the recipe text tab, editable only with the flag, design 13). One edit, one undo. `drawn`: the text of the file as the box
        showed it; when the file reads otherwise now (another window), nothing is written."""
        if not self.settings.edit_text_enabled:
            return Refused("The recipe text is read-only in this deployment.")
        if name.endswith(".data.yaml"):
            return Refused("The example-data file is changed by uploading a data file, not in the text.")
        old = next((t for n, t in self.files() if n == name), None)
        sent = text.replace("\r\n", "\n")
        if drawn is not None and old != drawn and (old is None or sent != old.replace("\r\n", "\n")):      # a file that already holds the text loses nothing
            self.session.reread()
            return Refused(words.TEXT_CHANGED)
        if old is not None:
            # a text area sends one kind of new line and drops a first one: neither is a change the user made
            if sent == old or (old.startswith("\n") and sent == old[1:]):
                return Done("Nothing changed.")
            text = "\n" + sent if old.startswith("\n") and not sent.startswith("\n") else sent
            if b"\r\n" in (self.session.recipe_folder / name).read_bytes():
                text = text.replace("\n", "\r\n")
        result = self._apply(ReplaceFile(name, text), f"Change the text of {name}", False)
        if isinstance(result, Refused):
            try:
                yaml.compose(text, Loader=yaml.SafeLoader)
            except yaml.MarkedYAMLError as error:
                at = error.problem_mark
                if at is not None:
                    return Refused(f"Line {at.line + 1}, column {at.column + 1}: {error.problem}. The text does not read as YAML. Nothing was changed.")
        return result

    # -- preview -------------------------------------------------------------------------------------------------------------------------------------------
    def place_of(self, sel: Selection, step: Optional[int] = None) -> Optional[Place]:
        """The place of the preview a selection shows: a table's tier 1 (or its fields: the table as read), a join's tier 1, a named place (its own table), a plot (the table its
        `from:` names), else none."""
        if sel.kind == "tier":
            return Place(sel.ident, int(sel.tier[-1]), step)
        if sel.kind == "fields":
            return Place(sel.ident, 1, 0)
        if sel.kind == "plot":
            raw = self.raw()
            return PreviewService.place_of_plot(raw, sel.ident, step) if isinstance(raw, dict) else None
        if sel.kind == "table":
            return Place(sel.ident, 1, None)
        if sel.kind == "join":
            return Place(sel.ident, 1, None)
        return None

    def preview(self, sel: Selection, step: Optional[int] = None) -> Union[Preview, PreviewFailed, None]:
        place = self.place_of(sel, step)
        return self.preview_service.preview(place) if place is not None else None

    def step_rows(self, sel: Selection) -> Optional[StepRows]:
        place = self.place_of(sel)
        return self.preview_service.step_rows(place) if place is not None and sel.kind == "tier" else None

    def draw(self, plot_id: str, before_draw: Optional[Callable[[Any, Optional[int]], None]] = None) -> Union[Drawn, PreviewFailed]:
        return self.preview_service.draw(plot_id, before_draw)

    def gives_names(self, plot_id: str) -> bool:
        """True when a scale of the plot or of the plot defaults gives labels or colours by name (item 610): said as not compared when the figure is not drawn."""
        raw = self.raw() or {}
        entry = recipe_tiers.plot_entries(raw).get(plot_id) or {}
        defaults = raw.get("plot_defaults") if isinstance(raw.get("plot_defaults"), dict) else {}
        return bool(gives_names(list(entry.get("layers") or []) + list(defaults.get("layers") or [])))

    # -- undo and redo, the journal ------------------------------------------------------------------------------------------------------------------------
    def can_undo(self) -> bool:
        return self.session.can_undo()

    def can_redo(self) -> bool:
        return self.session.can_redo()

    def history(self) -> int:
        """How many lines the journal of the draft has: it grows with every change, undo and redo, of any window."""
        return len(self.session.journal.check())

    def redrawn(self) -> int:
        """The page is drawn again: the recipe is read again from its files, and `history()` is what the page then shows, so Undo and Redo act on it."""
        self.session.reread()
        return self.history()

    def undo(self, drawn: Optional[int] = None) -> Result:
        """`drawn`: `history()` as the button was shown; a change made since (another window) is not taken back unseen."""
        try:
            if drawn is not None and drawn != self.history():
                self.session.reread()
                return Refused(CHANGED_MEANWHILE)
            line = self.session.undo()
        except EditRefused as error:
            return Refused(error.reason)
        return Done(f"Undone: '{line.get('what', '')}' (from the {line.get('origin', 'form')}).")

    def redo(self, drawn: Optional[int] = None) -> Result:
        try:
            if drawn is not None and drawn != self.history():
                self.session.reread()
                return Refused(CHANGED_MEANWHILE)
            line = self.session.redo()
        except EditRefused as error:
            return Refused(error.reason)
        return Done(f"Done again: '{line.get('what', '')}'.")

    # -- one change ----------------------------------------------------------------------------------------------------------------------------------------
    def _apply(self, edit: Any, what: str, change_shared: bool) -> Result:
        try:
            change = self.session.change(edit, change_shared=change_shared)
            self.session.commit(change)
        except SharedFragment as shared:
            return self._shared(edit, shared)
        except EditRefused as error:
            return Refused(error.reason + ". Nothing was changed.")
        except OSError as error:
            return Refused(f"The computer could not write the change ({error.strerror}). Nothing was changed.")
        return Done(what + ".", tuple(change.notes))

    def _shared(self, edit: Any, shared: SharedFragment) -> Shared:
        path = getattr(edit.edits[0] if isinstance(edit, Compound) else edit, "path", ())
        place_words = tuple(dotted(p) for p in shared.places) + tuple(f"{r.name}: {dotted(p)}" for r, ps in shared.others.items() for p in ps)
        own: Optional[Tuple[Any, ...]] = None
        new_file = ""
        # the place that would get its own copy: the tier of the edited element (an include is a tier body or a step list)
        for cut in range(len(path), 0, -1):
            candidate = tuple(path[:cut])
            if candidate in {tuple(p) for p in shared.places}:
                own = candidate
                break
        if own is None and shared.places:
            own = tuple(shared.places[0])
        if own is not None:
            stem = "_".join(str(p) for p in own if isinstance(p, str))
            new_file = f"wrangling/{stem}.yaml"
            n = 1
            while (self.session.recipe_folder / new_file).exists():
                n += 1
                new_file = f"wrangling/{stem}_{n}.yaml"
        names = [words for words in place_words]
        text = (f"The file {shared.file.name} holds steps that are read at {len(names)} places ({'; '.join(names)}), so this change would change all of them.")
        return Shared(shared.file.name, tuple(names), own, new_file, text)

    def split_include(self, own_copy_for: Tuple[Any, ...], new_file: str) -> Result:
        """"Give this place its own copy first": a byte-identical copy of the shared file that only this place reads (one edit, one undo)."""
        return self._apply(SplitInclude(own_copy_for, new_file), f"Give {dotted(own_copy_for)} its own copy of the file ({new_file})", False)

    # -- branch from the end of a tier (design 3; S12a): a new plot, a new join, a copy of a plot ------------------------------------------------------------
    @staticmethod
    def graph_place(sel: Selection) -> Optional[str]:
        """The node of the recipe graph a selection stands for: a tier (`T1:<table or join>`, `T2:<named T2>`, `T3:<named T3>`) or a plot (`P:<plot>`, which offers only a copy of itself), else None."""
        if sel.kind == "plot" and sel.ident:
            return f"P:{sel.ident}"
        return f"T{sel.tier[-1]}:{sel.ident}" if sel.kind == "tier" else None

    def branch_offers(self, sel: Selection) -> Dict[str, Optional[str]]:
        """For each branch action None when the end of this tier offers it, else the plain reason it does not."""
        place = self.graph_place(sel)
        if place is None:
            return {}
        try:
            return self.session.branch_offers(place)
        except EditRefused as error:
            return {a: error.reason for a in recipe_branch.BRANCH_ACTIONS}

    def branch(self, sel: Selection, action: str, **params: Any) -> Result:
        """One branch action at the end of the tier (one edit, one undo)."""
        place = self.graph_place(sel)
        if place is None:
            return Refused("A branch starts at the end of a tier: choose a tier.")
        if action == recipe_branch.NEW_PLOT:   # the layers are refused at once when they name a component by its old name
            params.setdefault("old_components", self.catalogs.get("old_components"))
        try:
            edit = self.session.branch_edit(action, place, **params)
        except EditRefused as error:
            return Refused(error.reason)
        except TypeError as error:
            return Refused(f"The branch needs more to be said: {error}")
        return self._apply(edit, edit.what, False)

    def first_step_actions(self, sel: Selection, action: str) -> Tuple[str, ...]:
        """The actions the checker accepts as the first step of the place a branch `new_t2` or `new_t3` makes from the end of `sel` (the same rule as `actions_here`: the tier of the new
        place and the engine of the table it is written in). Empty for any other action."""
        tier = {recipe_branch.NEW_T2: "tier2", recipe_branch.NEW_T3: "tier3"}.get(action)
        raw = self.raw()
        if tier is None or sel.kind != "tier" or not isinstance(raw, dict):
            return ()
        table = sel.ident if sel.holder in ("schema", "join") else (recipe_tiers.named_place_index(raw).get(sel.ident) or ("", "", {}))[1]
        element = "join" if isinstance(raw.get("joins"), dict) and table in raw["joins"] else "schema"
        engine = place_engine(raw, (element, table, "tier1"))
        return actions_at(tier, engine, self.catalogs)

    def join_candidates(self, sel: Selection) -> List[str]:
        """The tables a join branched from the end of `sel` can read besides its own table (the first table of `from:` is the base)."""
        place = self.graph_place(sel)
        raw = self.raw()
        if place is None or not isinstance(raw, dict):
            return []
        try:
            return recipe_branch.join_candidates(raw, place)
        except EditRefused:
            return []

    # -- rename and delete a named place (PLACE-RENAME-DELETE-BLUEPRINT). PROVISIONAL: every word of the sentences below (owner: the builder, to be read by Eve) ------------------------------
    def is_named_place(self, sel: Optional[Selection]) -> bool:
        """True for the selection of a named T2 or a named T3 (the only places that can be renamed or deleted here)."""
        return sel is not None and sel.kind == "tier" and sel.holder in NAMED_HOLDERS

    def rename_place(self, sel: Selection, new_id: str, *, change_shared: bool = False) -> Result:
        """Rename the named place and every `from:` that reads it, as ONE edit (one undo). The rule of the name is the checker's; a refusal says why and writes nothing."""
        if not self.is_named_place(sel):
            return Refused("Only a named T2 or a named T3 can be renamed here: choose one.")
        try:
            edit = recipe_branch.rename_place(self.raw(), self.graph_place(sel), str(new_id).strip())
        except EditRefused as error:
            return Refused(error.reason)
        return self._apply(edit, edit.what, change_shared)

    def rename_readers(self, sel: Selection) -> Tuple[str, ...]:
        """The places that read the named place and are changed with it by a rename, in plain words (empty: nothing reads it, or the recipe cannot be drawn)."""
        if not self.is_named_place(sel):
            return ()
        try:
            return tuple(r.words for r in recipe_branch.place_readers(self.raw(), self.graph_place(sel)))
        except EditRefused:
            return ()

    def key_after_rename(self, sel: Selection, new_id: str) -> str:
        """The tree key of the renamed place (the selection follows the place)."""
        return f"tier:{sel.holder}:{str(new_id).strip()}:{sel.tier}"

    def delete_question(self, sel: Selection) -> Optional[DeleteQuestion]:
        """The question asked before the named place is deleted: nothing reads it (a plain question), or these places read it (a question with the answers: cancel, or delete and let them read what
        the place read). None when the selection is not a named place or the recipe cannot be drawn."""
        if not self.is_named_place(sel):
            return None
        raw = self.raw()
        kind = "T2" if sel.holder == "named_t2" else "T3"
        try:
            plan = recipe_branch.delete_plan(raw, self.graph_place(sel))
        except EditRefused:
            return None
        steps = len(self.steps(sel))
        lost = f"{steps} step{'s' if steps != 1 else ''}"
        if not plan.readers:
            return DeleteQuestion((), f"Delete the named {kind} {sel.ident}? Nothing reads it. Its {lost} will be removed from the recipe. You can undo it.", False)
        words = tuple(r.words for r in plan.readers)
        who = "; ".join(words)
        text = f"Delete the named {kind} {sel.ident}? Read by {who}. They would read {plan.rewire_to} and lose {lost}. Undo is possible."
        if plan.breaks:
            text += (" Warning: the recipe would then fail its check (" + " ".join(plan.breaks) + "), and HOME does not open a recipe that fails its check until you fix it.")
        return DeleteQuestion(words, text, True, f"Delete it, let them read {plan.rewire_to}", breaks=plan.breaks)

    def delete_drawn(self, sel: Selection) -> Optional[Tuple[str, str]]:
        """What the delete form of a named place shows: the question and the mark of the place's content. None when there is no question."""
        question = self.delete_question(sel)
        return None if question is None else (question.text, mark(value_at(self.raw(), sel.path)))

    def delete_place(self, sel: Selection, *, rewire: bool = False, change_shared: bool = False, drawn: Optional[Tuple[str, str]] = None) -> Result:
        """Delete the named place as ONE edit (one undo). A place that is read is deleted only with `rewire=True` (the confirmation of the question); never silently.
        `drawn`: what `delete_drawn` gave when the question was shown; a place or a reader changed since (another window) is not deleted."""
        if drawn is not None:
            self.session.reread()
            if self.delete_drawn(sel) != drawn:
                return Refused(CHANGED_MEANWHILE)
        if not self.is_named_place(sel):
            return Refused("Only a named T2 or a named T3 can be deleted here: choose one.")
        try:
            edit = recipe_branch.delete_place(self.raw(), self.graph_place(sel), rewire=rewire)
        except EditRefused as error:
            return Refused(error.reason)
        return self._apply(edit, edit.what, change_shared)

    def key_after_delete(self, sel: Selection) -> str:
        """The tree key to select once the named place is gone: the named T2 a deleted named T3 read, or the tier 1 of the table a deleted named T2 sat in (read BEFORE the delete)."""
        raw = self.raw()
        found = recipe_tiers.named_place_index(raw).get(sel.ident) if isinstance(raw, dict) else None
        if found is None:
            return "top"
        tier, table, place = found
        if sel.holder == "named_t3" and isinstance(place.get("from"), str):
            return f"tier:named_t2:{place['from']}:tier2"
        holder = "join" if isinstance(raw.get("joins"), dict) and table in raw["joins"] else "schema"
        return f"tier:{holder}:{table}:tier1"

    def groups(self) -> List[Tuple[str, str]]:
        raw = self.raw()
        groups = raw.get("analysis_groups") if isinstance(raw, dict) else None
        return [(str(g), str((b or {}).get("ui_label") or g) if isinstance(b, dict) else str(g)) for g, b in (groups.items() if isinstance(groups, dict) else [])]

    def tables(self) -> List[str]:
        raw = self.raw()
        return list(recipe_tiers.schema_bodies(raw)) if isinstance(raw, dict) else []

    def has_plot(self) -> bool:
        raw = self.raw()
        return isinstance(raw, dict) and bool(recipe_tiers.plot_entries(raw))

    NO_PLOT_WORDS = "No plot yet. Add one from the end of a tier (Branch from here: New plot) to see a figure. The tables can be shown without it."

    # -- the words of the tier (design 8.2) ----------------------------------------------------------------------------------------------------------------------
    def tier_words(self, sel: Selection) -> List[str]:
        """The sentences of design 8.2 that belong to a tier ("Tier 2", "Tier 3" rows) and the plain place line, shown at the top of the tier's form."""
        raw = self.raw()
        lines: List[str] = []
        if sel.kind != "tier":
            return lines
        if sel.holder == "named_t2" and isinstance(raw, dict):
            reads = (recipe_tiers.named_place_index(raw).get(sel.ident) or ("", "", {}))[1]
            lines.append(f"Reads the tier 1 of {reads}. This is fixed: a named T2 sits in the table it reads (`from: {reads}`).")
        elif sel.holder == "named_t3" and isinstance(raw, dict):
            reads = ((recipe_tiers.named_place_index(raw).get(sel.ident) or ("", "", {}))[2] or {}).get("from")
            lines.append(f"Reads the named T2 {reads} of the same table (`from: {reads}`); a named T3 reads a named T2, never a tier 1.")
        if sel.holder == "named_t3":
            lines.append("A named T3: data steps for the plots that read it only. Steps that several places need belong in tier 1 or in a named T2.")
        elif sel.holder == "named_t2" and isinstance(raw, dict):
            owner = recipe_tiers.named_place_index(raw).get(sel.ident)
            if owner is not None and recipe_tiers.joins_reading(raw, owner[1]):
                lines.append(recipe_tiers.tier2_unseen_words(owner[1]))
        return lines

    # -- export for HOME (design 6.2, 8.2; D-1142) ---------------------------------------------------------------------------------------------------------
    def default_export_folder(self) -> Path:
        return self.settings.folder / "exports"

    def export_id_words(self, today: date) -> str:
        return f"The recipe id stays {self.session.recipe_id}; the date {today.isoformat()} is in the folder name."

    def export_data_files(self) -> Tuple[str, ...]:
        """The names of the data files that an Export for HOME copies (D-1786: they are listed before)."""
        entries = DraftTableReader(self.session.recipe_file, self.session.data_folders).entries()
        return tuple(sorted({Path(e.path).name for e in entries.values() if e.usable}))

    def export_for_home(self, target_dir: Union[str, Path], today: date, *, with_data: bool = True,
                        progress: Optional[Callable[[int, int, int, int], None]] = None) -> Tuple[bool, str]:
        """Export the draft for HOME into `<target_dir>/<id>_<today>/`, only when HOME would open it (D-1142) and the complete run of the state that is exported built every
        table and drew every figure (items 669, 670). `with_data` False leaves the data files out (D-1786). Returns (done, the words for the user); nothing is written
        when not done, also when a file cannot be read or written."""
        try:
            return self._export_for_home(target_dir, today, with_data=with_data, progress=progress)
        except OSError as error:
            return False, f"Not exported: a file could not be read or written ({error}). Nothing was written."

    def _export_for_home(self, target_dir: Union[str, Path], today: date, *, with_data: bool = True,
                        progress: Optional[Callable[[int, int, int, int], None]] = None) -> Tuple[bool, str]:
        report = self.run_complete(progress)
        if not report.complete and not report.refused:
            return False, f"Not exported for HOME. {report.summary} Nothing was written. Export session keeps or shares unfinished work."
        stamp = self._stamp()
        if self._run is None or self._run[0] != stamp:
            return False, "Not exported: the recipe or its data changed during the run. Nothing was written. Press Export for HOME again."
        result = export_for_home(self.session.recipe_file, target_dir, today, check=self.check, with_data=with_data)
        if isinstance(result, ExportRefused):
            return False, result.text + ("" if not result.problems else " " + " ".join(result.problems))
        n_inc = max(0, len([p for p in result.folder.rglob("*") if p.is_file()]) - 1 - len(result.data_files))
        words = (f"HOME would open this recipe. BLUEPRINT wrote the folder {result.folder} with the recipe ({result.id_change.lower()}), "
                 f"{n_inc} included {'file' if n_inc == 1 else 'files'} and {len(result.data_files)} data {'file' if len(result.data_files) == 1 else 'files'}. "
                 "Move them into HOME's recipe folder yourself; BLUEPRINT does not copy into HOME.")
        if not with_data:
            words += (" The data files were left out. BLUEPRINT does not change the guide of the recipe: add this sentence to it yourself, in its detailed part, "
                      f"or, if it has none, where the guide says where to read more: \"{DATA_LEFT_OUT}\"")
        if result.warnings:
            words += " " + " ".join(result.warnings)
        return True, words

    def journal(self) -> List[dict]:
        return self.session.changes()


__all__ = ["ScreenModel", "Selection", "TreeNode", "Done", "Refused", "Shared", "build_step", "coerce_param", "dotted", "json"]
