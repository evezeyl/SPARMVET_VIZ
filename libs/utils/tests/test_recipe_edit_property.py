"""The gate of the text-edit slice (D-1139, D-1155; design of BLUEPRINT round 2, section 1.3): every edit on every node of every
shipped recipe file and fragment.

What it tests (the requirement of D-1139): an edit of a recipe file changes only the edited lines; the result reads as the
intended recipe, or the edit is refused with a reason and nothing is changed.
What the design expects: 0 silent errors (an accepted edit whose text reads as another recipe, or that changed a byte outside
the region it replaced), 0 crashes, insert then delete gives the original bytes, and no edit refused for its placement (the
first key of a list item on its dash line, `- action: ...`, is placed; the prototype refused 552 such edits).
Why it does not depend on a structure being replaced: it reads the shipped files as they are, found at run time, and computes
the intended recipe itself with its own reader; it uses the module only to make the edits.

The files: every `.yaml` below `testing/recipes`, `assets/gallery_data`, `config/data_analysis_recipes`,
`assets/template_data_analysis_recipes` (when they exist) and the recipe folders the deployment files name. Systematic edits on
every node, then seeded random edits (`SEED`; a failure names the file, the edit and the path, so it reproduces).
"""
import copy
import datetime
import hashlib
import math
import os
import random
from pathlib import Path

import pytest
import yaml

from utils import recipe_edit as re_
from utils.recipe_factory import Include

ROOT = Path(__file__).resolve().parents[3]
NAMED_ROOTS = ("testing/recipes", "assets/gallery_data", "config/data_analysis_recipes", "assets/template_data_analysis_recipes")
DEPLOYMENT_FOLDERS = ("config/deployment", "testing/deployments")
SEED = 20261210
RANDOM_EDITS_PER_FILE = 60
FULL = os.environ.get("SPARMVET_FULL_RECIPE_EDIT_GATE") == "1"
SAMPLE_ONE_IN = 12                  # sample mode: about one node in this many, besides the first node of every kind of each file
SAMPLE_RANDOM_EDITS_PER_FILE = 3

# a refusal that is not a fault of the placement: the file itself has a shape the module refuses on purpose
ALLOWED_REFUSALS = ("is written", "anchors and aliases", "more than one YAML document", "does not read as YAML")


def _recipe_roots():
    roots = {ROOT / name for name in NAMED_ROOTS if (ROOT / name).is_dir()}
    for folder in DEPLOYMENT_FOLDERS:
        for deployment in sorted((ROOT / folder).rglob("*.yaml")) if (ROOT / folder).is_dir() else []:
            try:
                data = yaml.safe_load(deployment.read_text(encoding="utf-8")) or {}
            except yaml.YAMLError:
                continue
            name = (data.get("locations") or {}).get("data_analysis_recipes") if isinstance(data, dict) else None
            if not isinstance(name, str):
                continue
            candidate = (ROOT / name).resolve()
            if candidate.is_dir() and ROOT in candidate.parents:
                roots.add(candidate)
    return sorted(roots)


def shipped_files():
    files = {p.resolve() for root in _recipe_roots() for p in root.rglob("*.yaml")}
    return sorted(files)


FILES = shipped_files()


class _Reader(yaml.SafeLoader):
    """The test's own reader for positions (not the module's): safe reading, `!include` kept as an `Include`."""


_Reader.add_constructor("!include", lambda loader, node: Include(loader.construct_scalar(node)))

# The read-back check of the test uses libyaml when it is there: a second YAML parser, independent of the module's (which reads
# with PyYAML's own parser, as the app does), so a text the two parsers read differently is found too.
_Check = type("_Check", (getattr(yaml, "CSafeLoader", yaml.SafeLoader),), {})
_Check.add_constructor("!include", lambda loader, node: Include(loader.construct_scalar(node)))


def read(text):
    return yaml.load(text, Loader=_Check)


def typed_equal(a, b):
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return list(map(repr, a)) == list(map(repr, b)) and all(typed_equal(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(typed_equal(x, y) for x, y in zip(a, b))
    if isinstance(a, float) and math.isnan(a):
        return math.isnan(b)
    return a == b


def node_paths(node, keys, path=()):
    """(path, node) for every node; `keys` maps a key node to its read value."""
    yield path, node
    if isinstance(node, yaml.MappingNode):
        for k, v in node.value:
            yield from node_paths(v, keys, path + (keys[k],))
    elif isinstance(node, yaml.SequenceNode):
        for i, v in enumerate(node.value):
            yield from node_paths(v, keys, path + (i,))


def compose_with_keys(text):
    loader = _Reader(text)
    try:
        root = loader.get_single_node()
        if root is None:
            return None, {}
        loader.construct_object(root, deep=True)
        keys = dict(loader.constructed_objects)
    finally:
        loader.dispose()
    return root, keys


def get(value, path):
    for p in path:
        value = value[p]
    return value


def outside_unchanged(old, new, region):
    a, b = region
    tail = len(old) - b
    return new[:a] == old[:a] and (tail == 0 or new[-tail:] == old[b:]) and len(new) >= a + tail


VALUE_POOL = [
    "edited value: x", "on", "yes", "No", "1.5", "2024", "", "  spaced  ", "# not a comment", "a, b", "[x]", "{y}",
    "multi\nline", "tab\there", "µ unicode", "- dash", "'quoted'", 'dq"', True, False, 0, -3, 2.5, float("inf"), None,
    datetime.date(2026, 12, 10), Include("frag/x.yaml"), {}, [], {"a": 1, "b": [1, 2]}, ["p", {"q": None}],
    {"action": "polars_cast", "columns": ["Year"], "dtype": "String"}, {"on": "x", "multi": "a\nb"}, [[1, 2], [3]],
]


class Tally:
    def __init__(self):
        self.edits = 0
        self.accepted = {}
        self.refused = {}
        self.silent = []
        self.roundtrip_bytes = 0
        self.roundtrip_recipe = 0

    def accept(self, kind, mode):
        self.accepted[f"{kind} ({mode})"] = self.accepted.get(f"{kind} ({mode})", 0) + 1

    def refuse(self, kind, reason):
        key = f"{kind}: {reason[:90]}"
        self.refused[key] = self.refused.get(key, 0) + 1


def check_edit(tally, text, original_value, kind, path, run, mutate, where):
    """Run one edit; an accepted edit must read as the intended recipe (computed here) and change no byte outside its region."""
    tally.edits += 1
    intended = copy.deepcopy(original_value)
    try:
        intended = mutate(intended)
    except (KeyError, IndexError, TypeError):
        intended = None
    try:
        result = run()
    except re_.EditRefused as refusal:
        tally.refuse(kind, refusal.reason)
        return None
    except Exception as error:                              # a crash is a failure of the gate
        tally.silent.append(f"{where}: {kind} at {path}: crash {type(error).__name__}: {error}")
        return None
    tally.accept(kind, result.mode)
    if not outside_unchanged(text, result.text, result.region):
        tally.silent.append(f"{where}: {kind} at {path}: a byte outside the region {result.region} changed")
    try:
        got = read(result.text)
    except yaml.YAMLError as error:
        tally.silent.append(f"{where}: {kind} at {path}: the accepted text does not read ({error})")
        return None
    if intended is None or not typed_equal(got, intended):
        tally.silent.append(f"{where}: {kind} at {path}: the accepted text reads as another recipe")
    return result


def _set(path, value):
    def mutate(v):
        if not path:
            return copy.deepcopy(value)
        get(v, path[:-1])[path[-1]] = copy.deepcopy(value)
        return v
    return mutate


def _add(path, key, value):
    def mutate(v):
        get(v, path)[key] = copy.deepcopy(value)
        return v
    return mutate


def _remove_key(path):
    def mutate(v):
        del get(v, path[:-1])[path[-1]]
        return v
    return mutate


def _insert(path, index, value):
    def mutate(v):
        get(v, path).insert(index, copy.deepcopy(value))
        return v
    return mutate


def _remove_item(path, index):
    def mutate(v):
        del get(v, path)[index]
        return v
    return mutate


def _move(path, source, target):
    def mutate(v):
        items = get(v, path)
        items.insert(target, items.pop(source))
        return v
    return mutate


def sample_nodes(nodes, where, seed=SEED):
    """The nodes of the sample of one file: the first node of every kind (root, scalar, mapping, sequence, sequence of more than
    one item) and about one in SAMPLE_ONE_IN of the others, chosen by a seeded generator so that every run is the same."""
    rng = random.Random(int(hashlib.sha256(f"sample:{seed}:{where}".encode()).hexdigest()[:12], 16))
    seen = set()
    chosen = []
    for npath, node in nodes:
        kind = (type(node).__name__, bool(npath), isinstance(node, yaml.SequenceNode) and len(node.value) > 1)
        if kind not in seen:
            seen.add(kind)
            chosen.append((npath, node))
        elif rng.randrange(SAMPLE_ONE_IN) == 0:
            chosen.append((npath, node))
    return chosen


def run_file(path, *, random_edits=RANDOM_EDITS_PER_FILE, seed=SEED, tally=None, part=0, parts=1, sample=False):
    """Every systematic edit and `random_edits` seeded random edits on one file; returns the tally. A large file is run in
    `parts` parts (every `parts`-th node), so that the parts run on several test workers; the random edits run in part 0."""
    tally = tally or Tally()
    where = str(path.relative_to(ROOT)) if ROOT in path.parents else str(path)
    text = path.read_bytes().decode("utf-8")
    try:
        root, keys = compose_with_keys(text)
        value = read(text)
    except yaml.YAMLError:
        tally.refuse("file", "does not read as YAML")
        return tally
    if root is None:
        return tally
    nodes = list(node_paths(root, keys))
    collection = {"a": 1, "b": [1, 2]}
    for npath, node in (sample_nodes(nodes, where, seed) if sample else nodes[part::parts]):
        if npath and isinstance(node, yaml.ScalarNode):
            check_edit(tally, text, value, "set scalar", npath, lambda p=npath: re_.set_value(text, p, "edited value: x"), _set(npath, "edited value: x"), where)
        if npath:
            check_edit(tally, text, value, "set collection", npath, lambda p=npath: re_.set_value(text, p, collection), _set(npath, collection), where)
        if npath and not isinstance(node, yaml.ScalarNode):
            empty = {} if isinstance(node, yaml.MappingNode) else []
            check_edit(tally, text, value, "set empty", npath, lambda p=npath, e=empty: re_.set_value(text, p, e), _set(npath, empty), where)
        if isinstance(node, yaml.MappingNode):
            check_edit(tally, text, value, "add key", npath, lambda p=npath: re_.add_key(text, p, "zz_new_key", {"k": "v"}), _add(npath, "zz_new_key", {"k": "v"}), where)
            for k, _ in node.value:
                kp = npath + (keys[k],)
                check_edit(tally, text, value, "remove key", kp, lambda p=kp: re_.remove_key(text, p), _remove_key(kp), where)
        if isinstance(node, yaml.SequenceNode):
            n = len(node.value)
            item = {"action": "x", "comment": "y"}
            for idx in sorted({0, n // 2, n}):
                check_edit(tally, text, value, "insert item", npath, lambda p=npath, i=idx, v=item: re_.insert_item(text, p, i, v), _insert(npath, idx, item), where)
            for idx in range(n):
                check_edit(tally, text, value, "remove item", npath + (idx,), lambda p=npath, i=idx: re_.remove_item(text, p, i), _remove_item(npath, idx), where)
                # insert then remove at the same place gives the original bytes
                tally.edits += 1
                try:
                    mid = re_.insert_item(text, npath, idx, {"action": "x"})
                    back = re_.remove_item(mid.text, npath, idx)
                except re_.EditRefused as refusal:
                    tally.refuse("insert then remove", refusal.reason)
                    continue
                if mid.mode == "insert" and back.mode == "delete":
                    if back.text != text:
                        tally.silent.append(f"{where}: insert then remove at {npath}[{idx}] did not give the original bytes")
                    else:
                        tally.roundtrip_bytes += 1
                else:
                    if not typed_equal(read(back.text), value):
                        tally.silent.append(f"{where}: insert then remove at {npath}[{idx}] reads as another recipe")
                    tally.roundtrip_recipe += 1
            if n > 1:
                for source, target in sorted({(0, n - 1), (n - 1, 0), (n // 2, 0), (0, n // 2)}):
                    if source != target:
                        check_edit(tally, text, value, "move item", npath, lambda p=npath, s=source, t=target: re_.move_item(text, p, s, t), _move(npath, source, target), where)
    rng = random.Random(int(hashlib.sha256(f"{seed}:{where}".encode()).hexdigest()[:12], 16))
    for _ in range(random_edits if part == 0 else 0):
        npath, node = rng.choice(nodes)
        new = rng.choice(VALUE_POOL)
        choices = []
        if npath:
            choices.append(("random set", lambda p=npath, v=new: re_.set_value(text, p, v), _set(npath, new), npath))
        if isinstance(node, yaml.MappingNode):
            key = rng.choice(["on", "zz_k", "1", "y e s", "data_engine_x"])
            if not any(typed_equal(key, keys[k]) for k, _ in node.value):
                choices.append(("random add key", lambda p=npath, k=key, v=new: re_.add_key(text, p, k, v), _add(npath, key, new), npath))
        if isinstance(node, yaml.SequenceNode):
            n = len(node.value)
            i = rng.randint(0, n)
            choices.append(("random insert", lambda p=npath, i=i, v=new: re_.insert_item(text, p, i, v), _insert(npath, i, new), npath))
            if n > 1:
                s, t = rng.randrange(n), rng.randrange(n)
                if s != t:
                    choices.append(("random move", lambda p=npath, s=s, t=t: re_.move_item(text, p, s, t), _move(npath, s, t), npath))
        if not choices:
            continue
        kind, run, mutate, p = rng.choice(choices)
        check_edit(tally, text, value, kind, p, run, mutate, where)
    return tally


def placement_refusals(tally):
    return {k: v for k, v in tally.refused.items() if not any(a in k for a in ALLOWED_REFUSALS)}


def test_the_corpus_is_found_at_run_time():
    assert len(FILES) >= 100, f"only {len(FILES)} recipe files found under {[str(r) for r in _recipe_roots()]}"
    assert any(p.name == "1_test_data_ST22_dummy.yaml" for p in FILES)
    assert any("gallery_data" in p.parts for p in FILES)


NODES_PER_PART = 60


def _cases():
    """(file, part, parts): a file with many nodes is cut into parts of about NODES_PER_PART nodes."""
    fast = type("_Fast", (getattr(yaml, "CSafeLoader", yaml.SafeLoader),), {})
    cases = []
    if not FULL:
        return [(path, 0, 1) for path in FILES]
    for path in FILES:
        try:
            root = yaml.compose(path.read_bytes().decode("utf-8"), Loader=fast)
        except yaml.YAMLError:
            root = None
        count = sum(1 for _ in node_paths(root, _AnyKey())) if root is not None else 1
        parts = max(1, -(-count // NODES_PER_PART))
        cases.extend((path, part, parts) for part in range(parts))
    return cases


class _AnyKey(dict):
    def __missing__(self, key):
        return None


def _case_id(case):
    path, part, parts = case
    name = str(path.relative_to(ROOT)) if ROOT in path.parents else str(path)
    return name if parts == 1 else f"{name}[{part + 1}/{parts}]"


@pytest.mark.parametrize("case", _cases(), ids=_case_id)
def test_every_edit_of_every_node_is_exact_or_refused(case):
    path, part, parts = case
    if FULL:
        tally = run_file(path, part=part, parts=parts)
    else:
        tally = run_file(path, random_edits=SAMPLE_RANDOM_EDITS_PER_FILE, sample=True)
    assert not tally.silent, "\n".join(tally.silent[:20])
    assert not placement_refusals(tally), f"edits refused for their placement: {placement_refusals(tally)}"


def test_the_gate_can_fail_when_the_content_end_rule_is_broken(monkeypatch):
    """Break the content-end rule (take PyYAML's end mark of a block collection, which lies at the next token): the gate
    must report it on the demo recipe, so a passing gate means something."""
    path = ROOT / "testing" / "recipes" / "1_test_data_ST22_dummy.yaml"

    original = re_._Doc.content_end
    broken_fn = lambda self, node: (original(self, node) if isinstance(node, yaml.ScalarNode) or node.flow_style else node.end_mark.index)
    monkeypatch.setattr(re_._Doc, "content_end", broken_fn)
    re_._DOCS.clear()
    try:
        tally = run_file(path, random_edits=0, part=0, parts=8)
    finally:
        re_._DOCS.clear()
    assert tally.silent or placement_refusals(tally), "the gate did not notice a broken content-end rule"
