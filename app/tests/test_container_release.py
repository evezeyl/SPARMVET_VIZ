"""The container image of the demo: it is built from the release profile (no second list of files), the Dockerfile keeps its promises, and the start-up logic
of the image (which settings, which folders, what the start text says) behaves.

Headless and offline: building the image and starting it is `assets/scripts/smoke_release_image.py` (needs podman or docker and a browser), run by the
release makers and by the workflow `.github/workflows/portable-release.yml` (Linux runner only).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_container_release.py -q
"""
from __future__ import annotations

import importlib.util
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


build = _load("build_portable_release", ROOT / "assets" / "scripts" / "build_portable_release.py")
launch = _load("launch", ROOT / "release" / "launch.py")                      # container_start.py does `import launch`
cstart = _load("container_start", ROOT / "release" / "container_start.py")
DOCKERFILE = (ROOT / "assets" / "containers" / "Dockerfile").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def profile():
    return build.load_profile()


def _stage(profile, flavour, tmp_path_factory):
    stage = tmp_path_factory.mktemp(flavour) / "sparmvet-demo"
    stage.mkdir()
    build.stage_files(profile, flavour, stage)
    return stage


@pytest.fixture(scope="module")
def container_stage(profile, tmp_path_factory):
    return _stage(profile, "container", tmp_path_factory)


@pytest.fixture(scope="module")
def source_stage(profile, tmp_path_factory):
    return _stage(profile, "source", tmp_path_factory)


def files_of(stage: Path) -> set:
    return {p.relative_to(stage).as_posix() for p in stage.rglob("*") if p.is_file()}


# ---- one list of what ships -------------------------------------------------------------------------------------------------------------------------------------

def test_the_image_holds_the_files_of_the_zip_and_only_its_own_few_more(container_stage, source_stage):
    """No second list: what the container stage has beyond the source zip, and what it lacks, is exactly what the profile names for the container."""
    container, source = files_of(container_stage), files_of(source_stage)
    assert container - source == {"Dockerfile", "container_start.py"}
    assert source - container == {"README.txt", "start-uv.bat", "start-uv.sh", "uv.lock", ".python-version"}, "the container needs no start script of the zip, no lock (it has requirements.txt) and no tester README"
    shared = {f for f in container & source if f != "sparmvet_settings.yaml"}
    for name in sorted(shared)[:400]:
        assert (container_stage / name).read_bytes() == (source_stage / name).read_bytes(), name


def test_what_must_not_ship_is_not_in_the_image_context(container_stage):
    shipped = files_of(container_stage)
    assert not [f for f in shipped if "/tests/" in f or f.startswith(("app/tests", "testing/", ".claude", "FOR_EVE", "tmpAI", "USER_DIRECTORY", "docs/", ".git"))]
    assert not [f for f in shipped if f.startswith("libs/test_lab")], "no Test Lab"
    assert not [f for f in shipped if f.startswith("config/app_features/") and f != "config/app_features/release.yaml"], "no developer or qa app features"
    assert not [f for f in shipped if "blueprint_standard" in f or f.startswith("config/ui/agents")], "no BLUEPRINT sidebars, no agent prompts"
    cgmlst_files = ("recipes/cgmlst_hamming.yaml", "recipes/cgmlst_hamming_readme.md")    # the recipe and its guide, no data
    assert not [f for f in shipped if "cgmlst" in f.lower() and f not in cgmlst_files], "the cgMLST data is not public: the recipe ships with its guide only"
    assert not [f for f in shipped if f.endswith(".pyc") or "__pycache__" in f or f.endswith((".env", ".key", ".pem"))]
    build.refuse_build_machine_paths(container_stage)


def test_the_requirements_come_from_the_lock_with_hashes(tmp_path):
    assert shutil.which("uv"), "uv is needed to read the lock (the same tool the build uses)"
    count = build.export_requirements(tmp_path / "requirements.txt", ROOT)
    text = (tmp_path / "requirements.txt").read_text(encoding="utf-8")
    assert count >= 50 and "==" in text
    assert text.count("--hash=sha256:") >= count, "every package carries at least one wheel hash"
    assert not text.startswith("#"), "no header: it would name the folder of the build machine"
    assert str(tmp_path) not in text and str(Path.home()) not in text
    for name in ("shiny", "polars", "plotnine"):
        assert re.search(rf"^{name}==", text, re.M), name


def test_the_container_settings_are_the_zip_settings_with_the_container_folders(container_stage, source_stage):
    mine = yaml.safe_load((container_stage / "sparmvet_settings.yaml").read_text(encoding="utf-8"))
    zip_ = yaml.safe_load((source_stage / "sparmvet_settings.yaml").read_text(encoding="utf-8"))
    for key in ("deployment_type", "default_app_features", "listed_data_analysis_recipes"):
        assert mine[key] == zip_[key], key
    assert mine["locations"]["user_data"] == "/sparmvet/my_data/" and mine["locations"]["data_analysis_recipes"] == "/sparmvet/recipes/"
    assert {k: v for k, v in mine["locations"].items() if k not in ("user_data", "data_analysis_recipes")} == {k: v for k, v in zip_["locations"].items() if k not in ("user_data", "data_analysis_recipes")}
    for recipe in mine["listed_data_analysis_recipes"]:
        assert (container_stage / "recipes" / f"{recipe}.yaml").is_file(), recipe


# ---- the Dockerfile -------------------------------------------------------------------------------------------------------------------------------------------------

def test_the_dockerfile_pins_its_base_by_digest_and_runs_as_a_user_who_is_not_root():
    assert re.search(r"^FROM python:3\.14-slim@sha256:[0-9a-f]{64}$", DOCKERFILE, re.M)
    assert re.search(r"^USER 10001:10001$", DOCKERFILE, re.M)
    assert re.search(r'^ENTRYPOINT \["python", "-I", "-X", "utf8", "-B", "-u", "/sparmvet/app/container_start\.py"\]$', DOCKERFILE, re.M), "python runs isolated (D-1081)"
    assert "--require-hashes" in DOCKERFILE and "--only-binary" in DOCKERFILE


def test_the_dockerfile_copies_only_the_build_context_and_names_no_file_of_the_repository():
    copies = re.findall(r"^COPY (.+)$", DOCKERFILE, re.M)
    assert copies == ["requirements.txt /tmp/requirements.txt", ". /sparmvet/app"], copies
    for stale in ("generator_utils", "viz_gallery", "libs/", "pip install .", "texlive", "quarto", "PYTHONPATH"):
        assert stale not in "\n".join(l for l in DOCKERFILE.splitlines() if not l.lstrip().startswith("#")), f"the Dockerfile still mentions {stale}"


def test_the_dockerfile_holds_no_secret_and_no_path_of_a_machine():
    code = "\n".join(line for line in DOCKERFILE.splitlines() if not line.lstrip().startswith("#"))
    assert not re.search(r"(?i)(password|secret|token|api[_-]?key)\s*=", code)
    assert str(Path.home()) not in DOCKERFILE and "/home/" not in code


def test_the_image_has_a_context_only_the_profile_can_fill():
    ignore = (ROOT / ".dockerignore").read_text(encoding="utf-8")
    active = [l for l in ignore.splitlines() if l and not l.startswith("#")]
    assert active == ["*"], "a build from the root of the repository must send nothing (no USER_DIRECTORY, no .git, no tmpAI)"


def test_the_profile_gives_the_container_its_own_files_by_flavour(profile):
    named = {i["dest"]: i for i in profile["file"] if i.get("flavour") == "container"}
    assert set(named) == {"sparmvet_settings.yaml", "container_start.py", "Dockerfile"}
    assert named["Dockerfile"]["src"] == "assets/containers/Dockerfile"
    assert build.ships_in({"flavour": ["full", "source"]}, "source") and not build.ships_in({"flavour": ["full", "source"]}, "container")
    assert build.ships_in({}, "container") and build.ships_in({"flavour": "container"}, "container") and not build.ships_in({"flavour": "container"}, "full")


# ---- which settings, which folders ------------------------------------------------------------------------------------------------------------------------------

def test_the_settings_named_by_the_environment_win_then_the_mounted_file_then_the_default(tmp_path):
    named = tmp_path / "mine.yaml"
    named.write_text("locations: {}\n")
    mounted = tmp_path / "mounted.yaml"
    mounted.write_text("locations: {}\n")
    default = tmp_path / "default.yaml"
    assert cstart.choose_settings({"SPARMVET_DEPLOYMENT": str(named)}, mounted, default)[0] == named
    assert cstart.choose_settings({}, mounted, default)[0] == mounted
    chosen, why = cstart.choose_settings({}, tmp_path / "nothing.yaml", default)
    assert chosen == default and "built into the image" in why


def test_a_named_settings_file_that_is_not_in_the_container_is_said_in_plain_words(tmp_path):
    with pytest.raises(cstart.StartError, match="Mount your settings file"):
        cstart.choose_settings({"SPARMVET_DEPLOYMENT": str(tmp_path / "gone.yaml")}, tmp_path / "m.yaml", tmp_path / "d.yaml")


def test_missing_demo_recipe_files_are_added_and_existing_files_are_never_overwritten(tmp_path):
    shipped = tmp_path / "shipped"
    (shipped / "r").mkdir(parents=True)
    (shipped / "r" / "part.yaml").write_text("a: 1\n")
    (shipped / "r.yaml").write_text("id: r\n")
    empty = tmp_path / "empty"
    empty.mkdir()
    assert cstart.seed_recipes(shipped, empty) == ["r", "r.yaml"]
    assert (empty / "r" / "part.yaml").read_text() == "a: 1\n" and (empty / "r.yaml").is_file()
    assert cstart.seed_recipes(shipped, empty) is None, "the second start finds recipes and copies nothing"
    mine = tmp_path / "mine"
    mine.mkdir()
    (mine / "my_recipe.yaml").write_text("id: mine\n")
    assert cstart.seed_recipes(shipped, mine) == ["r", "r.yaml"] and sorted(p.name for p in mine.iterdir()) == ["my_recipe.yaml", "r", "r.yaml"], "the user's own recipe stays, the missing demo files are added"
    old = tmp_path / "old_image"
    (old / "r").mkdir(parents=True)
    (old / "r.yaml").write_text("id: r\nedited: true\n")
    assert cstart.seed_recipes(shipped, old) is None or "r.yaml" not in cstart.seed_recipes(shipped, old)
    assert (old / "r.yaml").read_text() == "id: r\nedited: true\n", "an edited recipe is never overwritten"
    older = tmp_path / "older_image"
    older.mkdir()
    (older / "r.yaml").write_text("id: r\nedited: true\n")
    assert cstart.seed_recipes(shipped, older) == ["r"] and (older / "r.yaml").read_text() == "id: r\nedited: true\n" and (older / "r" / "part.yaml").is_file()
    missing = tmp_path / "new" / "deeper"
    assert cstart.seed_recipes(shipped, missing) == ["r", "r.yaml"] and (missing / "r.yaml").is_file()
    assert cstart.seed_recipes(shipped, shipped) is None, "the shipped folder is never copied onto itself"


def test_a_recipes_folder_that_cannot_be_filled_is_said_in_plain_words(tmp_path):
    shipped = tmp_path / "shipped"
    shipped.mkdir()
    (shipped / "r.yaml").write_text("id: r\n")
    blocker = tmp_path / "a_file"
    blocker.write_text("x")
    with pytest.raises(cstart.StartError, match="keep-id:uid=10001"):
        cstart.seed_recipes(shipped, blocker / "recipes")


MOUNTINFO = ("22 1 0:21 / / rw - overlay overlay rw\n"
             "30 22 8:2 /home/u/my_data /sparmvet/my_data rw,relatime - ext4 /dev/sda2 rw\n"
             "31 22 8:2 /home/u/my\\040recipes /sparmvet/my\\040recipes ro - ext4 /dev/sda2 rw\n"
             "32 22 0:25 / /proc rw - proc proc rw\n")


def test_the_mount_points_are_read_from_the_mount_table_including_spaces():
    points = cstart.mount_points(MOUNTINFO)
    assert {"/", "/sparmvet/my_data", "/sparmvet/my recipes", "/proc"} <= points
    assert cstart.is_kept_outside(Path("/sparmvet/my_data"), points) is True
    assert cstart.is_kept_outside(Path("/sparmvet/my_data/sessions"), points) is True, "a folder inside a mounted folder is outside the container too"
    assert cstart.is_kept_outside(Path("/sparmvet/recipes"), points) is False, "the root of the container is not a mount that keeps files"
    assert cstart.is_kept_outside(Path("/sparmvet/my_dataset"), points) is False, "a name that only starts like a mount point"
    assert cstart.is_kept_outside(Path("/x"), None) is None


def test_the_start_text_says_address_stop_folders_and_whether_they_are_kept():
    locations = {"user_data": Path("/sparmvet/my_data"), "data_analysis_recipes": Path("/sparmvet/recipes")}
    text = cstart.container_banner(8000, locations, "the settings built into the image", ["a.yaml", "a.data.yaml", "a"], cstart.mount_points(MOUNTINFO), "(release 1)")
    assert "http://127.0.0.1:8000" in text and "0.0.0.0:8000" in text and "docker stop" in text and "Ctrl+C" in text
    assert "/sparmvet/my_data   (kept outside the container" in text
    assert "/sparmvet/recipes   (NOT mounted" in text and "LOST when the container is removed" in text and "-v <a folder of your computer>:/sparmvet/recipes" in text
    assert "that were missing in your recipes folder were added: a.yaml, a.data.yaml, a." in text and "(release 1)" in text
    assert "not known here" in cstart.container_banner(8000, locations, "s", None, None)


def test_the_start_in_a_staged_copy_with_mounted_style_folders(container_stage, tmp_path):
    """The real entry point with --check, in a copy of the staged files, with settings that name folders outside the copy: the empty recipes folder is filled, the data folder is made, the text is printed."""
    work = tmp_path / "app"
    shutil.copytree(container_stage, work)
    mine = tmp_path / "mine"
    settings = mine / "s.yaml"
    mine.mkdir()
    settings.write_text(yaml.safe_dump({"deployment_type": "filesystem", "default_app_features": "release", "listed_data_analysis_recipes": ["1_test_data_ST22_dummy"],
                                        "locations": {"user_data": str(tmp_path / "my_data"), "data_analysis_recipes": str(tmp_path / "recipes"), "gallery": "assets/gallery_data/"}}))
    env = {**os.environ, "PYTHONUTF8": "1", "SPARMVET_DEPLOYMENT": str(settings)}
    result = subprocess.run([sys.executable, str(work / "container_start.py"), "--check"], capture_output=True, text=True, timeout=120, env=env, cwd=tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr
    assert (tmp_path / "my_data").is_dir() and (tmp_path / "recipes" / "1_test_data_ST22_dummy.yaml").is_file()
    assert "0.0.0.0:8000" in result.stdout and str(tmp_path / "my_data") in result.stdout and "your file, named by SPARMVET_DEPLOYMENT" in result.stdout
    again = subprocess.run([sys.executable, str(work / "container_start.py"), "--check"], capture_output=True, text=True, timeout=120, env=env, cwd=tmp_path)
    assert "were missing in your recipes folder were added" not in again.stdout, "the second start finds the recipes and adds nothing"


def test_an_unwritable_data_folder_tells_how_to_run_the_container(tmp_path):
    blocker = tmp_path / "a_file"
    blocker.write_text("x")
    message = launch.check_writable(blocker / "inside", cstart.RUN_ADVICE)
    assert message and "--userns=keep-id:uid=10001,gid=10001" in message and ":Z" in message and "--user $(id -u):$(id -g)" in message and "sparmvet_settings.yaml" not in message
    assert "--bind <your folder>:/sparmvet/my_data" in message and "read-only" in message, "a read-only image (Apptainer) is told what to bind"
    assert "sparmvet_settings.yaml" in launch.check_writable(blocker / "inside"), "the zip keeps its own advice"


# ---- the build script, container flavour; the smoke script and the guide -----------------------------------------------------------------------------------------

def _args(**changes):
    import argparse
    base = dict(platform=None, flavour="container", profile=build.DEFAULT_PROFILE, out=None, docs="none", docs_site=None, no_precompile=True, keep_stage=False, image=None, engine=None)
    base.update(changes)
    return argparse.Namespace(**base)


@pytest.fixture
def no_downloads(monkeypatch):
    """The three pinned downloads (Quarto, TinyTeX, headless browser) are replaced by a no-op: these tests check the layout and the plain errors of the build, not the
    archives, and a headless test must not need the network (their own tests are in test_release_isolation_quarto.py and the install tests)."""
    for name in ("add_quarto", "add_tinytex", "add_chromium"):
        monkeypatch.setattr(build, name, lambda stage, target, cache: stage)


def test_the_container_build_without_an_image_lays_out_the_context_and_builds_no_zip(tmp_path, no_downloads):
    stage = build.build(_args(out=tmp_path))
    assert stage.name == "sparmvet" and (stage / "Dockerfile").is_file() and (stage / "requirements.txt").is_file() and (stage / "container_start.py").is_file()
    assert "the pinned base image of the Dockerfile" in (stage / "VERSION.txt").read_text() and "linux container" in (stage / "VERSION.txt").read_text()
    assert not list(tmp_path.glob("*.zip")), "the container flavour makes no zip"
    assert not (stage / "python").exists() and not (stage / "start.sh").exists() and not (stage / "uv.lock").exists()


def test_building_an_image_without_podman_or_docker_is_a_plain_error(tmp_path, monkeypatch, no_downloads):
    monkeypatch.setattr(build.shutil, "which", lambda name: None)
    with pytest.raises(build.BuildError, match="Neither podman nor docker"):
        build.find_engine(None)
    with pytest.raises(build.BuildError, match="docker is not on the PATH"):
        build.find_engine("docker")
    with pytest.raises(build.BuildError, match="cannot be built"):
        build.build(_args(out=tmp_path, image="x:y"))


def test_a_failed_image_build_is_a_plain_error_and_keeps_the_context(tmp_path, monkeypatch):
    monkeypatch.setattr(build.shutil, "which", lambda name: "/bin/true")
    monkeypatch.setattr(build.subprocess, "run", lambda *a, **k: (_ for _ in ()).throw(subprocess.CalledProcessError(125, a[0])))
    stage = tmp_path / "ctx" / "sparmvet-demo"
    stage.mkdir(parents=True)
    with pytest.raises(build.BuildError, match="build` failed"):
        build.build_image(stage, _args(image="x:y", engine="podman"), "0.1.0", "abc")
    assert stage.is_dir()


def test_the_guide_gives_the_commands_the_smoke_test_runs():
    """The commands a tester copies and the ones the smoke test runs name the same options; the guide warns about Docker Desktop and says why the port is on 127.0.0.1."""
    guide = (ROOT / "docs" / "deployment" / "_tester_guide.md").read_text(encoding="utf-8")
    smoke = _load("smoke_release_image_for_test", ROOT / "assets" / "scripts" / "smoke_release_image.py") if _importable_smoke() else None
    for needed in ("-p 127.0.0.1:8000:8000", "/sparmvet/my_data", "/sparmvet/recipes", "--userns=keep-id:uid=10001,gid=10001", "--user \"$(id -u):$(id -g)\"", ":Z", "Docker Desktop on Windows needs administrator rights",
                   "SPARMVET_DEPLOYMENT", "lost when the container is removed", "docker load -i"):
        assert needed in guide, needed
    assert "127.0.0.1:{port}:{container_port}" in (ROOT / "assets" / "scripts" / "smoke_release_image.py").read_text(encoding="utf-8")
    if smoke is not None:
        assert smoke.user_options("podman") == ["--userns=keep-id:uid=10001,gid=10001"]


def _importable_smoke() -> bool:
    """The smoke script imports the zip's smoke script by name; its folder must be on the import path for that (it is when the script runs). The test loads the zip's one first."""
    _load("smoke_portable_release", ROOT / "assets" / "scripts" / "smoke_portable_release.py")
    return True


def test_the_smoke_script_refuses_a_start_text_that_lacks_what_the_guide_promises():
    smoke = _load("smoke_release_image_checks", ROOT / "assets" / "scripts" / "smoke_release_image.py") if _importable_smoke() else None
    text = cstart.container_banner(8000, {"user_data": Path("/sparmvet/my_data"), "data_analysis_recipes": Path("/sparmvet/recipes")}, "s", None, {"/sparmvet/my_data"})
    smoke.check_banner(text, "kept outside the container", "NOT mounted", "0.0.0.0:8000")
    with pytest.raises(smoke.SmokeError, match="lacks"):
        smoke.check_banner(text, "a sentence the container does not say")


# ---- publishing the image (workflow), the user page, and running it read-only (Apptainer) ----------------------------------------------------------------------------

WORKFLOW = ROOT / ".github" / "workflows" / "portable-release.yml"
CONTAINER_PAGE = ROOT / "docs" / "deployment" / "container.qmd"


def _workflow() -> dict:
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))


def _steps(job: dict) -> str:
    """All the text of the steps of a job (names, conditions, commands), to look for what a job does."""
    return yaml.safe_dump(job.get("steps", []))


def test_the_image_is_pushed_only_by_a_job_that_runs_only_on_a_release_tag_after_the_smoke_jobs():
    jobs = _workflow()["jobs"]
    publish = jobs["publish-image"]
    assert publish["if"] == "startsWith(github.ref, 'refs/tags/release-') && github.repository == 'NorwegianVeterinaryInstitute/SPARMVET_VIZ'", "the job runs only on a pushed tag release-* at the institute; a manual run is a test and pushes nothing"
    assert set(publish["needs"]) == {"build-and-smoke-test", "container-image"}, "the zips and the image must have passed first"
    for name, job in jobs.items():
        if name != "publish-image":
            assert "push" not in _steps(job).replace("pushed", "").replace("push:", ""), f"{name} must not push anything"
            assert "docker login" not in _steps(job), f"{name} must not log in to a registry"


def test_only_the_publish_job_may_write_packages():
    workflow = _workflow()
    assert workflow["permissions"] == {"contents": "read"}, "the workflow as a whole only reads"
    assert workflow["jobs"]["publish-image"]["permissions"]["packages"] == "write"
    for name, job in workflow["jobs"].items():
        if name != "publish-image":
            assert "packages" not in (job.get("permissions") or {}), name


def test_the_publish_job_smoke_tests_the_image_it_pushes_and_pushes_three_tags_for_one_platform():
    publish = _workflow()["jobs"]["publish-image"]
    text = _steps(publish)
    build = text.index("--image sparmvet-demo:publish")
    smoke = text.index("smoke_release_image.py --image sparmvet-demo:publish")
    push = text.index("docker push")
    assert build < smoke < push, "build once, test those bytes, then push"
    assert text.count("--image sparmvet-demo:publish") == 2 and "--flavour container" in text and text.count("build_portable_release.py") == 1, "the image is built exactly once"
    assert "IMAGE_VERSION" in text and "IMAGE_COMMIT" in text and "latest" in text, "tags: release, commit, latest"
    assert "--platform" not in text and "buildx" not in text, "linux/amd64 only (the runner's own platform): no multi-platform build is claimed"
    assert "secrets.GITHUB_TOKEN" in text and "ghcr.io" in text


def test_docker_hub_is_pushed_only_when_both_secrets_are_set_and_skipped_with_a_notice_otherwise():
    publish = _workflow()["jobs"]["publish-image"]
    assert publish["env"]["DOCKERHUB_USERNAME"] == "${{ secrets.DOCKERHUB_USERNAME }}" and publish["env"]["DOCKERHUB_TOKEN"] == "${{ secrets.DOCKERHUB_TOKEN }}"
    by_name = {step["name"]: step for step in publish["steps"] if "name" in step}
    push = by_name["Push to Docker Hub (linux/amd64)"]
    assert push["if"] == "env.DOCKERHUB_USERNAME != '' && env.DOCKERHUB_TOKEN != ''", "both secrets are needed"
    skipped = by_name["Docker Hub skipped"]
    assert skipped["if"] == "env.DOCKERHUB_USERNAME == '' || env.DOCKERHUB_TOKEN == ''", "the notice is the exact opposite of the push condition"
    assert "::notice::" in skipped["run"] and "DOCKERHUB_USERNAME" in skipped["run"]
    ghcr = by_name["Push to ghcr.io (linux/amd64)"]
    assert "if" not in ghcr, "ghcr.io needs no secret of the owner and is always pushed"
    others = yaml.safe_dump([s for s in WORKFLOW.read_text().splitlines() if "secrets." in s])
    assert set(re.findall(r"secrets\.(\w+)", others)) == {"DOCKERHUB_USERNAME", "DOCKERHUB_TOKEN", "GITHUB_TOKEN"}, "no other secret is read by the workflow"


def test_the_workflow_starts_on_a_release_tag_or_by_hand_and_the_image_has_its_labels():
    on = _workflow()[True]                                  # YAML reads the key `on` as the boolean True
    assert on["push"]["tags"] == ["release-*"] and "workflow_dispatch" in on and "pull_request" not in on
    for label in ("org.opencontainers.image.source=\"https://github.com/evezeyl/SPARMVET_VIZ\"", "org.opencontainers.image.revision=\"${GIT_COMMIT}\"", "org.opencontainers.image.version=\"${APP_VERSION}\""):
        assert label in DOCKERFILE, label


def _dockerfile_mounts() -> set:
    """The folders of the image that are meant to be mounted, from the mkdir line of the Dockerfile."""
    line = next(l for l in DOCKERFILE.splitlines() if "mkdir -p" in l)
    return {m for m in re.findall(r"/sparmvet/[a-z_]+", line)}


def _folders_of_the_image(text: str) -> set:
    """The `/sparmvet/...` folders a page names: a path that starts there, not the middle of a path such as `~/.config/sparmvet/x`."""
    return set(re.findall(r"(?<![\w.~/}-])/sparmvet/[a-z_]+", text))


@pytest.mark.parametrize("text, found", [
    ("`/sparmvet/my_dta`", {"/sparmvet/my_dta"}),
    ('-v "${PWD}/my_data:/sparmvet/my_data"', {"/sparmvet/my_data"}),
    ("--bind x:/sparmvet/wrong", {"/sparmvet/wrong"}),
    ("kept in `~/.config/sparmvet/sandbox_windows/`", set()),
])
def test_a_folder_of_the_image_is_read_from_the_start_of_a_path(text, found):
    assert _folders_of_the_image(text) == found


def test_the_mount_points_in_the_docs_are_the_ones_of_the_dockerfile():
    mounts = _dockerfile_mounts()
    assert mounts == {"/sparmvet/my_data", "/sparmvet/recipes", "/sparmvet/settings"}
    page = CONTAINER_PAGE.read_text(encoding="utf-8")
    howto = (ROOT / "docs" / "deployment" / "release_howto.qmd").read_text(encoding="utf-8")
    guide = (ROOT / "docs" / "deployment" / "_tester_guide.md").read_text(encoding="utf-8")
    for text, name in ((page, "container.qmd"), (howto, "release_howto.qmd"), (guide, "_tester_guide.md")):
        named = _folders_of_the_image(text)
        assert named <= mounts | {"/sparmvet/app"}, f"{name} names a folder the image does not have: {sorted(named - mounts - {'/sparmvet/app'})}"
    assert {"/sparmvet/my_data", "/sparmvet/recipes", "/sparmvet/settings"} <= _folders_of_the_image(page), "the page names every mount point"
    settings = yaml.safe_load((ROOT / "release" / "container_settings.yaml").read_text(encoding="utf-8"))["locations"]
    assert {settings["user_data"].rstrip("/"), settings["data_analysis_recipes"].rstrip("/")} == mounts - {"/sparmvet/settings"}


def test_the_container_page_has_the_run_lines_of_every_way_once():
    page = CONTAINER_PAGE.read_text(encoding="utf-8")
    lines = [l for l in page.splitlines() if l.startswith(("podman run", "docker run", "apptainer run"))]
    assert len(lines) == len(set(lines)) and len(lines) == 8, lines                         # podman, docker rootless, docker, macOS, Windows, apptainer run (the conversion lines are `apptainer build`), and the two examples of the variables (podman, apptainer)
    joined = "\n".join(lines)
    for needed in ("--userns=keep-id:uid=10001,gid=10001", ":Z\"", "--user 0:0", "--user \"$(id -u):$(id -g)\"", "${PWD}/my_data", "--cleanenv", "--containall", "--bind", "--host 127.0.0.1"):
        assert needed in joined, needed
    assert "apptainer build sparmvet.sif docker://ghcr.io/evezeyl/sparmvet-demo:latest" in page
    assert joined.count("-p 127.0.0.1:8000:8000") == 5, "every published port is on this computer only"
    assert page.count("-p 127.0.0.1:9000:9000") >= 1 and "-e SPARMVET_USER_DATA=" in page and "--env SPARMVET_RECIPES_DIR=" in page and "-e SPARMVET_GALLERY_DIR=" in page and "SPARMVET_PORT=9000" in page, "the variables are shown, and the port is published on this computer only"
    for rule in ("wins over the settings file", "where the value came from", "locked_locations", "must be writable", "exports", "--user 12345:12345", "--read-only --tmpfs /tmp", "own sub-address", "raw_data"):
        assert rule in page, rule
    for words in ("Not tested here", "linux/amd64", "Apple Silicon", "administrator rights", "my_data", "recipes"):
        assert words in page, words
    assert "container.qmd" in (ROOT / "docs" / "_quarto.yml").read_text(encoding="utf-8") and "container.qmd" in (ROOT / "docs" / "deployment" / "portable_release.qmd").read_text(encoding="utf-8")
    assert "Run SPARMVET-VIZ in a container" in (ROOT / "docs" / "deployment" / "_tester_guide.md").read_text(encoding="utf-8"), "Way C points to the page"


def test_the_release_howto_gives_the_one_time_steps_of_the_owner():
    howto = (ROOT / "docs" / "deployment" / "release_howto.qmd").read_text(encoding="utf-8")
    for needed in ("DOCKERHUB_USERNAME", "DOCKERHUB_TOKEN", "Read & Write", "Settings, Secrets and variables, Actions", "Change visibility", "release-0.1.0", "linux/amd64"):
        assert needed in howto, needed


def test_what_the_image_writes_outside_the_two_mounted_folders_is_only_in_tmp():
    """The image is meant to run with a read-only file system (Apptainer): the home and the plot-library cache are in /tmp, and the folders the settings name for writing are the two mounts."""
    env = " ".join(l.strip() for l in DOCKERFILE.splitlines())
    assert "HOME=/tmp/sparmvet-home" in env and "MPLCONFIGDIR=/tmp/sparmvet-home/matplotlib" in env and "PYTHONDONTWRITEBYTECODE=1" in env
    settings = yaml.safe_load((ROOT / "release" / "container_settings.yaml").read_text(encoding="utf-8"))["locations"]
    written = {key: value for key, value in settings.items() if key in ("user_data", "data_analysis_recipes")}
    assert all(value.startswith("/sparmvet/") for value in written.values())
    assert {key for key in settings if key not in written} == {"gallery"}, "a new location in the settings must be checked: is it written to?"


def test_the_smoke_script_runs_the_image_read_only_on_request(monkeypatch):
    _importable_smoke()
    smoke = _load("smoke_release_image_readonly", ROOT / "assets" / "scripts" / "smoke_release_image.py")
    seen = []
    monkeypatch.setattr(smoke.subprocess, "run", lambda command, **kw: seen.append(command) or subprocess.CompletedProcess(command, 0, "", ""))
    smoke.run_container("podman", "img", 8765, ["a:/sparmvet/my_data"], None, read_only=True)
    smoke.run_container("podman", "img", 8765, ["a:/sparmvet/my_data"], None)
    assert "--read-only" in seen[0] and seen[0][seen[0].index("--tmpfs") + 1] == "/tmp"
    assert "--read-only" not in seen[1]
    args = smoke.parse_args(["--image", "i", "--work", "w", "--read-only"])
    assert args.read_only and args.runs is None


# ---- Apptainer: no port is published, so the app must not open itself to the network ---------------------------------------------------------------------------------

def test_apptainer_is_recognised_by_its_variables():
    assert cstart.runs_in_apptainer({"APPTAINER_CONTAINER": "/x/sparmvet.sif"}) and cstart.runs_in_apptainer({"SINGULARITY_CONTAINER": "/x/s.sif"})
    assert not cstart.runs_in_apptainer({}) and not cstart.runs_in_apptainer({"APPTAINER_CONTAINER": ""})


def test_the_start_text_tells_the_real_address_when_the_app_listens_on_this_computer_only():
    locations = {"user_data": Path("/sparmvet/my_data"), "data_analysis_recipes": Path("/sparmvet/recipes")}
    private = cstart.container_banner(8003, locations, "s", None, {"/sparmvet/my_data"}, host="127.0.0.1")
    assert "http://127.0.0.1:8003" in private and "listens on 127.0.0.1:8003 (this computer only" in private and "0.0.0.0" not in private
    network = cstart.container_banner(8003, locations, "s", None, None, host="192.0.2.7")
    assert "reached from other computers" in network and "--host 127.0.0.1" in network
    assert "0.0.0.0:8000" in cstart.container_banner(8000, locations, "s", None, None), "the published-port text is unchanged"


def _check_start(container_stage, tmp_path, extra, env_extra):
    work = tmp_path / "app"
    shutil.copytree(container_stage, work)
    settings = tmp_path / "s.yaml"
    settings.write_text(yaml.safe_dump({"deployment_type": "filesystem", "default_app_features": "release", "listed_data_analysis_recipes": ["1_test_data_ST22_dummy"],
                                        "locations": {"user_data": str(tmp_path / "my_data"), "data_analysis_recipes": str(tmp_path / "recipes"), "gallery": "assets/gallery_data/"}}))
    env = {k: v for k, v in os.environ.items() if not k.startswith(("APPTAINER", "SINGULARITY"))} | {"PYTHONUTF8": "1", "SPARMVET_DEPLOYMENT": str(settings)} | env_extra
    return subprocess.run([sys.executable, str(work / "container_start.py"), "--check", *extra], capture_output=True, text=True, timeout=120, env=env, cwd=tmp_path)


def test_under_apptainer_the_app_listens_on_this_computer_only_and_an_option_after_the_image_wins(container_stage, tmp_path):
    result = _check_start(container_stage, tmp_path, [], {"APPTAINER_CONTAINER": "/x/sparmvet.sif"})
    assert result.returncode == 0, result.stdout + result.stderr
    port = re.search(r"http://127\.0\.0\.1:(\d+)", result.stdout)
    assert port and "listens on 127.0.0.1:" in result.stdout and "0.0.0.0" not in result.stdout, result.stdout
    (tmp_path / "again").mkdir()
    chosen = _check_start(container_stage, tmp_path / "again", ["--port", "9123"], {"APPTAINER_CONTAINER": "/x/sparmvet.sif"})
    assert "http://127.0.0.1:9123" in chosen.stdout, chosen.stdout
    (tmp_path / "third").mkdir()
    opened = _check_start(container_stage, tmp_path / "third", ["--host", "0.0.0.0"], {"APPTAINER_CONTAINER": "/x/sparmvet.sif"})
    assert "0.0.0.0:" in opened.stdout, "a person who asks for 0.0.0.0 gets it, and the text says so"


def test_without_apptainer_the_default_is_still_the_published_port(container_stage, tmp_path):
    result = _check_start(container_stage, tmp_path, [], {})
    assert result.returncode == 0 and "0.0.0.0:8000" in result.stdout and "docker stop" in result.stdout, result.stdout


# ---- the variables, the writable recipes folder, any user id (CONTAINER-PATHS-1; D-1096 to D-1101, D-1098, D-1099) ------------------------------------------------

def test_the_variables_set_the_folders_the_address_and_the_port_and_the_start_text_says_where_each_came_from(container_stage, tmp_path):
    mine, recipes, gallery = tmp_path / "var_data", tmp_path / "var_recipes", tmp_path / "var_gallery"
    gallery.mkdir()
    result = _check_start(container_stage, tmp_path, [], {"SPARMVET_USER_DATA": str(mine), "SPARMVET_RECIPES_DIR": str(recipes), "SPARMVET_GALLERY_DIR": str(gallery),
                                                          "SPARMVET_HOST": "127.0.0.1", "SPARMVET_PORT": "9345"})
    assert result.returncode == 0, result.stdout + result.stderr
    text = result.stdout
    assert mine.is_dir() and (recipes / "1_test_data_ST22_dummy.yaml").is_file(), "the folders of the variables are made and the demo recipes are added to the one of the variable"
    assert not (tmp_path / "my_data").exists(), "the folder of the settings file is not used"
    assert f"{mine}   (from the environment variable SPARMVET_USER_DATA)" in text and f"{recipes}   (from the environment variable SPARMVET_RECIPES_DIR)" in text
    assert f"{gallery}   (from the environment variable SPARMVET_GALLERY_DIR)" in text
    assert "(from the environment variable SPARMVET_HOST)" in text and "9345   (from the environment variable SPARMVET_PORT)" in text and "http://127.0.0.1:9345" in text


def test_an_option_after_the_image_wins_over_a_variable_and_a_variable_over_the_default_port(container_stage, tmp_path):
    result = _check_start(container_stage, tmp_path, ["--port", "9777"], {"SPARMVET_PORT": "9345"})
    assert "9777   (from the option --port of the start)" in result.stdout, result.stdout
    (tmp_path / "b").mkdir()
    published = _check_start(container_stage, tmp_path / "b", [], {"SPARMVET_PORT": "9345"})
    assert "0.0.0.0:9345" in published.stdout and "-p 127.0.0.1:<host port>:9345" in published.stdout and "from the default" in published.stdout, published.stdout   # the host is still the default
    (tmp_path / "c").mkdir()
    plain = _check_start(container_stage, tmp_path / "c", [], {})
    assert "8000   (from the default)" in plain.stdout and "0.0.0.0   (from the default)" in plain.stdout and "(from the settings file" in plain.stdout


def test_a_bad_port_and_a_folder_that_does_not_exist_stop_the_start_in_plain_words(container_stage, tmp_path):
    bad = _check_start(container_stage, tmp_path, [], {"SPARMVET_PORT": "http"})
    assert bad.returncode == 2 and "not a number" in bad.stdout, bad.stdout + bad.stderr
    (tmp_path / "b").mkdir()
    gone = _check_start(container_stage, tmp_path / "b", [], {"SPARMVET_GALLERY_DIR": str(tmp_path / "no_such_gallery")})
    assert gone.returncode == 2 and "the Gallery examples" in gone.stdout and "no_such_gallery" in gone.stdout, gone.stdout + gone.stderr


def test_a_recipes_folder_that_is_not_writable_stops_the_start_even_when_nothing_is_missing(container_stage, tmp_path):
    """D-1098: before, a read-only recipes folder that already held every demo recipe was accepted."""
    recipes = tmp_path / "ro_recipes"
    shutil.copytree(container_stage / "recipes", recipes)
    os.chmod(recipes, 0o555)
    try:
        if os.access(recipes, os.W_OK):
            pytest.skip("the tests run as a user for whom a folder without the write bit is writable (root)")
        result = _check_start(container_stage, tmp_path, [], {"SPARMVET_RECIPES_DIR": str(recipes)})
    finally:
        os.chmod(recipes, 0o755)
    assert result.returncode == 2 and "cannot write" in result.stdout and "must be writable" in result.stdout and "SPARMVET_RECIPES_DIR" in result.stdout, result.stdout + result.stderr


def test_the_folders_the_programs_write_in_are_made_and_a_read_only_tmp_is_told(tmp_path, monkeypatch):
    home = tmp_path / "h"
    cstart.ensure_runtime_folders({"HOME": str(home), "XDG_CACHE_HOME": str(home / ".cache"), "XDG_DATA_HOME": str(home / ".local" / "share"), "MPLCONFIGDIR": str(home / "mpl")})
    assert (home / ".cache").is_dir() and (home / ".local" / "share").is_dir() and (home / "mpl").is_dir()
    blocker = tmp_path / "a_file"
    blocker.write_text("x")
    with pytest.raises(cstart.StartError, match="XDG_CACHE_HOME") as error:
        cstart.ensure_runtime_folders({"XDG_CACHE_HOME": str(blocker / "cache")})
    assert "--tmpfs /tmp" in str(error.value)
    with pytest.raises(cstart.StartError, match="TMPDIR"):
        cstart.ensure_runtime_folders({"TMPDIR": str(blocker)})
    def no_temporary_file(directory):
        raise OSError(30, "Read-only file system")
    monkeypatch.setattr(cstart, "make_temporary_file", no_temporary_file)
    with pytest.raises(cstart.StartError, match="no temporary folder it can write in"):
        cstart.ensure_runtime_folders({})


def test_the_dockerfile_puts_every_folder_a_program_writes_in_under_tmp_so_that_any_user_id_works():
    env = " ".join(l.strip() for l in DOCKERFILE.splitlines())
    for needed in ("HOME=/tmp/sparmvet-home", "XDG_CACHE_HOME=/tmp/sparmvet-home/.cache", "XDG_CONFIG_HOME=/tmp/sparmvet-home/.config", "XDG_DATA_HOME=/tmp/sparmvet-home/.local/share"):
        assert needed in env, needed
    assert "EXPOSE 8000" in env
