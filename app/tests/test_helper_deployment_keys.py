"""The deployment keys of BLUEPRINT's Claude helper: `users`, `backends`, `key` and their rules at start (slice BP-S16c; D-1146, D-1152, D-1157).

Each rule is shown to fail: the validator is run on small files the test writes, and on the real shipped files.
"""
from pathlib import Path

import pytest
import yaml

from app.blueprint.helper_access import (BACKEND_API, BACKEND_CLI, ApiKeyHolder, KeyringNotOffered, deployment_helper, key_holder, make_adapter,
                                         HelperPreferences)
from app.modules.app_features_validator import AppFeaturesValidator
from app.shared.helper_deployment import allowed_backends, backends_problem, effective_users, key_problem, users_problem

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


def test_allowed_backends_reads_the_list_or_the_older_key_and_a_bad_list_allows_none():
    assert allowed_backends({"backends": [BACKEND_CLI, BACKEND_API]}) == (BACKEND_CLI, BACKEND_API)
    assert allowed_backends({"backends": [BACKEND_API, BACKEND_CLI]}) == (BACKEND_CLI, BACKEND_API)      # always in the same order
    assert allowed_backends({"backend": BACKEND_API}) == (BACKEND_API,)
    assert allowed_backends({"backend": "disabled"}) == () and allowed_backends({"backend": "local"}) == () and allowed_backends({}) == () == allowed_backends(None)
    assert allowed_backends({"backends": []}) == () and allowed_backends({"backends": None}) == ()
    assert allowed_backends({"backends": [BACKEND_API], "backend": BACKEND_CLI}) == (BACKEND_API,)      # the list wins


@pytest.mark.parametrize("value, ok", [("deployment", True), ("Deployment", False), (True, False), (None, False)])
def test_key_values(value, ok):
    assert (key_problem(value) == "") is ok


# --- the rules at start ------------------------------------------------------------------------------------------------------------------------

def test_many_with_the_command_line_is_refused_at_start_with_a_plain_message():
    errors = _errors({"users": "many"}, backends=[BACKEND_CLI])
    assert len(errors) == 1
    text = errors[0].problem + errors[0].fix
    assert "claude_cli" in text and "users: one" in text and errors[0].who == "operator"


def test_a_missing_users_line_counts_as_many_and_is_refused_with_the_command_line():
    errors = _errors({}, backends=[BACKEND_API, BACKEND_CLI])
    assert len(errors) == 1 and "missing" in errors[0].location


def test_the_older_key_backend_is_judged_the_same_way():
    assert len(_errors({"users": "many"}, backend=BACKEND_CLI)) == 1
    assert _errors({"users": "many"}, backend=BACKEND_API) == []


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


def test_an_app_features_override_that_turns_the_helper_on_brings_the_rule_in_and_one_that_turns_it_off_takes_it_out():
    template, path = _template(backends=[BACKEND_CLI])
    template["flags"]["blueprint_agent_enabled"] = False
    assert V.validate(template, path, deployment_config={"users": "many"}) == []
    assert len(V.validate(template, path, flag_overrides={"blueprint_agent_enabled": True}, deployment_config={"users": "many"})) == 1
    template["flags"]["blueprint_agent_enabled"] = True
    assert V.validate(template, path, flag_overrides={"blueprint_agent_enabled": False}, deployment_config={"users": "many"}) == []


def test_a_helper_switched_off_in_its_own_block_is_not_refused_for_the_command_line_on_many():
    assert _errors({"users": "many"}, backends=[BACKEND_CLI], enabled=False) == []
    assert len(_errors({"users": "many"}, backends=[BACKEND_CLI], enabled=True)) == 1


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


def test_only_the_files_that_allow_the_command_line_need_users_one():
    refused = [f.stem for f in _app_features_files() if V.validate_file(str(f), deployment_config={})]
    assert refused == ["developer"]                                                          # the only shipped file with the helper on and claude_cli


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
