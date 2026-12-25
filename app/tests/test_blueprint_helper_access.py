"""BLUEPRINT's Claude helper: on and off at two levels, and the API key (slice BP-S16b; design of BLUEPRINT round 2, section 7.3; D-1143, D-1146, D-1152).

What each test holds, and what the design expects (agent principle 12):
1. Level 1, the deployment (D-1146): every shipped app features file gives the answer its flag and `blueprint_agent:` block say; a flag off, no `backends` list,
   a backend that does not exist, a missing model, `enabled: false` in the block, or BLUEPRINT off: the helper is off with a plain reason.
2. Level 2, the person (D-1143): the helper is off until switched on; a deployment that allows one backend fixes it; with both allowed nothing is chosen until the
   person chooses; the preferences file holds a switch and a backend and never a key, and a file that cannot be read gives the defaults with a notice.
3. The key (D-1143, D-1152, D-1857: no key of a deployment, none read from the environment): typed in the panel (memory only, never in `repr`, never pickled, forgotten at the end of the session), the keyring (offered only on a
   deployment for one user; its failures are told without the key; `keyring` is imported only where it is offered). A key planted in the environment\n   signs nothing in.
4. Off never touches building: in a fresh process the building flow (import a recipe, change a label, add and delete a step, preview, check, export for HOME) runs
   with the deployment off, with the person off and with the helper on but unused; `anthropic`, `keyring` and the adapters are not loaded unless an adapter is
   made, the fake `claude` is never started, and the files and the verdicts are the same as with the helper on.
5. A known fake key typed in the panel is found nowhere after the flow: not in the session folder, its zip, the export, the preferences file, a request, an error
   text; it is gone after `end()`.
6. The deployment's `instructions_file` is not read, so the app's rules are in the instructions once (BP-INSTRUCTIONS-FILE-KEY).
The real `claude`, the real API and the real keyring are never used here.

Mutation index (each seen failing, 2026-12-12): see the report of BP-S16b (`tmpAI/reports/bp-s16b_builder.md`).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_blueprint_helper_access.py -q

# @deps
# consumes: app/blueprint/helper_access.py, app/blueprint/helper_adapters.py, app/blueprint/helper_request.py, app/tests/test_blueprint_helper.py (FakeClaude, FakeClient), app/tests/test_blueprint_preview_service.py (write_source, CLEAN)
# doc: .claude/design/spaces/BLUEPRINT.md (section 7.3), .claude/knowledge/decision_ledger.md (D-1143, D-1146, D-1152)
# @end_deps
"""
import copy
import json
import os
import pickle
import subprocess
import sys
import textwrap
import zipfile
from datetime import date
from pathlib import Path

import socket
import threading

import pytest
import yaml

from app.blueprint import helper_access as ha
from app.blueprint.helper_access import (BACKEND_API, BACKEND_CLI, ApiKeyHolder, DeploymentHelper, HelperOff, HelperPreferences, KeyringNotOffered, KeyStoreError,
                                         deployment_helper, load_preferences, make_adapter, save_preferences, status)
from app.tests.subprocess_env import app_env
from app.tests.blueprint_building_flow import building_flow
from app.tests.test_blueprint_helper import FakeClaude, FakeClient
from app.tests.test_blueprint_preview_service import CLEAN, M_DATA, T_DATA, quiet, write_source

REPO = Path(__file__).resolve().parents[2]
DAY = date(2026, 12, 12)
KEY = "sk-ant-LEAKTEST-9917"
PLANTED = "PLANTED-ENVIRONMENT-SENTINEL-443"
MODEL = "a-model"
ONE_CLI = DeploymentHelper(True, (BACKEND_CLI,), MODEL)
ONE_API = DeploymentHelper(True, (BACKEND_API,), MODEL)
BOTH = DeploymentHelper(True, (BACKEND_CLI, BACKEND_API), MODEL)
ON = HelperPreferences(on=True)


# -- 1. level 1: the deployment -----------------------------------------------------------------------------------------------------------------------------

class _Loader(yaml.SafeLoader):
    """Reads an app features file without following its `!include` lines."""


_Loader.add_multi_constructor("!", lambda loader, suffix, node: None)


def _shipped():
    return sorted((REPO / "config" / "app_features").glob("*.yaml"))


@pytest.mark.parametrize("file", _shipped(), ids=lambda p: p.stem)
def test_every_shipped_app_features_file_gives_the_answer_its_own_lines_say(file):
    data = yaml.load(file.read_text(encoding="utf-8"), Loader=_Loader)
    flags = data.get("flags", {})
    block = data.get("blueprint_agent")
    got = deployment_helper(bool(flags.get("blueprint_agent_enabled")), block, blueprint_enabled=bool(flags.get("blueprint_enabled")), users="one")
    expected = bool(flags.get("blueprint_agent_enabled")) and bool(flags.get("blueprint_enabled")) and bool((block or {}).get("backends")) and (block or {}).get("enabled", True)
    assert got.enabled is expected, (file.name, got)
    assert bool(got.reason) is (not expected), got                           # off always says why; on says nothing
    if expected:
        assert got.backends == tuple(block["backends"]) and got.model == block["model"]


def test_the_shipped_developer_file_offers_the_command_line_and_qa_does_not():
    by = {f.stem: yaml.load(f.read_text(encoding="utf-8"), Loader=_Loader) for f in _shipped()}
    dev, qa = by["developer"], by["qa"]
    assert deployment_helper(dev["flags"]["blueprint_agent_enabled"], dev["blueprint_agent"], users="one").backends == (BACKEND_CLI,)
    assert not deployment_helper(qa["flags"]["blueprint_agent_enabled"], qa["blueprint_agent"]).enabled        # qa: enabled: false


GOOD = {"enabled": True, "backends": [BACKEND_API], "model": MODEL}


@pytest.mark.parametrize("flag, block, kwargs, words", [
    (False, GOOD, {}, "not offered by this deployment"),
    (True, GOOD, {"blueprint_enabled": False}, "needs BLUEPRINT"),
    (True, dict(GOOD, enabled=False), {}, "switched off in the deployment's settings"),
    (True, {k: v for k, v in GOOD.items() if k != "backends"}, {}, "names no allowed backend"),
    (True, dict(GOOD, backends=["local"]), {}, "not an allowed backend"),
    (True, dict(GOOD, backends=["claude_apii"]), {}, "not an allowed backend"),
    (True, {k: v for k, v in GOOD.items() if k != "model"}, {}, "does not name the model"),
    (True, dict(GOOD, model="  "), {}, "does not name the model"),
    (True, None, {}, "names no allowed backend"),
    (True, {}, {}, "names no allowed backend"),
])
def test_the_deployment_says_why_the_helper_is_off(flag, block, kwargs, words):
    got = deployment_helper(flag, block, **kwargs)
    assert not got.enabled and got.backends == () and words in got.reason, got


def test_an_allowed_deployment_names_the_backend_and_the_model_and_no_key():
    got = deployment_helper(True, GOOD)
    assert got == DeploymentHelper(True, (BACKEND_API,), MODEL, "")
    assert not [field for field in got.__dataclass_fields__ if "key" in field]


def test_the_deployment_input_is_not_changed():
    block = copy.deepcopy(GOOD)
    deployment_helper(True, block)
    assert block == GOOD


# -- 2. level 2: the person ---------------------------------------------------------------------------------------------------------------------------------

def test_off_at_the_deployment_wins_over_the_persons_switch():
    off = deployment_helper(False, GOOD)
    state = status(off, ON)
    assert (state.enabled, state.usable, state.off_at, state.backend) == (False, False, "deployment", None) and state.reason == off.reason


def test_the_person_is_off_until_the_person_switches_on_and_the_panel_still_has_its_switch():
    state = status(ONE_CLI, HelperPreferences())
    assert (state.enabled, state.usable, state.off_at) == (False, False, "user") and "switched off" in state.reason
    assert not HelperPreferences().on


def test_one_allowed_backend_is_fixed_and_a_stored_other_choice_is_told():
    state = status(ONE_API, ON)
    assert (state.enabled, state.usable, state.backend, state.choices, state.reason) == (True, True, BACKEND_API, (), "")
    other = status(ONE_API, HelperPreferences(True, BACKEND_CLI))
    assert other.backend == BACKEND_API and "allows only an API key" in other.reason


def test_with_both_backends_allowed_nothing_is_chosen_for_the_person():
    state = status(BOTH, ON)
    assert (state.enabled, state.usable, state.backend, state.choices) == (True, False, None, (BACKEND_CLI, BACKEND_API))
    assert "Choose how Claude is reached" in state.reason and "API key" in state.reason and "Claude login" in state.reason
    assert status(BOTH, HelperPreferences(True, BACKEND_CLI)).backend == BACKEND_CLI
    assert status(BOTH, HelperPreferences(True, BACKEND_API)).usable


def test_the_preferences_round_trip_and_hold_no_key(tmp_path):
    file = tmp_path / "x" / "helper.json"
    assert load_preferences(file) == ha.LoadedPreferences(HelperPreferences(), "")           # no file: the defaults, no notice
    assert load_preferences(None).preferences == HelperPreferences()
    holder = ApiKeyHolder()
    holder.type_key(KEY)
    save_preferences(file, HelperPreferences(True, BACKEND_API))
    assert json.loads(file.read_text()) == {"on": True, "backend": BACKEND_API}
    assert KEY not in file.read_text() and not list(file.parent.glob("*.tmp"))
    assert load_preferences(file) == ha.LoadedPreferences(HelperPreferences(True, BACKEND_API), "")


@pytest.mark.parametrize("text", ["", "{", "[1]", '{"on": "yes", "backend": null}', '{"on": true, "backend": "chatgpt"}', '{"backend": "claude_api"}'])
def test_an_unreadable_preferences_file_gives_the_defaults_and_a_notice(tmp_path, text):
    file = tmp_path / "helper.json"
    file.write_text(text, encoding="utf-8")
    loaded = load_preferences(file)
    assert loaded.preferences == HelperPreferences(False, None) and "helper.json" in loaded.notice and "off until you set it again" in loaded.notice


def test_saving_refuses_a_backend_that_does_not_exist(tmp_path):
    with pytest.raises(ValueError):
        save_preferences(tmp_path / "h.json", HelperPreferences(True, "chatgpt"))
    assert not (tmp_path / "h.json").exists()


# -- 3. the key ---------------------------------------------------------------------------------------------------------------------------------------------

class FakeKeyring:
    """A stand-in of the `keyring` package."""

    def __init__(self, stored=None, set_error=None, get_error=None, delete_error=None):
        self.store = dict(stored or {})
        self.set_error, self.get_error, self.delete_error = set_error, get_error, delete_error
        self.calls = []

    def set_password(self, service, account, password):
        self.calls.append(("set", service, account))
        if self.set_error:
            raise self.set_error
        self.store[(service, account)] = password

    def get_password(self, service, account):
        self.calls.append(("get", service, account))
        if self.get_error:
            raise self.get_error
        return self.store.get((service, account))

    def delete_password(self, service, account):
        self.calls.append(("delete", service, account))
        if self.delete_error:
            raise self.delete_error
        if (service, account) not in self.store:
            raise type("PasswordDeleteError", (Exception,), {})("not found")
        del self.store[(service, account)]


def test_a_typed_key_is_held_in_memory_and_never_shown():
    holder = ApiKeyHolder()
    assert holder.key() is None and holder.source() is None and "No API key yet" in holder.describe()
    holder.type_key(f"  {KEY}\n")
    assert holder.key() == KEY and holder.source() == "typed"
    assert KEY not in repr(holder) and KEY not in str(holder) and KEY not in holder.describe() and "typed" in holder.describe()
    with pytest.raises(TypeError):
        pickle.dumps(holder)
    import copy as copymodule
    with pytest.raises(TypeError):
        copymodule.deepcopy(holder)
    holder.end()
    assert holder.key() is None and holder.source() is None and KEY not in repr(vars(holder))


@pytest.mark.parametrize("bad", ["", "   ", "\n", None, "sk ant", "sk-ant\nmore"])
def test_an_empty_key_or_one_with_spaces_inside_is_refused_and_not_echoed(bad):
    holder = ApiKeyHolder()
    with pytest.raises(ValueError) as error:
        holder.type_key(bad)
    assert "sk-ant" not in str(error.value) and holder.key() is None


def test_a_new_typed_key_replaces_the_old_one_and_forget_removes_it():
    holder = ApiKeyHolder()
    holder.type_key("first")
    holder.type_key("second")
    assert holder.key() == "second"
    holder.forget_typed()
    assert holder.key() is None


def test_the_keyring_is_not_offered_on_a_deployment_for_several_people():
    module = FakeKeyring({(ha.KEYRING_SERVICE, ha.KEYRING_ACCOUNT): "someone-elses-key"})
    holder = ApiKeyHolder(keyring_module=module)                                    # a missing `users` line counts as many (D-1157): not offered
    assert not holder.keyring_offered
    holder.type_key(KEY)
    with pytest.raises(KeyringNotOffered) as error:
        holder.remember()
    assert "belongs to the account that runs the app" in str(error.value) and KEY not in str(error.value)
    with pytest.raises(KeyringNotOffered):
        holder.forget_remembered()
    holder.forget_typed()
    assert holder.key() is None                                                      # the account's keyring is never read for this person
    assert module.calls == []


def test_the_keyring_keeps_a_key_on_a_one_user_deployment_and_the_typed_key_wins():
    module = FakeKeyring()
    holder = ApiKeyHolder(keyring_offered=True, keyring_module=module)
    holder.type_key(KEY)
    holder.remember()
    assert module.store == {(ha.KEYRING_SERVICE, ha.KEYRING_ACCOUNT): KEY}
    holder.end()                                                                     # the session ends: the typed key goes, the remembered one stays
    assert holder.key() == KEY and holder.source() == "keyring" and "remembered on this computer" in holder.describe()
    holder.type_key("typed-now")
    assert holder.key() == "typed-now" and holder.source() == "typed"
    holder.forget_typed()
    holder.forget_remembered()
    assert holder.key() is None and module.store == {}
    holder.forget_remembered()                                                       # nothing remembered: nothing to remove, no error


def test_remembering_needs_a_typed_key():
    holder = ApiKeyHolder(keyring_offered=True, keyring_module=FakeKeyring())
    with pytest.raises(KeyStoreError) as error:
        holder.remember()
    assert "no typed key" in str(error.value).lower()


def test_a_failing_keyring_is_told_without_the_key():
    leaky = RuntimeError(f"backend failed for {KEY}")
    holder = ApiKeyHolder(keyring_offered=True, keyring_module=FakeKeyring(set_error=leaky, get_error=leaky, delete_error=leaky))
    holder.type_key(KEY)
    with pytest.raises(KeyStoreError) as error:
        holder.remember()
    assert "RuntimeError" in str(error.value) and KEY not in str(error.value) and error.value.__cause__ is None and error.value.__suppress_context__
    with pytest.raises(KeyStoreError) as error:
        holder.forget_remembered()
    assert KEY not in str(error.value)
    holder.forget_typed()
    assert holder.key() is None                                                      # a keyring that cannot be read is not used ...
    assert "could not be read (RuntimeError)" in holder.problem and KEY not in holder.problem      # ... and the panel can say so


def test_a_missing_keyring_package_is_told(monkeypatch):
    monkeypatch.setitem(sys.modules, "keyring", None)                                # an import of it fails, as when it is not installed
    holder = ApiKeyHolder(keyring_offered=True)
    holder.type_key(KEY)
    with pytest.raises(KeyStoreError) as error:
        holder.remember()
    assert "keyring package is not installed" in str(error.value)
    holder.forget_typed()
    assert holder.key() is None and "not installed" in holder.problem


def test_a_key_in_the_environment_is_not_a_persons_key(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", PLANTED)
    holder = ApiKeyHolder()
    assert holder.key() is None and holder.source() is None and "No API key yet" in holder.describe()


@pytest.fixture
def wire(monkeypatch):
    """What the real `anthropic` library would put on the wire: every request is recorded and stopped before it leaves. No call to Claude is ever made."""
    import httpx2
    sent = []

    def stop(client, request, *args, **kwargs):
        sent.append(dict(request.headers))
        raise httpx2.ConnectError("stopped by the test", request=request)

    monkeypatch.setattr(httpx2.Client, "send", stop)
    for name in ("ANTHROPIC_CUSTOM_HEADERS", "ANTHROPIC_BASE_URL", "ANTHROPIC_PROFILE"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("ANTHROPIC_API_KEY", PLANTED)
    monkeypatch.setenv("ANTHROPIC_AUTH_TOKEN", PLANTED + "-token")
    monkeypatch.setattr("time.sleep", lambda seconds: None)                 # the library waits between its retries
    return sent


def _ask(holder, session):
    from app.blueprint.helper_request import build_request
    adapter = make_adapter(ONE_API, ON, holder)                             # the real library client, no fake factory
    return adapter.ask(build_request(session, "Make the plot tab name clearer."))


def test_without_a_typed_key_nothing_is_sent_though_the_environment_holds_one(wire, session):
    answer = _ask(ApiKeyHolder(), session)
    assert answer.__class__.__name__ == "AskFailed" and "No API key has been given" in answer.message and wire == []


def test_with_a_typed_key_only_that_key_is_sent(wire, session):
    holder = ApiKeyHolder()
    holder.type_key(KEY)
    answer = _ask(holder, session)
    assert answer.__class__.__name__ == "AskFailed" and wire, "the request reached the wire, so the headers below are the real ones"
    for headers in wire:
        assert KEY in headers.get("authorization", "") + headers.get("x-api-key", "")
        assert not [value for value in headers.values() if PLANTED in value], headers
    assert KEY not in answer.message and PLANTED not in answer.message


@pytest.mark.parametrize("header", ["Authorization: Bearer", "x-api-key:", "X-Trace: 1\nAUTHORIZATION: Bearer"])
def test_a_sign_in_header_of_the_environment_stops_the_request(wire, session, monkeypatch, header):
    monkeypatch.setenv("ANTHROPIC_CUSTOM_HEADERS", f"{header} {PLANTED}")
    holder = ApiKeyHolder()
    holder.type_key(KEY)
    answer = _ask(holder, session)
    assert answer.__class__.__name__ == "AskFailed" and "ANTHROPIC_CUSTOM_HEADERS" in answer.message and wire == []
    assert KEY not in answer.message and PLANTED not in answer.message


def test_another_header_of_the_environment_does_not_stop_the_request(wire, session, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_CUSTOM_HEADERS", "X-Trace: 1")
    holder = ApiKeyHolder()
    holder.type_key(KEY)
    _ask(holder, session)
    assert wire and wire[0].get("x-trace") == "1"


class _CaptureServer:
    """A server on this computer that writes down the first line of every request and answers 502. Used as the proxy, it sees the address a request is for."""

    def __init__(self):
        self.lines = []
        self._socket = socket.socket()
        self._socket.bind(("127.0.0.1", 0))
        self._socket.listen()
        self.url = f"http://127.0.0.1:{self._socket.getsockname()[1]}"
        threading.Thread(target=self._serve, daemon=True).start()

    def _serve(self):
        while True:
            try:
                connection, _ = self._socket.accept()
            except OSError:
                return
            with connection:
                self.lines.append(connection.recv(65536).split(b"\r\n", 1)[0].decode("latin-1"))
                connection.sendall(b"HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\nConnection: close\r\n\r\n")

    def close(self):
        self._socket.close()


def test_the_key_goes_to_anthropics_own_address_whatever_the_environment_says(session, monkeypatch):
    """A capture server stands as the proxy of the computer, a second one as `ANTHROPIC_BASE_URL`. Nothing can leave this computer: every other address is
    refused by the test."""
    proxy, elsewhere = _CaptureServer(), _CaptureServer()
    real_connect = socket.socket.connect

    def only_local(sock, address):
        assert address[0] == "127.0.0.1", f"the test would have left this computer: {address}"
        return real_connect(sock, address)

    monkeypatch.setattr(socket.socket, "connect", only_local)
    for name in ("HTTP_PROXY", "ALL_PROXY", "NO_PROXY", "http_proxy", "all_proxy", "no_proxy", "ANTHROPIC_CUSTOM_HEADERS"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("HTTPS_PROXY", proxy.url)
    monkeypatch.setenv("https_proxy", proxy.url)
    monkeypatch.setenv("ANTHROPIC_BASE_URL", elsewhere.url)
    monkeypatch.setattr("time.sleep", lambda seconds: None)
    try:
        holder = ApiKeyHolder()
        holder.type_key(KEY)
        answer = _ask(holder, session)
    finally:
        proxy.close()
        elsewhere.close()
    assert answer.__class__.__name__ == "AskFailed" and KEY not in answer.message
    assert proxy.lines and set(proxy.lines) == {"CONNECT api.anthropic.com:443 HTTP/1.1"}, proxy.lines
    assert elsewhere.lines == []


# -- making an adapter ---------------------------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("deployment, preferences, words", [
    (deployment_helper(False, GOOD), ON, "not offered by this deployment"),
    (ONE_CLI, HelperPreferences(), "switched off"),
    (BOTH, ON, "Choose how Claude is reached"),
])
def test_no_adapter_is_made_unless_both_levels_are_on(deployment, preferences, words):
    with pytest.raises(HelperOff) as error:
        make_adapter(deployment, preferences, ApiKeyHolder())
    assert words in str(error.value)


def test_the_adapter_is_the_one_the_person_chose_and_the_api_reads_the_holders_key_at_each_call(session):
    cli = make_adapter(BOTH, HelperPreferences(True, BACKEND_CLI), ApiKeyHolder())
    assert type(cli).__name__ == "CliAdapter" and cli.model == MODEL
    holder = ApiKeyHolder()
    client = FakeClient()
    api = make_adapter(BOTH, HelperPreferences(True, BACKEND_API), holder, client_factory=client.factory)
    assert type(api).__name__ == "ApiAdapter" and api.model == MODEL
    verdict = api.available()
    assert not verdict.ok and "No API key has been given" in verdict.reason and "variable" not in verdict.reason   # the key does not come from a variable here
    from app.blueprint.helper_request import build_request
    request = build_request(session, "Make the plot tab name clearer.")
    assert api.ask(request).__class__.__name__ == "AskFailed" and client.bodies == []      # no key: nothing sent
    holder.type_key(KEY)
    assert api.available().ok and api.ask(request).__class__.__name__ == "Proposal"
    assert client.keys == [KEY]
    holder.end()
    assert api.ask(request).__class__.__name__ == "AskFailed" and len(client.bodies) == 1  # the key is gone with the session


def test_the_instructions_file_of_the_deployment_is_not_read_so_the_apps_rules_are_given_once(session, tmp_path):
    from app.blueprint.helper_request import APP_INSTRUCTIONS_FILE, build_request
    block = dict(GOOD, backends=[BACKEND_CLI], instructions_file="config/ui/agents/recipe_agent.md")      # the shipped value of developer.yaml
    deployment = deployment_helper(True, block, users="one")
    assert not any("instruction" in field for field in deployment.__dataclass_fields__)
    adapter = make_adapter(deployment, ON, ApiKeyHolder())
    request = build_request(session, "Make the plot tab name clearer.")
    argv = adapter.argv("claude", "instructions.md")
    sentence = next(line for line in APP_INSTRUCTIONS_FILE.read_text(encoding="utf-8").splitlines() if line.startswith("You help one person write"))
    assert request.system.count(sentence) == 1 and sum(part.count(sentence) for part in argv) == 0     # given once, in the file
    assert argv.count("--system-prompt-file") == 1 and "--system-prompt" not in argv and not [part for part in argv if "instructions_file" in part or part.endswith("recipe_agent.md")]


@pytest.fixture
def session(tmp_path):
    from blueprint_arch.draft_session import DraftStore
    source = write_source(tmp_path / "source", CLEAN, t_data=T_DATA, m_data=M_DATA)
    return quiet(DraftStore(tmp_path / "app" / "blueprint").import_recipe, source).session


# -- 4. off never touches building --------------------------------------------------------------------------------------------------------------------------

CHILD = textwrap.dedent("""
    import json, sys
    from pathlib import Path
    import app.blueprint.helper_access as ha
    from app.tests.blueprint_building_flow import building_flow
    scenario, work = sys.argv[1], Path(sys.argv[2])
    GOOD = {'enabled': True, 'backends': ['claude_api'], 'model': 'a-model'}
    off_deployment = ha.deployment_helper(False, GOOD)
    allowed = ha.deployment_helper(True, dict(GOOD, backends=["claude_cli"]), users="one")
    prefs = ha.HelperPreferences(on=(scenario != "user_off"))
    deployment = off_deployment if scenario == "deployment_off" else allowed
    result = building_flow(work)
    state = ha.status(deployment, prefs)
    made = None
    if scenario in ("on_unused", "on_asked"):
        adapter = ha.make_adapter(deployment, prefs, ha.ApiKeyHolder())
        made = type(adapter).__name__
        if scenario == "on_asked":
            from app.blueprint.helper_request import build_request
            from blueprint_arch.draft_session import DraftStore
            session = DraftStore(work / "app" / "blueprint").open(result["session_id"])
            adapter.ask(build_request(session, "Hello"))
    else:
        try:
            ha.make_adapter(deployment, prefs, ha.ApiKeyHolder())
        except ha.HelperOff as error:
            made = "off: " + str(error)
    loaded = sorted(m for m in sys.modules if m in ("anthropic", "keyring") or m.startswith("app.blueprint.helper_"))
    print("RESULT" + json.dumps({"usable": state.usable, "made": made, "loaded": loaded, "recipe_tree": result["recipe_tree"],
                                 "export_tree": result["export_tree"], "preview_rows": result["preview_rows"],
                                 "build_problems": result["build_problems"], "home_refused": result["home_refused"]}))
""")


def _scenario(scenario: str, tmp_path: Path, fake: FakeClaude) -> dict:
    env = app_env(PATH=fake.env()["PATH"])
    out = subprocess.run([sys.executable, "-c", CHILD, scenario, str(tmp_path / scenario)], cwd=REPO, env=env, capture_output=True, text=True, timeout=300)
    assert out.returncode == 0, out.stderr[-2500:]
    line = [l for l in out.stdout.splitlines() if l.startswith("RESULT")]
    assert line, out.stdout[-1500:]
    return json.loads(line[-1][len("RESULT"):])


@pytest.fixture
def fake(tmp_path):
    return FakeClaude(tmp_path / "fake")


def test_with_the_helper_off_at_either_level_building_runs_and_nothing_of_the_helper_is_loaded_or_started(tmp_path, fake):
    for scenario, why in (("deployment_off", "off: The Claude helper is not offered by this deployment."), ("user_off", "off: The Claude helper is switched off.")):
        got = _scenario(scenario, tmp_path, fake)
        assert got["made"].startswith(why), (scenario, got["made"])
        assert got["loaded"] == ["app.blueprint.helper_access"], (scenario, got["loaded"])      # no adapter module, no anthropic, no keyring
        assert got["usable"] is False and got["preview_rows"] > 0 and got["home_refused"] is False
        assert fake.calls() == [] and not fake.log.exists(), scenario                           # the `claude` command was never started


def test_the_same_building_flow_gives_the_same_files_and_verdicts_with_the_helper_on_and_unused(tmp_path, fake):
    off = _scenario("deployment_off", tmp_path, fake)
    mine_off = _scenario("user_off", tmp_path, fake)
    on = _scenario("on_unused", tmp_path, fake)
    assert on["made"] == "CliAdapter" and on["usable"] is True
    assert "app.blueprint.helper_adapters" in on["loaded"] and "anthropic" not in on["loaded"] and "keyring" not in on["loaded"]
    assert fake.calls() == []                                                                    # made, not asked: still not started
    for other in (mine_off, on):
        for key in ("recipe_tree", "export_tree", "preview_rows", "build_problems", "home_refused"):
            assert other[key] == off[key], key


def test_when_the_helper_is_asked_the_fake_command_is_started_so_the_checks_above_can_fail(tmp_path, fake):
    got = _scenario("on_asked", tmp_path, fake)
    assert got["made"] == "CliAdapter" and len(fake.calls()) == 1 and "--tools" in fake.calls()[0]["argv"]


# -- the requirements and the lock (D-1143, D-1152) ----------------------------------------------------------------------------------------------------------

def test_anthropic_and_keyring_are_requirements_of_the_app_and_the_lock_holds_wheels_for_the_platforms_of_the_release():
    import tomllib
    declared = tomllib.loads((REPO / "pyproject.toml").read_text(encoding="utf-8"))["project"]["dependencies"]
    names = {d.split(">")[0].split("=")[0].split("<")[0].strip() for d in declared}
    assert {"anthropic", "keyring"} <= names
    lock = {p["name"]: p for p in tomllib.loads((REPO / "uv.lock").read_text(encoding="utf-8"))["package"]}
    assert {"anthropic", "keyring"} <= set(lock)
    for name in ("anthropic", "keyring", "jiter", "cryptography", "cffi", "secretstorage", "pywin32-ctypes"):
        assert lock[name].get("wheels"), f"{name} has no wheel in the lock: it would be built from source at the install"
    urls = lambda name: [w["url"] for w in lock[name]["wheels"]]
    assert any("win_amd64" in u or "py3-none-any" in u for u in urls("jiter")), "jiter has no Windows wheel (anthropic needs it on Windows)"
    for name in ("jiter", "cryptography", "cffi"):                                       # compiled: the Linux wheel must exist too
        assert any("manylinux" in u and "x86_64" in u for u in urls(name)), name


# -- keyring and anthropic are imported only where they are used --------------------------------------------------------------------------------------------

SENTINEL = textwrap.dedent("""
    import os
    open(os.environ["SENTINEL_MARK"], "a").write("keyring imported\\n")
    _store = {}
    def set_password(service, account, password): _store[(service, account)] = password
    def get_password(service, account): return _store.get((service, account))
    def delete_password(service, account): _store.pop((service, account), None)
""")

KEY_CHILD = textwrap.dedent("""
    import sys
    from app.blueprint.helper_access import ApiKeyHolder, KeyStoreError
    offered = sys.argv[1] == "offered"
    holder = ApiKeyHolder(keyring_offered=offered)
    holder.type_key("k")
    holder.source(); holder.key(); holder.describe()
    try:
        holder.remember()
    except KeyStoreError:
        pass
    holder.end()
    print("KEY", holder.key())
""")


@pytest.mark.parametrize("mode, imported", [("not_offered", False), ("offered", True)])
def test_keyring_is_imported_only_where_it_is_offered(tmp_path, mode, imported):
    sentinel = tmp_path / "fake_packages" / "keyring"
    sentinel.mkdir(parents=True)
    (sentinel / "__init__.py").write_text(SENTINEL)
    mark = tmp_path / "mark.txt"
    env = app_env(SENTINEL_MARK=str(mark))
    env["PYTHONPATH"] = str(sentinel.parent) + os.pathsep + env["PYTHONPATH"]
    out = subprocess.run([sys.executable, "-c", KEY_CHILD, mode], cwd=REPO, env=env, capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, out.stderr[-1500:]
    assert mark.exists() is imported, (mode, out.stdout)
    assert "KEY k" in out.stdout if imported else "KEY None" in out.stdout                    # offered: the remembered key stays after the session; not offered: gone


# -- 5. a typed key is found nowhere -------------------------------------------------------------------------------------------------------------------------

def _every_byte_of(folder: Path):
    """Every file under `folder`, and every member of every zip, as bytes."""
    for path in sorted(folder.rglob("*")):
        if path.is_file():
            data = path.read_bytes()
            yield str(path), data
            if zipfile.is_zipfile(path):
                with zipfile.ZipFile(path) as archive:
                    for name in archive.namelist():
                        yield f"{path}!{name}", archive.read(name)


def test_a_typed_key_is_found_nowhere_after_the_flow(tmp_path):
    from app.blueprint.helper_adapters import AskFailed
    from app.blueprint.helper_request import build_request
    from blueprint_arch.draft_session import DraftStore
    flow = building_flow(tmp_path / "flow")                                              # sessions, an export for HOME, previews: all in tmp_path
    store = DraftStore(tmp_path / "flow" / "app" / "blueprint")
    holder = ApiKeyHolder()
    holder.type_key(KEY)
    leaky = type("AuthenticationError", (Exception,), {"status_code": 401})(f"bad key {KEY}")
    client = FakeClient(error=leaky)
    adapter = make_adapter(ONE_API, ON, holder, client_factory=client.factory)
    request = build_request(store.open(flow["session_id"]), "Make the plot tab name clearer.")
    answer = adapter.ask(request)
    assert isinstance(answer, AskFailed) and client.keys == [KEY]                       # the key did reach the (fake) client: the search below can find it
    assert KEY not in answer.message and KEY not in request.system and KEY not in request.user_text
    save_preferences(tmp_path / "prefs" / "helper.json", HelperPreferences(True, BACKEND_API))
    zips = [store.export_session(flow["session_id"], tmp_path / "one.zip", include_data=True), store.export_session(flow["valid_session_id"], tmp_path / "two.zip")]
    members = list(_every_byte_of(tmp_path))
    assert all(z.is_file() for z in zips) and any("!" in name for name, _ in members), "the zips were searched member by member"
    assert any(name.startswith(str(flow["export_folder"])) for name, _ in members), "the export for HOME was searched"
    assert [name for name, data in members if KEY.encode() in data] == []
    assert KEY not in repr(adapter.__dict__) and KEY not in repr(holder)
    holder.end()
    assert holder.key() is None and adapter.available().ok is False


def test_the_search_for_the_key_can_find_it(tmp_path):
    (tmp_path / "leak.txt").write_text(f"x {KEY} y")
    with zipfile.ZipFile(tmp_path / "leak.zip", "w") as archive:
        archive.writestr("inside.txt", f"x {KEY}")
    found = [name for name, data in _every_byte_of(tmp_path) if KEY.encode() in data]
    assert str(tmp_path / "leak.txt") in found and f"{tmp_path / 'leak.zip'}!inside.txt" in found
