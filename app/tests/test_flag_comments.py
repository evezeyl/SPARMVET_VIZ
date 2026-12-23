"""The comments beside each flag in config/app_features/*.yaml and config/deployment/templates/deployment_template.yaml say what the flag requires
(question 331). They are generated from the tables of AppFeaturesValidator (`flag_comment_lines`, `deployment_comment_block`) and these tests check that the
files equal the generated text, that every rule of the validator is enforced as the table says, and that a comment never changes a value."""
import re
from pathlib import Path

import pytest
import yaml

from app.modules import app_features_validator as av
from app.modules.app_features_validator import AppFeaturesValidator, flag_comment_lines, flag_requirements, deployment_comment_block

ROOT = Path(__file__).resolve().parents[2]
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
    lines, flags = _flag_lines(path.read_text(encoding="utf-8"))
    assert flags, "no flags found"
    claimed = set()
    for i, flag in flags:
        expected = ["  # " + t for t in flag_comment_lines(flag)]
        j = i - len(expected)
        assert lines[j:i] == expected, f"{path.name}: the lines above {flag} must be {expected}"
        claimed.update(range(j, i))
    stray = [n for n, l in enumerate(lines) if l.startswith(MARK) and n not in claimed]
    assert not stray, f"{path.name}: a rule comment that is not directly above a flag with that rule (lines {stray})"


def test_deployment_template_holds_the_generated_block():
    text = DEPLOYMENT.read_text(encoding="utf-8")
    block = "\n".join(deployment_comment_block())
    assert block in text
    yaml.safe_load(text)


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
