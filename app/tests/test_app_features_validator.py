"""Unit tests for AppFeaturesValidator (25-B)."""
import pytest
from app.modules.app_features_validator import AppFeaturesValidator

V = AppFeaturesValidator()

_FULL_FEATURES = {
    "interactivity_enabled": True,
    "t3_sandbox_enabled": False,
    "gallery_enabled": False,
    "blueprint_enabled": False,
    "test_lab_enabled": False,
    "comparison_mode_enabled": False,
    "session_management_enabled": False,
    "import_helper_enabled": False,
    "export_enabled": True,
    "metadata_ingestion_enabled": False,
    "data_ingestion_enabled": False,
}


def _tmpl(overrides=None, ms_visible=True, ms_fixed=None, testing_mode=True, path="developer"):
    t = {
        "flags": {**_FULL_FEATURES, **(overrides or {})},
        "data_analysis_recipe_selector": {"visible": ms_visible},
        "testing_mode": testing_mode,
        # the right panel of HOME with its audit slot, as the shipped files have it (Rule 6c): the tests of the flags are not about the panel
        "workspaces": {"home": {"right_sidebar": {"visible": True, "panels": [{"type": "audit_stack"}]}}},
    }
    return t, path


# --- The id of an app features file is its file name; both hyphens and underscores are free (D-0481, D-0483) ---

def test_an_underscore_in_the_file_name_is_not_an_error():
    t, path = _tmpl(path="pipeline_exploration_advanced")
    assert V.validate(t, path) == []


def test_the_hyphen_in_the_file_name_is_not_an_error():
    t, path = _tmpl(path="pipeline-exploration-advanced")
    assert V.validate(t, path) == []


# --- Rule 3: missing flags produce warnings only (not errors) ---

def test_missing_flag_no_error(capsys):
    t = {
        "flags": {},  # all missing
        "data_analysis_recipe_selector": {"visible": True},
        "testing_mode": True,
    }
    errors = V.validate(t, "developer")
    assert errors == []
    captured = capsys.readouterr()
    assert "WARNING" in captured.out


# --- Rule 4 (removed, ADR-091): a hidden selector needs no data analysis recipe name in the app features file ---

def test_hidden_selector_is_fine_in_the_app_features_file():
    t, path = _tmpl(path="pipeline-static", ms_visible=False)
    errors = V.validate(t, path)
    assert errors == []


# --- validate_file: real template files ---

def test_validate_real_developer_app_features_file():
    errors = V.validate_file("config/app_features/developer.yaml")
    assert errors == [], f"developer errors: {errors}"


def test_validate_real_pipeline_static_app_features_file():
    # the app features file names no data analysis recipe (the deployment does) expected
    errors = V.validate_file("config/app_features/pipeline-static.yaml")
    assert errors == [], f"pipeline-static errors: {errors}"


def test_validate_real_qa_app_features_file():
    errors = V.validate_file("config/app_features/qa.yaml")
    assert errors == [], f"qa errors: {errors}"


def test_validate_missing_file():
    errors = V.validate_file("config/app_features/nonexistent.yaml")
    assert any("not found" in e.problem for e in errors)


# --- Rule 5: child flags must not be True when master gate is False ---

def test_child_true_master_false_warns_interactivity(capsys):
    """session_management_enabled=True with interactivity_enabled=False → warning (comparison is fatal since D-1535, Rule 6b)."""
    t, path = _tmpl(overrides={
        "interactivity_enabled": False,
        "session_management_enabled": True,
    })
    errors = V.validate(t, path)
    assert errors == [], "Rule 5 violation is a warning, not an error"
    captured = capsys.readouterr()
    assert "session_management_enabled" in captured.out
    assert "interactivity_enabled" in captured.out


def test_multiple_children_warn_when_master_false(capsys):
    """Child flag True with interactivity_enabled=False → warning."""
    t, path = _tmpl(overrides={
        "interactivity_enabled": False,
        "session_management_enabled": True,
    })
    V.validate(t, path)
    captured = capsys.readouterr()
    assert "session_management_enabled" in captured.out


def test_data_ingestion_true_import_helper_false_warns(capsys):
    """data_ingestion_enabled=True with import_helper_enabled=False → warning."""
    t, path = _tmpl(overrides={
        "import_helper_enabled": False,
        "data_ingestion_enabled": True,
    })
    errors = V.validate(t, path)
    assert errors == []
    captured = capsys.readouterr()
    assert "data_ingestion_enabled" in captured.out
    assert "import_helper_enabled" in captured.out


def test_no_cascade_warning_when_master_true(capsys):
    """No Rule 5 warning when master gate is True."""
    t, path = _tmpl(overrides={
        "interactivity_enabled": True,
        "comparison_mode_enabled": True,
        "session_management_enabled": True,
        "import_helper_enabled": True,
        "data_ingestion_enabled": True,
    })
    V.validate(t, path)
    captured = capsys.readouterr()
    # Should NOT contain cascade warnings
    assert "has no effect" not in captured.out


def test_child_false_master_false_no_warning(capsys):
    """No Rule 5 warning when child is already False (correct configuration)."""
    t, path = _tmpl(overrides={
        "interactivity_enabled": False,
        "comparison_mode_enabled": False,
        "session_management_enabled": False,
    })
    V.validate(t, path)
    captured = capsys.readouterr()
    assert "has no effect" not in captured.out


# --- Rule 6 (D-0018): the audit requires comparison, sessions and export; comparison requires the audit ---

_AUDIT_ON = {"t3_sandbox_enabled": True, "comparison_mode_enabled": True,
             "session_management_enabled": True, "export_enabled": True}


def test_audit_with_all_companions_is_valid():
    t, path = _tmpl(overrides=_AUDIT_ON)
    assert V.validate(t, path) == []


@pytest.mark.parametrize("missing", ["comparison_mode_enabled", "session_management_enabled", "export_enabled"])
def test_audit_without_a_companion_refuses_the_start(missing):
    t, path = _tmpl(overrides={**_AUDIT_ON, missing: False})
    errors = V.validate(t, path)
    assert len(errors) == 1
    e = errors[0]
    assert f"t3_sandbox_enabled is true but {missing} is false" in e.problem
    assert "requires comparison, sessions and export" in e.problem
    assert missing in e.fix and "t3_sandbox_enabled" in e.fix
    assert path in e.location


def test_comparison_without_audit_refuses_the_start():
    t, path = _tmpl(overrides={"comparison_mode_enabled": True})
    errors = V.validate(t, path)
    assert len(errors) == 1
    assert errors[0].problem == ("comparison_mode_enabled is true but t3_sandbox_enabled is false: "
                                 "comparison requires the audit")
    assert "t3_sandbox_enabled: true" in errors[0].fix and "comparison_mode_enabled: false" in errors[0].fix


def test_a_deployment_override_that_breaks_the_pair_is_refused():
    t, path = _tmpl(overrides=_AUDIT_ON)
    assert V.validate(t, path) == []
    errors = V.validate(t, path, flag_overrides={"comparison_mode_enabled": False})
    assert len(errors) == 1
    assert "app_features_override" in errors[0].location
    errors = V.validate(*_tmpl(), flag_overrides={"comparison_mode_enabled": True})
    assert len(errors) == 1 and "app_features_override" in errors[0].location


def test_a_deployment_override_that_repairs_the_pair_passes():
    t, path = _tmpl(overrides={"comparison_mode_enabled": True})
    assert V.validate(t, path, flag_overrides={"t3_sandbox_enabled": True,
                                               "session_management_enabled": True}) == []


def test_the_file_is_never_silently_rewritten():
    t, path = _tmpl(overrides={"comparison_mode_enabled": True})
    V.validate(t, path)
    assert t["flags"]["comparison_mode_enabled"] is True


def test_every_shipped_app_features_file_passes_the_pair_rule():
    from pathlib import Path
    for f in sorted(Path("config/app_features").glob("*.yaml")):
        assert V.validate_file(str(f)) == [], f.name


def test_the_simple_setup_has_no_comparison_and_no_audit():
    text = open("config/app_features/pipeline-exploration-simple.yaml").read()
    assert "\n  comparison_mode_enabled: false" in text and "\n  t3_sandbox_enabled: false" in text


# --- one thing said per flag: a fatal rule and the soft-cascade warning never both name the same flag (D-0018) ---

def test_interactivity_off_comparison_on_audit_off_prints_only_the_fatal_line(capsys):
    t, path = _tmpl(overrides={"interactivity_enabled": False, "comparison_mode_enabled": True})
    errors = V.validate(t, path)
    assert [e.problem for e in errors] == [
        "comparison_mode_enabled is true but interactivity_enabled is false: comparison needs interactivity"]
    out = capsys.readouterr().out
    assert "comparison_mode_enabled" not in out and "no effect" not in out, out


def test_interactivity_off_audit_on_comparison_off_prints_only_the_fatal_line_for_the_audit(capsys):
    t, path = _tmpl(overrides={"interactivity_enabled": False, "t3_sandbox_enabled": True, "comparison_mode_enabled": False,
                               "session_management_enabled": True})
    errors = V.validate(t, path)
    assert [e.problem for e in errors] == [
        "t3_sandbox_enabled is true but comparison_mode_enabled is false: the audit requires comparison, sessions and export"]
    out = capsys.readouterr().out
    assert "t3_sandbox_enabled" not in out
    # a flag no fatal rule names keeps its warning
    lines = [l for l in out.splitlines() if "no effect" in l]
    assert lines == ["[AppFeaturesValidator] WARNING: 'session_management_enabled=True' has no effect — "
                     "'interactivity_enabled=False' (bootloader cascade will suppress it at runtime). Fix the template."]


def test_a_file_with_interactivity_off_and_the_audit_on_is_refused_for_comparison_only(capsys):
    t, path = _tmpl(overrides={"interactivity_enabled": False, **_AUDIT_ON})
    errors = V.validate(t, path)
    assert [e.problem for e in errors] == [
        "comparison_mode_enabled is true but interactivity_enabled is false: comparison needs interactivity"]
    out = capsys.readouterr().out
    for flag in ("t3_sandbox_enabled", "session_management_enabled"):   # the soft cascade is unchanged for these
        assert f"'{flag}=True' has no effect" in out
    assert "'comparison_mode_enabled=True' has no effect" not in out


# --- Rule 6b (D-1535): comparison on while interactivity is off is refused, naming both flags and where the value came from ---

def test_comparison_without_interactivity_from_the_file_is_refused_with_one_line():
    t, path = _tmpl(overrides={"interactivity_enabled": False, "comparison_mode_enabled": True})
    errors = V.validate(t, path)
    assert len(errors) == 1
    e = errors[0]
    assert "comparison_mode_enabled" in e.problem and "interactivity_enabled" in e.problem
    assert "comparison_mode_enabled" in e.fix and "interactivity_enabled" in e.fix
    assert e.location == f"flags in {path}" and "app_features_override" not in e.location


def test_comparison_without_interactivity_from_the_override_names_the_override():
    t, path = _tmpl(overrides=_AUDIT_ON)
    assert V.validate(t, path) == []
    errors = V.validate(t, path, flag_overrides={"interactivity_enabled": False})
    assert len(errors) == 1
    assert "app_features_override of the deployment (interactivity_enabled)" in errors[0].location
    errors = V.validate(*_tmpl(overrides={"interactivity_enabled": False}), flag_overrides={"comparison_mode_enabled": True})
    assert len(errors) == 1 and "(comparison_mode_enabled)" in errors[0].location


def test_an_override_that_turns_comparison_off_repairs_it():
    t, path = _tmpl(overrides={"interactivity_enabled": False, "comparison_mode_enabled": True})
    assert V.validate(t, path, flag_overrides={"comparison_mode_enabled": False}) == []


def test_audit_and_comparison_on_without_interactivity_is_refused_because_of_comparison():
    t, path = _tmpl(overrides={"interactivity_enabled": False, **_AUDIT_ON})
    errors = V.validate(t, path)
    assert len(errors) == 1 and errors[0].related == ("comparison_mode_enabled", "interactivity_enabled")


def test_the_audit_without_interactivity_and_without_comparison_keeps_its_old_rule(capsys):
    """Unchanged by D-1535: Rule 6 names the audit; the soft cascade still warns for sessions."""
    t, path = _tmpl(overrides={"interactivity_enabled": False, "t3_sandbox_enabled": True})
    errors = V.validate(t, path)
    assert all("interactivity_enabled" not in e.problem for e in errors)


def test_the_message_reaches_the_start_check_through_validate_file(tmp_path):
    f = tmp_path / "x.yaml"
    f.write_text("flags:\n  interactivity_enabled: false\n  comparison_mode_enabled: true\n")
    errors = V.validate_file(str(f))
    assert any("comparison needs interactivity" in e.problem for e in errors)


def test_no_shipped_deployment_override_makes_comparison_without_interactivity():
    """D-1535: every shipped deployment file, read as written, leaves the pair of every shipped app features file valid."""
    import yaml
    from pathlib import Path
    files = [*Path("testing/deployments").glob("*.yaml"), *Path("config/deployment").rglob("*.yaml")]
    assert files
    for f in files:
        override = (yaml.safe_load(f.read_text(encoding="utf-8")) or {}).get("app_features_override") or {}
        if not override:
            continue
        for af in sorted(Path("config/app_features").glob("*.yaml")):
            problems = [e.problem for e in V.validate_file(str(af), flag_overrides=override) if "needs interactivity" in e.problem]
            assert problems == [], (f.name, af.name)


# --- Rule 6c (ADR-099 Consequences): the audit requires the audit_stack slot in the right panel of HOME (PROVISIONAL words) ---

def _without_the_slot(right_sidebar):
    t, path = _tmpl(overrides=_AUDIT_ON)
    if right_sidebar is None:
        del t["workspaces"]
    else:
        t["workspaces"]["home"]["right_sidebar"] = right_sidebar
    return t, path


@pytest.mark.parametrize("right_sidebar", [
    None,                                                        # no workspaces: the right panel is not shown by default
    {"visible": True, "panels": []},
    {"visible": True, "panels": [{"type": "data_analysis_recipe_info"}]},
    {"visible": True},
])
def test_the_audit_without_the_audit_slot_refuses_the_start_with_one_line(right_sidebar):
    t, path = _without_the_slot(right_sidebar)
    errors = V.validate(t, path)
    assert len(errors) == 1
    e = errors[0]
    assert "t3_sandbox_enabled" in e.problem and "audit_stack" in e.problem and "no audit step could be added" in e.problem
    assert "audit_stack" in e.fix and "t3_sandbox_enabled: false" in e.fix
    assert path in e.location and e.related == ("t3_sandbox_enabled", "audit_stack")
    assert e.reference == ""      # no page of the project that the person does not have is named


def test_the_audit_with_the_slot_in_a_panel_that_is_not_shown_is_refused_and_says_so():
    errors = V.validate(*_without_the_slot({"visible": False, "panels": [{"type": "audit_stack"}]}))
    assert len(errors) == 1 and "not shown" in errors[0].problem


def test_without_the_audit_the_slot_is_not_needed():
    t, path = _tmpl()
    del t["workspaces"]
    assert V.validate(t, path) == []


def test_with_interactivity_off_only_the_older_line_speaks():
    """One thing said per flag: with interactivity off the audit is off at run time; the comparison line is the one that speaks (Rule 6b)."""
    t, path = _without_the_slot(None)
    t["flags"]["interactivity_enabled"] = False
    assert [e.problem for e in V.validate(t, path)] == [
        "comparison_mode_enabled is true but interactivity_enabled is false: comparison needs interactivity"]


def test_an_override_that_turns_the_audit_on_names_the_override_when_the_slot_is_missing():
    t, path = _tmpl()
    del t["workspaces"]
    errors = V.validate(t, path, flag_overrides={**{k: v for k, v in _AUDIT_ON.items()}})
    assert len(errors) == 1 and "app_features_override of the deployment (t3_sandbox_enabled)" in errors[0].location


def test_the_slot_name_is_the_one_of_the_registry_and_is_gated_by_the_audit_flag():
    from app.modules.app_features_validator import AUDIT_SLOT
    from app.modules.sidebar_registry import PANEL_REGISTRY
    assert PANEL_REGISTRY[AUDIT_SLOT]["gate_flag"] == "t3_sandbox_enabled"


def test_every_shipped_file_with_the_audit_on_has_the_slot():
    from pathlib import Path
    import yaml
    seen = 0
    for f in sorted(Path("config/app_features").glob("*.yaml")):
        assert V.validate_file(str(f)) == [], f.name
        seen += bool(yaml.safe_load(f.read_text().replace("!include", "")).get("flags", {}).get("t3_sandbox_enabled"))
    assert seen >= 3, "the shipped files with the audit on were checked"


# --- Rule 9 (D-1880): whoever may upload data may also upload metadata --------------------------------------------------------------------------------------

_DATA_ONLY = {"import_helper_enabled": True, "data_ingestion_enabled": True, "metadata_ingestion_enabled": False}
_BOTH_UPLOADS = {**_DATA_ONLY, "metadata_ingestion_enabled": True}


def test_data_upload_without_metadata_upload_refuses_the_start():
    t, path = _tmpl(overrides=_DATA_ONLY)
    errors = V.validate(t, path)
    assert len(errors) == 1
    assert "data_ingestion_enabled" in errors[0].problem and "metadata_ingestion_enabled" in errors[0].problem
    assert errors[0].location == f"flags in {path}"


@pytest.mark.parametrize("flags", [_BOTH_UPLOADS, {**_BOTH_UPLOADS, "data_ingestion_enabled": False},           # metadata alone stays allowed
                                   {**_DATA_ONLY, "import_helper_enabled": False},                             # nobody may upload data: the flag is ignored
                                   {**_DATA_ONLY, "data_ingestion_enabled": False}])
def test_the_other_upload_setups_start(flags):
    assert V.validate(*_tmpl(overrides=flags)) == []


@pytest.mark.parametrize("override", [{"metadata_ingestion_enabled": False}, {"data_ingestion_enabled": True}, {"import_helper_enabled": True}])
def test_an_override_that_makes_the_refused_setup_is_refused_and_named(override):
    start = {"metadata_ingestion_enabled": _BOTH_UPLOADS, "data_ingestion_enabled": {**_DATA_ONLY, "data_ingestion_enabled": False},
             "import_helper_enabled": {**_DATA_ONLY, "import_helper_enabled": False}}[next(iter(override))]
    errors = V.validate(*_tmpl(overrides=start), flag_overrides=override)
    assert len(errors) == 1 and "app_features_override" in errors[0].location
    assert next(iter(override)) in errors[0].location


@pytest.mark.parametrize("override", [{"metadata_ingestion_enabled": True}, {"data_ingestion_enabled": False}])
def test_an_override_that_repairs_the_refused_setup_passes(override):
    assert V.validate(*_tmpl(overrides=_DATA_ONLY), flag_overrides=override) == []


def test_the_shipped_app_features_files_never_have_data_upload_without_metadata_upload():
    from pathlib import Path
    root = Path(__file__).resolve().parents[2]
    files = [*sorted((root / "config" / "app_features").glob("*.yaml")), root / "release" / "app_features_release.yaml"]
    assert len(files) > 5
    for file in files:
        assert not [e for e in V.validate_file(str(file)) if "data_ingestion_enabled" in e.problem], file
