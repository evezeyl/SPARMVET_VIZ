"""The deployment keys of BLUEPRINT's Claude helper: `users`, `backends`, `key` and their rules at start (slice BP-S16c; D-1146, D-1152, D-1157, D-1300: the command line on a deployment that does not say `users: one` switches the helper off and says why, it no longer stops the start).

Each rule is shown to fail: the validator is run on small files the test writes, and on the real shipped files.
"""
from pathlib import Path

import pytest
import yaml

from app.blueprint.helper_access import (BACKEND_API, BACKEND_CLI, ApiKeyHolder, KeyringNotOffered, deployment_helper, key_holder, make_adapter,
                                         HelperPreferences)
from app.modules.app_features_validator import AppFeaturesValidator
from app.modules.renamed_keys import renamed_app_features_key_errors
from app.shared.helper_deployment import allowed_backends, backends_problem, effective_users, helper_off_reason, key_problem, users_problem

REPO = Path(__file__).resolve().parents[2]
V = AppFeaturesValidator()
MODEL = "claude-test-model"
FLAGS = {"blueprint_enabled": True, "blueprint_agent_enabled": True}


def _template(**block):
    base = {"flags": dict(FLAGS), "blueprint_agent": {"enabled": True, "model": MODEL, **block}}
    return base, "tmpl.yaml"


def _errors(deployment, flag_overrides=None, **block):
    template, path = _template(**block)
    return V.validate(template, path, flag_overrides=flag_overrides, deployment_config=deployment)


# --- the pure readers --------------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("value, ok", [("one", True), ("many", True), ("One", False), ("several", False), (None, False), (1, False), ([], False)])
def test_users_values(value, ok):
    assert (users_problem(value) == "") is ok


def test_a_missing_users_line_counts_as_many_and_a_wrong_value_counts_as_many_too():
    assert effective_users(None) == "many" and effective_users("one") == "one" and effective_users("several") == "many"


@pytest.mark.parametrize("value, ok", [
    ([BACKEND_CLI], True), ([BACKEND_API], True), ([BACKEND_API, BACKEND_CLI], True),
    ([], False), (None, False), ("claude_api", False), (["claude_apii"], False), (["disabled"], False), (["local"], False),
    ([BACKEND_API, BACKEND_API], False), ([1], False)])
def test_backends_values(value, ok):
    assert (backends_problem(value) == "") is ok


def test_allowed_backends_reads_the_list_and_nothing_else_and_a_bad_list_allows_none():
    assert allowed_backends({"backends": [BACKEND_CLI, BACKEND_API]}) == (BACKEND_CLI, BACKEND_API)
    assert allowed_backends({"backends": [BACKEND_API, BACKEND_CLI]}) == (BACKEND_CLI, BACKEND_API)      # always in the same order
    assert allowed_backends({"backend": BACKEND_API}) == ()                                              # the removed key allows nothing
    assert allowed_backends({}) == () == allowed_backends(None)
    assert allowed_backends({"backends": []}) == () and allowed_backends({"backends": None}) == ()


@pytest.mark.parametrize("value", [BACKEND_CLI, BACKEND_API, "disabled", "local", None])
def test_a_file_that_still_has_the_removed_key_backend_is_refused_and_told_the_new_key(value):
    errors = renamed_app_features_key_errors({"blueprint_agent": {"enabled": True, "model": MODEL, "backend": value}}, "old.yaml")
    assert len(errors) == 1, errors
    assert "blueprint_agent.backend" in errors[0].location and "old.yaml" in errors[0].location
    assert "backends" in errors[0].fix and "enabled: false" in errors[0].fix


def test_a_block_with_backends_and_no_old_key_is_not_refused():
    assert renamed_app_features_key_errors({"blueprint_agent": {"backends": [BACKEND_CLI]}}, "f.yaml") == []
    assert renamed_app_features_key_errors({"blueprint_agent": None}, "f.yaml") == []


@pytest.mark.parametrize("value, ok", [("deployment", True), ("Deployment", False), (True, False), (None, False)])
def test_key_values(value, ok):
    assert (key_problem(value) == "") is ok


# --- the rules at start ------------------------------------------------------------------------------------------------------------------------

def test_many_with_the_command_line_does_not_refuse_the_start_and_says_why_in_the_start_text(capsys):
    errors = _errors({"users": "many"}, backends=[BACKEND_CLI])
    assert errors == []                                                                       # D-1300: no longer fatal
    out = capsys.readouterr().out
    assert "The Claude helper is off" in out and "users: one" in out and "claude_api" in out


def test_a_missing_users_line_counts_as_many_the_helper_is_off_and_the_start_text_says_the_line_is_missing(capsys):
    assert _errors({}, backends=[BACKEND_API, BACKEND_CLI]) == []
    out = capsys.readouterr().out
    assert "The Claude helper is off" in out and "missing" in out


def test_the_reason_exists_for_many_and_missing_and_not_for_one_the_api_only_or_the_helper_off():
    cli = {"backends": [BACKEND_CLI]}
    assert helper_off_reason(cli, "many", True) and helper_off_reason(cli, None, True)
    assert helper_off_reason(cli, "one", True) == ""
    assert helper_off_reason({"backends": [BACKEND_API]}, "many", True) == ""
    assert helper_off_reason({"backends": [BACKEND_API]}, None, True) == ""
    assert helper_off_reason(cli, "many", False) == ""                                         # the helper flag is off: nothing is said
    assert helper_off_reason(None, "many", True) == ""
    assert helper_off_reason(cli, "several", True) == ""                                       # a wrong value is the validator's fatal refusal, not this case


def test_a_wrong_users_value_stays_fatal_with_the_command_line():
    assert len(_errors({"users": "several"}, backends=[BACKEND_CLI])) == 1


def _bootloader(tmp_path, monkeypatch, **deployment):
    from app.src.bootloader import Bootloader
    root = tmp_path / "data"
    locations = {}
    for key in ("data_analysis_recipes", "user_data", "gallery"):
        (root / key).mkdir(parents=True, exist_ok=True)
        locations[key] = str(root / key)
    dep = tmp_path / "dep.yaml"
    dep.write_text(yaml.safe_dump({"deployment_type": "filesystem", "locations": locations, **deployment}))
    monkeypatch.setenv("SPARMVET_DEPLOYMENT", str(dep))
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.chdir(REPO)
    return Bootloader(app_features="developer")


@pytest.mark.parametrize("deployment, off", [({}, True), ({"users": "many"}, True), ({"users": "one"}, False)])
def test_the_bootloader_switches_the_helper_off_for_the_run_unless_the_deployment_says_one(tmp_path, monkeypatch, deployment, off):
    boot = _bootloader(tmp_path, monkeypatch, **deployment)                                    # `developer` allows claude_cli with the helper on
    assert bool(boot.helper_off_reason) is off
    assert boot.is_enabled("blueprint_agent_enabled") is (not off)
    if off:
        assert "users: one" in boot.helper_off_reason


def test_the_bootloader_with_the_helper_flag_off_by_override_says_nothing(tmp_path, monkeypatch):
    boot = _bootloader(tmp_path, monkeypatch, app_features_override={"blueprint_agent_enabled": False})
    assert boot.helper_off_reason == "" and not boot.is_enabled("blueprint_agent_enabled")


def test_blueprint_shows_the_reason_where_the_helper_would_be():
    from types import SimpleNamespace
    from app.blueprint.helper_tab import HelperPanel
    boot = SimpleNamespace(helper_off_reason="set users: one", is_enabled=lambda flag: False)
    panel = HelperPanel.from_bootloader(boot)
    assert panel is not None and panel.deployment.reason == "set users: one"             # the Claude tab says why the helper is off (D-1390)
    quiet = SimpleNamespace(helper_off_reason="", is_enabled=lambda flag: False)
    assert HelperPanel.from_bootloader(quiet) is None                                      # flag off, nothing to say: no tab


def test_the_command_line_is_allowed_on_one():
    assert _errors({"users": "one"}, backends=[BACKEND_CLI]) == []
    assert _errors({"users": "one"}, backends=[BACKEND_CLI, BACKEND_API]) == []


def test_many_with_the_api_only_is_allowed():
    assert _errors({"users": "many"}, backends=[BACKEND_API]) == []


def test_an_unknown_value_of_users_is_refused_whatever_the_helper_says():
    errors = _errors({"users": "several"}, backends=[BACKEND_API])
    assert len(errors) == 1 and "users" in errors[0].problem
    template, path = _template()
    template["flags"]["blueprint_agent_enabled"] = False                                  # a wrong value is a wrong file, helper or not
    assert len(V.validate(template, path, deployment_config={"users": 2})) == 1


@pytest.mark.parametrize("backends", [[], None, "claude_api", ["claude_apii"], ["disabled"], [BACKEND_API, BACKEND_API]])
def test_a_bad_backends_line_is_refused(backends):
    errors = _errors({"users": "one"}, backends=backends)
    assert len(errors) == 1 and "backends" in errors[0].location


def test_a_bad_backends_line_is_refused_without_the_deployment_file_too():
    template, path = _template(backends=[])
    assert len(V.validate(template, path)) == 1


def test_a_bad_key_line_is_refused():
    errors = _errors({"users": "many"}, backends=[BACKEND_API], key="typed")
    assert len(errors) == 1 and "key" in errors[0].location


def test_key_deployment_is_allowed_on_many_and_on_one():
    assert _errors({"users": "many"}, backends=[BACKEND_API], key="deployment") == []
    assert _errors({"users": "one"}, backends=[BACKEND_API], key="deployment") == []


def test_key_deployment_without_the_api_backend_only_warns(capsys):
    assert _errors({"users": "one"}, backends=[BACKEND_CLI], key="deployment") == []
    assert "never used" in capsys.readouterr().out


def test_without_the_deployment_file_the_rules_that_need_it_are_skipped():
    template, path = _template(backends=[BACKEND_CLI])
    assert V.validate(template, path) == []                                                # a check of the file alone, as before


def test_an_app_features_override_that_turns_the_helper_on_brings_the_note_in_and_one_that_turns_it_off_takes_it_out(capsys):
    template, path = _template(backends=[BACKEND_CLI])
    template["flags"]["blueprint_agent_enabled"] = False
    V.validate(template, path, deployment_config={"users": "many"})
    assert "helper is off" not in capsys.readouterr().out
    V.validate(template, path, flag_overrides={"blueprint_agent_enabled": True}, deployment_config={"users": "many"})
    assert "helper is off" in capsys.readouterr().out
    template["flags"]["blueprint_agent_enabled"] = True
    V.validate(template, path, flag_overrides={"blueprint_agent_enabled": False}, deployment_config={"users": "many"})
    assert "helper is off" not in capsys.readouterr().out


def test_a_helper_switched_off_in_its_own_block_says_nothing_for_the_command_line_on_many(capsys):
    assert _errors({"users": "many"}, backends=[BACKEND_CLI], enabled=False) == []
    assert "helper is off" not in capsys.readouterr().out
    assert _errors({"users": "many"}, backends=[BACKEND_CLI], enabled=True) == []
    assert "helper is off" in capsys.readouterr().out


def test_server_passes_the_deployment_file_to_the_validator():
    import ast
    tree = ast.parse((REPO / "app" / "src" / "server.py").read_text(encoding="utf-8"))
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "validate_file"]
    assert calls, "server.py no longer calls validate_file"
    given = [k for c in calls for k in c.keywords if k.arg == "deployment_config"]
    assert given and "deployment_config" in ast.unparse(given[0].value), "the rules that need `users` would be skipped at start"


def test_a_file_without_the_new_keys_and_without_a_helper_block_validates_as_before():
    assert V.validate({"flags": {"blueprint_agent_enabled": False}}, "x.yaml", deployment_config={}) == []
    assert V.validate({"flags": {}}, "x.yaml", deployment_config={"users": "many"}) == []


# --- the real files ----------------------------------------------------------------------------------------------------------------------------

def _app_features_files():
    return sorted((REPO / "config" / "app_features").glob("*.yaml"))


@pytest.mark.parametrize("file", _app_features_files(), ids=lambda p: p.stem)
def test_every_shipped_app_features_file_validates_as_before_alone_and_with_a_deployment_for_one_user(file):
    assert V.validate_file(str(file)) == []
    assert V.validate_file(str(file), deployment_config={"users": "one"}) == []


def test_only_the_files_that_allow_the_command_line_need_users_one(capsys):
    said = []
    for f in _app_features_files():
        assert V.validate_file(str(f), deployment_config={}) == []                         # never refused any more (D-1300)
        if "helper is off" in capsys.readouterr().out:
            said.append(f.stem)
    assert said == ["developer"]                                                          # the only shipped file with the helper on and claude_cli


def test_the_demo_deployment_names_one_user():
    # D-1314: the demo is run by one person; a missing line would count as many (D-1300).
    demo = yaml.safe_load((REPO / "testing" / "deployments" / "202612_demo_deployment.yaml").read_text(encoding="utf-8")) or {}
    assert demo.get("users") == "one"


def _deployment_files():
    return sorted((REPO / "testing" / "deployments").glob("*.yaml")) + sorted((REPO / "config" / "deployment").glob("*/*.yaml"))


@pytest.mark.parametrize("file", _deployment_files(), ids=lambda p: f"{p.parent.name}/{p.name}")
def test_every_shipped_deployment_passes_the_helper_rules_with_its_own_app_features(file):
    deployment = yaml.safe_load(file.read_text(encoding="utf-8")) or {}
    name = deployment.get("default_app_features")
    if not name:
        pytest.skip("the app features are chosen at the launch")
    errors = V.validate_file(str(REPO / "config" / "app_features" / f"{name}.yaml"), flag_overrides=deployment.get("app_features_override") or {},
                             deployment_config=deployment)
    assert errors == [], [e.problem for e in errors]


# --- the helper's own side ---------------------------------------------------------------------------------------------------------------------

GOOD = {"enabled": True, "model": MODEL, "api_key_env": "MY_KEY"}


def test_the_command_line_is_never_allowed_on_many_at_the_helper_either():
    off = deployment_helper(True, dict(GOOD, backends=[BACKEND_CLI]), users="many")
    assert not off.enabled and "several users" in off.reason
    assert not deployment_helper(True, dict(GOOD, backend=BACKEND_CLI)).enabled              # a missing users line counts as many
    assert deployment_helper(True, dict(GOOD, backends=[BACKEND_CLI]), users="one").enabled


def test_backends_gives_the_list_and_many_with_the_api_is_on():
    got = deployment_helper(True, dict(GOOD, backends=[BACKEND_API, BACKEND_CLI]), users="one")
    assert got.backends == (BACKEND_CLI, BACKEND_API)
    assert deployment_helper(True, dict(GOOD, backends=[BACKEND_API]), users="many").backends == (BACKEND_API,)


@pytest.mark.parametrize("block, users, words", [
    (dict(GOOD, backends=[]), "one", "backends is empty"),
    (dict(GOOD, backends=["claude_apii"]), "one", "not an allowed backend"),
    (dict(GOOD, backends=[BACKEND_API], key="mine"), "one", "key:"),
    (dict(GOOD, backends=[BACKEND_API]), "several", "users:"),
])
def test_a_bad_key_turns_the_helper_off_with_the_plain_reason(block, users, words):
    got = deployment_helper(True, block, users=users)
    assert not got.enabled and words in got.reason and got.backends == ()


def test_the_keyring_is_offered_on_one_only_and_not_when_the_helper_is_off():
    class Keyring:
        def get_password(self, *a):
            return "remembered"
        set_password = delete_password = lambda self, *a: None

    one = deployment_helper(True, dict(GOOD, backends=[BACKEND_API]), users="one")
    many = deployment_helper(True, dict(GOOD, backends=[BACKEND_API]), users="many")
    missing = deployment_helper(True, dict(GOOD, backends=[BACKEND_API]))
    assert one.keyring_offered and not many.keyring_offered and not missing.keyring_offered
    assert not deployment_helper(False, GOOD, users="one").keyring_offered
    assert key_holder(one, keyring_module=Keyring(), environ={}).key() == "remembered"
    for deployment in (many, missing):
        holder = key_holder(deployment, keyring_module=Keyring(), environ={})
        assert holder.key() is None and holder.source() is None
        holder.type_key("sk-typed")
        with pytest.raises(KeyringNotOffered):
            holder.remember()
        with pytest.raises(KeyringNotOffered):
            holder.forget_remembered()


def test_the_deployment_key_is_used_only_when_the_deployment_says_key_deployment():
    environ = {"MY_KEY": "sk-deployment"}
    said = deployment_helper(True, dict(GOOD, backends=[BACKEND_API], key="deployment"), users="many")
    silent = deployment_helper(True, dict(GOOD, backends=[BACKEND_API]), users="many")
    assert said.deployment_variable == "MY_KEY" and silent.deployment_variable is None
    assert key_holder(said, environ=environ).key() == "sk-deployment" and key_holder(said, environ=environ).source() == "deployment"
    assert key_holder(silent, environ=environ).key() is None
    typed = key_holder(said, environ=environ)
    typed.type_key("sk-typed")
    assert typed.key() == "sk-typed"                                                         # the person's own key comes first
    assert deployment_helper(False, GOOD, users="one").deployment_variable is None


def test_the_two_levels_still_make_an_adapter_only_when_both_are_on_on_many_with_the_api():
    deployment = deployment_helper(True, dict(GOOD, backends=[BACKEND_API]), users="many")
    adapter = make_adapter(deployment, HelperPreferences(on=True), key_holder(deployment, environ={}), client_factory=lambda **k: object())
    assert adapter is not None


def test_the_sentence_of_the_helper_off_for_the_run_does_not_point_to_a_right_panel():
    """D-1390: the helper is the tab Claude of BLUEPRINT's centre; no sentence of the app sends the person to a 'right panel' for it."""
    from app.shared.helper_deployment import helper_off_reason
    reason = helper_off_reason({"backends": [BACKEND_CLI]}, None, True)
    assert reason and "right panel" not in reason.lower() and "right-hand" not in reason.lower()
    for name in ("app/blueprint/helper_tab.py", "app/shared/helper_deployment.py"):
        text = (REPO / name).read_text(encoding="utf-8").lower()
        assert "right panel" not in text and "right-hand panel" not in text, name
