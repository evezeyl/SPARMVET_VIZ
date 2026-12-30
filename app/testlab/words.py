"""The words of the TEST_LAB screen (design `.claude/design/spaces/TEST_LAB.md` section 4.3).

The texts that Eve read and approved (2026-12-12, D-1289: texts 1 to 18) are written here word for word, with the names of the files, lines and counts put in. A sentence that no
approved text covers (a header item, a kind of item the table has no row for, the buttons, the step names) is PROVISIONAL and marked so in the function that makes it. Pure
functions, no Shiny, so that a test reads the words without a browser.

# @deps
# provides: function:encoding_proposal, function:encoding_fails, function:latin1_warning, function:automatic_line, function:refusal, function:written, function:write_line, function:merge_problem, function:similar_stop, the sentences, labels and buttons of model.py and screen.py
# consumes: standard library
# consumed_by: app/testlab/model.py, app/testlab/screen.py, app/tests/test_testlab_words.py, app/tests/test_testlab_fixes.py
# doc: .claude/design/spaces/TEST_LAB.md (section 4.3), D-1289
# @end_deps
"""
from __future__ import annotations

from typing import Optional, Sequence

from app.shared.file_check import same_name_in_one_pick  # noqa: F401 - one line of the screen, shared with BLUEPRINT
from utils.portable_names import nfc

TITLE = "TEST LAB"
PREPARE_LINE = "Prepare and check files for HOME"          # the grey line of the banner of "Prepare and check files" (item 385; PROVISIONAL)
ENTRY = "Prepare and check files"

# The explanation at the top of the central panel: the two opening sentences and the closing promise of item 333, the steps of item 356 (2026-12-23; PROVISIONAL words, word for word).
TOOL_TITLE = "Prepare and check files."
TOOL_INTRO = ("Check that your data files are clean and ready to use in HOME. Add one or more files, the metadata file too: it is often where the problems are. "
              "The app looks at the ids and fields of all the files together, shows each problem as an item, and you decide what to do with it.")
TOOL_STEPS = (
    '(1) Files: add them and check how each is read. Files such as .csv, .xlsx or .xls become the tab-separated UTF-8 file that HOME reads. If many ids of one file share an ending or beginning that the other files do not have (for example ".fasta"), the app proposes to remove it before the files are checked; nothing changes unless you click.',
    '(2) Automatic: the app removes spaces at the ends of cells and empty lines, and lists what it did.',
    '(3) Inside values: invisible or unusual characters; you accept the fix or keep them.',
    '(4) Decide each problem: for example "S2" and "s2" may be the same id; the app only suggests, and you decide.',
    '(5) Check that HOME accepts the copies (not in this version yet).',
    '(6) Write: your decisions go into a copy of your files, with a record of the changes.',
)
TOOL_PROMISE = "Your files are never changed. Nothing is written until every item is decided."

ENCODING_NAMES = {"utf-8": "UTF-8", "windows-1252": "Windows-1252", "latin-1": "Latin-1", "utf-16": "UTF-16"}
SEPARATOR_NAMES = {"\t": "Tab", ",": "Comma", ";": "Semicolon"}


def _n(count: int, one: str, many: Optional[str] = None) -> str:
    return f"{count} {one if count == 1 else (many or one + 's')}"


def encoding_label(encoding: str) -> str:
    return ENCODING_NAMES.get(encoding, encoding)


# item 520 (PROVISIONAL words): the first lines as read, and the warning for a file with a header and no rows
FIRST_LINES_SPELLED = "Invisible characters are written as <U+....>."
PROPOSED_NOT_CHOSEN = " (proposed, not chosen yet)"
FIRST_LINES_HELP = "Check that these are your columns and your letters: only you can tell."
NO_ROWS_WHY = "If you expected rows, the encoding or the separator may be wrong."


def first_lines_title(file: str, lines: int, encoding: str, separator: str) -> str:
    how = f", read as {encoding}, separated by {separator}" if encoding else ""
    return f"First {lines} lines of {file}{how}"


def first_columns(shown: int, total: int) -> str:
    return f"Only the first {shown} columns are shown. The file has {total:,} columns in all."


def first_lines_failed(file: str, why: str) -> str:
    return f"The first lines of {file} cannot be shown: {why}"


def no_rows(file: str, excel: bool) -> str:
    return f"{file} has a header and no rows." + ("" if excel else f" {NO_ROWS_WHY}")


def encoding_proposal(file: str, encoding: str, line: int, line_text: str) -> str:
    """Text 1 (approved): a file that is not UTF-8."""
    return (f"{file} is not saved as UTF-8. Read as {encoding_label(encoding)}, line {line} says `{line_text}`. Choose the encoding of this file "
            f"(proposed: {encoding_label(encoding)}). TEST_LAB saves the copy as UTF-8; your file is not changed.")


def encoding_proposal_named(file: str, encoding: str) -> str:
    """PROVISIONAL (no approved text for a file with no unusual byte): the same words as text 1, with what is true: the proposed encoding is named."""
    return (f"{file} is saved as {encoding_label(encoding)} (proposed). Choose the encoding of this file. TEST_LAB saves the copy as UTF-8; your file is not changed.")


def encoding_proposal_utf8(file: str) -> str:
    return encoding_proposal_named(file, "utf-8")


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


def repeat_after(value: str, table: str, lines: Sequence[int], identical: bool, *, trimmed: bool, fixed: bool, decisions: Sequence[int]) -> str:
    """PROVISIONAL: a repeated id that a fix of characters or the user's decisions made (with or without the trim); `decisions` are the numbers as she reads them."""
    rows = "identical rows" if identical else "rows that differ"
    listed = " and ".join(str(n) for n in lines) if len(lines) <= 2 else ", ".join(str(n) for n in lines[:-1]) + " and " + str(lines[-1])
    causes = (["the removal of end spaces"] if trimmed else []) + (["the fix of characters inside values"] if fixed else [])
    if decisions:
        numbers = [str(n) for n in decisions]
        causes.append(f"decision {numbers[0]}" if len(numbers) == 1 else f"decisions {', '.join(numbers[:-1])} and {numbers[-1]}")
    named = causes[0] if len(causes) == 1 else ", ".join(causes[:-1]) + " and " + causes[-1]
    return (f"After {named}, `{value}` appears {'twice' if len(lines) == 2 else str(len(lines)) + ' times'} in {table} (lines {listed}, {rows}). "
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


# ---- the sentences of the model and the screen (moved here from `model.py` and `screen.py`: one place to read and to correct; all PROVISIONAL unless a text above says it is approved) ----
# files
FILES_LOCKED = "The files are checked. To change them, use \"Change the files\": your decisions are dropped then."
NO_USABLE_NAME = "A file has no usable name."
NO_FILES = "Add at least one file."
READ_FIRST = "Read the files first."
CHECK_FIRST = "Check the files first."
NOTHING_WRITTEN = "Nothing is written (or something was decided since). Write the copies first."
INSIDE_FIRST_NOTE = "Nothing has been read yet."
CHECK_NOTE = "The set check finds what is automatic, what is inside values and what you decide."
NO_FILES_NOTE = "Add the files you want to prepare. Your files are never changed: TEST_LAB works on its own copy and writes corrected copies you download."
FILES_LOCKED_SCREEN = "The files are checked. Use \"Change the files\" (top) to change them: your decisions are dropped then."
DROP_ASK = "Changing the files drops all your decisions. "
DROP_YES = "Yes, drop them and change the files"
KEEP_WORKING = "Keep working"
CHANGE_FILES = "Change the files"
REMOVE = "Remove"
WRITE_EXPLAIN = ("New data: the corrected copies of your files, one .tsv file per table. These are what you upload to HOME. Record of changes: the other files. "
                 "changes.tsv and id_changes.tsv list every change, cell by cell. decisions.yaml and report.txt list your decisions, numbered. Your own files are not changed.")      # PROVISIONAL (items 334, 335)
USE_PROPOSAL = "Use what was detected"
READ_BUTTON = "Read the files"
CHECK_BUTTON = "Check the files"
FILE_BOX = "Add files (.tsv, .txt, .csv, .xlsx, .xlsm, .xls)"
FILE_BUTTON = "Add files"
FILE_PLACEHOLDER = "No file added"
SHEETS_TO_READ = "Sheets to read: "
STEP5_NOTE = "5 Check that HOME accepts the copies: not in this version"
NO_ID_OPTION = "This table has no id column (for example a look-up table). No ids will be checked for this table."
CHOOSE_ID = "Choose the id column"
CHOOSE_ENCODING = "Choose the encoding"
CHOOSE_SEPARATOR = "Choose the separator"
ID_COLUMN = "Id column"
METADATA_FILE = "this is the metadata file"
STEP_BUTTON_AUTOMATIC = "Next: inside values"
STEP_BUTTON_ITEMS = "Next: items to decide"
STEP_BUTTON_WRITE = "Next: write"

# result lines of the screen
READ_DONE = "Read. Name the id column of each table, then check the files."
CHECKED = "Checked. Nothing is written yet."
FILES_CAN_CHANGE = "The files can be changed. Your decisions were dropped."
FIXES_RECORDED = "Fixes of the characters inside values recorded."
REMOVED = "Removed."
DECIDED = "Decided."
UNDONE = "Undone."
RIGHT_EMPTY = "Decisions appear here after the files are checked."
SAVE_CHOICES = "Save my choices so far"
# the three downloads of the lab have one form: "Download the <what is in the file> (.zip)" (PROVISIONAL words)
DOWNLOAD_COPIES = "Download the corrected copies and their record (.zip)"
DOWNLOAD_DUMMY = "Download the dummy files and their record (.zip)"
DOWNLOAD_ANON = "Download the files to share and the private mapping (.zip)"
# a download that has nothing to give yet is shown closed, with one of these lines (PROVISIONAL words)
DOWNLOAD_CLOSED_DUMMY = "Nothing to download yet: click Generate dummy data first."
DOWNLOAD_CLOSED_ANON = "Nothing to download yet: click Anonymise first."
CHOICES_NOT_SHOWN_DUMMY = "Nothing was made: the choices for these files were not on the screen yet. Look at them, then click Generate dummy data again."      # PROVISIONAL
CHOICES_NOT_SHOWN_ANON = "Nothing was anonymised: the choices for this file were not on the screen yet. Look at them, then click Anonymise again."      # PROVISIONAL
ANON_COLUMNS_UNREAD = "Nothing was anonymised: the columns of this file could not be read. Suggestion: check the file, then upload it again"      # PROVISIONAL
WRITE_FAULT = "The corrected copies were not written: {reason}"                  # PROVISIONAL, as the two remedies below
WRITE_FAULT_DISK_FULL = "free some space on the disk, then click Write again"
WRITE_FAULT_OTHER = "click Write again; if it fails again, report this message"
NOT_UTF8 = ("{file} is not UTF-8 text, and this tool cannot read another encoding. Suggestion: open 'Prepare and check files', add the file, choose its encoding there, "
            "write the corrected copies, unzip the downloaded zip, and use the copy from it here")          # PROVISIONAL (until question 32 is answered)
DOWNLOAD_CLOSED_FAILED = "Nothing to download: no file was made. The reason is above."
CHANGED_RUN_AGAIN = "Something was changed. Run it again to get the files."      # Eve, item 469; also item 471 (a new file)
WRITE_BUTTON = "Write the corrected copies"
NEXT_ITEM = "Next item"
PREVIOUS_ITEM = "Previous item"
UNDO = "Undo"
NO_ITEM_KINDS_PENDING = "No item is open. The fixes of the characters inside values are not accepted yet: see step 3."
NOTHING_TO_DECIDE = "Nothing to decide: no item was found in these files."
STATE_FIXED = "fixed"
STATE_KEPT = "kept as written"
TOP_SUMMARY_EMPTY = ""      # the explanation is at the top of the central panel (TOOL_*)
BOM_ROW = "(an invisible marker at the start of the file)"

# buttons and titles of the items
TYPE_A_VALUE = "Type a value"
TYPE_A_NAME = "Type a new name"
TYPE_THE_RIGHT = "Type the right value"
TITLE_SINGLE = "A single value to decide"
TITLE_COLUMN = "A whole column"
TITLE_REPEAT = "A repeated id"
TITLE_HEADER = "A header"
TITLE_SHOWN_STORED = "Shown and stored differ"
TITLE_XLS = "An old .xls file"
TITLE_DAMAGE = "Excel damage"
TITLE_SIMILAR = "Similar spelling, a guess"

# the ids of the other files each file lacks (information only, D-1160; PROVISIONAL words)
MISSING_HEAD = "Ids missing from a file"
MISSING_NOTE = "Information only: nothing is decided or changed here. All of them are written in report.txt."
MISSING_NONE = "Every file has every id of the other files."
MISSING_SHOWN = 50


def id_share(one: str, other: str, met: int, total: int) -> str:
    return f"{met} of {total} ids of {one} are in {other}."


def missing_file(table: str, count: int) -> str:
    return f"{table} lacks {_n(count, 'id')} of the other files"


def missing_more(count: int) -> str:
    return f"and {_n(count, 'more id')}: see report.txt"


# how alike two spellings must be before they are suggested (items 413 and 414; PROVISIONAL words)
SIMILAR_LABEL = "How alike must two spellings be to be suggested?"
SIMILAR_RANGE = (0.5, 1.0, 0.05)       # (lowest, highest, step) of the slider
SIMILAR_HELP = ('The number is how much of two spellings is the same, from 0.50 (about half) to 1.00. Capitals and separators count here: "Ola_Vet" and "ola-vet" are 0.57 alike '
                '(a difference of capitals or separators only is suggested by another check, at every value). Invisible characters, unusual spaces and end spaces are set aside, and '
                'words parted by spaces may stand in another order: "north Oslo" and "Oslo north" are 1.00 alike. A lower value gives more suggestions, and more false ones. '
                'Two ids that differ only in their numbers are suggested only by the check below, and a pair that meets it is suggested whatever the number here says. '
                'It only chooses which pairs are suggested: it changes no value by itself. It does not change the suggestions for the same parts in another order, or for a '
                'beginning or an ending in front of or behind an id. Decisions you have taken stay.')


NUMBERS_CHECK_LABEL = "Suggest a likely typing error in the numbers: neither id has a match, and one digit differs or two neighbouring digits are swapped"
NUMBERS_LIMITS = ("A wrong number that happens to be another real id cannot be found by the app. Nothing is changed without your yes: checking the ids stays your task.")


def numbers_check_set(on: bool, more: int, fewer: int, kept: int) -> str:
    """The result line after the check for a typing error in the numbers was turned on or off."""
    line = f"The check for a typing error in the numbers is now {'on' if on else 'off'}: {more} new, {fewer} no longer suggested."
    if kept:
        line += f" {_n(kept, 'decision')} about something not asked now stays."
    return line


def similar_set(value: float, open_now: int, more: int, fewer: int, kept: int) -> str:
    """The one result line after the value was changed: what is suggested now, and that the decisions stay."""
    text = f"Similar spellings are now suggested from {value:.2f}."
    if more or fewer:
        text += f" {_n(open_now, 'similar pair')} to decide ({more} new, {fewer} no longer suggested)."
    if kept:
        text += f" {_n(kept, 'decision')} about something not asked at this value {'stays' if kept == 1 else 'stay'}: see the list of decisions."
    return text


def similar_kept_note(check_off: bool = False) -> str:
    why = ": the check for a typing error in the numbers is off" if check_off else " at the value set now"
    return f"(This is not asked{why}. The decision stays.)"

TITLE_MISMATCH = "A possible match, a guess"      # ids joined by another rule than alike spellings (test_lab.mismatches)
REASON_LABEL = "Why keep it this way? (optional, written in the record)"


def decision_reason(reason: str) -> str:
    return f"Your reason: {reason}"


TITLE_LOST = "An id is now in no other file"
BTN_LEAVE_LOST = "Leave it as it is"


def lost_partner(value: str, table: str, lines: Sequence[int], was: Sequence[str], linked: Sequence[tuple], decisions: Sequence[int]) -> str:
    """An id that is in no other file now (item 338; PROVISIONAL words). `was`: its ids before the decisions on the items; `linked`: (file, id then, id now, same id) of the
    places it was linked to; `decisions`: the numbers the user reads of the decisions that changed one of these ids."""
    where = f"line {lines[0]}" if len(lines) == 1 else f"lines {', '.join(str(n) for n in lines)}"
    text = [f"`{value}` ({table}, {where}) is in no other file now."]
    earlier = [v for v in was if v != value]
    if earlier:
        text.append(f"Before the decisions on the items it was {_and_list(earlier)}.")
    same: dict = {}                               # id -> the files that held it too
    asked: dict = {}                              # file -> the ids it was asked together with
    moved: dict = {}                              # (file, id then) -> the ids now
    for other, then, now, is_same in linked:
        if is_same:
            same.setdefault(then, {})[other] = None
        else:
            asked.setdefault(other, {})[then] = None
        if now != then:
            moved.setdefault((other, then), {})[now] = None
    for then, files in same.items():
        text.append(f"Before the decisions on the items, `{then}` was also in {' and '.join(files)}.")
    if asked:
        who = "; ".join(f"{_and_list(list(ids))} of {other}" for other, ids in asked.items())
        text.append(f"Before the decisions on the items it was asked together with {who} (a guess that they are the same entity).")
    for (other, then), now in moved.items():
        there = [v for v in now if v]
        text.append(f"`{then}` of {other} is now written {_and_list(there)}." if there else f"The line of `{then}` in {other} is removed.")
    if decisions:
        listed = ", ".join(str(n) for n in decisions)
        text.append(f"One of these ids was changed by {'decision' if len(decisions) == 1 else 'decisions'} {listed}.")
    text.append("Leave it if that is what you want, or undo what changed it (the decisions on the right, or a choice about the characters inside values).")
    return " ".join(text)


def decision_ref(ordinal: int, number: int) -> str:
    """A decision by the number the screen shows; the log number too when it is another one (it is the number in changes.tsv and decisions.yaml)."""
    return f"decision {ordinal}" if ordinal == number else f"decision {ordinal} (number {number} in changes.tsv and decisions.yaml)"


# Where a decision can change the files, and what each button would change (item 338; PROVISIONAL words). Counted from the change that the button would make.
SCOPE_IDS = "Scope: the id column of every file."
SCOPE_NOTHING = "Scope: nothing in the files is changed."


def scope_column(column: str, table: str) -> str:
    return f"Scope: only column `{column}` of {table}."


def scope_table(table: str) -> str:
    return f"Scope: only {table}."


def change_line(label: str, made: dict, *, removes: bool = False, up_to: bool = False) -> str:
    """One line for one button. `made`: {file: places} of the change; `removes`: the places are removed rows; `up_to`: the value is not typed yet, so it is the most it can change."""
    verb, unit = ("removes", "row") if removes else ("changes", "place")
    total = sum(made.values())
    if not total:
        return f"{label}: {verb} 0 {unit}s."
    files = ", ".join(f"{name} {n}" for name, n in made.items())
    most = "up to " if up_to else ""
    note = " A place that already holds what you type does not change." if up_to else ""
    return f"{label}: {verb} {most}{total} {unit}{'' if total == 1 else 's'} in {len(made)} {'file' if len(made) == 1 else 'files'}: {files}.{note}"


TITLE_ITEM = "An item"
XLS_NOTE = "If Excel showed `001`, save the file as .xlsx in Excel and add that file instead."
BTN_KEEP = "Keep separate"
BTN_TYPED_ALL = "Use the typed value for all"
BTN_TYPED = "Use the typed value"
BTN_ONE_LETTER = "Use the one-letter form"
BTN_SPACE = "Use a space for the line break"
BTN_LEAVE = "Leave as written"
BTN_CORRECT = "Correct the text"
BTN_CHANGE_DOT = "Change to a dot"
BTN_KEEP_ALL_TWO = "Keep both"
BTN_KEEP_ALL = "Keep all"
BTN_TYPED_NAME = "Use the typed name"
BTN_CLEAN_HEADER = "Use the cleaned header"
BTN_KEEP_HEADER = "Keep as in the file"
BTN_AS_STORED = "Keep the number as stored"
BTN_NOT_SAME = "Not the same"
BULK_USE = "Use the first suggestion of each item"
BULK_KEEP = "Keep all of them separate"
BULK_TITLE = "Apply to every item of this kind"


def bulk_summary(title: str, count: int) -> str:
    """The line that opens the bulk: the old words, then which kind and how many items share it (Eve, 289.5)."""
    return f"{BULK_TITLE}: {title} ({count} items, this one included)"


def use_for_all(value: str) -> str:
    return f"Use {value} for all"


def change_to(value: str) -> str:
    return f"Change to {value}"


def keep_line(line: int) -> str:
    return f"Keep line {line} only"


def keep_shown(shown: str) -> str:
    return f"Keep {shown}, as shown"


def keep_stored(stored: str) -> str:
    return f"Keep the number {stored}"


def use_a_for_b(a: str, b: str) -> str:
    return f"Use {a} for {b}"


def rows_differ(columns: Sequence[str]) -> str:
    return f" The rows differ in: {', '.join(columns)}."


def would_use(first: str) -> str:
    return f" Would use `{first}`."


NO_SUGGESTION = " It has no suggestion."


def bulk_line(number: int, sentence: str, tail: str) -> str:
    return f"Item {number}: {sentence}{tail}"


def bulk_done(count: int) -> str:
    return f"Decided {count} items together."


def unknown_choice(key: str) -> str:
    return f"Unknown choice {key}."


CANNOT_DECIDE = "This item cannot be decided here."


def counts_line(items_open: int, decisions: int) -> str:
    """The one sentence of the counts: the top line and the item card say exactly this (one source, `PrepareModel.counts`)."""
    return f"{_n(items_open, 'item')} to decide. Decisions made: {decisions}."


def item_heading(position: int, open_total: int, title: str) -> str:
    """The heading of the item in hand: its place among the items still open (the numbers of the others change when one is decided, so no fixed number is shown)."""
    return f"Open item {position} of {open_total}: {title}"


def nothing_open(decisions: int) -> str:
    return f"Nothing is open: {_n(decisions, 'decision')} made."


def decisions_so_far(count: int) -> str:
    return f"Decisions made: {count}."


def change_counts(changes: int, ids: int) -> str:
    return f"{_n(changes, 'change')} in the change table, {_n(ids, 'id')} in the id change table."


def added(count: int) -> str:
    return f"Added {_n(count, 'file')}."


# A file given again under a name that is there replaces the former one (item 471). PROVISIONAL words.
GONE_ENCODING = "the encoding you chose"
GONE_SEPARATOR = "the separator you chose"
GONE_METADATA = "which table is the metadata"
GONE_AFFIXES = "the shared beginnings or endings you chose to remove from the ids"


def gone_sheets(sheets: Sequence[str]) -> str:
    return f"the tick of {_and_list(list(sheets))} (the new file has no such tab)"


def gone_id(table: str, column: str) -> str:
    return f"the id column `{column}` of {table} (the new file has no such column)"


def replaced(name: str, gone: Sequence[str], had_choices: bool) -> str:
    """The line after a file replaced one of its name. The second sentence is there only when the earlier file had a choice of the user."""
    said = f"{name} replaced by the new file."
    if gone:
        return said + f" No longer kept, choose again: {'; '.join(gone)}."
    return said + (" Your choices still fit and are kept." if had_choices else "")


def could_not_read(name: str, why: str) -> str:
    return f"{name} could not be read: {why}"


def read_summary(files: int, auto_text: str, kinds: int, items_open: int, made: int, numbers_only: str = "") -> str:
    """The second line of the top bar once the files are checked (design 4.1)."""
    return (f"{_n(files, 'file')} read. {auto_text} Inside values: {_n(kinds, 'kind')} offered (ticked). "
            f"{counts_line(items_open, made)} Nothing is written until every item is decided."
            + (f" {numbers_only}" if numbers_only else ""))


def _sep_word(separator: str) -> str:
    return SEPARATOR_NAMES.get(separator, separator).lower()


def detected_line(encoding: str, separator: str) -> str:
    """What the app found, before the user chooses (items 334, 335, user check of 2026-12-23; PROVISIONAL words): plain words, said to be a guess."""
    return (f"The app found: characters saved as {encoding_label(encoding)}; columns split by {_sep_phrase(separator)}. "
            f"This is a guess. Check it against your file.")


def _sep_phrase(separator: str) -> str:
    return {"\t": "a tab", ",": "a comma", ";": "a semicolon"}.get(separator, _sep_word(separator))


def separator_why(counts: dict, separator: str) -> str:
    """Why this separator was found: what the first line holds (PROVISIONAL words)."""
    if not any(counts.values()):
        return "The first line has no tab, comma or semicolon. We guessed a tab."
    n = counts[separator]
    others = [s for s in counts if s != separator and counts[s]]
    word = _sep_word(separator)
    if others:
        rest = ", ".join(f"{counts[s]} {_sep_word(s)}{'' if counts[s] == 1 else 's'}" for s in sorted(others, key=lambda s: -counts[s]))
        return f"Why a {word}: the first line has {n} {word}{'' if n == 1 else 's'} and also {rest}; the {word} is the one used most."
    none_of = " or ".join(_sep_word(s) + "s" for s in counts if s != separator)
    return f"Why a {word}: the first line has {n} {word}{'' if n == 1 else 's'} and no {none_of}."


def proposed_line(encoding: str, separator: str) -> str:
    """What the button does (items 334, 335 and the user check; PROVISIONAL words)."""
    return (f"Pressing \"{USE_PROPOSAL}\" reads this file as {encoding_label(encoding)} with {_sep_phrase(separator)}. Your file is not changed. "
            f"The copy is saved as UTF-8, tab-separated. To read it differently, change the two lists first.")


def encoding_line(encoding: str, separator: str) -> str:
    return f"Encoding {encoding_label(encoding)}, separator {SEPARATOR_NAMES.get(separator, separator)}."


def tabs_taken(book: str, taken: Sequence[str], left_out: Sequence[str]) -> str:
    """The one line under the tabs of a workbook: which tabs become tables (each one its own table, written as `<book>_<tab>.tsv`) and which are left out."""
    stem = book.rsplit(".", 1)[0]
    took = ", ".join(f"{t} (as {nfc(f'{stem}_{t}')}.tsv)" for t in taken) if taken else "none"
    left = ", ".join(left_out) if left_out else "none"
    line = f"Tabs taken: {took}. Tabs left out: {left}. Each tab taken is its own table in the check; a tab left out is not read."
    if any(nfc(f"{stem}_{t}") != f"{stem}_{t}" for t in taken):
        line += (" A file name above is written in another form than in your workbook: an accented letter stored as two parts is written as one. "
                 "It looks the same, but another program may see two different names.")
    return line


TAB_NAME_OF_A_RECORD = "it is the name of a file of the record"


def tab_name_problem(book: str, sheet: str, copy: str, problem: str) -> str:
    """PROVISIONAL words."""
    return (f"The tab {sheet} of {book} cannot be written as {copy}: {problem}. Rename the tab or the file and add the file again, or untick the tab.")


def tab_name_too_long_for_path(book: str, sheet: str, copy: str, budget: int) -> str:
    """PROVISIONAL words."""
    return (f"The tab {sheet} of {book} cannot be written as {copy}: the name is longer than the {budget} characters that fit in a Windows path here. "
            "Rename the tab or the file and add the file again, or untick the tab.")


def empty_sheets(names: Sequence[str]) -> str:
    return f"Sheets with no cells, not read: {', '.join(names)}."


def _megabytes(n: int) -> str:
    return f"{n / (1024 * 1024):.0f} MB" if n >= 1024 * 1024 else f"{max(1, round(n / 1024))} KB"


def total_size(total: int) -> str:
    return f"Total size of the files added: {_megabytes(total)}."


def size_warning(total: int, limit: int) -> str:
    return (f"The files added are {_megabytes(total)} together, more than {_megabytes(limit)}. The check will be slow and will use a lot of memory, and the computer may run out of it. "
            "Nothing is refused: you can go on, or remove some files.")


def table_rows(label: str, rows: int) -> str:
    return f"{label}: {_n(rows, 'row')}"


# file refusals
def not_a_format(name: str) -> str:
    return f"{name} is not a format TEST_LAB reads: .tsv, .txt, .csv, .xlsx, .xlsm or .xls."


def name_problem(name: str, problem: str) -> str:
    return f"{name} cannot be added: {problem}. Rename the file and add it again."


def name_too_long_for_path(name: str, budget: int) -> str:
    return (f"{name} cannot be added: its name is too long for Windows, which stops a path at 260 characters, and the working copy of a file must stay below that "
            f"(a name of at most {budget} characters fits). Rename the file and add it again.")


def record_name(name: str, copy: str) -> str:
    return f"{name} would be written as {copy}, a name TEST_LAB uses for its record of what changed. Rename the file and add it again."


def one_name(name: str, other: str, copy: str) -> str:
    return (f"{name} and {other} would be written under one name ({copy}): a computer that does not tell capitals apart, or that stores letters in another form, would keep only one. "
            f"Rename one of the files and add it again.")


def no_sheet_with_cells(name: str) -> str:
    return f"{name} has no sheet with cells in it."


def no_ticked_sheet_cells(name: str) -> str:
    return f"{name} has no sheet with cells among the ticked sheets."


def no_such_sheet(name: str, sheet: str) -> str:
    return f"{name} has no sheet {sheet} with cells in it."


def no_such_file(name: str) -> str:
    return f"There is no file {name} in the list."


def not_a_kind(name: str, kind: str) -> str:
    return f"{name} is not a {'text file' if kind == 'text' else 'workbook'}."


def bad_encoding(name: str, labels: Sequence[str]) -> str:
    return f"{name}: the encoding must be one of {', '.join(labels)}."


def bad_separator(name: str) -> str:
    return f"{name}: the separator must be a tab, a comma or a semicolon."


def name_format_first(name: str) -> str:
    return f"Name the encoding and the separator of {name}. Nothing is read until every file has them."


def tick_a_sheet(name: str) -> str:
    return f"Tick at least one sheet of {name}."


def would_both(first: str, second: str, copy: str) -> str:
    return f"{first} and {second} would both be written as {copy}. Rename one of the files and add it again."


def no_table(label: str) -> str:
    return f"There is no table {label}."


def no_column(label: str, spelled: str) -> str:
    return f"{label} has no column `{spelled}`."


def name_id_first(label: str) -> str:
    return f"Name the id column of {label} first: the metadata has one."


def name_id_column(label: str) -> str:
    return f"Name the id column of {label}, or say that it has none."


# automatic counts
def trim_label(n: int) -> str:
    return _n(n, "space") + " at the ends of cells"


def bom_label(n: int) -> str:
    return _n(n, "invisible marker") + " at the start of the file"


def empty_label(n: int) -> str:
    return _n(n, "empty line")


def excel_label(n: int) -> str:
    return _n(n, "Excel cell") + " written as text"


# decisions
AFFIX_HEAD = "A shared ending or beginning of the ids"
AFFIX_TAKE = "Remove it from these ids"
AFFIX_DROP = "Do not remove it"
AFFIX_INTRO = "Before the files are checked: the ids of one file carry text that the other files do not have. Nothing is changed unless you press the button."


def affix_line(table: str, side: str, text: str, count: int, total: int, examples: Sequence[tuple[str, str]], gain: int) -> str:
    where = "end with" if side == "suffix" else "start with"
    shown = ", ".join(f"`{b}` becomes `{a}`" for b, a in examples)
    return (f"In {table}, {count} of {total} ids {where} `{text}` (for example {shown}). The other files have the ids without it. "
            f"Removing it makes {gain} more of these ids appear in the other files.")


def _stripped(value: str, p) -> str:
    return value[: len(value) - len(p.text)] if p.side == "suffix" else value[len(p.text):]


def _and_list(values: Sequence[str]) -> str:
    shown = [f"`{v}`" for v in values]
    return shown[0] if len(shown) == 1 else ", ".join(shown[:-1]) + " and " + shown[-1]


def affix_blocked(p) -> str:
    """An ending or beginning the other files do not have that cannot be removed: which ids stop it (item 340; PROVISIONAL words)."""
    where = "end with" if p.side == "suffix" else "start with"
    kind = "ending" if p.side == "suffix" else "beginning"
    why = []
    for group in p.clashes[:3]:
        has = (lambda v: v.endswith(p.text)) if p.side == "suffix" else (lambda v: v.startswith(p.text))
        same = next(_stripped(v, p) for v in group if has(v))          # at least one of them carries the text, else they would be equal already
        why.append(f"{_and_list(group)} would {'all' if len(group) > 2 else 'both'} become `{same}`")
    if len(p.clashes) > 3:
        why.append(f"and {_n(len(p.clashes) - 3, 'other case')} like these")
    if p.empty:
        why.append(f"{_and_list(p.empty[:3])} would be left empty")
    return (f"In {p.table}, {p.count} of {p.total} ids {where} `{p.text}`, which the other files do not have. It is not proposed, because {'; '.join(why)}. "
            f"The ids stay as written. If the {kind} should go, correct these ids in your file first and add it again.")


def affix_taken(table: str, side: str, text: str, count: int) -> str:
    where = "end" if side == "suffix" else "start"
    return (f"When you press \"{CHECK_BUTTON}\", `{text}` is removed from the {where} of {count} ids of {table}, as your first decision. Your file is not changed. "
            "You can undo it after the check.")


def decision_affix(table: str, side: str, text: str, count: int) -> str:
    where = "end" if side == "suffix" else "start"
    return f"`{text}` removed from the {where} of {count} ids of {table}"


# what a choice about the characters would do to the decisions already taken, said before it is made (item 340; PROVISIONAL words)
FIX_ASK = "With this choice, decisions you already took are touched:"
FIX_GO_ON = "Make the choice"


def fix_undoes(number: int, text: str) -> str:
    return f"Decision {number} ({text}) is undone: the values it names are not there any more."


def fix_reaches_less(number: int, text: str, rows: Sequence[tuple]) -> str:
    shown = "; ".join(f"`{value}` ({table} line {line})" for table, line, value in rows[:5]) + ("; ..." if len(rows) > 5 else "")
    return f"Decision {number} ({text}) no longer reaches {_n(len(rows), 'row')}: {shown}. It stays for the others."


def fix_asks_again(number: int, text: str) -> str:
    return f"The item of decision {number} ({text}) is asked again."


def fixes_done(lines: Sequence[str]) -> str:
    return FIXES_RECORDED + " " + " ".join(lines)


def decision_bulk(count: int, use: bool) -> str:
    return f"Every item of one kind ({count}): " + ("use the first suggestion" if use else "keep separate")


def decision_use(value: str, changed: Sequence[str]) -> str:
    """"`s008` becomes `S008`": the value that changes, then what it becomes (a value that already is the chosen one is not named)."""
    if not changed:
        return f"`{value}` is kept as it is"
    names = ", ".join(f"`{c}`" for c in changed)
    return f"{names} {'becomes' if len(changed) == 1 else 'become'} `{value}`"


def decision_typed_many(pairs: Sequence[tuple], more: bool) -> str:
    return "Typed value " + ", ".join(f"`{t}` for `{m}`" for m, t in pairs) + (", ..." if more else "")


def decision_typed_one(value: str, shown: str) -> str:
    return f"Typed value `{value}` for {shown}"


CHOICE_WORDS = {"use": "Use", "type": "Typed value for", "keep": "Keep separate:", "leave": "Leave as written:", "convert": "Convert", "keep_all": "Keep all rows of",
                "clean": "Clean the header", "rename": "Rename the header", "as_shown": "Keep as shown:", "as_stored": "Keep as stored:", "not_same": "Not the same:"}


def keep_line_words(line: int) -> str:
    return f"Keep line {line} only for"


def undone_more(numbers: Sequence[int]) -> str:
    return "Undone. Also undone, because it named values that are not there now: " + "; ".join(f"decision {n}" for n in numbers) + "."


# what a decision settles besides its own items (the library re-checks the files after every decision)
REASON_VALUES_CHANGED = "the values it asked about were changed by this decision"


def reason_value_changed(value: str) -> str:
    return f"`{value}` is written another way now"


def reason_in_every_file(value: str) -> str:
    return f"`{value}` is now in every file it was missing from, so it is no longer an id to check against another"


def settled_summary(gone: int, new: int, listed_on_the_right: bool = True) -> str:
    parts = []
    if gone:
        parts.append(f"This also settled {_n(gone, 'other item')}")
    if new:
        parts.append(f"{_n(new, 'new item')} appeared")
    text = " and ".join(parts) if gone else parts[0].capitalize()
    return text + (" (listed under the decision on the right)." if listed_on_the_right else ".")


def settled_back(count: int) -> str:
    return f"The {_n(count, 'item')} it had settled {'is' if count == 1 else 'are'} open again."


def record_settled(ordinal: int, number: int, text: str, gone: Sequence[str], new: Sequence[str]) -> str:
    parts = []
    if gone:
        parts.append(f"settled {len(gone)} other items: " + "; ".join(gone))
    if new:
        parts.append(f"{len(new)} new items appeared: " + "; ".join(new))
    return f"{decision_ref(ordinal, number)} ({text}) also " + ", and ".join(parts)


def work_folder_refused(folder: str, why: str) -> str:
    return f"The file cannot be added: TEST_LAB cannot make its working folder in {folder} ({why}). Nothing was changed; the rest of the app works. Check that the folder can be written to."


# the three things the review asked for
def similar_stop(unmatched: Sequence[tuple], ids: int, candidates: int, cap: int) -> str:
    """The one plain message when there are too many ids to compare their spellings (item 339; PROVISIONAL words): what is counted, the likely cause, what to do. The check is never skipped."""
    per_file = "; ".join(f"{name}: {_n(count, 'id')}" for name, count in unmatched)
    return (f"Stopped: the spellings of the ids cannot be compared. {candidates:,} of the {ids:,} different ids are missing from at least one file, which is more than the "
            f"{cap:,} pairs this check looks at. Ids missing from at least one other file, per file: {per_file}. So many ids that do not match is not a matter of spelling: the files "
            f"may not belong together, or they use different ids. Check the files. Nothing can be written until you add other files (use \"{CHANGE_FILES}\").")




def merge_problem(value: str, files: Sequence[str]) -> str:
    """A typed value, or a suggestion, that is already the id of another entity (PROVISIONAL, a question for Eve): which id, in which files, and that the entities become ONE."""
    listed = files[0] if len(files) == 1 else ", ".join(files[:-1]) + " and " + files[-1]
    return (f"`{value}` is already an id in {listed}. Using it makes the entities you are changing and the entity that already has this id ONE entity in every file. "
            f"Make them one entity, or go back and nothing is decided.")


def _the_entities(count: int) -> str:
    return "the two entities" if count == 2 else f"the {count} entities"


def merge_rows_same(table: str, count: int = 2) -> str:
    return f"{table}: the rows of {_the_entities(count)} are identical."


def merge_rows_differ(table: str, columns: Sequence[str], count: int = 2) -> str:
    return f"{table}: the rows of {_the_entities(count)} differ in {', '.join(columns)}."


def merge_rows_apart(table: str, rows: int, count: int = 2) -> str:
    """Several rows for an entity: no column is named (which row goes with which is not known), the rows that are not held by every entity are counted."""
    only = "only in one of them" if count == 2 else "not in all of them"
    return f"{table}: the rows of {_the_entities(count)} differ: {_n(rows, 'row')} {'is' if rows == 1 else 'are'} {only}."


def merge_rows_one_side(table: str) -> str:
    return f"{table}: only one of the entities has rows in this file, so no row is doubled there."


MERGE_WARNING = ("If the rows differ, the merge gives two rows for one id with values that disagree: nothing tells which row is right, so check them before you accept.")
MERGE_METADATA = "In the metadata file a repeated id is refused by HOME: after the merge you will be asked which line to keep."
MERGE_DATA = "In a data table several rows with one id are allowed: the copy will hold all of them."
MERGE_LOOKUP = "In a table with no id column nothing is merged."


def merge_confirmed(ordinal: int, number: int, value: str, files: Sequence[str], rows: Sequence[str] = ()) -> str:
    seen = (" Rows: " + " ".join(rows)) if rows else ""
    return f"{decision_ref(ordinal, number)}: the value `{value}` was already an id in {', '.join(files)}; the user confirmed that the entities become one.{seen}"

STALE = "That is no longer open."
QUESTION_MAKE_ONE = "Make them one entity"      # PROVISIONAL words
QUESTION_GO_BACK = "Go back"
QUESTION_CLOSED = "Nothing was decided."
STEP_NAMES = {"files": "1 Files: convert the format", "automatic": "2 Automatic", "inside": "3 Inside values", "items": "4 Items: decide each problem", "write": "6 Write"}
TOOL_PREPARE = "prepare"                                  # the key of the tool "Prepare and check files" (the value the menu sends)
MENU_LABEL = "Tools of TEST LAB"                          # for a screen reader
RIGHT_NO_CHOICE = "No choice made yet."                    # PROVISIONAL (item 345): the right panel of a tool in which the user has made no choice yet
RIGHT_CHOICES_HEAD = "Your choices in this tool:"


def _listed(names: Sequence[str]) -> str:
    return ", ".join(names)


# The right panel of the other tools lists the choices the user made, in plain words (item 345; PROVISIONAL). One short sentence for each choice.
def choice_files(label: str, names: Sequence[str]) -> str:
    return f"{label}: {_listed(names)}."


def choice_value(label: str, value: str) -> str:
    return f"{label}: {value}."


def choice_yes_no(sentence_yes: str, sentence_no: str, yes: bool) -> str:
    return sentence_yes if yes else sentence_no


def choice_dummy_id(file: str, column: str) -> str:
    return f"{file}: the id column is {column}." if column else f"{file}: no id column chosen."


def choice_dummy_invented(file: str, columns: Sequence[str]) -> str:
    return f"{file}: columns made up from their type, no real value copied: {_listed(columns)}."


def choice_dummy_lines(file: str, lines: str) -> str:
    return f"{file}: {lines} lines to make."


def choice_dummy_linked(file: str, columns: Sequence[str]) -> str:
    return f"{file}: columns that belong together: {_listed(columns)}."


def choice_dummy_seed(seed: str) -> str:
    return f"Seed: {seed}. The same files, choices and seed give the same files."


def used_default(label: str, value: str) -> str:
    """A box was emptied: the value the tool uses in its place, said with it (PROVISIONAL words)."""
    return f"{label}: {value} (the box is empty, so this is used)."


def choice_dummy_prefix(prefix: str) -> str:
    return f"A fake id starts with {prefix}."


def choice_dummy_ids_from(name: str) -> str:
    return f"The fake ids of an earlier run are reused (file {name})."


def choice_dummy_map(given: bool) -> str:
    return ("The id map with the real ids is given too: keep it with your real data, do not share it." if given
            else "The id map with the real ids is not given.")


# The other tools of the menu: (key, name, one line, the output their handlers fill). Names of the later tools where a tool IS that tool
# (PROVISIONAL): "Anonymise" was "Anonymisation".
ANON_NOTE_BEFORE = ("The result is two folders in one zip: the anonymised files (to share) and the mapping file with the record of the run (to keep). "
                    "Do not send the mapping file. Keep it safely.")
CLOSES_ON_CHANGE = "If you change a setting or a file after a run, the download closes until you run it again."   # PROVISIONAL words (item 469)
ANON_DATA_NAME = "data"                  # the name the file gets in the zip: a file name can itself hold a real id or a name (PROVISIONAL words)
ANON_FILE_NAMES = "Your file {name} is in the zip as to_share/anonymised_{stem}.tsv. Its own name is not used there: a file name can hold a real id or a name."   # PROVISIONAL words
ANON_PERSONAL_UNREAD = "Nothing was anonymised: the personal columns you chose could not be read. Upload the file again and choose them again."   # PROVISIONAL words
ANON_REAL_IDS_ELSEWHERE = ("Only the id column you name is replaced: a real id that also stands in another column (unless you take it out as personal), "
                           "in a text or in a column name stays, so look at the file before you share it.")   # PROVISIONAL words
ANON_NOTE_AFTER = ("Done. Share only the folder `to_share`. " + ANON_REAL_IDS_ELSEWHERE
                   + " Do not send the mapping file. Keep it safely: it is in the folder `keep_private`.")


OTHER_TOOLS = (
    ("dummy", "Dummy data", "Make dummy data from your own files, with the same fake ids in every file.", "tl_dummy_ui"),
    ("anonymise", "Anonymise", "Replace real ids with consistent synthetic equivalents. Whoever has the mapping file can put the real ids back.", "tl_anon_ui"),
)


def banner_line(name: str, note: str) -> str:
    """The grey line of the banner of another tool: its name and what it does, in one line (item 385; PROVISIONAL)."""
    return f"{name}: {note[:1].lower()}{note[1:]}"


# After an Undo that opens a choice again (item 385 (3); PROVISIONAL)
UNDO_HELP = "If you undo a decision and a choice is open again, a line at the top names the step and has a button to go there."
REOPENED_BUTTON = "Go to that step"
CHECKING_LATER = "Checking the later decisions..."          # PROVISIONAL words: shown while an Undo makes the later steps again


def reopened(step_name: str) -> str:
    return f"A choice is open again in step {step_name}."


STEP_NONE = " (none)"
STEP_READY = " (ready)"


def step_open(count: int) -> str:
    return f" ({count} open)"
