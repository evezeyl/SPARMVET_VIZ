#!/usr/bin/env python3
"""Smoke test of the demo image run with Apptainer (D-1083, D-1084): the Apptainer image is the Docker image converted, run on a HOSTILE computer.

The image is converted the way the guide says (docs/deployment/container.qmd):
  - from a local image (before it is published): `podman save --format oci-archive` (or `docker save`), then `apptainer build x.sif oci-archive://x.tar`;
  - from the registry (once published): `apptainer build x.sif docker://ghcr.io/<owner>/sparmvet-demo:<tag>` (--docker-url).
Apptainer binds the home folder of the computer into the container and passes the environment, so the test gives it a HOSTILE home (`--home`: a user site-packages with decoy
polars and matplotlib) and a PYTHONPATH with a decoy plotnine, and then:
  1  the hostile setup is real: the decoys are visible inside the container (otherwise the test would prove nothing)
  2  `--isolation-report` with the careless command (no --cleanenv, no --containall) and with the documented one: every import-path entry and library is inside the image, the
     versions are those of uv.lock, no decoy was imported
  3  the documented command starts the app: the page, /docs and the vendored scripts answer, the demo recipe opens, an audit step is added, the export holds a rendered report.html
     (Quarto is in the image), the session is written in the bound folder of this computer, and the process has mapped nothing of the hostile computer
  4  the careless command starts the app too, and its process has mapped nothing of the hostile computer either
  5  (CONTAINER-PATHS-1) the variables: the folders (user data, recipes, a Gallery bound READ-ONLY) and the port set by `--env SPARMVET_...` with no `--host` and no `--port` after the image;
     the start text names the origin of every value, the app listens on this computer only, the demo opens, an export is downloaded and also written in the exports folder of the bound folder
It cannot prove: Apptainer versions other than the one found, a cluster file system, SELinux or AppArmor profiles of a company.

Needs: apptainer, podman or docker (only for the local conversion), the image (build_portable_release.py --flavour container --image NAME:TAG), uv (to read uv.lock) and Playwright with
Chromium in the Python that runs this script unless --no-browser-check is given.
Example: ./.venv/bin/python assets/scripts/smoke_release_apptainer.py --image sparmvet-demo:dev --work tmpAI/smoke_apptainer
Exit code 0 = everything passed; otherwise the first failed step is printed with the end of the app's output.
"""
from __future__ import annotations

import argparse
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict, Iterable, List, Optional

from smoke_portable_release import (RECIPE, SmokeError, check_nothing_external, check_vendor_files, export_and_check_report, get, isolation_problems, locked_versions,
                                    make_decoys, read_isolation_report, tail)
from smoke_release_image import (check_banner, check_export_copy, check_origin_lines, choose_recipe, first_session_flow, open_group, engine_of, idle)

APP = "SPARMVET-VIZ_APP"


def build_sif(sif: Path, image: Optional[str], docker_url: Optional[str], engine: Optional[str]) -> None:
    """Convert the Docker image to an Apptainer image file (D-1084): from the registry, or from a local image through an OCI archive."""
    if docker_url:
        subprocess.run(["apptainer", "build", str(sif), docker_url], check=True, capture_output=True, text=True, encoding="utf-8")
        return
    program = engine_of(engine)
    archive = sif.with_suffix(".tar")
    save = [program, "save", "--format", "oci-archive", "-o", str(archive), image] if program == "podman" else [program, "save", "-o", str(archive), image]
    subprocess.run(save, check=True, capture_output=True, text=True, encoding="utf-8")
    try:
        subprocess.run(["apptainer", "build", str(sif), f"oci-archive://{archive}" if program == "podman" else f"docker-archive://{archive}"], check=True, capture_output=True, text=True, encoding="utf-8")
    finally:
        archive.unlink(missing_ok=True)


def documented(binds: List[str], extra: Iterable[str] = ()) -> List[str]:
    """The command of the guide: --cleanenv --containall and the two binds (the hostile --home is the only addition)."""
    return ["apptainer", "run", "--cleanenv", "--containall", *extra, *binds]


def careless(binds: List[str], extra: Iterable[str] = ()) -> List[str]:
    """What someone types who does not read the guide: the binds only (they are needed to write anything), nothing that keeps the computer out."""
    return ["apptainer", "run", *extra, *binds]


def hostile_env(decoys: dict) -> Dict[str, str]:
    return {**os.environ, "PYTHONPATH": decoys["env"]["PYTHONPATH"], "VIRTUAL_ENV": str(decoys["folders"][2])}


def report_of(command: List[str], sif: Path, env: dict) -> dict:
    result = subprocess.run([*command, str(sif), "--isolation-report"], capture_output=True, text=True, encoding="utf-8", env=env, timeout=300)
    return read_isolation_report(result.stdout + result.stderr)


def check_hostile_is_real(sif: Path, decoys: dict, env: dict) -> None:
    """Control: without the protection a leak is possible here: the decoys are inside the container and the PYTHONPATH reaches it."""
    home = decoys["folders"][0]
    result = subprocess.run(["apptainer", "exec", "--home", str(home), str(sif), "sh", "-c",
                             "ls $HOME/.local/lib/python*/site-packages/polars/__init__.py; printenv PYTHONPATH"], capture_output=True, text=True, encoding="utf-8", env=env)
    if "polars/__init__.py" not in result.stdout or str(decoys["folders"][2]) not in result.stdout:
        raise SmokeError("The hostile computer is not visible inside the container, so this test would prove nothing:\n" + result.stdout + result.stderr)


def find_app_pid(timeout: float = 30) -> int:
    """The Python process that runs container_start.py (on this computer's /proc: Apptainer does not hide it)."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        for entry in Path("/proc").iterdir():
            if entry.name.isdigit():
                try:
                    if b"container_start.py" in (entry / "cmdline").read_bytes():
                        return int(entry.name)
                except OSError:
                    continue
        time.sleep(0.5)
    raise SmokeError("The app process (container_start.py) was not found.")


def check_maps(pid: int, forbidden: List[str]) -> None:
    """None of the files the running app has mapped may be under the hostile folders."""
    text = (Path("/proc") / str(pid) / "maps").read_text(encoding="utf-8", errors="replace")
    outside = sorted({line.split()[-1] for line in text.splitlines() if line.split() and any(line.split()[-1].startswith(f) for f in forbidden)})
    if outside:
        raise SmokeError(f"The running app has loaded files of the hostile computer: {outside[:5]}")
    if "/usr/local/lib/python3.14/site-packages" not in text:
        raise SmokeError("The process read has mapped no library of the image's site-packages: the wrong process.")


def start_app(command: List[str], sif: Path, port: int, env: dict, log: Path) -> subprocess.Popen:
    sink = open(log, "w", encoding="utf-8")
    return subprocess.Popen([*command, str(sif), "--host", "127.0.0.1", "--port", str(port)], stdout=sink, stderr=subprocess.STDOUT, env=env, start_new_session=True)


def start_app_plain(command: List[str], sif: Path, env: dict, log: Path) -> subprocess.Popen:
    """The start with nothing after the image: the address and the port come from the variables (or the defaults of Apptainer)."""
    sink = open(log, "w", encoding="utf-8")
    return subprocess.Popen([*command, str(sif)], stdout=sink, stderr=subprocess.STDOUT, env=env, start_new_session=True)


def variables_run(work: Path, sif: Path, env: dict, port: int, timeout: float, browser: bool) -> None:
    """Step 5: the folders and the port by variables (`--env`), the Gallery bound read-only, no `--host` and no `--port`."""
    data, recipes, gallery = work / "var_data", work / "var_recipes", work / "var_gallery"
    for folder in (data, recipes):
        folder.mkdir(parents=True)
    shutil.copytree(Path(__file__).resolve().parents[2] / "assets" / "gallery_data", gallery)
    binds = ["--bind", f"{data}:/data/user", "--bind", f"{recipes}:/data/recipes", "--bind", f"{gallery}:/data/gallery:ro"]
    variables = ["--env", "SPARMVET_USER_DATA=/data/user", "--env", "SPARMVET_RECIPES_DIR=/data/recipes", "--env", "SPARMVET_GALLERY_DIR=/data/gallery", "--env", f"SPARMVET_PORT={port}"]
    log = work / "app_variables.log"
    process = start_app_plain(documented(binds, variables), sif, env, log)
    url = f"http://127.0.0.1:{port}"
    try:
        wait_for_page(url + "/", process, log, timeout)
        text = log.read_text(encoding="utf-8", errors="replace")
        check_origin_lines(text, "/data/user", "/data/recipes", "/data/gallery", str(port), "127.0.0.1", "default")
        print(f"[5] the variables: the start text names the origin of every value; the app listens on 127.0.0.1:{port} (the default address of Apptainer, the port of the variable)")
        if not (recipes / f"{RECIPE}.yaml").is_file():
            raise SmokeError(f"The recipes folder {recipes} of the variable was not filled with the demo recipes.")
        if browser:
            downloaded: List[bytes] = []
            first_session_flow(url, False, work / "smoke_variables.png", export=True, formats=("html",), collected=downloaded)
            check_export_copy(data, downloaded)
            print("[5] the demo opened with a read-only Gallery, the export was downloaded and is also in the exports folder of the bound folder with the same bytes")
    finally:
        stop_app(process)


def stop_app(process: subprocess.Popen) -> None:
    if process.poll() is None:
        os.killpg(process.pid, signal.SIGTERM)
        try:
            process.wait(timeout=30)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)


def wait_for_page(url: str, process: subprocess.Popen, log: Path, timeout: float) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if process.poll() is not None:
            raise SmokeError(f"The app stopped with exit code {process.returncode} before the page answered.\n{tail(log)}")
        if get(url) == 200:
            return
        time.sleep(1)
    raise SmokeError(f"The page {url} did not answer within {timeout:.0f} s.\n{tail(log)}")


def browser_flow(url: str) -> int:
    from playwright.sync_api import sync_playwright
    from smoke_portable_release import local_only_page
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            page = local_only_page(browser)
            choose_recipe(page, url)
            page.wait_for_selector("#example_data_continue", timeout=240_000)
            page.locator("#example_data_continue").click()
            open_group(page)
            from smoke_release_image import add_audit_step
            add_audit_step(page)
            size = export_and_check_report(page, in_container=True)
            check_nothing_external(page)
            return size
        finally:
            browser.close()


def parse_args(argv: Optional[Iterable[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--image", help="a local image to convert, for example sparmvet-demo:dev (podman or docker save, then apptainer build)")
    source.add_argument("--docker-url", help="the published image to convert, for example docker://ghcr.io/<owner>/sparmvet-demo:<tag>")
    source.add_argument("--sif", type=Path, help="an Apptainer image file that is already made")
    parser.add_argument("--work", type=Path, required=True, help="a fresh folder (must be empty or absent)")
    parser.add_argument("--engine", choices=("podman", "docker"), default=None, help="for --image: the program that saves the image (default: podman if found, else docker)")
    parser.add_argument("--port", type=int, default=8766, help="the port on this computer (default: %(default)s)")
    parser.add_argument("--timeout", type=float, default=300, help="seconds to wait for the page (default: %(default)s)")
    parser.add_argument("--no-browser-check", action="store_true", help="only request the page and check the files; do not open the recipe or export")
    return parser.parse_args(list(argv) if argv is not None else None)


def run(args: argparse.Namespace) -> None:
    if not shutil.which("apptainer"):
        raise SmokeError("apptainer is not on the PATH.")
    work = args.work.resolve()
    if work.exists() and any(work.iterdir()):
        raise SmokeError(f"{work} is not empty: the smoke test starts from a fresh folder.")
    my_data, recipes = work / "my_data", work / "recipes"
    for folder in (my_data, recipes):
        folder.mkdir(parents=True)
    sif = args.sif or work / "sparmvet.sif"
    if not args.sif:
        build_sif(sif, args.image, args.docker_url, args.engine)
        print(f"converted to {sif} ({sif.stat().st_size / 1024 / 1024:.0f} MB)")
    decoys = make_decoys(work / "_hostile_computer")
    env = hostile_env(decoys)
    home = decoys["folders"][0]
    binds = ["--bind", f"{my_data}:/sparmvet/my_data", "--bind", f"{recipes}:/sparmvet/recipes"]
    hostile_home = ["--home", str(home)]
    forbidden = [str(decoys["folders"][0]), str(decoys["folders"][1]), str(decoys["folders"][2])]
    check_hostile_is_real(sif, decoys, env)
    print("[1] the hostile computer is real: its decoys and its PYTHONPATH are visible inside the container")
    locked = locked_versions()
    for label, command in (("careless command", careless(binds, hostile_home)), ("documented command", documented(binds, hostile_home))):
        problems = isolation_problems(report_of(command, sif, env), ["/sparmvet", "/usr/local"], locked, [Path("/hostile"), *decoys["folders"]])
        if problems:
            raise SmokeError(f"The image is not isolated from the computer ({label}):\n  " + "\n  ".join(problems))
        print(f"[2] {label}: every import-path entry and library is inside the image, the versions are those of uv.lock, no decoy was imported")
    # the documented command, as written in the guide (no hostile home: --containall gives the container a home of its own), starts the app
    log = work / "app_documented.log"
    process = start_app(documented(binds), sif, args.port, env, log)
    url = f"http://127.0.0.1:{args.port}"
    try:
        wait_for_page(url + "/", process, log, args.timeout)
        print(f"[3] the documented command: the page answers at {url}/")
        if get(url + "/docs/index.html") != 200:
            raise SmokeError("The documentation link target /docs/index.html does not answer 200.")
        check_vendor_files(url)
        check_maps(find_app_pid(), forbidden)
        print("[3] documentation and vendored scripts answer; the running app has loaded nothing of the hostile computer")
        if not args.no_browser_check:
            size = browser_flow(url)
            print(f"[3] the demo recipe opened, an audit step was added, the export holds a rendered report.html ({size} bytes) from the Quarto of the image")
            if not list((my_data / APP / "sessions").glob("s_*/audits/*/audit_*.json")):
                raise SmokeError(f"No session with its audit save was written in the bound folder {my_data} of this computer.")
            print("[3] the session and its audit step were written in the bound folder of this computer")
    finally:
        stop_app(process)
    # the careless command with the hostile home: the app itself, not only the report
    log = work / "app_careless.log"
    process = start_app(careless(binds, hostile_home), sif, args.port, env, log)
    try:
        wait_for_page(url + "/", process, log, args.timeout)
        check_maps(find_app_pid(), forbidden)
        if decoys["marker"].exists():
            raise SmokeError(f"A decoy library of the computer was imported: {decoys['marker'].read_text(encoding='utf-8')}")
        print("[4] the careless command: the app runs and has loaded nothing of the hostile computer")
    finally:
        stop_app(process)
    variables_run(work, sif, env, args.port + 1, args.timeout, not args.no_browser_check)
    print("SMOKE TEST PASSED")


def main(argv: Optional[Iterable[str]] = None) -> int:
    try:
        run(parse_args(argv))
    except (SmokeError, subprocess.CalledProcessError) as error:
        detail = (error.stderr or error.stdout) if isinstance(error, subprocess.CalledProcessError) else ""
        print(f"SMOKE TEST FAILED: {error} {detail}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
