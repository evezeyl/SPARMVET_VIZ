"""Edges of `utils.path_expansion`: every path key, what is left alone, and the wording of the error."""
import pytest

from utils.path_expansion import PATH_KEYS, expand_deployment_paths, expand_path


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.setenv("HOME", "/home/anna")
    monkeypatch.setenv("SPV_A", "alpha")
    for name in ("SPV_NOPE", "SPV_NOPE2"):
        monkeypatch.delenv(name, raising=False)


def test_the_path_keys_are_exactly_the_five_documented():
    assert PATH_KEYS == (("project_root", None), ("locations", "*"), ("irida", "local_cache"),
                         ("runtime", "python_interpreter"), ("branding", "theme_css"))


def test_empty_text_gives_empty_text_and_nothing_missing():
    assert expand_path("") == ("", [])


def test_a_lone_tilde_is_the_home_folder():
    assert expand_path("~") == ("/home/anna", [])


def test_tilde_not_at_the_start_is_kept():
    assert expand_path("data/~x") == ("data/~x", [])


def test_both_forms_of_a_variable_with_text_around():
    assert expand_path("${SPV_A}_x/$SPV_A.y") == ("alpha_x/alpha.y", [])


def test_each_unset_variable_is_named_in_order_of_the_text():
    new, missing = expand_path("/a/${SPV_NOPE}/b/$SPV_NOPE2")
    assert new == "/a/${SPV_NOPE}/b/$SPV_NOPE2"
    assert missing == ["SPV_NOPE", "SPV_NOPE2"]


def test_an_unclosed_brace_is_reported_not_swallowed():
    new, missing = expand_path("/a/${SPV_NOPE")
    assert new == "/a/${SPV_NOPE"
    assert missing == ["SPV_NOPE"]


def test_an_empty_reference_is_reported_as_written():
    new, missing = expand_path("/a/${}/b")
    assert new == "/a/${}/b"
    assert missing == ["${}"]


@pytest.mark.parametrize("top, sub", [("irida", "local_cache"), ("runtime", "python_interpreter"), ("branding", "theme_css")])
def test_each_sub_key_is_expanded_and_its_sibling_is_not(top, sub):
    cfg = {top: {sub: "~/x", "other": "~/y"}}
    assert expand_deployment_paths(cfg, "d.yaml") == []
    assert cfg[top][sub] == "/home/anna/x"
    assert cfg[top]["other"] == "~/y"


def test_project_root_is_expanded():
    cfg = {"project_root": "$SPV_A/p"}
    assert expand_deployment_paths(cfg, "d.yaml") == []
    assert cfg == {"project_root": "alpha/p"}


def test_every_location_is_expanded():
    cfg = {"locations": {"a": "~/1", "b": "~/2", "c": "plain"}}
    assert expand_deployment_paths(cfg, "d.yaml") == []
    assert cfg["locations"] == {"a": "/home/anna/1", "b": "/home/anna/2", "c": "plain"}


def test_values_that_are_not_text_are_left_alone():
    cfg = {"project_root": None, "locations": {"n": 5, "l": ["~/x"], "t": True}, "irida": {"local_cache": 7}}
    before = {"project_root": None, "locations": {"n": 5, "l": ["~/x"], "t": True}, "irida": {"local_cache": 7}}
    assert expand_deployment_paths(cfg, "d.yaml") == []
    assert cfg == before


def test_a_section_that_is_not_a_mapping_or_is_absent_gives_no_error():
    cfg = {"locations": "~/x", "irida": None, "runtime": ["~/y"]}
    assert expand_deployment_paths(cfg, "d.yaml") == []
    assert cfg == {"locations": "~/x", "irida": None, "runtime": ["~/y"]}
    assert expand_deployment_paths({}, "d.yaml") == []
    assert expand_deployment_paths({"locations": {}}, "d.yaml") == []


def test_the_error_names_variables_once_sorted_and_says_where():
    cfg = {"project_root": "$SPV_NOPE2/$SPV_NOPE/$SPV_NOPE2"}
    errors = expand_deployment_paths(cfg, "my.yaml")
    assert len(errors) == 1
    assert "project_root" in errors[0].problem and "SPV_NOPE, SPV_NOPE2" in errors[0].problem and errors[0].problem.count("SPV_NOPE2") == 1
    assert errors[0].location == "project_root in my.yaml"
    assert errors[0].component == "Bootloader" and errors[0].who == "operator"
    assert cfg["project_root"] == "$SPV_NOPE2/$SPV_NOPE/$SPV_NOPE2"


def test_one_error_per_bad_value_and_good_values_next_to_them_are_still_expanded():
    cfg = {"locations": {"bad1": "${SPV_NOPE}", "good": "~/g", "bad2": "${SPV_NOPE2}"}}
    errors = expand_deployment_paths(cfg, "d.yaml")
    assert [e.location for e in errors] == ["locations.bad1 in d.yaml", "locations.bad2 in d.yaml"]
    assert cfg["locations"]["good"] == "/home/anna/g"


def test_a_value_with_a_home_and_an_unset_variable_is_left_exactly_as_written():
    cfg = {"project_root": "~/${SPV_NOPE}/p"}
    errors = expand_deployment_paths(cfg, "d.yaml")
    assert len(errors) == 1
    assert cfg["project_root"] == "~/${SPV_NOPE}/p"
