"""An audit recipe lives only inside a session (D-1290; it refines D-0354 and D-1280; task AUDIT-IDS-ONLY-IN-SESSION).

What the design says: the recipes folder holds templates only, an audit recipe never goes there. A recipe that holds an audit id (`id: audit_<8 hex>_<k>` on a step) or `info.audit_of`
is refused in the recipes folder (profile `run`, HOME's gate) and in BLUEPRINT (profile `build`), with ONE plain line (check AU05, PROVISIONAL words); it is accepted only inside a
session: the working copy, a restore, an import. A recipe that the app lists and refuses is shown as refused with its reason (ADR-107), not hidden.

What each test holds:
- the refusal at the recipes folder, at HOME's gate (`Bootloader._gate_one`, which lists the recipe as refused with its reason), at BLUEPRINT's Validate (the shared gate) and at the
  build check, for `audit_of` alone, for an audit id on ONE step only, and for both (every place is named, once);
- a template with neither is accepted by all of them (the same recipe, without the marks);
- the same audit recipe is accepted where a session holds it: the profile `audit` (the checker's profile of the session's copy), the engine's own load (`engine_load_problems`, what the
  import of a bundle runs), and the reader of a session's copy (`recipe_copy.import_template`) that the working copy, Restore and Import use.

Mutation index (each seen failing): MUTATION A1 `is_audit_recipe` is true again for a `run` or `build` recipe that names its original (the recipes folder lets the exported audit recipe
in); MUTATION A2 AU05 is not written for `info.audit_of`; MUTATION A3 AU05 is not written for an audit id; MUTATION A4 AU05 is written in the profile `audit` too (a session refuses its own copy).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_audit_ids_only_in_session.py -q

# @deps
# consumes: libs/utils/src/utils/recipe_check.py (AU05), libs/utils/src/utils/audit_copy.py, app/shared/gate.py, app/blueprint/check_service.py, app/src/bootloader.py, app/modules/recipe_copy.py
# doc: .claude/design/recipe_format_spec.md (sections 11 and 14, AU05), .claude/knowledge/decision_ledger.md (D-1290)
# @end_deps
"""
import copy

import pytest
import yaml

from app.blueprint.check_service import CheckService
from app.modules import recipe_copy
from app.modules.name_budget import name_problem
from app.shared.gate import checker_problems, engine_load_problems, validate_data_analysis_recipe
from app.tests.test_validator_runs_column_checks import two_tables
from utils.audit_copy import add_step, start_audit
from utils.recipe_check import check_recipe
from utils.recipe_factory import write_recipe

AUD = "1a2b3c4d"
FILTER = {"action": "modif_filter", "column": "v", "op": "gt", "value": 1.5, "na": "remove"}
PLAIN = "exists only inside a session"


def template() -> dict:
    """A template with neither mark: two tables, a join, a plot."""
    return two_tables(shared_column=False)


def with_audit_id(raw: dict, steps: int = 1) -> dict:
    """The recipe with `steps` audit steps at tier 1 of A, written by the app's own copy (`start_audit`, `add_step`): a real audit id and a reason."""
    audit = start_audit(raw, AUD)
    for n in range(steps):
        add_step(audit, "T1:A", FILTER, f"reason {n + 1}")
    return audit.recipe


def with_audit_of(raw: dict) -> dict:
    raw = copy.deepcopy(raw)
    raw.setdefault("info", {})["audit_of"] = "the_original"
    return raw


def written(tmp_path, raw: dict, name: str = "r"):
    return write_recipe(tmp_path / f"{name}.yaml", {**raw, "id": name})


def au05(problems) -> list:
    return [p for p in problems if "AU05" in str(p)]


# ---- what is refused where ------------------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("profile", ["run", "build"])
def test_audit_of_alone_is_refused_in_the_recipes_folder_and_in_blueprint(profile):
    found = [p for p in check_recipe(with_audit_of(template()), profile).errors if p.code == "AU05"]
    assert [p.path for p in found] == ["info.audit_of"]
    assert PLAIN in found[0].message and "recipes folder" in found[0].message and "BLUEPRINT" in found[0].message and found[0].fix


@pytest.mark.parametrize("profile", ["run", "build"])
def test_an_audit_id_on_one_step_only_is_refused(profile):
    found = [p for p in check_recipe(with_audit_id(template()), profile).errors if p.code == "AU05"]
    assert [p.path for p in found] == ["data_schemas.A.tier1.steps[1].id"] and PLAIN in found[0].message


@pytest.mark.parametrize("profile", ["run", "build"])
def test_both_marks_are_refused_and_every_place_is_named_once(profile):
    raw = with_audit_of(with_audit_id(template(), steps=2))
    found = [p for p in check_recipe(raw, profile).errors if p.code == "AU05"]
    assert sorted(p.path for p in found) == ["data_schemas.A.tier1.steps[1].id", "data_schemas.A.tier1.steps[2].id", "info.audit_of"]


@pytest.mark.parametrize("profile", ["run", "build"])
def test_a_template_with_neither_mark_is_accepted(profile):
    assert [p for p in check_recipe(template(), profile).errors if p.code in ("AU05", "ST08", "I04")] == []


def test_a_hand_typed_audit_of_in_the_recipes_folder_is_refused_with_a_plain_line_and_the_recipe_is_listed_as_refused(tmp_path):
    """HOME's gate: the recipe is not hidden, it is rejected with its reason (the line the recipe choice panel shows under the selector, ADR-107)."""
    from app.src.bootloader import Bootloader
    path = written(tmp_path, with_audit_of(template()))
    gate = Bootloader.__new__(Bootloader)
    gate.get_location = lambda key: str(tmp_path)
    gate.get_contact = lambda: None
    gate.data_lookup = None
    problems, advices, contact = gate._gate_one(str(path))
    assert len(au05(problems)) == 1 and PLAIN in str(au05(problems)[0]) and "info.audit_of" in str(au05(problems)[0])
    available, rejected, notes = {}, {}, {}
    gate._apply_gate("r", str(path), available, rejected, notes)
    assert "r" not in available and "r" in rejected and any("AU05" in line and PLAIN in line for line in rejected["r"]["problems"])


def test_the_gate_accepts_the_template_without_the_marks(tmp_path):
    from app.src.bootloader import Bootloader
    path = written(tmp_path, template())
    gate = Bootloader.__new__(Bootloader)
    gate.get_location = lambda key: str(tmp_path)
    gate.get_contact = lambda: None
    gate.data_lookup = None
    assert gate._gate_one(str(path))[0] == []


def test_blueprints_validate_and_the_build_check_say_the_same_plain_line(tmp_path):
    """BLUEPRINT's Validate runs the shared gate (`validate_data_analysis_recipe`); its build check runs the profile `build`; the line is the one of the recipes folder."""
    path = written(tmp_path, with_audit_of(with_audit_id(template())))
    gate_lines = [p.problem for p in validate_data_analysis_recipe(path, name_check=name_problem) if "AU05" in p.problem]
    build = [f for f in CheckService(name_check=name_problem).build_check(path).findings if f.code == "AU05"]
    assert len(gate_lines) == len(build) == 2
    assert sorted(f.message for f in build) == sorted(line.split("] ", 1)[1] for line in gate_lines)
    assert all(f.severity == "error" for f in build)
    clean = written(tmp_path, template(), "clean")
    assert [p for p in validate_data_analysis_recipe(clean, name_check=name_problem) if "AU05" in p.problem] == []
    assert [f for f in CheckService(name_check=name_problem).build_check(clean).findings if f.code == "AU05"] == []


# ---- what a session accepts -----------------------------------------------------------------------------------------------------------------------------

def test_the_working_copy_is_accepted_in_the_profile_audit_and_by_the_engine_load(tmp_path):
    raw = with_audit_of(with_audit_id(template(), steps=2))
    assert [p for p in check_recipe(raw, "audit").errors if p.code in ("AU05", "ST08", "I04")] == []
    path = written(tmp_path, raw)
    assert engine_load_problems(path, name_check=None) == [], "the engine's load (what the import of a bundle runs) takes the audit recipe"
    assert checker_problems(path, "audit") == []


def test_a_restore_and_an_import_read_the_audit_recipe_as_a_session_copy(tmp_path):
    """`recipe_copy.import_template` is the reader of the session's copy (the working copy, Restore, Import): it keeps the audit ids and `info.audit_of` as they are written."""
    raw = with_audit_of(with_audit_id(template(), steps=2))
    path = written(tmp_path, raw)
    copy_of = recipe_copy.import_template(path)
    kept = yaml.safe_load(copy_of.text)
    ids = [s["id"] for s in kept["data_schemas"]["A"]["tier1"]["steps"] if "id" in s]
    assert ids == [f"audit_{AUD}_1", f"audit_{AUD}_2"] and kept["info"]["audit_of"] == "the_original"
    assert check_recipe(kept, "audit").errors == []


def test_the_recipes_folder_and_the_session_judge_the_same_file_differently(tmp_path):
    """The one recipe, two places: refused where the recipes folder judges it, accepted where a session does. (The profiles `run` and `audit` are the two places.)"""
    raw = with_audit_of(with_audit_id(template()))
    assert au05(check_recipe(raw, "run").errors) and not au05(check_recipe(raw, "audit").errors)
