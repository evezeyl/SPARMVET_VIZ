"""A test-only Shiny app that holds the BLUEPRINT screen with the Claude helper tab and a FAKE backend (slice BP-S20). No real Claude call is ever made: the fake adapter answers by
the words of the message and writes every request it gets to the file `SPARMVET_TEST_HELPER_LOG` (one JSON line each), so that a test can read what was sent.

`SPARMVET_TEST_HELPER_MODE`: `both` (the deployment allows the command line and the API; the person chooses), `off` (the deployment's helper is off with a reason, as D-1300 says).
The folder of the sessions is `SPARMVET_TEST_BLUEPRINT_FOLDER`.

Words that the fake answers to: `head` a valid step (polars_head, 5 rows) in tier 1 of the table; `bad` an edit that the check dislikes; `empty` an explanation and no edit;
`missing` an edit at a path that does not exist; `fail` the backend fails; `contact` the same step and an edit of the contact; `with a reason` the same step and the reason of the table (a text with its own tick); `data` a request for the first 3 rows of the table (a valid `head` proposal after the person's Yes).

The system keyring is FAKE too: a stand-in of the `keyring` package is put in place before the panel is made, so that no test reads or writes the keyring of the account that runs it. What it
holds is in `keyring.json` of the session folder, so that a test can read it.

Run by `app/tests/test_blueprint_helper_browser.py`.

# @deps
# consumes: app/blueprint/screen.py, app/blueprint/helper_tab.py, app/blueprint/helper_access.py, app/blueprint/helper_proposal.py
# consumed_by: app/tests/test_blueprint_helper_browser.py, app/tests/test_blueprint_helper_ticks_browser.py, app/tests/test_blueprint_unclicked_buttons_browser.py
# @end_deps
"""
import json
import os
import sys
from pathlib import Path
from types import ModuleType

from shiny import App, ui

from app.blueprint.helper_access import BACKEND_API, BACKEND_CLI, DeploymentHelper
from app.blueprint.helper_adapters import AskFailed
from app.blueprint.helper_proposal import parse_proposal
from app.blueprint.helper_tab import HelperPanel
from app.blueprint.screen import blueprint_server, blueprint_ui
from app.blueprint.settings import BlueprintSettings
from app.modules.name_budget import name_problem

REPO = Path(__file__).resolve().parents[2]
FOLDER = Path(os.environ["SPARMVET_TEST_BLUEPRINT_FOLDER"])
LOG = Path(os.environ.get("SPARMVET_TEST_HELPER_LOG") or FOLDER / "requests.jsonl")
MODE = os.environ.get("SPARMVET_TEST_HELPER_MODE", "both")

HEAD = {"op": "insert_item", "path": ["data_schemas", "isolates", "tier1", "steps"], "index": 0, "value_json": json.dumps({"action": "polars_head", "n": 5}),
        "why": "keep the first 5 rows to look at the shape of the table; it removes 15 rows from the table"}
REASON = {"op": "add_key", "path": ["data_schemas", "isolates"], "key": "why", "value_json": json.dumps("One line for each isolate."), "why": "say why the table is there"}
BAD = {"op": "add_key", "path": [], "key": "not_a_recipe_key", "value_json": "1", "why": "a note for the person; it changes no data"}
MISSING = {"op": "set_value", "path": ["no_such_key", "deeper"], "value_json": "1", "why": "a value that is not there"}


class FakeAdapter:
    def ask(self, request):
        with LOG.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps({"system": request.system, "user_text": request.user_text}) + "\n")
        message = request.user_text.rsplit("## The person's message", 1)[-1].lower()
        if "fail" in message:
            return AskFailed("Claude could not be reached (the fake backend was told to fail). Nothing was changed.")
        if "empty" in message:
            return parse_proposal({"explanation": "Nothing needs to change in the recipe.", "edits": []})
        if "contact" in message:
            return parse_proposal({"explanation": "Add a contact and keep five rows.", "edits": [
                {"op": "add_key", "path": ["info"], "key": "contact", "value_json": json.dumps("(contact not sent)"), "why": "who to ask"}, HEAD]})
        if "bad" in message:
            return parse_proposal({"explanation": "Add a note key.", "edits": [BAD]})
        if "missing" in message:
            return parse_proposal({"explanation": "Change a value.", "edits": [MISSING]})
        if "data" in message and "first 3 rows" not in request.user_text.lower():
            return parse_proposal({"explanation": "I need to see rows.", "edits": [], "data_request": {"table": "isolates", "rows": 3, "reason": "to see how the weights are written"}})
        if "with a reason" in message:
            return parse_proposal({"explanation": "Keep the first five rows and say why the table is there.", "edits": [HEAD, REASON]})
        return parse_proposal({"explanation": "Keep the first five rows.", "edits": [HEAD]})


class PasswordDeleteError(Exception):
    """As `keyring.errors.PasswordDeleteError`: there was nothing to delete (the app knows it by its name)."""


def _kept() -> dict:
    file = FOLDER / "keyring.json"
    return json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}


def _keep(kept: dict) -> None:
    FOLDER.mkdir(parents=True, exist_ok=True)
    (FOLDER / "keyring.json").write_text(json.dumps(kept), encoding="utf-8")


def _set_password(service: str, account: str, secret: str) -> None:
    _keep({**_kept(), f"{service}/{account}": secret})


def _delete_password(service: str, account: str) -> None:
    kept = _kept()
    if kept.pop(f"{service}/{account}", None) is None:
        raise PasswordDeleteError()
    _keep(kept)


_keyring = ModuleType("keyring")
_keyring.get_password = lambda service, account: _kept().get(f"{service}/{account}")
_keyring.set_password = _set_password
_keyring.delete_password = _delete_password
sys.modules["keyring"] = _keyring


def _factory(deployment, preferences, holder, **options):
    return FakeAdapter()


if MODE == "off":
    DEPLOYMENT = DeploymentHelper(False, reason="The Claude login belongs to the account that runs the app, so the helper is off for this run (test).")
else:
    DEPLOYMENT = DeploymentHelper(True, (BACKEND_CLI, BACKEND_API), "a-model", users="one")
PANEL = HelperPanel(DEPLOYMENT, adapter_factory=_factory)
SETTINGS = BlueprintSettings(FOLDER, edit_text_enabled=False, name_check=name_problem, helper=PANEL)

app_ui = ui.page_fluid(ui.include_css(REPO / "config" / "ui" / "theme.css"), blueprint_ui("bp", helper=PANEL))


def server(input, output, session):
    blueprint_server("bp", SETTINGS)


app = App(app_ui, server)
