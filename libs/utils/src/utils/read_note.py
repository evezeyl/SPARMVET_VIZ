"""What a read of a text file tells the user: the separator it used, the number of columns it got, and a caution when it got one (TL-READ-DELIM-1; D-0050).

HOME's Data Import and BLUEPRINT judge a file by its NAME (`.tsv` is read, `.csv` is refused: `app/shared/file_check.py`, D-1000, D-1628); what a `.tsv` holds is not
judged, so BLUEPRINT reads a comma or semicolon file named `.tsv` with a tab. TEST_LAB's Dummy data and Anonymise take the separator from the name (`.csv`: a comma).
A file whose columns are separated by something else then gives ONE column and nothing says so. This module is the one place that says it: the same words everywhere, so no screen has a rule of its own.

A file with really one column (a list of ids) is valid: it gets a caution, never a refusal. `looks_like` names the other separator when the header line holds one
outside quotes; only TEST_LAB's Dummy data and Anonymise, which would otherwise make wrong files from it, use it to refuse. No file is read again with another
separator: the app never takes one by itself. When the header line holds more than one other separator, all are named and the person decides. What to do next
(`way_out`) is the caller's sentence, said only when another separator is there. The words are PROVISIONAL.

Standard library only; no write; the file is only read (its first line).

# @deps
# provides: function:read_note, function:note_of_file, function:require_columns, function:other_separators_sentence, class:ReadNote, class:SeparatorMisread, constant:SEPARATOR_NAMES, constant:NAME_THE_SEPARATOR_IN_TEST_LAB
# consumes: -
# consumed_by: app/blueprint/scaffold.py, app/blueprint/screen_model.py, libs/test_lab/src/test_lab/dummy.py, libs/test_lab/src/test_lab/anonymiser.py, app/handlers/test_lab_handlers.py, libs/utils/tests/test_read_note_cases.py, libs/utils/tests/test_read_note.py
# doc: .claude/design/spaces/TEST_LAB.md (section 13), .claude/design/spaces/BLUEPRINT.md (section 14.2), .claude/knowledge/decision_ledger.md (D-0050, D-1000)
# @end_deps
"""
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Union

SEPARATOR_NAMES = {"\t": "a tab", ",": "a comma", ";": "a semicolon"}
# the way out of TEST_LAB's tools that take the separator from the file name (PROVISIONAL words)
NAME_THE_SEPARATOR_IN_TEST_LAB = 'Use "Prepare and check files": you name the separator there and it writes a tab-separated copy. Then use the copy here.'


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


def _held(header_line: str, separator: str) -> dict:
    """{another separator: how often it stands outside quotes in the header line}, the most frequent first; empty when there is none."""
    counts = {s: _count_outside_quotes(header_line, s) for s in SEPARATOR_NAMES if s != separator}
    return {s: n for s, n in sorted(counts.items(), key=lambda item: -item[1]) if n}


def _counted(held: dict) -> str:
    return " and ".join(f"{n} {SEPARATOR_NAMES[s].split()[-1]}{'' if n == 1 else 's'}" for s, n in held.items())


def read_note(file_name: str, separator: str, columns: int, header_line: str, *, way_out: str = "") -> ReadNote:
    """The note of a read that gave `columns` columns from a file whose first line is `header_line`. A caution only when there are fewer than two columns.
    `way_out`: what to do when another separator is there, in the words of the screen that shows the note."""
    if columns >= 2:
        return ReadNote(file_name, separator, columns, None)
    if columns < 1:
        return ReadNote(file_name, separator, 0, "The file gave no column: is it empty?")
    used = SEPARATOR_NAMES.get(separator, "the one used")
    held = _held(header_line, separator)
    if held:
        other = next(iter(held))
        if len(held) == 1:
            question = (f"Its first line holds {_counted(held)}: is the separator {SEPARATOR_NAMES[other]}, not {used}? "
                        f"The columns would then be {held[other] + 1}.")
        else:
            question = (f"Its first line holds {_counted(held)}: which of them, if any, separates the columns? Only you can tell; "
                        "the app does not take one by itself.")
        return ReadNote(file_name, separator, columns, f"{question} {way_out}".rstrip(), looks_like=other)
    rest = " or ".join(name for s, name in SEPARATOR_NAMES.items() if s != separator)
    caution = f"Is the separator {used} or another one ({rest})? If the file really holds one column, for example a list of ids, this is right."
    return ReadNote(file_name, separator, columns, caution)


def note_of_file(path: Union[str, Path], columns: int, *, file_name: Optional[str] = None, separator: str = "\t", way_out: str = "") -> ReadNote:
    """`read_note` for a file on disk: reads only its first line."""
    return read_note(file_name or Path(path).name, separator, columns, _header_line(path), way_out=way_out)


def require_columns(path: Union[str, Path], columns: int, *, file_name: Optional[str] = None, separator: str = "\t", way_out: str = "") -> None:
    """For a reader that makes a file from what it read and so cannot only warn (`test_lab.dummy`, `test_lab.anonymiser`): raise `SeparatorMisread` when the read
    gave one column and the first line holds another separator. A file with really one column, and no other separator in its first line, passes."""
    note = note_of_file(path, columns, file_name=file_name, separator=separator, way_out=way_out)
    if note.looks_like is not None:
        raise SeparatorMisread(note.sentence)


def other_separators_sentence(path: Union[str, Path], separator: str) -> str:
    """For a read that gave SEVERAL columns and then rows of another width: the sentence that says the first line holds another separator too, else ""."""
    held = _held(_header_line(path), separator)
    if not held:
        return ""
    return (f" The first line also holds {_counted(held)}, and the file was read with {SEPARATOR_NAMES.get(separator, 'the one used')} as the separator: "
            "check which one separates the columns.")
