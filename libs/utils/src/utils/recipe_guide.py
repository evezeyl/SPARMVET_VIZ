"""The guide of a recipe: `<recipe id>_guide.md`, the text the recipe maker writes for the person who reads the figures (D-1634, D-1655 to D-1663, D-1763).

What a HOME user needs: to understand what the recipe does before choosing a filter. The guide says it in the author's words; the steps themselves are read from the recipe, so a user
can always compare the two. This module finds the file, reads it safely, compares the version it names with the version of the recipe and says what is missing. It never writes a guide
and never changes one (D-1663), and it refuses nothing: every problem is one plain sentence for the page (D-1656, D-1661).

The file is found by its name alone, beside the recipe (D-1634, D-1763). For a Gallery example the guide is its `example_meta.md` (D-1662). A file with the old name `<recipe id>_readme.md` is
NOT a second name: it is never opened, and where there is no guide under the new name it comes back as a guide that cannot be shown, whose one sentence says to rename it (`old_name_line`).

The form of a guide:
    Written for recipe version: 1.8                  the first line, typed by the writer (D-1663; the wording of the line is PROVISIONAL)
    <the fixed first sentence>                       `FIRST_SENTENCE` (D-1660, D-1663)
    ## <the four headings>                           `HEADINGS` (D-1661; the fourth is optional; the wording of the headings is PROVISIONAL)

A guide may have two layers (items 692 to 694). The quick guide comes first and must be enough by itself: the question, "Do not do" and "Do", the fixed warning `OTHER_USES_WARNING`, a line
per figure and, when there are details, where to read them. The details are optional and stand under the heading `DETAILS_HEADING`. A guide with "Do" or "Do not do" is a quick guide and
owes no other heading than the question; a guide with neither is an older one and is read as before.

A guide is text from somebody else: it is read as text (never run, never included), only as a regular file inside the folder of its recipe (a link that leaves the folder is not
followed), at most `max_bytes()` long (200 kB, or `recipe_guide.max_kb` of the deployment file, D-1767, D-1768), in UTF-8. The page turns it into markup with `app/shared/safe_markdown.py` only.

Pure: no Shiny, no engine.

# @deps
# provides: constant:GUIDE_SUFFIX, constant:GALLERY_GUIDE, constant:VERSION_LINE, constant:FIRST_SENTENCE, constant:HEADINGS, constant:OLD_GUIDE_SUFFIX, constant:DEFAULT_MAX_KB, constant:HIGHEST_MAX_KB, function:old_file_note, constant:SETTING_BLOCK, constant:SETTING_KEY, function:max_kb_from, function:set_max_kb, function:max_bytes, function:old_name_of, function:old_name_line, constant:DO_HEADING, constant:DONT_HEADING, constant:DETAILS_HEADING, constant:QUICK_WORDS_MAX, constant:OTHER_USES_WARNING, constant:QUICK_FORM, constant:FIGURES_HEADING, constant:MORE_HEADING, class:Layers, function:layers, function:quick_words, function:writer_advices, class:Guide, function:guide_name, function:guide_file_of, function:find_guide, function:read_guide, function:guide_from_bytes, function:version_of, function:version_is_number, function:version_notice, constant:QUOTE_THE_VERSION, function:form_notices, function:guide_version, class:PlaceOutline, function:outline_of, function:formulas_of
# consumes: libs/utils/src/utils/recipe_graph.py (build_graph), libs/utils/src/utils/recipe_tiers.py (PLACE_KINDS, plot_entry, collection_body), libs/utils/src/utils/step_words.py (step_words), libs/utils/src/utils/recipe_uses.py (RecipeUses.step_facts), libs/utils/src/utils/display_names.py (shown_names, shown_name)
# consumed_by: app/modules/recipe_copy.py, app/modules/recipe_guide_view.py, app/blueprint/export_service.py, libs/blueprint_arch/src/blueprint_arch/draft_session.py, libs/utils/tests/test_recipe_guide.py, libs/utils/tests/test_recipe_guide_layers.py, app/shared/guide_page.py, app/blueprint/guide_tab.py, app/tests/test_example_guide.py, app/tests/test_gallery_guides.py
# doc: .claude/design/spaces/HOME.md (the guide of the recipe), .claude/knowledge/decision_ledger.md (D-1634, D-1637, D-1638, D-1655 to D-1663)
# @end_deps
"""
from __future__ import annotations

import hashlib
import itertools
import re
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from utils import display_names, recipe_tiers
from utils.step_texts import Group, step_groups
from utils.step_words import Known, step_words
from utils.recipe_uses import RecipeUses
from utils.recipe_graph import build_graph

GUIDE_SUFFIX = "_guide.md"                  # D-1763: `<recipe id>_guide.md`, beside the recipe. The one place that spells the name
OLD_GUIDE_SUFFIX = "_readme.md"             # the name before D-1763: only told about, never read
GALLERY_GUIDE = "example_meta.md"           # D-1662: the guide of a Gallery example, beside its `data_analysis_recipe.yaml`
GALLERY_RECIPE = "data_analysis_recipe.yaml"
# A guide is a page to read; a longer one is not shown (D-1767). The limit is a setting of the deployment (D-1768): `recipe_guide.max_kb`, read at the start of the app, `set_max_kb`. The page is drawn on
# the server, so a guide written to be slow (from a session zip or a bundle) would make other users wait: 200 kB of such a text takes some seconds, up to about 8 CPU seconds for the slowest shapes
# measured (2026-12-26, loaded machine; `safe_markdown` searches no long paragraph for bare addresses). The example guide is 12 kB.
DEFAULT_MAX_KB = 200
HIGHEST_MAX_KB = 10_000      # PROVISIONAL: the guide is read into the memory and drawn on the server; a larger limit is refused at start
SETTING_BLOCK, SETTING_KEY = "recipe_guide", "max_kb"      # PROVISIONAL key names
_max_kb: float = DEFAULT_MAX_KB

VERSION_LINE = "Written for recipe version:"        # PROVISIONAL wording of the first line (D-1663)
FIRST_SENTENCE = ("This guide describes the recipe as its author wrote it. It does not describe the steps you add in Audit mode. You choose those steps, and you are responsible for them.")
HEADINGS = (                                        # D-1661; (the heading, whether a guide is expected to have it); PROVISIONAL wording
    ("The question this recipe answers", True),
    ("The data it expects", True),
    ("The steps and places, and what happens there", True),
    ("What each figure shows and does not show", False),
)

DO_HEADING, DONT_HEADING, DETAILS_HEADING = "Do", "Do not do", "Details"      # PROVISIONAL wording
FIGURES_HEADING, MORE_HEADING = "What each figure counts", "Where to read more"      # PROVISIONAL wording
QUICK_WORDS_MAX = 600                                                        # Eve, item 693: the quick guide, without its version line
OTHER_USES_WARNING = ("Other uses than the ones listed here can give a figure that says something false. "
                      "Check such a use yourself before you rely on the figure.")      # item 694; PROVISIONAL words
# The quick guide, in order (item 694): (text, whether it is a heading; else a sentence). The advice to the writer, BLUEPRINT's words for a recipe with no guide and the test of the template page
# read this one list, so that they cannot drift apart. `MORE_HEADING` and `DETAILS_HEADING` follow only when there are details.
QUICK_FORM = ((HEADINGS[0][0], True), (DONT_HEADING, True), (DO_HEADING, True), (OTHER_USES_WARNING, False), (FIGURES_HEADING, True))

_VERSION = re.compile(r"^\s*written for recipe version\s*:?(.*)$", re.IGNORECASE)
_FENCE = re.compile(r"^\s{0,3}(```+|~~~+)")


def max_kb_from(deployment_config: Optional[dict], deployment_path: str = "") -> float:
    """The limit of a shown guide in kB, from `recipe_guide.max_kb` of the deployment file; the default when the block or the key is not written. Raises ValueError with one plain line for a value that
    is not a number above 0 and at most `HIGHEST_MAX_KB`, or for a key that does not exist; nothing is corrected silently. PROVISIONAL words."""
    where = f"the deployment file {deployment_path}" if deployment_path else "the deployment file"
    block = (deployment_config or {}).get(SETTING_BLOCK)
    if block is None:
        return DEFAULT_MAX_KB
    if not isinstance(block, dict):
        raise ValueError(f"{SETTING_BLOCK} in {where} must be a block with {SETTING_KEY}.")
    unknown = [str(key) for key in block if key != SETTING_KEY]
    if unknown:
        raise ValueError(f"{SETTING_BLOCK}.{unknown[0]} in {where} is not a known key; the key is {SETTING_BLOCK}.{SETTING_KEY}.")
    value = block.get(SETTING_KEY, DEFAULT_MAX_KB)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 < value <= HIGHEST_MAX_KB:      # the comparison also refuses nan and infinity, and never converts a huge whole number
        shown = repr(value)
        shown = shown if len(shown) <= 40 else shown[:40] + "..."
        raise ValueError(f"{SETTING_BLOCK}.{SETTING_KEY} in {where} must be a number of kB above 0 and at most {HIGHEST_MAX_KB}, not {shown}.")
    return value


def set_max_kb(kb: float) -> None:
    """Set the limit in force for this process; the app calls it at start with `max_kb_from(...)`."""
    global _max_kb
    _max_kb = kb


def max_bytes() -> int:
    """The limit in force, in bytes (1 kB = 1000 bytes)."""
    return int(_max_kb * 1000)


@dataclass(frozen=True)
class Guide:
    """A guide as it was read. `data`: its bytes (what a copy holds). `text`: its text, "" when it cannot be shown. `problem`: why it cannot be shown, in one plain sentence ("" when it can).
    `unread`: the bytes of the file were not taken (too long, the old name, a link, not readable), so `data` says nothing about its content and is never compared."""
    name: str
    data: bytes = b""
    text: str = ""
    problem: str = ""
    unread: bool = False
    note: str = ""          # one sentence the reader needs beside this guide: a file with the old name is there too and is not read

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self.data).hexdigest()


def guide_name(recipe_id: str) -> str:
    """The file name of the guide of a recipe (D-1634, D-1763)."""
    return f"{recipe_id}{GUIDE_SUFFIX}"


def old_name_of(recipe_id: str) -> str:
    """The name a guide had before D-1763; a file of that name is only told about."""
    return f"{recipe_id}{OLD_GUIDE_SUFFIX}"


def old_name_line(recipe_id: str) -> str:
    """The one sentence for a guide that is there under the old name (PROVISIONAL words)."""
    return f"A guide with the old file name is here: {old_name_of(recipe_id)}. Rename it to {guide_name(recipe_id)}; the app does not read it under the old name."


def old_name_not_read_line(recipe_id: str) -> str:
    """The sentence where both names are there (PROVISIONAL words)."""
    return f"The file {old_name_of(recipe_id)} has the old guide name and is not read; the guide is {guide_name(recipe_id)}."


def old_file_note(recipe: Union[str, Path]) -> str:
    """The one sentence for a recipe file beside which both names are there, "" otherwise: whoever edited the old file must not believe that their text is shown (PROVISIONAL words)."""
    recipe = Path(recipe)
    there = lambda place: place.exists() or place.is_symlink()      # noqa: E731
    both = there(guide_file_of(recipe)) and there(recipe.with_name(old_name_of(recipe.stem)))
    return old_name_not_read_line(recipe.stem) if both else ""


def guide_file_of(recipe: Union[str, Path]) -> Path:
    """The place of the guide of the recipe file `recipe` (`<folder>/<id>.yaml` -> `<folder>/<id>_guide.md`). It may not exist."""
    recipe = Path(recipe)
    return recipe.with_name(guide_name(recipe.stem))


def find_guide(recipe: Union[str, Path]) -> Optional[Path]:
    """The guide file beside a recipe, or None: `<id>_guide.md`, and for the recipe of a Gallery example its `example_meta.md` (D-1662). When neither is there, a file with the old name
    `<id>_readme.md` is given, so that `read_guide` tells about it. A link with no target counts as there: it is told, not passed over."""
    recipe = Path(recipe)
    places = [guide_file_of(recipe)]
    if recipe.name == GALLERY_RECIPE:
        places.append(recipe.with_name(GALLERY_GUIDE))
    places.append(recipe.with_name(old_name_of(recipe.stem)))
    return next((place for place in places if place.exists() or place.is_symlink()), None)


def guide_from_bytes(name: str, data: bytes) -> Guide:
    """A guide from its bytes: the text, or the reason it cannot be shown. UTF-8 (a byte order mark is dropped)."""
    if len(data) > max_bytes():
        return Guide(name, b"", "", f"The guide {name} is longer than {max_bytes() / 1000:.15g} kB, so it is not shown.", unread=True)
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return Guide(name, data, "", f"The guide {name} is not a text in UTF-8, so it cannot be shown. Save it as UTF-8 text.")
    if "\x00" in text:
        return Guide(name, data, "", f"The guide {name} is not a text file, so it cannot be shown.")
    if not text.strip():
        return Guide(name, data, "", f"The guide {name} is empty.")
    return Guide(name, data, text)


def read_guide(file: Optional[Path]) -> Optional[Guide]:
    """The guide in `file` (`_read_guide_file`), with the sentence of `old_file_note` when a file with the old name lies beside a guide with the new one."""
    guide = _read_guide_file(file)
    if guide is None or not guide.name.endswith(GUIDE_SUFFIX):
        return guide
    note = old_file_note(Path(file).with_name(f"{guide.name[: -len(GUIDE_SUFFIX)]}.yaml"))
    return replace(guide, note=note) if note else guide


def _read_guide_file(file: Optional[Path]) -> Optional[Guide]:
    """The guide in `file`, or None when there is none (None given, or nothing at that place). A file with the old name is not opened: it is a guide with one sentence, `old_name_line`. Only a regular file whose real place is in the folder it is named in is read: a guide from
    somebody else may be a link to another file of this computer."""
    if file is None:
        return None
    file = Path(file)
    if not file.exists() and not file.is_symlink():
        return None
    if file.name.endswith(OLD_GUIDE_SUFFIX):
        return Guide(file.name, problem=old_name_line(file.name[: -len(OLD_GUIDE_SUFFIX)]), unread=True)
    try:
        real, folder = file.resolve(), file.parent.resolve()
        if real.parent != folder:
            return Guide(file.name, problem=f"The guide {file.name} is a link to a file outside the folder of the recipe, so it is not read.", unread=True)
        if not real.is_file():
            return Guide(file.name, problem=f"The guide {file.name} is not a file, so it cannot be shown.", unread=True)
        with open(real, "rb") as handle:
            data = handle.read(max_bytes() + 1)
    except (OSError, RuntimeError) as error:      # RuntimeError: a loop of links
        return Guide(file.name, problem=f"The guide {file.name} cannot be read ({error.__class__.__name__}).", unread=True)
    return guide_from_bytes(file.name, data)


def version_of(raw: Any) -> str:
    """The version label of a recipe (`info.version`, free text, D-1537) as text, "" when it has none."""
    info = raw.get("info") if isinstance(raw, dict) else None
    value = info.get("version") if isinstance(info, dict) else None
    return "" if value is None else str(value).strip()


def guide_version(text: str) -> str:
    """The recipe version the FIRST line of a guide names (D-1663), "" when that line names none. Marks of bold, code or quotes around the version are not part of it."""
    first = text.split("\n", 1)[0].strip()
    found = _VERSION.match(first.strip("*_`> "))
    return found.group(1).strip().strip("*_`'\"").strip() if found else ""


VERSION_SHOWN = 80      # PROVISIONAL: a version label longer than this is cut where it is told; the file keeps it whole


def _cut(text: str) -> str:
    """A version label as it is put in a sentence: one line, at most `VERSION_SHOWN` characters, the cut shown by "..." (a guide is text from somebody else and its first line may be a page long)."""
    one = " ".join(text.split())
    return one if len(one) <= VERSION_SHOWN else one[:VERSION_SHOWN] + "..."


def version_is_number(raw: Any) -> bool:
    """Whether the recipe writes `info.version` as a number (no quotes): YAML then reads `1.10` as 1.1 and `1.0` as 1.0, so the label the app sees may not be the one the writer typed."""
    info = raw.get("info") if isinstance(raw, dict) else None
    value = info.get("version") if isinstance(info, dict) else None
    return isinstance(value, (int, float)) and not isinstance(value, bool)


QUOTE_THE_VERSION = ("The recipe writes its version as a number: YAML reads `1.10` as 1.1, so the app may not see the label as it was typed. Write the version between quotes in the recipe "
                     "(`version: \"1.10\"`) so that it is read as written.")      # S1; PROVISIONAL words


def version_notice(guide: str, recipe: str, recipe_is_number: bool = False) -> str:
    """The notice of HOME about the versions (D-1657, D-1663), "" when both name the same one. `guide`: `guide_version(...)`; `recipe`: `version_of(...)`; `recipe_is_number`: `version_is_number(...)`.
    The labels are free text and are compared as text: the app says that they differ, never which one is newer (D-1537), and `1.1` and `1.10` are two labels (they are not made equal: that would hide a
    real difference). When the recipe's version is a number, a sentence tells the recipe maker to write it between quotes. The labels are cut at `VERSION_SHOWN` characters where they are told. PROVISIONAL words."""
    shown_guide, shown_recipe = _cut(guide), _cut(recipe)
    if guide and recipe:
        text = "" if guide == recipe else (f"This guide was written for version {shown_guide} of the recipe; the recipe is version {shown_recipe}. The guide may describe other steps or other limits: compare it with the steps read from the recipe, below.")
    elif guide:
        text = f"This guide was written for version {shown_guide} of the recipe, but the recipe names no version, so the app cannot say whether they belong together."
    elif recipe:
        text = f"This guide does not name the version of the recipe it was written for (the recipe is version {shown_recipe}), so the app cannot say whether they belong together."
    else:
        text = "Neither this guide nor the recipe names a version, so the app cannot say whether they belong together."
    return f"{text} {QUOTE_THE_VERSION}" if text and recipe_is_number else text


def _heading_of(line: str) -> Optional[Tuple[int, str]]:
    """(level, title) when `line` is a heading: one to six `#`, a blank, then the title (blanks and closing `#` around it do not count), else None. Read in code, in one pass over the line: a pattern with
    several blank-and-`#` parts takes cubic time on a line of many blanks, and a guide is text from somebody else."""
    level = len(line) - len(line.lstrip("#"))
    if not 1 <= level <= 6 or level == len(line) or not line[level].isspace():
        return None
    return level, line[level:].strip().rstrip("#").strip()


def _headings(lines: List[str]) -> List[Tuple[int, int, str]]:
    """(line from 0, level, title) of every heading outside a code block."""
    heads: List[Tuple[int, int, str]] = []
    fence = ""
    for number, line in enumerate(lines):
        mark = _FENCE.match(line)
        if mark:
            fence = "" if fence and mark.group(1)[:3] == fence else fence or mark.group(1)[:3]
            continue
        head = None if fence else _heading_of(line)
        if head:
            heads.append((number, head[0], head[1]))
    return heads


def _sections(text: str) -> List[Tuple[str, str]]:
    """(heading, the text under it up to the next heading of the same or a higher level) of every heading outside a code block. Linear in the size of the text: the end of each section is found once,
    from the last heading backwards, and a line is skipped as a heading line by a set."""
    lines = text.splitlines()
    heads = _headings(lines)
    head_lines = {number for number, _, _ in heads}
    ends = [len(lines)] * len(heads)
    later: List[Tuple[int, int]] = []      # (level, line) of the headings after this one that could end a section, the nearest on top
    for k in range(len(heads) - 1, -1, -1):
        number, level, _ = heads[k]
        while later and later[-1][0] > level:
            later.pop()
        ends[k] = later[-1][1] if later else len(lines)
        later.append((level, number))
    out = []
    for (number, _, title), end in zip(heads, ends):
        body = [lines[n] for n in range(number + 1, end) if n not in head_lines]
        out.append((title, "\n".join(body).strip()))
    return out


def _plain(text: str) -> str:
    return re.sub(r"[\W_]+", " ", re.sub(r"^\s*\(?\d+[.)]?\s+", "", text)).strip().casefold()


_REFERENCE = re.compile(r"^\s{0,3}\[[^\]]+\]:\s*\S")


@dataclass(frozen=True)
class Layers:
    """The two layers of a guide. `details` is "" when the guide is shown as one text (`quick` is then the whole of it). `offset`: the line of the file (from 1) of the heading "Details", so that line
    n of `details` (from 1) is line `offset + n` of the file."""
    quick: str
    details: str = ""
    offset: int = 0


def layers(text: str) -> Layers:
    """The quick guide and the details. A guide is split only at a heading "Details" (level 1 or 2) that comes after a heading "Do not do": another guide is shown whole, so that nothing is folded away
    that its author did not mean as details. Reference links defined anywhere are kept for both parts."""
    lines = text.splitlines()
    dont = False
    for number, level, title in _headings(lines):
        if _plain(title) == _plain(DONT_HEADING):
            dont = True
        elif dont and level <= 2 and _plain(title) == _plain(DETAILS_HEADING):
            details = lines[number + 1:]
            if not "".join(details).strip():
                break
            defined = [line for line in lines if _REFERENCE.match(line)]
            quick = lines[:number] + [""] + [line for line in defined if line in details]
            other = details + [""] + [line for line in defined if line not in details]
            return Layers("\n".join(quick).rstrip() + "\n", "\n".join(other).rstrip() + "\n", number + 1)
    return Layers(text)


def quick_words(text: str) -> int:
    """The words of the quick guide, without its version line (item 693). A word holds a letter or a digit: marks of Markdown are not counted."""
    lines = layers(text).quick.split("\n")
    if lines and _VERSION.match(lines[0].strip().strip("*_`> ")):
        lines = lines[1:]
    return sum(1 for word in " ".join(lines).split() if any(c.isalnum() for c in word))


def _is_quick(found: Dict[str, List[str]]) -> bool:
    return _plain(DO_HEADING) in found or _plain(DONT_HEADING) in found


def _found(text: str) -> Dict[str, List[str]]:
    found: Dict[str, List[str]] = {}
    for title, body in _sections(text):
        found.setdefault(_plain(title), []).append(body)
    return found


def form_notices(text: str) -> List[str]:
    """What the form of a guide lacks, one plain sentence each (told, never refused: D-1660, D-1661): the fixed first sentence (the notice says it, so the reader has it), and a heading with nothing under it
    or not there. The fourth heading is optional: only an empty one is told. A quick guide (items 692 to 694) owes the question and the fixed warning, and no heading of the details: they are
    optional. A heading is known by its words (a number before it, capitals and punctuation do not count). PROVISIONAL words."""
    notices = []
    if _plain(FIRST_SENTENCE) not in _plain(text):
        notices.append(f"The author left out the sentence every guide begins with: \"{FIRST_SENTENCE}\"")
    found = _found(text)
    quick = _is_quick(found)
    if quick and _plain(OTHER_USES_WARNING) not in _plain(layers(text).quick):
        notices.append(f"The author left out the warning every quick guide holds: \"{OTHER_USES_WARNING}\"")
    headings = HEADINGS[:1] if quick else HEADINGS
    empty = [title for title, expected in headings if not any(found.get(_plain(title), ())) and (expected or _plain(title) in found)]
    if empty:
        notices.append("The author wrote nothing under: " + "; ".join(empty) + ".")
    return notices


def writer_advices(text: str) -> List[str]:
    """What is advised to the one who writes the guide, in BLUEPRINT only (never refused): nothing under a heading of `QUICK_FORM` in the quick guide, and a quick guide longer than `QUICK_WORDS_MAX`
    words. The question and the warning are not advised here: `form_notices` tells them to every reader. PROVISIONAL words."""
    parts = layers(text)
    found = _found(parts.quick)
    advices = [f"The quick guide has nothing under \"{title}\"." for title, heading in QUICK_FORM[1:] if heading and not any(found.get(_plain(title), ()))]
    if _is_quick(found) and (words := quick_words(text)) > QUICK_WORDS_MAX:
        advices.append(f"The quick guide has {words} words; it should have at most {QUICK_WORDS_MAX}. Move what a reader can do without under the heading \"{DETAILS_HEADING}\".")
    return advices


def formulas_of(step: Any) -> List[str]:
    """Every formula a step holds, one text each (`name = formula`), with runs of blanks made one."""
    if not isinstance(step, dict):
        return []
    formulas = [f"{name} = {' '.join(str(formula).split())}" for key in ("named_exprs", "named_aggs") if isinstance(step.get(key), dict) for name, formula in step[key].items()]
    if isinstance(step.get("predicates"), list):
        formulas += [" ".join(str(formula).split()) for formula in step["predicates"]]
    return formulas


def _step_words(step: Any, known: Optional[Known] = None) -> str:
    """One step in full for the page: its line (`step_words`, no value shortened) and every formula it holds (a threshold is in there, so it is never shortened)."""
    words = step_words(step, known, full=True)
    formulas = formulas_of(step)
    return words if not formulas else f"{words}{'; ' if ': ' in words else ': '}{'; '.join(formulas)}"


@dataclass(frozen=True)
class PlaceOutline:
    """One place or figure of a recipe, as the recipe writes it. `title`: the name shown and its tier (`MLST (T1)`), or the plot. `reads`: the shown names of what it reads. `why`: the recipe's own `why`
    ("" when it gives none). `steps`: (the step in one line, its `comment` or "") in order. `is_plot`: a figure (it holds no step)."""
    id: str
    title: str
    reads: Tuple[str, ...]
    why: str
    steps: Tuple[Tuple[str, str], ...]
    is_plot: bool = False
    groups: Tuple[Group, ...] = ()      # the headed and loose groups of `steps` (`utils.step_texts`); empty when no step of the place has a heading


def _page_groups(steps: list) -> Tuple[Group, ...]:
    """The groups of one place as the page shows them: the audit steps that the recipe file itself holds stand under "Audit steps", as in the panel, never under a heading of the recipe."""
    out: List[Group] = []
    for group in step_groups(steps):
        for audit, run in itertools.groupby(range(group.start, group.end), lambda i: recipe_tiers.is_audit_step(steps[i])):
            indexes = list(run)
            if audit:
                out.append(Group("Audit steps", "", indexes[0], indexes[-1] + 1))
            else:
                out.append(group._replace(start=indexes[0], end=indexes[-1] + 1))
    return tuple(out)


def outline_of(raw: Any) -> List[PlaceOutline]:
    """The places and steps of a resolved recipe, read from the recipe itself (D-1637: the page shows them with or without a guide): every table, every named place and every plot, in the order of the
    recipe graph, with the `why` of the place and the `comment` of each step as written (D-1638), nothing added. Raises `RecipeGraphError` for a recipe that cannot be drawn as a graph."""
    graph = build_graph(raw)
    names = display_names.shown_names(raw)

    def title(nid: str) -> str:
        node = graph.node(nid)
        if node.kind == "DS":
            return f"the data file of {display_names.shown_name(names, display_names.TABLE, node.name)}"
        if node.kind == "P":
            return display_names.shown_name(names, display_names.PLOT, node.name)
        if node.kind in recipe_tiers.NAMED_KINDS:
            return f"{str(graph.place_entry(nid).get('ui_label') or '').strip() or node.name} (T{recipe_tiers.tier_number(node.kind)})"
        return f"{display_names.shown_name(names, display_names.TABLE, node.name)} (T1)"

    def body(nid: str) -> Any:
        node = graph.node(nid)
        if node.kind == "P":
            return recipe_tiers.plot_entry(raw, node.name)
        return graph.place_entry(nid) if node.kind in recipe_tiers.NAMED_KINDS else recipe_tiers.collection_body(raw, node.name)

    uses = RecipeUses(raw, ())
    out = []
    for nid in graph.nodes():
        node = graph.node(nid)
        if node.kind == "DS":
            continue
        entry = body(nid)
        why = " ".join(str(entry.get("why") or "").split()) if isinstance(entry, dict) else ""
        steps = tuple((_step_words(s, known), " ".join(str(s.get("comment") or "").split()) if isinstance(s, dict) else "") for s, known in zip(node.steps, uses.step_facts(nid)))
        groups = _page_groups(list(node.steps))
        headed = any(g.heading for g in step_groups(list(node.steps)))
        out.append(PlaceOutline(nid, title(nid), tuple(title(p) for p in graph.parents(nid)), why, steps, node.kind == "P", groups if headed else ()))
    return out
