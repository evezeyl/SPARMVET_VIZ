#!/usr/bin/env python3
"""Install test of the portable release in clean Linux containers (Phase B of the sandbox install tests; docs/deployment/release_howto.qmd, section "Install tests in a sandbox").

For each distribution (default: Ubuntu 24.04 and 22.04, Debian 12, Fedora 43) it builds a plain image (the distribution plus `unzip`, `curl` and `ca-certificates`: what
the tester guide assumes a Linux computer has, and nothing else), starts it as an ORDINARY user (never root, rootless podman, no sudo), and does what the tester guide says:
unzip the full zip into a folder with a space in its name, run ./start.sh, read the start text, use the app in a browser, stop it, start it again; then the uv way.
The browser is Chromium on THIS computer (Playwright), driving the app in the container through the host network (the app listens on 127.0.0.1 only, as in the release).

Scenarios per distribution (each is a section of the report; a FAIL in one does not stop the others):
  glibc        what the machine is (os-release, glibc version, user id), that the zip needs nothing else
  unzip        `unzip` of the full zip into a folder whose name holds a space, the time, the size
  start        ./start.sh with nothing else: the start text (address, folders), the page answers, the process is not root
  walk         the browser walk of sandbox_walk.py, first part (docs, HOME, demo recipe, export, audit step, Gallery, figshare, cgMLST)
  restart      stop (Ctrl+C), start again: sessions are listed, Continue restores the audit step, export with the audit step (walk, second part)
  busy-port    port 8000 is taken by another program: the app takes the next free port and says so
  folders      user_data and the recipes in other folders (a name with a space, a missing folder, a read-only folder), the example settings (examples/README.txt)
  update       the same zip unzipped into a NEW folder, my_data copied over: the sessions are still there (the update steps of the guide)
  read-only    the release folder is read-only (unzipped by someone else): the start text says what to do
  offline      the container has NO network (its default route is removed): the full zip must work
  fonts        the text of the lineage diagrams (D-1123): the bundled browser draws text on this bare system through the font of the zip (dark pixels of a screenshot and of a Word diagram made
               by the release's own Quarto), and the same diagram under an empty font environment has none (so the check can fail)
  uv           the uv way: install uv as the user (internet), unzip the small source zip, ./start-uv.sh (downloads Python and the libraries), the walk

Needs: podman (rootless), Playwright with Chromium in the Python that runs this script, internet for the images and the uv scenario. It builds only local images named
`sparmvet-sbx-*` and removes them and its containers at the end (--keep keeps them). It never uses sudo and changes nothing outside the work folder and podman's own storage.
Example: ./.venv/bin/python assets/scripts/sandbox_linux.py --zip dist/sparmvet-demo-0.1.0-abc-linux.zip --source-zip dist/sparmvet-demo-0.1.0-abc-source.zip --out tmpAI/sandbox_linux --distros ubuntu:24.04
Exit code 0 = no FAIL anywhere.
"""
from __future__ import annotations

import argparse
import re
import shlex
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Iterable, List, Optional, Tuple

import sandbox_walk as walk

DEFAULT_DISTROS = ["ubuntu:24.04", "ubuntu:22.04", "debian:12", "fedora:43"]
USER = "tester"
APPDIR = "/home/tester/Documents/SPARMVET test"          # a folder with a space, under Documents

FONTS_SNIPPET = r"""
import io, os, subprocess, sys, tempfile, zipfile
from pathlib import Path
from PIL import Image
root = Path(sys.argv[1]); chromium = root / "chromium"; work = Path(tempfile.mkdtemp(prefix="fonts_"))
def dark(png): return sum(1 for v in Image.open(png).convert("L").tobytes() if v < 128)
page = work / "t.html"
page.write_text('<html><body style="margin:0;background:#fff"><p style="font:40px sans-serif">Hello QA canaries</p></body></html>')
env = {"PATH": "/usr/bin:/bin", "HOME": str(work)}
def shot(program, extra_env, name):
    out = work / name
    subprocess.run([str(program), "--headless", "--no-sandbox", "--disable-gpu", f"--screenshot={out}", "--window-size=600,100", page.as_uri()], env={**env, **extra_env}, capture_output=True, timeout=180)
    return dark(out) if out.exists() else -1
print("SCREENSHOT_WITH_FONT", shot(chromium / "run-chrome-headless-shell", {}, "a.png"))
print("SCREENSHOT_NO_FONT", shot(chromium / "chrome-headless-shell", {"LD_LIBRARY_PATH": str(chromium / "lib")}, "b.png"))
bare = work / "bare-browser"; bare.write_text('#!/bin/sh\nexec "%s/chrome-headless-shell" "$@"\n' % chromium); bare.chmod(0o755)
qmd = work / "d.qmd"
qmd.write_text('---\ntitle: t\nformat: docx\n---\n\n```{mermaid}\nflowchart LR\n    a[("WWWW WWWW WWWW source")] --> b("WWWW WWWW WWWW wrangling") --> c{"WWWW WWWW join"} --> d["WWWW WWWW WWWW plot"]\n```\n')
def diagram(browser, name):
    sys.path.insert(0, str(root))
    import quarto_install
    run_env = {**os.environ, "QUARTO_CHROMIUM": str(browser), "HOME": str(work), "XDG_DATA_HOME": str(work / "xdg")}
    quarto_install.put_on_path(root, run_env)      # what launch.py does: Quarto first on the PATH, and the stand-in `which` last when the system has none (D-1124)
    if browser.name == "bare-browser": run_env["LD_LIBRARY_PATH"] = str(chromium / "lib")
    r = subprocess.run(["quarto", "render", str(qmd), "--output", name], cwd=work, env=run_env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
    if not (work / name).exists(): print("QUARTO_FAIL", r.stderr[-300:].replace("\n", " ")); return -1
    with zipfile.ZipFile(work / name) as z:
        media = [n for n in z.namelist() if n.startswith("word/media/")]
        if not media: return -1
        png = work / (name + ".png"); png.write_bytes(z.read(media[0])); return dark(png)
print("DIAGRAM_WITH_FONT", diagram(chromium / "run-chrome-headless-shell", "w.docx"))
print("DIAGRAM_NO_FONT", diagram(bare, "n.docx"))
"""


# For the offline scenario only: the app listens on 127.0.0.1 inside the container (as in the release) and the network helper publishes a port only to the container's own address,
# so a small relay (run with the release's own Python) forwards 0.0.0.0:8001 to 127.0.0.1:<app port>. The app's binding is not changed.
RELAY = ("import socket,sys,threading\n"
         "def pump(a,b):\n"
         " try:\n"
         "  while True:\n"
         "   d=a.recv(65536)\n"
         "   if not d: break\n"
         "   b.sendall(d)\n"
         " except OSError: pass\n"
         " finally:\n"
         "  for s in (a,b):\n"
         "   try: s.shutdown(socket.SHUT_RDWR)\n"
         "   except OSError: pass\n"
         "srv=socket.socket(); srv.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1); srv.bind(('0.0.0.0',8001)); srv.listen(64)\n"
         "while True:\n"
         " c,_=srv.accept()\n"
         " try: u=socket.create_connection(('127.0.0.1',int(sys.argv[1])))\n"
         " except OSError:\n"
         "  c.close(); continue\n"
         " threading.Thread(target=pump,args=(c,u),daemon=True).start(); threading.Thread(target=pump,args=(u,c),daemon=True).start()\n")


class Box:
    """One container of one distribution: run commands in it as the ordinary user, copy files, find the app."""

    def __init__(self, distro: str, work: Path, network: str = "host", name_suffix: str = "", publish: bool = False):
        self.distro = distro
        self.tag = re.sub(r"[^a-z0-9]+", "-", distro.lower()).strip("-")
        self.image = f"sparmvet-sbx-{self.tag}"
        self.name = f"sbx-{self.tag}{name_suffix}"
        self.work, self.network, self.publish = work, network, publish

    def podman(self, *args: str, check: bool = False, timeout: float = 600, user: Optional[str] = None) -> subprocess.CompletedProcess:
        cmd = ["podman", *args]
        return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", timeout=timeout, check=check)

    def build_image(self) -> None:
        """The distribution plus unzip, curl and certificates (what a Linux computer of a tester has), and the user `tester`."""
        if self.podman("image", "exists", self.image).returncode == 0:
            return
        recipe = ("apt" if self.distro.split(":")[0] in ("ubuntu", "debian") else "dnf")
        install = ("RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends unzip curl ca-certificates iproute2 procps && rm -rf /var/lib/apt/lists/*"
                   if recipe == "apt" else "RUN dnf -y install unzip curl ca-certificates iproute procps-ng && dnf clean all")
        useradd = f"RUN useradd -m -s /bin/bash {USER}"
        containerfile = f"FROM docker.io/library/{self.distro}\n{install}\n{useradd}\nUSER {USER}\nWORKDIR /home/{USER}\n"
        build_dir = self.work / "build" / self.tag
        build_dir.mkdir(parents=True, exist_ok=True)
        (build_dir / "Containerfile").write_text(containerfile, encoding="utf-8")
        result = self.podman("build", "-t", self.image, str(build_dir), timeout=1800)
        if result.returncode != 0:
            raise RuntimeError(f"image build for {self.distro} failed:\n{result.stderr[-1500:]}")

    def start(self, inputs: Path) -> None:
        self.podman("rm", "-f", self.name)
        extra = ["--cap-add", "NET_ADMIN", "-p", "127.0.0.1::8001"] if self.publish else []
        args = ["run", "-d", "--name", self.name, f"--network={self.network}", *extra, "-v", f"{inputs}:/in:ro,z", self.image, "sleep", "infinity"]
        result = self.podman(*args)
        if result.returncode != 0:
            raise RuntimeError(f"cannot start the container: {result.stderr[-800:]}")

    def sh(self, script: str, timeout: float = 600) -> Tuple[int, str]:
        """Run a shell script as the ordinary user; returns (exit code, output)."""
        result = self.podman("exec", "-u", USER, "-w", f"/home/{USER}", self.name, "bash", "-lc", script, timeout=timeout)
        return result.returncode, (result.stdout + result.stderr)

    def remove(self) -> None:
        self.podman("rm", "-f", self.name)

    def drop_image(self) -> None:
        self.podman("rmi", "-f", self.image)


def banner_port(text: str) -> Optional[int]:
    found = re.search(r"Address:\s+http://127\.0\.0\.1:(\d+)", text)
    return int(found.group(1)) if found else None


def start_app(box: Box, folder: str, start: str = "./start.sh", extra: str = "", log: str = "app.log") -> Tuple[Optional[int], str]:
    """Start the app as the guide says (in the background of the container), wait for the start text, return (port, start text)."""
    logfile = log if log.startswith("/") else f"{folder}/{log}"
    box.sh(f"cd '{folder}' && rm -f '{logfile}' && (nohup {start} {extra} > '{logfile}' 2>&1 &)")
    text = ""
    for _ in range(90):
        time.sleep(2)
        text = box.sh(f"cat '{logfile}' 2>/dev/null")[1]
        if banner_port(text) or "cannot write" in text or "Cannot write" in text or "No free port" in text or "Traceback" in text:
            break
    return banner_port(text), text


def wait_http(port: int, timeout: float = 240) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if walk.get(f"http://127.0.0.1:{port}/", 30) == 200:
            return True
        time.sleep(2)
    return False


def stop_app(box: Box) -> None:
    box.sh("pkill -INT -f '[l]aunch.py' ; sleep 2; pkill -f '[l]aunch.py' ; true")


class Run:
    """The checks of one distribution, written into one report."""

    def __init__(self, distro: str, args: argparse.Namespace, inputs: Path):
        self.distro, self.args, self.inputs = distro, args, inputs
        self.box = Box(distro, args.out)
        self.report = walk.Report()
        self.folder = args.out / self.box.tag
        self.folder.mkdir(parents=True, exist_ok=True)

    def step(self, name: str, ok: bool, detail: str = "") -> None:
        self.report.add(name, "PASS" if ok else "FAIL", detail)

    def info(self, name: str, detail: str) -> None:
        self.report.add(name, "INFO", detail)

    def browser(self, port: int, part: str, label: str) -> None:
        """The browser walk against http://127.0.0.1:port; its checks are added to this report."""
        sub = walk.run_part(f"http://127.0.0.1:{port}", self.folder / label, part, title=f"{self.distro}: {label}")
        for check in sub.checks:
            self.report.add(f"[{label}] {check.name}", check.status, check.detail, check.seconds, check.screenshot)
        self.report.console += [f"[{label}] {m}" for m in sub.console]
        self.report.requests += [f"[{label}] {m}" for m in sub.requests]

    # ---- scenarios -----------------------------------------------------------------------------------------------------------------------
    def glibc(self) -> None:
        code, out = self.box.sh("id; . /etc/os-release; echo \"$PRETTY_NAME\"; ldd --version | head -1; uname -m; df -h /home/tester | tail -1; command -v unzip curl python3 || true")
        self.info("machine", out.replace("\n", " | ")[:600])
        self.step("runs as an ordinary user (not root)", "uid=0" not in out and USER in out, out.splitlines()[0] if out else "")
        self.info("python3 on the machine", "present" if "python3" in out else "none (the release brings its own)")

    def unzip(self) -> None:
        zip_name = self.args.zip.name
        start = time.time()
        code, out = self.box.sh(f"mkdir -p '{APPDIR}' && cd '{APPDIR}' && unzip -q /in/{zip_name} && ls && du -sh sparmvet | cut -f1", 900)
        self.step("unzip into a folder with a space in its name", code == 0 and "sparmvet" in out, f"{time.time() - start:.0f} s; {out.strip()[:200]}")

    def start_and_walk(self) -> Optional[int]:
        folder = f"{APPDIR}/sparmvet"
        port, text = start_app(self.box, folder)
        self.step("./start.sh prints the start text with an address", port is not None, text[-700:] if port is None else f"port {port}")
        if port is None:
            return None
        self.info("start text", text.strip().replace("\n", " | ")[:900])
        for needle in ("Address", "Your recipes", "Your data, sessions, exports", "Ctrl+C"):
            self.step(f"start text mentions '{needle}'", needle in text)
        self.step("the start text does not warn that the report browser lacks system libraries (the zip brings them, D-1112)", "cannot start here" not in text and "lacks" not in text, text[-500:])
        _, bare = self.box.sh(f"cd '{folder}' && ldd chromium/chrome-headless-shell | grep -c 'not found'; "
                              f"LD_LIBRARY_PATH='{folder}/chromium/lib' ldd chromium/chrome-headless-shell | grep -c 'not found'")
        counts = bare.split()
        self.info("browser libraries missing on this bare system without / with the bundle", " / ".join(counts))
        self.step("the browser of the zip loads with its bundled libraries on this system (ldd: nothing 'not found')", len(counts) == 2 and counts[1] == "0", bare.strip())
        self.step("the page answers", wait_http(port))
        _, owner = self.box.sh("ps -eo user,args | grep '[l]aunch.py' | head -2")
        self.step("the app does not run as root", owner.strip() != "" and not owner.startswith("root"), owner.strip()[:120])
        _, freeze = self.box.sh(f"cd '{folder}' && ls my_data 2>&1 | head; grep -ci 'error\\|traceback' app.log || true")
        self.info("app.log error lines", freeze.strip().replace("\n", " | "))
        _, listing = self.box.sh(f"cd '{folder}' && ./python/bin/python3 -c {shlex.quote(walk.GALLERY_FILES_SNIPPET)}")
        walk.report_gallery_files(self.report, listing)
        self.browser(port, "first", "walk_first")
        _, sessions = self.box.sh(f"ls '{folder}/my_data/SPARMVET-VIZ_APP/sessions' 2>&1")
        self.step("a session was written inside the unzipped folder (my_data)", bool(re.search(r"s_\d", sessions)), sessions.strip()[:200])
        return port

    def fonts(self) -> None:
        """D-1123: the bundled browser draws text on this bare system and the diagram of a Word report has text (the same diagram with no font environment has far fewer dark pixels)."""
        folder = f"{APPDIR}/sparmvet"
        _, out = self.box.sh(f"cd '{folder}' && ./python/bin/python3 -c {shlex.quote(FONTS_SNIPPET)} '{folder}' 2>&1", 900)
        values = dict(re.findall(r"^([A-Z_]+) (-?\d+)$", out, flags=re.MULTILINE))
        self.info("fonts: dark pixels (screenshot with the bundled font / without; Word diagram with / without)",
                  f"{values.get('SCREENSHOT_WITH_FONT')} / {values.get('SCREENSHOT_NO_FONT')}; {values.get('DIAGRAM_WITH_FONT')} / {values.get('DIAGRAM_NO_FONT')}")
        _, fc = self.box.sh("command -v fc-list >/dev/null && fc-list | wc -l || echo 'no fc-list (no fonts on this system)'")
        self.info("fonts: the system's own fonts", fc.strip())
        with_font, shot_without = int(values.get("SCREENSHOT_WITH_FONT", -1)), int(values.get("SCREENSHOT_NO_FONT", -1))
        self.step("the bundled browser draws text through the font of the zip (screenshot)", with_font > 500, f"{with_font} dark pixels; {out[-300:] if with_font <= 500 else ''}")
        d_with, d_without = int(values.get("DIAGRAM_WITH_FONT", -1)), int(values.get("DIAGRAM_NO_FONT", -1))
        self.step("the Word diagram of the release's own Quarto has text", d_with > 0 and d_without >= 0 and d_with > 1.5 * d_without, f"{d_with} dark pixels with the font, {d_without} without; {out[-300:] if d_with <= 0 else ''}")
        if shot_without == 0:
            self.info("fonts: the check can fail", "without the font the browser draws nothing on this system (0 dark pixels)")

    def restart(self) -> None:
        folder = f"{APPDIR}/sparmvet"
        stop_app(self.box)
        time.sleep(3)
        _, gone = self.box.sh("pgrep -f '[l]aunch.py' || echo stopped")
        self.step("Ctrl+C / SIGINT stops the app (no process left)", "stopped" in gone, gone.strip()[:100])
        port, text = start_app(self.box, folder, log="app2.log")
        self.step("starts again", port is not None, text[-400:])
        if port and wait_http(port):
            self.browser(port, "second", "walk_second")

    def busy_port(self) -> None:
        folder = f"{APPDIR}/sparmvet"
        stop_app(self.box)
        self.box.sh(f"cd '{folder}' && (nohup ./python/bin/python3 -m http.server 8000 --bind 127.0.0.1 > /tmp/blocker.log 2>&1 &)")
        time.sleep(2)
        port, text = start_app(self.box, folder, log="app3.log")
        self.step("port 8000 busy: the app takes another port and says so", port is not None and port != 8000, f"port {port}; {text.strip()[:200]}")
        if port:
            self.step("page answers on the other port", wait_http(port))
        stop_app(self.box)
        self.box.sh("pkill -f '[h]ttp.server 8000' ; true")

    def folders(self) -> None:
        folder = f"{APPDIR}/sparmvet"
        stop_app(self.box)
        script = f"""cd '{folder}' && sed -e 's#^  user_data: .*#  user_data: "/home/tester/my sparmvet files/"#' sparmvet_settings.yaml > /home/tester/settings_other.yaml && cat /home/tester/settings_other.yaml | grep user_data"""
        code, out = self.box.sh(script)
        self.info("settings with another user_data folder (a space in the name)", out.strip())
        port, text = start_app(self.box, folder, extra="--settings /home/tester/settings_other.yaml", log="app4.log")
        ok = port is not None and "my sparmvet files" in text
        self.step("a settings file with another user_data folder (space in the name, folder missing): start text names it, folder is created", ok, text[-500:] if not ok else "")
        if port and wait_http(port):
            self.browser(port, "first", "walk_other_folder") if self.args.deep else None
            _, made = self.box.sh("ls '/home/tester/my sparmvet files/SPARMVET-VIZ_APP' 2>&1 | head -5")
            self.step("the app wrote its folders into the other folder", "sessions" in made or "README" in made, made.strip()[:200])
        stop_app(self.box)
        # the example settings: green look, three recipes
        port, text = start_app(self.box, folder, extra="--settings examples/sparmvet_settings.example.yaml", log="app5.log")
        self.step("examples/sparmvet_settings.example.yaml starts", port is not None, text[-400:])
        if port and wait_http(port):
            page = walk.fetch(f"http://127.0.0.1:{port}/")
            self.step("the example CSS is in the page (look changes)", "1b7f4b" in page.lower(), "")
        stop_app(self.box)
        # the recipes in another folder: copy the whole recipes folder (the guide's step), point the settings at it, start; an EMPTY recipes folder must stop with a plain line
        self.box.sh(f"rm -rf '/home/tester/my recipes' && cp -r '{folder}/recipes' '/home/tester/my recipes' && sed -e 's#^  data_analysis_recipes: .*#  data_analysis_recipes: \"/home/tester/my recipes/\"#' '{folder}/sparmvet_settings.yaml' > /home/tester/settings_recipes.yaml")
        port, text = start_app(self.box, folder, extra="--settings /home/tester/settings_recipes.yaml", log="app9.log")
        listed = False
        if port and wait_http(port):
            listed = walk.DEMO in walk.list_recipes(f"http://127.0.0.1:{port}")
        self.step("recipes in another folder (a space in the name, copied from the old one, as the guide says): the app starts and offers the recipes", port is not None and listed, text[-300:] if port is None else "")
        stop_app(self.box)
        self.box.sh("mkdir -p '/home/tester/empty recipes' && sed -e 's#^  data_analysis_recipes: .*#  data_analysis_recipes: \"/home/tester/empty recipes/\"#' " + f"'{folder}/sparmvet_settings.yaml' > /home/tester/settings_empty.yaml")
        _, text = start_app(self.box, folder, extra="--settings /home/tester/settings_empty.yaml", log="app10.log")
        time.sleep(25)
        text = self.box.sh(f"cat '{folder}/app10.log' 2>/dev/null")[1]
        answers = walk.get(f"http://127.0.0.1:{banner_port(text) or 0}/", 5) == 200 if banner_port(text) else False
        self.step("an empty recipes folder: the app does not start by itself with nothing to offer", not answers, "it answers" if answers else "it stopped")
        self.info("an empty recipes folder: what the colleague reads", text.strip().replace("\n", " | ")[-500:])
        stop_app(self.box)
        # a folder the user cannot write in
        self.box.sh("mkdir -p /home/tester/locked && chmod a-w /home/tester/locked")
        self.box.sh(f"sed -e 's#^  user_data: .*#  user_data: \"/home/tester/locked/data/\"#' '{folder}/sparmvet_settings.yaml' > /home/tester/settings_locked.yaml")
        _, text = start_app(self.box, folder, extra="--settings /home/tester/settings_locked.yaml", log="app6.log")
        self.step("a folder that cannot be written: one plain line says so and what to do", "cannot write" in text.lower() and "Choose another folder" in text, text.strip()[-300:])

    def update(self) -> None:
        old = f"{APPDIR}/sparmvet"
        new = "/home/tester/Documents/SPARMVET update"
        stop_app(self.box)
        code, out = self.box.sh(f"mkdir -p '{new}' && cd '{new}' && unzip -q /in/{self.args.zip.name} && cp -r '{old}/my_data' '{new}/sparmvet/' && cp '{old}/sparmvet_settings.yaml' '{new}/sparmvet/' && echo copied", 900)
        self.step("update: unzip into a NEW folder and copy my_data over (the guide's steps)", code == 0 and "copied" in out, out.strip()[-200:])
        port, text = start_app(self.box, f"{new}/sparmvet", log="app7.log")
        self.step("the new folder starts", port is not None, text[-300:])
        if port and wait_http(port):
            self.browser(port, "second", "walk_after_update")
        stop_app(self.box)

    def read_only(self) -> None:
        folder = "/home/tester/Documents/SPARMVET readonly"
        self.box.sh(f"mkdir -p '{folder}' && cd '{folder}' && unzip -q /in/{self.args.zip.name} && chmod -R a-w sparmvet", 900)
        _, text = start_app(self.box, f"{folder}/sparmvet", log="/tmp/app8.log")
        self.step("a read-only release folder: the start text says it cannot write and what to do", "cannot write" in text.lower(), text.strip()[-400:])
        self.box.sh(f"chmod -R u+w '{folder}'; rm -rf '{folder}'")

    def offline(self, inputs: Path) -> None:
        """A container with no way out: its default route is removed (as root, after the start) so that nothing leaves it; the port the app listens on (127.0.0.1 inside) is
        still published to this computer by the network helper (pasta) so that the browser can reach it."""
        box = Box(self.distro, self.args.out, network="pasta", name_suffix="-offline", publish=True)
        box.start(inputs)
        try:
            code, out = box.sh(f"mkdir -p '/home/tester/Documents/SPARMVET offline' && cd '/home/tester/Documents/SPARMVET offline' && unzip -q /in/{self.args.zip.name} && echo ok", 900)
            self.step("offline container: unzip", "ok" in out, out[-200:])
            cut = box.podman("exec", "-u", "root", box.name, "sh", "-c", "ip route del default; ip -6 route del default; ip route | wc -l")
            _, reach = box.sh("curl -sS -m 8 -o /dev/null -w '%{http_code}' https://github.com 2>&1 | tail -c 200")
            self.step("the container has no way out now (curl to the internet fails)", "000" in reach or "Could not" in reach or "timed out" in reach or "unreachable" in reach.lower(), f"{reach.strip()[:120]} (routes left: {cut.stdout.strip()})")
            port, text = start_app(box, "/home/tester/Documents/SPARMVET offline/sparmvet")
            self.step("offline: ./start.sh starts with no network", port is not None, text[-400:])
            if port is None:
                return
            relay_file = "/home/tester/relay.py"
            box.sh(f"cat > {relay_file} <<'PYEOF'\n{RELAY}PYEOF\ncd '/home/tester/Documents/SPARMVET offline/sparmvet' && (nohup ./python/bin/python3 {relay_file} {port} > /home/tester/relay.log 2>&1 &)")
            mapped = box.podman("port", box.name, "8001/tcp").stdout.strip().split(":")[-1]
            self.step("the app listens on the guide's port 8000 in the container", port == 8000, f"port {port}")
            if mapped.isdigit() and wait_http(int(mapped), 240):
                self.browser(int(mapped), "first", "walk_offline")
            else:
                self.step("offline: the page is reachable through the published port", False, f"mapped port '{mapped}'")
        finally:
            box.remove()

    def uv_way(self) -> None:
        folder = "/home/tester/Documents/SPARMVET uv"
        start = time.time()
        code, out = self.box.sh("curl -LsSf https://astral.sh/uv/install.sh | sh 2>&1 | tail -5; ls ~/.local/bin", 900)
        self.step("uv installs as the ordinary user (curl | sh, no root)", code == 0 and "uv" in out, f"{time.time() - start:.0f} s; {out.strip()[-300:]}")
        code, out = self.box.sh(f"mkdir -p '{folder}' && cd '{folder}' && unzip -q /in/{self.args.source_zip.name} && ls sparmvet", 300)
        self.step("unzip the small source zip", code == 0 and "start-uv.sh" in out, out.strip().replace(chr(10), ' ')[:300])
        # the PATH of a new shell: the installer writes ~/.profile; `bash -lc` reads it, so uv is found as after "close the window"
        start = time.time()
        port, text = start_app(self.box, f"{folder}/sparmvet", start="./start-uv.sh", log="app_uv.log")
        for _ in range(120):                                  # the first start downloads Python and the libraries
            if port is None:
                time.sleep(5)
                text = self.box.sh(f"cat '{folder}/sparmvet/app_uv.log' 2>/dev/null")[1]
                port = banner_port(text)
                if port or "Traceback" in text or "error:" in text.lower():
                    break
            else:
                break
        self.step("./start-uv.sh: the first start downloads and starts", port is not None, f"{time.time() - start:.0f} s; {text.strip()[-500:]}")
        if port and wait_http(port, 600):
            self.browser(port, "first", "walk_uv")
        stop_app(self.box)


def run_distro(distro: str, args: argparse.Namespace) -> Run:
    inputs = args.out / "in"
    inputs.mkdir(parents=True, exist_ok=True)
    for z in (args.zip, args.source_zip):
        target = inputs / z.name
        if not target.exists():
            shutil.copy2(z, target)
    run = Run(distro, args, inputs)
    print(f"\n=== {distro} ===", flush=True)
    try:
        run.box.build_image()
        run.box.start(inputs)
    except Exception as error:                           # noqa: BLE001
        run.report.add("container ready", "FAIL", str(error)[:600])
        return run
    wanted = set(args.scenarios.split(","))
    try:
        for name, fn in (("glibc", run.glibc), ("unzip", run.unzip), ("fonts", run.fonts)):
            if name in wanted:
                fn()
        port = None
        if {"start", "walk", "restart", "busy-port", "folders", "update", "read-only"} & wanted:
            port = run.start_and_walk() if "walk" in wanted or "start" in wanted else None
        for name, fn in (("restart", run.restart), ("busy-port", run.busy_port), ("folders", run.folders), ("update", run.update), ("read-only", run.read_only)):
            if name in wanted:
                try:
                    fn()
                except Exception as error:               # noqa: BLE001
                    run.report.add(name, "FAIL", f"{type(error).__name__}: {error}"[:500])
        if "offline" in wanted:
            try:
                run.offline(inputs)
            except Exception as error:                   # noqa: BLE001
                run.report.add("offline", "FAIL", f"{type(error).__name__}: {error}"[:500])
        if "uv" in wanted:
            try:
                run.uv_way()
            except Exception as error:                   # noqa: BLE001
                run.report.add("uv", "FAIL", f"{type(error).__name__}: {error}"[:500])
    finally:
        stop_app(run.box)
        run.report.save(run.folder, f"Linux sandbox: {distro}", "report")
        if not args.keep:
            run.box.remove()
    return run


def parse_args(argv: Optional[Iterable[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--zip", type=Path, required=True, help="the full Linux zip (build_portable_release.py --platform linux --flavour full)")
    parser.add_argument("--source-zip", type=Path, required=True, help="the small source zip for the uv way (--flavour source)")
    parser.add_argument("--out", type=Path, required=True, help="work and report folder (kept; give a folder under ~/Documents or tmpAI)")
    parser.add_argument("--distros", default=",".join(DEFAULT_DISTROS), help="comma-separated image names (default: %(default)s)")
    parser.add_argument("--scenarios", default="glibc,unzip,fonts,start,walk,restart,busy-port,folders,update,read-only,offline,uv", help="which scenarios (default: all)")
    parser.add_argument("--deep", action="store_true", help="also run the browser walk on the other-folder scenario")
    parser.add_argument("--keep", action="store_true", help="keep the containers and images (default: remove them at the end)")
    return parser.parse_args(list(argv) if argv is not None else None)


def main(argv: Optional[Iterable[str]] = None) -> int:
    args = parse_args(argv)
    args.out = args.out.resolve()
    args.zip, args.source_zip = args.zip.resolve(), args.source_zip.resolve()
    args.out.mkdir(parents=True, exist_ok=True)
    runs: List[Run] = []
    for distro in [d.strip() for d in args.distros.split(",") if d.strip()]:
        runs.append(run_distro(distro, args))
    summary = ["# Linux sandbox install tests", ""]
    for run in runs:
        summary.append(f"- {run.distro}: {len(run.report.checks)} checks, {len(run.report.failed)} failed (report: {run.box.tag}/report.md)")
    (args.out / "summary.md").write_text("\n".join(summary) + "\n", encoding="utf-8")
    print("\n".join(summary))
    if not args.keep:
        for run in runs:
            run.box.drop_image()
    return 1 if any(r.report.failed for r in runs) else 0


if __name__ == "__main__":
    sys.exit(main())
