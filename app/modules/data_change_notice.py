"""
@deps
provides: function:data_files_changed_notice, function:notice_after_data_change, function:data_change_notice_for, function:read_other_data_notice, const:EDITED, const:OTHER_DATA, const:NO_DATA, const:SAME
consumed_by: app/handlers/home_theater.py, app/tests/test_data_change_notice.py
doc: .claude/knowledge/architecture_decisions.md#adr-089
@end_deps

The sentence HOME shows when a source data file changed on disk (STALE-KEY-STORE-1). Pure text, no Shiny.

Which of the cases is it (walk W6): a hash that differs does not mean that a FILE changed. `data_change` tells a file edited in place (the old sentence), other files with other content
(a view that went from a session's copy to the recipe's data: a sentence of its own), other files with the same content (nothing to say) and no file at all (the data went away: no file changed).

The sentence for a table built while its inputs changed is the build's own words and lives with the build: `app.shared.build.inputs_changed_during_build_notice`
(BP-S8b, design round 2, "data changed during a build").

Before, it said "re-assembling". Nothing re-assembled: HOME computes the keys of its view once and keeps them, so the
tables on screen still come from the earlier files, and the export is refused until the page is reloaded
(`export_handlers.changed_since_view`). The two cases below say what really happens.
"""
from typing import Mapping


def data_files_changed_notice(view_follows_the_data: bool) -> str:
    """What happened, then what the user can do (`Suggestion: ...`).

    view_follows_the_data: True when the keys of the view already describe the files now on disk, which is the case after
    a Data Import in this session (the import raises the refresh that recomputes them); False when the file changed by
    another way (an editor, a pipeline, another session) and the view still holds the keys of the earlier files.
    """
    if view_follows_the_data:
        return ("A source data file of this project changed. The tables and plots are rebuilt from the new files. "
                "Suggestion: check the new values in the data table.")
    return ("A source data file of this project changed after this page was loaded. The tables and plots on screen can "
            "still come from the earlier file, and the export is refused until the page is reloaded. "
            "Suggestion: reload the page (F5) to read the current files.")


def notice_after_data_change(view_data_batch_hash: str | None, new_data_batch_hash: str) -> str:
    """The sentence for a data file that changed: does the view already follow the data on disk?

    `view_data_batch_hash` is the data hash of the keys the view holds (None when they could not be read: then the view is
    taken as behind, the careful answer). The view follows when its keys describe the files now on disk, which is the case
    after a Data Import of this session.
    """
    return data_files_changed_notice(view_data_batch_hash is not None and view_data_batch_hash == new_data_batch_hash)



# What happened to the files the view reads (walk W6). A hash that differs does not say that a FILE changed: the view may read OTHER files (the session's own copy, the data of the recipe) or none.
SAME = "same"
EDITED = "edited"          # the same files are read and their content is not the same: a file changed under the view
OTHER_DATA = "other_data"   # the view reads other files than before and their content is not the same
NO_DATA = "no_data"         # the view reads no file now: the data went away (a session deleted, no example data yet); no file changed
MISSING_FILE = "missing_file"   # a file the view reads is not there (hash `MISSING:<id>`): "a file changed ... rebuilt" would be untrue. HOME's gate names a missing file only when a recipe is chosen (bootloader.data_status), so this sentence names it


def data_change(previous: Mapping[str, Mapping[str, str]] | None, now: Mapping[str, Mapping[str, str]]) -> str:
    """Which of the cases the files read before and now (`{table: {"path", "sha256"}}`, `session_manager.files_now`) are in.

    No file now: `NO_DATA`. The same content in every table that is read now: `SAME` (whatever the paths: nothing a result is made from changed). Otherwise, when the tables and their paths are the
    same as before: `EDITED`; when the view reads other tables or other paths: `OTHER_DATA`. Nothing known about the earlier files: `EDITED` (the careful answer: the old notice)."""
    if not now:
        return NO_DATA
    if any(str(v.get("sha256", "")).startswith("MISSING:") for v in now.values()):
        return MISSING_FILE
    if previous is None or not previous:
        return EDITED
    if set(previous) == set(now) and all(previous[t].get("sha256") == now[t].get("sha256") for t in now):
        return SAME
    same_files = set(previous) == set(now) and all(previous[t].get("path") == now[t].get("path") for t in now)
    return EDITED if same_files else OTHER_DATA


def read_other_data_notice(previous: Mapping[str, Mapping[str, str]], now: Mapping[str, Mapping[str, str]], view_follows_the_data: bool = True) -> str:
    """The words for `OTHER_DATA`: the view reads other files now (an upload, a metadata update, a Restore, a pipeline file at another path, a session deleted so that the recipe's own files are read),
    which tables hold other content, and which tables are not read any more. When the view is behind the data (its keys are those of the earlier files) the words say so, as the notice of an edited file does (PROVISIONAL words)."""
    differing = sorted(t for t in now if t not in previous or previous[t].get("sha256") != now[t].get("sha256"))
    gone = sorted(t for t in previous if t not in now)

    def listed(names):
        return ", ".join(names[:3]) + (f" and {len(names) - 3} more" if len(names) > 3 else "")
    parts = []
    if differing:
        parts.append(f"{len(differing)} of its {len(now)} table(s) hold other content: {listed(differing)}")
    if gone:
        parts.append(f"{len(gone)} table(s) are not read any more: {listed(gone)}")
    head = "This view now reads other data files than before: " + "; ".join(parts) + ". "
    if view_follows_the_data:
        return head + "The tables and plots are built from these files. Suggestion: check the values in the data table."
    return (head + "The tables and plots on screen can still come from the earlier files, and the export is refused until the page is reloaded. "
            "Suggestion: reload the page (F5) to read the current files.")


def missing_file_notice(now: Mapping[str, Mapping[str, str]], view_follows_the_data: bool) -> str:
    """The words for `MISSING_FILE`: which file is not there, what that does to the tables on screen, what to do (PROVISIONAL words)."""
    gone = sorted(t for t, f in now.items() if str(f.get("sha256", "")).startswith("MISSING:"))
    named = ", ".join(f"{t} ({now[t].get('path')})" for t in gone[:3]) + (f" and {len(gone) - 3} more" if len(gone) > 3 else "")
    head = f"A data file of this project is missing: {named}. "
    if view_follows_the_data:
        return head + "The tables that read it cannot be built. Suggestion: put the file back, then reload the page (F5)."
    return (head + "The tables and plots on screen can still come from the earlier file, and the export is refused until the file is back and the page is reloaded. "
            "Suggestion: put the file back, then reload the page (F5).")


def data_change_notice_for(previous: Mapping[str, Mapping[str, str]] | None, now: Mapping[str, Mapping[str, str]],
                           view_data_batch_hash: str | None, new_data_batch_hash: str) -> str | None:
    """The notice a change of the files read deserves, or None when nothing a result is made from changed or when no file is read now (the deletion or the question of the example data says that)."""
    kind = data_change(previous, now)
    if kind == EDITED:
        return notice_after_data_change(view_data_batch_hash, new_data_batch_hash)
    if kind == MISSING_FILE:
        return missing_file_notice(now, view_data_batch_hash is not None and view_data_batch_hash == new_data_batch_hash)
    if kind == OTHER_DATA:
        return read_other_data_notice(previous or {}, now, view_data_batch_hash is not None and view_data_batch_hash == new_data_batch_hash)
    return None
