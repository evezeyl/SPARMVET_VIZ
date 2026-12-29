"""Reading a recipe file strictly, and `check_recipe_file` (checks T01, T02, T07, T10, T11, T13).

`ConfigManager` reads a recipe for the app and tolerates what the format refuses (it removes a fragment's wrapper key,
repairs an unquoted `on`, keeps the last of a repeated key). This reader refuses them and reports each as a problem
with its fix, and still returns what it could read so the checker can go on. It keeps nothing silently: the wrapper
stays in the tree so the checker sees the wrong form.

T13 is the one rule for every include that stands for the content of the key it sits under: a table's field list, a tier
(`tier1: !include f.yaml`, the file holds the tier's own `data_engine` and `steps`, D-0250) and a whole plot entry
(`<plot_id>: !include plots/<plot_id>.yaml`, the file holds the entry's own content, D-0237 and D-0252). A file whose root is
the key it is included under is a wrapper, and is reported with where the line to remove is.

`RecipeReadCache` (BP-S12, design of BLUEPRINT round 2, 6.1): a caller that reads the same recipe again after every change (a
BLUEPRINT draft session) hands one cache to `load_recipe`; an included file whose bytes, and the bytes of every file it
includes, are unchanged is then not parsed again (its content and the problems of reading it are taken from the cache).
Without a cache (every other caller) nothing changes. The recipe and the problems are the same with and without it (a test
compares them on every shipped recipe).

# @deps
# provides: function:load_recipe, function:check_recipe_file, class:RecipeReadCache
# consumes: libs/utils/src/utils/strict_yaml.py, libs/utils/src/utils/config_loader.py (project_root_of, include_refusal), libs/utils/src/utils/recipe_check.py
# consumed_by: libs/utils/tests/test_recipe_loader.py, libs/utils/tests/test_recipe_loader_cache.py, libs/blueprint_arch/src/blueprint_arch/draft_session.py, app/src/bootloader.py (_recipe_files)
# doc: .claude/design/recipe_format_spec.md (sections 5.2, 6.1; checks T01, T02, T07, T10, T11, T13)
# @end_deps
"""
import hashlib
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

import yaml

from utils.config_loader import include_refusal, project_root_of
from utils.recipe_check import Problem, Result, check_recipe
from utils.strict_yaml import DuplicateKeyError, ShortcutError, _StrictLoader, include_loader


class _IncludedDict(dict):
    """A mapping that came from an `!include`, kept so a wrapper key can be seen (T13)."""


def _problem(code: str, path: str, message: str, fix: str = "") -> Problem:
    return Problem(code, "E", path, message, fix)


def _walk(node: Any, path: str, problems: List[Problem]) -> Any:
    """Plain copy of the tree; reports T13 (wrapper) and T07 (a boolean key)."""
    if isinstance(node, dict):
        plain = {}
        for key, value in node.items():
            where = f"{path}.{key}" if path else str(key)
            if isinstance(key, bool):
                word = "on" if key else "off"
                problems.append(_problem("T07", where, f"the key {word} was read as the boolean {key}", f"quote it: '{word}'"))
                key = word
                where = f"{path}.{key}" if path else key
            if isinstance(value, _IncludedDict) and len(value) == 1 and key in value:
                problems.append(_problem("T13", where, f"the included file starts with {key}, the key it is included under",
                                         f"remove the line '{key}:' and its indentation: the file holds the {key} themselves"))
            plain[key] = _walk(value, where, problems)
        return plain
    if isinstance(node, list):
        return [_walk(item, f"{path}[{index}]", problems) for index, item in enumerate(node, start=1)]
    return node


@dataclass
class _Read:
    """One included file as it was read: the bytes it depended on (SHA-256 of itself and of every file it includes, None for a
    file that was not there), what the include gave, and the problems its reading added, in order."""
    deps: Dict[str, Optional[str]]
    content: Any
    problems: List[Problem]


class RecipeReadCache:
    """What `load_recipe` read of the included files of a recipe, to be handed to the next `load_recipe` of the same recipe.

    An entry is used only when the bytes of the file and of every file it includes (at any depth) are the same as when it was
    read; otherwise the file is read again. `parsed` and `reused` count the included files parsed and taken from the cache
    (for the measure of the cost of a change). Not shared between threads."""

    def __init__(self) -> None:
        self._entries: Dict[Tuple[str, str, str], _Read] = {}
        self.parsed = 0
        self.reused = 0

    def clear(self) -> None:
        self._entries.clear()


def _sha_of(path: str) -> Optional[str]:
    try:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except OSError:
        return None


def load_recipe(path: Union[str, Path], *, include_root: Optional[Union[str, Path]] = None,
                cache: Optional[RecipeReadCache] = None,
                opened: Optional[List[str]] = None) -> Tuple[Optional[dict], List[Problem]]:
    """Read a recipe file and its fragments; returns (the recipe or None, the problems of reading it).

    `cache`: see `RecipeReadCache`; the result is the same with or without it.
    `opened`: a list that receives the path of every include target the loader reads or looks for (also a missing or broken one, never a refused one);
    it is filled as the files are read, so it holds them also when the load raises."""
    path = Path(path)
    problems: List[Problem] = []
    root = os.path.realpath(str(include_root)) if include_root else project_root_of(path)
    base = path.parent
    shas: Dict[str, Optional[str]] = {}          # the SHA-256 of each file, read once in this load
    reading: List[Dict[str, Optional[str]]] = []  # the files each include being read depends on (a stack: an include inside an include)

    def sha(resolved: str) -> Optional[str]:
        if resolved not in shas:
            shas[resolved] = _sha_of(resolved)
        return shas[resolved]

    def include(loader: yaml.SafeLoader, node: yaml.Node) -> Any:
        name = loader.construct_scalar(node)
        target = os.path.join(base, name)
        resolved, refusal = include_refusal(base, name, root)
        if refusal:
            fix = ("use a regular file" if refusal == "not a regular file"
                   else "put the fragment inside the project folder and write its path relative to the recipe")
            problems.append(_problem("T11", f"!include {name}", f"the include target is {refusal}", fix))
            return {}
        if opened is not None:
            opened.append(target)
        if cache is None:
            return read(name, target, resolved)
        key = (resolved, str(base), root)
        entry = cache._entries.get(key)
        if entry is not None and all(sha(p) == s for p, s in entry.deps.items()):
            cache.reused += 1
            if opened is not None:
                opened.extend(p for p in entry.deps if p != resolved)
            for collected in reading:
                collected.update(entry.deps)
            problems.extend(entry.problems)
            return entry.content
        cache.parsed += 1
        start = len(problems)
        own = sha(resolved)      # taken BEFORE the file is read: a change in between makes the next load read it again, never the reverse
        reading.append({})
        try:
            content = read(name, target, resolved)
        finally:
            deps = reading.pop()
        deps[resolved] = own
        for collected in reading:
            collected.update(deps)
        cache._entries[key] = _Read(deps, content, list(problems[start:]))
        return content

    def read(name: str, target: str, resolved: str) -> Any:
        try:
            text = Path(resolved).read_text(encoding="utf-8")
        except OSError:
            problems.append(_problem("T02", f"!include {name}", f"the include target {name!r} was not found",
                                     f"create {os.path.relpath(target, base)} or correct the path"))
            return {}
        except UnicodeDecodeError:
            problems.append(_problem("T01", f"!include {name}", f"{name} is not UTF-8 text and cannot be read", f"save {name} as UTF-8"))
            return {}
        try:
            content = yaml.load(text, Loader=Loader)
        except ShortcutError as error:
            problems.append(_shortcut_problem(f"!include {name}", name, error))
            return {}
        except DuplicateKeyError as error:
            problems.append(_problem("T10", f"!include {name}", f"in {name}: {error}", "remove or rename one of the two"))
            return {}
        except yaml.YAMLError as error:
            problems.append(_problem("T01", f"!include {name}", f"{name} is not valid YAML ({_one_line(error)})", "correct the YAML"))
            return {}
        return _IncludedDict(content) if isinstance(content, dict) else content

    Loader = include_loader(include, _StrictLoader)
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as error:
        return None, [_problem("T01", path.name, f"the recipe file cannot be read ({error.strerror})", "check the path")]
    except UnicodeDecodeError:
        return None, [_problem("T01", str(path.name), f"{path.name} is not UTF-8 text and cannot be read", f"save {path.name} as UTF-8")]
    try:
        raw = yaml.load(text, Loader=Loader)
    except ShortcutError as error:
        return None, problems + [_shortcut_problem(str(path.name), path.name, error)]
    except DuplicateKeyError as error:
        return None, problems + [_problem("T10", str(path.name), str(error), "remove or rename one of the two")]
    except yaml.YAMLError as error:
        return None, problems + [_problem("T01", str(path.name), f"the recipe is not valid YAML ({_one_line(error)})", "correct the YAML at that line")]
    return _walk(raw, "", problems), problems


def _shortcut_problem(where: str, file_name: str, error: ShortcutError) -> Problem:
    """T12: one plain message that names the file and the line of the first YAML shortcut and says what to do."""
    return _problem("T12", where, f"{file_name}, line {error.line}: a YAML shortcut ({error.what}) is not allowed in a recipe or in a file it includes",
                    "write the content out where the shortcut stands")


def _one_line(error: Exception) -> str:
    return " ".join(str(error).split())


def check_recipe_file(path: Union[str, Path], profile: str = "run", **kwargs: Any) -> Result:
    """Read a recipe file strictly, then judge it: the problems of reading come first, then those of `check_recipe`."""
    path = Path(path)
    include_root = kwargs.pop("include_root", None)
    raw, read_problems = load_recipe(path, include_root=include_root)
    if raw is None:
        return Result(problems=read_problems, coverage={"structure"})
    kwargs.setdefault("file_stem", path.stem)
    if profile == "gallery":
        kwargs.setdefault("bundle_dir", path.parent)
    result = check_recipe(raw, profile, **kwargs)
    result.problems[:0] = read_problems
    return result
