"""The checks of the ids for an opened recipe, and their log (D-0581, D-0582, D-0590 to D-0592; PROVISIONAL form, D-0613). Headless, no Shiny.

The same run also collects the lines of the data files that are there more than once (D-0747), so that they are in the log, in HOME's warning and in the export
where the other warnings about the data are (PROVISIONAL: the log of the ids is the one log of warnings about the data; the audit log takes only its closed list of events).

When HOME opens a recipe it makes the three checks of the ids (`DataOrchestrator.id_report`), writes what they found to the log of the ids, and returns the
findings in plain words. Everything here is a warning: nothing refuses a recipe and nothing stops the opening. The log is written automatically ("automatic, no
user"); the button "I have read this" is in HOME (`app/handlers/id_warning_handlers.py`, `app/modules/id_warning.py`; it calls `utils.id_log.record_read`).

The log is kept PER SESSION (S9): `<user_data>/SPARMVET-VIZ_APP/logs/id_logs/<session id>.id_log.yaml`, beside the audit log's folder. The checks (`run_id_checks`) know nothing of the session;
`write_id_log` writes their entry once HOME knows the session the view is on. The folder of the log is `<user_data>/SPARMVET-VIZ_APP/logs/id_logs` (inside the `logs` folder of the app folder, D-0748). When it cannot be written the opening goes on, the text of the entry is printed to the
console and returned (`IdCheckRun.log_text`), so that the export and a warning can show it (the pattern of `SessionManager`, D-0581).

# @deps
# provides: function:run_id_checks, function:write_id_log, function:id_log_folder, function:export_log_text, class:IdCheckRun
# consumes: app/modules/session_manager.py (deleted_in), app/modules/app_root.py (app_folder), app/modules/orchestrator.py (id_report, repeated_lines_of), app/shared/build.py (schemas_of), libs/utils/src/utils/id_completion.py (report_lines), libs/utils/src/utils/id_log.py (build_entry, write_entry, read_log, entry_text, log_path), libs/utils/src/utils/entity_words.py
# consumed_by: app/handlers/opening_handlers.py, app/handlers/export_handlers.py, app/modules/id_warning.py, app/tests/test_id_checks_log.py
# doc: .claude/knowledge/decision_ledger.md (D-0575, D-0576, D-0581, D-0582, D-0592), .claude/rules/rules_data_analysis_recipe_structure.md#11
# @end_deps
"""
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Callable, Optional

import yaml

from app.modules.session_manager import away_in, deleted_in
from app.modules.app_root import app_folder
from app.shared.build import schemas_of
from utils.entity_words import EntityWords, entity_words
from utils.id_completion import IdReport, report_lines
from utils.strict_yaml import dump_plain
from utils.id_log import AUTOMATIC, CHECKS, LogOutcome, build_entry, entry_text, log_path, read_log, write_entry



@dataclass(frozen=True)
class IdCheckRun:
    """What the checks of the ids of one opened recipe gave. `report` is None when no table takes part or when the checks could not be made (`error` says why,
    in plain words). `lines` are the findings in plain words (empty when the ids are equal everywhere). `outcome` is what the log did; `log_text` is the entry in
    plain words, always there when there is something to log, for the export and for a warning when `outcome.written` is False. `repeated`: one warning per table
    whose file holds lines more than once, the same in every column (D-0747); it is not a finding about the ids, and it is logged also when no table takes part."""
    report: Optional[IdReport]
    lines: tuple
    outcome: Optional[LogOutcome]
    error: Optional[str] = None
    text: Optional[str] = None      # the entry in plain words made when the checks ran, before the session is known (S9); the outcome's own text replaces it once the log is written
    words: EntityWords = EntityWords()      # the recipe's word for what is counted, for the lines of the warning and of the export
    fault: Optional[BaseException] = None      # what stopped the checks, when `error` is set
    repeated: tuple = ()      # D-0747
    not_compared: tuple = ()      # the tables of the recipe that take no part in the check of the ids, when `report` is made

    @property
    def log_text(self) -> Optional[str]:
        return self.outcome.text if self.outcome is not None else self.text

    @property
    def log_warning(self) -> Optional[str]:
        """The one plain sentence for a warning when the log could not be written, else None."""
        if self.outcome is None or self.outcome.written:
            return None
        return (f"The log of the ids could not be written ({self.outcome.problem}). Its text is in the console and in the export; "
                "a person who reads the logs of this deployment will not find it in the log folder.")


def id_log_folder(user_data: Path) -> Path:
    """The folder of the logs of the ids: `<user_data>/SPARMVET-VIZ_APP/logs/id_logs`."""
    return app_folder(user_data, "id_logs")


def tables_not_compared(raw: dict, report: Optional[IdReport]) -> tuple:
    """The tables of the recipe that the check of the ids did not compare (a table with no id column, a look-up table), in the order the recipe is read
    (`schemas_of`). Empty when no check was made."""
    if report is None:
        return ()
    compared = {t.table for t in report.tables}
    return tuple(str(table) for table in schemas_of(raw) if table not in compared)


def run_id_checks(orchestrator, recipe_id: str, raw: dict, keys: Any, user_data: Path, when: Optional[str] = None, session_id: Optional[str] = None) -> IdCheckRun:
    """Make the three checks of the ids of a recipe, and name the lines of its files that are there more than once (D-0747). With a `session_id` the entry is also written to the log of that session; without one nothing is written (the opening writes it later, `write_id_log`,
    when the session is known; the export writes its own copy). Never raises: a fault of the checks is returned as `error` (the opening has its own way to report a table that cannot be read).
    `keys` are the keys of the opening (`recipe sha256` and `data batch hash` are the fingerprints of the entry)."""
    repeated: tuple = ()
    try:
        repeated = tuple(said for table, schema in schemas_of(raw).items() if (said := orchestrator.repeated_lines_of(table, schema, recipe_id)))
        report = orchestrator.id_report(recipe_id, raw)
        if report is None and not repeated:
            return IdCheckRun(None, (), None)
        entry = build_entry(report, recipe_id, keys.data_analysis_recipe_sha256, keys.data_batch_hash, when=when, repeated=repeated)
        words = entity_words(raw)
        run = IdCheckRun(report, tuple(report_lines(report, words)) if report is not None else (), None, text=entry_text(entry, words), words=words, repeated=repeated,
                         not_compared=tables_not_compared(raw, report))
        if session_id is None:
            return run
        return write_id_log(run, recipe_id, keys.data_analysis_recipe_sha256, keys.data_batch_hash, user_data, session_id, when)
    except Exception as exc:   # warnings only: what stops the checks is said, never raised (the recipe, the keys and the data may be anything at this point)
        return IdCheckRun(None, (), None, f"the checks of the ids could not be made: {exc}", fault=exc, repeated=repeated)


def write_id_log(run: IdCheckRun, recipe_id: str, recipe_sha256: str, data_batch_hash: str, user_data: Path, session_id: str, when: Optional[str] = None) -> IdCheckRun:
    """Write the entry of `run` to the log of the session `session_id` and return the run with what the log did (`outcome`). `write_entry` never raises (a folder that cannot be written, or a session id that
    is not one, is returned in the outcome), so the opening cannot be stopped from here. A run with nothing to log (no table takes part and no line is repeated, or the checks failed
    before) writes nothing and is returned as it is."""
    if run.report is None and (run.error or not run.repeated):
        return run
    away = away_in(user_data)
    if away:
        return replace(run, outcome=LogOutcome(False, False, None, run.text or "", away))
    if deleted_in(user_data, session_id):      # D-0982: the log of the ids goes with its session and is not made again
        return replace(run, outcome=LogOutcome(False, False, None, run.text or "", "the session was deleted"))
    entry = build_entry(run.report, recipe_id, recipe_sha256, data_batch_hash, when=when, session_id=session_id, repeated=run.repeated)
    return replace(run, outcome=write_entry(id_log_folder(user_data), entry, run.words))


def export_log_text(user_data: Path, session_id: str, recipe_id: str, run: IdCheckRun, recipe_sha256: str, data_batch_hash: str, when: Optional[str] = None, say: Callable[[object], str] = str) -> Optional[str]:
    """The text of the file `id_log.yaml` of an export bundle: the log of the SESSION the export is made from, as it is in the user folder (every entry, the ones that say a person read
    it too), and the entry of THIS export's recipe and data when the file does not hold that state yet (the folder could not be written, or this is the first
    export of it). None when no table of the recipe takes part and no line is repeated. A log file that cannot be read is replaced by the entry alone, and said in it."""
    if run.report is None and (run.error or not run.repeated):
        return None
    entry = build_entry(run.report, recipe_id, recipe_sha256, data_batch_hash, when=when, who=AUTOMATIC, session_id=session_id, repeated=run.repeated)
    note = None
    try:
        log = read_log(log_path(id_log_folder(user_data), session_id))
    except (OSError, ValueError, yaml.YAMLError) as exc:
        log, note = {"format": 1, "entries": []}, f"The log file of the user folder could not be read ({say(exc)}); this file holds the entry of this export only."
    held = [e for e in log["entries"] if isinstance(e, dict) and e.get("kind") == CHECKS
            and e.get("recipe_sha256") == recipe_sha256 and e.get("data_batch_hash") == data_batch_hash and e.get("repeated_lines") == entry.get("repeated_lines")]
    if not held:
        log["entries"].append(entry)
    out = {"format": log["format"], "about": ("The log of the ids of this session: what the checks of the ids found, and who read it. Written automatically; "
                                               "the person who uses these results must read it."), "entries": log["entries"]}
    if note:
        out["note"] = note
    return dump_plain(out, sort_keys=False, allow_unicode=True)

