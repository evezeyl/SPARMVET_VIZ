"""The texts of a data analysis recipe (and of its guide) that may still say a value the recipe no longer has: "these texts still say ..." of BLUEPRINT (items 536 and 537).

It also lists a heading and sentence that stand as they were while the steps under them changed since the oldest compared state that holds them (a step added,
removed or moved, another action, operator (`op`), join kind (`how`) or handling of missing values (`na`)).
A list that informs: it changes no file and blocks nothing. The earlier states of the recipe (one per change in force) are compared with the recipe as it is now. A value counts as old when a
place held it in an earlier state and holds it less often now:

- a number (also a number inside a formula; 0 and 1 are not searched) is searched in the texts of that place and of all places built from it, and in the guide (two digits or more there),
- a name or a category text that is nowhere in the recipe any more is searched in every text and in the guide.

The texts are the names, descriptions, reasons, comments and figure texts a reader sees; the `#` comments of a file are not part of the recipe and are not read. Whole words only, capitals
ignored; a number is no part of another number or word ("1990", "T3", "tier 3").

Pure: resolved recipes (dictionaries) and the guide's text in, plain records out.

# @deps
# provides: function:step_signature, class:Finding, constant:STEPS_CHANGED, function:old_words, function:recipe_mark, function:readable, function:place_of
# consumes: libs/utils/src/utils/formula_check.py (parse_formula), libs/utils/src/utils/recipe_graph.py (build_graph), libs/utils/src/utils/recipe_tiers.py, libs/utils/src/utils/component_names.py (is_family), libs/utils/src/utils/plot_settings.py (text_params, guide_titles), libs/utils/src/utils/word_spans.py
# consumed_by: app/blueprint/used_lists.py, libs/utils/tests/test_old_words.py
# doc: .claude/design/spaces/BLUEPRINT.md
# @end_deps
"""
from __future__ import annotations

import ast
import functools
import hashlib
import json
import re
from collections import Counter
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Set, Tuple

from utils import recipe_tiers
from utils.component_names import is_family, plotnine_name_of
from utils.formula_check import parse_formula
from utils.plot_settings import guide_titles, text_params
from utils.word_spans import word_spans
from utils.recipe_graph import RecipeGraph, RecipeGraphError, build_graph

NUMBER, WORD = "number", "word"

# Arguments that say how a step works or why, not what it is limited to or called.
_NOT_A_VALUE = {"action", "comment", "ui_label", "description", "column_descriptions", "why", "how", "op", "na", "dtype", "keep", "maintain_order", "descending", "nulls_last", "closed", "coalesce", "validate", "strategy",
                "method", "interpolation", "engine", "data_engine", "aggregate_function", "relationship", "join_nulls", "suffix"}
_NOT_SEARCHED = (0, 1)
_WHOLE = "*"                                       # the place of a recipe that cannot be read as places


STEPS_CHANGED = "the steps under this heading changed"


@dataclass(frozen=True)
class Finding:
    """One text that may be old. `node`: the node id of the recipe graph, "info", "group:<id>" or "guide"; `field`: which text of it; `sentence`: the sentence that says `word`; `key`: the
    identity of this finding, which changes when the sentence changes. `word` is "" for a heading whose steps changed (`field` is `STEPS_CHANGED`
    with the number of the first step); such a finding also changes its key when the steps change again."""
    node: str
    field: str
    sentence: str
    word: str
    key: str
    line: int = 0           # the line of the guide (from 1); not part of the key, so a finding stays the same when lines are added above it


def recipe_mark(raw: Any) -> str:
    """A short identity of the recipe as it reads: equal recipes give equal marks."""
    return hashlib.sha256(json.dumps(raw, sort_keys=True, default=str, ensure_ascii=False).encode("utf-8", "surrogatepass")).hexdigest()


def readable(text: str) -> str:
    """The text as a page can show it. YAML that writes a character as two escapes gives its two halves: they are put together; a half alone becomes U+FFFD."""
    return text.encode("utf-16-le", "surrogatepass").decode("utf-16-le", "replace")


def _readable_recipe(value: Any, keep_keys: bool = False) -> Any:
    """`value` with every text `readable`. The ids of the groups stay as written (`keep_keys`): the screen finds a group by its id."""
    if isinstance(value, str):
        return readable(value)
    if isinstance(value, Mapping):
        return {key if keep_keys or not isinstance(key, str) else readable(key): _readable_recipe(item, key == "analysis_groups") for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_readable_recipe(item) for item in value]
    return value


def old_words(earlier: Sequence[Any], current: Any, guide: str = "", memo: Optional[dict] = None) -> Tuple[Finding, ...]:
    """Every text that may still say a value one of the `earlier` recipes had and the `current` one has less often, in the order of the recipe, the guide last.

    A number is judged per place and per argument: it counts as old in a place when the place holds it less often, or when an argument (or a comparison in a formula) that is still there holds
    another number in its stead (so that two limits that were swapped are both found). A place that is gone is judged by the whole recipe. `memo` keeps what was read of an earlier state, for a
    caller that hands the same dictionaries again."""
    if not earlier or not isinstance(current, dict):
        return ()
    current, guide = _readable_recipe(current), readable(guide)
    graph = _graph(current)
    now, now_at = _values(current, graph)
    now_all = _total(now)
    present = {text for kind, text in now_all if kind == WORD} | set(_names(current))
    numbers: Dict[str, Set[str]] = {}                          # number -> places where it was held and is no longer
    words: Set[str] = set()
    written: Dict[Tuple[str, str, str], Tuple] = {}           # (place, heading, sentence) -> the steps under it in the oldest state that holds it
    memo = {} if memo is None else memo
    for before in earlier:
        if not isinstance(before, dict):
            continue
        if id(before) not in memo:
            as_read = _readable_recipe(before)
            read_graph = _graph(as_read)
            held, held_at = _values(as_read, read_graph)
            memo[id(before)] = (before, held, held_at, _total(held), _groups(read_graph))
        _, held, held_at, total, groups = memo[id(before)]
        for key, (under, _) in groups.items():
            written.setdefault(key, under)
        for node, counter in held.items():
            for (kind, text), count in counter.items():
                if kind == WORD:
                    if text not in present:
                        words.add(text)
                elif node not in now:
                    if total[(kind, text)] > now_all[(kind, text)]:
                        numbers.setdefault(text, set()).add(node)
                elif count > now[node][(kind, text)]:
                    numbers.setdefault(text, set()).add(node)
        for node, counter in held_at.items():
            current_at = now_at.get(node, Counter())
            arguments = {argument for argument, _ in current_at}
            for (argument, text), count in counter.items():
                if argument in arguments and count > current_at[(argument, text)]:
                    numbers.setdefault(text, set()).add(node)
    moved: List[Finding] = []
    for (node, heading, sentence), (under, number) in _groups(graph).items():
        if written.get((node, heading, sentence), under) != under:
            said = f"{heading}: {sentence}" if sentence else heading
            key = hashlib.sha256(json.dumps([node, "steps", said, under]).encode("utf-8")).hexdigest()[:20]
            moved.append(Finding(node, f"step {number}, {STEPS_CHANGED}", said, "", key))
    if not numbers and not words:
        return tuple(moved)

    reach: Dict[str, Set[str]] = {}
    for number, places in numbers.items():
        found: Set[str] = set()
        for node in places:
            if node == _WHOLE or graph is None or not graph.has_node(node):
                found = {_WHOLE}
                break
            found |= {node, *graph.lineage_forward(node)}
        reach[number] = found

    findings: List[Finding] = moved
    seen: Set[str] = set()

    def add(node: str, field: str, sentence: str, word: str, line: int = 0) -> None:
        key = hashlib.sha256("\x00".join((node, field, sentence, word)).encode("utf-8")).hexdigest()[:20]
        if key not in seen:
            seen.add(key)
            findings.append(Finding(node, field, sentence, word, key, line))

    def read(node: str, field: str, text: str, wanted: Iterable[str]) -> None:
        for sentence in _sentences(text):
            for word in wanted:
                if _says(sentence, word, present):
                    add(node, field, sentence, word)

    for node, field, text, plots in _texts(current, graph):
        wanted = list(words)
        for number, places in reach.items():
            if _WHOLE in places or node in places or node == "info" or any(f"P:{p}" in places for p in plots):
                wanted.append(number)
        read(node, field, text, sorted(wanted))

    in_guide = sorted(words) + sorted(n for n in numbers if len(n.split(".")[0].lstrip("-")) > 1 or "." in n)
    for line, heading, sentence in _guide_sentences(guide):
        for word in in_guide:
            if _says(sentence, word, present):
                add("guide", heading, sentence, word, line)
    return tuple(findings)


# ------------------------------------------------------------------ the values the recipe holds

def _graph(raw: Any) -> Optional[RecipeGraph]:
    try:
        return build_graph(raw)
    except (RecipeGraphError, KeyError, TypeError, AttributeError):
        return None


def _number(value: float) -> str:
    return str(int(value)) if float(value).is_integer() else repr(float(value))


@functools.lru_cache(maxsize=4096)
def _read_formula(text: str) -> Optional[Tuple[Tuple[Tuple[float, str], ...], Tuple[str, ...]]]:
    """((number, what it stands in), ...) and the texts of one formula, None when it does not parse. What a number stands in is the nearest comparison or call around it with every number
    blanked, and which of its numbers it is. The same formula is read in every state of a recipe, so it is read once."""
    tree = parse_formula(text)          # beyond the limits of the recipe check (a draft may hold such a formula) it is searched as plain text
    if isinstance(tree, list):
        return None
    constants: List[Tuple[ast.Constant, Any]] = []
    around: List[Tuple[ast.AST, List[ast.Constant]]] = []
    for node in ast.walk(tree):                                 # breadth first: a nearer comparison or call comes later and wins
        if isinstance(node, ast.Constant):
            constants.append((node, node.value))
        elif isinstance(node, (ast.Compare, ast.Call)):
            around.append((node, [n for n in ast.walk(node) if isinstance(n, ast.Constant) and _is_number(n.value)]))
    for node, value in constants:
        if _is_number(value):
            node.value = "?"
    inside: Dict[int, str] = {}
    for node, numbers in around:
        shape = ast.unparse(node)
        for place, number in enumerate(numbers):
            inside[id(number)] = f"{shape} #{place}"
    numbers_found = tuple((value, inside.get(id(node), "")) for node, value in constants if _is_number(value))
    words = tuple(v for _, v in constants if isinstance(v, str) and "{" not in v and "\n" not in v and len(v) >= 2)      # a label format is not a category
    return numbers_found, words


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


class _Held:
    """What one place holds: the numbers and texts (`found`), and each number with the argument it stands in (`at`)."""

    def __init__(self) -> None:
        self.found: Counter = Counter()
        self.at: Counter = Counter()

    def number(self, value: float, argument: str) -> None:
        if value == value and abs(value) != float("inf") and value not in _NOT_SEARCHED:
            self.found[(NUMBER, _number(value))] += 1
            self.at[(argument, _number(value))] += 1

    def formula(self, text: str, argument: str) -> None:
        read = _read_formula(text)
        if read is None:
            for number in re.findall(r"(?<![\w.])\d+(?:\.\d+)?(?![\w.])", text):
                self.number(float(number), argument)
            return
        numbers, held = read
        for value, shape in numbers:
            self.number(value, f"{argument} {shape}")
        for value in held:
            self.found[(WORD, value)] += 1

    def take(self, value: Any, argument: str) -> None:
        """The numbers and texts an argument holds; a formula gives the constants it holds, not its own text."""
        if isinstance(value, bool) or value is None:
            return
        if isinstance(value, (int, float)):
            self.number(value, argument)
        elif isinstance(value, str):
            if "pl." in value or "cs." in value:
                self.formula(value, argument)
            elif len(value) >= 2:
                self.found[(WORD, value)] += 1
        elif isinstance(value, Mapping):
            for key, item in value.items():
                if key in _NOT_A_VALUE:
                    continue
                if isinstance(key, str) and len(key) >= 2:
                    self.found[(WORD, key)] += 1
                self.take(item, f"{argument}.{key}")
        elif isinstance(value, (list, tuple)):
            for item in value:
                self.take(item, argument)


def _plain(value: Any) -> bool:
    return isinstance(value, str) and "pl." not in value and "cs." not in value


def _take_step(step: Any, held: _Held) -> None:
    if not isinstance(step, Mapping):
        return
    # what tells one step from another: its action, its operator and the names it is given
    named = [f"{k}={v}" for k, v in sorted(step.items(), key=lambda i: str(i[0])) if k not in _NOT_A_VALUE and (_plain(v) or (isinstance(v, list) and all(map(_plain, v))))]
    base = f"{step.get('action')} {step.get('op', '')} {' '.join(named)}"
    for key, item in step.items():
        if key not in _NOT_A_VALUE:
            held.take(item, f"{base} {key}")


def _values(raw: Any, graph: Optional[RecipeGraph]) -> Tuple[Dict[str, Counter], Dict[str, Counter]]:
    """({place: the numbers and texts of its logic}, {place: (argument, number)})."""
    places: Dict[str, _Held] = {}
    if graph is None:
        places[_WHOLE] = _Held()
        places[_WHOLE].take({k: v for k, v in raw.items() if k not in ("info", "analysis_groups")}, "")
    else:
        plots = recipe_tiers.plot_entries(raw)
        for node_id in graph.nodes():
            node = graph.node(node_id)
            held = places[node_id] = _Held()
            if node.kind == "P":
                entry = plots.get(node.name) or {}
                for key in ("mapping", "facet_by", "filters"):
                    held.take(entry.get(key), key)
                continue
            for step in node.steps:
                _take_step(step, held)
    return {n: h.found for n, h in places.items()}, {n: h.at for n, h in places.items()}


def step_signature(step: Dict[str, Any]) -> Tuple[str, ...]:
    """What of a step is compared to say that the steps under a text changed: the action, `op`, the join kind `how` and the handling of missing values `na`."""
    return tuple(str(step.get(key) or "") for key in ("action", "op", "how", "na"))


def _groups(graph: Optional[RecipeGraph]) -> Dict[Tuple[str, str, str], Tuple[Tuple, int]]:
    """{(place, heading, sentence): ((action, `op`, `how`, `na`) of each step under it, the number of its first step)}. A group runs from a step with `ui_label`
    to the next one; a heading written twice in one place with the same sentence is one entry that holds both lists."""
    groups: Dict[Tuple[str, str, str], Tuple[Tuple, int]] = {}
    for node_id in (graph.nodes() if graph else []):
        runs: List[Tuple[Tuple[str, str, str], int, List[Tuple[str, ...]]]] = []
        for number, step in enumerate(graph.node(node_id).steps, start=1):
            if not isinstance(step, Mapping):
                continue
            if isinstance(step.get("ui_label"), str) and step["ui_label"].strip():
                runs.append(((node_id, step["ui_label"], str(step.get("description") or "")), number, []))
            if runs:
                runs[-1][2].append(step_signature(step))
        for key, first, under in runs:
            before, number = groups.get(key, ((), first))
            groups[key] = (before + (tuple(under),), number)
    return groups


def _total(held: Dict[str, Counter]) -> Counter:
    total: Counter = Counter()
    for counter in held.values():
        total.update(counter)
    return total


def _names(raw: Any) -> Iterable[str]:
    """The ids, labels and field names the recipe has: a word that is one of them is not old."""
    for table, body in recipe_tiers.schema_bodies(raw).items():
        yield str(table)
        fields = body.get("input_fields") if isinstance(body, Mapping) else None
        yield from (str(f) for f in (fields if isinstance(fields, Mapping) else []))
    joins = raw.get("joins")
    yield from (str(j) for j in (joins if isinstance(joins, Mapping) else []))
    for place, (_, _, entry) in recipe_tiers.named_place_index(raw).items():
        yield str(place)
        yield str(entry.get("ui_label") or "")
    for plot_id, plot in recipe_tiers.plot_entries(raw).items():
        yield str(plot_id)
        yield str(plot.get("ui_label") or "")
    groups = raw.get("analysis_groups")
    for gid, group in (groups.items() if isinstance(groups, Mapping) else []):
        yield str(gid)
        yield str(group.get("ui_label") or "") if isinstance(group, Mapping) else ""


# ------------------------------------------------------------------ the texts a reader sees

_PLACE_TEXTS = ("ui_label", "description", "why", "comment")


def _own(body: Any, keys: Sequence[str] = _PLACE_TEXTS) -> Iterable[Tuple[str, str]]:
    if isinstance(body, Mapping):
        for key in keys:
            if isinstance(body.get(key), str) and body[key].strip():
                yield key, body[key]


def _texts(raw: Any, graph: Optional[RecipeGraph]) -> Iterable[Tuple[str, str, str, Tuple[str, ...]]]:
    """(place, which text, the text, the plots it speaks of) of every text a reader sees."""
    for field, text in _own(raw.get("info"), ("ui_label", "subtitle", "description", "comment")):
        yield "info", field, text, ()
    plots = recipe_tiers.plot_entries(raw)
    nodes = graph.nodes() if graph else []
    for node_id in nodes:
        node = graph.node(node_id)
        if node.kind == "DS":
            continue
        if node.kind == "P":
            entry = plots.get(node.name) or {}
            for field, text in _own(entry):
                yield node_id, field, text, ()
            for layer in entry.get("layers") or []:
                if isinstance(layer, Mapping) and isinstance(layer.get("params"), dict):
                    name = str(layer.get("name") or "")
                    of = "" if is_family(name, "labs") else f"{plotnine_name_of(name)} "
                    for key in text_params(name, layer["params"]):
                        value = layer["params"][key]
                        text = "\n".join(str(v) for v in value) if isinstance(value, list) else value
                        if text.strip():
                            yield node_id, f"figure {of}{key}", text, ()
            yield from ((node_id, f"figure title of the {aesthetic} legend", str(title), ()) for aesthetic, title in guide_titles(entry))
            yield from ((node_id, f"display name of {name}", text, ()) for name, text in (entry.get("labels") or {}).items() if isinstance(text, str))
            continue
        body = graph.place_entry(node_id) if node.kind in ("T2", "T3", "PS") else recipe_tiers.collection_body(raw, node.name)
        for field, text in _own(body):
            yield node_id, field, text, ()
        fields = body.get("input_fields") if node.kind == "T1" and isinstance(body, Mapping) else None
        for name, field in (fields.items() if isinstance(fields, Mapping) else []):
            yield from ((node_id, f"explanation of {name}", text, ()) for _, text in _own(field, ("description",)))
        for number, step in enumerate(node.steps, start=1):
            for field, text in _own(step, ("ui_label", "comment", "why", "description")):
                yield node_id, f"step {number}, {field}", text, ()
            explained = step.get("column_descriptions") if isinstance(step, Mapping) else None
            for name, text in (explained.items() if isinstance(explained, Mapping) else []):
                if isinstance(text, str) and text.strip():
                    yield node_id, f"step {number}, explanation of {name}", text, ()
    groups = raw.get("analysis_groups")
    for gid, group in (groups.items() if isinstance(groups, Mapping) else []):
        held = tuple(group.get("plots") or ()) if isinstance(group, Mapping) else ()
        for field, text in _own(group):
            yield f"group:{gid}", field, text, held


def _sentences(text: str) -> Iterable[str]:
    for line in str(text).split("\n"):
        for sentence in re.split(r"(?<=[.!?])\s+(?=[\"'(*]*[A-Z0-9])", line):
            if sentence.strip():
                yield sentence.strip()


def _guide_sentences(guide: str) -> Iterable[Tuple[int, str, str]]:
    heading = ""
    for number, line in enumerate(re.split(r"\r\n|\r|\n", guide), start=1):      # the line ends the page's reader knows, so that a line number means the same there
        bare = line.strip()
        if bare.startswith("#"):
            heading = bare.lstrip("#").strip()
        for sentence in _sentences(bare.lstrip("#>-*| ").replace("**", "")):
            yield number, heading, sentence


def _says(sentence: str, word: str, present: Set[str]) -> bool:
    """True when the sentence says `word` (`word_spans`), a number not as the number of a tier, step or figure, a name outside a longer name the recipe still has."""
    spans = word_spans(sentence, word)
    if re.fullmatch(r"-?\d+(\.\d+)?", word):
        return any(not re.search(r"\b(tier|step|steps|figure|section|version)\s+$", sentence[:start], re.IGNORECASE) for start, _ in spans)
    if not spans:
        return False
    longer = [m.span() for name in present if len(name) > len(word) and word.casefold() in name.casefold()
              for m in re.finditer(re.escape(name), sentence, re.IGNORECASE)]
    return any(not any(a <= start and end <= b for a, b in longer) for start, end in spans)


def place_of(finding: Finding) -> str:
    """The node id of the recipe place a finding sits at; "" for the info card, a group or the guide."""
    return "" if finding.node in ("info", "guide") or finding.node.startswith("group:") else finding.node
