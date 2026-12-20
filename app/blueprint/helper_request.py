"""What BLUEPRINT's Claude helper is sent, and the one door data values go through (slice BP-S16; design of BLUEPRINT round 2, sections 7 and 7.1; D-1143,
D-1150, D-1153, D-1138).

A request is two texts, and the panel shows exactly these two ("Show exactly what is sent"): both backends send them unchanged
(`app/blueprint/helper_adapters.py`), so the text shown and the text sent are the same objects.

- `system`: the helper's instructions. The app's part (the recipe rules and requirements, `blueprint_arch.recipe_agent.assemble`: the curated file
  `config/ui/agents/recipe_agent.md` read from its FIXED place in the app, then the generated structure, index and detail of the place) comes first and is
  the same whatever the additions; an addition (a deployment's, a person's) is placed after it under the heading that says it does not change the rules
  above (D-1150). No argument of `build_request` takes a system text, a path of an instructions file or a key of a deployment: the person cannot erase or
  replace the app's part. The person's own words go into `user_text`.
- `user_text`, sent without asking (D-1143, D-1153): the files of the draft recipe (the recipe file and the fragments it includes; the column names and
  types are in its `input_fields`), the problems of the build check of the draft (it reads the recipe only, no data), the conversation the app keeps, and the
  person's message. NOT sent: the example-data file of the draft (`<id>.data.yaml`, the places of the data files on this machine) and the data files.

DATA VALUES ARE SENT ONLY AFTER A YES (D-1143). The only way a data value enters a request is a `DataConsent`, and the only way to make one is
`DataOffer.answer(True)`: `offer_data` reads the rows locally (reading is not sending) and makes the question the person sees, with exactly the text that
would be sent; No gives no consent and nothing is sent. `build_request` refuses anything in `consents` that is not a consent made that way. Rows already
sent stay in the conversation's later requests (they were sent with the person's Yes; the question of a later request says so).

Consumed by: `app/blueprint/helper_adapters.py`, the Claude panel (slice S20). If deleted: nothing builds what the helper is sent.

PROVISIONAL (the builder's; the owner has not seen them): the layout and headings of `user_text`, every sentence of the questions, that a request for data
gives the rows of the table as read from its file (the Source view: declared types, no recipe step), as tab-separated text, and that the conversation is sent
as text inside one message (each turn of a backend is one call, the app keeps the conversation, design section 7).

# @deps
# provides: class:HelperRequest, class:Turn, class:DataOffer, class:DataConsent, class:DataNotSent, class:HelperUnavailable, function:build_request, function:offer_data, function:app_instructions_text, function:recipe_files_text, constant:APP_INSTRUCTIONS_FILE
# consumes: libs/blueprint_arch/src/blueprint_arch/recipe_agent.py (assemble), app/shared/catalogues.py (checker_catalogs), app/shared/build.py (read_plain, schemas_of), app/blueprint/check_service.py (CheckService.build_check), app/blueprint/draft_reader.py (DraftTableReader), app/blueprint/helper_proposal.py (DataRequest), libs/utils/src/utils/recipe_edit.py (include_places, EditRefused)
# consumed_by: app/blueprint/helper_adapters.py, app/blueprint/helper_tab.py, app/tests/test_blueprint_helper.py, app/tests/test_blueprint_helper_canary.py
# doc: .claude/design/spaces/BLUEPRINT.md (sections 7, 7.1, 7.2), .claude/knowledge/decision_ledger.md (D-1143, D-1150, D-1153)
# @end_deps
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional, Sequence, Tuple

from app.blueprint.check_service import CheckService
from app.blueprint.draft_reader import DraftTableReader
from app.blueprint.helper_proposal import DataRequest
from app.shared.build import read_plain, schemas_of
from app.shared.catalogues import checker_catalogs
from blueprint_arch.recipe_agent import CURATED_FILE, assemble
from utils.errors import IngestionError
from utils.recipe_edit import EditRefused, include_places

# The app's part of the instructions lives in the app, at one fixed place; no deployment key and no field of the panel names it (D-1150).
APP_INSTRUCTIONS_FILE = Path(__file__).resolve().parents[2] / "config" / "ui" / "agents" / CURATED_FILE


class HelperUnavailable(Exception):
    """The helper cannot be asked (one plain sentence)."""


class DataNotSent(Exception):
    """A request for data that cannot be offered (one plain sentence); nothing was read for sending and nothing is sent."""


def app_instructions_text(file: Path = APP_INSTRUCTIONS_FILE) -> str:
    """The curated part of the app's instructions. Missing or empty: the helper is off (it never runs without the app's rules)."""
    try:
        text = Path(file).read_text(encoding="utf-8")
    except OSError:
        raise HelperUnavailable(f"The app's rules for the Claude helper ({Path(file).name}) are missing from this installation; the helper is off.")
    if not text.strip():
        raise HelperUnavailable(f"The app's rules for the Claude helper ({Path(file).name}) are empty; the helper is off.")
    return text


# -- the one door of data values -----------------------------------------------------------------------------------------------------------------------------

_GRANTED = object()   # only DataOffer.answer(True) holds it


@dataclass(frozen=True)
class DataConsent:
    """Rows the person agreed to send, with the exact text that is sent. Made only by `DataOffer.answer(True)`."""
    request: DataRequest
    text: str
    _granted: object = field(repr=False, compare=False, default=None)

    def __post_init__(self) -> None:
        if self._granted is not _GRANTED:
            raise TypeError("a DataConsent is made only by DataOffer.answer(True): the person's Yes")


@dataclass(frozen=True)
class DataOffer:
    """The question put to the person and the exact text a Yes would send. Nothing of it is sent before `answer(True)`."""
    request: DataRequest
    question: str
    text: str

    def answer(self, yes: bool) -> Optional[DataConsent]:
        return DataConsent(self.request, self.text, _GRANTED) if yes is True else None


def _schema_of(raw: Optional[dict], table: str) -> dict:
    schemas = schemas_of(raw) if isinstance(raw, dict) else {}
    schema = schemas.get(table)
    if not isinstance(schema, dict):
        known = ", ".join(sorted(schemas)) or "none"
        raise DataNotSent(f"The recipe has no table '{table}' (its tables: {known}); nothing is sent.")
    return schema


def offer_data(session: Any, request: DataRequest, *, sent: Sequence[DataConsent] = ()) -> DataOffer:
    """Read locally the rows a request for data names (the table as read from the file the draft's example data lists, its declared types, no recipe step)
    and make the question and the exact text a Yes would send. `sent` are the consents of this conversation so far (the question says what was sent)."""
    raw = session.recipe()[0]
    schema = _schema_of(raw, request.table)
    reader = DraftTableReader(session.recipe_file, session.data_folders)
    try:
        lf = read_plain(reader.locate(request.table, schema), request.table, schema, reader.memo)
        names = list(lf.collect_schema().names())
        if request.columns:
            missing = [c for c in request.columns if c not in names]
            if missing:
                raise DataNotSent(f"The table '{request.table}' has no column {', '.join(missing)}; nothing is sent.")
            lf = lf.select(list(request.columns))
        head = lf.head(request.rows).collect()
    except IngestionError as error:
        raise DataNotSent(f"The rows of table '{request.table}' cannot be read: {error.message}; nothing is sent.")
    columns = list(head.columns)
    body = head.write_csv(separator="\t")
    title = f"First {head.height} rows of table {request.table} ({len(columns)} columns: {', '.join(columns)})"
    text = f"### {title}\n```tsv\n{body.rstrip(chr(10))}\n```"
    before = ("Nothing of the data has been sent so far." if not sent else
              "Already sent in this conversation: " + "; ".join(c.text.splitlines()[0].removeprefix("### ") for c in sent) + ".")
    question = (f"Send the first {head.height} rows of table {request.table} ({len(columns)} columns) to Claude? {before}\n"
                f"Claude asks because: {request.reason}")
    return DataOffer(request, question, text)


# -- the request ---------------------------------------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Turn:
    """One turn of the conversation the app keeps: `role` is "person" or "helper"."""
    role: str
    text: str


@dataclass(frozen=True)
class HelperRequest:
    """The two texts a backend sends, unchanged: the instructions and the message."""
    system: str
    user_text: str

    def shown(self) -> str:
        """What "Show exactly what is sent" shows: the two texts, as they are sent."""
        return f"=== Instructions (system) ===\n{self.system}\n=== Message ===\n{self.user_text}"


def recipe_files_text(session: Any) -> str:
    """The files of the draft recipe, each under its name relative to the session's recipe folder: the recipe file, then the fragments it includes, sorted.
    The example-data file and the data files are not recipe files and are not part of it."""
    folder = Path(session.recipe_folder)
    files = [Path(session.recipe_file)]
    try:
        files += sorted(p for p in include_places(session.recipe_file) if p != files[0])
    except EditRefused:
        pass                                              # the recipe file does not read; it is sent as it is, and the check says why
    parts = []
    for file in files:
        try:
            name = file.relative_to(folder).as_posix()
        except ValueError:
            name = file.name
        try:
            body = file.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as error:
            parts.append(f"### {name}\n(this file cannot be read: {getattr(error, 'strerror', None) or error})")
            continue
        parts.append(f"### {name}\n```yaml\n{body.rstrip(chr(10))}\n```")
    return "\n\n".join(parts)


def _problems_text(session: Any) -> str:
    report = CheckService(name_check=None, data_folders=session.data_folders).build_check(session.recipe_file)
    lines = [f"- {f.severity} [{f.code}] {f.path}: {f.message}" + (f" (fix: {f.fix})" if f.fix else "") for f in report.findings]
    return "\n".join(lines) if lines else "none"


def build_request(session: Any, message: str, *, place: Optional[Tuple[str, str, str]] = None, additions: Sequence[str] = (),
                  conversation: Sequence[Turn] = (), consents: Sequence[DataConsent] = ()) -> HelperRequest:
    """The request for one turn of the helper on the draft of `session` (a `DraftSession`).

    `place` is the place being edited (`blueprint_arch.recipe_agent.Place`), `additions` the additions after the app's rules (the deployment's, the
    person's), `conversation` the turns so far, `consents` the data the person said Yes to (only `DataConsent` made by `DataOffer.answer(True)`)."""
    for consent in consents:
        if not isinstance(consent, DataConsent) or consent._granted is not _GRANTED:
            raise TypeError("data enters a request only through a DataConsent made by the person's Yes")
    raw = session.recipe()[0]
    system = assemble(app_instructions_text(), checker_catalogs(), recipe=raw if raw is not None else None,
                      place=place if raw is not None else None, message=message, additions=additions)
    sections = ["## The draft recipe (sent without asking; the data files are not sent)", recipe_files_text(session),
                "## Problems the check of the draft reports now", _problems_text(session)]
    if consents:
        sections += ["## Data the person agreed to send"] + [c.text for c in consents]
    if conversation:
        sections += ["## The conversation so far"] + [f"{'Person' if t.role == 'person' else 'Helper'}: {t.text}" for t in conversation]
    sections += ["## The person's message", str(message)]
    return HelperRequest(system, "\n\n".join(sections) + "\n")
