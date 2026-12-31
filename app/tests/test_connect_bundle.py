"""The Posit Connect bundle holds only what release/profile.toml lists, from the files git tracks (assets/scripts/bundle_connect.sh).

No server is contacted and no wheel is built: `uv` and `rsconnect` are stand-ins. rsconnect uploads every file of the folder it is given, so the
stand-in records every file of that folder.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_connect_bundle.py -q
"""

# @deps
# consumes: assets/scripts/build_portable_release.py (copy_tracked, build_connect_bundle), release/profile.toml
# @end_deps
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from assets.scripts import build_portable_release as build

ROOT = Path(__file__).resolve().parents[2]
GIT = ["git", "-c", "user.name=t", "-c", "user.email=t@example.org", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null"]
TEMPLATE = "config/deployment/connect/connect_template.yaml"
BUNDLE = "dist/release/connect/sparmvet"


def _checkout(folder: Path) -> Path:
    """A git checkout with the sources of the list and the two scripts, taken from this checkout."""
    profile = build.load_profile()
    sources = [f"libs/{lib}" for lib in profile["release"]["libs"]] + [i["src"] for i in profile["copy"] + profile["file"]]
    sources += ["app/pyproject.toml", "release", "assets/scripts/build_portable_release.py", "assets/scripts/bundle_connect.sh"]
    for name in build.git_names(ROOT, "--cached", "--others", "--exclude-standard", "--", *sources):
        if not name.startswith("app/tests/"):
            (folder / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, folder / name)
    (folder / ".gitignore").write_text("USER_DIRECTORY/\ntmpAI/\ntmp/\ndist/\n.claude/worktrees/\n.venv/\n", encoding="utf-8")
    for args in (["init", "-q"], ["add", "-A"], ["commit", "-q", "-m", "one"]):
        subprocess.run(GIT + args, cwd=folder, check=True)
    return folder


def _plant(root: Path, names: list) -> None:
    for name in names:
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text("local only\n", encoding="utf-8")


def _program(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("#!/bin/sh\n" + text, encoding="utf-8")
    path.chmod(0o755)


def _fake_wheels(args, **kwargs):
    assert args[:3] == ["build", "--wheel", "--out-dir"] and (Path(args[4]) / "pyproject.toml").is_file()
    Path(args[3]).mkdir(parents=True, exist_ok=True)
    (Path(args[3]) / f"{Path(args[4]).name}-0-py3-none-any.whl").touch()


@pytest.mark.skipif(os.name == "nt", reason="a bash script")
def test_the_upload_holds_the_listed_files_and_nothing_of_this_computer(tmp_path):
    tree = _checkout(tmp_path / "app_checkout")
    private = ["USER_DIRECTORY/my_lab_table.tsv", "tmpAI/agent_notes.txt", "tmp/scratch_table.tsv", ".claude/worktrees/w/wt_file.py", "app/untracked.txt", "recipes_of_mine.yaml"]
    _plant(tree, private)
    _plant(tree, [f"{BUNDLE}/left_from_before.txt", f"{BUNDLE}/rsconnect-python/sparmvet.json"])
    # a stand-in program of the temporary checkout, written here; nothing of the repository's .venv is started
    _program(tree.joinpath(".venv/bin/python"), 'case "$1 $2" in\n  "-c from app.src.main"*) : ;;\n  "-m rsconnect") printf "%s\\n" "$@" > ../args.txt; (cd "$5" && find . -type f) > ../uploaded.txt ;;\n'
                                              f'  *) exec "{sys.executable}" "$@" ;;\nesac\n')
    _program(tmp_path / "bin/uv", 'mkdir -p "$4"; touch "$4/$(basename "$5")-0-py3-none-any.whl"; echo "*" > "$4/.gitignore"\n')
    env = {**os.environ, "PATH": f"{tmp_path / 'bin'}{os.pathsep}{os.environ['PATH']}", "CONNECT_SERVER": "https://example.invalid", "CONNECT_API_KEY": "<key>"}
    env.pop("SPARMVET_DEPLOYMENT_PATH", None)
    done = subprocess.run(["bash", "assets/scripts/bundle_connect.sh", "--deploy"], cwd=tree, env=env, capture_output=True, text=True, timeout=300)
    assert done.returncode == 0, done.stdout + done.stderr

    uploaded = {line.removeprefix("./") for line in (tmp_path / "uploaded.txt").read_text(encoding="utf-8").splitlines()}
    lines = done.stdout.splitlines()
    first = next(i for i, line in enumerate(lines) if line.startswith("The Connect bundle holds these")) + 1
    last = next(i for i in range(first, len(lines)) if not lines[i].startswith("  "))
    printed = {line.strip() for line in lines[first:last]}
    record = "rsconnect-python/sparmvet.json"                     # rsconnect's own, which it never uploads: kept, so that a second deployment finds the app
    assert uploaded - printed == {record} and len(uploaded) > 100
    for name in private + ["left_from_before.txt"]:
        assert not [u for u in uploaded if u.endswith(Path(name).name)], name
    assert not [u for u in uploaded if u.startswith(("USER_DIRECTORY", "tmpAI", "tmp/", ".claude", "app/tests/", "assets/scripts/"))]
    assert {"requirements-connect.txt", TEMPLATE, "config/app_features/pipeline-static.yaml", "pkgs/app-0-py3-none-any.whl",
            "pkgs/utils-0-py3-none-any.whl", "app/src/main.py", "libs/utils/src/utils/recipe_spec.yaml"} <= uploaded
    assert "Left out, git does not track it: app/untracked.txt" in done.stdout
    assert f"git_commit: {build.git_short(tree)}\n" in (tree / BUNDLE / "VERSION.txt").read_text(encoding="utf-8")
    assert not (tree / "VERSION.txt").exists(), "a VERSION.txt in the checkout would be taken for the commit of later code"
    args = (tmp_path / "args.txt").read_text(encoding="utf-8").splitlines()
    assert args[4] == BUNDLE and "--requirements-file" in args


@pytest.fixture(scope="module")
def checkout(tmp_path_factory):
    return _checkout(tmp_path_factory.mktemp("connect") / "app_checkout")


def test_a_file_that_the_list_did_not_put_there_stops_the_bundle(checkout, tmp_path, monkeypatch):
    def with_a_stray(args, **kwargs):
        _fake_wheels(args)
        _plant(Path(args[3]).parent, ["USER_DIRECTORY/data.tsv"])
    monkeypatch.setattr(build, "uv_run", with_a_stray)
    with pytest.raises(build.BuildError, match="USER_DIRECTORY/data.tsv"):
        build.build_connect_bundle(build.load_profile(), tmp_path / "bundle", TEMPLATE, root=checkout)


@pytest.mark.parametrize("named", ["config/deployment/connect/mine.yaml", "../outside.yaml"])
def test_a_deployment_file_that_would_not_be_sent_stops_the_bundle(checkout, tmp_path, monkeypatch, named):
    monkeypatch.setattr(build, "uv_run", _fake_wheels)
    with pytest.raises(build.BuildError, match="is not in the bundle"):
        build.build_connect_bundle(build.load_profile(), tmp_path / "bundle", named, root=checkout)
    paths = build.build_connect_bundle(build.load_profile(), tmp_path / "bundle", "/connect/content/x/connect.yaml", root=checkout)
    assert TEMPLATE in paths


def test_a_folder_that_git_does_not_know_gives_no_bundle(tmp_path, monkeypatch):
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path.parent))
    with pytest.raises(build.BuildError, match="git checkout"):
        build.build_connect_bundle(build.load_profile(), tmp_path / "bundle", TEMPLATE, root=tmp_path)


@pytest.mark.skipif(os.name == "nt", reason="symbolic links")
def test_a_tracked_symbolic_link_stops_the_bundle(tmp_path):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / "link").symlink_to("/etc/hostname")
    subprocess.run(GIT + ["add", "link"], cwd=tmp_path, check=True)
    with pytest.raises(build.BuildError, match="symbolic link"):
        build.copy_tracked(tmp_path, tmp_path / "out")


def test_a_site_entry_for_connect_reaches_no_other_flavour(checkout, tmp_path):
    """The form the deployment page names for a site's own files: a [[file]] entry with flavour = "connect"."""
    profile = build.load_profile()
    profile["file"].append({"src": "release/profile.toml", "dest": "site/our_recipe.yaml", "flavour": "connect"})
    for flavour in build.FLAVOURS:
        stage = tmp_path / flavour
        build.stage_files(profile, flavour, stage, root=checkout)
        assert (stage / "site/our_recipe.yaml").exists() == (flavour == "connect"), flavour
    guide = (ROOT / "docs/deployment/deployment_guide.qmd").read_text(encoding="utf-8")
    section = guide.split("## 7.2", 1)[1].split("\n# ", 1)[0]
    assert '`[[file]]` entry with `flavour = "connect"`' in section and "[[copy]]" not in section


@pytest.mark.parametrize("change", ["unstaged", "staged", "new_staged", "none"])
def test_changes_that_are_not_committed_are_told(tmp_path, monkeypatch, capsys, change):
    tree = _checkout(tmp_path / "app_checkout")
    if change in ("unstaged", "staged"):
        (tree / "app/src/main.py").write_text((tree / "app/src/main.py").read_text(encoding="utf-8") + "\n# changed\n", encoding="utf-8")
    if change == "new_staged":
        _plant(tree, ["app/new_file.py"])
    if change in ("staged", "new_staged"):
        subprocess.run(GIT + ["add", "app"], cwd=tree, check=True)
    monkeypatch.setattr(build, "uv_run", _fake_wheels)
    monkeypatch.setattr(build, "ROOT", tree)
    bundle = build.connect(build.parse_args(["--flavour", "connect", "--out", str(tmp_path / "out")]), build.load_profile())
    version = (bundle / "VERSION.txt").read_text(encoding="utf-8")
    told = build.CONNECT_UNCOMMITTED_WORDS
    assert ("tracked file(s) differ from commit" in capsys.readouterr().out) == (change != "none")
    for key in ("release", "git_commit"):
        line = next(l for l in version.splitlines() if l.startswith(f"{key}: "))
        assert line.endswith(told) == (change != "none"), line


@pytest.mark.skipif(os.name == "nt", reason="symbolic links")
@pytest.mark.parametrize("target", ["elsewhere", "app_checkout/tmpAI/data"])
def test_a_folder_replaced_by_a_link_stops_the_bundle(tmp_path, target):
    tree = tmp_path / "app_checkout"
    _plant(tree, ["data/table.tsv"])
    subprocess.run(["git", "init", "-q"], cwd=tree, check=True)
    subprocess.run(GIT + ["add", "data"], cwd=tree, check=True)
    shutil.rmtree(tree / "data")
    _plant(tmp_path / target, ["table.tsv"])
    (tree / "data").symlink_to(tmp_path / target)
    with pytest.raises(build.BuildError, match="data/table.tsv is reached through a symbolic link") as refused:
        build.copy_tracked(tree, tmp_path / "out")
    assert "\n" not in str(refused.value) and not (tmp_path / "out/data/table.tsv").exists()


@pytest.mark.skipif(os.name == "nt", reason="symbolic links")
@pytest.mark.parametrize("target", ["not_there", "empty"])
def test_a_folder_replaced_by_a_broken_or_empty_link_stops_the_bundle(tmp_path, target):
    """The tracked file is not there behind such a link: it is refused by name, not left out without a word."""
    tree = tmp_path / "app_checkout"
    _plant(tree, ["data/table.tsv"])
    subprocess.run(["git", "init", "-q"], cwd=tree, check=True)
    subprocess.run(GIT + ["add", "data"], cwd=tree, check=True)
    shutil.rmtree(tree / "data")
    (tmp_path / "empty").mkdir()
    (tree / "data").symlink_to(tmp_path / target)
    with pytest.raises(build.BuildError, match="data/table.tsv is reached through a symbolic link"):
        build.copy_tracked(tree, tmp_path / "out")


def test_the_app_starts_from_the_bundle_folder_alone(tmp_path, monkeypatch):
    """Nothing the app needs at start is missing from the list: it is imported with the bundle folder as the only source of the app."""
    monkeypatch.setattr(build, "uv_run", _fake_wheels)
    bundle = tmp_path / "bundle"
    build.build_connect_bundle(build.load_profile(), bundle, TEMPLATE)
    (tmp_path / "data").mkdir()
    settings = tmp_path / "connect.yaml"
    settings.write_text(f"deployment_type: filesystem\ndefault_app_features: pipeline-static\ndefault_data_analysis_recipe: 1_test_data_ST22_dummy\nproject_root: '{bundle}'\n"
                        f"locations:\n  data_analysis_recipes: recipes/\n  user_data: '{tmp_path / 'data'}'\n  gallery: assets/gallery_data/\n", encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if not k.startswith("SPARMVET_")}
    env.update(SPARMVET_DEPLOYMENT=str(settings), SPARMVET_APP_FEATURES="pipeline-static", PYTHONDONTWRITEBYTECODE="1",
               PYTHONPATH=os.pathsep.join([str(bundle), *(str(p) for p in sorted(bundle.glob("libs/*/src")))]))
    own = sorted(p.parent.name for p in ROOT.glob("libs/*/pyproject.toml")) + ["app"]        # every library of the checkout, not only those of the list
    code = f"import importlib, app.src.main\nfor n in {own}: print(n, importlib.import_module(n).__path__[0])"
    done = subprocess.run([sys.executable, "-c", code], cwd=bundle, env=env, capture_output=True, text=True, timeout=300)
    assert done.returncode == 0, done.stdout + done.stderr
    found = dict(line.split(" ", 1) for line in done.stdout.splitlines()[-len(own):])
    assert set(found) == set(own) and not {n: p for n, p in found.items() if not p.startswith(str(bundle))}, found
