"""The words of the TEST_LAB screen (design `.claude/design/spaces/TEST_LAB.md` section 4.3).

The texts that Eve read and approved (2026-12-12, D-1289: texts 1 to 18) are written here word for word, with the names of the files, lines and counts put in. A sentence that no
approved text covers (a header item, a kind of item the table has no row for, the buttons, the step names) is PROVISIONAL and marked so in the function that makes it. Pure
functions, no Shiny, so that a test reads the words without a browser.

# @deps
# provides: function:encoding_proposal, function:encoding_fails, function:latin1_warning, function:automatic_line, function:refusal, function:written, function:write_line
# consumes: standard library
# consumed_by: app/testlab/model.py, app/testlab/screen.py, app/tests/test_testlab_words.py
# doc: .claude/design/spaces/TEST_LAB.md (section 4.3), D-1289
# @end_deps
"""
from __future__ import annotations

from typing import Optional, Sequence

TITLE = "TEST LAB"
SUBTITLE = "Prepare files for HOME"          # PROVISIONAL (design 4.1, 3.5)
ENTRY = "Prepare and check files"

# The explanation at the top of the central panel (Eve's answer to item 333, 2026-12-23; PROVISIONAL words, word for word).
TOOL_TITLE = "Prepare and check files."
TOOL_INTRO = ("Check that your data files are clean and ready to use in HOME. Add one or more files, the metadata file too: it is often where the problems are. "
              "The app looks at the ids and fields of all the files together, shows each problem as an item, and you decide what to do with it.")
TOOL_STEPS = (
    "(1) Check ids and fields: do the sample ids match across the files? Are the fields the recipe expects there?",
    "(2) Decide each problem: for example \"S2\" and \" S2\" with a space; your decisions are written in a copy of the file.",
    "(3) Similar spellings: \"S2\" and \"s2\" may be the same id; the app only suggests, and you decide.",
    "(4) Convert the format: files such as .csv, .xlsx or .xls become the tab-separated UTF-8 file that HOME reads.",
    "(5) Check that HOME accepts the copies: they go through HOME's own Data Import check.",
)
TOOL_PROMISE = "Your files are never changed. Nothing is written until every item is decided."

ENCODING_NAMES = {"utf-8": "UTF-8", "windows-1252": "Windows-1252", "latin-1": "Latin-1", "utf-16": "UTF-16"}
SEPARATOR_NAMES = {"\t": "Tab", ",": "Comma", ";": "Semicolon"}


def _n(count: int, one: str, many: Optional[str] = None) -> str:
    return f"{count} {one if count == 1 else (many or one + 's')}"


def encoding_label(encoding: str) -> str:
    return ENCODING_NAMES.get(encoding, encoding)


def encoding_proposal(file: str, encoding: str, line: int, line_text: str) -> str:
    """Text 1 (approved): a file that is not UTF-8."""
    return (f"{file} is not saved as UTF-8. Read as {encoding_label(encoding)}, line {line} says `{line_text}`. Choose the encoding of this file "
            f"(proposed: {encoding_label(encoding)}). TEST_LAB saves the copy as UTF-8; your file is not changed.")


def encoding_proposal_utf8(file: str) -> str:
    """PROVISIONAL (no approved text for a file that already is UTF-8): the same words as text 1, with what is true."""
    return (f"{file} is saved as UTF-8 (proposed). Choose the encoding of this file. TEST_LAB saves the copy as UTF-8; your file is not changed.")


def encoding_fails(file: str, encoding: str, line: Optional[int]) -> str:
    """Text 2 (approved): a named encoding that fails. Without a line number (an encoding whose lines cannot be told) the part in brackets is left out."""
    where = f" (line {line})" if line is not None else ""
    return f"{file} cannot be read as {encoding_label(encoding)}{where}. Nothing was read. Choose another encoding."


def latin1_warning(line: Optional[int]) -> str:
    """Text 3 (approved): Latin-1 named, Windows bytes present. The text names the quotation marks; the line is the first that holds such a byte, and the file may hold other
    Windows-only symbols, so the sentence says it in general (PROVISIONAL generalisation)."""
    which = f"Line {line}" if line is not None else "A line"
    return (f"{which} reads differently in Latin-1 and in Windows-1252: Windows-1252 has letters or symbols there (such as quotation marks), Latin-1 has invisible control "
            f"characters. Check which encoding the file uses.")


def automatic_line(end_spaces: int, bom: int, empty_lines: int, excel_cells: int = 0) -> str:
    """Text 4 (approved). `excel_cells`: Excel cells written differently from the cell (a date, a time, a whole number): PROVISIONAL addition, said only when there are some,
    because "Nothing else changed" would not be true then."""
    parts = [_n(end_spaces, "space") + " at the ends of cells", _n(bom, "invisible marker") + " at the start of the file", _n(empty_lines, "empty line")]
    text = "Cleaned automatically: " + ", ".join(parts)
    if excel_cells:
        text += ", " + _n(excel_cells, "Excel cell") + " written as text"
        return text + "."
    return text + ". Nothing else changed."


INSIDE_INTRO = "Found inside values, invisible or unusual characters you probably did not type:"        # text 5 (approved)
INSIDE_UNTICK = "Untick to keep as written."                                                           # text 5 (approved)
INSIDE_BUTTON = "Accept the ticked fixes"                                                              # text 5 (approved)
INSIDE_NONE = "No invisible or unusual characters were found inside values."                           # PROVISIONAL


def inside_line(count: int, name: str, cells: int, fix: str) -> str:
    """One line of text 5: `12 invisible spaces (9 cells): remove`."""
    return f"{count} {name} ({_n(cells, 'cell')}): {fix}"


def refusal(open_numbers: Sequence[int], kinds_pending: int) -> str:
    """Text 15 (approved): "Nothing written yet: items 4 and 6 are still open. Decide them, or save your choices so far." The fixes of the characters inside values that are not
    accepted yet are named too (PROVISIONAL: text 15 names items only)."""
    parts = []
    if open_numbers:
        nums = [str(n) for n in open_numbers[:20]]
        listed = nums[0] if len(nums) == 1 else ", ".join(nums[:-1]) + " and " + nums[-1]
        if len(open_numbers) > 20:
            listed += ", ..."
        parts.append(f"{'item' if len(open_numbers) == 1 else 'items'} {listed} {'is' if len(open_numbers) == 1 else 'are'} still open")
    if kinds_pending:
        parts.append(f"the fixes of the characters inside values ({_n(kinds_pending, 'kind')}) are not accepted yet")
    return f"Nothing written yet: {' and '.join(parts)}. Decide them, or save your choices so far."


def write_line(files: int, changes: "int | None", ids: "int | None") -> str:
    """The words of step 6 (design 4.2, PROVISIONAL there); the counts are given once nothing is open."""
    if changes is None or ids is None:
        return f"Write the corrected copies: {_n(files, 'file')}, a change table, an id change table, the decision record. Your files are not changed."
    return (f"Write the corrected copies: {_n(files, 'file')}, a change table ({_n(changes, 'change')}), an id change table ({_n(ids, 'id')}), the decision record. "
            f"Your files are not changed.")


def written(names: Sequence[str]) -> str:
    """Text 18 (approved)."""
    if len(names) == 1:
        listed = names[0]
    else:
        listed = ", ".join(names[:-1]) + " and " + names[-1]
    return (f"Written: {listed}, plus the record of what changed (changes.tsv, id_changes.tsv, decisions.yaml). Your original files are not changed. "
            f"Upload the copies in HOME (Data Import), or start a recipe from them in BLUEPRINT.")


# ---- the items (texts 6 to 14, approved; a kind that has no text is PROVISIONAL) ---------------------------------------------------

def single_unicode_form(value: str, where: str, suggestion: str) -> str:
    """Text 7 (approved) for a value stored in the other Unicode form. The text says "A plus a separate ring" for the example; this sentence says it for any letter (PROVISIONAL generalisation)."""
    return (f"`{value}` ({where}) is stored as a letter plus a separate mark. It looks the same as the one-letter form `{suggestion}`, but HOME sees two ids.")


def single_line_break(value: str, where: str) -> str:
    """PROVISIONAL (no approved text): a line break inside a cell."""
    return f"`{value}` ({where}) holds a line break inside the cell. HOME reads it as one value with a break in it."


def column_decimal_comma(column: str, table: str, count: int, example: str) -> str:
    """Text 14 (approved)."""
    return (f"Column `{column}` in {table}: {count} values use a comma as the decimal mark (`{example}`), as a computer with Norwegian settings writes them. "
            f"HOME reads only a dot, on any computer.")


def column_decimal_comma_mixed(column: str, table: str, count: int, example: str, others: Sequence[str]) -> str:
    """PROVISIONAL: text 14 for a column that also holds values that are not numbers with a decimal comma (`1.024`, `2`): the library never converts it."""
    return (f"Column `{column}` in {table}: {count} values use a comma as the decimal mark (`{example}`), but the column also holds {', '.join('`' + o + '`' for o in others[:3])}. "
            f"TEST_LAB changes a column only when every value in it is a number with a decimal comma, so this column is left as written.")


def column_decoded_twice(column: str, table: str, count: int, example: str, fixed: str) -> str:
    """PROVISIONAL (no approved text): text that was decoded twice (`TromsÃ¸` for `Tromsø`)."""
    return f"Column `{column}` in {table}: {count} values look like text that was decoded twice (`{example}` should be `{fixed}`)."


def repeat_after_trim(value: str, table: str, lines: Sequence[int], identical: bool) -> str:
    """Text 10 (approved), for a repeat created by the trim. For another cause the first words change (PROVISIONAL)."""
    rows = "identical rows" if identical else "rows that differ"
    listed = " and ".join(str(n) for n in lines) if len(lines) <= 2 else ", ".join(str(n) for n in lines[:-1]) + " and " + str(lines[-1])
    return (f"After the end spaces were removed, `{value}` appears {'twice' if len(lines) == 2 else str(len(lines)) + ' times'} in {table} (lines {listed}, {rows}). "
            f"HOME refuses a metadata file with a repeated id.")


def repeat_in_file(value: str, table: str, lines: Sequence[int], identical: bool) -> str:
    """PROVISIONAL: a repeated id in the metadata that is in the file as it is."""
    rows = "identical rows" if identical else "rows that differ"
    listed = " and ".join(str(n) for n in lines) if len(lines) <= 2 else ", ".join(str(n) for n in lines[:-1]) + " and " + str(lines[-1])
    return f"`{value}` appears {'twice' if len(lines) == 2 else str(len(lines)) + ' times'} in {table} (lines {listed}, {rows}). HOME refuses a metadata file with a repeated id."


def shown_stored(column: str, table: str, count: int, shown: str, stored: str) -> str:
    """Text 12 (approved)."""
    return f"Column `{column}` in {table}: {count} cells show `{shown}` in Excel but hold the number {stored}."


def xls_whole(column: str, table: str) -> str:
    """Text 13 (approved)."""
    return (f"Column `{column}` in {table} holds whole numbers. An old .xls file does not say how Excel showed them, so if Excel showed `001`, the zeros are lost.")


def damage(cell: str, table: str, line: int, kind: str) -> str:
    """Text 11 (approved) for a name that Excel turned into a date; the other kinds (a number in scientific notation, more than 15 digits) are PROVISIONAL sentences."""
    if kind == "name_as_date":
        return f"`{cell}` ({table}, line {line}) looks like a name that Excel turned into a date. It cannot be recovered here."
    if kind == "scientific_notation":
        return f"`{cell}` ({table}, line {line}) is a number in scientific notation. If it was an id, Excel changed it, and it cannot be recovered here."
    return f"`{cell}` ({table}, line {line}) has more than 15 digits. Excel keeps 15, so digits may be lost, and they cannot be recovered here."


def header_item(header: str, table: str, line: int, trimmed: Optional[str], same_as: Sequence[str], unusual: Sequence[str]) -> str:
    """PROVISIONAL (design 6.6; no approved text): a header that the trim or a fix would change, or that equals another after the trim."""
    if same_as:
        return (f"Header `{header}` in {table} (line {line}) is the same as `{', '.join(same_as)}` after the end spaces are removed. HOME matches headers exactly, "
                f"so two columns would have one name. Type a new name for it.")
    what = []
    if trimmed is not None and trimmed != header:
        what.append(f"has spaces at an end (would be `{trimmed}`)")
    if unusual:
        what.append("holds " + ", ".join(unusual))
    return f"Header `{header}` in {table} (line {line}) " + " and ".join(what or ["would change"]) + ". HOME matches headers exactly."
