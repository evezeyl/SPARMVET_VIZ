"""
@deps
provides: function:load_uploaded_recipe, function:load_config_or_problems, function:uploaded_recipe_report, function:find_data_analysis_recipes, function:fragment_tiers, function:fragment_old_shape, function:read_data_analysis_recipe_header, function:resolve_contact, function:export_contact_record, function:export_contact_readme_line, function:rejected_recipe_text (GATE-GAP-1), function:data_status_of + class:DataStatus + function:data_status_text (D-0760, D-0763, D-0764)
consumes: app/shared/gate.py (DataAnalysisRecipeProblem, DataCheck, graph_of: the verdict and the data check moved there, BP-S9), app/shared/catalogues.py (checker_catalogs), libs/utils/src/utils/config_loader.py, libs/utils/src/utils/recipe_loader.py (load_recipe), libs/utils/src/utils/table_keys.py (load_error_text), app/modules/template_notice.py (CHANGED_WAITING, inside a function)
consumed_by: app/tests/test_upload_load_never_exits.py, app/tests/test_upload_recipe_check.py, app/tests/test_data_analysis_recipe_validator.py, app/handlers/recipe_gate_handlers.py, app/handlers/home_theater.py (data_status_text, rejected_recipe_text), app/modules/export_refusal.py, app/handlers/export_handlers.py (the contact), app/src/bootloader.py (the contact, the header, find_data_analysis_recipes, DataStatus)
doc: .claude/tasks/tasks.md (BP-VALIDATE-1, VALIDATE-UI-1), .claude/rules/rules_data_engine.md#3, .claude/knowledge/architecture_decisions.md#ADR-094
@end_deps

What HOME says and what an upload needs around the gate (headless, no Shiny).

The verdict on a recipe (`validate_data_analysis_recipe`) and the check of its data (`check_data`) moved to `app/shared/gate.py` (slice BP-S9, D-1137), where HOME and BLUEPRINT
share them. What stays here:
  - the recipe files of a folder (`find_data_analysis_recipes`);
  - the read of an uploaded file, which never ends the program (`load_uploaded_recipe`, `load_config_or_problems`, `uploaded_recipe_report`, BP-UPLOAD-EXIT-1): the old BLUEPRINT's;
  - the contact of a recipe and of an export (ADR-094, D-0208);
  - the plain sentences HOME tells for a chosen recipe whose data is not usable (`DataStatus`, `data_status_text`, D-0760, D-0763, D-0764) and for a recipe that is not in the list
    (`rejected_recipe_text`, GATE-GAP-1).

Lives in the app layer on purpose: only this layer may combine utils (ConfigManager) and transformer; the libraries stay isolated (ADR-011/016).
"""
import io
from contextlib import redirect_stderr
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Union

import yaml
from utils.strict_yaml import NoShortcutLoader, include_loader
from utils.step_migration import old_action_hint
from utils.config_loader import ConfigManager, include_refusal, project_root_of
from utils.fix_text import with_fix
from utils.table_keys import load_error_text
from utils.recipe_place import with_place
from app.modules.import_switch import DATA_UPLOAD_OFF, SOME_UPLOADABLE, Uploads, upload_way

from app.shared.catalogues import checker_catalogs
from app.shared.gate import DataAnalysisRecipeProblem, DataCheck, graph_of


def find_data_analysis_recipes(directory: Union[str, Path]) -> list[Path]:
    """Return the data analysis recipe files (*.yaml) directly inside directory, sorted by name.

    Sub-folders hold the included fragments of a data analysis recipe, not data analysis recipes of their own. The example-data file of a template
    (`<id>.data.yaml`, D-1022) lies next to it and is not a recipe: it is left out.
    """
    from utils.example_data import is_example_data_file
    return sorted(p for p in Path(directory).glob("*.yaml") if not is_example_data_file(p))


FRAGMENT_TIERS = ("tier1", "tier2")   # tier3 is a plot's: Blueprint never authors it (ADR-082 section 4)


def fragment_tiers(raw) -> dict[str, list]:
    """The steps of an uploaded fragment, by place (D-0250): `{"steps": [...]}` for a tier file (`steps:` and an optional
    `data_engine:`), or `{"tier1": [...], "tier2": [...]}` for the tiers of a table written as their own keys
    (`tier1: {steps: [...]}`). Empty when the file holds neither.

    Only these shapes are read. A `wrangling` key, a tier written as a list or a `steps` that is not a list are old shapes and
    are not read (no shim): `fragment_old_shape` names what is wrong, so the user is told instead of getting fewer steps."""
    if not isinstance(raw, dict):
        return {}
    found: dict[str, list] = {}
    if isinstance(raw.get("steps"), list):
        found["steps"] = raw["steps"]
    for tier in FRAGMENT_TIERS:
        held = raw.get(tier)
        if isinstance(held, dict) and isinstance(held.get("steps"), list):
            found[tier] = held["steps"]
    return found


def fragment_old_shape(raw) -> Optional[str]:
    """Why an uploaded fragment is in an old shape (it holds a `wrangling` key, or a tier as a list), or None."""
    if not isinstance(raw, dict):
        return None
    if "wrangling" in raw:
        return "'wrangling' is not a key any more: a tier file is `steps: [...]`, the tiers of a table are `tier1: {steps: [...]}`"
    listed = [t for t in FRAGMENT_TIERS if isinstance(raw.get(t), list)]
    if listed:
        return f"{', '.join(listed)} written as a list: a tier is a mapping with its steps (`{listed[0]}: {{steps: [...]}}`)"
    return None


def _fragment_report(raw) -> list[str]:
    """One line per problem of the steps of an upload that is a fragment (a tier file, or the tiers of a table), each step
    against its action schema."""
    from utils.ui_schema import step_problems
    located = [(place, i, s) for place, steps in fragment_tiers(raw).items() for i, s in enumerate(steps, start=1)]
    if not located:
        old = fragment_old_shape(raw)
        if old:
            return [f"[UP02] {old}. Change the file to that form and upload it again"]
        return ["[UP01] the file has no steps and no data_schemas: nothing to import"]
    actions = checker_catalogs()["actions"]
    lines = []
    for tier, i, step in located:
        where = f"{tier}[{i}]"
        if not isinstance(step, dict) or not isinstance(step.get("action"), str):
            lines.append(f"[ST01] {where}: a step is a mapping with an action")
            continue
        name = step["action"]
        if name not in actions or not isinstance(actions[name], dict):
            hint = old_action_hint(name)
            lines.append(f"[ST02] {where} ({name}): {name!r} is not a registered action" + (f". {hint}" if hint else ""))
            continue
        flat = {**{k: v for k, v in step.items() if k != "params"}, **(step.get("params") or {})}
        for p in step_problems(name, flat, actions[name]):
            lines.append(with_fix(f"[{p.code}] {where} ({name}): {p.message}", p.fix))
    return lines


class _TolerantLoader(NoShortcutLoader):
    """Reads the shape of a file without resolving `!include` (the tag becomes None)."""


_TolerantLoader.add_multi_constructor("!", lambda loader, suffix, node: None)


class _IncludePath(str):
    """The path an `!include` names, not yet read."""


_header_loader = include_loader(lambda loader, node: _IncludePath(loader.construct_scalar(node)), _TolerantLoader)


def load_uploaded_recipe(path: Union[str, Path]) -> tuple[Optional[dict], list[str]]:
    """Load an uploaded file; return (content, []) or (None, problems). Never raises, `SystemExit` included.

    Blueprint reports and never blocks (rules_data_analysis_recipe_structure.md 11a/11b): ConfigManager ends the
    program on a contradictory file, and a SystemExit inside a Shiny effect freezes the session without a message.
    A whole recipe (it has `data_schemas`) goes through the same capture as
    `engine_load_problems`. A plain wrangling fragment cannot pass ConfigManager (it has no `analysis_groups`), so
    it is read as YAML. Problems are lines in the form of `uploaded_recipe_report`."""
    path = Path(path)
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return None, [f"[LOAD] the file cannot be read: {exc}"]
    try:
        shape = yaml.load(text, Loader=_TolerantLoader)
    except yaml.YAMLError as exc:
        return None, [f"[LOAD] the file is not valid YAML: {exc}"]
    if not isinstance(shape, dict) or not shape:
        return None, ["[LOAD] the file is empty or its root is not a mapping: nothing to import"]
    if "data_schemas" not in shape:
        return _load_fragment(path)
    cfg, problems = load_config_or_problems(path)
    if cfg is None:
        return None, problems
    raw = cfg.raw_config
    if not isinstance(raw, dict):
        return None, ["[LOAD] the file root is not a mapping: nothing to import"]
    return raw, []


def _load_fragment(path: Path) -> tuple[Optional[dict], list[str]]:
    """Read a wrangling fragment with the strict recipe reader (`load_recipe`, not `load_strict`).

    `load_strict` only refuses a repeated key and has no `!include`. `load_recipe` is the reader the recipe checker
    uses: it also refuses a repeated key (T10), says "quote it" for an unquoted `on:` (T07, which a bare YAML load
    turns into the key True), and reads `!include` inside the project. A problem it reports means the file is not
    imported, so the user never gets a silent choice between two values."""
    from utils.recipe_loader import load_recipe
    try:
        raw, found = load_recipe(path, include_root=path.parent)
    except Exception as exc:
        return None, [f"[LOAD] the file cannot be read: {exc}"]
    if found:
        return None, [with_fix(f"[LOAD] [{p.code}] {p.path + ': ' if p.path else ''}{p.message}", p.fix) for p in found]
    return raw, []


def load_config_or_problems(path: Union[str, Path]):
    """`ConfigManager(path)` that never ends the program: returns (the ConfigManager, []) or (None, problems).

    ConfigManager calls `sys.exit` on a contradictory file; SystemExit is not an `Exception`, so an `except Exception`
    in a Shiny effect does not stop it and the session freezes without a message. Every place of the app that opens
    a recipe a user can edit or upload goes through this helper (BP-UPLOAD-EXIT-1)."""
    captured = io.StringIO()
    try:
        with redirect_stderr(captured):
            return ConfigManager(str(path)), []
    except (Exception, SystemExit) as exc:
        return None, [f"[LOAD] {load_error_text(captured.getvalue(), exc)}"]


def uploaded_recipe_report(raw, profile: str = "build") -> list[str]:
    """One line per problem of an uploaded file (a dictionary), empty when it passes.

    A whole recipe (it has `data_schemas`) goes through the strict checker in the given profile; anything else is a
    wrangling fragment, whose steps are checked one by one with the same step check the checker uses (`step_problems`).
    Blueprint reports and never blocks (rules_data_analysis_recipe_structure.md 11a; profiles: recipe_format_spec.md
    DEC18, line 110), so this only returns text; the caller decides what to show."""
    from utils.recipe_check import check_recipe
    try:
        if not (isinstance(raw, dict) and "data_schemas" in raw):
            if isinstance(raw, dict) or raw is None:
                return _fragment_report(raw)
        result = check_recipe(raw, profile, catalogs=checker_catalogs(), graph=graph_of(raw))
    except Exception as exc:
        return [f"[CHECK] the recipe could not be checked: {exc}"]
    return [with_fix(f"[{p.code}] {p.path + ': ' if p.path else ''}{p.message}", p.fix) for p in result.errors]



def read_data_analysis_recipe_header(path: Union[str, Path]) -> Optional[dict]:
    """Read just the `id:`/`info:` keys of a data analysis recipe, tolerant of a broken body.

    HOME's load gate (ADR-094) rejects a data analysis recipe whose structure or data fails
    validation — but the rejection message still needs to show *who to contact*, and the
    `info.contact` convention (data_analysis_recipe_info.py) lives in the same file as the
    broken part. A read with no ConfigManager and no engine involvement reads what it can; a YAML
    file broken badly enough that even this fails returns None rather than raising — the caller
    falls back to the deployment contact. No other `!include` is followed; an `info:` that IS an
    include is read, inside the project only (the border of every include, check T11).
    """
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = yaml.load(f.read(), Loader=_header_loader)
    except Exception:
        return None
    if not isinstance(raw, dict):
        return None
    info = raw.get("info")
    if isinstance(info, _IncludePath):
        info = _included_info(path, info)
    return {"id": raw.get("id"), "info": info if isinstance(info, dict) else {}}


def _included_info(path: Union[str, Path], name: str):
    """The content of the file an `info: !include` names, or None when it is refused or cannot be read."""
    resolved, refusal = include_refusal(Path(path).parent, name, project_root_of(path))
    if refusal:
        return None
    try:
        with open(resolved, "r", encoding="utf-8") as f:
            return yaml.load(f.read(), Loader=_TolerantLoader)
    except Exception:
        return None


def _clean_contact(value) -> Optional[str]:
    """A contact that is empty after strip counts as absent."""
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def resolve_contact(info: Optional[dict], deployment_contact: Optional[str]) -> Optional[str]:
    """Two-tier contact resolution (ADR-094): the data analysis recipe's own `info.contact`,
    else the deployment's own contact, else None (never a fabricated placeholder). A contact of only spaces is absent."""
    return _clean_contact((info or {}).get("contact")) or _clean_contact(deployment_contact)


def export_contact_record(info: Optional[dict], deployment_contact: Optional[str]) -> dict:
    """Contact and its origin for the export bundle (D-0208): whose contact it is is stated, never guessed.

    The contact is the one HOME shows (resolve_contact). When neither tier names a contact the value is None.
    """
    recipe_contact = _clean_contact((info or {}).get("contact"))
    contact = resolve_contact(info, deployment_contact)
    if contact is None:
        return {"contact": None, "contact_source": None}
    source = "recipe (info.contact)" if recipe_contact else "deployment (branding.contact)"
    return {"contact": contact, "contact_source": source}


def export_contact_readme_line(record: dict) -> str:
    """The one plain README line for the contact record (whitespace runs, newlines included, become one space)."""
    if record.get("contact") is None:
        return "Contact          : the recipe names no contact (info.contact is empty) and the deployment names none"
    text = " ".join(str(record["contact"]).split())
    return f"Contact          : {text} (from the {record['contact_source']})"


@dataclass(frozen=True)
class DataStatus:
    """What the check of the data of ONE recipe found, in plain sentences for HOME (D-0760, D-0763, D-0764; the words are PROVISIONAL).

    The recipe is never removed from the list for any of it: `missing` names the files the recipe needs that are not there (normal: the user provides
    them), `wrong` names the files that are there and are refused with what is wrong (the file is refused, not the recipe), `warnings` are the
    plain sentences that refuse nothing (a table with no rows, D-0745). `other` holds a problem the check could not place on a file."""
    missing: tuple = ()
    wrong: tuple = ()
    other: tuple = ()
    warnings: tuple = ()
    faults: tuple = ()      # D-1687: a table that could not be read because of the machine or of the app, never because of its file (told as such, with a suggestion)
    missing_tables: tuple = ()      # the table of each line of `missing`: the words about uploading follow the switch of that table

    @property
    def usable(self) -> bool:
        return not (self.missing or self.wrong or self.other or self.faults)


NO_SESSION_FILE_WORDS = "has no data file in this session yet"      # W4b (PROVISIONAL words)


def missing_file_text(problem: "DataAnalysisRecipeProblem") -> str:
    """The sentence for a file the recipe needs and that is not there (PROVISIONAL words)."""
    if problem.in_session:
        return f"The table '{problem.table}' {NO_SESSION_FILE_WORDS}."
    where = f"'{problem.file}'" if problem.file else "its place (the recipe does not say where)"
    return f"The file {where} is needed for the table '{problem.table}' and is not there."


def wrong_file_text(problem: "DataAnalysisRecipeProblem") -> str:
    """The sentence for a file that is there and does not fit the recipe: which file, what is wrong, where to look (PROVISIONAL words).

    The engine's own message is kept (it names the column that was expected and not found, or the value and the column that does not take its type)."""
    detail = problem.problem.removeprefix("dataset cannot be loaded: ")
    file = f"'{Path(problem.file).name}'" if problem.file else "the file"
    tip = f" {problem.tip}" if problem.tip and str(problem.tip) not in detail else ""
    said = (f"The file {file} (table '{problem.table}') is refused: {detail}{tip} "
            "Check it against the columns and types the recipe declares for this table; a file made by hand often has a misspelt header or a stray value. "
            "If the file is right, the recipe may need a change: ask the contact below.")
    return with_place(said, problem.place) if problem.place else said      # where the step that failed is written (D-0342)


def machine_fault_text(problem: "DataAnalysisRecipeProblem") -> str:
    """The sentence for a table that could not be read because of the machine or of the app, not its file (D-1687; the words are `reader_fault.fault_sentence`, PROVISIONAL)."""
    from app.modules.reader_fault import fault_sentence      # local: reader_fault reads Shiny and the audit modules, which this module must not import at load
    detail = problem.problem.removeprefix("dataset cannot be loaded: ")
    return fault_sentence(problem.kind == "machine_fault", f"the table '{problem.table}' could not be read", detail)


def data_status_of(check: "DataCheck") -> DataStatus:
    """Sort the problems of a data check into missing files, wrong files and the rest; the warnings come along."""
    missing, wrong, other, faults, missing_tables = [], [], [], [], []
    for problem in check.problems:
        if problem.kind == "missing_file":
            missing.append(missing_file_text(problem))
            missing_tables.append(problem.table)
        elif problem.kind == "wrong_file":
            wrong.append(wrong_file_text(problem))
        elif problem.kind in ("machine_fault", "app_fault"):
            faults.append(machine_fault_text(problem))
        else:
            other.append(str(problem))
    return DataStatus(tuple(missing), tuple(wrong), tuple(other), tuple(check.warnings), tuple(faults), tuple(missing_tables))


def data_status_text(name: str, status: DataStatus, contact: Optional[str] = None, has_example_data: bool = True, *, uploads: Uploads) -> str:
    """What HOME says for a chosen recipe whose data is not usable: which files are missing and which are refused and why (PROVISIONAL words).

    It never says the recipe is refused or not available: the recipe is fine, the data is what is missing or wrong (D-0760, D-0763)."""
    from app.modules.template_notice import CHANGED_WAITING      # local: the notice module reads sessions, which this module must not import at load
    if status.other and all(o.startswith(CHANGED_WAITING) for o in status.other) and not status.missing and not status.wrong and not status.faults:
        return f"The data analysis recipe '{name}' is chosen, but " + " ".join(status.other)
    parts = []
    if status.missing:
        tables = status.missing_tables
        if all(NO_SESSION_FILE_WORDS in text for text in status.missing):
            # W4b (PROVISIONAL words): a template with example data names no place to put a file: the data of the session is only what it holds (D-0966, D-0968)
            if has_example_data:
                way = upload_way(tables, uploads, every="Upload a file for each in the Data Import panel; or", none=f"{DATA_UPLOAD_OFF} Or", some=SOME_UPLOADABLE + " Or")
                parts.append("Missing: " + " ".join(status.missing) + f" {way} choose the empty choice, then this template again, and continue on its example data.")
            else:      # a template with no example-data file has nothing to continue on (the release ships the cgMLST recipe without data)
                way = upload_way(tables, uploads, every="upload a file for each table in the Data Import panel.", none=f"it cannot be used here. {DATA_UPLOAD_OFF}", some=SOME_UPLOADABLE)
                parts.append("Missing: " + " ".join(status.missing) + f" This template has no example data: {way}")
        else:
            way = upload_way(tables, uploads, every="Upload it in Data Import, then choose the recipe again.", none=DATA_UPLOAD_OFF, some=SOME_UPLOADABLE)
            parts.append("Missing: " + " ".join(status.missing) + f" {way}")
    if status.wrong:
        parts.append("Refused: " + " ".join(status.wrong))
    if status.faults:
        parts.append("Not read: " + " ".join(status.faults))
    if status.other:
        parts.append("Not usable: " + "; ".join(status.other))
    contact = contact or "not configured for this deployment"
    return (f"The data analysis recipe '{name}' is chosen, but its data is not usable yet, so nothing is shown. " + " ".join(parts)
            + f" Choosing the empty choice and another recipe is always possible. Contact: {contact}.")


def rejected_recipe_text(name: str, record: dict) -> str:
    """What HOME says for a recipe that has a bug and is not in the list (GATE-GAP-1, D-0766, D-0767): which one, why, who to ask.

    `record` is an entry of `bootloader.rejected_data_analysis_recipes`. At most three problems are listed."""
    problems = [str(p) for p in record.get("problems", [])]
    shown = "; ".join(problems[:3]) or "the reason was not recorded"
    more = f" (and {len(problems) - 3} more)" if len(problems) > 3 else ""
    contact = record.get("contact") or "not configured for this deployment"
    return (f"The data analysis recipe '{name}' failed its checks, so HOME does not use it. "
            f"Problems: {shown}{more}. It has to be corrected and saved (in Blueprint, or by the person who runs this app); HOME takes it back when it passes. "
            f"Contact: {contact}.")
