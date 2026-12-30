"""What a read of a text file tells the user: the separator it used, the number of columns it got, and a caution when it got one (TL-READ-DELIM-1; D-0050).

HOME's Data Import and BLUEPRINT judge a file by its NAME (`.tsv` is read, `.csv` is refused: `app/shared/file_check.py`, D-1000, D-1628); what a `.tsv` holds is not
judged, so BLUEPRINT reads a comma or semicolon file named `.tsv` with a tab. TEST_LAB's Dummy data and Anonymise take the separator from the name (`.csv`: a comma).
A file whose columns are separated by something else then gives ONE column and nothing says so. This module is the one place that says it: the same words everywhere, so no screen has a rule of its own.

A file with really one column (a list of ids) is valid: a reader that only tells gives a caution, never a refusal. `looks_like` names the other separator when
the header line holds one outside quotes. No file is read again with another separator: the app never takes one by itself. When there is more than one other
separator, all are named and the person decides. What to do next (`way_out`) is the caller's sentence, said only when another separator is there.

TEST_LAB's Dummy data and Anonymise make files from what they read, so they refuse (`require_columns`) when the app cannot be sure how the file is separated:
  1. the read gave one column and the first line holds a tab, a comma or a semicolon outside quotes; or
  2. another separator splits the header and every line under it into the same number of columns, two or more. Looked for: tab, comma, semicolon and vertical bar;
     a space (a run of spaces counts once) only when the read gave one column, because spaces are common inside names and texts.
A quote opens a quoted cell at the start of a cell, so a column name written in double quotes is never split: that is how a user says that a sign belongs to the name.
What is NOT found: a file whose lines do not all hold the same number of columns under the real separator, and a separator that is not in the list.
The words are PROVISIONAL.

Standard library and `utils.text_encoding` (UTF-16 without a mark); no write. `read_note` and `note_of_file` read the first line; `require_columns` can read the whole file.

# @deps
# provides: function:read_note, function:note_of_file, function:require_columns, function:columns_by, function:other_separators_sentence, class:ReadNote, class:SeparatorMisread, constant:SEPARATOR_NAMES, constant:NAME_THE_SEPARATOR_IN_TEST_LAB, constant:NAME_THE_SEPARATOR_ON_THE_COMMAND_LINE
# consumes: libs/utils/src/utils/text_encoding.py (utf16_codec)
# consumed_by: app/blueprint/scaffold.py, app/blueprint/screen_model.py, libs/test_lab/src/test_lab/dummy.py, libs/test_lab/src/test_lab/anonymiser.py, app/handlers/test_lab_handlers.py, libs/utils/tests/test_read_note_cases.py, libs/utils/tests/test_read_note.py, libs/utils/tests/test_read_note_one_separator.py, libs/test_lab/tests/test_separator_doubt.py
# doc: .claude/design/spaces/TEST_LAB.md (section 13), .claude/design/spaces/BLUEPRINT.md (section 14.2), .claude/knowledge/decision_ledger.md (D-0050, D-1000)
# @end_deps
"""
import codecs
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator, Optional, Union

from utils import text_encoding

SEPARATOR_NAMES = {"\t": "a tab", ",": "a comma", ";": "a semicolon"}
# the way out of TEST_LAB's tools that take the separator from the file name (PROVISIONAL words)
NAME_THE_SEPARATOR_IN_TEST_LAB = 'Use "Prepare and check files": you name the separator there and it writes a tab-separated copy. Then use the copy here.'
NAME_THE_SEPARATOR_ON_THE_COMMAND_LINE = ("Check which separator the file has and give it with --separator (tab, comma or semicolon; without the option a .csv "
                                          "file is read with a comma and any other with a tab).")      # true also when the option was given
_SAVE_WITH_TABS = "Save the file with tabs between the columns, in the program that made it, and use that file."      # no tool takes a vertical bar or a space
_LOOKED_FOR = {**SEPARATOR_NAMES, "|": "a vertical bar", " ": "a space"}
_LINE_END = re.compile(r"\r\n|\r|\n")


class SeparatorMisread(ValueError):
    """The app cannot be sure how a file is separated: it was read with one separator and another one is there too (`require_columns`)."""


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
            for text in _LINE_END.split(raw.decode("utf-8", errors="replace").lstrip("\ufeff")):      # a file may end its lines with CR only
                if text.strip():
                    return text
    return ""


def _text(path: Union[str, Path], encoding: str) -> str:
    """The whole file as text, with the encoding the reader used."""
    codec = codecs.lookup(encoding).name
    if codec == "utf-16":
        codec = text_encoding.utf16_codec(path)
    return Path(path).read_bytes().decode(codec, errors="replace").lstrip("\ufeff")


def _widths(text: str, used: str, other: str, quotes: bool) -> Iterator[Optional[int]]:
    """The number of columns `other` would give, line by line (lines with nothing but separators are not counted). A quoted line break stays in its line. The
    last item is None when a quote was never closed. A run of spaces, and spaces at the ends of a line, are not columns."""
    signs, filled, at_start, quoted, i = 0, False, True, False, 0
    size = len(text)
    while i < size:
        ch = text[i]
        if quoted:
            if ch == '"':
                if text[i + 1:i + 2] == '"':
                    i += 2
                    continue
                quoted = False
        elif ch == "\n" or ch == "\r":
            if filled:
                yield signs + 1
            signs, filled, at_start = 0, False, True
        elif ch == other:
            if other != " " or (filled and text[i + 1:i + 2] not in ("", " ", "\r", "\n")):
                signs += 1
            at_start = True
        elif ch == used:
            at_start = True
        else:
            quoted = quotes and at_start and ch == '"'
            filled, at_start = True, False
        i += 1
    if quoted:
        yield None
    elif filled:
        yield signs + 1


def columns_by(text: str, used: str, other: str, *, quotes: bool = True) -> int:
    """The number of columns when `other` splits the header AND every line under it into that same number, two or more; else 0. A file with no line under its
    header gives 0: there is nothing to compare. `used` is the separator the file was read with: a quote opens a quoted cell at the start of a cell of either."""
    widths = _widths(text, used, other, quotes)
    first = next(widths, None)
    if first is None:
        return columns_by(text, used, other, quotes=False) if quotes and text.count('"') else 0
    if first < 2:
        return 0
    lines = 0
    for width in widths:
        if width is None:                                  # a quote never closed under these separators: judge the signs as they stand
            return columns_by(text, used, other, quotes=False)
        if width != first:
            return 0
        lines += 1
    return first if lines else 0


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


def require_columns(path: Union[str, Path], columns: int, *, file_name: Optional[str] = None, separator: str = "\t", way_out: str = "",
                    encoding: str = "utf-8") -> None:
    """For a reader that makes a file from what it read and so cannot only warn (`test_lab.dummy`, `test_lab.anonymiser`): raise `SeparatorMisread` when the app
    cannot be sure how the file is separated (the two cases are in the module docstring). `columns` is what the read gave; `file_name` is the name the user knows."""
    text = _text(path, encoding)
    header = next((line for line in _LINE_END.split(text) if line.strip()), "")
    name = file_name or Path(path).name
    named_in_header = columns == 1 and bool(_held(header, separator))
    looked_for = [s for s in _LOOKED_FOR if s != separator and (s != " " or columns == 1)]
    found = {} if named_in_header else {s: n for s in looked_for if (n := columns_by(text, separator, s))}
    if not named_in_header and not found:
        return
    if way_out and not named_in_header and not any(s in SEPARATOR_NAMES for s in found):
        way_out = _SAVE_WITH_TABS
    one_column = "If the file really has one column, put the column name in double quotes."
    if named_in_header:
        raise SeparatorMisread(f"{read_note(name, separator, columns, header, way_out=way_out).sentence} {one_column}")
    splits = " and ".join(f"{_LOOKED_FOR[s]} splits every line into {n} columns" for s, n in found.items())
    said = ReadNote(name, separator, columns, None).said
    signs = " or ".join(_LOOKED_FOR[s] for s in found)
    refusal = f"{said} But {splits} too, so the app cannot tell what separates the columns."
    if columns == 1:
        raise SeparatorMisread(f"{f'{refusal} {way_out}'.rstrip()} {one_column}")
    # the quoted name first: for a right file, naming the same separator again (the way out) would be refused with the same words
    used = SEPARATOR_NAMES.get(separator, "the separator used")
    quoted = f"If {used} is right, put every column name that holds {signs} in double quotes."
    otherwise = f" If {used} is not what separates the columns: {way_out}" if way_out else ""
    raise SeparatorMisread(f"{refusal} {quoted}{otherwise}")


def other_separators_sentence(path: Union[str, Path], separator: str, *, way_out: str = "") -> str:
    """For a read that gave SEVERAL columns and then rows of another width: the sentence that says the first line holds another separator too, else ""."""
    held = _held(_header_line(path), separator)
    if not held:
        return ""
    return (f" The first line also holds {_counted(held)}, and the file was read with {SEPARATOR_NAMES.get(separator, 'the one used')} as the separator: "
            f"check which one separates the columns. {way_out}").rstrip()
