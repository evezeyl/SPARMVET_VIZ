"""No password written as text in the repository (`assets/scripts/check_secrets.py`), and the Windows test machine takes its passwords from this computer only.

Every password here is made up and put together from parts, so that this file holds none that the check would find.
"""
# @deps
# consumes: assets/scripts/check_secrets.py, assets/scripts/sandbox_windows.py, .gitleaks.toml
# @end_deps
from __future__ import annotations

import importlib.util
import io
import os
import shutil
import stat
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "assets" / "scripts"
MADE_UP = "Made" + "Up" + "Word7"


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


check = _load("check_secrets")


def test_the_repository_holds_no_password_written_as_text():
    assert [str(f) for f in check.check_working_tree(ROOT)] == []


@pytest.mark.parametrize(("path", "line"), [
    ("assets/scripts/x.py", f'PASSWORD = "{MADE_UP}"'),
    ("app/x.py", f"db_passwd: str = '{MADE_UP}'"),
    ("libs/x.py", f'call(api_key="{MADE_UP}")'),
    ("libs/x.py", f'd = {{"client_secret": "{MADE_UP}"}}'),
    ("scripts/x.py", f'os.environ["GITHUB_TOKEN"] = "{MADE_UP}"'),
    ("scripts/x.py", f'sh("podman", "run", "-e", "PASSWORD={MADE_UP}")'),
    ("scripts/x.sh", f"docker run -e HUB_TOKEN={MADE_UP} image"),
    ("x.bat", f'net user jdoe "{MADE_UP}" /add'),
    ("x.bat", f"net user jdoe {MADE_UP} /add"),
    ("x.bat", f'reg add "HKLM\\W" /v DefaultPassword /t REG_SZ /d "{MADE_UP}" /f'),
    ("config/x.yaml", f"  password: {MADE_UP}"),
    ("app/x.py", f'api_key_env = "{MADE_UP}"'),
    ("app/x.py", f'password: str | None = "{MADE_UP}"'),
    ("app/x.py", f'os.environ.get("DB_PASSWORD", "{MADE_UP}")'),
    ("app/x.py", f'os.getenv("API_TOKEN", "{MADE_UP}")'),
    ("app/x.py", f'db_pwd = "{MADE_UP}"'),
    ("x.sh", f"docker run -e MYSQL_PWD={MADE_UP} image"),
    (".env.local", f"DB_PASSWORD_LOCAL={MADE_UP}"),
    (".env.local", f"db_password: {MADE_UP}"),
])
def test_a_written_password_is_found_and_its_value_is_not_shown(path, line):
    found = check.check_text(path, line.encode())
    assert len(found) == 1
    assert MADE_UP not in str(found[0]) and str(found[0]).startswith(f"{path}:1:")


@pytest.mark.parametrize(("path", "line"), [
    ("x.py", 'password = ""'),
    ("x.py", 'password = os.environ["PASSWORD"]'),
    ("x.py", 'password=f"{made}"'),
    ("x.bat", 'net user tester "__TESTER_PASSWORD__" /add /y'),
    ("x.bat", "net user tester /delete"),
    ("x.sh", "docker run -e PASSWORD image"),
    ("x.sh", "export SPARMVET_IRIDA_TOKEN=\"<token>\""),
    ("x.sh", "TOKEN=$HUB_TOKEN"),
    ("x.yaml", 'api_key_env: "ANTHROPIC_API_KEY"'),
    ("x.yml", "  id-token: write"),
    ("x.yaml", "password:"),
    ("x.md", "The password is asked at the first start."),
    ("x.sh", "cd $OLDPWD && PYTHONPATH=$PWD"),
    ("x.sh", "OLDPWD=/home/x"),
    ("x.py", 'os.environ.get("DB_PASSWORD", "")'),
    ("x.py", 'cwd = "somewhere"'),
])
def test_placeholders_and_names_are_not_findings(path, line):
    assert check.check_text(path, line.encode()) == []


def test_made_up_values_of_the_tests_are_allowed_in_tests_only():
    line = f'token = "{"app-" + "key"}"'.encode()                 # one of ALLOWED_IN_TESTS, put together
    assert check.check_text("app/tests/test_x.py", line) == []
    assert check.check_text("app/x.py", line) != []
    assert check.check_text("app/tests/test_x.py", f'token = "{MADE_UP}"'.encode()) != []


@pytest.mark.parametrize(("path", "name", "value"), [
    ("app/blueprint/form_text.py", "EMPTY_TOKEN", "(empty cell)"),
    ("libs/blueprint_arch/tests/test_session_hostile.py", "SECRET", "secret: sentinel-3f9a\\n"),
    ("app/tests/test_testlab_write_fault.py", "SECRET", "/somewhere/of/the/app/out_3/data.tsv"),
    ("app/tests/test_typed_key_stays_out_browser.py", "SECRET", "PLANTED"),
])
def test_an_allowed_pair_lets_through_that_value_in_that_file_only(path, name, value):
    assert check.check_text(path, f'{name} = "{value}"'.encode()) == []
    assert len(check.check_text(path, f'{name} = "{MADE_UP}"'.encode())) == 1
    assert len(check.check_text("app/x.py", f'{name} = "{value}"'.encode())) == 1


def test_the_allowed_constant_name_in_an_environment_assignment_is_narrow():
    path = "app/tests/test_typed_key_stays_out_browser.py"
    line = lambda value: f"env.update(ANTHROPIC_API_KEY={value}, LOG='debug')".encode()
    assert check.check_text(path, line("PLANTED")) == []
    assert len(check.check_text(path, line("PLANTED2"))) == 1
    assert len(check.check_text("app/tests/test_x.py", line("PLANTED"))) == 1


def test_binary_and_vendored_files_are_not_read():
    line = f'password = "{MADE_UP}"'.encode()
    assert check.check_text("a.bin", b"\0" + line) == []
    assert check.check_text("app/src/www/vendor/x.js", line) == []


def _git(folder: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(folder), "-c", "user.name=t", "-c", "user.email=t@t.invalid", "-c", "core.hooksPath=/dev/null", *args], capture_output=True, text=True, check=True).stdout


def _commit(folder: Path, name: str, text: str, message: str = "") -> str:
    (folder / name).parent.mkdir(parents=True, exist_ok=True)
    (folder / name).write_text(text)
    _git(folder, "add", name)
    _git(folder, "commit", "-qm", message or name)
    return _git(folder, "rev-parse", "HEAD").strip()


@pytest.fixture
def repo(tmp_path):
    folder = tmp_path / "repo"
    folder.mkdir()
    _git(folder, "init", "-q", "-b", "main")
    _commit(folder, "a.txt", "nothing\n")
    return folder


ZERO = "0" * 40


def _line(sha: str, remote: str = ZERO) -> str:
    return f"refs/heads/x {sha} refs/heads/x {remote}"


def _pre_push(repo: Path, monkeypatch, *lines: str) -> int:
    lines = lines or (_line(_git(repo, "rev-parse", "HEAD").strip()),)
    monkeypatch.setattr(check.sys, "stdin", io.StringIO("".join(f"{line}\n" for line in lines)))
    monkeypatch.setattr(check.shutil, "which", lambda _: None)           # gitleaks has its own test; only our rules are tested here
    return check.main(["--pre-push", "--root", str(repo)])


def test_push_of_clean_commits_passes(repo, monkeypatch):
    assert _pre_push(repo, monkeypatch) == 0


def test_push_is_refused_for_a_password_added_and_removed_again(repo, monkeypatch, capsys):
    _commit(repo, "s.py", f'password = "{MADE_UP}"\n')
    _commit(repo, "s.py", "password = None\n")
    assert check.check_working_tree(repo) == []
    assert _pre_push(repo, monkeypatch) == 1
    said = capsys.readouterr()
    assert "s.py:1:" in said.err and MADE_UP not in said.out + said.err


def test_push_reads_the_committed_file_not_the_working_tree(repo, monkeypatch):
    _commit(repo, "s.py", f'password = "{MADE_UP}"\n')
    (repo / "s.py").write_text("password = None\n")
    assert check.check_commit_files(repo, ["HEAD"]) != []


def test_commits_a_remote_already_has_are_not_read_again(repo, monkeypatch):
    _commit(repo, "s.py", f'password = "{MADE_UP}"\n')
    published = _commit(repo, "s.py", "password = None\n")
    _git(repo, "update-ref", "refs/remotes/origin/main", published)
    _commit(repo, "b.txt", "more\n")
    assert _pre_push(repo, monkeypatch) == 0


def test_every_pushed_ref_is_checked_and_a_deleted_one_is_not(repo, monkeypatch):
    good = _commit(repo, "g.txt", "good\n")
    _git(repo, "checkout", "-qb", "bad")
    bad = _commit(repo, "s.py", f'password = "{MADE_UP}"\n')
    assert _pre_push(repo, monkeypatch, _line(good), _line(bad)) == 1
    assert _pre_push(repo, monkeypatch, _line(ZERO, bad)) == 0


def test_an_annotated_tag_and_a_forced_push_over_an_unknown_commit_are_checked(repo, monkeypatch):
    _commit(repo, "s.py", f'password = "{MADE_UP}"\n')
    _git(repo, "tag", "-a", "v1", "-m", "release")
    tag = _git(repo, "rev-parse", "v1").strip()
    assert _pre_push(repo, monkeypatch, _line(tag)) == 1
    assert _pre_push(repo, monkeypatch, _line(_git(repo, "rev-parse", "HEAD").strip(), "1" * 40)) == 1


@pytest.mark.parametrize("where", ["commit", "tag"])
def test_a_password_in_a_message_is_refused(repo, monkeypatch, capsys, where):
    text = f"set PASSWORD={MADE_UP} on the box"
    sha = _commit(repo, "b.txt", "more\n", text if where == "commit" else "")
    if where == "tag":
        _git(repo, "tag", "-a", "v1", "-m", text)
        sha = _git(repo, "rev-parse", "v1").strip()
    assert _pre_push(repo, monkeypatch, _line(sha)) == 1
    said = capsys.readouterr().err
    assert "message of" in said and MADE_UP not in said


def test_without_a_repository_the_check_says_it_was_not_done(tmp_path, capsys):
    assert check.main(["--root", str(tmp_path)]) == 1
    assert "could not be done" in capsys.readouterr().err


# -- git itself, with the installed hook ---------------------------------------------------------------------------------------------------

def _push(repo: Path, *refs: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(repo), "push", "remote", *refs], capture_output=True, text=True, timeout=100)


@pytest.fixture
def hooked(repo, tmp_path, monkeypatch):
    """The repository with the real script and hook, and a local bare remote.

    The hook runs `python3` in a repository that has no environment of its own, as this one: the interpreter of the tests is put first on PATH under that name.
    """
    for name in ("assets/scripts/check_secrets.py", ".gitleaks.toml"):
        _commit(repo, name, (ROOT / name).read_text())
    (tmp_path / "bin").mkdir()
    (tmp_path / "bin" / "python3").symlink_to(sys.executable)
    monkeypatch.setenv("PATH", f"{tmp_path / 'bin'}{os.pathsep}{os.environ['PATH']}")
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", str(remote)], check=True)
    _git(repo, "remote", "add", "remote", str(remote))
    assert check.main(["--install-hook", "--root", str(repo)]) == 0
    return repo, remote


def _refs(remote: Path) -> str:
    return _git(remote, "for-each-ref", "--format=%(refname)")


def test_git_refuses_the_whole_push_when_one_of_two_branches_is_bad(hooked):
    repo, remote = hooked
    _git(repo, "branch", "good")
    _git(repo, "checkout", "-qb", "bad")
    _commit(repo, "s.py", f'password = "{MADE_UP}"\n')
    _git(repo, "checkout", "-q", "main")
    done = _push(repo, "good", "bad")
    assert done.returncode != 0 and "s.py:1:" in done.stderr and MADE_UP not in done.stdout + done.stderr
    assert _refs(remote) == ""
    assert _push(repo, "good").returncode == 0
    assert _push(repo, "--delete", "good").returncode == 0


def test_a_branch_without_the_check_script_is_let_through_and_says_so(hooked):
    repo, remote = hooked
    _git(repo, "checkout", "-q", "--orphan", "plain")
    _git(repo, "rm", "-rqf", ".")
    _commit(repo, "b.txt", "other\n")
    done = _push(repo, "plain")
    assert done.returncode == 0 and "NOT checked for passwords" in done.stderr
    assert "refs/heads/plain" in _refs(remote)


def test_another_hook_is_not_overwritten(repo, capsys):
    hook = repo / ".git" / "hooks" / "pre-push"
    hook.parent.mkdir(exist_ok=True)
    hook.write_text("#!/bin/sh\nexit 0\n")
    assert check.main(["--install-hook", "--root", str(repo)]) == 1
    assert hook.read_text() == "#!/bin/sh\nexit 0\n"


@pytest.mark.skipif(shutil.which("gitleaks") is None, reason="gitleaks is not installed: the hook then runs our rules only")
def test_gitleaks_allows_the_picture_keys_and_nothing_else_of_that_kind(repo):
    value = "".join(("9f8Kq2Lm", "Xc7Vb4Nz", "1Rt6Wp3H", "s5Jd0GyA"))
    shutil.copy(ROOT / ".gitleaks.toml", repo / ".gitleaks.toml")
    _commit(repo, "assets/gallery_data/x/preview_plot.picture_key.json", f'{{"api_key": "{value}"}}\n')
    assert check.run_gitleaks(repo, ["HEAD"])
    _commit(repo, "assets/gallery_data/x/other.json", f'{{"api_key": "{value}"}}\n')
    assert not check.run_gitleaks(repo, ["HEAD"])


# -- the Windows test machine --------------------------------------------------------------------------------------------------------------

@pytest.fixture
def sandbox(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "settings"))
    monkeypatch.syspath_prepend(str(SCRIPTS))                              # the script imports its neighbour sandbox_walk, as when it is run
    module = _load("sandbox_windows")
    calls = []

    def fake(*cmd, **kwargs):
        calls.append((cmd, kwargs))
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(module, "sh", fake)
    monkeypatch.setattr(module.WinBox, "wait_ready", lambda self, minutes=45: None)      # no Windows here: nothing to wait for
    monkeypatch.setattr(module.WinBox, "ensure_tester", lambda self: None)
    return module, calls


def _box(module, tmp_path):
    return module.WinBox(tmp_path / "work", tmp_path / "report")


def _mode(path: Path) -> int:
    return stat.S_IMODE(path.stat().st_mode)


def test_a_new_machine_gets_random_passwords_kept_for_the_owner_only(sandbox, tmp_path):
    module, calls = sandbox
    box = _box(module, tmp_path)
    box.prepare("11e", "4G", "4", "64G")
    box.up()
    words = module.load_passwords(box.work)
    stored = module.password_file(box.work)
    assert stored.is_relative_to(tmp_path / "settings") and _mode(stored) == 0o600
    assert words["admin"] != words["tester"] and all(len(w) == 14 and w.isalnum() for w in words.values())
    install = box.work / "oem" / "install.bat"
    assert _mode(install) == 0o600
    text = install.read_text()
    assert words["tester"] in text and words["admin"] not in text and "__TESTER" not in text
    run = next((c, k) for c, k in calls if c[:2] == ("podman", "run"))
    assert run[1]["env"] == {"PASSWORD": words["admin"]}
    assert not any(w in part for w in words.values() for part in run[0])


def test_the_passwords_stay_the_same_and_an_open_install_file_is_closed(sandbox, tmp_path):
    module, _ = sandbox
    box = _box(module, tmp_path)
    box.prepare("11e", "4G", "4", "64G")
    first = module.load_passwords(box.work)
    (box.work / "storage" / "data.img").write_bytes(b"disk")
    (box.work / "oem" / "install.bat").chmod(0o644)
    box.prepare("11e", "4G", "4", "64G")
    assert module.load_passwords(box.work) == first
    assert _mode(box.work / "oem" / "install.bat") == 0o600


def test_a_machine_made_by_the_older_script_is_refused_in_one_line(sandbox, tmp_path, capsys):
    module, calls = sandbox
    work = tmp_path / "work"
    (work / "storage").mkdir(parents=True)
    (work / "storage" / "data.img").write_bytes(b"disk")
    assert module.main(["up", "--work", str(work)]) == 2
    said = capsys.readouterr().err.strip()
    assert "\n" not in said and "down --work" in said and "--purge" in said
    assert not module.password_file(work).exists() and not (work / "oem").exists()
    assert not any(c[:2] in (("podman", "run"), ("podman", "start")) for c, _ in calls)


def test_an_existing_container_without_a_stored_password_is_refused(sandbox, tmp_path, monkeypatch):
    module, _ = sandbox
    monkeypatch.setattr(module.WinBox, "container_state", lambda self: "Exited (0) 2 weeks ago")
    with pytest.raises(module.UnusableMachine):
        _box(module, tmp_path).prepare("11e", "4G", "4", "64G")


def test_an_unreadable_password_file_is_refused(sandbox, tmp_path):
    module, _ = sandbox
    path = module.password_file(tmp_path / "work")
    path.parent.mkdir(parents=True)
    path.write_text("not json")
    with pytest.raises(module.UnusableMachine):
        _box(module, tmp_path).prepare("11e", "4G", "4", "64G")


def _existing_container(module, monkeypatch, work: Path, calls: list) -> None:
    def fake(*cmd, **kwargs):
        calls.append((cmd, kwargs))
        out = f"{work.resolve()}/storage\n" if cmd[1] == "inspect" else ("Up 2 hours\n" if cmd[1] == "ps" else "")
        return subprocess.CompletedProcess(cmd, 0, out, "")

    monkeypatch.setattr(module, "sh", fake)


def test_another_work_folder_is_told_and_nothing_of_that_machine_is_removed(sandbox, tmp_path, monkeypatch, capsys):
    module, calls = sandbox
    _existing_container(module, monkeypatch, tmp_path / "first", calls)
    assert module.main(["up", "--work", str(tmp_path / "second")]) == 2
    said = capsys.readouterr().err
    assert str(tmp_path / "first") in said and "--purge" not in said and "an older one" not in said
    assert module.main(["down", "--work", str(tmp_path / "second"), "--purge"]) == 0
    assert "belongs to another work folder" in capsys.readouterr().out
    assert not any(c[1] in ("stop", "rm", "rmi", "start", "run") for c, _ in calls)


def test_down_says_first_what_it_removes_keeps_the_image_and_names_what_is_left(sandbox, tmp_path, monkeypatch, capsys):
    module, calls = sandbox
    box = _box(module, tmp_path)
    box.prepare("11e", "4G", "4", "64G")
    _existing_container(module, monkeypatch, box.work, calls)
    said = box.down(purge=True)
    first = capsys.readouterr().out.splitlines()[0]
    assert first.startswith("removing: ") and module.CONTAINER in first and "install.bat" in first and module.IMAGE not in first
    assert "oem/poller.ps1" in said and not any(c[1] == "rmi" for c, _ in calls)
    box.down(purge=False, remove_image=True)
    assert any(c[1] == "rmi" and "-f" not in c for c, _ in calls)


def test_purge_removes_the_install_file_and_the_passwords_and_plain_down_keeps_them(sandbox, tmp_path):
    module, _ = sandbox
    box = _box(module, tmp_path)
    box.prepare("11e", "4G", "4", "64G")
    box.down(purge=False)
    assert module.password_file(box.work).exists() and (box.work / "oem" / "install.bat").exists()
    box.down(purge=True)
    assert not module.password_file(box.work).exists() and not (box.work / "oem" / "install.bat").exists()
