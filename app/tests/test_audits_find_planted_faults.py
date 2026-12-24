"""An audit that can find nothing is worse than none: each corrected audit is shown a planted fault and must find it.

Two of them judged the folder names of the ABSOLUTE path, so a checkout under a folder called `tmp`, `tmpAI`, `assets`
or `build` was scanned to nothing and passed. One typed the list of libraries by hand, so a new library was never judged.
"""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _audit(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _write(root: Path, rel: str, text: str) -> None:
    (root / rel).parent.mkdir(parents=True, exist_ok=True)
    (root / rel).write_text(text, encoding="utf-8")


@pytest.fixture(params=["tmpAI", "tmp", "assets", "build"])
def project(request, tmp_path: Path) -> Path:
    """A project that lies under a folder whose name the audits skip inside a project."""
    return tmp_path / request.param / "project"


def test_deps_verify_finds_a_file_without_a_block_wherever_the_project_lies(project):
    _write(project, "libs/a/src/a/x.py", '@register_action("x")\ndef x():\n    pass\n')
    _write(project, "libs/a/tests/y.py", '@register_action("y")\n')
    missing, _ = _audit("audit_deps_verify").scan(project)
    assert [m["file"] for m in missing] == ["libs/a/src/a/x.py"]


def test_hardcoded_config_finds_a_machine_path_wherever_the_project_lies(project):
    _write(project, "app/x.py", 'P = "/home/somebody/data"\n')
    _write(project, "app/tests/y.py", 'P = "/home/somebody/data"\n')
    found = _audit("audit_hardcoded_config").scan(project)
    assert {v["file"] for v in found} == {"app/x.py"}


def test_cross_lib_judges_every_library_of_the_folder(tmp_path):
    for lib in ("utils", "transformer", "newlib", "test_lab", "ingestion"):
        _write(tmp_path, f"libs/{lib}/src/{lib}/__init__.py", "")
    _write(tmp_path, "libs/newlib/src/newlib/a.py", "from transformer.actions import x\nimport utils\n")
    _write(tmp_path, "libs/transformer/src/transformer/b.py", "import newlib\nfrom .utils import y\n")
    _write(tmp_path, "libs/utils/src/utils/c.py", "from ingestion import z\n")
    _write(tmp_path, "libs/test_lab/src/test_lab/d.py", "import ingestion\n")
    found = _audit("audit_cross_lib").scan(tmp_path)
    assert sorted((v["from_lib"], v["to_lib"]) for v in found) == [
        ("newlib", "transformer"), ("test_lab", "ingestion"), ("transformer", "newlib"), ("utils", "ingestion")]


def test_task_drift_sees_a_tool_of_assets_scripts_that_is_gone(tmp_path):
    _write(tmp_path, "assets/scripts/here.py", "")
    _write(tmp_path, ".claude/tasks/tasks.md",
           "- [ ] **A**: fix `assets/scripts/gone.py` and `assets/scripts/here.py`\n- [x] done `assets/scripts/old.py`\n")
    audit = _audit("audit_task_drift")
    paths = audit.extract_task_paths(tmp_path / ".claude/tasks/tasks.md")
    assert [v["path"] for v in audit.check_paths(paths, tmp_path, set())] == ["assets/scripts/gone.py"]
