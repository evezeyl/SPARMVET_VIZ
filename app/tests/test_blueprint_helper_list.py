"""BLUEPRINT's Claude helper: the list of what is allowed, and no folder of this computer in what is sent (helper slice 1a; D-1913).

What each test holds, and what the design expects (agent principle 12):
1. The first text the tab sends (no place) names exactly the actions the check accepts in some tier, each with its parameters and the required ones marked
   as the registry says, and exactly the plot components; each listed component passes the check as the name of a layer.
2. That first text is the same for two messages and two recipes, and stays under a ceiling.
3. The full entries of what a message names go beside the message, at most `MAX_NAMED_DETAILS`.
4. No folder of this computer is anywhere in a request (compared without capitals), a path inside the recipe folder is written relative to it, and the
   screen keeps the full text.
Nothing here calls Claude: only the request is made and read.

Mutation index (each seen failing, 2026-12-25): M1 `assemble` without the list when there is no place -> the tests of 1 fail; M2 no `*` for a required
parameter -> `test_each_action_is_listed_with_its_parameters` fails; M3 `_problems_text` and `build_request` without the mask ->
`test_no_folder_of_this_computer_is_in_the_request` fails; M4 the mask made to mind capitals -> `test_a_folder_is_found_in_every_way_it_is_written` fails;
M5 a full path that no known folder explains is sent -> `test_a_problem_that_names_another_folder_is_not_sent` fails; M6 no limit of the named entries ->
`test_the_full_entries_of_what_the_message_names_go_beside_it` fails.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_blueprint_helper_list.py -q
"""
import copy
import re
from types import SimpleNamespace

import pytest

import app.blueprint.helper_request as helper_request
from app.blueprint.check_service import CheckService, Finding
from app.blueprint.helper_request import APP_INSTRUCTIONS_FILE, NOT_SENT_WORDS, OTHER_FOLDER, build_request, holds_a_path, mask_folders
from app.shared.catalogues import checker_catalogs
from app.tests.test_blueprint_preview_service import CLEAN, M_DATA, quiet, write_source
from blueprint_arch.draft_session import DraftStore
from blueprint_arch.recipe_agent import MAX_NAMED_DETAILS
from utils.recipe_check import actions_at, check_recipe, spec

CATALOGS = checker_catalogs()

# A ceiling of the instructions, in characters. Why: they go with every question, so they are paid for and take room from the recipe and the conversation each
# time. They were 22,057 on 2026-12-25. (The `claude` command reads them from a file, so no command-line limit applies to them.) A test that fails here says that
# the list has to be made shorter, or the ceiling raised with its reason; the app cuts nothing.
INSTRUCTIONS_CEILING = 28_000


def _session(root):
    source = write_source(root / "source", CLEAN, m_data=M_DATA)
    return quiet(DraftStore(root / "app" / "blueprint").import_recipe, source).session


@pytest.fixture
def session(tmp_path):
    return _session(tmp_path)


def _section(text: str, title: str) -> str:
    return text.split(f"\n{title}", 1)[1].split("\n## ", 1)[0]


# -- 1. the list --------------------------------------------------------------------------------------------------------------------------------------------

def test_each_action_is_listed_with_its_parameters(session):
    system = build_request(session, "hello").system
    lines = dict(re.findall(r"^- ([a-z0-9_]+): .*\(([^()]*)\)$", _section(system, "## Actions"), flags=re.M))
    accepted = set()
    for engine in spec()["engines"]["data_engine"]:
        for tier in ("tier1", "tier2", "tier3"):
            accepted |= set(actions_at(tier, engine, CATALOGS))
    assert accepted and set(lines) == accepted
    for name, shown in lines.items():
        params = CATALOGS["actions"][name].get("params") or {}
        expected = ", ".join(key + ("*" if value.get("required") else "") for key, value in params.items()) or "no parameters"
        assert shown == expected, name
    assert "columns*, dtype*" in lines["polars_cast"]                     # the marks are really there


def test_no_registration_is_lost_from_the_list(session):
    """The list and the catalogue it is made from would lose a registration together. The committed generated file is made from the registries by a script
    and is not changed by a lost registration: every action and plot part named there is in what is sent, and nothing else is."""
    system = build_request(session, "hello").system
    committed = (APP_INSTRUCTIONS_FILE.parent / "recipe_agent.generated.md").read_text(encoding="utf-8")
    for title, pattern in (("## Actions", r"^- ([a-z0-9_]+):"), ("## Plot components", r"\b((?:plotnine|modif|step)_[a-z0-9_]+)")):
        written = set(re.findall(pattern, _section(committed, title), flags=re.M))
        assert written and set(re.findall(pattern, _section(system, title), flags=re.M)) == written, title


def _layer_codes(name: str, raw: dict) -> set:
    changed = copy.deepcopy(raw)
    changed["analysis_groups"]["g"]["plots"]["p"]["layers"] = [{"name": name}]
    return {p.code for p in check_recipe(changed, "build", file_stem="messy", catalogs=CATALOGS).problems if p.path.endswith(".name")}


def test_each_listed_plot_part_passes_the_check_as_a_layer_name(session):
    section = _section(build_request(session, "hello").system, "## Plot components")
    listed = [name for line in section.splitlines() if line.startswith("- ") for name in line.split(": ", 1)[1].split(", ")]
    assert len(listed) == len(set(listed)) and set(listed) == set(CATALOGS["components"])
    raw = session.recipe()[0]
    assert "PS04" in _layer_codes("plotnine_no_such_thing", raw)           # the check can say no
    assert [name for name in listed if "PS04" in _layer_codes(name, raw)] == []


# -- 2. the same first text, and its size --------------------------------------------------------------------------------------------------------------------

def test_the_first_text_is_the_same_for_every_message_and_recipe(tmp_path, session):
    first = build_request(session, "hello")
    second = build_request(session, "use polars_cast and plotnine_geom_point")
    other = _session(tmp_path / "other")
    other.recipe_file.write_text(other.recipe_file.read_text().replace("ui_label:", "ui_label: Other", 1))
    assert first.system == second.system == build_request(other, "x").system
    assert first.user_text != second.user_text
    assert len(first.system) <= INSTRUCTIONS_CEILING, len(first.system)


# -- 3. the full entries of what the message names ---------------------------------------------------------------------------------------------------------------

def test_the_full_entries_of_what_the_message_names_go_beside_it(session):
    assert "## Full entries" not in build_request(session, "keep the good rows").user_text
    request = build_request(session, "add polars_cast then plotnine_geom_point")
    details = _section(request.user_text, "## Full entries of what the message names")
    assert re.findall(r"^### (\S+)$", details, flags=re.M) == ["polars_cast", "plotnine_geom_point"]
    assert "Parameters:" in details and "### polars_cast" not in request.system
    named = sorted(CATALOGS["actions"])[: MAX_NAMED_DETAILS + 3]
    many = build_request(session, " ".join(named)).user_text
    assert re.findall(r"^### (polars_\S+|modif_\S+|step_\S+)$", many, flags=re.M) == named[:MAX_NAMED_DETAILS]
    assert f"Not given: {', '.join(named[MAX_NAMED_DETAILS:])}." in many


# -- 4. no folder of this computer ---------------------------------------------------------------------------------------------------------------------------------

def test_no_folder_of_this_computer_is_in_the_request(tmp_path, monkeypatch):
    home = tmp_path / "ZZFarm_Person"
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    session = _session(home / "ZZLab_Work")
    absolute = home / "ZZSecret" / "abs.yaml"
    session.recipe_file.write_text(session.recipe_file.read_text()
                                   + f"\nplot_defaults: !include messy/Missing_Part.yaml\ncomment: !include {absolute}\n")
    findings = CheckService(name_check=None, data_folders=session.data_folders).build_check(session.recipe_file).findings
    assert any(str(absolute) in f.path for f in findings)                 # the fault is there, with the path as the person wrote it
    assert str(session.recipe_folder) not in " ".join(f.fix for f in findings)    # the app adds no full path of this computer (D-0342)
    request = build_request(session, f"why does {session.recipe_folder}/messy/x.yaml fail? see {str(home).lower()}/notes.txt")
    sent = request.shown().lower()
    for planted in ("zzfarm", "zzlab", str(tmp_path).lower()):
        assert planted not in sent, planted
    assert "create messy/missing_part.yaml or correct the path" in sent   # inside the recipe folder: relative
    assert f"why does messy/x.yaml fail? see {OTHER_FOLDER}/notes.txt".lower() in sent
    assert "[t11]" in sent and "[t02]" in sent


def test_a_problem_that_names_another_folder_is_not_sent(session, monkeypatch):
    findings = (Finding("error", "X01", "data_schemas.T", "the file /mnt/ZZServer/farm/a.tsv is odd", r"open D:\ZZFarm\a.tsv"),)
    monkeypatch.setattr(CheckService, "build_check", lambda self, path: SimpleNamespace(findings=findings))
    sent = build_request(session, "x").user_text
    assert "zz" not in sent.lower()
    assert f"- error [X01] data_schemas.T: {NOT_SENT_WORDS} (fix: {NOT_SENT_WORDS})" in sent


@pytest.mark.parametrize("folder, written, expected", [
    ("/home/Jane/s1/recipes", "create /home/Jane/s1/recipes/sub/f.yaml now", "create sub/f.yaml now"),
    ("/home/Jane/s1/recipes", "create /HOME/jane/S1/Recipes/sub/f.yaml", "create sub/f.yaml"),
    ("/home/Jane/s1/recipes", "in /home/Jane/s1/recipes.", "in the recipe folder."),
    (r"C:\Users\Jane\s1\recipes", r"create C:\Users\Jane\s1\recipes\sub\f.yaml", "create sub/f.yaml"),
    (r"C:\Users\Jane\s1\recipes", r"create c:\users\jane\s1\recipes/sub/f.yaml", "create sub/f.yaml"),
    (r"C:\Users\Jane\s1\recipes", r"create 'C:\\Users\\Jane\\s1\\recipes\\f.yaml'", "create 'f.yaml'"),
    (r"\\nas\lab\Jane\recipes", r"create \\NAS\lab\Jane\recipes\f.yaml", "create f.yaml"),
    ("/home/Jane/s1/recipes", "/home/Janet/s1/recipes is another", "/home/Janet/s1/recipes is another"),
])
def test_a_folder_is_found_in_every_way_it_is_written(folder, written, expected):
    assert mask_folders(written, [folder], []) == expected


def test_another_known_folder_and_the_root_of_a_disk():
    assert mask_folders(r"inside (C:\Users\Jane\proj) and", [], [r"C:\Users\Jane", r"C:\Users\Jane\proj"]) == f"inside ({OTHER_FOLDER}) and"
    assert mask_folders("a/b and /x/y", [], ["/", "C:\\"]) == "a/b and /x/y"


@pytest.mark.parametrize("text, holds", [
    ("open /mnt/farm/a.tsv", True), ("(/srv/x/y)", True), ("see ~/notes", True), (r"D:\farm", True), ("c:/farm", True), (r"\\server\share", True),
    ("file:/srv/a", True), ("file:///srv/a/b", True),
    ("a / b", False), ("pl.col('a')/pl.col('b')", False), ("messy/x.yaml", False), ("../x.yaml", False), (r"'/[0-9]/x'", False), (r"x /\d+/", False), ("and / or / not", False),
        ("/My Server/farm/a.tsv", True), ("path:/mnt/farm/a.tsv", True), ("../up/x.yaml", True), ("../../Jane/x.yaml", True), (r"..\..\Jane Doe\x.yaml", True),
        ("https://github.com/a/b", False),
    ("data_schemas.T.tier1.steps[1]", False),
])
def test_what_counts_as_a_full_path(text, holds):
    assert holds_a_path(text) is holds
