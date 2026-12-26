"""BLUEPRINT's Claude helper: a path in the text to be sent is named, with its place, before sending, and is sent as written (item 598, D-2013).

# @deps
# provides: test:blueprint_helper_paths
# consumes: app/blueprint/helper_request.py (paths_in, recipe_paths, talk_paths, row_paths, build_request), app/blueprint/helper_tab.py (path_warning)
# doc: .claude/design/spaces/BLUEPRINT.md (section 7)
# @end_deps
"""
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.blueprint.helper_request import Turn, build_request, paths_in, recipe_paths, row_paths, talk_paths
from app.blueprint.helper_tab import path_warning
from app.tests.test_blueprint_helper import SHIPPED, session  # noqa: F401 - the fixture

FOREIGN = "/srv/Kari Nordmann/runs/a.tsv"


@pytest.mark.parametrize("text, expected", [
    (f"read {FOREIGN} please", [FOREIGN]),
    (r"it is C:\Users\Kari Nordmann\data\a.tsv.", [r"C:\Users\Kari Nordmann\data\a.tsv"]),
    ("see (~/kari/a.tsv), then \"/mnt/lab share/x\"", ["~/kari/a.tsv", "/mnt/lab share/x"]),
    (r"\\server\kari\a.tsv and ../../kari/a.tsv", [r"\\server\kari\a.tsv", "../../kari/a.tsv"]),
])
def test_each_path_is_named_whole(text, expected):
    assert [path for _, path in paths_in(text)] == expected


@pytest.mark.parametrize("text", [
    "pl.col('a') / pl.col('b')", "reads/total", "(a)/(b)/2", "https://example.org/a/b/c", "see http://x.org/~kari", "2026/12/25", "25/12/2026",
    "the group a/b/c", "str.contains(r'/[0-9]/x')",
])
def test_a_formula_a_web_address_and_a_date_are_not_paths(text):
    assert paths_in(text) == []


def test_lines_are_counted_from_one():
    assert paths_in(f"a\nb\n{FOREIGN}") == [(3, FOREIGN)]


def test_no_shipped_recipe_is_warned_about():
    assert len(SHIPPED) > 20
    found = []
    for recipe in SHIPPED:
        open_as_session = SimpleNamespace(recipe_file=recipe, recipe_folder=recipe.parent, folder=recipe.parent / "no-session", data_folders=[])
        found += recipe_paths(open_as_session)
    assert found == []


def test_the_recipe_path_is_named_with_file_and_line_and_is_sent(session):
    main = Path(session.recipe_file)
    text = main.read_text(encoding="utf-8")
    main.write_text(text + f"# made from {FOREIGN}\n", encoding="utf-8")
    line = len(text.splitlines()) + 1
    assert recipe_paths(session) == [(FOREIGN, f"in the recipe, file {main.name} line {line}")]
    assert FOREIGN in build_request(session, "what is this").user_text


def test_the_message_and_the_conversation_are_named_and_sent_as_written(session):
    turns = (Turn("person", "from /srv/earlier/x"), Turn("helper", "you wrote /srv/earlier/x, not /srv/other/y"))
    found = talk_paths(session, f"read {FOREIGN} and {FOREIGN}", turns)
    assert found == [(FOREIGN, "in your message"), ("/srv/earlier/x", "in the conversation, in your words"),
                     ("/srv/earlier/x", "in the conversation, in Claude's words"), ("/srv/other/y", "in the conversation, in Claude's words")]
    sent = build_request(session, f"read {FOREIGN}", conversation=turns).user_text
    assert all(path in sent for path, _ in found)


def test_a_folder_the_app_knows_is_replaced_and_not_warned_about(session):
    message = f"the file in {session.folder}/x.tsv"
    assert talk_paths(session, message) == []
    assert str(session.folder) not in build_request(session, message).user_text


def test_a_path_in_the_offered_rows_is_named_with_its_line():
    assert row_paths(f"isolate\tfile\na\t{FOREIGN}") == [(FOREIGN, "in these rows, line 2")]


def test_the_warning_names_the_path_and_promises_nothing():
    assert path_warning([], "w") is None
    shown = str(path_warning([(FOREIGN, "in your message")], "w"))
    assert FOREIGN in shown and "in your message" in shown and "sent as written" in shown
    assert not any(word in shown.lower() for word in ("no other", "nothing else", "only path", "all paths"))
