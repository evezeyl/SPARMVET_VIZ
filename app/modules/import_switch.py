"""The switches of the two imports of a finished result (D-1322, D-1334; words PROVISIONAL).

Two kinds: the bundle import (the control of the Export panel) and the session zip import (the control of the Session panel).
Each is one app features flag, set per setup and lockable by the deployment (`app_features_override`). A flag that is not written counts as on.
Off means the control is not created (positive inclusion, ADR-071) and the server refuses a request that reaches the handler anyway: both
go through the one question `import_allowed` and the one sentence `import_refusal`. Data Import has its own settings (`data_ingestion_enabled`,
`metadata_ingestion_enabled`) and is not touched here. No Shiny import: usable from tests and scripts.

# @deps
# provides: rule:import_switch
# consumes: config/app_features/*.yaml (bundle_import_enabled, session_zip_import_enabled)
# consumed_by: app/handlers/session_handlers.py, app/handlers/export_handlers.py
# doc: .claude/rules/rules_app_features_flags.md
# @end_deps
"""
from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass

from utils.id_completion import METADATA_ID

IMPORT_KINDS: dict[str, str] = {
    "bundle": "bundle_import_enabled",
    "session_zip": "session_zip_import_enabled",
}

# What is said in place of "upload a file" and of "the Session panel" where the setup has neither (PROVISIONAL words).
DATA_UPLOAD_OFF = "This app is set up without the upload of data files. Suggestion: ask the person who runs this app to allow it."
ASK_FOR_UPLOAD = "ask the person who runs this app to allow the upload of data files"
NO_SESSION_PANEL = "This app has no Session panel. Suggestion: ask the person who runs this app."

# Some of the missing tables can be uploaded here and some cannot (`upload_way`, `some=`; PROVISIONAL words).
SOME_UPLOADABLE = "In the Data Import panel you can upload a file for {offered} only. For {others}: " + DATA_UPLOAD_OFF
# For a sentence that is the same in every setup and names the Session panel (PROVISIONAL words).
WHERE_NO_SESSION_PANEL = "(where this app has no Session panel, ask the person who runs it)"


@dataclass(frozen=True)
class Uploads:
    """What the Data Import of this setup accepts: the data tables (`data_ingestion_enabled`) and the metadata (`metadata_ingestion_enabled`), each with its own switch."""
    data: bool = False
    metadata: bool = False

    @classmethod
    def of_setup(cls, is_enabled: Callable[[str], bool]) -> "Uploads":
        return cls(bool(is_enabled("data_ingestion_enabled")), bool(is_enabled("metadata_ingestion_enabled")))

    def of(self, table: str) -> bool:
        return self.metadata if table == METADATA_ID else self.data


def upload_way(tables: Iterable[str], uploads: Uploads, *, every: str, none: str, some: str) -> str:
    """The sentence about the files of `tables`, by the switch of each table: `every` when all of them can be uploaded here, `none` when none can, else `some` with
    `{offered}` and `{others}` filled with the table names. With no table named, the data switch decides."""
    tables = sorted(set(tables))
    offered = [t for t in tables if uploads.of(t)]
    if len(offered) == len(tables):
        return every if (tables or uploads.data) else none
    if not offered:
        return none
    quoted = lambda names: ", ".join(f"'{t}'" for t in names)
    return some.format(offered=quoted(offered), others=quoted([t for t in tables if t not in offered]))


_KIND_WORDS = {"bundle": "a reproducibility bundle", "session_zip": "a session zip"}


def import_allowed(is_enabled: Callable[[str], bool], kind: str) -> bool:
    """True when this kind of import is switched on in this setup. An unknown kind is a bug, not a default."""
    return bool(is_enabled(IMPORT_KINDS[kind]))


def import_refusal(is_enabled: Callable[[str], bool], kind: str) -> str | None:
    """The plain sentence that says an import is refused here, or None when the import is allowed."""
    if import_allowed(is_enabled, kind):
        return None
    return (f"This setup does not accept the import of {_KIND_WORDS[kind]}, so nothing was imported. "
            f"Suggestion: ask the person who runs this app to switch {IMPORT_KINDS[kind]} on in the deployment.")
