"""The example-data file of a data analysis template (D-1022, D-0967, D-0976): its name, its format, its reading. Pure: no app, no engine.

What a HOME user needs: a template is method only; the data a template can be tried on is named in a separate file next to it, `<template id>.data.yaml`, paired with
the template by the id it holds (`recipe_id`), never by the file name alone (D-0967). It lists, for each table of the template, the data file (a path relative to the
recipe's own folder, D-1148: the folder of this file; it may go up with `..`, may be absolute or start with `~`, D-1225) and an optional comment that says where the file came from.
A pipeline writes the same kind of file (D-0976, slice W6); its paths stay relative to the project root, the one place D-1148 does not name. Since slice W5 the recipe itself
names no data file (D-0967): this file is the only place a template's data is named. When a session is made on this example data, every listed file is COPIED into the
session's own folder and the session reads only its copies (D-0966, D-1034); where there are no sessions (a script, a test of the engine) the engine reads the listed
files themselves (`DataOrchestrator.locate_dataset_file`; PROVISIONAL reading, W5).

The file:

    recipe_id: 1_test_data_ST22_dummy
    tables:
      Summary:
        path: ../data/1_test_data_ST22_dummy/test_data_Summary_20260307_105756.tsv
        comment: optional, where the file came from

The path check (PA01, only the shape: not empty, no web address, D-1225) applies to every path listed here (D-1022: it moved to this file; a recipe that names a path is
refused, S05, slice W5). A file must lie in an allowed folder (D-1596, `utils.data_folders`: the project folder, the folders of the deployment's `locations`, the folder of the pipeline data file; the caller hands them in); one that does not is refused with a plain line (this replaces, in part, D-1225). PROVISIONAL (Eve's additions of D-1225): `~` is the user's home folder; a
web address is refused for its table, the app does not download files.

PROVISIONAL (the builder's, the owner has not seen them): the key `tables`, the per-table keys `path` and `comment`, every sentence below. A listed table the template does
not have, a path that fails its check, or a file that is not there is named and nothing is imported for that table (D-0764); the rest of the file is used.

# @deps
# provides: constant:EXAMPLE_DATA_SUFFIX, function:example_data_file_of, function:is_example_data_file, class:ExampleEntry, class:ExampleData, function:read_example_data, function:example_data_text, function:rebased_text
# consumes: libs/utils/src/utils/recipe_paths.py (shape_problems), libs/utils/src/utils/data_folders.py (judge_data_path, refusal_line)
# consumed_by: libs/blueprint_arch/src/blueprint_arch/draft_session.py, app/modules/orchestrator.py, app/modules/example_data_use.py, app/modules/pipeline_data.py (W6, the same kind of file), app/modules/data_analysis_recipe_validator.py (find_data_analysis_recipes), app/src/bootloader.py, assets/scripts/move_data_paths.py, assets/scripts/check_recipe_ids.py, assets/scripts/gate_baseline.py (rebased_text)
# doc: .claude/design/session_workspace.md (W4), .claude/design/session_register.md (section 9o), .claude/knowledge/decision_ledger.md (D-1022, D-0967, D-0966)
# @end_deps
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Optional, Union

import yaml

from utils.data_folders import default_data_folders, judge_data_path, refusal_line
from utils.recipe_paths import shape_problems
from utils.strict_yaml import load_no_shortcuts

EXAMPLE_DATA_SUFFIX = ".data.yaml"      # D-1022: `<template id>.data.yaml`, next to the template


def example_data_file_of(template: Union[str, Path]) -> Path:
    """The example-data file paired with the template file `template` (`<folder>/<id>.yaml` -> `<folder>/<id>.data.yaml`)."""
    template = Path(template)
    return template.with_name(f"{template.stem}{EXAMPLE_DATA_SUFFIX}")


def is_example_data_file(path: Union[str, Path]) -> bool:
    """True for an example-data file (`*.data.yaml`): it lives in the folder of the templates and is NOT a recipe (every discovery of recipes leaves it out)."""
    return Path(path).name.endswith(EXAMPLE_DATA_SUFFIX)


@dataclass(frozen=True)
class ExampleEntry:
    """One table of an example-data file: the path as written (`text`, relative to the base the file is read with), the file it names (`path`), the optional comment, and why
    it cannot be used (`problem`, None when it can: the path passes its check and the file is there). `from_project` is the same file as a path relative to the project folder
    (`project_root`; without one the folder the app runs from) when it lies inside it, else the full path (what a record of the origin of a copy holds: it does not
    depend on the folder of the recipe); empty when the path was refused."""
    table: str
    text: str
    path: Optional[Path]
    comment: str = ""
    problem: Optional[str] = None
    from_project: str = ""

    @property
    def usable(self) -> bool:
        return self.problem is None


@dataclass(frozen=True)
class ExampleData:
    """What an example-data file says for its template: the entries per table (in the order of the template's tables when given), the tables of the template it names no
    file for, and the problems of the file as a whole (it is not there, not YAML, another template). `found` is False when the template has no example-data file."""
    recipe_id: str
    file: Path
    found: bool
    entries: dict = field(default_factory=dict)
    unlisted: tuple = ()
    problems: tuple = ()

    @property
    def usable_entries(self) -> dict:
        return {t: e for t, e in self.entries.items() if e.usable}


def _plain(value) -> str:
    return "" if value is None else str(value).strip()


def read_example_data(file: Union[str, Path], recipe_id: str, tables: Optional[Iterable[str]] = None, *, base: Optional[Union[str, Path]] = None,
                      allowed: Optional[Iterable[Union[str, Path]]] = None, what: str = "example-data file",
                      none_offered: str = "no example data is offered", import_offered: bool = False,
                      project: Optional[Union[str, Path]] = None) -> ExampleData:
    """Read the example-data file `file` of the template `recipe_id`. `tables`: the tables of the template (data, metadata, additional), so that a listed table the template
    does not have and a table it lists no file for are named; None: every listed table is taken. `base`: the folder a relative path starts at (default: the folder of `file`,
    that is the recipe's own folder, D-1148; a pipeline's file passes the project root); an absolute path and a `~` path ignore it (D-1225).
    `allowed`: the folders a listed data file may lie in, (D-1596; `utils.data_folders`; None: the project folder, that is the folder the app runs from): a file that ends outside them, after `..`
    and links are followed, is refused with one plain line that names it. Only the caller widens this (the app builds the folders from the deployment); a list cannot. `project`: the project folder the origin of a copy is counted from (`ExampleEntry.from_project`; the
    deployment's `project_root`; None: the folder the app runs from). `import_offered`: this app has Data Import, so the refusal line may point to it (D-1596). Never raises for the content of the file: every problem is a
    plain sentence (PROVISIONAL words). `what` and `none_offered` name the file and what follows from a problem of the whole file in those sentences: a pipeline's handoff (W6,
    D-0976) is the same kind of file, read here with its own words ("pipeline data file", "nothing is imported")."""
    file = Path(file)
    allowed = default_data_folders() if allowed is None else tuple(allowed)
    base = file.parent if base is None else Path(base)
    origin_root = os.path.realpath(os.getcwd() if project is None else project)
    wanted = list(tables) if tables is not None else None
    if not file.is_file():
        return ExampleData(recipe_id, file, False, unlisted=tuple(wanted or ()))
    name = file.name
    try:
        raw = load_no_shortcuts(file.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as exc:
        return ExampleData(recipe_id, file, True, unlisted=tuple(wanted or ()),
                           problems=(f"The {what} {name} cannot be read ({type(exc).__name__}: {exc}); {none_offered}.",))
    if not isinstance(raw, dict):
        return ExampleData(recipe_id, file, True, unlisted=tuple(wanted or ()),
                           problems=(f"The {what} {name} does not hold a mapping with recipe_id and tables; {none_offered}.",))
    named = _plain(raw.get("recipe_id"))
    if named != recipe_id:
        # D-0967: paired by the id, never by the file name alone
        return ExampleData(recipe_id, file, True, unlisted=tuple(wanted or ()),
                           problems=(f"The {what} {name} is for the template '{named or 'not named'}', not '{recipe_id}' (its recipe_id); {none_offered}.",))
    listed = raw.get("tables")
    if not isinstance(listed, dict):
        return ExampleData(recipe_id, file, True, unlisted=tuple(wanted or ()),
                           problems=(f"The {what} {name} has no 'tables' mapping (table: path); {none_offered}.",))
    problems: list[str] = []
    entries: dict[str, ExampleEntry] = {}
    order = (wanted or []) + [t for t in listed if wanted is None or t not in wanted]
    for table in order:
        if table not in listed:
            continue
        spec = listed[table]
        text = _plain(spec.get("path")) if isinstance(spec, dict) else _plain(spec)
        comment = _plain(spec.get("comment")) if isinstance(spec, dict) else ""
        if wanted is not None and table not in wanted:
            problems.append(f"The {what} {name} names the table '{table}', which the template does not have; it is not used.")
            continue
        shape = shape_problems(text)
        if shape:
            entries[table] = ExampleEntry(table, text, None, comment, f"its path is refused: {shape[0]}")
            continue
        path = Path(os.path.expanduser(text))
        if not path.is_absolute():
            path = base / path
        real = os.path.realpath(path)
        here = os.path.realpath(os.getcwd())
        if not judge_data_path(real, allowed):
            # D-1596: the line names the path as the user wrote it (and where it really ends when that differs)
            shown = text if os.path.normpath(os.path.join(os.fspath(base), os.path.expanduser(text))) == real else f"{text} (which ends at {real})"
            entries[table] = ExampleEntry(table, text, None, comment, refusal_line(shown, import_offered=import_offered))
            continue
        if ".." in Path(text).parts or path.is_absolute():
            # a message names the file the short way the app has always named it: from the folder the app runs from when the file is inside it, else without the `..` steps
            if real == here or real.startswith(here + os.sep):
                path = Path(os.path.relpath(real, here))
            elif ".." in Path(text).parts:
                path = Path(os.path.normpath(path))
        # the judged path is the opened path: the short form is kept only when no link lies on it (a link changed between the check and the read could not have an effect);
        # otherwise the entry holds `real`. The user still sees `text` as written.
        if os.path.realpath(path) != os.path.abspath(path):
            path = Path(real)
        # the record of the origin of a copy: from the project folder when the file lies inside it, else the full path (never written: `session_register.portable_path`)
        from_project = os.path.relpath(real, origin_root) if real == origin_root or real.startswith(origin_root + os.sep) else real
        if not path.is_file():
            entries[table] = ExampleEntry(table, text, path, comment, f"the file '{text}' is not there", from_project)
            continue
        entries[table] = ExampleEntry(table, text, path, comment, None, from_project)
    unlisted = tuple(t for t in (wanted or []) if t not in entries)
    return ExampleData(recipe_id, file, True, entries=entries, unlisted=unlisted, problems=tuple(problems))


def example_data_text(recipe_id: str, entries: dict, comments: Optional[dict] = None, *, relative_to: str = "the folder of the recipe") -> str:
    """The text of an example-data file for `recipe_id` with `entries` {table: path as written} (the writer of `assets/scripts/move_data_paths.py` and of the writers of a new
    template, W5; a pipeline writes the same form, W6). The tables keep the order given. `relative_to` names, in the header, the folder the paths start at (the recipe's own
    folder, D-1148; a pipeline's file says "the project root")."""
    comments = comments or {}
    lines = [f"# Example data of the data analysis template {recipe_id}. Not a recipe: HOME copies each file listed here into a session when the user",
             f"# chooses to continue on the example data. Paths are relative to {relative_to}.",
             yaml.safe_dump({"recipe_id": recipe_id}, sort_keys=False).rstrip(), "tables:"]
    for table, text in entries.items():
        lines.append(f"  {table}:")
        lines.append("    " + yaml.safe_dump({"path": str(text)}, sort_keys=False, width=10_000).rstrip())
        if comments.get(table):
            lines.append("    " + yaml.safe_dump({"comment": str(comments[table])}, sort_keys=False, width=10_000).rstrip())
    return "\n".join(lines) + "\n"


def rebased_text(text: str, from_folder: Union[str, Path], to_folder: Union[str, Path]) -> str:
    """The text of an example-data file moved from `from_folder` to `to_folder`: every `path:` line is written again from the new folder, so that it names the same data
    file as before (paths start at the recipe's own folder, D-1148). Every other line is kept as written. A path that cannot be written relative (another drive on Windows)
    is kept as it was."""
    import re
    from_folder, to_folder = Path(from_folder).resolve(), Path(to_folder).resolve()
    for old in sorted({m.group(1).strip() for m in re.finditer(r"^\s+path: (\S.*)$", text, re.M)}, key=len, reverse=True):
        try:
            new = Path(os.path.relpath((from_folder / old).resolve(), to_folder)).as_posix()
        except ValueError:
            continue
        text = re.sub(rf"^(\s+path: ){re.escape(old)}\s*$", lambda m, new=new: m.group(1) + new, text, flags=re.M)
    return text


def with_table_added(text: str, table: str, path_text: str, comment: Optional[str] = None) -> str:
    """The text of an example-data file with one more table listed (W5: a BLUEPRINT branch of a table reads the same file as its base, D-0967). The entry is appended
    under `tables` and every line of the file is kept as written (its comments too); when the text cannot be appended to (`tables` is not the last key), it is written
    again in the standard form. Raises ValueError when the table is already listed or the text is not an example-data file."""
    raw = load_no_shortcuts(text) or {}
    if not isinstance(raw, dict) or not isinstance(raw.get("tables"), dict) or not raw.get("recipe_id"):
        raise ValueError("this is not an example-data file (it needs recipe_id and tables)")
    if table in raw["tables"]:
        raise ValueError(f"the example-data file already lists the table {table!r}")
    entry = [f"  {table}:", "    " + yaml.safe_dump({"path": str(path_text)}, sort_keys=False, width=10_000).rstrip()]
    if comment:
        entry.append("    " + yaml.safe_dump({"comment": str(comment)}, sort_keys=False, width=10_000).rstrip())
    appended = text.rstrip("\n") + "\n" + "\n".join(entry) + "\n"
    try:
        parsed = load_no_shortcuts(appended) or {}
    except yaml.YAMLError:
        parsed = {}
    if isinstance(parsed, dict) and list((parsed.get("tables") or {})) == [*raw["tables"], table] and {k: v for k, v in parsed.items() if k != "tables"} == {k: v for k, v in raw.items() if k != "tables"}:
        return appended
    entries = {t: (body or {}).get("path") for t, body in raw["tables"].items() if isinstance(body, dict)}
    comments = {t: (body or {}).get("comment") for t, body in raw["tables"].items() if isinstance(body, dict) and body.get("comment")}
    return example_data_text(str(raw["recipe_id"]), {**entries, table: path_text}, {**comments, **({table: comment} if comment else {})})
