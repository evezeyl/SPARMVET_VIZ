"""
YAML loading that refuses a repeated key in one mapping, at any depth, and refuses YAML shortcuts (anchors, aliases, merge keys).

# @deps
# provides: function:load_strict, function:load_no_shortcuts, function:include_loader, function:dump_plain, class:DuplicateKeyError, class:ShortcutError, class:NoShortcutLoader, class:PlainDumper
# consumed_by: libs/utils/src/utils/recipe_loader.py, libs/utils/src/utils/recipe_factory.py, libs/utils/src/utils/config_loader.py, libs/utils/src/utils/recipe_edit.py, libs/utils/src/utils/recipe_structure.py, app/modules/flat_recipe.py, app/modules/recipe_copy.py
# doc: .claude/design/recipe_format_spec.md (checks T10, T12), .claude/design/home_guardrails.md (G10)
# @end_deps

PyYAML keeps the last of two identical keys and says nothing, so `{old: x, old: y}` silently drops a rename and a
recipe with the same slug twice silently loses a field. The recipe format refuses it (check T10); this is the
building block. It is a plain `yaml.SafeLoader` otherwise: the file order of keys is kept.

A recipe never needs YAML shortcuts, and a shortcut lets a small file name itself in layers so that reading it costs far more than its size
(check T12). `NoShortcutLoader` refuses an anchor (`&name`), an alias (`*name`) and a merge key (`<<`) with one plain message that gives the
line; every reader of a recipe uses it, and every writer of recipe text uses `PlainDumper`, which writes a value used twice twice
(PyYAML would write `&id001` and `*id001` by itself).
"""
import yaml


class DuplicateKeyError(yaml.YAMLError):
    """The same key appears twice in one mapping."""


class ShortcutError(yaml.YAMLError):
    """An anchor, an alias or a merge key: `line` is the line of the first one, `what` names it."""

    def __init__(self, line: int, what: str):
        self.line = line
        self.what = what
        super().__init__(f"line {line}: a YAML shortcut ({what}) is not allowed in a recipe; write the content out instead")


_MERGE_TAG = "tag:yaml.org,2002:merge"


class NoShortcutLoader(yaml.SafeLoader):
    """`yaml.SafeLoader` that refuses anchors, aliases and merge keys (raises `ShortcutError`)."""

    def compose_node(self, parent, index):
        if self.check_event(yaml.AliasEvent):
            event = self.peek_event()
            raise ShortcutError(event.start_mark.line + 1, f"alias *{event.anchor}")
        event = self.peek_event()
        anchor = getattr(event, "anchor", None)
        if anchor is not None:
            raise ShortcutError(event.start_mark.line + 1, f"anchor &{anchor}")
        node = super().compose_node(parent, index)
        if isinstance(node, yaml.ScalarNode) and node.tag == _MERGE_TAG:
            raise ShortcutError(node.start_mark.line + 1, "merge key <<")
        return node


def include_loader(include, base=NoShortcutLoader):
    """A loader class for ONE read of a file: it understands `!include` (the constructor `include`), and no other YAML read of the process does (D-0282).

    Never register a constructor on `yaml.SafeLoader` or on a shared loader class: it stays for every later read, with whatever folder it holds."""
    class _IncludeLoader(base):
        pass

    _IncludeLoader.add_constructor("!include", include)
    return _IncludeLoader


def load_no_shortcuts(text: str):
    """Load one YAML document with `yaml.SafeLoader` rules; raise `ShortcutError` at an anchor, an alias or a merge key."""
    return yaml.load(text, Loader=NoShortcutLoader)


class PlainDumper(yaml.SafeDumper):
    """`yaml.SafeDumper` that writes a value used twice twice: it never writes an anchor or an alias."""

    def ignore_aliases(self, data):
        return True


def dump_plain(value, **kwargs) -> str:
    """The text of `value` as YAML, with no anchors or aliases (the keyword arguments of `yaml.dump`, except the dumper)."""
    return yaml.dump(value, Dumper=PlainDumper, **kwargs)


class _StrictLoader(NoShortcutLoader):
    pass


def _construct_mapping(loader: yaml.SafeLoader, node: yaml.MappingNode, deep: bool = False) -> dict:
    seen = {}
    for key_node, _value_node in node.value:
        try:
            key = loader.construct_object(key_node, deep=deep)
            hash(key)
        except TypeError:
            continue  # an unhashable key is an error that SafeLoader reports itself
        line = key_node.start_mark.line + 1
        if key in seen:
            raise DuplicateKeyError(
                f"the key '{key}' appears twice in one mapping (line {seen[key]} and line {line}); keep one"
            )
        seen[key] = line
    return yaml.SafeLoader.construct_mapping(loader, node, deep)


_StrictLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _construct_mapping)


def load_strict(text: str):
    """Load one YAML document; raise `DuplicateKeyError` naming both lines when a mapping repeats a key."""
    return yaml.load(text, Loader=_StrictLoader)
