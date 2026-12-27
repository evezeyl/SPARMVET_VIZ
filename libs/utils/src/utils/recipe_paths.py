"""The paths an example-data file may name: the shape rule (PA01), a pure function.

A path of an example-data file is relative to the folder of the recipe (D-1148), absolute, or starts with `~` (the user's home folder, PROVISIONAL); a relative path may go up
with `..`. This shape check does not say where the file may lie: the file must end in an allowed folder (D-1596, `utils.data_folders`, judged by `read_example_data`; D-1225's "any path" is
replaced in part). The ban on absolute paths is for code only. PA01 refuses only what is not a path of a local file: an empty or non-text path, a null character, and a web address (http, https, ftp, file:; PROVISIONAL: the app
does not download files).

# @deps
# provides: function:shape_problems
# consumed_by: libs/utils/tests/test_recipe_paths.py, libs/utils/src/utils/example_data.py
# doc: .claude/design/recipe_format_spec.md (section 15; check PA01; decisions DEC30, D-1225)
# @end_deps
"""
import re
from typing import List

_URL = re.compile(r"^([A-Za-z][A-Za-z0-9+.\-]*://|(https?|ftp|file):)", re.IGNORECASE)


def shape_problems(path) -> List[str]:
    """Why a path is refused by its shape, as 'what is wrong. Fix: what to write'; an empty list means the shape is fine. Relative (also with `..`), absolute and `~` paths are fine
    (D-1225)."""
    if not isinstance(path, str) or not path.strip():
        return ["the path is empty or is not text. Fix: write the path of the file, for example ../data/a.tsv"]
    if "\x00" in path:
        return ["the path contains a null character. Fix: write a plain path"]
    if _URL.match(path.strip()):
        return [f"{path!r} is a web address, and the app does not download files. Fix: download the file and write its path on the computer that runs the app"]
    return []
