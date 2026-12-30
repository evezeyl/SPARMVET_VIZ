"""The comments beside each flag in config/app_features/*.yaml and config/deployment/templates/deployment_template.yaml say what the flag requires
(question 331). They are generated from the tables of AppFeaturesValidator (`flag_comment_lines`, `deployment_comment_block`) and these tests check that the
files equal the generated text, that every rule of the validator is enforced as the table says, and that a comment never changes a value."""
import contextlib
import importlib.util
import io
import itertools
import re
from pathlib import Path

import pytest
import yaml
from shiny import reactive

from app.modules import app_features_validator as av
from app.modules.app_features_validator import AppFeaturesValidator, flag_comment_lines, flag_requirements, deployment_comment_block

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("flag_comments_script", ROOT / "assets" / "scripts" / "flag_comments.py")
SCRIPT = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(SCRIPT)
FILES = sorted((ROOT / "config" / "app_features").glob("*.yaml"))
DEPLOYMENT = ROOT / "config" / "deployment" / "templates" / "deployment_template.yaml"
MARK = "  # rule, if "
V = AppFeaturesValidator()


def _flag_lines(text: str):
    """(index, flag) of every flag line of the `flags:` block."""
    lines, out, inside = text.split("\n"), [], False
    for i, line in enumerate(lines):
        if line.startswith("flags:"):
            inside = True
        elif line and not line.startswith((" ", "#")):
            inside = False
        m = re.match(r"^  (\w+):", line)
        if inside and m:
            out.append((i, m.group(1)))
    return lines, out


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.name)
def test_comments_above_each_flag_equal_the_generated_ones(path):
    text = path.read_text(encoding="utf-8")
    assert "  # rule, if " in text, "no rule comment at all"
    assert SCRIPT.rewrite_app_features(text) == text, f"{path.name}: run assets/scripts/flag_comments.py --apply"
    lines, flags = _flag_lines(text)
    for i, flag in flags:   # the same check from the other side: the lines directly above a flag are its generated ones
        expected = ["  # " + t for t in flag_comment_lines(flag)]
        assert lines[i - len(expected):i] == expected, f"{path.name}: the lines above {flag} must be {expected}"


def test_deployment_template_holds_the_generated_block():
    text = DEPLOYMENT.read_text(encoding="utf-8")
    assert SCRIPT.rewrite_deployment(text) == text, "run assets/scripts/flag_comments.py --apply"
    assert "\n".join(deployment_comment_block()) in text
    yaml.safe_load(text)


def test_the_script_checks_applies_and_exits_with_the_code(tmp_path):
    for rel in ("config/app_features", "config/deployment/templates"):
        (tmp_path / rel).mkdir(parents=True)
    for p in FILES:
        (tmp_path / "config/app_features" / p.name).write_text(p.read_text(encoding="utf-8"), encoding="utf-8")
    (tmp_path / SCRIPT.DEPLOYMENT_REL).write_text(DEPLOYMENT.read_text(encoding="utf-8"), encoding="utf-8")
    assert SCRIPT.main(["--check", "--root", str(tmp_path)]) == 0
    broken = tmp_path / "config/app_features/qa.yaml"
    broken.write_text(re.sub(r"  # rule, if on: no effect unless export_enabled[^\n]*", "  # rule, if on: stale", broken.read_text(encoding="utf-8"), count=1), encoding="utf-8")
    assert SCRIPT.main(["--check", "--root", str(tmp_path)]) == 1
    assert SCRIPT.main(["--apply", "--root", str(tmp_path)]) == 0
    assert SCRIPT.main(["--check", "--root", str(tmp_path)]) == 0
    assert broken.read_text(encoding="utf-8") == (ROOT / "config/app_features/qa.yaml").read_text(encoding="utf-8")


@pytest.mark.parametrize("path", FILES + [DEPLOYMENT], ids=lambda p: p.name)
def test_the_comments_change_no_value(path):
    text = path.read_text(encoding="utf-8")
    stripped = "\n".join(l for l in text.split("\n") if "rule, if " not in l)
    class L(yaml.SafeLoader):
        pass
    L.add_constructor("!include", lambda loader, node: loader.construct_scalar(node))
    assert yaml.load(text, Loader=L) == yaml.load(stripped, Loader=L)


def _all_on():
    flags = {f: True for f in av._REQUIRED_FLAGS}
    flags["export_enabled"] = True
    return flags


def _template(flags):
    return {"flags": flags, "workspaces": {"home": {"right_sidebar": {"visible": True, "panels": [{"type": av.AUDIT_SLOT}]}}}}


@pytest.mark.parametrize("flag,needs,kind", flag_requirements())
def test_every_requirement_of_the_table_is_enforced(flag, needs, kind, capsys):
    flags = _all_on()
    flags[needs] = False
    errors = V.validate(_template(flags), "x.yaml")
    said = " ".join(e.problem for e in errors) + capsys.readouterr().out
    assert flag in said and needs in said, f"{flag} on with {needs} off: nothing named both ({kind})"
    if kind == "fatal":
        assert any(flag in e.problem + " ".join(e.related) and needs in e.problem + " ".join(e.related) for e in errors)


def test_a_flag_that_nothing_enforces_is_not_in_the_table(capsys):
    """Every flag the table names must be a flag the validator knows."""
    names = {f for f, _, _ in flag_requirements()} | {n for _, n, _ in flag_requirements()}
    assert names <= set(av._REQUIRED_FLAGS)


def test_audit_slot_requirement_is_enforced():
    t = _template(_all_on())
    t["workspaces"]["home"]["right_sidebar"]["panels"] = []
    assert any(av.AUDIT_SLOT in e.problem for e in V.validate(t, "x.yaml"))
    assert any(av.AUDIT_SLOT in line for line in flag_comment_lines("t3_sandbox_enabled"))


def test_helper_needs_users_one_requirement_is_enforced(capsys):
    t = _template(_all_on())
    t["blueprint_agent"] = {"backends": ["claude_cli"]}
    V.validate(t, "x.yaml", deployment_config={})
    assert "users: one" in capsys.readouterr().out
    assert any("users: one" in line for line in flag_comment_lines("blueprint_agent_enabled"))


# --- both directions: what the validator and the Bootloader raise is what the table says, and the reverse ---

_TEN = ["interactivity_enabled", "t3_sandbox_enabled", "comparison_mode_enabled", "session_management_enabled", "export_enabled",
        "import_helper_enabled", "data_ingestion_enabled", "blueprint_enabled", "data_analysis_recipe_edit_enabled", "blueprint_agent_enabled"]
_NAME = re.compile(r"\b[a-z_0-9]+_enabled\b")


def _run(flags, slot=True):
    t = _template({**_all_on(), **flags})
    if not slot:
        t["workspaces"]["home"]["right_sidebar"]["panels"] = []
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        errors = V.validate(t, "x.yaml")
    return errors, [l for l in buf.getvalue().split("\n") if "WARNING" in l]


def test_every_problem_the_validator_raises_is_in_the_table_and_the_reverse():
    table = flag_requirements()
    fatal = {frozenset((f, n)) for f, n, k in table if k == "fatal"}
    ignored = {(f, n) for f, n, k in table if k == "ignored"}
    for bits in itertools.product([False, True], repeat=len(_TEN)):
        flags = dict(zip(_TEN, bits))
        errors, warnings = _run(flags)
        for e in errors:
            names = frozenset(_NAME.findall(e.problem))
            assert names in fatal, f"{flags}: a fatal problem the table does not name: {e.problem}"
        for w in warnings:
            m = re.search(r"'(\w+)=True' has no effect — '(\w+)=False'", w)
            if m:
                assert (m.group(1), m.group(2)) in ignored, f"{flags}: {w}"
        said = " ".join(e.problem for e in errors)
        for f, n, k in table:
            if k != "fatal" or not (flags[f] and not flags[n]):
                continue
            if (f, n) == ("comparison_mode_enabled", "t3_sandbox_enabled") and not flags["interactivity_enabled"]:
                assert "comparison_mode_enabled is true but interactivity_enabled is false" in said   # one thing said per flag
            else:
                assert any(f in e.problem and n in e.problem for e in errors), f"{flags}: {f} needs {n}, nothing said"
        for f, n in ignored:
            if flags[f] and not flags[n] and f not in said:
                assert any(f"'{f}=True' has no effect" in w for w in warnings), f"{flags}: {f} ignored without {n}, no warning"


def test_the_extra_clauses_rest_on_code():
    # Rule 6c: the audit slot is required exactly when the audit and interactivity are on
    for flags, slot, raised in (({}, True, False), ({}, False, True), ({"interactivity_enabled": False, "comparison_mode_enabled": False,
                                                                         "t3_sandbox_enabled": True}, False, False)):
        errors, _ = _run(flags, slot=slot)
        assert any(av.AUDIT_SLOT in e.problem for e in errors) is raised, (flags, slot)
    assert any(av.AUDIT_SLOT in c for c in av._EXTRA_ON_CLAUSES["t3_sandbox_enabled"])
    # Rule 8: with the helper on and the command line allowed, `users: one` is the difference between a warning and none
    for users, warned in (("one", False), ("many", True), (None, True)):
        t = _template(_all_on())
        t["blueprint_agent"] = {"backends": ["claude_cli"]}
        dep = {} if users is None else {"users": users}
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            V.validate(t, "x.yaml", deployment_config=dep)
        assert ("users: one" in buf.getvalue()) is warned, users
    assert "users: one" in " ".join(av._EXTRA_ON_CLAUSES["blueprint_agent_enabled"])


def test_the_bootloader_switches_off_exactly_the_ignored_pairs(tmp_path, capsys):
    from app.src.bootloader import Bootloader
    ignored = av.ignored_requirements()
    for bits in itertools.product([False, True], repeat=5):
        f = dict(zip(["interactivity_enabled", "t3_sandbox_enabled", "session_management_enabled", "import_helper_enabled", "data_ingestion_enabled"], bits))
        p = tmp_path / "x.yaml"
        p.write_text(yaml.safe_dump({"flags": f}), encoding="utf-8")
        b = Bootloader.__new__(Bootloader)
        b.app_features_path = p
        got = b._load_app_features_config()["flags"]
        for child, master in ignored:
            assert got[child] == (f[child] and f[master]), (f, child)
        for flag in set(f) - {c for c, _ in ignored}:
            assert got[flag] == f[flag], (f, flag)
    capsys.readouterr()


# --- the "no effect" kind: the control exists only inside the panel that its flag gates ---

def test_the_session_zip_control_is_not_created_without_the_session_panel(monkeypatch, tmp_path):
    from app.tests.test_import_switch import _session_world
    for enabled, present in (({"session_management_enabled", "session_zip_import_enabled"}, True),
                             ({"session_zip_import_enabled"}, False), ({"session_management_enabled"}, False)):
        _, _, _, found, _ = _session_world(monkeypatch, tmp_path, enabled=enabled)
        if "session_management_enabled" not in enabled:
            assert "session_management_ui" not in found and not present, "with no Session panel its output is not registered"
            continue
        with reactive.isolate():
            html = str(found["session_management_ui"]())
        assert ('id="session_import_upload"' in html) is present, enabled
    assert ("session_zip_import_enabled", "session_management_enabled") in [(f, n) for f, n, _ in av._NO_EFFECT_WITHOUT]


@pytest.mark.parametrize("flags, present", [(("export_enabled", "bundle_import_enabled"), True), (("bundle_import_enabled",), False), (("export_enabled",), False)])
def test_the_bundle_control_is_not_created_without_the_export_panel(tmp_path, monkeypatch, flags, present):
    from types import SimpleNamespace
    from shiny import render
    from app.handlers import export_handlers
    from app.tests.test_cache_chain import World
    from app.tests.test_export_download_path import _Bootloader
    shown = {}
    monkeypatch.setattr(render, "ui", lambda fn: shown.setdefault(fn.__name__, fn) and fn)
    monkeypatch.setattr(render, "download", lambda *a, **k: (lambda fn: fn))
    monkeypatch.setattr(reactive, "Effect", lambda fn: fn)
    monkeypatch.setattr(reactive, "event", lambda *a, **k: (lambda fn: fn))
    monkeypatch.setattr(reactive, "effect", lambda fn=None, **k: fn if fn is not None else (lambda f: f))
    world = World(tmp_path)
    export_handlers.define_export_server(
        SimpleNamespace(import_bundle_upload=None, export_field_change=None), lambda fn: fn, None,
        bootloader=_Bootloader(world, flags), orchestrator=world.orch, viz_factory=None,
        current_app_features=SimpleNamespace(get=lambda: "qa"), active_cfg=lambda: None, tier1_anchor=None,
        home_state=None, safe_input=lambda _i, key, default: default, view_keys=lambda: None, chosen_recipe=lambda: None)
    if "export_enabled" in flags:
        assert ('id="import_bundle_upload"' in str(shown["system_tools_ui"]())) is present, flags
    else:
        assert not shown and not present, "with the export off the panel is not registered at all"
    assert ("bundle_import_enabled", "export_enabled") in [(f, n) for f, n, _ in av._NO_EFFECT_WITHOUT]
