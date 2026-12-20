"""What a read of a text file tells the user: the separator it used, the number of columns it got, and a caution when it got one (TL-READ-DELIM-1; D-0050).

HOME's Data Import judges a file by its NAME (`.tsv` is read, `.csv` is refused: `app/shared/file_check.py`, D-1000). A reader that is given a file without that
judgment (BLUEPRINT's "New recipe from data files", the old TEST_LAB tools) reads it with a tab; a comma or semicolon file then gives ONE column and nothing
says so. This module is the one place that says it: the same words everywhere, so no screen has a rule of its own.

A file with really one column (a list of ids) is valid: it gets a caution, never a refusal. `looks_like` names the other separator when the header line holds one
outside quotes; only the old TEST_LAB tools, which have no place to show a caution until TL10, use it to refuse. The words are PROVISIONAL.

Standard library only; no write; the file is only read (its first line).

# @deps
# provides: function:read_note, function:note_of_file, function:require_columns, class:ReadNote, class:SeparatorMisread, constant:SEPARATOR_NAMES
# consumes: -
# consumed_by: app/blueprint/scaffold.py, app/blueprint/screen.py, libs/test_lab/src/test_lab/bootstrapper.py, libs/test_lab/src/test_lab/scaffolder.py, libs/test_lab/src/test_lab/aqua_synthesizer.py, libs/utils/tests/test_read_note.py
# doc: .claude/design/spaces/TEST_LAB.md (section 13), .claude/design/spaces/BLUEPRINT.md (section 14.2), .claude/knowledge/decision_ledger.md (D-0050, D-1000)
# @end_deps
"""
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Union

SEPARATOR_NAMES = {"\t": "a tab", ",": "a comma", ";": "a semicolon"}


class SeparatorMisread(ValueError):
    """A file was read with one separator and its first line holds another one: the read gave one column that is probably several."""


@dataclass(frozen=True)
class ReadNote:
    """What one read did: `file` (the name shown), the separator used, the columns it got, and the caution (None when there is nothing to say)."""
    file: str
    separator: str
    columns: int
    caution: Optional[str]
    looks_like: Optional[str] = None            # another separator that the first line holds outside quotes, when the read gave one column

    @property
    def said(self) -> str:
        """The one line of the read: the file, the separator, the number of columns."""
        word = SEPARATOR_NAMES.get(self.separator, repr(self.separator))
        return f"'{self.file}' was read with {word} as the separator and gave {self.columns} column{'' if self.columns == 1 else 's'}."

    @property
    def sentence(self) -> str:
        """The read and, when there is one, its caution, in one text."""
        return f"{self.said} {self.caution}" if self.caution else self.said


def _count_outside_quotes(line: str, separator: str) -> int:
    count, inside = 0, False
    for ch in line:
        if ch == '"':
            inside = not inside
        elif ch == separator and not inside:
            count += 1
    return count


def _header_line(path: Union[str, Path]) -> str:
    """The first line that holds something (an empty line before the header is skipped, as the readers skip it); undecodable bytes do not stop the read."""
    with open(path, "rb") as handle:
        for raw in handle:
            text = raw.decode("utf-8", errors="replace").lstrip("\ufeff").rstrip("\r\n")
            if text.strip():
                return text
    return ""


def read_note(file_name: str, separator: str, columns: int, header_line: str) -> ReadNote:
    """The note of a read that gave `columns` columns from a file whose first line is `header_line`. A caution only when there are fewer than two columns."""
    if columns >= 2:
        return ReadNote(file_name, separator, columns, None)
    if columns < 1:
        return ReadNote(file_name, separator, 0, "The file gave no column: is it empty?")
    others = [s for s in SEPARATOR_NAMES if s != separator and _count_outside_quotes(header_line, s)]
    if others:
        other = max(others, key=lambda s: _count_outside_quotes(header_line, s))
        n = _count_outside_quotes(header_line, other)
        word = SEPARATOR_NAMES[other]
        caution = (f"Its first line holds {n} {word.split()[-1]}{'' if n == 1 else 's'}: is the separator {word}, not {SEPARATOR_NAMES.get(separator, 'the one used')}? "
                   f"The columns would then be {n + 1}. This app reads tab-separated files (.tsv): convert the file and add it again.")
        return ReadNote(file_name, separator, columns, caution, looks_like=other)
    caution = (f"Is the separator {SEPARATOR_NAMES.get(separator, 'the one used')} or another one (a comma or a semicolon)? "
               "If the file really holds one column, for example a list of ids, this is right.")
    return ReadNote(file_name, separator, columns, caution)


def note_of_file(path: Union[str, Path], columns: int, *, file_name: Optional[str] = None, separator: str = "\t") -> ReadNote:
    """`read_note` for a file on disk: reads only its first line."""
    return read_note(file_name or Path(path).name, separator, columns, _header_line(path))


def require_columns(path: Union[str, Path], columns: int, *, file_name: Optional[str] = None, separator: str = "\t") -> None:
    """For the old TEST_LAB readers (until TL10), which have no place to show a caution: raise `SeparatorMisread` when the read gave one column and the first line holds another
    separator. A file with really one column, and no other separator in its first line, passes."""
    note = note_of_file(path, columns, file_name=file_name, separator=separator)
    if note.looks_like is not None:
        raise SeparatorMisread(note.sentence)
