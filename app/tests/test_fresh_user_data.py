"""The helper that gives a test its own `user_data` (TEST-ISOLATION-SHARED-FOLDERS).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_fresh_user_data.py -q
"""
from pathlib import Path

import pytest
import yaml

from app.tests.fresh_user_data import REPO, with_fresh_user_data

SHIPPED = ["testing/deployments/local.yaml", "testing/deployments/pipeline_test.yaml",
           "testing/deployments/demo-vetinst.yaml", "testing/deployments/web-demo.yaml"]


@pytest.mark.parametrize("deployment", SHIPPED)
def test_user_data_is_a_fresh_folder_and_the_rest_of_the_file_is_kept(deployment, tmp_path):
    staged = yaml.safe_load(Path(with_fresh_user_data(deployment, tmp_path)).read_text())
    shipped = yaml.safe_load((REPO / deployment).read_text())
    user = Path(staged["locations"]["user_data"])
    assert user.is_absolute() and tmp_path in user.parents
    assert user.resolve() != (REPO / shipped["locations"]["user_data"]).resolve()
    staged["locations"].pop("user_data")
    shipped["locations"].pop("user_data")
    assert staged == shipped, "only user_data may differ from the shipped file"


def test_two_calls_with_two_folders_do_not_share_user_data(tmp_path):
    a = yaml.safe_load(Path(with_fresh_user_data(SHIPPED[0], tmp_path / "a")).read_text())["locations"]["user_data"]
    b = yaml.safe_load(Path(with_fresh_user_data(SHIPPED[0], tmp_path / "b")).read_text())["locations"]["user_data"]
    assert a != b


ALL_DEPLOYMENTS = sorted(str(p.relative_to(REPO)) for p in (REPO / "testing" / "deployments").glob("*.yaml"))
BROWSER_FILES = ["test_every_app_features_starts", "test_shiny_deployment_branding"]


@pytest.mark.parametrize("deployment", ALL_DEPLOYMENTS)
def test_the_copy_keeps_every_other_relative_path_valid_and_only_user_data_is_not_shared(deployment, tmp_path):
    """The copy lives outside the repository, so a relative path in it is read from the app's working directory (the repository): every path of the file other than
    `user_data` must exist there, and `user_data` must be a fresh folder (not the shipped, shared one)."""
    shipped = yaml.safe_load((REPO / deployment).read_text())
    staged = yaml.safe_load(Path(with_fresh_user_data(deployment, tmp_path)).read_text())
    assert tmp_path in Path(staged["locations"]["user_data"]).parents
    for key, value in staged["locations"].items():
        if key != "user_data":
            assert (REPO / value).exists(), (deployment, key, value)
    branding = staged.get("branding", {})
    for key in ("theme_css",):
        if branding.get(key):
            assert (REPO / branding[key]).is_file(), (deployment, key)
    if branding.get("banner", {}).get("logo_url"):
        assert (REPO / branding["banner"]["logo_url"]).is_file(), deployment
    assert shipped["locations"]["user_data"] != staged["locations"]["user_data"]


@pytest.mark.parametrize("name", BROWSER_FILES)
def test_the_deployment_a_browser_file_hands_to_the_app_is_a_fresh_copy(name):
    """Not a grep: the module is parsed and every value given to SPARMVET_DEPLOYMENT is a call of the helper (a shipped path handed over as it is would share user_data)."""
    import ast
    tree = ast.parse((REPO / "app" / "tests" / f"{name}.py").read_text())
    values = [kw.value for n in ast.walk(tree) if isinstance(n, ast.Call) for kw in n.keywords if kw.arg == "SPARMVET_DEPLOYMENT"]
    assert values, f"{name} no longer sets SPARMVET_DEPLOYMENT: the guard does not look at anything"
    for v in values:
        assert isinstance(v, ast.Call) and getattr(v.func, "id", "") == "with_fresh_user_data", ast.unparse(v)


def test_the_gallery_file_builds_its_deployment_from_the_helper_copy():
    """`test_shiny_gallery_left_out` rewrites only the gallery line of the helper's copy and hands that file over (so it is not a direct call in its keyword)."""
    source = (REPO / "app" / "tests" / "test_shiny_gallery_left_out.py").read_text()
    assert 'with_fresh_user_data("testing/deployments/local.yaml"' in source
    assert "SPARMVET_DEPLOYMENT=str(dep_file)" in source and "dep_file.write_text(deployment)" in source


STRICT_FILES = ["test_shipped_deployments", "test_deployment_branding", "test_agent_adapter_at_startup", "test_recipe_default_data"]


def _deployment_values(name):
    """Every expression given to SPARMVET_DEPLOYMENT in the module: `SPARMVET_DEPLOYMENT=x` or `setenv("SPARMVET_DEPLOYMENT", x)`."""
    import ast
    tree = ast.parse((REPO / "app" / "tests" / f"{name}.py").read_text())
    values = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Call):
            values += [kw.value for kw in n.keywords if kw.arg == "SPARMVET_DEPLOYMENT"]
            if len(n.args) == 2 and isinstance(n.args[0], ast.Constant) and n.args[0].value == "SPARMVET_DEPLOYMENT":
                values.append(n.args[1])
    return values


@pytest.mark.parametrize("name", STRICT_FILES)
def test_a_headless_file_that_boots_a_shipped_deployment_hands_over_a_fresh_copy(name):
    """The shipped files save into USER_DIRECTORY/ (Eve's own folder): a Bootloader started on one as it is creates and sweeps folders there."""
    import ast
    values = _deployment_values(name)
    assert values, f"{name} no longer sets SPARMVET_DEPLOYMENT: the guard does not look at anything"
    for v in values:
        assert isinstance(v, ast.Call) and getattr(v.func, "id", "") == "with_fresh_user_data", ast.unparse(v)


def test_the_names_pass_file_never_hands_a_shipped_deployment_over_as_it_is():
    import ast
    values = _deployment_values("test_names_pass")
    assert values
    for v in values:   # a copy of the helper, or a deployment the test wrote itself; never a path under testing/deployments handed over as it is
        assert (isinstance(v, ast.Call) and getattr(v.func, "id", "") == "with_fresh_user_data") or "testing/deployments" not in ast.unparse(v), ast.unparse(v)


def test_no_users_line_with_the_developer_features_starts_with_the_helper_off(capsys):
    """D-1300: a deployment with no `users` line and the developer features is not refused; the validator warns, and the Bootloader switches the helper off with its reason."""
    import yaml

    from app.modules.app_features_validator import AppFeaturesValidator
    from app.shared.helper_deployment import helper_off_reason
    from app.tests.yaml_reading import read_yaml

    config = yaml.safe_load((REPO / "testing/deployments/pipeline_test.yaml").read_text(encoding="utf-8"))
    assert "users" not in config
    features = read_yaml(REPO / "config/app_features/developer.yaml")
    assert AppFeaturesValidator().validate_file("config/app_features/developer.yaml", flag_overrides=config.get("app_features_override"), deployment_config=config) == []
    out = capsys.readouterr().out
    assert out.count("[AppFeaturesValidator] WARNING") >= 1 and "users line is missing" in out
    assert helper_off_reason(features.get("blueprint_agent"), config.get("users"), True)
