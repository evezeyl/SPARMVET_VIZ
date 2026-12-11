"""Groups of values that differ only by a named kind of difference: the shared function of HOME's look-alike warning and TEST_LAB's set check.

D-1161 (one function, the same words, for the data-matching problems), D-1176 (the ends of a value are trimmed with HOME's own strip set),
D-1177 (another Unicode form is the user's decision), D-1178 (HOME warns on capitals and invisible look-alikes only), D-1186 and D-1192 (inside
values), D-1193 (similar spellings are TEST_LAB's own, `difflib`, not here). Design: `.claude/design/studies/testlab_2026-12/round4/design.md`,
section 6.1 (this module), 5.2 (the kinds), 5.8 (what is invisible).

What it does, and nothing else:
- `variant_groups` takes the values with the places they were found in and returns groups of two or more DISTINCT written forms that become equal when
  one named kind of difference is ignored. It never merges, changes or chooses: it returns groups. The order of the groups, of their members and of
  the places is fixed by the values, so the input order changes nothing (a replay gives the same bytes).
- A group has the strongest kind at which its members share a key. A weaker kind never reports a pair as a stronger one: `S1-2` and `S12`, or `S01`
  and `S001`, are only ever in a weak group (they can be two real samples). A set of values already grouped at a stronger kind is not repeated at a
  weaker one.
- NFKC is never applied: it turns `²` into `2` and full-width digits into ASCII digits, which are other characters, not another way of writing the same one.
- `cleaned` is the suggested form (never a value that holds an invisible character, F12); `spelled` shows every invisible or unusual character of a
  value, so that `S010<U+200B>` and `S010` do not look equal on a screen.

Pure standard library. No Polars, no file, no Shiny, no other library of the repository.

PROVISIONAL (an agent's choices, listed in the report of the slice; the owner has not read them): every word of `group_sentence`; the one rule of the
kind `affix` (a value that continues another after a separator, `S001` and `S001_R1`, behind only because pipelines add suffixes; compared at the level of capitals and dashes); a value whose key
is empty (nothing but invisible characters and spaces) is not grouped, as a missing id is no id (D-0775); the short name `<NBSP>` in `spelled`; the
`RULES_VERSION` number; the length of the group id (10 hex characters).

# @deps
# provides: function:variant_groups, function:spelled, function:cleaned, function:group_sentence, constant:KINDS, constant:HOME_KINDS, constant:RULES_VERSION
# consumed_by: libs/test_lab/src/test_lab/cleaning.py, libs/utils/tests/test_value_variants.py (slice TL2 wires it to utils.id_completion)
# doc: .claude/design/studies/testlab_2026-12/round4/design.md (6.1), .claude/knowledge/decision_ledger.md (D-1161)
# @end_deps
"""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from dataclasses import dataclass
from typing import Callable, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

# Bumped when a key function, a kind or the order of the kinds changes; written in every decision record beside unicodedata.unidata_version.
RULES_VERSION = 2

# strongest first
INVISIBLE_OR_FORM = "invisible_or_form"
CAPITALS = "capitals"
DASH = "dash"
SEPARATOR_KIND = "separator_kind"
SEPARATOR_MISSING = "separator_missing"
LEADING_ZEROS = "leading_zeros"
AFFIX = "affix"

KINDS: Tuple[str, ...] = (INVISIBLE_OR_FORM, CAPITALS, DASH, SEPARATOR_KIND, SEPARATOR_MISSING, LEADING_ZEROS, AFFIX)
STRONG, MEDIUM, WEAK = "strong", "medium", "weak"
STRENGTH: Dict[str, str] = {INVISIBLE_OR_FORM: STRONG, CAPITALS: STRONG, DASH: MEDIUM, SEPARATOR_KIND: MEDIUM,
                            SEPARATOR_MISSING: WEAK, LEADING_ZEROS: WEAK, AFFIX: WEAK}
# D-1178: HOME warns on these two only
HOME_KINDS: Tuple[str, ...] = (INVISIBLE_OR_FORM, CAPITALS)

# HOME's strip (Polars `str.strip_chars()`, `declared.py`): 25 code points, measured over every code point (design F6). Python's `str.strip()` also
# removes U+001C to U+001F, so it is not used.
STRIP_SET = "".join(map(chr, [0x09, 0x0A, 0x0B, 0x0C, 0x0D, 0x20, 0x85, 0xA0, 0x1680, *range(0x2000, 0x200B), 0x2028, 0x2029, 0x202F, 0x205F, 0x3000]))

# U+2010 to U+2015, the minus sign, the small hyphen-minus and the full-width hyphen-minus
_DASHES = dict.fromkeys(map(ord, "\u2010\u2011\u2012\u2013\u2014\u2015\u2212\ufe63\uff0d"), "-")
_SEPARATORS = "-_. "
_SEP_RUN = re.compile(r"[-_. ]+")
_LEADING_ZEROS = re.compile(r"(?<![0-9])0+(?=[0-9])")

Place = Tuple[Optional[str], Optional[int]]   # (file or table, line or None)


@dataclass(frozen=True)
class Member:
    value: str
    places: Tuple[Place, ...]


@dataclass(frozen=True)
class Group:
    id: str                       # a hash of the kind and the member values: the same across runs
    kind: str
    strength: str
    members: Tuple[Member, ...]


# ---- the keys: each kind ignores one more difference than the kind before it (NFKC is never used)

# Design 5.8: control characters U+0000 to U+001F except tab, LF and CR, and U+007F to U+009F (category Cc) are invisible; tab, LF, CR stay.
_KEPT_CONTROLS = "\t\n\r"


def _is_invisible_control(ch: str) -> bool:
    return unicodedata.category(ch) == "Cc" and ch not in _KEPT_CONTROLS


def _form_key(value: str) -> str:
    """One-letter Unicode form (NFC), no format characters (Cf) and no control characters (5.8), Unicode spaces as a plain space, ends trimmed with HOME's set."""
    if value.isascii() and value.isprintable():       # TL5a: the common case, and the same result as the loop below (an ASCII printable value has no control, format or Unicode-space character)
        return value.strip(STRIP_SET)
    return _form_key_slow(value)


def _form_key_slow(value: str) -> str:
    text = unicodedata.normalize("NFC", value)
    text = "".join("" if (unicodedata.category(c) == "Cf" or _is_invisible_control(c)) else (" " if unicodedata.category(c) == "Zs" else c) for c in text)
    return text.strip(STRIP_SET)


def _capitals_key(value: str) -> str:
    return unicodedata.normalize("NFC", _form_key(value).casefold())


def _dash_key(value: str) -> str:
    return _capitals_key(value).translate(_DASHES)


def _separator_kind_key(value: str) -> str:
    return _SEP_RUN.sub("-", _dash_key(value))


def _separator_missing_key(value: str) -> str:
    return _SEP_RUN.sub("", _dash_key(value))


def _leading_zeros_key(value: str) -> str:
    return _LEADING_ZEROS.sub("", _separator_missing_key(value))


_KEYS: Dict[str, Callable[[str], str]] = {INVISIBLE_OR_FORM: _form_key, CAPITALS: _capitals_key, DASH: _dash_key,
                                          SEPARATOR_KIND: _separator_kind_key, SEPARATOR_MISSING: _separator_missing_key,
                                          LEADING_ZEROS: _leading_zeros_key}


def _place_order(place: Place) -> Tuple[str, int, int]:
    file, line = place
    return ("" if file is None else str(file), 0 if line is not None else 1, line if line is not None else 0)


def _group_id(kind: str, values: Sequence[str]) -> str:
    return hashlib.sha256(json.dumps([kind, list(values)], ensure_ascii=True).encode("ascii")).hexdigest()[:10]


def _affix_groups(values: Sequence[str]) -> List[Tuple[str, ...]]:
    """Weak kind, PROVISIONAL: a value that continues another after a separator (`S001` and `S001_R1`; pipelines add suffixes, not prefixes).

    Compared on the dash key (capitals and dashes ignored). A root is a value that continues no other value of the set; its group is the root
    and every value that continues it. A value that continues two roots is in two groups: nothing is merged, only listed. A group with one
    member is no group.
    """
    keyed = sorted({(_dash_key(v), v) for v in values if _form_key(v)})
    keys = {k for k, _ in keyed}

    def parents(key: str) -> List[str]:
        """The other keys that `key` continues after a separator: every prefix of `key` that ends before a separator and is itself a key (found by looking up
        each prefix, so the cost is the length of the key, not the number of keys)."""
        return [key[:i] for i in range(1, len(key)) if key[i] in _SEPARATORS and key[:i] in keys]

    parent_of = {k: parents(k) for k in keys if k}
    roots = sorted(k for k in parent_of if not parent_of[k])
    root_set = set(roots)
    members_of: Dict[str, set] = {r: set() for r in roots}
    for k, v in keyed:          # one pass: a value joins the group of its own key (a root) and of every root it continues
        if k in root_set:
            members_of[k].add(v)
        for parent in parent_of.get(k, ()):
            if parent in root_set:
                members_of[parent].add(v)
    return [tuple(sorted(members_of[r])) for r in roots if len(members_of[r]) > 1]


def variant_groups(where: Mapping[str, Iterable[Place]], kinds: Sequence[str] = KINDS) -> List[Group]:
    """The groups of values that differ only by one of `kinds`; sorted; never merges; the order of the input changes nothing.

    `where` maps each written value to the places it was found in, `(file or table, line or None)`. Groups come strongest kind first, then by their first member; the members of a group are sorted by value and their places by file and line. A kind is skipped when it is not in `kinds`; the
    kinds are always read in the order of `KINDS`, whatever the order of the argument.
    """
    unknown = [k for k in kinds if k not in KINDS]
    if unknown:
        raise ValueError(f"Unknown kind of difference: {unknown}. The kinds are {list(KINDS)}.")
    wanted = [k for k in KINDS if k in kinds]
    values = sorted(where)
    seen = set()
    out: List[Group] = []
    placed = {v: tuple(sorted(set(where[v]), key=_place_order)) for v in values}   # `where` may hold one-shot iterables: read each once

    def add(kind: str, members: Tuple[str, ...]) -> None:
        if len(members) < 2 or members in seen:
            return
        seen.add(members)
        member_objs = tuple(Member(v, placed[v]) for v in members)
        out.append(Group(_group_id(kind, members), kind, STRENGTH[kind], member_objs))

    for kind in wanted:
        if kind == AFFIX:
            for members in _affix_groups(values):
                add(kind, members)
            continue
        key = _KEYS[kind]
        by_key: Dict[str, List[str]] = {}
        for v in values:
            if _form_key(v):   # no group for a value that is nothing visible: it is no id
                by_key.setdefault(key(v), []).append(v)
        for members in by_key.values():     # the values are sorted, so the groups come in the order of their first member
            add(kind, tuple(members))
    return out


# ---- what is shown

def cleaned(value: str) -> str:
    """The suggested form of a value: NFC, no format or control characters (tab, LF, CR kept), inner Unicode spaces as plain spaces, ends trimmed. Never NFKC."""
    return _form_key(value)


def spelled(value: str) -> str:
    """The value with every invisible or unusual character written out: `S010<U+200B>`, `S1<NBSP>`, `A<U+030A>7`.

    Written out: control, format, unassigned, private-use and surrogate characters; spaces other than the plain space; line and paragraph
    separators; and a combining mark that composes with the character before it (the separate accent mark of the other Unicode form).
    Visible letters, a plain space and a combining mark that does not compose (a script that has its own) are left as they are.
    """
    out: List[str] = []
    for i, ch in enumerate(value):
        cat = unicodedata.category(ch)
        if ch == "\u00a0":
            out.append("<NBSP>")
        elif cat in ("Cc", "Cf", "Cn", "Co", "Cs", "Zl", "Zp") or (cat == "Zs" and ch != " "):
            out.append(f"<U+{ord(ch):04X}>")
        elif cat in ("Mn", "Me") and i > 0 and len(unicodedata.normalize("NFC", value[i - 1] + ch)) == 1:
            out.append(f"<U+{ord(ch):04X}>")
        else:
            out.append(ch)
    return "".join(out)


_PHRASES: Dict[str, str] = {
    INVISIBLE_OR_FORM: "These look the same but are written differently (an invisible character, an unusual space or a separate accent mark)",
    CAPITALS: "Only capitals differ",
    DASH: "Only the kind of dash differs",
    SEPARATOR_KIND: "Only the separator differs (a dash, an underscore, a dot or a space)",
    SEPARATOR_MISSING: "Possibly the same {what}, written with and without a separator",
    LEADING_ZEROS: "Possibly the same {what}, written with and without leading zeros",
    AFFIX: "Possibly the same {what}: one is written inside the other",
}
_WEAK_RISK: Dict[str, str] = {
    SEPARATOR_MISSING: " This kind can also join different {what}s (`S1-2` and `S12`): check before you choose.",
    LEADING_ZEROS: " This kind can also join different {what}s when both exist (`S01` and `S001`): check before you choose.",
    AFFIX: " This kind can also join a {what} and its repeat (`S001` and `S001_R1`): check before you choose.",
}


def _where_text(places: Sequence[Place]) -> str:
    by_file: Dict[str, List[int]] = {}
    for file, line in places:
        by_file.setdefault("" if file is None else str(file), [])
        if line is not None:
            by_file[("" if file is None else str(file))].append(line)
    parts = []
    for file in by_file:
        lines = by_file[file]
        if not lines:
            parts.append(file)
        else:
            word = "line" if len(lines) == 1 else "lines"
            parts.append(f"{file} {word} {', '.join(str(n) for n in lines)}".strip())
    return "; ".join(p for p in parts if p)


def group_sentence(group: Group, what: str) -> str:
    """The one text of a group, used by HOME and by TEST_LAB (D-1161): `Only capitals differ: `S010` (meta.tsv line 157), `s010` (amr.csv line 153).`

    `what` names the thing in the weak kinds ("sample": "Possibly the same sample, ..."). Every value is shown spelled, so that an invisible
    character is seen. The words are PROVISIONAL (read by the owner in slice TL-W).
    """
    head = _PHRASES[group.kind].format(what=what)
    listed = ", ".join(f"`{spelled(m.value)}`" + (f" ({_where_text(m.places)})" if m.places else "") for m in group.members)
    text = f"{head}: {listed}."
    if group.strength == WEAK:
        text += _WEAK_RISK[group.kind].format(what=what)
    return text
