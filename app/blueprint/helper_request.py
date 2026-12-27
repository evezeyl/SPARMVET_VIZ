"""What BLUEPRINT's Claude helper is sent, and the one door data values go through (slice BP-S16; design of BLUEPRINT round 2, sections 7 and 7.1; D-1143,
D-1150, D-1153, D-1138).

A request is two texts, and the panel shows exactly these two ("Show exactly what is sent"): both backends send them unchanged
(`app/blueprint/helper_adapters.py`), so the text shown and the text sent are the same objects.

- `system`: the helper's instructions. The app's part (the recipe rules and requirements, `blueprint_arch.recipe_agent.assemble`: the curated file
  `config/ui/agents/recipe_agent.md` read from its FIXED place in the app, then the generated structure, index and detail of the place) comes first and is
  the same whatever the additions; an addition (a deployment's, a person's) is placed after it under the heading that says it does not change the rules
  above (D-1150). No argument of `build_request` takes a system text, a path of an instructions file or a key of a deployment: the person cannot erase or
  replace the app's part. The person's own words go into `user_text`. The app's part holds the list of the allowed actions and plot components,
  made from the registries (D-1913); without a place it is the same for every message.
- `user_text`, sent without asking (D-1143, D-1153): the files of the draft recipe (the recipe file and the fragments it includes; the column names and
  types are in its `input_fields`), the problems of the build check of the draft (it reads the recipe only, no data), the conversation the app keeps, and the
  person's message, with the full entry of the actions and components that message names. NOT sent: the example-data file of the draft
  (`<id>.data.yaml`, the places of the data files on this machine), the data files, and the contact of the recipe (`app/blueprint/helper_contact.py`).

NO FOLDER OF THIS COMPUTER IS SENT. In `user_text` (the rows a person agreed to send stay as they are) a path inside the recipe folder is written
relative to it, and another folder the app knows (the session, the project, the home folder, the data folders) is written as `OTHER_FOLDER`. A field
of a problem of the check in which a path is still seen after that (a full one, or one that goes up to a named folder; `holds_a_path` says what it does not
see) is not sent. The screen keeps showing the person the full texts. A full path of
another place that a person wrote in the recipe or the message is sent as written: it is their text.

ROWS OF THE DATA FILES ARE SENT ONLY AFTER A YES (D-1143). (Values written in the recipe or repeated in the conversation are sent as written.) The only way
a row of a file enters a request is a `DataConsent`, and the only way to make one is
`DataOffer.answer(True)`: `offer_data` reads the rows locally (reading is not sending) and makes the question the person sees, with exactly the text that
would be sent; No gives no consent and nothing is sent. `build_request` refuses anything in `consents` that is not a consent made that way. Rows already
sent stay in the conversation's later requests (they were sent with the person's Yes; the question of a later request says so).

Consumed by: `app/blueprint/helper_adapters.py`, the Claude panel (slice S20). If deleted: nothing builds what the helper is sent.

PROVISIONAL (the builder's; the owner has not seen them): the layout and headings of `user_text`, every sentence of the questions, that a request for data
gives the rows of the table as read from its file (the Source view: declared types, no recipe step), as tab-separated text, and that the conversation is sent
as text inside one message (each turn of a backend is one call, the app keeps the conversation, design section 7).

# @deps
# provides: class:HelperRequest, class:Turn, class:DataOffer, class:DataConsent, class:DataNotSent, class:HelperUnavailable, function:build_request, function:offer_data, function:app_instructions_text, function:recipe_files_text, function:mask_folders, function:holds_a_path, function:paths_in, function:recipe_paths, function:talk_paths, function:row_paths, function:problem_paths, constant:NAMED_LIMIT, constant:OTHER_FOLDER, constant:APP_INSTRUCTIONS_FILE
# consumes: libs/blueprint_arch/src/blueprint_arch/recipe_agent.py (assemble, named_details), libs/utils/src/utils/config_loader.py (project_root_of), app/shared/catalogues.py (checker_catalogs), app/shared/build.py (read_plain, schemas_of), app/blueprint/check_service.py (CheckService.build_check), app/blueprint/draft_reader.py (DraftTableReader), app/blueprint/helper_proposal.py (DataRequest), libs/utils/src/utils/recipe_edit.py (include_places, EditRefused)
# consumed_by: app/blueprint/helper_adapters.py, app/blueprint/helper_tab.py, app/tests/test_blueprint_helper.py, app/tests/test_blueprint_helper_canary.py, app/tests/test_blueprint_helper_list.py, app/tests/test_blueprint_helper_paths.py
# doc: .claude/design/spaces/BLUEPRINT.md (sections 7, 7.1, 7.2), .claude/knowledge/decision_ledger.md (D-1143, D-1150, D-1153)
# @end_deps
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, List, Optional, Sequence, Tuple

from app.blueprint.check_service import CheckService
from app.blueprint.draft_reader import DraftTableReader
from app.blueprint.helper_contact import redact
from app.blueprint.helper_proposal import DataRequest
from app.shared.build import read_plain, schemas_of
from app.shared.catalogues import checker_catalogs
from blueprint_arch.recipe_agent import CURATED_FILE, assemble, named_details
from utils.config_loader import project_root_of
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


# -- the one door of rows of files -----------------------------------------------------------------------------------------------------------------------------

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
    before = ("No rows of your files have been sent so far." if not sent else
              "Already sent in this conversation: " + "; ".join(c.text.splitlines()[0].removeprefix("### ") for c in sent) + ".")
    question = (f"Send the first {head.height} rows of table {request.table} ({len(columns)} columns) to Claude? {before}\n"
                f"Claude asks because: {request.reason}")
    return DataOffer(request, question, text)


# -- no folder of this computer in what is sent ----------------------------------------------------------------------------------------------------------------

OTHER_FOLDER = "(a folder of the computer that runs the app)"
RECIPE_FOLDER_WORDS = "the recipe folder"
NOT_SENT_WORDS = "(not sent: it names a folder of the computer that runs the app; the person sees it on the screen)"

# A full path, whatever folder it is in (`/a/b`, `path:/a/b`, `~/a`, `C:\a`, `\\server\share`, `file:/a`), or a relative path that goes up to a named
# folder (`../../name/x`). One sign before the slash (a letter, a bracket) means a division or a relative path, not a full one. A folder name may have
# spaces (`/My Server/x`); it starts with a letter or digit, so a regular expression such as `/[0-9]/x` is not a path.
_FULL_PATH = re.compile(
    r"(?<![\w.\-/\\)\]])/(?:\w[\w.\-$~]*(?: [\w.\-$~]+){0,3}|[.~$][^\s/'\"]*)/"
    r"|(?<![\w.])~[\\/]|(?<![A-Za-z0-9])[A-Za-z]:[\\/]|\\{2,}[\w.$\-]+\\+[\w.$\-]|\bfile:/"
    r"|(?<![\w.\-])(?:\.\.[\\/])+(?!\.\.)\w[\w.\- ]*[\\/]", re.I)


def holds_a_path(text: str) -> bool:
    """True when the text writes a full path (Linux, macOS or Windows form) or one that goes up to a named folder. It does not see a single folder
    `/name`, or a folder whose name starts with another sign than a letter, a digit, `.`, `~` or `$`."""
    return bool(_FULL_PATH.search(str(text)))


# In what is sent, the rest of a path stands after the words that replaced a folder the app knows: it can hold a name, so it is named too.
_RECIPE_MARK = "(the recipe folder)"                      # only in what the warning looks at: the request writes such a path relative
_NAMED_START = re.compile(_FULL_PATH.pattern + "|(?:" + re.escape(OTHER_FOLDER) + "|" + re.escape(_RECIPE_MARK) + r""")(?=[\\/][^\\/\s'"`])""", re.I)
NAMED_LIMIT = 300


def paths_in(text: str) -> List[Tuple[int, str]]:
    """The paths of the text to be named to the person, each with its line number (from 1). A path has no certain end in free text, so more is named
    rather than less: from its start to the quote that closes it, else to the end of the line, at most `NAMED_LIMIT` characters (then "..."), and before
    the last path that begins within them."""
    found = []
    for number, line in enumerate(str(text).split("\n"), 1):
        at = 0
        while match := _NAMED_START.search(line, at):
            start = match.start()
            quote = line[start - 1] if start and line[start - 1] in "'\"`" else ""
            closing = re.compile(quote + r"(?!\w)").search(line, match.end()) if quote else None
            end = closing.start() if closing else len(line)
            at = end
            if end - start > NAMED_LIMIT:            # the cut falls between paths: a path that begins before it is named apart, not cut short
                later = [m.start() for m in _NAMED_START.finditer(line, match.end()) if m.start() < start + NAMED_LIMIT]
                at = later[-1] if later else max(match.end(), start + NAMED_LIMIT)
            found.append((number, line[start:at].rstrip(" .,;:!?") + (" ..." if at < end else "")))
    return found


def mask_folders(text: str, recipe_folders: Sequence[str], other_folders: Sequence[str], recipe_mark: str = "") -> str:
    """The text with no folder of this computer: a path inside one of `recipe_folders` (the recipe folder as written and as resolved) is written
    relative to it, with `/`; one of `other_folders` is written as `OTHER_FOLDER`. Capitals, the kind of slash and doubled backslashes make no
    difference. A longer folder is taken before a shorter one that holds it. The root of a disk is not a folder that can be taken out.
    `recipe_mark` is written before what is left of a path inside the recipe folder, so that the warning can find it."""
    folders = [(str(f), True) for f in recipe_folders] + [(str(f), False) for f in other_folders]
    for folder, is_recipe in sorted(dict(reversed(folders)).items(), key=lambda item: -len(item[0])):
        parts = re.split(r"[\\/]+", folder.rstrip("\\/"))
        if len([p for p in parts if p and not p.endswith(":")]) == 0:
            continue
        found = r"(?<![\w.\-])" + r"[\\/]+".join(re.escape(p) for p in parts) + r"(?![\w\-]|\.\w)"
        if is_recipe:
            found += r"((?:[\\/]+[^\\/\s'\"():]+)*)[\\/]*"

            def relative(match: "re.Match[str]") -> str:
                rest = re.sub(r"[\\/]+", "/", match.group(1)).strip("/")
                return f"{recipe_mark}/{rest}" if rest and recipe_mark else rest or RECIPE_FOLDER_WORDS
            text = re.sub(found, relative, text, flags=re.I)
        else:
            text = re.sub(found, lambda _: OTHER_FOLDER, text, flags=re.I)
    return text


def _masker(session: Any, recipe_mark: str = "") -> Any:
    """`mask_folders` with the folders of this session and this computer."""
    def both(folder: Any) -> list:
        return [str(Path(folder).absolute()), str(Path(folder).resolve())]

    others = [session.folder, project_root_of(session.recipe_file), *session.data_folders]
    try:
        others.append(Path.home())
    except RuntimeError:
        pass                                              # no home folder is known: there is none to name
    recipe_folders = both(session.recipe_folder)
    other_folders = [form for folder in others for form in both(folder)]
    return lambda text: mask_folders(text, recipe_folders, other_folders, recipe_mark)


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


def _recipe_files(session: Any) -> List[Tuple[str, Optional[str], str]]:
    """The recipe file, then the fragments it includes, sorted: `(name, text to be sent, "")`, or `(name, None, why it is not sent)`."""
    folder = Path(session.recipe_folder)
    files = [Path(session.recipe_file)]
    try:
        files += sorted(p for p in include_places(session.recipe_file) if p != files[0])
    except EditRefused:
        pass                                              # the recipe file does not read; it is sent as it is, and the check says why
    safe = redact(session.recipe_file)
    parts: List[Tuple[str, Optional[str], str]] = []
    for file in files:
        file = file.absolute()
        try:
            name = file.relative_to(folder).as_posix()
        except ValueError:
            name = file.name
        if file in safe.withheld:
            parts.append((name, None, "(this file is not sent: it does not read as YAML, so the app cannot leave out the contact)"))
            continue
        body = safe.texts.get(file)                       # None: a file that `info` and the contact do not reach, sent as it is
        if body is None:
            try:
                body = file.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError) as error:
                parts.append((name, None, f"(this file cannot be read: {getattr(error, 'strerror', None) or error})"))
                continue
        parts.append((name, body, ""))
    return parts


def recipe_files_text(session: Any) -> str:
    """The files of the draft recipe, each under its name relative to the session's recipe folder: the recipe file, then the fragments it includes, sorted.
    The example-data file and the data files are not recipe files and are not part of it. The contact is replaced, line for line (`helper_contact`)."""
    return "\n\n".join(f"### {name}\n{why}" if body is None else f"### {name}\n```yaml\n{body.rstrip(chr(10))}\n```"
                       for name, body, why in _recipe_files(session))


# -- the paths that would be sent as written (item 598) ------------------------------------------------------------------------------------------------------

def recipe_paths(session: Any) -> List[Tuple[str, str]]:
    """The paths the recipe text of a request holds, as `(path, where)`: looked for in the text as it is sent (known folders replaced, lines kept)."""
    mask = _masker(session, _RECIPE_MARK)
    return [(path, f"in the recipe, file {name} line {line}")
            for name, body, _ in _recipe_files(session) if body is not None for line, path in paths_in(mask(body))]


def problem_paths(session: Any) -> List[Tuple[str, str]]:
    """What is left of a path in the problems of the check as they are sent: a field with a full path is replaced whole, one in a folder the app knows
    keeps its rest (`_problems_text`)."""
    return list(dict.fromkeys((path, "in the problems of the check") for _, path in paths_in(_problems_text(session))))


def row_paths(rows: str) -> List[Tuple[str, str]]:
    """The paths the rows offered to Claude hold, as `(path, where)`; rows go unmasked (the person says Yes to this exact text)."""
    return [(path, f"in these rows, line {line}") for line, path in paths_in(rows)]


def talk_paths(session: Any, message: str, conversation: Sequence[Turn] = ()) -> List[Tuple[str, str]]:
    """The paths the message and the conversation of a request hold, as `(path, where)`, each once."""
    mask = _masker(session, _RECIPE_MARK)
    texts = [(str(message), "in your message")]
    texts += [(t.text, "in the conversation, " + ("in your words" if t.role == "person" else "in Claude's words")) for t in conversation]
    return list(dict.fromkeys((path, where) for text, where in texts for _, path in paths_in(mask(text))))


def _problems_text(session: Any) -> str:
    report = CheckService(name_check=None, data_folders=session.data_folders).build_check(session.recipe_file)
    mask = _masker(session)
    safe = redact(session.recipe_file)

    def sent(text: str) -> str:
        masked = safe.clean(mask(text))
        return NOT_SENT_WORDS if holds_a_path(masked) else masked

    if safe.withheld or safe.too_long:                    # a message may quote what is not sent, or a part of the contact that was not searched
        lines = []
        for f in report.findings:                         # the kind of the problem and its lines only
            at = ", ".join(dict.fromkeys(re.findall(r"\bline \d+", f.message)))
            lines.append(f"- {f.severity} [{f.code}] (the message is not sent{'; ' + at if at else ''})")
        return "\n".join(lines) if lines else "none"
    lines = [f"- {f.severity} [{f.code}] {sent(f.path)}: {sent(f.message)}" + (f" (fix: {sent(f.fix)})" if f.fix else "") for f in report.findings]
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
    mask = _masker(session)
    sections = [mask(part) for part in sections]
    if consents:
        sections += ["## Data the person agreed to send"] + [c.text for c in consents]     # the person agreed to this exact text
    rest = []
    if conversation:
        rest += ["## The conversation so far"] + [f"{'Person' if t.role == 'person' else 'Helper'}: {t.text}" for t in conversation]
    details = named_details(checker_catalogs(), str(message)) if place is None or raw is None else ""
    if details:
        rest += ["## Full entries of what the message names", details]
    rest += ["## The person's message", str(message)]
    sections += [mask(part) for part in rest]
    return HelperRequest(system, "\n\n".join(sections) + "\n")
