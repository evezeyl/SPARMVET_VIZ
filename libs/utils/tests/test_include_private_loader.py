"""Reading a recipe teaches `!include` to that read only (INCLUDE-PRIVATE-LOADER-1, D-0282).

Registered on `yaml.SafeLoader`, the constructor stayed for every later YAML read of the whole process and kept the folder of the
recipe read last: another recipe, another user of the same process or a text typed into a form could read a file from that folder.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_include_private_loader.py -q
"""
import builtins
import textwrap
import threading

import pytest
import yaml

from utils import config_loader
from utils.config_loader import ConfigManager
from utils.strict_yaml import NoShortcutLoader, load_no_shortcuts, load_strict

RECIPE = """
id: main
analysis_groups:
  g:
    ui_label: G
    plots:
      p:
        ui_label: P
        target_dataset: s
        mapping: {x: a}
        layers: [{name: plotnine_geom_point}]
data_schemas:
  s:
    source: {type: local_tsv}
    input_fields: !include '%s'
"""


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(text))
    return path


def recipe(folder, include="frag.yaml", column="a"):
    write(folder / "frag.yaml", f"{column}: {{type: String}}\n")
    return write(folder / "main.yaml", RECIPE % include)


def columns(config):
    return list(config.raw_config["data_schemas"]["s"]["input_fields"])


PLAIN_READS = {
    "safe_load": yaml.safe_load,
    "load_no_shortcuts": load_no_shortcuts,
    "load_strict": load_strict,
    "NoShortcutLoader": lambda text: yaml.load(text, Loader=NoShortcutLoader),
}


@pytest.mark.parametrize("read", PLAIN_READS.values(), ids=PLAIN_READS.keys())
def test_a_yaml_read_after_a_recipe_load_does_not_understand_include(tmp_path, read):
    ConfigManager(recipe(tmp_path / "one"))
    with pytest.raises(yaml.constructor.ConstructorError, match="!include"):
        read("a: !include frag.yaml")


def test_a_later_read_does_not_get_a_silent_empty_value_for_a_path_the_recipe_would_refuse(tmp_path):
    """The constructor left behind answered a refused path with {} and put the refusal in the list of a finished load: nobody saw it."""
    ConfigManager(recipe(tmp_path / "one"))
    with pytest.raises(yaml.constructor.ConstructorError):
        load_no_shortcuts("a: !include /etc/hostname")


def test_two_recipes_read_one_after_the_other_each_resolve_their_own_folder_also_switching_back(tmp_path):
    first = recipe(tmp_path / "one", column="first")
    second = recipe(tmp_path / "two", column="second")
    for path, expected in ((first, "first"), (second, "second"), (first, "first"), (second, "second")):
        assert columns(ConfigManager(path)) == [expected]
        with pytest.raises(yaml.constructor.ConstructorError):
            yaml.safe_load("a: !include frag.yaml")


def test_two_recipes_read_at_the_same_time_in_two_threads_each_resolve_their_own_folder(tmp_path, monkeypatch):
    """Both threads are held after they have set up their loader and before they parse, so the order does not depend on luck."""
    paths = {name: recipe(tmp_path / name, column=name) for name in ("first", "second")}
    entry_files = {str(p) for p in paths.values()}
    barrier = threading.Barrier(2, timeout=30)

    def held_open(file, *args, **kwargs):
        if str(file) in entry_files:
            barrier.wait()
        return builtins.open(file, *args, **kwargs)

    monkeypatch.setattr(config_loader, "open", held_open, raising=False)
    results = {}

    def load(name):
        try:
            results[name] = columns(ConfigManager(paths[name]))
        except BaseException as error:      # reported by the assert below, not lost in the thread
            results[name] = error

    threads = [threading.Thread(target=load, args=(name,)) for name in paths]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(60)
    assert results == {"first": ["first"], "second": ["second"]}


def test_a_refused_include_is_still_said_after_another_recipe_was_read(tmp_path, capsys):
    ConfigManager(recipe(tmp_path / "good"))
    with pytest.raises(SystemExit):
        ConfigManager(recipe(tmp_path / "bad", include="../good/frag.yaml"))
    assert "!include target is outside the project: '../good/frag.yaml'" in capsys.readouterr().err


def test_an_include_inside_an_include_is_still_read_from_the_folder_of_the_recipe(tmp_path):
    folder = tmp_path / "one"
    write(folder / "inner.yaml", "a: {type: String}\n")
    write(folder / "sub" / "outer.yaml", "!include inner.yaml\n")
    main = write(folder / "main.yaml", RECIPE % "sub/outer.yaml")
    config = ConfigManager(main)
    assert columns(config) == ["a"]
    assert [p.rsplit("/", 1)[-1] for p in config.loaded_files] == ["main.yaml", "inner.yaml", "outer.yaml"]
