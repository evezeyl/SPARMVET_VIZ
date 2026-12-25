"""Headless tests of the parts of the Claude helper tab that need no browser (slice BP-S20): the words, the diff of a proposal, the check of the draft as if the proposal were
written (the draft untouched), which deployments get a tab and which get none, and that the screen draws the tab only when it is given one. The flows in a browser are in
`test_blueprint_helper_browser.py`. No real Claude call is made.

Mutation index (each seen failing): M1 `check_after` writes the change into the draft instead of a copy -> `test_the_check_after_reads_a_copy_and_leaves_the_draft_alone`; M2 `diff_of` drops the
removed lines -> `test_the_diff_shows_what_goes_and_what_comes`; M3 `from_bootloader` gives a panel when the flag is off and no reason is said -> `test_which_deployments_get_a_tab`.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_blueprint_helper_tab.py -q
"""
import re
from pathlib import Path
from types import SimpleNamespace

import pytest
from shiny import ui

from app.blueprint.check_service import CheckService
from app.blueprint.helper_access import BACKEND_API, BACKEND_CLI, DeploymentHelper
from app.blueprint.helper_proposal import DataRequest, NotApplicable, Reviewed, apply_reviewed, parse_proposal, review
from app.blueprint.helper_request import Turn, build_request, offer_data, recipe_files_text
from app.blueprint.helper_tab import HelperPanel, before_sending_sentence, check_after, diff_of, files_summary, proposal_sentence
from app.blueprint.screen import blueprint_ui
from app.tests.test_blueprint_preview_service import CLEAN, M_DATA, quiet, write_source
from app.tests.test_blueprint_helper import T_DATA
from blueprint_arch.draft_session import DraftStore
from utils.recipe_edit import Change, FileChange

LABEL = {"op": "set_value", "path": ["analysis_groups", "g", "plots", "p", "ui_label"], "value_json": "\"Counts per group\"", "why": "a clearer tab name"}
BOGUS = {"op": "add_key", "path": [], "key": "not_a_recipe_key", "value_json": "1", "why": "a note"}


@pytest.fixture
def session(tmp_path):
    source = write_source(tmp_path / "source", CLEAN, t_data=T_DATA, m_data=M_DATA)
    return quiet(DraftStore(tmp_path / "app" / "blueprint").import_recipe, source).session


def _files(session) -> dict:
    return {p.relative_to(session.folder).as_posix(): p.read_bytes() for p in sorted(session.folder.rglob("*")) if p.is_file()}


def _reviewed(session, *edits) -> Reviewed:
    result = review(session, parse_proposal({"explanation": "x", "edits": list(edits)}))
    assert isinstance(result, Reviewed), getattr(result, "reason", result)
    return result


def test_the_words_count_what_the_request_sends(session):
    files, lines = files_summary(session)
    text = recipe_files_text(session)
    assert files == text.count("\n### ") + text.startswith("### ") and files >= 1 and lines > 5
    api = before_sending_sentence(session, BACKEND_API, 1)
    assert f"{files} file" in api and f"{lines} lines" in api and "the 1 problem of the check" in api and "through the API" in api
    assert "No rows of your files are sent unless you say yes to the rows shown" in api
    assert "the 2 problems" in before_sending_sentence(session, BACKEND_CLI, 2) and "Claude login" in before_sending_sentence(session, BACKEND_CLI, 2)
    assert proposal_sentence(1, "1 error, 3 warnings", "2 errors, 3 warnings") == (
        "Claude proposes 1 change (shown below). After them: 1 error, 3 warnings (now: 2 errors, 3 warnings). Nothing changes until you click Apply.")
    assert "2 changes" in proposal_sentence(2, "a", "b")


# Every part a request can hold, by the heading of the part in its message, and the words of the sentence that name it (the instructions, which are the other
# text, have no heading of their own). A new part of a request has no entry here, so the test fails until it is named in the sentence.
PART_WORDS = {
    "The draft recipe (sent without asking; the data files are not sent)": "the recipe text",
    "Problems the check of the draft reports now": "of the check",
    "Data the person agreed to send": "say yes to the rows shown",
    "The conversation so far": "this conversation",
    "Full entries of what the message names": "descriptions of steps your message names",
    "The person's message": "your message",
}


def test_every_part_of_a_request_has_its_words_in_the_sentence_before_sending(session):
    consent = offer_data(session, DataRequest("T", 2, ("group",), "to see the values")).answer(True)
    request = build_request(session, "use polars_cast on the score", conversation=(Turn("person", "a"), Turn("helper", "b")), consents=(consent,))
    parts = re.findall(r"^## (.+)$", request.user_text, flags=re.M)
    assert sorted(parts) == sorted(PART_WORDS), "a part of the request has no words here, or a part was not built"
    sentence = before_sending_sentence(session, BACKEND_API, 1)
    assert len(re.findall(r"\. |\.$", sentence)) <= 3                                        # short: three sentences at most
    for part in parts:
        assert PART_WORDS[part] in sentence, part
    assert "instructions" in sentence and "list of steps and plot parts" in sentence and "the folders the app knows replaced" in sentence


def test_values_of_the_recipe_and_of_the_conversation_are_sent_and_the_sentence_says_so(session):
    main = Path(session.recipe_file)
    main.write_text(main.read_text(encoding="utf-8") + "\n# a filter value: ZZPAT001\n", encoding="utf-8")
    request = build_request(session, "go on", conversation=(Turn("helper", "the group ZZVALUE77 is small"),))
    assert "ZZPAT001" in request.user_text and "ZZVALUE77" in request.user_text            # both leave the computer, with no Yes
    sentence = before_sending_sentence(session, BACKEND_API, 0)
    assert "The contact of your recipe is not sent; other text of the recipe, your message and this conversation are sent as written and may hold names." in sentence
    assert "No data values" not in sentence and "no data is sent" not in sentence.lower()      # the promise that was not true


def test_the_help_inside_the_app_promises_rows_only():
    """The help pages (`app/src/help/`) must not bring back the promise that was not true: values of the recipe and of the conversation are sent with no Yes."""
    pages = sorted((Path(__file__).resolve().parents[1] / "src" / "help").glob("*.md"))
    assert pages
    for page in pages:
        text = page.read_text(encoding="utf-8").lower()
        for promise in ("your data is sent only after", "no data values", "no data is sent", "data is sent only after"):
            assert promise not in text, (page.name, promise)
    blueprint = (pages[0].parent / "blueprint.md").read_text(encoding="utf-8")
    assert ("Rows of your files are sent only after you say Yes; the contact of your recipe is not sent; other values and free text (descriptions, comments) of your recipe or repeated in the conversation are sent as written and may hold names."
            in blueprint)


def test_the_diff_shows_what_goes_and_what_comes(session, tmp_path):
    name_of_file, lines = diff_of(_reviewed(session, LABEL).change, session.recipe_folder)[0]
    assert name_of_file.endswith(".yaml")
    assert any(line.startswith("+") and "Counts per group" in line for line in lines)
    assert any(line.startswith("-") and not line.startswith("---") for line in lines)                  # the old value goes
    folder = tmp_path / "f"
    new = Change("n", (FileChange(folder / "new.yaml", None, b"a: 1\nb: 2\n"),))
    gone = Change("g", (FileChange(folder / "old.yaml", b"a: 1\n", None),))
    assert diff_of(new, folder) == [("new.yaml", diff_of(new, folder)[0][1])] and all(l.startswith(("+", "-", "@")) for l in diff_of(new, folder)[0][1])
    assert [l for l in diff_of(new, folder)[0][1] if l.startswith("+") and not l.startswith("+++")] == ["+a: 1", "+b: 2"]
    assert [l for l in diff_of(gone, folder)[0][1] if l.startswith("-") and not l.startswith("---")] == ["-a: 1"]
    outside = Change("o", (FileChange(tmp_path / "elsewhere" / "x.yaml", b"a\n", b"b\n"),))
    assert diff_of(outside, folder)[0][0] == "x.yaml"                                           # a file outside the folder is shown by its name


def test_the_check_after_reads_a_copy_and_leaves_the_draft_alone(session):
    before_files = _files(session)
    before = CheckService(name_check=None).build_check(session.recipe_file)
    same = check_after(session, _reviewed(session, LABEL).change, None)
    worse = check_after(session, _reviewed(session, BOGUS).change, None)
    assert same.line == before.line                                                             # a renamed tab changes no finding
    assert len(worse.findings) > len(before.findings) and worse.line != before.line               # an unknown key at the top is found, before anyone clicks Apply
    assert _files(session) == before_files and session.changes() == []                          # nothing was written to the draft
    assert before.findings == CheckService(name_check=None).build_check(session.recipe_file).findings


def test_a_proposal_with_no_edit_or_a_path_that_is_not_there_is_not_applicable(session):
    assert isinstance(review(session, parse_proposal({"explanation": "words", "edits": []})), NotApplicable)
    bad = parse_proposal({"explanation": "x", "edits": [{"op": "set_value", "path": ["no_such_key", "deeper"], "value_json": "1", "why": "w"}]})
    assert isinstance(review(session, bad), NotApplicable) and session.changes() == []


class Boot:
    """The few things the bootloader gives the panel."""
    def __init__(self, flag: bool, block=None, reason: str = "", users=None, blueprint: bool = True):
        self.flag, self.config, self.helper_off_reason = flag, {"blueprint_agent": block} if block is not None else {}, reason
        self.deployment_config = {"users": users} if users is not None else {}
        self.blueprint = blueprint

    def is_enabled(self, name: str) -> bool:
        return {"blueprint_agent_enabled": self.flag, "blueprint_enabled": self.blueprint}[name]


API = {"backends": [BACKEND_API], "model": "a-model"}


def test_the_tab_says_that_each_person_brings_their_own_way_to_claude():
    """Items 503 to 505: said in the tab itself, whatever the state of the helper."""
    said = str(ui.navset_tab(HelperPanel(DeploymentHelper(False, reason="off here")).tab_ui()).tagify())
    assert "a connector to Claude, not Claude Code" in said and "ships no claude program" in said
    assert "Do not let others use your program, plan or key: this app cannot see who reaches it." in said
    assert "A sign-in given by variables (gateway, cloud) is not passed on." in said


def test_which_deployments_get_a_tab():
    assert HelperPanel.from_bootloader(Boot(False)) is None                                         # flag off, nothing to say: no tab at all (positive inclusion)
    assert HelperPanel.from_bootloader(Boot(False, API)) is None
    on = HelperPanel.from_bootloader(Boot(True, API))
    assert on is not None and on.deployment.enabled and on.deployment.backends == (BACKEND_API,)
    nomodel = HelperPanel.from_bootloader(Boot(True, {"backends": [BACKEND_API]}))
    assert nomodel is not None and not nomodel.deployment.enabled and "model" in nomodel.deployment.reason          # a tab that says why, not a silent hole
    many = HelperPanel.from_bootloader(Boot(False, {"backends": [BACKEND_CLI], "model": "m"}, reason="The Claude login belongs to the account that runs the app (users: many)."))
    assert many is not None and not many.deployment.enabled and "account that runs the app" in many.deployment.reason     # D-1300: switched off for the run, and says why
    one = HelperPanel.from_bootloader(Boot(True, {"backends": [BACKEND_CLI, BACKEND_API], "model": "m"}, users="one"))
    assert one.deployment.enabled and one.deployment.backends == (BACKEND_CLI, BACKEND_API) and one.deployment.keyring_offered
    assert not HelperPanel.from_bootloader(Boot(True, {"backends": [BACKEND_CLI], "model": "m"}, users="many")).deployment.enabled
    assert not HelperPanel.from_bootloader(Boot(True, API, blueprint=False)).deployment.enabled     # no BLUEPRINT, no helper


def test_the_screen_draws_the_tab_only_when_it_is_given_one():
    plain = str(blueprint_ui("bp"))
    given = str(blueprint_ui("bp", helper=HelperPanel.from_bootloader(Boot(True, API))))
    assert "helper_tab" not in plain and "Claude" not in plain
    assert "bp-helper_controls" in given and "bp-helper_view" in given and "data-value=\"Claude\"" in given
    assert given.index("data-value=\"Recipe text\"") < given.index("data-value=\"Claude\"")            # the last tab of the centre


# -- the standing rule: the helper changes only the recipe being worked on (D-1388) ------------------------------------------------------------------------------

DEMO = Path("testing/recipes/1_test_data_ST22_dummy.yaml")
SHARED = {"op": "set_value", "path": ["data_schemas", "Summary", "input_fields", "sample_id", "type"], "value_json": "\"Categorical\"", "why": "the id is a text"}


@pytest.fixture
def demo(tmp_path):
    return quiet(DraftStore(tmp_path / "bp").import_recipe, DEMO, name="Demo", copy_outside=True).session


def test_a_change_in_a_shared_file_goes_into_an_own_copy_and_the_shared_file_is_not_touched(demo):
    from utils.recipe_edit import include_places
    shared_places = {f: p for f, p in include_places(demo.recipe_file).items() if len(p) > 1}
    shared = next(f for f in shared_places if f.name == "Summary_input_fields.yaml")
    before = _files(demo)
    result = review(demo, parse_proposal({"explanation": "x", "edits": [SHARED]}))
    assert isinstance(result, Reviewed) and result.own_copies and result.own_copies[0][0] == "Summary_input_fields.yaml"
    assert _files(demo) == before                                           # reviewing writes nothing
    new_name = result.own_copies[0][1]
    assert shared not in {fc.file for fc in result.change.files}            # the shared file is not in the change
    assert new_name in {fc.file.relative_to(demo.recipe_folder).as_posix() for fc in result.change.files}
    apply_reviewed(demo, result)
    after = _files(demo)
    changed = {k for k in after if k not in before or after[k] != before[k] if not k.startswith("journal/")}
    shared_key = next(k for k in before if k.endswith("/" + shared.relative_to(demo.recipe_folder).as_posix()) or k == shared.relative_to(demo.recipe_folder).as_posix())
    assert shared_key not in changed and after[shared_key] == before[shared_key]       # the file the other places read: unchanged byte for byte
    assert any(k.endswith("/" + new_name) or k == new_name for k in changed)
    places = include_places(demo.recipe_file)
    own = next(f for f in places if f.as_posix().endswith(new_name))
    assert places[own] == [("data_schemas", "Summary", "input_fields")]               # this recipe's place reads its own copy
    assert len(places[shared]) == len(shared_places[shared]) - 1                      # the other places still read the shared file
    assert demo.recipe()[0]["data_schemas"]["Summary"]["input_fields"]["sample_id"]["type"] == "Categorical"
    demo.undo()
    assert {k: v for k, v in _files(demo).items() if not k.startswith("journal/")} == {k: v for k, v in before.items() if not k.startswith("journal/")}


def test_the_other_place_of_a_shared_file_keeps_its_value(demo):
    resolved = demo.recipe()[0]["data_schemas"]
    other = next(n for n in resolved if n != "Summary" and resolved[n].get("input_fields") == resolved["Summary"]["input_fields"])
    old = resolved[other]["input_fields"]["sample_id"]["type"]
    apply_reviewed(demo, review(demo, parse_proposal({"explanation": "x", "edits": [SHARED]})))
    now = demo.recipe()[0]["data_schemas"]
    assert now["Summary"]["input_fields"]["sample_id"]["type"] == "Categorical" and now[other]["input_fields"]["sample_id"]["type"] == old


def test_the_own_copy_sentence_names_both_files():
    from app.blueprint.helper_tab import own_copy_sentence
    text = own_copy_sentence("a.yaml", "wrangling/b.yaml")
    assert "a.yaml" in text and "wrangling/b.yaml" in text and "only the recipe you are working on" in text


def test_review_has_no_way_to_change_a_shared_file():
    import inspect
    assert "change_shared" not in inspect.signature(review).parameters
