"""The building flow of BLUEPRINT that the tests of the Claude helper run with the helper off, on and unused (slice BP-S16b, design 7.3).

Not a test file: a test module that imports the helper would put it in `sys.modules`, and the child process that asserts what is loaded imports this one instead.

# @deps
# consumes: app/blueprint/check_service.py, app/blueprint/export_service.py, app/blueprint/preview_service.py, app/tests/test_blueprint_preview_service.py (write_source, CLEAN)
# consumed_by: app/tests/test_blueprint_helper_access.py
# doc: .claude/design/spaces/BLUEPRINT.md (section 7.3)
# @end_deps
"""
import hashlib
from datetime import date
from pathlib import Path

from app.tests.test_blueprint_preview_service import CLEAN, M_DATA, T_DATA, quiet, write_source

DAY = date(2026, 12, 12)


def _tree(folder: Path) -> dict:
    return {p.relative_to(folder).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(folder.rglob("*")) if p.is_file()}


def building_flow(work: Path) -> dict:
    """The building flow of design 7.3: import a recipe, change a label, add and delete a step, preview, check, export for HOME. Returns what it made."""
    from app.blueprint.check_service import CheckService
    from app.blueprint.export_service import Exported, export_for_home
    from app.blueprint.preview_service import Place, PreviewService
    from app.modules.name_budget import name_problem
    from blueprint_arch.draft_session import DraftStore
    from utils.recipe_edit import InsertItem, RemoveItem, SetValue
    from utils.recipe_factory import minimal_recipe, write_recipe
    source = write_source(work / "source", CLEAN, t_data=T_DATA, m_data=M_DATA)
    session = quiet(DraftStore(work / "app" / "blueprint").import_recipe, source).session
    session.apply(SetValue(("info", "ui_label"), "A new label"))
    steps = ("data_schemas", "T", "tier1", "steps")
    session.apply(InsertItem(steps, 0, {"action": "polars_sort", "by": ["sample_id"], "maintain_order": True}))
    session.apply(RemoveItem(steps, 0))
    preview = quiet(PreviewService(session).preview, Place("T", 1))
    check = CheckService(name_check=name_problem)
    report = check.build_check(session.recipe_file)
    verdict = check.home_would_say(session.recipe_file)
    # the messy recipe above is not one HOME opens (the verdict says so); a recipe that HOME opens is edited and exported the same way
    valid_folder = work / "valid" / "recipe"
    valid_folder.mkdir(parents=True)
    (work / "valid" / "elsewhere").mkdir()
    (work / "valid" / "elsewhere" / "x.tsv").write_text("sample_id\tvalue\ns1\t1.5\ns2\t2.5\n", encoding="utf-8")
    recipe = minimal_recipe("d")
    valid = quiet(DraftStore(work / "app" / "blueprint").import_recipe,
                  write_recipe(valid_folder / "d.yaml", recipe, data={next(iter(recipe["data_schemas"])): "../elsewhere/x.tsv"})).session
    valid.apply(SetValue(("info", "ui_label"), "A new label"))
    exported = export_for_home(valid.recipe_file, work / "exports", DAY, check=check)
    assert isinstance(exported, Exported), exported
    return {"session_id": session.id, "session_folder": session.folder, "export_folder": exported.folder,
            "recipe_tree": _tree(session.recipe_folder), "export_tree": _tree(exported.folder), "preview_rows": preview.head.height,
            "build_problems": repr(report), "home_refused": verdict.refused, "valid_session_id": valid.id, "valid_recipe_file": valid.recipe_file}
