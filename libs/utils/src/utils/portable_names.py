"""The portable set of characters for ids and for the names the app makes (D-1279, D-1283, D-1284, D-1285, D-1286).

An id (recipe, table and plot id) becomes a file or folder name, so it may hold only what every system accepts: Latin letters, with accents or not (a, z, ae, oe, aa, ä, ö, ü, é and the like),
the digits 0 to 9, `_` and `-`. Visible names, titles and data stay free for any language (they are never file names without going through `file_stem`). The group id is the exception (D-1305, replaces D-1286 for group ids only): free text, except characters no file name can hold (`id_problem(free_text=True)`).

What this module settles, in one place, for every writer and reader of such names:

- ONE Unicode form: names are compared and written in NFC (D-1283). A macOS file name or an upload name can arrive in NFD (`a` and a combining ring); `nfc` gives the one-piece letter.
- ONE comparison: two ids that differ only by capitals or by the Unicode form are the SAME id (D-1286). `fold_key` is that comparison; `collision_groups` finds the ids that share one. The id is kept as written:
  nothing here rewrites an id.
- What a name must not be on some system: a Windows reserved name (CON, PRN, AUX, NUL, COM1 to COM9, LPT1 to LPT9), a character that is forbidden on any system (outside the set), a length over the
  255 bytes of a Linux file name (UTF-8: a Nordic letter is 2 bytes, a letter of Latin Extended Additional such as the Vietnamese ones is 3) or over the 255 UTF-16 units of a Windows or macOS name
  (every Latin letter is 1 unit). BOTH limits are checked (`name_length_problem`); the longer of the two counts.
- An INTERNAL name that only a program reads (a browser id, a picture name inside a report render, a diagram node): `ascii_token` turns any id into ASCII, one to one, and `from_ascii_token` gives the id
  back. The user never sees it; every visible name keeps its letters.
- A name made from a human label (`file_stem`): letters kept, any other character `_`, NFC, cut to a length. This is the one function for the bundle label, the export copy and the folders of the bundle.

Pure: stdlib only. If deleted: every filter of a name goes back to its own ASCII-only rule and a letter becomes `_` again.
"""
from __future__ import annotations

# @deps
# provides: function:nfc, function:fold_key, function:is_portable_char, function:is_portable_letter, function:id_problem, function:is_snake, function:slug_problem, function:collision_groups, function:name_length_problem, function:file_stem, function:unique_name, function:ascii_token, function:from_ascii_token, constant:IdForm, constant:WINDOWS_RESERVED, constant:MAX_NAME_BYTES
# consumed_by: libs/utils/src/utils/recipe_check.py, app/handlers/export_handlers.py, app/modules/export_copy.py, app/modules/name_budget.py, app/handlers/home_theater.py, app/handlers/blueprint_handlers.py, libs/blueprint_arch/src/blueprint_arch/blueprint_mapper.py, libs/blueprint_arch/src/blueprint_arch/group_plot_manager.py, libs/blueprint_arch/src/blueprint_arch/data_analysis_recipe_navigator.py, app/modules/lineage_diagrams.py, app/src/bootloader.py, app/shared/build.py, app/modules/export_names.py, libs/utils/tests/test_portable_names.py
# doc: .claude/knowledge/decision_ledger.md (D-1279, D-1283, D-1284, D-1285, D-1286)
# @end_deps

import unicodedata
from typing import Iterable, List, Optional, Set, Tuple

MAX_NAME_BYTES = 255            # a Linux file name, in UTF-8 bytes
MAX_NAME_UTF16 = 255            # a Windows or macOS file name, in UTF-16 units
WINDOWS_RESERVED = frozenset({"CON", "PRN", "AUX", "NUL"} | {f"COM{n}" for n in range(1, 10)} | {f"LPT{n}" for n in range(1, 10)})
_DIGITS = "0123456789"


def nfc(text: str) -> str:
    """The text in Unicode form NFC (one-piece letters): the one form every name the app makes uses (D-1283)."""
    return unicodedata.normalize("NFC", text)


def fold_key(text: str) -> str:
    """The comparison key of an id: NFC, then small letters, then NFC again. Two ids with the same key are the same id (D-1286: only capitals, or only the Unicode form, differ)."""
    return nfc(nfc(text).lower())


def is_portable_letter(char: str) -> bool:
    """True for a Latin letter, with an accent or without (a, aa-ring, ae-ligature, o-slash, u-diaeresis, e-acute). A letter of another script, a combining mark and a symbol are not."""
    return len(char) == 1 and char.isalpha() and unicodedata.name(char, "").startswith("LATIN")


def is_portable_char(char: str) -> bool:
    """True for a character that an id may hold: a Latin letter, a digit 0 to 9, `_` or `-` (D-1286)."""
    return is_portable_letter(char) or char in _DIGITS or char in "_-"


def utf16_length(text: str) -> int:
    """The length in UTF-16 units, which is what Windows and macOS count in a name (a letter outside the BMP counts 2)."""
    return len(text.encode("utf-16-le")) // 2


def name_length_problem(name: str) -> Optional[str]:
    """None, or one plain sentence when `name` (one file or folder name) is over what a system accepts: 255 UTF-8 bytes (Linux) or 255 UTF-16 units (Windows, macOS). The name is judged in NFC."""
    form = nfc(name)
    size, units = len(form.encode("utf-8")), utf16_length(form)
    if size > MAX_NAME_BYTES:
        return f"the name is {size} bytes long in UTF-8 ({len(form)} characters), and a Linux file name stops at {MAX_NAME_BYTES} bytes (a letter such as the Nordic ones takes 2 bytes)"
    if units > MAX_NAME_UTF16:
        return f"the name is {units} characters long, and Windows and macOS stop at {MAX_NAME_UTF16}"
    return None


FORBIDDEN_IN_NAMES = frozenset('<>:"/\\|?*')


def id_problem(identifier: object, *, kind: str = "id", free_text: bool = False) -> Optional[str]:
    """None, or one plain sentence when `identifier` cannot be an id: not text, empty, a character outside the portable set, a hyphen first (D-1346: a command-line tool reads it as an option; a digit first is allowed), a Windows reserved name, or too long as a name (D-1286).

    The id is judged in NFC (a name that arrived in NFD is the same id) and is never changed.

    `free_text=True` (the group id, D-1305: free text as the recipe writes it, except characters no file name can hold): a space, an emoji, another script or punctuation is allowed, because
    recipes write group ids such as 'Quality Control' and 'Cat <cat emoji>'; only a control character, a character that no file name may hold on Windows (`< > : " / \\ | ? *`), a trailing space or dot,
    a reserved name and a length over the limits are refused. The group id never names a file (the page element id made from it is `ascii_token`, D-1310); the refusals are the one set of N01."""
    if not isinstance(identifier, str) or not identifier:
        return f"the {kind} is empty or is not text"
    form = nfc(identifier)
    odd: List[str] = []
    for char in form:
        wrong = (char in FORBIDDEN_IN_NAMES or unicodedata.category(char).startswith("C")) if free_text else not is_portable_char(char)
        if wrong and char not in odd:
            odd.append(char)
    if free_text and not odd and form[-1] in " .":
        odd.append(form[-1])
    if odd:
        shown = ", ".join(f"{char!r} (U+{ord(char):04X})" for char in odd[:4])
        if free_text:
            return (f"the {kind} {identifier!r} holds a character that a file name cannot hold on every system: {shown}; "
                    "a control character, one of < > : \" / \\ | ? * and a space or dot at the end are refused")
        return (f"the {kind} {identifier!r} holds a character that is not portable: {shown}; an id may hold Latin letters (with accents, such as the Nordic ones), digits 0 to 9, `_` and `-`, "
                "because it becomes a file and folder name")
    if not free_text and form[0] == "-":
        # D-1346 (PROVISIONAL words): a leading hyphen is read as an option by command-line tools (`ls -x`, `rm -x`) when the id is a file or folder name; a digit first is fine
        return (f"the {kind} {identifier!r} starts with a hyphen, and command-line tools read a name that starts with a hyphen as an option, "
                "so the id cannot name a file or a folder safely; start it with a letter or a digit (a hyphen inside the id is fine)")
    if form.upper() in WINDOWS_RESERVED:
        return f"the {kind} {identifier!r} is a name that Windows reserves for a device (CON, PRN, AUX, NUL, COM1 to COM9, LPT1 to LPT9)"
    long = name_length_problem(form)
    if long:
        return f"the {kind} {identifier!r}: {long}"
    return None


def slug_problem(value: object, kind: str) -> Optional[str]:
    """None, or one plain sentence, when `value` is not an id a user may create in BLUEPRINT for `kind` ("recipe", "group", "plot" or "table", which is also a join): exactly what the recipe check
    accepts for that kind (N01 and P03 for the others, the recipe id form for "recipe"; D-1279, D-1286). The one definition of the rule for every form that makes an id, so the forms cannot
    drift from the check. The sentence says what is accepted for the kind: a plot id has small letters (and may hold a hyphen, D-1344), the others may also hold capitals."""
    lead = ("The plot ID is snake_case (hyphens allowed): a Latin letter first (the Nordic ones too), then small letters, digits, underscores and hyphens" if kind == "plot"
            else "The ID may hold Latin letters (the Nordic ones too), digits, underscores and hyphens, and nothing else")
    if not isinstance(value, str) or not value.strip():
        return f"{lead}: it is empty."
    if kind == "recipe":
        return None if IdForm().match(value) else f"{lead}; it starts with a letter or a digit: " + (id_problem(value, kind="recipe id") or "it does not start with a letter or a digit")
    if kind == "plot":
        if not is_snake(value):
            return f"{lead}: a plot id starts with a letter and has small letters only (no space, no capitals)."
        problem = id_problem(value, kind="plot id")
        return f"{lead}: {problem}" if problem else None
    if kind == "group":
        # D-1305 (replaces D-1286 for group ids): free text, the same set as N01 (`id_problem(free_text=True)`)
        problem = id_problem(value, kind="group id", free_text=True)
        return f"A group ID is free text (a space, an emoji or another language is fine), except characters no file name can hold: {problem}" if problem else None
    problem = id_problem(value, kind=f"{kind} id")
    return f"{lead}: {problem}" if problem else None


def is_snake(identifier: object) -> bool:
    """True when `identifier` has the form of a plot id: it starts with a Latin letter and holds small Latin letters (accents allowed), digits, underscores and hyphens only (D-1344). Judged in NFC. Reserved names and
    length are `id_problem`'s."""
    if not isinstance(identifier, str) or not identifier:
        return False
    form = nfc(identifier)
    return is_portable_letter(form[0]) and all(is_portable_char(c) and not c.isupper() for c in form)


class IdForm:
    """The form of a recipe id: the portable set, starting with a letter or a digit (the id is the file name). `.match(value)` is true or false, like a compiled pattern's."""

    def match(self, value: object) -> bool:
        if not isinstance(value, str) or id_problem(value) is not None:
            return False
        first = nfc(value)[0]
        return is_portable_letter(first) or first in _DIGITS


def collision_groups(names: Iterable[str]) -> List[Tuple[str, ...]]:
    """The groups of names that are the same id (equal `fold_key`: only capitals or only the Unicode form differ), each with its distinct spellings as written, in first-seen order. A name seen twice
    exactly as written is not a collision."""
    seen: dict[str, List[str]] = {}
    for name in names:
        spellings = seen.setdefault(fold_key(name), [])
        if name not in spellings:
            spellings.append(name)
    return [tuple(spellings) for spellings in seen.values() if len(spellings) > 1]


def file_stem(text: str, limit: Optional[int] = None) -> str:
    """A file or folder name made from a human label: NFC, every character outside the portable set becomes `_`, cut to `limit` characters; a Windows reserved name gets a `_` at the end.

    Letters are kept (the Norwegian letters stay what they are). Two labels can give the same stem: a caller that makes several names from several labels uses `unique_name`."""
    stem = "".join(char if is_portable_char(char) else "_" for char in nfc(text))
    if limit is not None:
        stem = stem[:limit]
    return stem + "_" if stem.upper() in WINDOWS_RESERVED else stem


def unique_name(name: str, taken: Set[str]) -> str:
    """`name`, or `name_2`, `name_3` ... when a name with the same `fold_key` is in `taken` (a file system that ignores capitals, or one that stores the other Unicode form, would put two names in one
    place). The key of the name returned is added to `taken`."""
    candidate, number = name, 1
    while fold_key(candidate) in taken:
        number += 1
        candidate = f"{name}_{number}"
    taken.add(fold_key(candidate))
    return candidate


_RAW_TOKEN = frozenset("abcdefghijklmnopqrstuvwxyz0123456789_")
_RAW_TOKEN_CASED = _RAW_TOKEN | frozenset("ABCDEFGHIJKLMNOPQRSTUVWY" "Z")      # no capital X: it is the escape mark


def ascii_token(text: str, keep_case: bool = False) -> str:
    """An ASCII form of `text` for an internal name (a browser id, a figure id, a diagram node, a picture inside a report render), made to be reversible and one to one: two ids that are
    not the same id (`fold_key`) never give the same token, whatever their letters (PROVISIONAL form, the simplest reversible one).

    The text is put in NFC and in small letters (ids that differ only by capitals are one id, D-1286); each character of `a-z`, `0-9` and `_` stays as it is, every other character becomes `X`, its code
    point in capital hexadecimal digits, and `X` again (an aa-ring is `XE5X`). A capital `X` is never left as it is, so the token is read back without doubt. An id made of the characters that
    stay (every snake_case id of the ASCII kind) is its own token. The empty text gives `XX`. The token has no hyphen: Shiny reads a hyphen in an id as the separator of a module.

    `keep_case=True` (the nodes of the BLUEPRINT graph: a join `QA_Table` and a plot `qa_table` are two nodes, though they differ only by capitals, because they are ids of two kinds): the text is put in
    NFC only and a capital Latin letter stays (a capital `X` is written `X58X`); `from_ascii_token` reads the lower-case form only."""
    out: List[str] = []
    raw = _RAW_TOKEN_CASED if keep_case else _RAW_TOKEN
    for char in (nfc(text) if keep_case else fold_key(text)):
        out.append(char if char in raw else f"X{ord(char):X}X")
    return "".join(out) or "XX"


def from_ascii_token(token: str) -> str:
    """The text that `ascii_token` was made from, in NFC and small letters (what the token keeps of it)."""
    out: List[str] = []
    rest = token
    while rest:
        if rest[0] == "X":
            end = rest.index("X", 1)
            out.append(chr(int(rest[1:end], 16)) if end > 1 else "")
            rest = rest[end + 1:]
        else:
            out.append(rest[0])
            rest = rest[1:]
    return "".join(out)
