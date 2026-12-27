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

import app.blueprint.helper_request as helper_request
from app.blueprint.helper_request import NAMED_LIMIT, Turn, build_request, paths_in, recipe_paths, row_paths, talk_paths
from app.blueprint.helper_tab import file_paths, offer_box, path_warning
from app.tests.test_blueprint_helper import SHIPPED, session  # noqa: F401 - the fixture

FOREIGN = "/srv/Kari Nordmann/runs/a.tsv"


@pytest.mark.parametrize("text, expected", [
    (f"read {FOREIGN}", [FOREIGN]),
    ("/home/Jane Doe", ["/home/Jane Doe"]),
    ("in /srv/lab/Jane Doe, PhD", ["/srv/lab/Jane Doe, PhD"]),
    ("/home/Jane O'Doe/x", ["/home/Jane O'Doe/x"]),
    ("'/home/O'Doe/a' then", ["/home/O'Doe/a"]),
    ('see "/mnt/lab share/Nordmann & Doe" and more', ["/mnt/lab share/Nordmann & Doe"]),
    (r"it is C:\Users\Jane Doe.", [r"C:\Users\Jane Doe"]),
    ('"~/a b" or `../../kari/c d`', ["~/a b", "../../kari/c d"]),
    ("(a folder of the computer that runs the app)/Documents/Kari Nordmann/a.tsv", ["(a folder of the computer that runs the app)/Documents/Kari Nordmann/a.tsv"]),
])
def test_each_path_is_named_with_all_that_may_belong_to_it(text, expected):
    assert [path for _, path in paths_in(text)] == expected


def test_a_very_long_line_is_cut_and_says_so():
    (_, path), *_ = paths_in("/srv/a " + "x" * 1000)
    assert path.endswith(" ...") and len(path) == NAMED_LIMIT + 4


@pytest.mark.parametrize("text", [
    "pl.col('a') / pl.col('b')", "reads/total", "(a)/(b)/2", "https://example.org/a/b/c", "see http://x.org/~kari", "2026/12/25", "25/12/2026",
    "the group a/b/c", "str.contains(r'/[0-9]/x')", "(a folder of the computer that runs the app) is not read",
])
def test_a_formula_a_web_address_and_a_date_are_not_paths(text):
    assert paths_in(text) == []


def test_lines_are_counted_from_one():
    assert paths_in(f"a\nb\n{FOREIGN}") == [(3, FOREIGN)]


@pytest.mark.parametrize("gap", [3, 20, 200])
def test_a_second_path_near_the_cut_is_named_apart_not_cut_short(gap):
    line = "/srv/a " + "x" * (NAMED_LIMIT - 7 - gap) + " /home/Jane Doe/data" + " y" * 100
    named = [path for _, path in paths_in(line)]
    assert named[-1].startswith("/home/Jane Doe/data") and named[0].endswith(" ...") and "Jan" not in named[0]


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


@pytest.mark.parametrize("folder", ["session", "data", "home", "recipe"])
def test_the_rest_of_a_path_in_a_folder_the_app_knows_is_named(session, folder):
    base = {"session": Path(session.folder), "data": Path(session.data_folders[0]), "home": Path.home(), "recipe": Path(session.recipe_folder)}[folder]
    words = "(the recipe folder)" if folder == "recipe" else "(a folder of the computer that runs the app)"
    message = f"read {base}/Kari Nordmann/a.tsv"
    assert talk_paths(session, message) == [(f"{words}/Kari Nordmann/a.tsv", "in your message")]
    assert "Kari Nordmann/a.tsv" in build_request(session, message).user_text


def test_the_message_and_the_conversation_are_named_and_sent_as_written(session):
    turns = (Turn("person", "from /srv/earlier/x"), Turn("helper", "you wrote /srv/earlier/x"))
    found = talk_paths(session, f"read {FOREIGN}", turns)
    assert found == [(FOREIGN, "in your message"), ("/srv/earlier/x", "in the conversation, in your words"),
                     ("/srv/earlier/x", "in the conversation, in Claude's words")]
    sent = build_request(session, f"read {FOREIGN}", conversation=turns).user_text
    assert all(path in sent for path, _ in found)


def test_a_folder_the_app_knows_alone_is_not_warned_about(session):
    message = f"the files of {session.folder} and of {session.recipe_folder}"
    assert talk_paths(session, message) == []
    assert str(session.folder) not in build_request(session, message).user_text


def test_a_path_in_the_offered_rows_is_named_with_its_line():
    assert row_paths(f"isolate\tfile\na\t{FOREIGN}") == [(FOREIGN, "in these rows, line 2")]


def test_the_recipe_text_is_among_the_paths_the_tab_names(session):
    main = Path(session.recipe_file)
    main.write_text(main.read_text(encoding="utf-8") + f"# made from {FOREIGN}\n", encoding="utf-8")
    assert [path for path, _ in file_paths(session)] == [FOREIGN]


def test_the_problems_of_the_check_are_among_the_paths_the_tab_names(session, monkeypatch):
    line = "- error [T01] (a folder of the computer that runs the app)/Kari Nordmann/a.tsv: not there"
    monkeypatch.setattr(helper_request, "_problems_text", lambda _: line)
    assert file_paths(session) == [(line[len("- error [T01] "):], "in the problems of the check")]


def test_the_question_about_rows_names_their_paths():
    ident = "x-{}".format
    shown = str(offer_box(SimpleNamespace(question="May Claude see these rows?", text=f"isolate\tfile\na\t{FOREIGN}"), ident))
    assert 'id="x-helper_row_paths"' in shown and "in these rows, line 2" in shown and "Yes, send these rows" in shown
    plain = str(offer_box(SimpleNamespace(question="?", text="isolate\na"), ident))
    assert "helper_row_paths" not in plain


def test_the_warning_names_the_path_and_promises_nothing():
    assert path_warning([], "w") is None
    shown = str(path_warning([(FOREIGN, "in your message")], "w"))
    assert FOREIGN in shown and "in your message" in shown and "sent as written" in shown
    assert not any(word in shown.lower() for word in ("no other", "nothing else", "only path", "all paths"))
