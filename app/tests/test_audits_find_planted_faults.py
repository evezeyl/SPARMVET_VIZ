"""An audit that can find nothing is worse than none: each corrected audit is shown a planted fault and must find it.

Two of them judged the folder names of the ABSOLUTE path, so a checkout under a folder called `tmp`, `tmpAI`, `assets`
or `build` was scanned to nothing and passed. One typed the list of libraries by hand, so a new library was never judged.
"""
import importlib.util
import os
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _audit(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _audit_of(rel: str):
    spec = importlib.util.spec_from_file_location(Path(rel).stem, ROOT / rel)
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
    _write(project, "libs/a/x.py", "")
    _write(project, "assets/scripts/tool.py", 'P = "/home/somebody/data"\n')
    found = _audit("audit_hardcoded_config").scan(project)
    assert {v["file"] for v in found} == {"app/x.py", "assets/scripts/tool.py"}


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


# ---- a check that could not look must not pass

def _run(script: str, root: Path, *args: str, env: dict | None = None) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(ROOT / "scripts" / f"{script}.py"), "--project-root", str(root), *args],
                          capture_output=True, text=True, env=env)


@pytest.mark.parametrize("script", [
    "audit_hardcoded_config", "audit_css_style", "audit_task_drift", "audit_cross_lib", "audit_deps_verify",
    "audit_docs_sync", "audit_palette_registry", "audit_package_deps",
])
def test_an_audit_of_an_empty_folder_is_not_a_pass(script, tmp_path):
    report = tmp_path / "report.md"
    done = _run(script, tmp_path / "nothing", "--output", str(report))
    assert done.returncode == 2 and not report.exists(), done.stdout + done.stderr


def test_the_recipe_audit_with_no_recipe_is_not_a_pass(monkeypatch, capsys):
    audit = _audit("audit_recipe_check")
    monkeypatch.setattr(audit.walk, "RECIPE_FILES", [])
    assert audit.main([]) == 2 and "COULD NOT CHECK" in capsys.readouterr().err


@pytest.mark.parametrize("script, rel", [("audit_hardcoded_config", "app/x.py"), ("audit_cross_lib", "libs/a/src/a/x.py")])
def test_a_file_that_cannot_be_read_as_python_is_not_passed_over(script, rel, tmp_path):
    for other in ("app/ok.py", "libs/a/src/a/__init__.py", "assets/scripts/ok.py"):
        _write(tmp_path, other, "")
    (tmp_path / rel).write_bytes(b"\xff\xfe def (\n")
    done = _run(script, tmp_path)
    assert done.returncode == 2 and "COULD NOT CHECK" in done.stderr, done.stdout + done.stderr


def test_css_allows_the_shown_green_and_the_10px_svg_size_and_finds_the_rest(tmp_path):
    _write(tmp_path, "config/ui/theme.css",
           ".a { fill: none; stroke: #1e7e34; }\n.b { font-size: 10px; fill: #6c757d; }\n"
           ".c {\n  font-size: 12px;\n  fill: #0b6358;\n}\n"
           ".d { font-size: 12px; color: #0b6358; }\n.e { font-size: 10px; fill-opacity: 1; }\n"
           ".f { font-size: 11px; fill: #123456; }\n.g { font-size: 10px; }\n")
    found, _ = _audit("audit_css_style").scan(tmp_path)
    assert sorted((v["line"], v["value"]) for v in found) == [
        (4, "12px"), (7, "12px"), (8, "10px"), (9, "#123456"), (9, "11px"), (10, "10px")]


def test_task_drift_reads_each_span_and_the_testing_and_release_folders(tmp_path):
    _write(tmp_path, "libs/here.py", "")
    _write(tmp_path, "scripts/audit_a.py", "")
    _write(tmp_path, "docs/page.md", "")
    _write(tmp_path, ".claude/tasks/tasks.md",
           "- [ ] **A** `[x/low]` `libs/here.py:21` then libs/never.py and `python libs/here.py::test --help` "
           "`scripts/audit_*.py` `docs/page.md#part` `testing/gone.yaml` `release/gone.toml` `nothing/*.py` "
           "`scripts/none_*.py`\n")
    audit = _audit("audit_task_drift")
    paths = audit.extract_task_paths(tmp_path / ".claude/tasks/tasks.md")
    assert [v["path"] for v in audit.check_paths(paths, tmp_path, set())] == [
        "testing/gone.yaml", "release/gone.toml", "scripts/none_*.py"]


FAKE_UV = """#!/bin/sh
case "$2 $3" in
  "compile --no-cache") echo 'pip==1.0' ;;
  "list --editable") echo '[]' ;;
  "list --outdated") echo '[{"name": "planted", "version": "1.0.0", "latest_version": "2.0.0"}]' ;;
  *) echo 'planted requires other, which is not installed' >&2; exit %d ;;
esac
"""


def _packages(tmp_path: Path, uv: str | None) -> tuple[subprocess.CompletedProcess, Path]:
    _write(tmp_path, "project/pyproject.toml", 'dependencies = [\n  "planted>=1",\n]\n')
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    if uv is not None:
        (bin_dir / "uv").write_text(uv)
        (bin_dir / "uv").chmod(0o755)
    report = tmp_path / "report.md"
    done = _run("audit_package_deps", tmp_path / "project", "--output", str(report),
                env={**os.environ, "PATH": str(bin_dir)})
    return done, report


def test_package_deps_reports_the_conflict_and_the_major_update_uv_names(tmp_path):
    done, report = _packages(tmp_path, FAKE_UV % 1)
    assert done.returncode == 1, done.stderr
    text = report.read_text()
    assert "planted requires other" in text and "1.0.0 → 2.0.0" in text


@pytest.mark.parametrize("uv", [None, "#!/bin/sh\nexit 2\n", "#!/bin/sh\necho not-a-list\n", FAKE_UV % 2],
                         ids=["no uv", "uv fails", "no list", "check fails"])
def test_package_deps_without_an_answer_is_not_a_pass(uv, tmp_path):
    done, report = _packages(tmp_path, uv)
    assert done.returncode == 2 and "COULD NOT CHECK" in done.stderr and not report.exists()


def test_a_machine_path_is_found_in_a_script_that_may_name_container_paths(tmp_path):
    for other in ("app/ok.py", "libs/a/ok.py"):
        _write(tmp_path, other, "")
    _write(tmp_path, "assets/scripts/sandbox_linux.py",
           'A = "/home/tester/Documents/x"\n'
           'B = ["/home/tester/x", "/home/somebody/data"]\n'
           'C = "/home/testerson/data"\n')
    _write(tmp_path, "assets/scripts/smoke_release_image.py", 'A = "/data/user"\nB = "/data/mine"\n')
    _write(tmp_path, "assets/scripts/other.py", 'A = "/home/tester/Documents/x"\n')
    found = _audit("audit_hardcoded_config").scan(tmp_path)
    assert sorted((v["file"].split("/")[-1], v["line"]) for v in found) == [
        ("other.py", 1), ("sandbox_linux.py", 2), ("sandbox_linux.py", 3), ("smoke_release_image.py", 2)]


def _walk():
    spec = importlib.util.spec_from_file_location("sandbox_walk", ROOT / "assets" / "scripts" / "sandbox_walk.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module      # its dataclasses look their module up
    spec.loader.exec_module(module)
    return module


def test_the_walk_finds_the_home_folder_of_whoever_runs_it_in_a_bundle(tmp_path, monkeypatch):
    walk = _walk()
    monkeypatch.setenv("HOME", "/home/ola")
    with zipfile.ZipFile(tmp_path / "b.zip", "w") as made:
        made.writestr("report.qmd", "data: /home/ola/data.tsv")
        made.writestr("README.txt", "nothing of the machine")
        made.writestr("x.yaml", "at: repo/SPARMVET_VIZ/.claude/w")
    with zipfile.ZipFile(tmp_path / "b.zip") as archive:
        assert walk.machine_folder_faults(archive, walk.home_folder()) == [
            "report.qmd names the home folder of the user running the walk", "x.yaml names the checkout of the app"]
    monkeypatch.setenv("HOME", "/")
    assert walk.home_folder() is None


def test_uml_audit_of_a_model_without_tags_is_not_a_pass(tmp_path):
    _write(tmp_path, "docs/UML/app.mdj", '{"_type": "Project", "_id": "p", "name": "P"}')
    done = subprocess.run([sys.executable, str(ROOT / "assets" / "scripts" / "audit_uml_model.py"),
                           "--project-root", str(tmp_path)], capture_output=True, text=True)
    assert done.returncode == 2 and "COULD NOT CHECK" in done.stderr, done.stdout + done.stderr


@pytest.mark.parametrize("case", ["no repository", "nothing tracked", "a subfolder"])
def test_old_words_audit_that_could_not_look_is_not_a_pass(case, tmp_path):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env["GIT_CEILING_DIRECTORIES"] = str(tmp_path.parent)
    cwd = tmp_path
    if case != "no repository":
        subprocess.run(["git", "init", "-q", str(tmp_path)], check=True, env=env)
    if case == "a subfolder":
        _write(tmp_path, "sub/clean.txt", "clean\n")
        subprocess.run(["git", "-C", str(tmp_path), "add", "."], check=True, env=env)
        cwd = tmp_path / "sub"
    done = subprocess.run([sys.executable, str(ROOT / "assets" / "scripts" / "audit_old_words.py"), "--check"],
                          capture_output=True, text=True, cwd=cwd, env=env)
    assert done.returncode == 2 and "COULD NOT CHECK" in done.stderr, done.stdout + done.stderr


def _fake_uv(index: str, outdated: str = "[]") -> str:
    return (f"""#!/bin/sh
case "$2 $3" in
  "compile --no-cache") {index} ;;
  "list --outdated") echo '{outdated}' ;;
  "list --editable") echo '[]' ;;
  *) exit 0 ;;
esac
""")


@pytest.mark.parametrize("index", ["echo 'polars was not found in the package registry' >&2; exit 1",
                                   "echo 'the network was disabled' >&2; exit 2", "exit 0"],
                         ids=["index has no package", "no network", "empty answer"])
def test_package_deps_with_an_index_that_gives_nothing_is_not_nothing_outdated(index, tmp_path):
    done, report = _packages(tmp_path, _fake_uv(index))
    assert done.returncode == 2 and not report.exists(), done.stdout + done.stderr
    assert "could not be asked for" in done.stderr and "Outdated packages" not in done.stdout


def test_package_deps_says_nothing_outdated_only_after_the_index_answered(tmp_path):
    done, report = _packages(tmp_path, _fake_uv("echo 'pip==1.0'"))
    assert done.returncode == 0, done.stderr
    assert "asked, and it answered" in report.read_text() and "Nothing outdated" in report.read_text()


UNREADABLE = ["not UTF-8", "no permission"]


def _spoil(path: Path, how: str) -> None:
    if how == "not UTF-8":
        path.write_bytes(path.read_bytes() + b"\n# \xff\xfe\n")
    else:
        if os.geteuid() == 0:
            pytest.skip("root reads every file")
        path.chmod(0)


@pytest.mark.parametrize("how", UNREADABLE)
def test_deps_verify_names_a_file_it_cannot_read_and_still_reports_the_others(how, tmp_path):
    _write(tmp_path, "libs/a/bad.py", '@register_action("x")\n')
    _write(tmp_path, "libs/a/other.py", '@register_action("y")\n')
    _write(tmp_path, "app/ok.py", "")
    _spoil(tmp_path / "libs/a/bad.py", how)
    report = tmp_path / "report.md"
    done = _run("audit_deps_verify", tmp_path, "--output", str(report))
    assert done.returncode == 2 and "bad.py" in done.stderr, done.stdout + done.stderr
    text = report.read_text()
    assert "NOT CHECKED" in text and "bad.py" in text and "### libs/a/other.py" in text and "PASS" not in text


def test_deps_verify_without_the_app_folder_is_not_a_pass(tmp_path):
    _write(tmp_path, "libs/a/x.py", '# @deps\n# @end_deps\n@register_action("x")\n')
    done = _run("audit_deps_verify", tmp_path)
    assert done.returncode == 2 and "app/" in done.stderr and "PASS" not in done.stdout, done.stdout + done.stderr


def _doc_project(root: Path) -> None:
    for rel in ("libs/a/README.md", ".claude/knowledge/k.md", ".claude/rules/r.md"):
        _write(root, rel, "text\n")
    _write(root, "docs/a.qmd", "`libs/a/gone.py`\n")


@pytest.mark.parametrize("bad", ["docs/b.qmd", ".claude/rules/r.md", ".claude/knowledge/architecture_decisions.md"])
def test_docs_sync_names_a_document_it_cannot_read_and_still_reports_the_others(bad, tmp_path):
    _doc_project(tmp_path)
    _write(tmp_path, bad, "`libs/a/gone_too.py`\n")
    _spoil(tmp_path / bad, "not UTF-8")
    done = _run("audit_docs_sync", tmp_path)
    assert done.returncode == 2 and Path(bad).name in done.stderr, done.stdout + done.stderr
    assert "libs/a/gone.py" in done.stdout and "NOT CHECKED" in done.stdout


def test_docs_sync_does_not_call_a_path_missing_that_git_ignores(tmp_path):
    _doc_project(tmp_path)
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True, env=env)
    _write(tmp_path, ".gitignore", "tmpAI/\n.claude/logs/\n")
    _write(tmp_path, ".claude/rules/r.md", "# documents: tmpAI/note.md\n")
    _write(tmp_path, "docs/a.qmd", "`.claude/logs/x.md`\n")
    done = _run("audit_docs_sync", tmp_path, env=env)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "Not checked: not in git" in done.stdout and "tmpAI/note.md" in done.stdout and ".claude/logs/x.md" in done.stdout
    assert "Total violations: 0" in done.stdout
    _write(tmp_path, "docs/a.qmd", "`libs/a/gone.py`\n")
    assert _run("audit_docs_sync", tmp_path, env=env).returncode == 1


def test_old_words_names_a_text_file_it_cannot_read(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / "latin.md").write_bytes(b"caf\xe9\n")
    (tmp_path / "picture.png").write_bytes(b"\x89PNG\x00\xff")
    subprocess.run(["git", "-C", str(tmp_path), "add", "-A"], check=True)
    done = subprocess.run([sys.executable, str(ROOT / "assets/scripts/audit_old_words.py")], cwd=tmp_path,
                          capture_output=True, text=True)
    assert done.returncode == 2 and "latin.md" in done.stderr and "picture.png" not in done.stderr, done.stderr


def test_the_uml_audit_names_a_code_file_it_cannot_read(tmp_path):
    _write(tmp_path, "app/x.py", "def f(): pass\n")
    _spoil(tmp_path / "app/x.py", "not UTF-8")
    audit = _audit_of("assets/scripts/audit_uml_model.py")
    assert audit.check_code_ref(tmp_path, "app/x.py:f") is not None
    assert str(tmp_path / "app/x.py") in audit.UNREAD.entries


def test_a_missing_palette_file_is_a_warning_with_what_it_changes(tmp_path):
    (tmp_path / "config").mkdir()
    done = _run("audit_palette_registry", tmp_path)
    assert done.returncode == 0 and "PASS with warnings" in done.stdout, done.stdout + done.stderr
    assert "standard colours" in done.stdout and "this is normal" not in done.stdout
