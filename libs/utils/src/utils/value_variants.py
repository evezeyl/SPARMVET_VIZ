"""Groups of values that differ only by a named kind of difference: the shared function of HOME's look-alike warning and TEST_LAB's set check.

D-1161 (one function, the same words, for the data-matching problems), D-1176 (the ends of a value are trimmed with HOME's own strip set),
D-1177 (another Unicode form is the user's decision), D-1287 (HOME warns about EVERY kind this function finds; it replaces in part D-1178, which limited HOME
to capitals and invisible look-alikes; the similar-spelling kind and the Excel-date kind are in this function, so that HOME and TEST_LAB find the same things),
D-1186 and D-1192 (inside values), D-1193 (similar spellings are always listed in TEST_LAB). Design: `.claude/design/studies/testlab_2026-12/round4/design.md`,
section 6.1 (this module), 5.2 (the kinds), 5.8 (what is invisible).

What it does, and nothing else:
- `variant_groups` takes the values with the places they were found in and returns groups of two or more DISTINCT written forms that become equal when
  one named kind of difference is ignored. It never merges, changes or chooses: it returns groups. The order of the groups, of their members and of
  the places is fixed by the values, so the input order changes nothing (a replay gives the same bytes).
- A group has the strongest kind at which its members share a key. A weaker kind never reports a pair as a stronger one: `S1-2` and `S12`, or `S01`
  and `S001`, are only ever in a weak group (they can be two real samples). A set of values already grouped at a stronger kind is not repeated at a
  weaker one.
- Two more kinds are found by their own functions, because they do not group values by a key: `similar_pairs` (ids that are written alike but are not the same
  value, only for an id that is missing from a file the other is in; `difflib`; a GUESS) and `excel_date_groups` (a value written the way Excel shows a name that
  it turned into a date: `2-Sep`; possible, check). `lookalike_groups` runs every kind and returns all the groups, strongest kind first.
- NFKC is never applied: it turns `²` into `2` and full-width digits into ASCII digits, which are other characters, not another way of writing the same one.
- `cleaned` is the suggested form (never a value that holds an invisible character, F12); `spelled` shows every invisible or unusual character of a
  value, so that `S010<U+200B>` and `S010` do not look equal on a screen.

Pure standard library. No Polars, no file, no Shiny, no other library of the repository.

PROVISIONAL (an agent's choices, listed in the report of the slice; the owner has not read them): every word of `group_sentence` and `kind_sentence`; the shapes of the
Excel-date kind (month names in English and Norwegian, a separator between day and month, an optional year; nothing else is called an Excel date) and of the
similar-spelling kind as a group (one group of two members for each pair); how many groups a line lists before "and N more" (`LINE_LIMIT`); the one rule of the
kind `affix` (a value that continues another after a separator, `S001` and `S001_R1`, behind only because pipelines add suffixes; compared at the level of capitals and dashes); a value whose key
is empty (nothing but invisible characters and spaces) is not grouped, as a missing id is no id (D-0775); the short name `<NBSP>` in `spelled`; the
`RULES_VERSION` number; the length of the group id (10 hex characters).

# @deps
# provides: function:variant_groups, function:similar_pairs, function:differ_only_in_numbers, function:numbers_typing_error, function:numbers_pair_suggested, function:near_miss, function:excel_date_groups, function:lookalike_groups, function:kind_sentence, function:section_of, function:spelled, function:cleaned, function:group_sentence, constant:KINDS, constant:ALL_KINDS, constant:HOME_KINDS, constant:RULES_VERSION
# consumed_by: libs/viz_factory/src/viz_factory/label_pairing.py, libs/test_lab/src/test_lab/cleaning.py, libs/utils/src/utils/id_completion.py, libs/utils/tests/test_value_variants.py, libs/utils/tests/test_lookalike_kinds.py
# doc: .claude/design/studies/testlab_2026-12/round4/design.md (6.1), .claude/knowledge/decision_ledger.md (D-1161)
# @end_deps
"""
from __future__ import annotations

import difflib
import hashlib
import json
import re
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from typing import Callable, Collection, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

# Bumped when a key function, a kind or the order of the kinds changes; written in every decision record beside unicodedata.unidata_version.
RULES_VERSION = 5

# strongest first
INVISIBLE_OR_FORM = "invisible_or_form"
CAPITALS = "capitals"
DASH = "dash"
SEPARATOR_KIND = "separator_kind"
SEPARATOR_MISSING = "separator_missing"
LEADING_ZEROS = "leading_zeros"
AFFIX = "affix"

SIMILAR = "similar_spelling"
EXCEL_DATE = "excel_date"

# The kinds that group values by a key: what `variant_groups` reads.
KINDS: Tuple[str, ...] = (INVISIBLE_OR_FORM, CAPITALS, DASH, SEPARATOR_KIND, SEPARATOR_MISSING, LEADING_ZEROS, AFFIX)
# Every kind the function finds, strongest first: the keyed kinds, then the two that have their own functions.
ALL_KINDS: Tuple[str, ...] = KINDS + (SIMILAR, EXCEL_DATE)
STRONG, MEDIUM, WEAK, GUESS = "strong", "medium", "weak", "guess"
STRENGTH: Dict[str, str] = {INVISIBLE_OR_FORM: STRONG, CAPITALS: STRONG, DASH: MEDIUM, SEPARATOR_KIND: MEDIUM,
                            SEPARATOR_MISSING: WEAK, LEADING_ZEROS: WEAK, AFFIX: WEAK, SIMILAR: GUESS, EXCEL_DATE: WEAK}
# D-1287: HOME warns about every kind (D-1178 limited it to the two strong kinds `INVISIBLE_OR_FORM` and `CAPITALS`)
HOME_KINDS: Tuple[str, ...] = ALL_KINDS
# The words of the five sections HOME shows, strongest first (D-1287); PROVISIONAL
SECTIONS: Dict[str, str] = {INVISIBLE_OR_FORM: "Sure", CAPITALS: "Sure", DASH: "Likely", SEPARATOR_KIND: "Likely", SEPARATOR_MISSING: "Possible, check",
                            LEADING_ZEROS: "Possible, check", AFFIX: "Possible, check", SIMILAR: "Similar spelling", EXCEL_DATE: "Excel date (possible, check)"}
# similar spellings (`similar_pairs`): the measure is `difflib`'s ratio of the cleaned forms and of the same forms with their words sorted
SIMILAR_THRESHOLD = 0.75
SIMILAR_CAP = 2_000_000                       # candidate pairs looked at; more is not compared and the result says so
LINE_LIMIT = 3                                # groups of one kind that a line of `kind_sentence` lists before "and N more"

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
    return unicodedata.normalize("NFC", _form_key(value).lower())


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


# ---- the two kinds that do not group by a key

@dataclass(frozen=True)
class SimilarFound:
    """Two ids that are written alike but are not the same value (a GUESS, `ratio` 0 to 1). `first` sorts before `second`."""
    first: str
    second: str
    ratio: float
    differ_by_one: bool


@dataclass(frozen=True)
class SimilarResult:
    """`pairs` strongest ratio first; `compared` is how many pairs were looked at; `skipped` is a plain sentence when there were too many to compare (then no pair is given).
    `numbers_only` are the pairs that differ only in their numbers and are left out (they do not meet `numbers_pair_suggested`, or the check is off), however alike they are;
    each is `(first, second)`, sorted."""
    pairs: Tuple[SimilarFound, ...] = ()
    compared: int = 0
    skipped: Optional[str] = None
    numbers_only: Tuple[Tuple[str, str], ...] = ()


_DIGIT_RUN = re.compile(r"\d+")
_DIGIT = re.compile(r"\d")


def _ascii_digits(text: str) -> str:
    """The same text with every decimal digit of any script written as 0 to 9, so that numbers are compared as numbers (a full-width `1` is a `1`)."""
    return _DIGIT.sub(lambda m: str(int(m[0])), text)


def differ_only_in_numbers(first: str, second: str) -> bool:
    """True when the two ids are written the same except for the numbers in them (`sample_2023_001`, `sample_2023_002`). The same number written differently (`S1`, `S01`,
    a full-width digit) is not this case: the numbers are equal."""
    a, b = _ascii_digits(cleaned(first)), _ascii_digits(cleaned(second))
    if _DIGIT_RUN.sub("\0", a) != _DIGIT_RUN.sub("\0", b):
        return False
    return [n.lstrip("0") for n in _DIGIT_RUN.findall(a)] != [n.lstrip("0") for n in _DIGIT_RUN.findall(b)]


def numbers_typing_error(first: str, second: str) -> bool:
    """True when two ids that differ only in their numbers look like a typing error: the same length, and exactly one digit is different or two neighbouring digits are
    swapped. Digits on the two sides of a separator are not neighbours; a digit too many or too few is not this case."""
    if not differ_only_in_numbers(first, second):
        return False
    a, b = _ascii_digits(cleaned(first)), _ascii_digits(cleaned(second))
    if len(a) != len(b):
        return False
    at = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
    if not all(a[i].isdigit() and b[i].isdigit() for i in at):
        return False
    return len(at) == 1 or (len(at) == 2 and at[1] == at[0] + 1 and a[at[0]] == b[at[1]] and a[at[1]] == b[at[0]])


def numbers_pair_suggested(first: str, second: str, first_in: Collection[str], second_in: Collection[str]) -> bool:
    """The one rule for a pair that differs only in its numbers, used by TEST_LAB and HOME's warning: it is suggested, as a guess, only when neither id has a match (each is
    in one table only, and not in the same one) and the numbers look like a typing error (`numbers_typing_error`)."""
    return _each_alone(first_in, second_in) and numbers_typing_error(first, second)


def _each_alone(first_in: Collection[str], second_in: Collection[str]) -> bool:
    """True when each of the two ids is in one table only, and the two tables are not the same one."""
    a, b = frozenset(first_in), frozenset(second_in)
    return len(a) == 1 and len(b) == 1 and a != b


MEMO_LIMIT = 500_000            # PROVISIONAL: the entries kept in one dict of a memo; beyond it a pair is measured again, the result is the same


def keep(held: dict, key, value) -> None:
    """Put `value` in a dict of a memo of `similar_pairs`, unless the dict is full (`MEMO_LIMIT`)."""
    if len(held) < MEMO_LIMIT:
        held[key] = value


def similar_pairs(found_in: Mapping[str, Collection[str]], universe: Collection[str], group_of: Optional[Mapping[str, Collection[str]]] = None,
                  threshold: Optional[float] = None, cap: Optional[int] = None, numbers_check: bool = True, memo: Optional[dict] = None) -> SimilarResult:
    """The similar spellings: ids that are missing from at least one file (table) of the set, against the ids of the other files; the measure is `difflib`'s ratio of
    the cleaned forms and of the same forms with their words sorted, whichever is higher; `threshold` (0.75) and above. A pair that meets `numbers_pair_suggested` is offered whatever
    the threshold, when `numbers_check` is on. A pair of two ids that are both present in
    every file where the other is, or that already share a group (`group_of`: value -> the ids of its groups), is not offered. A pair that differs only in its numbers is
    offered only when `numbers_pair_suggested` says so and `numbers_check` is on (the user of TEST_LAB may turn it off); else it is listed in `numbers_only`, whatever
    `threshold` is: the count must say what was left out. Only ids
    with no match in another file are candidates (D-1287). Never merges; the order of the input changes nothing (the values are sorted).

    `found_in` maps each value to the files (tables) it is in; `universe` is every file of the set. With fewer than two files nothing is compared. This is the one
    definition of the kind: TEST_LAB (`test_lab.cleaning`) and HOME's id warning both call it (D-1161).

    `memo`: a dict of the caller, filled with what depends only on the written values of a pair (and on `threshold`), so that a caller that checks almost the same ids again
    does not measure the same pair twice. It never changes the result. It lives as long as the caller keeps it, each dict of it holds at most `MEMO_LIMIT` entries, and with
    no memo no pair is kept at all."""
    threshold = SIMILAR_THRESHOLD if threshold is None else threshold
    cap = SIMILAR_CAP if cap is None else cap
    universe = frozenset(universe)
    if len(universe) < 2:
        return SimilarResult()
    seen_in = {v: frozenset(t) for v, t in found_in.items()}
    values = sorted(seen_in)
    candidates = [v for v in values if seen_in[v] != universe]
    pairs_to_look = len(candidates) * len(values)
    if pairs_to_look > cap:
        return SimilarResult(skipped=f"{len(candidates)} ids are missing from a file and there are {len(values)} ids in all, which is more than the {cap:,} pairs this check looks at: "
                                     "similar spellings were not looked for. Check that the id columns are the right ones.")
    group_of = group_of or {}
    # what a memo holds, by dict; (c, o) in this order: difflib's ratio is not symmetric
    differs_held: Optional[dict] = None if memo is None else memo.setdefault("differ_only_in_numbers", {})      # (c, o) -> bool
    typing_held: Optional[dict] = None if memo is None else memo.setdefault("typing_error", {})                 # (c, o) -> bool
    ratios_held: Optional[dict] = None if memo is None else memo.setdefault("ratios", {})                       # (c, o, typing error, threshold) -> the ratio
    key1 = {v: cleaned(v) for v in values}
    key2 = {v: " ".join(sorted(k.split())) for v, k in key1.items()}
    cand_set = set(candidates)
    # two ids can differ only in their numbers only when they are the same text apart from the numbers: a cheap test before the rule
    shape = {v: _DIGIT_RUN.sub("\0", _ascii_digits(k)) for v, k in key1.items()}
    missing = {v: universe - seen_in[v] for v in values}            # once for each id, not once for each pair
    out, compared, numbers_only = [], 0, []
    for c in candidates:
        sm: Optional[difflib.SequenceMatcher] = None
        tok: Optional[difflib.SequenceMatcher] = None
        miss_c = missing[c]
        groups_c = set(group_of.get(c, ()))
        for o in values:
            if o == c or (o in cand_set and o < c):
                continue                                     # a pair of two candidates is looked at once, from the smaller
            if seen_in[o].isdisjoint(miss_c) and seen_in[c].isdisjoint(missing[o]):
                continue                                     # neither is missing from a file that the other is in
            if groups_c and not groups_c.isdisjoint(group_of.get(o, ())):
                continue                                     # already offered as a group
            compared += 1
            typo = False
            if shape[c] == shape[o]:
                differs = None if differs_held is None else differs_held.get((c, o))
                if differs is None:
                    differs = differ_only_in_numbers(c, o)
                    if differs_held is not None:
                        keep(differs_held, (c, o), differs)
                if differs:
                    # the rule of `numbers_pair_suggested`, in its order: the typing error is looked for only when it can decide
                    if numbers_check and _each_alone(seen_in[c], seen_in[o]):
                        typo = None if typing_held is None else typing_held.get((c, o))
                        if typo is None:
                            typo = numbers_typing_error(c, o)
                            if typing_held is not None:
                                keep(typing_held, (c, o), typo)
                    if not typo:
                        numbers_only.append(tuple(sorted((c, o))))       # before the value is looked at: every left-out pair is counted
                        continue
            ratio = None if ratios_held is None else ratios_held.get((c, o, typo, threshold))
            if ratio is None:
                ratio = 0.0
                if sm is None:
                    sm = difflib.SequenceMatcher(None, autojunk=False)
                    sm.set_seq2(key1[c])
                sm.set_seq1(key1[o])
                if typo or (sm.real_quick_ratio() >= threshold and sm.quick_ratio() >= threshold):
                    ratio = sm.ratio()
                if " " in key1[c] or " " in key1[o]:             # rearranged words: the same ratio on the words sorted
                    if tok is None:
                        tok = difflib.SequenceMatcher(None, autojunk=False)
                        tok.set_seq2(key2[c])
                    tok.set_seq1(key2[o])
                    ratio = max(ratio, tok.ratio())
                if ratios_held is not None:
                    keep(ratios_held, (c, o, typo, threshold), ratio)
            if typo or ratio >= threshold:
                first, second = sorted((c, o))
                out.append((ratio, first, second))
    found = []
    for ratio, first, second in sorted(out, key=lambda x: (-x[0], x[1], x[2])):
        one = len(first) == len(second) and sum(1 for x, y in zip(first, second) if x != y) == 1
        found.append(SimilarFound(first, second, round(ratio, 4), one))
    return SimilarResult(tuple(found), compared, numbers_only=tuple(sorted(numbers_only)))


# Excel turns a name such as `SEPT2` or `MARCH1` into a date and shows it as `2-Sep` or `1-Mar` (a date format with a day and a month and no year). Month names in English
# and Norwegian, a separator between the day and the month, an optional year. Nothing else is called an Excel date (PROVISIONAL).
_MONTH_NAMES = "jan|feb|mar|apr|may|mai|jun|jul|aug|sep|oct|okt|nov|dec|des"
_EXCEL_DATE = re.compile(rf"(?:[0-9]{{1,2}}[-/. ](?:{_MONTH_NAMES})|(?:{_MONTH_NAMES})[-/. ][0-9]{{1,2}})\.?(?:[-/. ][0-9]{{2,4}})?", re.IGNORECASE)


def is_excel_date(value: str) -> bool:
    """True when the value is written the way Excel shows a name it turned into a date: `2-Sep`, `Sep-2`, `02.sep`, `1-Mar-23`. Judged on the cleaned form."""
    return _EXCEL_DATE.fullmatch(cleaned(value)) is not None


def excel_date_groups(where: Mapping[str, Iterable[Place]]) -> List[Group]:
    """One group of one member for each value that looks like a name Excel turned into a date; sorted by value; weak (possible, check): it may be a real id."""
    placed = {v: tuple(sorted(set(where[v]), key=_place_order)) for v in sorted(where)}
    return [Group(_group_id(EXCEL_DATE, (v,)), EXCEL_DATE, STRENGTH[EXCEL_DATE], (Member(v, placed[v]),)) for v in placed if cleaned(v) and is_excel_date(v)]


def _similar_groups(where: Mapping[str, Iterable[Place]], tables: Collection[str], held: Mapping[str, Collection[str]]) -> Tuple[List[Group], Optional[str]]:
    found_in = {v: {("" if f is None else str(f)) for f, _ in places} for v, places in ((v, tuple(where[v])) for v in where)}
    result = similar_pairs(found_in, {("" if t is None else str(t)) for t in tables}, held)
    placed = {v: tuple(sorted(set(where[v]), key=_place_order)) for v in where}
    groups = [Group(_group_id(SIMILAR, (p.first, p.second)), SIMILAR, STRENGTH[SIMILAR], (Member(p.first, placed[p.first]), Member(p.second, placed[p.second]))) for p in result.pairs]
    return groups, result.skipped


def lookalike_groups(where: Mapping[str, Iterable[Place]], tables: Collection[str], kinds: Sequence[str] = ALL_KINDS) -> Tuple[List[Group], Optional[str]]:
    """Every kind of difference of `kinds` (default: all, `HOME_KINDS`): the groups, strongest kind first, and the sentence that says the similar spellings were not
    looked for (None when they were, or were not asked). `where` maps each value to the (table, line) places it was found in; `tables` are all the tables of the set (the
    similar spellings are looked for only between ids that are missing from a table the other is in). Never merges, never changes a value; the input order changes nothing."""
    unknown = [k for k in kinds if k not in ALL_KINDS]
    if unknown:
        raise ValueError(f"Unknown kind of difference: {unknown}. The kinds are {list(ALL_KINDS)}.")
    placed = {v: tuple(where[v]) for v in where}               # `where` may hold one-shot iterables: read each once
    groups = variant_groups(placed, [k for k in kinds if k in KINDS])
    skipped = None
    if SIMILAR in kinds:
        held: Dict[str, set] = {}
        for g in groups:
            for m in g.members:
                held.setdefault(m.value, set()).add(g.id)
        more, skipped = _similar_groups(placed, tables, held)
        groups += more
    if EXCEL_DATE in kinds:
        groups += excel_date_groups(placed)
    return groups, skipped


def section_of(kind: str) -> str:
    """The section of HOME's warning a kind is shown in: Sure, Likely, Possible check, Similar spelling or Excel date."""
    return SECTIONS[kind]


# ---- a name that is almost a value (item 610)

_SPACE_RUN = re.compile(" {2,}")


def near_miss(name: str, value: str) -> bool:
    """True when `name` is not `value` and differs from it only in capitals, in spaces at the ends or doubled spaces (and in what cannot be seen: an
    invisible character, an unusual space, the other Unicode form). The key is the one of the kind `CAPITALS`, with runs of spaces counted as one."""
    if name == value:
        return False
    first, second = (_SPACE_RUN.sub(" ", _capitals_key(v)) for v in (name, value))
    return bool(first) and first == second


# ---- what is shown

def cleaned(value: str) -> str:
    """The suggested form of a value: NFC, no format or control characters (tab, LF, CR kept), inner Unicode spaces as plain spaces, ends trimmed. Never NFKC."""
    return _form_key(value)


@lru_cache(maxsize=65536)                        # the same few thousand ids are written out again and again (the screen, the notes)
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
    SIMILAR: "Similar spelling, a guess",
    EXCEL_DATE: "Looks like a name that Excel turned into a date",
}
_WEAK_RISK: Dict[str, str] = {
    SEPARATOR_MISSING: " This kind can also join different {what}s (`S1-2` and `S12`): check before you choose.",
    LEADING_ZEROS: " This kind can also join different {what}s when both exist (`S01` and `S001`): check before you choose.",
    AFFIX: " This kind can also join one {what} and its repeat (`S001` and `S001_R1`): check before you choose.",
    SIMILAR: " They may be two different {what}s.",
    EXCEL_DATE: " It cannot be recovered from the file: check it against the source.",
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


def _listing(group: Group) -> str:
    return ", ".join(f"`{spelled(m.value)}`" + (f" ({_where_text(m.places)})" if m.places else "") for m in group.members)


def group_sentence(group: Group, what: str) -> str:
    """The one text of a group, used by HOME and by TEST_LAB (D-1161): `Only capitals differ: `S010` (meta.tsv line 157), `s010` (amr.csv line 153).`

    `what` names the thing in the weak kinds ("sample": "Possibly the same sample, ..."). Every value is shown spelled, so that an invisible
    character is seen. The words are PROVISIONAL (read by the owner in slice TL-W)."""
    head = _PHRASES[group.kind].format(what=what)
    text = f"{head}: {_listing(group)}."
    if group.strength in (WEAK, GUESS):
        text += _WEAK_RISK[group.kind].format(what=what)
    return text


def kind_sentence(groups: Sequence[Group], what: str, limit: int = LINE_LIMIT) -> str:
    """ONE line for all the groups of one kind (D-1205: one line per kind of detection, even when one group holds the other): the words of the kind once, then the
    first `limit` groups, then "and N more groups of this kind". The risk sentence of a weak kind follows once. `groups` all have the same kind and come sorted."""
    if not groups:
        raise ValueError("kind_sentence needs at least one group.")
    kind = groups[0].kind
    if any(g.kind != kind for g in groups):
        raise ValueError("kind_sentence takes the groups of ONE kind.")
    head = _PHRASES[kind].format(what=what)
    shown = "; ".join(_listing(g) for g in groups[:limit])
    more = len(groups) - limit
    tail = f"; and {more} more group{'s' if more > 1 else ''} of this kind (the log of the ids lists them all)" if more > 0 else ""
    text = f"{head}: {shown}{tail}."
    if groups[0].strength in (WEAK, GUESS):
        text += _WEAK_RISK[kind].format(what=what)
    return text
