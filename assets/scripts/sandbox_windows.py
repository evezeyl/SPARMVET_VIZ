#!/usr/bin/env python3
"""Install test of the portable release on a real Windows (Phase A of the sandbox install tests; docs/deployment/release_howto.qmd, section "Install tests in a sandbox").

A Windows 11 runs in rootless podman (project dockur/windows, KVM, no sudo). An ORDINARY user `tester` (not an administrator) is made and logged in. The test does what the
tester guide says, as that user, on the real desktop: the zip is "downloaded" (it gets the Mark of the Web, as a browser leaves it), unpacked the way Windows Explorer unpacks
("Extract All": the same COM call), `start.bat` is started like a double-click (the security dialogs that appear are written down and answered), the app is used in Microsoft Edge
(driven from this computer over the DevTools protocol, so the browser, the downloads and the Windows file system are the real ones), the app is stopped, started again, updated,
started with no network, with other folders, and the uv way is done with uv installed for the user.

The commands reach Windows through a folder shared with it: this script writes PowerShell files into <work>/shared/cmd, a poller that runs in the session of `tester` runs them
and writes <work>/shared/out/<name>.txt. The screen of Windows is in the web viewer (http://127.0.0.1:8006); screenshots of it go to the report folder.

Subcommands:
  up         start the Windows container (first time: downloads Windows 11 Enterprise Evaluation, about 6.6 GB, and installs it: about 25 minutes)
  run        run the scenarios (see --scenarios) and write the report
  shot NAME  one screenshot of the Windows screen
  down       stop and remove the container; with --purge also its disk and the downloaded Windows image (the space is printed)

Scenarios of `run`:
  identity   who the user is (not an administrator), the machine, Defender and firewall on, internet reachable
  unpack     the zip arrives with the Mark of the Web; "Extract All" into a folder with a space under Documents: time, files, longest path, the mark on the extracted files
  start      start.bat like a double-click: dialogs written down and answered, time to the first answer, the start text, a browser opens by itself?
  walk       the browser walk (sandbox_walk.py, first part) in Edge, then sessions on disk
  restart    close the app, start it again, the earlier session is there (walk, second part)
  folders    user_data and recipes elsewhere (a space in the name, a missing folder, a folder that cannot be written), the example settings (green look)
  update     the zip unpacked into a NEW folder, my_data copied over (the guide's update steps)
  offline    the Windows network is cut AFTER unpacking: the full zip must work without internet
  longpath   unpack into a deep folder (a company home folder is often long) and say what breaks
  uv         the uv way: uv installed for the user (internet), the small source zip, start-uv.bat

Needs: podman (rootless) with /dev/kvm and /dev/net/tun, Playwright with Chromium in the Python that runs this script, the two zips (--zip windows full, --source-zip), 8 GB of free RAM,
about 30 GB of disk, internet. It never uses sudo and changes nothing outside --work and podman's own storage.
Example: ./.venv/bin/python assets/scripts/sandbox_windows.py up --work ~/Documents/sparmvet_sandbox_windows
         ./.venv/bin/python assets/scripts/sandbox_windows.py run --work ~/Documents/sparmvet_sandbox_windows --zip dist/...-windows.zip --source-zip dist/...-source.zip --report tmpAI/sandbox_windows
Exit code 0 = no FAIL.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Iterable, List, Optional

import sandbox_walk as walk

CONTAINER = "sparmvet-win"
IMAGE = "docker.io/dockurr/windows"
USER = "tester"
PASSWORD = "Sandbox#2026"
BASE = r"C:\sparmvet"                       # where the tests unpack (the guide's own advice: a short folder such as C:\sparmvet); --base changes it, for example to the Documents folder of the user
APP_FOLDER = BASE + r"\app 1"
HOST_APP = "http://127.0.0.1:18000"          # the app inside Windows, seen from this computer (a port proxy in Windows and USER_PORTS of the container)
GUEST_APP = "http://127.0.0.1:8000"          # the same, seen by the browser inside Windows
CDP = "http://127.0.0.1:19222"               # Edge's DevTools port, seen from this computer

OEM_INSTALL = r'''@echo off
rem Sandbox bootstrap (runs once, as administrator, at the end of the unattended Windows install).
rem Makes an ORDINARY user "tester" (not an administrator), logs it in automatically and starts a command poller in its session at logon.
rem Port proxies let this computer reach the app and Edge, which listen only on 127.0.0.1 inside Windows. This is test harness, not part of the product.
set LOG=C:\OEM\install.log
net user tester "Sandbox#2026" /add /y >> %LOG% 2>&1
net localgroup Administrators tester /delete >> %LOG% 2>&1
net localgroup Users tester /add >> %LOG% 2>&1
reg add "HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon" /v AutoAdminLogon /t REG_SZ /d 1 /f >> %LOG% 2>&1
reg add "HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon" /v DefaultUserName /t REG_SZ /d tester /f >> %LOG% 2>&1
reg add "HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon" /v DefaultPassword /t REG_SZ /d "Sandbox#2026" /f >> %LOG% 2>&1
reg add "HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon" /v DefaultDomainName /t REG_SZ /d %COMPUTERNAME% /f >> %LOG% 2>&1
netsh interface portproxy add v4tov4 listenport=18000 listenaddress=0.0.0.0 connectport=8000 connectaddress=127.0.0.1 >> %LOG% 2>&1
netsh interface portproxy add v4tov4 listenport=18001 listenaddress=0.0.0.0 connectport=8001 connectaddress=127.0.0.1 >> %LOG% 2>&1
netsh interface portproxy add v4tov4 listenport=19222 listenaddress=0.0.0.0 connectport=9222 connectaddress=127.0.0.1 >> %LOG% 2>&1
netsh advfirewall firewall add rule name="sandbox-proxy" dir=in action=allow protocol=TCP localport=18000,18001,19222 >> %LOG% 2>&1
reg add "HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Run" /v sandboxpoller /t REG_SZ /d "powershell.exe -WindowStyle Hidden -NoProfile -ExecutionPolicy Bypass -File C:\OEM\poller.ps1" /f >> %LOG% 2>&1
echo done >> %LOG%
'''

POLLER = r'''# Sandbox command poller: runs in the interactive session of the ordinary user "tester" (started at logon by the Run key).
# Takes every Z:\cmd\*.ps1 once (oldest first), runs it, writes Z:\out\<name>.txt and Z:\out\<name>.done.
# The Windows SMB client keeps a stale view of Z:\cmd when the host adds a file, so the drive is connected anew every round.
$ErrorActionPreference = 'Continue'
$log = 'C:\Users\tester\poller.log'
function Log($m) { "$(Get-Date -Format s) $m" | Out-File -Append -Encoding utf8 $log }
Log "poller start as $(whoami)"
while ($true) {
  cmd /c 'net use Z: /delete /y' 2>&1 | Out-Null
  cmd /c 'net use Z: \\host.lan\Data' 2>&1 | Out-Null
  if (Test-Path 'Z:\cmd') {
    Get-ChildItem 'Z:\cmd' -Filter *.ps1 -ErrorAction SilentlyContinue | Where-Object { $_.Name -notlike '*.running.ps1' } | Sort-Object LastWriteTime | ForEach-Object {
      $name = $_.BaseName
      $work = Join-Path (Split-Path $_.FullName) ($name + '.running.ps1')
      Rename-Item $_.FullName $work -ErrorAction SilentlyContinue
      Log "run $name"
      try { & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $work 2>&1 | Out-File -Encoding utf8 "Z:\out\$name.txt" } catch { $_ | Out-File -Append "Z:\out\$name.txt" }
      "done" | Out-File "Z:\out\$name.done"
      Remove-Item $work -ErrorAction SilentlyContinue
      Log "finished $name"
    }
  }
  Start-Sleep 2
}
'''

DIALOG_WATCH = r'''# Answers the dialogs a person would answer when starting a downloaded program, and writes down every one (title, text, buttons, the one pressed).
# Classic Windows dialogs (class #32770) are read and pressed through their window handles (Win32).
param([int]$Seconds = 120, [string]$Log = 'C:\Users\tester\dialogs.log')
Add-Type -TypeDefinition @'
using System; using System.Text; using System.Collections.Generic; using System.Runtime.InteropServices;
public static class Win {
  public delegate bool EnumProc(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc p, IntPtr l);
  [DllImport("user32.dll")] public static extern bool EnumChildWindows(IntPtr h, EnumProc p, IntPtr l);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetClassName(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l);
  [DllImport("user32.dll")] public static extern IntPtr SendMessage(IntPtr h, uint m, IntPtr w, IntPtr l);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  public static string Text(IntPtr h) { var s = new StringBuilder(512); GetWindowText(h, s, 512); return s.ToString(); }
  public static string Cls(IntPtr h) { var s = new StringBuilder(256); GetClassName(h, s, 256); return s.ToString(); }
  public static List<IntPtr> Tops() { var l = new List<IntPtr>(); EnumWindows((h, p) => { if (IsWindowVisible(h)) l.Add(h); return true; }, IntPtr.Zero); return l; }
  public static List<IntPtr> Kids(IntPtr w) { var l = new List<IntPtr>(); EnumChildWindows(w, (h, p) => { l.Add(h); return true; }, IntPtr.Zero); return l; }
}
'@
$titles = @('Security Warning', 'Security Alert', 'Windows protected your PC', 'SmartScreen')
$prefer = @('Run', 'Run anyway', 'Allow access', 'Allow', 'Yes', 'OK')
$tries = @{}; $last = @{}
'ready' | Out-File C:\Users\tester\dialog_watch.ready
$end = (Get-Date).AddSeconds($Seconds)
while ((Get-Date) -lt $end) {
  foreach ($h in [Win]::Tops()) {
    $n = [Win]::Text($h)
    if (-not $n -or -not ($titles | Where-Object { $n -like "*$_*" })) { continue }
    $key = [string]$h
    if ($tries[$key] -ge 6) { continue }
    # a dialog is answered, and if it is still there a moment later it is answered again by another way (the first press is sometimes lost)
    if ($last[$key] -and ((Get-Date) - $last[$key]).TotalSeconds -lt 2) { continue }
    $texts = @(); $buttons = @(); $handles = @{}
    foreach ($k in [Win]::Kids($h)) {
      $c = [Win]::Cls($k); $t = ([Win]::Text($k)) -replace '&', ''
      if (-not $t) { continue }
      if ($c -eq 'Button') { $buttons += $t; $handles[$t] = $k } else { $texts += $t }
    }
    $pressed = $null
    $n_try = 1 + [int]$tries[$key]
    foreach ($p in $prefer) {
      if ($handles.ContainsKey($p)) {
        [Win]::SetForegroundWindow($h) | Out-Null
        if ($n_try % 2 -eq 1) { [Win]::SendMessage($handles[$p], 0x00F5, [IntPtr]::Zero, [IntPtr]::Zero) | Out-Null } else { [Win]::SendMessage($h, 0x0111, [IntPtr]1, $handles[$p]) | Out-Null }
        $pressed = "$p (try $n_try)"; break
      }
    }
    $tries[$key] = $n_try; $last[$key] = Get-Date
    if ($n_try -eq 1) { "$(Get-Date -Format s) WINDOW [$n] class=$([Win]::Cls($h)) | text: $($texts -join ' / ') | buttons: $($buttons -join ' | ') | pressed: $pressed" | Out-File -Append -Encoding utf8 $Log }
    else { "$(Get-Date -Format s)   again: $pressed" | Out-File -Append -Encoding utf8 $Log }
  }
  Start-Sleep -Milliseconds 500
}
'''


def sh(*cmd: str, timeout: float = 600, check: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(list(cmd), capture_output=True, text=True, encoding="utf-8", timeout=timeout, check=check)


class WinBox:
    """The Windows container and the ways to reach it: commands (the shared folder), the screen (the web viewer), the network switch."""

    def __init__(self, work: Path, report_dir: Path):
        self.work, self.report_dir = work, report_dir
        self.shared = work / "shared"
        self.counter = 0
        self.profile = r"C:\Users\tester"           # the profile folder of `tester`; Windows names it `tester.<computer>` when a folder `tester` was there before the first logon (see detect_profile)
        report_dir.mkdir(parents=True, exist_ok=True)

    # -- container -------------------------------------------------------------------------------------------------------------------------
    def prepare(self, version: str, ram: str, cores: str, disk: str) -> None:
        for sub in ("storage", "shared/cmd", "shared/out", "shared/in", "oem"):
            (self.work / sub).mkdir(parents=True, exist_ok=True)
        (self.work / "oem" / "install.bat").write_text(OEM_INSTALL.replace("\n", "\r\n"), encoding="utf-8")
        (self.work / "oem" / "poller.ps1").write_text(POLLER, encoding="utf-8")
        self.version, self.ram, self.cores, self.disk = version, ram, cores, disk

    def container_state(self) -> str:
        r = sh("podman", "ps", "-a", "--filter", f"name=^{CONTAINER}$", "--format", "{{.Status}}")
        return r.stdout.strip()

    def up(self) -> None:
        state = self.container_state()
        if state.startswith("Up"):
            return
        if state:
            sh("podman", "start", CONTAINER, check=True)
            return
        w = self.work
        sh("podman", "run", "-d", "--name", CONTAINER, "--stop-timeout", "120",
           "-e", f"VERSION={self.version}", "-e", f"RAM_SIZE={self.ram}", "-e", f"CPU_CORES={self.cores}", "-e", f"DISK_SIZE={self.disk}",
           "-e", "USERNAME=Docker", "-e", "PASSWORD=admin", "-e", "USER_PORTS=18000,18001,19222",
           "--device=/dev/kvm", "--device=/dev/net/tun", "--cap-add", "NET_ADMIN",
           "-p", "127.0.0.1:8006:8006", "-p", "127.0.0.1:18000:18000", "-p", "127.0.0.1:18001:18001", "-p", "127.0.0.1:19222:19222",
           "-v", f"{w / 'storage'}:/storage:Z", "-v", f"{w / 'shared'}:/shared:Z", "-v", f"{w / 'oem'}:/oem:Z", IMAGE, check=True, timeout=1200)

    def wait_ready(self, minutes: float = 45) -> None:
        """Wait until the poller answers (Windows installed, restarted, `tester` logged in)."""
        deadline = time.time() + minutes * 60
        while time.time() < deadline:
            try:
                out = self.ps("_ping", '"pong"', timeout=20, quiet=True)
                if "pong" in out:
                    return
            except TimeoutError:
                pass
            time.sleep(10)
        raise TimeoutError("Windows did not become ready (the poller of `tester` does not answer). Look at the screen: sandbox_windows.py shot NAME")

    def win(self, text: str) -> str:
        """Every `C:\\Users\\tester` (or `C:/Users/tester`) of a script or a setting is the real profile folder of `tester`."""
        real = self.profile
        text = re.sub(r"C:\\Users\\tester(?![.\w])", lambda m: real, text)
        return re.sub(r"C:/Users/tester(?![.\w])", lambda m: real.replace("\\", "/"), text)

    def detect_profile(self) -> str:
        self.profile = r"C:\Users\tester"
        found = self.ps("_profile", "$env:USERPROFILE", timeout=30, quiet=True).strip()
        if found and found.lower().startswith("c:\\users\\tester"):
            self.profile = found
        return self.profile

    def ensure_tester(self) -> None:
        """The poller must run as the ordinary user `tester`. On some Windows builds the first logon is the image's own administrator (the bootstrap makes `tester` only at the end of the install): then the
        guest is restarted once, and the autologon of `tester` and the HKLM Run key start the poller in its session."""
        who = self.ps("_who", "whoami", timeout=30, quiet=True).strip().lower()
        if who.endswith("\\tester"):
            return
        self.ps("_clean_profile", r"Remove-Item C:\Users\tester -Recurse -Force -ErrorAction SilentlyContinue; 'cleaned'", timeout=60, quiet=True)      # a folder made before the first logon of tester would become the owner of the profile
        try:
            self.ps("_reboot", 'Start-Process shutdown -ArgumentList "/r","/t","3","/f"; "rebooting"', timeout=30, quiet=True)
        except TimeoutError:
            pass
        time.sleep(60)
        self.wait_ready(15)
        who = self.ps("_who", "whoami", timeout=30, quiet=True).strip().lower()
        if not who.endswith("\\tester"):
            raise RuntimeError(f"the poller runs as {who!r}, not as the ordinary user tester")

    def down(self, purge: bool) -> str:
        sh("podman", "stop", "-t", "120", CONTAINER, timeout=300)
        sh("podman", "rm", "-f", CONTAINER)
        before = self.disk_use()
        if purge:
            sh("podman", "rmi", "-f", IMAGE)
            shutil.rmtree(self.work / "storage", ignore_errors=True)
            shutil.rmtree(self.work / "shared" / "in", ignore_errors=True)
        return f"{before / 1e9:.1f} GB of disk were used by {self.work / 'storage'} before the purge (plus the container image, about 0.7 GB)" if purge else "container removed; storage kept (use --purge to remove the Windows disk and image)"

    def disk_use(self) -> int:
        total = 0
        for p in (self.work / "storage").rglob("*"):
            try:
                total += p.stat().st_blocks * 512 if p.is_file() else 0     # disk really used (the Windows disk file is sparse)
            except OSError:
                pass
        return total

    # -- commands --------------------------------------------------------------------------------------------------------------------------
    def ps(self, name: str, script: str, timeout: float = 300, quiet: bool = False, on_stall=None, stall_after: float = 30) -> str:
        """Run a PowerShell script in the session of `tester`; return its output."""
        cmd_dir, out_dir = self.shared / "cmd", self.shared / "out"
        for old in (out_dir / f"{name}.done", out_dir / f"{name}.txt"):
            old.unlink(missing_ok=True)
        tmp = cmd_dir / f"{name}.tmp"
        script = self.win(script)
        tmp.write_bytes(b"\xef\xbb\xbf" + script.replace("\r\n", "\n").encode("utf-8"))
        tmp.rename(cmd_dir / f"{name}.ps1")
        deadline = time.time() + timeout
        started, stalls = time.time(), 0
        while time.time() < deadline:
            if on_stall and stalls < 4 and time.time() - started > stall_after * (stalls + 1) and not (out_dir / f"{name}.done").exists():
                stalls += 1
                on_stall(stalls)
            if (out_dir / f"{name}.done").exists():
                data = (out_dir / f"{name}.txt").read_bytes() if (out_dir / f"{name}.txt").exists() else b""
                return data.decode("utf-8-sig", errors="replace").replace("\r", "")
            time.sleep(2)
        (cmd_dir / f"{name}.ps1").unlink(missing_ok=True)
        raise TimeoutError(f"the Windows script {name} did not finish within {timeout:.0f} s")

    def run(self, label: str, script: str, timeout: float = 300, on_stall=None, stall_after: float = 30) -> str:
        self.counter += 1
        return self.ps(f"{self.counter:03d}_{re.sub(r'[^a-z0-9]+', '_', label.lower())[:30]}", script, timeout, on_stall=on_stall, stall_after=stall_after)

    def put(self, source: Path, name: Optional[str] = None) -> Path:
        target = self.shared / "in" / (name or source.name)
        if not target.exists() or target.stat().st_size != source.stat().st_size:
            target.unlink(missing_ok=True)
            shutil.copyfile(source, target)       # not copy2: it would carry the SELinux label of the source file (user_home_t) and the container could not read it ("Access denied" in Windows)
        return target

    # -- screen ----------------------------------------------------------------------------------------------------------------------------
    def shot(self, name: str) -> str:
        from playwright.sync_api import sync_playwright
        path = self.report_dir / f"{name}.png"
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1280, "height": 800})
            page.goto("http://127.0.0.1:8006/")
            page.wait_for_timeout(5000)
            page.screenshot(path=str(path))
            browser.close()
        return path.name

    def click(self, x: int, y: int) -> None:
        """A mouse click on the Windows screen through the web viewer (for a dialog that the in-Windows watcher could not press)."""
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1280, "height": 800})
            page.goto("http://127.0.0.1:8006/")
            page.wait_for_timeout(4000)
            page.mouse.click(x, y)
            page.wait_for_timeout(1000)
            browser.close()

    # -- network ---------------------------------------------------------------------------------------------------------------------------
    def cut_network(self) -> str:
        """Block every NEW connection that leaves the container's network (the Windows guest's traffic leaves through it); port forwards into Windows keep working."""
        route = sh("podman", "exec", CONTAINER, "sh", "-c", "ip route show default | awk '{print $5; exit}'").stdout.strip()
        r = sh("podman", "exec", CONTAINER, "iptables", "-I", "OUTPUT", "1", "-o", route, "-m", "conntrack", "--ctstate", "NEW", "-j", "DROP")
        return f"{route}: {r.stdout.strip() or r.stderr.strip() or 'rule added'}"

    def restore_network(self) -> None:
        route = sh("podman", "exec", CONTAINER, "sh", "-c", "ip route show default | awk '{print $5; exit}'").stdout.strip()
        sh("podman", "exec", CONTAINER, "iptables", "-D", "OUTPUT", "-o", route, "-m", "conntrack", "--ctstate", "NEW", "-j", "DROP")


class Suite:
    """The scenarios; every result goes into one report."""

    def __init__(self, args: argparse.Namespace):
        self.args = args
        self.box = WinBox(args.work, args.report)
        self.report = walk.Report()
        self.out = args.report
        self.zip_guest = ""
        self.dialog_clicks = 0

    # ---- small helpers ----------------------------------------------------------------------------------------------------------------
    def app(self, target: str, source: bool = False) -> str:
        """The app folder after `unpack(zip, target)`: the folder named like the zip (as Explorer makes it), then `sparmvet`."""
        name = (self.args.source_zip if source else self.args.zip).name
        return f"{target}\\{name[:-4] if name.lower().endswith('.zip') else name}\\sparmvet"

    def add(self, name: str, ok: bool, detail: str = "", shot: str = "") -> None:
        self.report.add(name, "PASS" if ok else "FAIL", detail, 0, shot)

    def info(self, name: str, detail: str) -> None:
        self.report.add(name, "INFO", detail)

    def screen(self, name: str) -> str:
        try:
            return self.box.shot(name)
        except Exception as error:                       # noqa: BLE001
            return f"(no screenshot: {error})"

    def stop_app(self) -> None:
        self.box.run("stop_app", f"Get-Process python -ErrorAction SilentlyContinue | Where-Object {{ $_.Path -like 'C:\\Users\\tester\\*' -or $_.Path -like '{BASE}\\*' }} | Stop-Process -Force\n"
                                 "Get-Process msedge -ErrorAction SilentlyContinue | Stop-Process -Force\n"
                                 "Get-CimInstance Win32_Process -Filter \"Name='cmd.exe'\" | Where-Object { $_.CommandLine -like '*start*.bat*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }\n"
                                 "'stopped'", 60)

    def start_app(self, folder: str, bat: str = "start.bat", args: str = "", watch: int = 90, wait: int = 240, label: str = "start") -> dict:
        """Start like a double-click, with the dialog watcher; returns the time to the first answer and the dialogs."""
        argument = f"-ArgumentList '{args}'" if args else ""
        script = f"""if (-not (Test-Path '{folder}\\{bat}')) {{ "ANSWERED=none"; "NOT FOUND: {folder}\\{bat}"; return }}
Remove-Item C:\\Users\\tester\\dialogs.log,C:\\Users\\tester\\dialog_watch.ready -ErrorAction SilentlyContinue
Start-Process powershell -WindowStyle Hidden -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File','C:\\Users\\tester\\dialog_watch.ps1','-Seconds','{watch}'
for ($i = 0; $i -lt 60 -and -not (Test-Path C:\\Users\\tester\\dialog_watch.ready); $i++) {{ Start-Sleep 1 }}
$t = [Diagnostics.Stopwatch]::StartNew()
Start-Process '{folder}\\{bat}' {argument}
$answered = $null
while ($t.Elapsed.TotalSeconds -lt {wait}) {{
  try {{ $r = (Invoke-WebRequest -UseBasicParsing {GUEST_APP}/ -TimeoutSec 5).StatusCode; $answered = $t.Elapsed.TotalSeconds; break }} catch {{ Start-Sleep 2 }}
}}
"ANSWERED=$answered"
Start-Sleep 2
"DIALOGS:"
Get-Content C:\\Users\\tester\\dialogs.log -ErrorAction SilentlyContinue
"PROCESSES:"
Get-Process python,msedge -ErrorAction SilentlyContinue | Select-Object Name,Id,@{{n='MB';e={{[int]($_.WorkingSet64/1MB)}}}} | Format-Table -AutoSize | Out-String
"""
        def stalled(n: int) -> None:
            # the start script waits for a dialog that nobody pressed: the screen is the evidence, then the button "Run" (in the middle of the screen) is clicked
            self.screen(f"dialog_{label}_{n}")
            self.box.click(705, 407)
            self.dialog_clicks += 1

        text = self.box.run(label, script, wait + 120, on_stall=stalled, stall_after=20)
        answered = re.search(r"ANSWERED=([0-9.]+)", text)
        if self.dialog_clicks:
            self.info("a dialog had to be pressed by a mouse click through the viewer (the in-Windows watcher did not close it)", f"{self.dialog_clicks} click(s) so far; screenshots dialog_*.png")
            self.dialog_clicks = 0
        return {"seconds": float(answered.group(1)) if answered else None, "dialogs": text.split("DIALOGS:")[-1].split("PROCESSES:")[0].strip(), "text": text}

    def edge(self) -> None:
        """Edge with the DevTools port, the way the walk reaches the real browser inside Windows."""
        self.box.run("edge", r"""$edge = (Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\msedge.exe').'(default)'
$up = $false
try { (Invoke-WebRequest -UseBasicParsing http://127.0.0.1:9222/json/version -TimeoutSec 3) | Out-Null; $up = $true } catch {}
if (-not $up) {
  Start-Process $edge -ArgumentList '--remote-debugging-port=9222','--user-data-dir=C:\Users\tester\edge_cdp','--no-first-run','--no-default-browser-check','--window-size=1500,1000','about:blank'
  Start-Sleep 8
}
(Invoke-WebRequest -UseBasicParsing http://127.0.0.1:9222/json/version).Content
""", 90)

    def browser_walk(self, part: str, label: str, quick: bool = False) -> None:
        self.edge()
        def before() -> None:
            self.box.run("dl_clear", "New-Item -ItemType Directory -Force C:\\Users\\tester\\sandbox_downloads | Out-Null; Remove-Item C:\\Users\\tester\\sandbox_downloads\\* -Force -ErrorAction SilentlyContinue; Remove-Item Z:\\out\\download.zip -ErrorAction SilentlyContinue; 'ok'", 60)

        def fetch() -> bytes:
            text = self.box.run("dl_fetch", r"""$d = 'C:\Users\tester\sandbox_downloads'
$sw = [Diagnostics.Stopwatch]::StartNew()
while ($sw.Elapsed.TotalSeconds -lt 1100) {
  $f = Get-ChildItem $d -Filter *.zip -ErrorAction SilentlyContinue | Where-Object { -not (Test-Path ($_.FullName + '.crdownload')) } | Select-Object -First 1
  if ($f) { Start-Sleep 2; Copy-Item $f.FullName Z:\out\download.zip -Force; "SAVED " + $f.Name + " " + $f.Length; break }
  Start-Sleep 2
}
""", 1160)
            if "SAVED" not in text:
                raise RuntimeError("Edge saved no zip in its download folder: " + text[-200:])
            return (self.args.work / "shared" / "out" / "download.zip").read_bytes()

        sub = walk.run_part(GUEST_APP, self.out / label, part, cdp=CDP, title=f"Windows: {label}", probe_url=HOST_APP,
                            download_dir=self.box.win(r"C:\Users\tester\sandbox_downloads"), before_download=before, fetch_download=fetch)
        for c in sub.checks:
            self.report.add(f"[{label}] {c.name}", c.status, c.detail, c.seconds, c.screenshot)
        self.report.console += [f"[{label}] {m}" for m in sub.console]
        self.report.requests += [f"[{label}] {m}" for m in sub.requests]

    def unpack(self, zip_name: str, target: str, label: str, timeout: int = 1500) -> dict:
        """Copy the zip to Downloads with the Mark of the Web (once) and "Extract All" it into `target` the way Explorer does."""
        stem = zip_name[:-4] if zip_name.lower().endswith(".zip") else zip_name
        final = target + "\\" + stem          # Explorer's "Extract All" proposes a folder named like the zip inside the one you choose; the guide's length budget counts it
        script = rf"""$dl = 'C:\Users\tester\Downloads'
New-Item -ItemType Directory -Force $dl | Out-Null
$zip = Join-Path $dl '{zip_name}'
if (-not (Test-Path $zip) -or (Get-Item $zip).Length -ne (Get-Item 'Z:\in\{zip_name}').Length) {{
  Remove-Item $zip -Force -ErrorAction SilentlyContinue
  Copy-Item 'Z:\in\{zip_name}' $dl
  Set-Content -Path $zip -Stream Zone.Identifier -Value "[ZoneTransfer]`r`nZoneId=3`r`nReferrerUrl=https://github.com/`r`nHostUrl=https://github.com/"
}}
"ZIPSHA=" + (Get-FileHash $zip -Algorithm SHA256).Hash
"ZIPSIZE=" + (Get-Item $zip).Length
$dest = '{final}'
Get-Process python,msedge -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
Get-CimInstance Win32_Process -Filter "Name='cmd.exe'" | Where-Object {{ $_.CommandLine -like '*.bat*' }} | ForEach-Object {{ Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }}
Start-Sleep 3
if (Test-Path $dest) {{ Remove-Item $dest -Recurse -Force -ErrorAction SilentlyContinue }}
New-Item -ItemType Directory -Force $dest | Out-Null
$sw = [Diagnostics.Stopwatch]::StartNew()
$sh = New-Object -ComObject Shell.Application
$items = $sh.NameSpace($zip).Items()
$expected = 0
function Count($ns) {{ $n = 0; foreach ($i in $ns.Items()) {{ if ($i.IsFolder) {{ $n += Count ($i.GetFolder) }} else {{ $n++ }} }}; $n }}
$expected = Count ($sh.NameSpace($zip))
$sh.NameSpace($dest).CopyHere($items, 16)
$last = -1; $same = 0
while ($sw.Elapsed.TotalSeconds -lt {timeout - 60}) {{
  Start-Sleep 5
  $c = (Get-ChildItem $dest -Recurse -File -ErrorAction SilentlyContinue | Measure-Object).Count
  if ($c -ge $expected) {{ break }}
  if ($c -eq $last) {{ $same++ }} else {{ $same = 0 }}
  $last = $c
  if ($same -ge 12) {{ break }}
}}
"SECONDS=" + [int]$sw.Elapsed.TotalSeconds
$files = Get-ChildItem $dest -Recurse -File -ErrorAction SilentlyContinue
"FILES=" + $files.Count
"EXPECTED=" + $expected
"LONGEST=" + (($files | ForEach-Object {{ $_.FullName.Length }} | Measure-Object -Maximum).Maximum)
$bat = Get-ChildItem $dest -Recurse -Filter start.bat | Select-Object -First 1
"STARTBAT=" + $bat.FullName
"MOTW_BAT=" + ((Get-Content $bat.FullName -Stream Zone.Identifier -ErrorAction SilentlyContinue) -join ' ')
$py = Get-ChildItem $dest -Recurse -Filter python.exe | Select-Object -First 1
"MOTW_PYTHON=" + ((Get-Content $py.FullName -Stream Zone.Identifier -ErrorAction SilentlyContinue) -join ' ')
"""
        text = self.box.run(f"unpack_{label}", script, timeout)
        values = dict(re.findall(r"^([A-Z_]+)=(.*)$", text, re.M))
        values["text"] = text
        return values

    # ---- scenarios -------------------------------------------------------------------------------------------------------------------
    def identity(self) -> None:
        text = self.box.run("identity", r"""whoami
"ADMIN GROUP MEMBER: " + ((whoami /groups) -match 'S-1-5-32-544.*(Enabled group|Group owner)' | Out-String).Trim()
"INTEGRITY: " + ((whoami /groups) -match 'Mandatory Label' | Out-String).Trim()
(Get-ComputerInfo -Property OsName,OsVersion,OsBuildNumber | Format-List | Out-String).Trim()
"FREE_GB: " + [int]((Get-PSDrive C).Free / 1GB)
"LONGPATHS: " + (Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem' -Name LongPathsEnabled -ErrorAction SilentlyContinue).LongPathsEnabled
"DEFENDER: " + (Get-MpComputerStatus | ForEach-Object { "realtime=$($_.RealTimeProtectionEnabled) antivirus=$($_.AntivirusEnabled)" })
"FIREWALL: " + ((Get-NetFirewallProfile | ForEach-Object { "$($_.Name)=$($_.Enabled)" }) -join ' ')
"INTERNET: " + (Test-NetConnection -ComputerName github.com -Port 443 -InformationLevel Quiet)
"PYTHON ON PATH: " + ((Get-Command python -ErrorAction SilentlyContinue).Source)
"UV ON PATH: " + ((Get-Command uv -ErrorAction SilentlyContinue).Source)
""", 120)
        self.info("Windows machine", text.replace("\n", " | ")[:900])
        self.add("the test user is an ordinary user (not an administrator)", "S-1-16-12288" not in text and "High Mandatory" not in text and "Medium Mandatory" in text, text.splitlines()[0])
        self.add("Defender real-time protection is on (the test is not run with it off)", "realtime=True" in text)
        self.add("the Windows firewall is on", "Domain=True" in text and "Public=True" in text)

    def deliver_tools(self) -> None:
        """The dialog watcher goes into the user's folder (once)."""
        (self.args.work / "shared" / "dialog_watch.ps1").write_text(self.box.win(DIALOG_WATCH), encoding="utf-8")
        self.box.run("tools", "Copy-Item Z:\\dialog_watch.ps1 C:\\Users\\tester\\dialog_watch.ps1 -Force; 'ok'", 60)

    def scenario_unpack(self) -> None:
        zip_path = self.box.put(self.args.zip)
        self.box.put(self.args.source_zip)
        sha = hashlib.sha256(zip_path.read_bytes()).hexdigest().upper()
        v = self.unpack(self.args.zip.name, APP_FOLDER, "main")
        self.add("the zip in Downloads is the zip that was built (SHA-256)", v.get("ZIPSHA") == sha, f"{v.get('ZIPSHA')} / host {sha}")
        files, expected = int(v.get("FILES", "0") or 0), int(v.get("EXPECTED", "0") or 0)
        self.add("Extract All: every file of the zip is on disk", files == expected and files > 0, f"{files} of {expected} files in {v.get('SECONDS')} s (Defender on)")
        self.info("longest path after unpacking", f"{v.get('LONGEST')} characters, in a folder whose own path is {len(APP_FOLDER)} characters long (Windows stops at 260 unless long paths are on)")
        self.add("Mark of the Web is on the extracted start.bat and python.exe (they are 'from the internet')", "ZoneId=3" in v.get("MOTW_BAT", "") and "ZoneId=3" in v.get("MOTW_PYTHON", ""), v.get("MOTW_BAT", "")[:120])

    def scenario_start(self) -> None:
        folder = self.app(APP_FOLDER)
        self.box.run("check_banner", f"cd '{folder}'; & '.\\python\\python.exe' launch.py --check 2>&1 | Out-String", 90)
        r = self.start_app(folder, label="first_start", wait=900)
        self.info("security dialogs met when start.bat was started (answered by the test)", r["dialogs"].replace("\n", " || ") or "none")
        self.add("the first start answers on 127.0.0.1:8000", r["seconds"] is not None, f"{r['seconds']:.0f} s from the double-click to the first answer (the guide says: up to a minute)" if r["seconds"] else r["text"][-500:])
        self.info("processes", r["text"].split("PROCESSES:")[-1].strip().replace("\n", " | ")[:300])
        shot = self.screen("04_black_window_started")
        self.info("screen after start.bat", shot)
        check = self.box.run("browser_opened", "function N { (Get-CimInstance Win32_Process -Filter \"Name='msedge.exe'\" | Where-Object { $_.CommandLine -notlike '*--type=*' -and $_.CommandLine -notlike '*remote-debugging*' } | Measure-Object).Count }\n"
                                               "for ($i = 0; $i -lt 30 -and (N) -eq 0; $i++) { Start-Sleep 2 }\nN", 90).strip()
        self.add("the browser opens by itself on the app, as the start text says (within a minute of the first answer)", check not in ("", "0"), f"Edge windows opened by the start: {check or 0}. launch.py opens it itself once the port answers (D-1108 c)")
        self.screen("05_after_start_browser")
        self.info("the default browser that start.bat opened (its tab and icon are on the screen shot)", self.screen("05b_default_browser_tab"))
        self.add("the app answers from outside Windows through the port proxy (the way the test reaches it)", walk.get(HOST_APP + "/", 20) == 200)

    def scenario_walk(self) -> None:
        (self.args.work / "shared" / "gallery_files.py").write_text(walk.GALLERY_FILES_SNIPPET + "\n", encoding="utf-8")
        listing = self.box.run("gallery_files", rf"Set-Location '{self.app(APP_FOLDER)}'; & '.\python\python.exe' Z:\gallery_files.py", 120)
        walk.report_gallery_files(self.report, listing)
        self.browser_walk("first", "walk_first")
        text = self.box.run("sessions", rf"Get-ChildItem '{self.app(APP_FOLDER)}\my_data\SPARMVET-VIZ_APP\sessions' | Select-Object -ExpandProperty Name", 60)
        self.add("a session was written inside the unpacked folder (my_data)", bool(re.search(r"s_\d", text)), text.strip()[:200])
        size = self.box.run("sizes", rf"(Get-ChildItem '{self.app(APP_FOLDER)}\my_data' -Recurse -File | Measure-Object Length -Sum).Sum", 60).strip()
        self.info("size of my_data after the walk", f"{int(float(size or 0)) // 1024} KB")

    def scenario_restart(self) -> None:
        folder = self.app(APP_FOLDER)
        self.stop_app()
        time.sleep(3)
        self.add("after closing the window the app no longer answers", walk.get(HOST_APP + "/", 5) != 200)
        r = self.start_app(folder, label="restart")
        self.add("started again (the second start is faster than the first)", r["seconds"] is not None, f"{r['seconds']:.0f} s" if r["seconds"] else r["text"][-300:])
        self.browser_walk("second", "walk_second")

    def scenario_folders(self) -> None:
        folder = self.app(APP_FOLDER)
        self.stop_app()
        text = self.box.run("settings_other", rf"""$s = Get-Content '{folder}\sparmvet_settings.yaml' -Raw
$s = $s -replace '(?m)^  user_data: .*$', '  user_data: "C:/Users/tester/my sparmvet files/"'
Set-Content -Path 'C:\Users\tester\settings_other.yaml' -Value $s -Encoding UTF8
Select-String -Path 'C:\Users\tester\settings_other.yaml' -Pattern 'user_data'
""", 60)
        self.info("settings with user_data elsewhere (space in the name, folder does not exist yet)", text.strip())
        r = self.start_app(folder, args="--settings C:\\Users\\tester\\settings_other.yaml", label="other_folder")
        made = self.box.run("other_made", r"Get-ChildItem 'C:\Users\tester\my sparmvet files\SPARMVET-VIZ_APP' -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Name", 30)
        self.add("user_data elsewhere (space in the name, created when missing): the app starts and writes there", r["seconds"] is not None and "sessions" in made, made.strip()[:150])
        self.stop_app()
        # the example settings: green look
        r = self.start_app(folder, args="--settings examples\\sparmvet_settings.example.yaml", label="example_settings")
        page = walk.fetch(HOST_APP + "/")
        self.add("examples\\sparmvet_settings.example.yaml starts and its CSS is in the page", r["seconds"] is not None and "1b7f4b" in page.lower(), "")
        self.stop_app()
        # a folder that cannot be written
        locked = self.box.run("locked", rf"""New-Item -ItemType Directory -Force 'C:\Users\tester\locked' | Out-Null
icacls 'C:\Users\tester\locked' /deny 'tester:(OI)(CI)(W,WD,AD)' | Out-Null
$s = Get-Content '{folder}\sparmvet_settings.yaml' -Raw
$s = $s -replace '(?m)^  user_data: .*$', '  user_data: "C:/Users/tester/locked/data/"'
Set-Content -Path 'C:\Users\tester\settings_locked.yaml' -Value $s -Encoding UTF8
Set-Location '{folder}'
& '.\python\python.exe' launch.py --check --settings C:\Users\tester\settings_locked.yaml 2>&1 | Out-String
""", 60)
        self.add("a folder that cannot be written: one plain line says so and what to do", "cannot write" in locked.lower() and "Choose another folder" in locked, locked.strip()[-300:])
        self.box.run("unlock", "icacls 'C:\\Users\\tester\\locked' /remove:d tester | Out-Null; 'ok'", 30)

    def scenario_update(self) -> None:
        old = self.app(APP_FOLDER)
        new = BASE + r"\upd"
        self.stop_app()
        v = self.unpack(self.args.zip.name, new, "update")
        files, expected = int(v.get("FILES", "0") or 0), int(v.get("EXPECTED", "0") or 0)
        self.add("update: the zip unpacked into a NEW folder", files == expected and files > 0, f"{files} of {expected} files in {v.get('SECONDS')} s")
        text = self.box.run("update_copy", rf"""Copy-Item '{old}\my_data' '{self.app(new)}\' -Recurse -Force
Copy-Item '{old}\sparmvet_settings.yaml' '{self.app(new)}\' -Force
'copied'
""", 120)
        self.add("update: my_data and the settings copied over (the guide's steps)", "copied" in text)
        r = self.start_app(self.app(new), label="update_start")
        self.add("the new folder starts", r["seconds"] is not None, f"{r['seconds']:.0f} s" if r["seconds"] else r["text"][-300:])
        self.browser_walk("second", "walk_after_update")

    def scenario_offline(self) -> None:
        folder = self.app(BASE + r"\upd")
        self.stop_app()
        # a first visit with no network: the sessions copied by the update steps would open the demo in Audit mode, so this run starts with no my_data
        self.box.run("offline_fresh", rf"Remove-Item '{folder}\my_data' -Recurse -Force -ErrorAction SilentlyContinue; 'fresh'", 120)
        self.info("network cut", self.box.cut_network())
        try:
            reach = self.box.run("offline_check", 'try { (Invoke-WebRequest -UseBasicParsing https://github.com -TimeoutSec 10).StatusCode } catch { "NO NETWORK: " + $_.Exception.Message }', 60)
            self.add("Windows has no internet now", "NO NETWORK" in reach, reach.strip()[:120])
            r = self.start_app(folder, label="offline_start")
            self.add("offline: the full zip starts with no internet", r["seconds"] is not None, f"{r['seconds']:.0f} s" if r["seconds"] else r["text"][-300:])
            if r["seconds"] is not None:
                self.browser_walk("first", "walk_offline")
        finally:
            self.box.restore_network()
        self.stop_app()

    def demo_continue_probe(self, recipe: str = "", shot: str = "") -> str:
        """Open the demo recipe in the browser of the test, answer 'Continue' on its example data and say what happened: 'ok' when the plots open, else the notice the page shows."""
        self.edge()
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.connect_over_cdp(CDP)
            page = browser.contexts[0].new_page()
            try:
                page.set_viewport_size({"width": 1500, "height": 1000})
                page.goto(GUEST_APP)
                page.wait_for_selector("#data_analysis_recipe_id", timeout=180_000)
                page.wait_for_function("() => !document.documentElement.classList.contains('shiny-busy')", timeout=180_000)
                page.locator("#data_analysis_recipe_id").select_option(recipe or walk.DEMO)
                page.locator("#example_data_continue").or_(page.get_by_text("Continue this session")).first.wait_for(timeout=240_000)
                if page.locator("#example_data_continue").count():
                    page.locator("#example_data_continue").click()
                else:
                    page.get_by_text("Continue this session").first.click()
                try:
                    page.locator(walk.GROUP).or_(page.locator("#shown_band_ui")).first.wait_for(timeout=240_000)      # a stored session with an audit step opens in Audit mode (the band instead of the group tabs)
                    if shot:
                        time.sleep(15)
                        page.wait_for_function("() => !document.documentElement.classList.contains('shiny-busy')", timeout=240_000)
                        self.out.mkdir(parents=True, exist_ok=True)
                        page.screenshot(path=str(self.out / shot), full_page=False)
                        self.last_page_text = page.locator("body").inner_text()
                    return "ok"
                except Exception:                                # noqa: BLE001
                    text = page.locator("body").inner_text()
                    found = [line for line in text.splitlines() if "could not" in line.lower() or "cannot" in line.lower()]
                    return "NOT OPENED: " + (" / ".join(found)[:700] if found else text[:300])
            finally:
                page.close()

    def scenario_longpath(self) -> None:
        """The folder budget (D-1115). Windows stops at 260 characters. The longest file the app writes while it runs is 116 characters below `my_data` and its budget is 120 (`utils.path_length`), so the
        folder that holds `start.bat` may have at most 130 characters when `my_data` is beside it (the zip itself allows 132). Three folders: at that limit (everything must work, the demo recipe opens on
        its example data), one character over it (the app must STOP AT THE START with the plain sentence that says where to move the folder, never fail later with "No such file"), and one far over it
        (Windows loses files when it unpacks)."""
        zip_stem = self.args.zip.name[:-4]
        lp = self.box.run("lp", r"(Get-ItemProperty HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem).LongPathsEnabled", 30).strip()
        self.info("long path test: the facts", f"long paths enabled in Windows: {lp}; the zip folder name has {len(zip_stem)} characters; the app folder is <chosen folder>\\{zip_stem}\\sparmvet; the longest runtime file is 116 characters below my_data")
        for label, app_length, expect in (("the longest app folder the budget allows (130 characters)", 130, "works"),
                                          ("one character over it (131 characters)", 131, "refused")):
            pad = BASE.rstrip("\\")
            chosen = app_length - len("\\" + zip_stem + "\\sparmvet")
            dest = pad + "\\" + "d" * max(1, chosen - len(pad) - 1)
            app = self.app(dest)
            self.info(f"long path ({label}): the folder", f"{dest} ({len(dest)} characters); app folder {len(app)} characters")
            v = self.unpack(self.args.zip.name, dest, "longpath", timeout=1800)
            files, expected = int(v.get("FILES", "0") or 0), int(v.get("EXPECTED", "0") or 0)
            self.add(f"long path ({label}): Extract All brings every file", files == expected and files > 0, f"{files} of {expected} files in {v.get('SECONDS')} s; longest path {v.get('LONGEST')} characters")
            if expect == "works":
                r = self.start_app(app, label="longpath_start", wait=600)
                self.add(f"long path ({label}): the app starts", r["seconds"] is not None, f"{r['seconds']:.0f} s" if r["seconds"] else r["text"][-400:])
                if r["seconds"] is not None:
                    result = self.demo_continue_probe()
                    self.add(f"long path ({label}): the demo recipe opens on its example data (Continue)", result == "ok", result)
                    if result == "ok":
                        self.browser_walk("upload", "walk_longpath_max")      # an export, an upload in Data Import (a new session), an export
            else:      # the window of start.bat cannot be read from here: the same program runs with --check, which stops where the start stops
                text = self.box.run("longpath_check", rf"& '{app}\python\python.exe' -I -X utf8 '{app}\launch.py' --check 2>&1 | Out-String; 'EXIT=' + $LASTEXITCODE", 180)
                self.add(f"long path ({label}): the start stops with a plain sentence that says the folder is too deep and where to move it",
                         "too deep for Windows" in text and "C:\\sparmvet" in text and "EXIT=2" in text, text.strip()[-600:])
                real = self.box.run("longpath_bat", rf"""Remove-Item C:\Users\tester\too_deep.txt -ErrorAction SilentlyContinue
$p = Start-Process cmd.exe -ArgumentList '/c', '"{app}\start.bat" < NUL > C:\Users\tester\too_deep.txt 2>&1' -WindowStyle Hidden -PassThru
$null = $p.WaitForExit(120000)
if (-not $p.HasExited) {{ taskkill /PID $p.Id /T /F | Out-Null; "STILL RUNNING AFTER 120 s (killed)" }}
"ANSWERS=" + $(try {{ (Invoke-WebRequest -UseBasicParsing {GUEST_APP}/ -TimeoutSec 3).StatusCode }} catch {{ 'no' }})
Get-Content C:\Users\tester\too_deep.txt
""", 240)
                self.add(f"long path ({label}): the real start.bat stops at the start with the sentence and the app does not answer", "too deep for Windows" in real and "ANSWERS=no" in real and "STILL RUNNING" not in real, real.strip()[-700:])
            self.stop_app()
            self.box.run("longpath_clean", rf"Remove-Item '{dest}' -Recurse -Force -ErrorAction SilentlyContinue; 'ok'", 900)
        deep = BASE + "\\" + "\\".join(["Projects of the department with a long name"] * 2) + r"\SPARMVET release"
        self.info("long path: a folder far over every budget", f"{deep} ({len(deep)} characters)")
        v = self.unpack(self.args.zip.name, deep, "longpath_over", timeout=1800)
        files, expected = int(v.get("FILES", "0") or 0), int(v.get("EXPECTED", "0") or 0)
        self.info("over the budget: what Windows does", f"{files} of {expected} files arrived; longest path {v.get('LONGEST')} characters (the guide says Windows refuses some files with 'Path too long')")
        self.screen("07_extract_path_too_long")
        self.box.run("longpath_clean2", rf"Remove-Item '{BASE}\Projects of the department with a long name' -Recurse -Force -ErrorAction SilentlyContinue; 'ok'", 900)

    def scenario_word(self) -> None:
        """The Word export five times in a row, online and then with the network cut (Windows, round 2: a Word download failed 2 times in 4 offline: the scratch folder of the export could not be deleted, WinError 32;
        the retry of D4 must make it always arrive)."""
        folder = self.app(APP_FOLDER)
        self.stop_app()
        r = self.start_app(folder, label="word_online")
        self.add("word: the app starts (online)", r["seconds"] is not None, f"{r['seconds']:.0f} s" if r["seconds"] else r["text"][-300:])
        if r["seconds"] is not None:
            self.browser_walk("word", "word_online")
        self.stop_app()
        self.info("network cut", self.box.cut_network())
        try:
            r = self.start_app(folder, label="word_offline")
            self.add("word: the app starts (network cut)", r["seconds"] is not None, f"{r['seconds']:.0f} s" if r["seconds"] else r["text"][-300:])
            if r["seconds"] is not None:
                self.browser_walk("word", "word_offline")
        finally:
            self.box.restore_network()
        self.stop_app()

    def scenario_documents(self) -> None:
        """Explorer's Extract All into the Documents folder of the user (the profile folder of this Windows has a 22-character name: `tester.WIN-...`, so the folder is longer than for a person with a
        short name), the first start, the demo recipe (Continue), an export, an upload in Data Import (a new session), an export. Round 2: Continue did nothing here (D1)."""
        target = r"C:\Users\tester\Documents"
        profile = self.box.run("profile_name", "$env:USERNAME; $env:USERPROFILE", 30).split()  # audit:allow-old-word
        self.info("the user of this test", f"user name {profile[0] if profile else '?'} ({len(profile[0]) if profile else 0} characters), profile folder {profile[1] if len(profile) > 1 else '?'}")
        started = time.time()
        v = self.unpack(self.args.zip.name, target, "documents", timeout=1800)
        files, expected = int(v.get("FILES", "0") or 0), int(v.get("EXPECTED", "0") or 0)
        app = self.app(target)
        real = self.box.win(app)
        self.add("documents: Extract All into the Documents folder brings every file", files == expected and files > 0, f"{files} of {expected} files in {v.get('SECONDS')} s; app folder {len(real)} characters: {real}")
        r = self.start_app(app, label="documents_start", wait=900)
        self.add("documents: the app starts", r["seconds"] is not None, f"{r['seconds']:.0f} s from the double-click to the first answer" if r["seconds"] else r["text"][-400:])
        if r["seconds"] is not None:
            self.browser_walk("upload", "walk_documents")
        self.stop_app()
        self.info("documents: total time of the scenario", f"{time.time() - started:.0f} s")
        self.box.run("documents_clean", rf"Remove-Item '{target}\{self.args.zip.name[:-4]}' -Recurse -Force -ErrorAction SilentlyContinue; 'ok'", 900)

    def scenario_quiet(self) -> None:
        """The start window is quiet: start.bat runs with its output in a file (no console window can be read from here), the demo recipe is used in the browser, then the file is read: only the start text,
        warnings and errors; the progress lines (DEBUG, [Orchestrator], Applied layer) are in my_data/SPARMVET-VIZ_APP/logs/console.log."""
        folder = self.app(APP_FOLDER)
        self.stop_app()
        text = self.box.run("quiet_start", rf"""$env:PYTHONUNBUFFERED = '1'
Remove-Item C:\Users\tester\window_out.txt -ErrorAction SilentlyContinue
$p = Start-Process cmd.exe -ArgumentList '/c', '"{folder}\start.bat" < NUL > C:\Users\tester\window_out.txt 2>&1' -WindowStyle Hidden -PassThru
$ok = $false
for ($i = 0; $i -lt 240 -and -not $ok; $i++) {{ try {{ (Invoke-WebRequest -UseBasicParsing {GUEST_APP}/ -TimeoutSec 3) | Out-Null; $ok = $true }} catch {{ Start-Sleep 2 }} }}
"ANSWERED=$ok"
""", 600)
        self.add("quiet: start.bat answers with its output in a file", "ANSWERED=True" in text, text.strip()[-200:])
        result = self.demo_continue_probe()
        self.add("quiet: the demo recipe opened while the window was watched", result == "ok", result)
        out = self.box.run("quiet_read", rf"""Start-Sleep 5
$lines = Get-Content C:\Users\tester\window_out.txt -ErrorAction SilentlyContinue
"LINES=" + @($lines).Count
"NOISE=" + @($lines | Where-Object {{ $_ -match 'DEBUG:|\[Orchestrator\]|Applied layer|Initializing Server|Rendering sidebar' }}).Count
"WARNWIN=" + @($lines | Where-Object {{ $_ -match '\[WARN' }}).Count
"--- first 30 lines of the window ---"
$lines | Select-Object -First 30
"--- last 8 lines ---"
$lines | Select-Object -Last 8
$log = Get-ChildItem '{folder}\my_data\SPARMVET-VIZ_APP\logs\console.log' -ErrorAction SilentlyContinue
"CONSOLE_LOG=" + $(if ($log) {{ $log.Length }} else {{ 'missing' }})
"CONSOLE_LOG_WARN=" + $(if ($log) {{ @(Get-Content $log.FullName | Where-Object {{ $_ -match '\[WARN' }}).Count }} else {{ 0 }})
"CONSOLE_LOG_NOISE=" + $(if ($log) {{ @(Get-Content $log.FullName | Where-Object {{ $_ -match 'DEBUG:|\[Orchestrator\]|Applied layer' }}).Count }} else {{ 0 }})
""", 120)
        values = dict(re.findall(r"^([A-Z_]+)=(.*)$", out, re.M))
        self.info("quiet: the window text", out[:2500])
        self.add("quiet: the window shows no progress lines (DEBUG, [Orchestrator], Applied layer)", values.get("NOISE", "x") == "0" and int(values.get("LINES", "0") or 0) > 0, f"{values.get('LINES')} lines, {values.get('NOISE')} progress lines")
        self.add("quiet (R4): the window shows no [WARN] lines (they go to the log file only)", values.get("WARNWIN", "x") == "0", f"{values.get('WARNWIN')} [WARN] lines in the window, {values.get('CONSOLE_LOG_WARN')} in console.log")
        self.add("quiet: the progress lines are in my_data\\...\\logs\\console.log", values.get("CONSOLE_LOG", "missing") not in ("missing", "0") and int(values.get("CONSOLE_LOG_NOISE", "0") or 0) > 0, f"console.log {values.get('CONSOLE_LOG')} bytes, {values.get('CONSOLE_LOG_NOISE')} progress lines")
        self.stop_app()

    def scenario_namebudget(self) -> None:
        """R4: a recipe whose names are over the path budget (D-1117, D-1120) is put in the recipes folder; the app must refuse THAT recipe with the plain sentence and the demo recipe must still open."""
        folder = self.app(APP_FOLDER)
        self.stop_app()
        stem = "a_recipe_id_that_goes_on_" + "and_on_" * 12 + "forever"
        self.box.run("long_recipe", rf"""$d = '{folder}\recipes'
(Get-Content "$d\1_test_data_ST22_dummy.yaml" -Raw -Encoding UTF8) -replace 'id: 1_test_data_ST22_dummy', 'id: {stem}' | Set-Content "$d\{stem}.yaml" -Encoding UTF8
Copy-Item "$d\1_test_data_ST22_dummy.data.yaml" "$d\{stem}.data.yaml"
Select-String -Path "$d\{stem}.yaml" -Pattern '^id:' | Out-String""", 60)
        self.box.run("list_long_recipe", rf"""$f = '{folder}\sparmvet_settings.yaml'
Copy-Item $f "$f.r4bak" -Force
$t = Get-Content $f -Raw -Encoding UTF8
$t = $t -replace '(listed_data_analysis_recipes:\r?\n)', "`$1  - {stem}`n"
Set-Content $f $t -Encoding UTF8
Select-String -Path $f -Pattern 'a_recipe_id' | Out-String""", 60)
        r = self.start_app(folder, label="namebudget_start", wait=600)
        self.add("namebudget: the app starts with a too-long recipe in its folder", r["seconds"] is not None, f"{r['seconds']:.0f} s" if r["seconds"] else r["text"][-300:])
        self.edge()
        from playwright.sync_api import sync_playwright
        text, options = "", []
        with sync_playwright() as p:
            browser = p.chromium.connect_over_cdp(CDP)
            page = browser.contexts[0].new_page()
            try:
                page.set_viewport_size({"width": 1500, "height": 1000})
                page.goto(GUEST_APP)
                page.wait_for_selector("#data_analysis_recipe_id", timeout=180_000)
                page.wait_for_function("() => !document.documentElement.classList.contains('shiny-busy')", timeout=180_000)
                time.sleep(3)
                text = page.locator("body").inner_text()
                options = page.locator("#data_analysis_recipe_id option").all_inner_texts()
                self.out.mkdir(parents=True, exist_ok=True)
                page.screenshot(path=str(self.out / "namebudget_refused.png"))
            finally:
                page.close()
        self.info("namebudget: recipe options in the list", " | ".join(options))
        lines = [l for l in text.splitlines() if "shorten" in l.lower() or "too long" in l.lower() or "more than the" in l.lower() or stem[:25] in l]
        self.info("namebudget: the sentence on the page", " // ".join(lines)[:1500])
        self.add("namebudget: the too-long recipe is refused in plain words (name, excess, how to fix)", any("Shorten the recipe id" in l or "more than the" in l for l in lines), " // ".join(lines)[:400])
        self.add("namebudget: the too-long recipe is not in the list", not any(stem in o for o in options), f"{len(options)} options")
        self.add("namebudget: the demo recipe still opens", self.demo_continue_probe() == "ok")
        self.stop_app()
        self.box.run("long_recipe_clean", rf"Remove-Item '{folder}\recipes\{stem}*' -Force -ErrorAction SilentlyContinue; Move-Item '{folder}\sparmvet_settings.yaml.r4bak' '{folder}\sparmvet_settings.yaml' -Force; 'ok'", 60)

    def scenario_namebudget5(self) -> None:
        """R5 (D-1126): a recipe whose longest stored path is 114 characters is offered, one at 115 is refused (the audit recipe `<id>_audit` must fit as well) with the sentence that points to the user guide;
        a very long id wraps inside the side panel."""
        folder = self.app(APP_FOLDER)
        self.stop_app()
        ok_stem, over_stem = "p" * 25, "q" * 26
        long_stem = "a_recipe_id_that_goes_on_" + "and_on_" * 12 + "forever"
        for stem in (ok_stem, over_stem, long_stem):
            self.box.run("mk_" + stem[:6], rf"""$d = '{folder}\recipes'
(Get-Content "$d\1_test_data_ST22_dummy.yaml" -Raw -Encoding UTF8) -replace 'id: 1_test_data_ST22_dummy', 'id: {stem}' | Set-Content "$d\{stem}.yaml" -Encoding UTF8
Copy-Item "$d\1_test_data_ST22_dummy.data.yaml" "$d\{stem}.data.yaml"
'ok'""", 60)
        self.box.run("list_nb5", rf"""$f = '{folder}\sparmvet_settings.yaml'
Copy-Item $f "$f.r5bak" -Force
$t = Get-Content $f -Raw -Encoding UTF8
$t = $t -replace '(listed_data_analysis_recipes:\r?\n)', "`$1  - {ok_stem}`n  - {over_stem}`n  - {long_stem}`n"
Set-Content $f $t -Encoding UTF8
Select-String -Path $f -Pattern '{ok_stem}|{over_stem}' | Out-String""", 60)
        r = self.start_app(folder, label="namebudget5_start", wait=600)
        self.add("namebudget5: the app starts with three added recipes in its folder", r["seconds"] is not None, f"{r['seconds']:.0f} s" if r["seconds"] else r["text"][-300:])
        self.edge()
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.connect_over_cdp(CDP)
            page = browser.contexts[0].new_page()
            try:
                page.set_viewport_size({"width": 1500, "height": 1000})
                page.goto(GUEST_APP)
                page.wait_for_selector("#data_analysis_recipe_id", timeout=180_000)
                page.wait_for_function("() => !document.documentElement.classList.contains('shiny-busy')", timeout=180_000)
                time.sleep(3)
                text = page.locator("body").inner_text()
                options = page.locator("#data_analysis_recipe_id option").all_inner_texts()
                self.out.mkdir(parents=True, exist_ok=True)
                page.screenshot(path=str(self.out / "namebudget5_refused.png"))
                geometry = page.evaluate("""() => {
                    const sb = document.querySelector('#nav_sidebar') || document.querySelector('.sidebar');
                    const box = [...document.querySelectorAll('*')].filter(e => e.children.length === 0 && /goes_on_and_on/.test(e.textContent)).map(e => e.closest('div'));
                    const r = e => e ? {sw: e.scrollWidth, cw: e.clientWidth, w: Math.round(e.getBoundingClientRect().right)} : null;
                    return {sidebar: r(sb), boxes: box.map(r), docsw: document.documentElement.scrollWidth, docCw: document.documentElement.clientWidth};
                }""")
                self.info("namebudget5: geometry of the side panel and the box with the long id", json.dumps(geometry))
                el = page.locator("#nav_sidebar")
                if el.count():
                    el.first.screenshot(path=str(self.out / "namebudget5_sidepanel.png"))
            finally:
                page.close()
        self.info("namebudget5: recipe options in the list", " | ".join(options))
        lines = [l for l in text.splitlines() if "too long" in l.lower() or "shorten" in l.lower() or "more than the" in l.lower() or over_stem[:10] in l]
        self.info("namebudget5: the sentences on the page", " // ".join(lines)[:2500])
        body = " ".join(text.split())
        self.add("namebudget5: the recipe with a 114-character longest path is offered", any(ok_stem in o for o in options), f"{len(options)} options")
        self.add("namebudget5: the recipe with a 115-character longest path is refused and not in the list", not any(over_stem in o for o in options) and over_stem + "_audit" in body, f"{len(options)} options")
        self.add("namebudget5: the refusal says it is counted with its audit recipe and points to the user guide (not to a developer file)", "audit recipe" in body and "Keep recipe, table and plot ids short" in body and "current_limits.md" not in body, body[body.find("A name of this recipe"):][:500])
        self.add("namebudget5: the very long id is refused", not any(long_stem in o for o in options))
        g = json.loads(json.dumps(geometry))
        sb = g.get("sidebar") or {}
        self.add("namebudget5: the long id wraps inside the side panel (no horizontal scroll in it, boxes not wider than it)", bool(sb) and sb["sw"] <= sb["cw"] + 2 and all(b is None or b["sw"] <= b["cw"] + 2 for b in g.get("boxes", [])), json.dumps(g))
        self.add("namebudget5: the demo recipe still opens", self.demo_continue_probe() == "ok")
        self.stop_app()
        self.box.run("nb5_clean", rf"Remove-Item '{folder}\recipes\{ok_stem}*','{folder}\recipes\{over_stem}*','{folder}\recipes\{long_stem}*' -Force -ErrorAction SilentlyContinue; Move-Item '{folder}\sparmvet_settings.yaml.r5bak' '{folder}\sparmvet_settings.yaml' -Force; 'ok'", 60)

    def scenario_auditrecipe(self) -> None:
        """R5 (D-1126): the audit recipe that the demo walk exported is put in the recipes folder the way the tester guide says (copy the file, its example-data file, list it in the settings, restart) and must OPEN and draw."""
        folder = self.app(APP_FOLDER)
        stem = "1_test_data_ST22_dummy_audit"
        found = sorted(Path(self.out).parent.rglob(f"{stem}.yaml"), key=lambda q: q.stat().st_mtime)
        self.add("auditrecipe: the walk kept the exported audit recipe", bool(found), str(found[:1]))
        if not found:
            return
        text = found[-1].read_text(encoding="utf-8")
        self.add("auditrecipe: it contains plasmid_by_country and says it is an audit of the demo", "plasmid_by_country" in text and "audit_of" in text, f"{len(text)} chars")
        self.stop_app()
        (self.args.work / "shared" / f"{stem}.yaml").write_text(text, encoding="utf-8")
        out = self.box.run("audit_put", rf"""$d = '{folder}\recipes'
Copy-Item 'Z:\{stem}.yaml' "$d\{stem}.yaml" -Force
(Get-Content "$d\1_test_data_ST22_dummy.data.yaml" -Raw -Encoding UTF8) -replace 'recipe_id: 1_test_data_ST22_dummy', 'recipe_id: {stem}' | Set-Content "$d\{stem}.data.yaml" -Encoding UTF8
$f = '{folder}\sparmvet_settings.yaml'
Copy-Item $f "$f.r5bak2" -Force
$t = Get-Content $f -Raw -Encoding UTF8
$t = $t -replace '(listed_data_analysis_recipes:\r?\n)', "`$1  - {stem}`n"
Set-Content $f $t -Encoding UTF8
Select-String -Path $f -Pattern '{stem}' | Out-String
Select-String -Path "$d\{stem}.data.yaml" -Pattern 'recipe_id' | Out-String""", 60)
        self.info("auditrecipe: steps done in the recipes folder", out.strip())
        r = self.start_app(folder, label="auditrecipe_start", wait=600)
        self.add("auditrecipe: the app starts with the audit recipe listed", r["seconds"] is not None, f"{r['seconds']:.0f} s" if r["seconds"] else r["text"][-300:])
        self.last_page_text = ""
        result = self.demo_continue_probe(recipe=stem, shot="auditrecipe_open.png")
        self.add("auditrecipe: the audit recipe OPENS (plots area appears after Continue on its example data)", result == "ok", result)
        body = " ".join(self.last_page_text.split())
        self.info("auditrecipe: page text after opening (first 1500)", body[:1500])
        self.add("auditrecipe: its plots are there (plasmid by country shown) and no error text", "lasmid" in body and "could not" not in body.lower(), body[:300])
        self.stop_app()
        self.box.run("audit_clean", rf"Remove-Item '{folder}\recipes\{stem}*' -Force -ErrorAction SilentlyContinue; Move-Item '{folder}\sparmvet_settings.yaml.r5bak2' '{folder}\sparmvet_settings.yaml' -Force; 'ok'", 60)

    def scenario_auditplots(self) -> None:
        """R5 (D-1126, second look): the audit recipe of the demo opens and EVERY plot tab draws a picture (the first check only saw that the page opened); screenshot of Plasmid Dynamics."""
        folder = self.app(APP_FOLDER)
        stem = "1_test_data_ST22_dummy_audit"
        self.stop_app()
        out = self.box.run("auditplots_put", rf"""$d = '{folder}\recipes'
Copy-Item 'Z:\{stem}.yaml' "$d\{stem}.yaml" -Force
(Get-Content "$d\1_test_data_ST22_dummy.data.yaml" -Raw -Encoding UTF8) -replace 'recipe_id: 1_test_data_ST22_dummy', 'recipe_id: {stem}' | Set-Content "$d\{stem}.data.yaml" -Encoding UTF8
$f = '{folder}\sparmvet_settings.yaml'
Copy-Item $f "$f.r5bak3" -Force
$t = Get-Content $f -Raw -Encoding UTF8
$t = $t -replace '(listed_data_analysis_recipes:\r?\n)', "`$1  - {stem}`n"
Set-Content $f $t -Encoding UTF8
'ok'""", 60)
        r = self.start_app(folder, label="auditplots_start", wait=600)
        self.add("auditplots: the app starts", r["seconds"] is not None, f"{r['seconds']:.0f} s" if r["seconds"] else r["text"][-300:])
        self.edge()
        from playwright.sync_api import sync_playwright
        bad, tabs = [], []
        with sync_playwright() as p:
            browser = p.chromium.connect_over_cdp(CDP)
            page = browser.contexts[0].new_page()
            try:
                page.set_viewport_size({"width": 1500, "height": 1000})
                page.goto(GUEST_APP)
                page.wait_for_selector("#data_analysis_recipe_id", timeout=180_000)
                page.wait_for_function("() => !document.documentElement.classList.contains('shiny-busy')", timeout=180_000)
                page.locator("#data_analysis_recipe_id").select_option(stem)
                page.locator("#example_data_continue").or_(page.get_by_text("Continue this session")).first.wait_for(timeout=240_000)
                if page.locator("#example_data_continue").count():
                    page.locator("#example_data_continue").click()
                else:
                    page.get_by_text("Continue this session").first.click()
                page.locator(walk.GROUP).first.wait_for(timeout=240_000)
                idle = lambda t=120_000: page.wait_for_function("() => !document.documentElement.classList.contains('shiny-busy')", timeout=t)
                time.sleep(5)
                idle()
                tabs = page.evaluate("""() => Array.from(document.querySelectorAll("a.nav-link[data-value^='subtab_']")).map(t => {
                    const pane = t.closest('.tab-pane'); return {sub: t.getAttribute('data-value'), group: pane ? pane.getAttribute('data-value') : null, label: t.textContent.trim()}; })""")
                self.out.mkdir(parents=True, exist_ok=True)
                for t in tabs:
                    try:
                        if t["group"]:
                            page.locator(f"a.nav-link[data-value='{t['group']}']").first.click()
                            idle(60_000)
                        page.locator(f"a.nav-link[data-value='{t['sub']}']").first.click()
                        idle(120_000)
                        page.wait_for_function("() => Array.from(document.querySelectorAll('.tab-pane.active .shiny-plot-output img, .tab-pane.active img')).some(e => e.complete && e.naturalWidth > 0 && e.offsetParent !== null)", timeout=60_000)
                        if page.locator(".shiny-output-error").count():
                            bad.append(f"{t['sub']}: {page.locator('.shiny-output-error').first.inner_text()[:80]}")
                        if "plasmid_by_country" in t["sub"]:
                            time.sleep(3)
                            page.screenshot(path=str(self.out / "auditplots_plasmid_by_country.png"))
                    except Exception as error:                   # noqa: BLE001
                        bad.append(f"{t['sub']}: {str(error)[:70]}")
            finally:
                page.close()
        self.info("auditplots: plot tabs", ", ".join(t["sub"] for t in tabs))
        self.add(f"auditplots: every plot tab of the audit recipe draws a picture ({len(tabs)} plots)", len(tabs) >= 10 and not bad, "; ".join(bad[:8]) or f"{len(tabs)} plots")
        self.add("auditplots: plasmid_by_country is one of its plots", any("plasmid_by_country" in t["sub"] for t in tabs), "")
        self.stop_app()
        self.box.run("auditplots_clean", rf"Remove-Item '{folder}\recipes\{stem}*' -Force -ErrorAction SilentlyContinue; Move-Item '{folder}\sparmvet_settings.yaml.r5bak3' '{folder}\sparmvet_settings.yaml' -Force; 'ok'", 60)

    def scenario_dltime(self) -> None:
        """R4: the time of every download of the uv way on Windows, with the real download code (curl.exe first, D-1119)."""
        folder = self.app(APP_FOLDER)
        (self.args.work / "shared" / "dltime.py").write_text(Path(__file__).with_name("download_times.py").read_text(encoding="utf-8"), encoding="utf-8")
        text = self.box.run("dltime", rf"Set-Location '{folder}'; & '.\python\python.exe' Z:\dltime.py 2>&1 | Out-String", 1500)
        self.info("dltime: every download with the real code (Windows)", text[:6000])
        bad = [l for l in text.splitlines() if l.startswith("FAIL")]
        self.add("dltime: every pinned file downloads and checks on Windows from the first source", "quarto windows" in text and not bad, "; ".join(bad)[:400])

    def scenario_uvinterrupt(self) -> None:
        """The downloads of the uv way (Quarto, TinyTeX, the headless browser) on the already unpacked and completed uv folder (scenario `uv` first). What an interrupted installation leaves is checked in
        three ways: (A) the states it leaves are made by hand (the record `ARCHIVE.txt`, written LAST, is missing; extra TeX packages are missing; a leftover `.part` of a download is there) and the next
        normal start must install again, not take the tree as installed; (B) a real stop: TinyTeX is removed, its installation is started and the whole process tree is stopped in the middle of it;
        (C) the next start completes it. The download of Quarto (130 MB) is too quick, and its unpack too atomic, to stop in the middle (the first try of this scenario never caught them)."""
        folder = self.app(BASE + r"\uv", source=True)
        self.stop_app()
        state = rf"""Set-Location '{folder}'
"quarto ARCHIVE: " + (Test-Path 'quarto\ARCHIVE.txt') + " " + $(if (Test-Path 'quarto\ARCHIVE.txt') {{ (Get-Item 'quarto\ARCHIVE.txt').LastWriteTime.ToString('s') }})
"tinytex ARCHIVE: " + (Test-Path 'tinytex\ARCHIVE.txt') + " " + $(if (Test-Path 'tinytex\ARCHIVE.txt') {{ (Get-Item 'tinytex\ARCHIVE.txt').LastWriteTime.ToString('s') }})
"chromium ARCHIVE: " + (Test-Path 'chromium\ARCHIVE.txt')
"quarto version: " + (& '.\quarto\bin\quarto.exe' --version 2>&1 | Out-String).Trim()
"lua-ul.sty found: " + @(Get-ChildItem tinytex -Recurse -Filter lua-ul.sty -ErrorAction SilentlyContinue).Count
"soul.sty found: " + @(Get-ChildItem tinytex -Recurse -Filter soul.sty -ErrorAction SilentlyContinue).Count
"luacolor.sty found: " + @(Get-ChildItem tinytex -Recurse -Filter luacolor.sty -ErrorAction SilentlyContinue).Count
"part files: " + @(Get-ChildItem -Recurse -Filter *.part -ErrorAction SilentlyContinue).Count
"""
        before = self.box.run("uvint_state0", state, 180)
        self.info("uv interrupt: state before (the uv scenario completed everything)", before.strip().replace("\n", " | "))
        self.add("uv interrupt: the folder starts complete (Quarto, TinyTeX, the browser, the extra TeX packages)",
                 all(x in before for x in ("quarto ARCHIVE: True", "tinytex ARCHIVE: True", "chromium ARCHIVE: True")) and "lua-ul.sty found: 0" not in before, before.strip()[-400:])
        # A: the states of an interrupted installation, made by hand; Quarto's record missing, TinyTeX's record and three extra packages missing, a leftover .part of the Quarto download
        self.box.run("uvint_break", rf"""Set-Location '{folder}'
Remove-Item 'quarto\ARCHIVE.txt' -Force
Remove-Item 'tinytex\ARCHIVE.txt' -Force
foreach ($n in 'lua-ul.sty','soul.sty','luacolor.sty') {{ Get-ChildItem tinytex -Recurse -Filter $n -ErrorAction SilentlyContinue | Remove-Item -Force }}
New-Item -ItemType Directory -Force '_quarto_download' | Out-Null
[IO.File]::WriteAllBytes((Join-Path (Resolve-Path '_quarto_download') 'quarto-1.8.27-win.zip.part'), (New-Object byte[] (30MB)))
'broken by hand'
""", 120)
        started = time.time()
        r = self.start_app(folder, bat="start-uv.bat", watch=240, wait=1500, label="uvint_redo")
        self.add("uv interrupt A: the next start installs Quarto and TinyTeX again (their records are missing) and the app answers", r["seconds"] is not None, f"{time.time() - started:.0f} s" if r["seconds"] else r["text"][-400:])
        a = self.box.run("uvint_state1", state, 180)
        self.info("uv interrupt A: state after the next start", a.strip().replace("\n", " | "))
        self.add("uv interrupt A: both records are written again, the three extra TeX packages are back, Quarto runs, no .part is left",
                 "quarto ARCHIVE: True" in a and "tinytex ARCHIVE: True" in a and "lua-ul.sty found: 0" not in a and "soul.sty found: 0" not in a and "luacolor.sty found: 0" not in a
                 and "part files: 0" in a and "quarto version: 1.8" in a, a.strip()[-500:])
        self.stop_app()
        def run_and_stop(label: str, wait_for: str, timeout: int = 900) -> str:
            """Start the uv way in a hidden window, stop the whole process tree when `wait_for` (a PowerShell condition) holds, and say what is on disk."""
            script = rf"""Set-Location '{folder}'
$uv = if (Get-Command uv -ErrorAction SilentlyContinue) {{ 'uv' }} else {{ "$env:USERPROFILE\.local\bin\uv.exe" }}
$env:PYTHONUTF8 = '1'
$p = Start-Process $uv -ArgumentList 'run','--frozen','--no-dev','python','-I','-X','utf8','launch.py','--fetch-quarto','--fetch-tinytex','--fetch-chromium','--no-browser' -WindowStyle Hidden -PassThru -RedirectStandardOutput C:\Users\tester\uvint_{label}.out -RedirectStandardError C:\Users\tester\uvint_{label}.err
$t = [Diagnostics.Stopwatch]::StartNew(); $hit = $false
while ($t.Elapsed.TotalSeconds -lt {timeout}) {{
  if ({wait_for}) {{ $hit = $true; break }}
  if ($p.HasExited) {{ break }}
  Start-Sleep -Milliseconds 500
}}
"CONDITION_MET=$hit AFTER=" + [int]$t.Elapsed.TotalSeconds + " EXITED=" + $p.HasExited
taskkill /PID $p.Id /T /F | Out-Null
Get-Process python -ErrorAction SilentlyContinue | Where-Object {{ $_.Path -like '{folder}*' -or $_.Path -like 'C:\Users\tester\AppData\*' }} | Stop-Process -Force -ErrorAction SilentlyContinue
Start-Sleep 3
function Has($f) {{ Test-Path $f }}
"quarto folder: " + (Has 'quarto') + "; quarto ARCHIVE.txt: " + (Has 'quarto\ARCHIVE.txt')
"tinytex folder: " + (Has 'tinytex') + "; tinytex ARCHIVE.txt: " + (Has 'tinytex\ARCHIVE.txt')
"chromium folder: " + (Has 'chromium') + "; chromium ARCHIVE.txt: " + (Has 'chromium\ARCHIVE.txt')
"part files: " + ((Get-ChildItem -Recurse -Filter *.part -ErrorAction SilentlyContinue | ForEach-Object {{ $_.Name + ' ' + $_.Length }}) -join ', ')
"""
            return self.box.run(f"uvint_{label}", script, timeout + 120)

        # B: a real stop in the middle of the TinyTeX installation (its folder and its archive are removed; the Quarto and the browser stay)
        self.box.run("uvint_reset_tex", rf"""Set-Location '{folder}'
foreach ($d in 'tinytex','_tinytex_download') {{ if (Test-Path $d) {{ Remove-Item $d -Recurse -Force -ErrorAction SilentlyContinue }} }}
'tinytex removed'
""", 300)
        b = run_and_stop("b", "((Test-Path 'tinytex') -and -not (Test-Path 'tinytex\\ARCHIVE.txt') -and ((Get-ChildItem 'tinytex' -Recurse -File -ErrorAction SilentlyContinue | Measure-Object).Count -gt 300))", timeout=600)
        self.info("uv interrupt B: stopped in the middle of the TinyTeX installation", b.strip().replace("\n", " | "))
        self.add("uv interrupt B: the TinyTeX installation was stopped in the middle: its folder is there without ARCHIVE.txt (so it is not taken as installed)", "CONDITION_MET=True" in b and "tinytex ARCHIVE.txt: False" in b, b.strip()[-400:])
        r = self.start_app(folder, bat="start-uv.bat", watch=240, wait=1500, label="uvint_final")
        self.add("uv interrupt C: the next normal start finishes the installation and the app answers", r["seconds"] is not None, f"{r['seconds']:.0f} s" if r["seconds"] else r["text"][-400:])
        c = self.box.run("uvint_state2", state, 180)
        self.info("uv interrupt C: what is on disk", c.strip().replace("\n", " | "))
        self.add("uv interrupt C: TinyTeX is complete again (ARCHIVE.txt, the extra TeX packages), Quarto runs, no .part is left",
                 "tinytex ARCHIVE: True" in c and "lua-ul.sty found: 0" not in c and "soul.sty found: 0" not in c and "luacolor.sty found: 0" not in c and "part files: 0" in c and "quarto version: 1.8" in c, c.strip()[-500:])
        self.browser_walk("oneword", "walk_uv_after_interrupt")      # one Word export with the tools that were completed after the stop
        self.stop_app()

    def scenario_uv(self) -> None:
        folder = BASE + r"\uv"
        text = self.box.run("uv_install", r"""powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex" 2>&1 | Out-String
"UV EXISTS: " + (Test-Path "$env:USERPROFILE\.local\bin\uv.exe")
""", 400)
        self.add("uv installs for the ordinary user with the documented PowerShell line (no administrator)", "UV EXISTS: True" in text, text.strip()[-500:])
        v = self.unpack(self.args.source_zip.name, folder, "uvzip", timeout=300)
        self.add("the small source zip unpacks", int(v.get("FILES", "0") or 0) > 20, f"{v.get('FILES')} files")
        start = time.time()
        r = self.start_app(self.app(folder, source=True), bat="start-uv.bat", watch=240, wait=1200, label="uv_start")
        self.info("security dialogs met by the uv way", r["dialogs"].replace("\n", " || ") or "none")
        self.add("start-uv.bat: the first start downloads Python and the libraries and the app answers", r["seconds"] is not None, f"{time.time() - start:.0f} s" if r["seconds"] else r["text"][-500:])
        self.screen("06_uv_first_start")
        if r["seconds"] is not None:
            self.browser_walk("first", "walk_uv")
        self.stop_app()


SCENARIOS = ["identity", "unpack", "start", "walk", "restart", "word", "folders", "update", "offline", "quiet", "longpath", "documents", "uv", "uvinterrupt", "namebudget", "namebudget5", "auditrecipe", "auditplots", "dltime"]


def parse_args(argv: Optional[Iterable[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["up", "run", "shot", "down"], help="what to do (see above)")
    parser.add_argument("name", nargs="?", default="screen", help="shot: the file name of the screenshot")
    parser.add_argument("--work", type=Path, required=True, help="the work folder (the Windows disk, the shared folder; keep it under ~/Documents)")
    parser.add_argument("--report", type=Path, default=None, help="folder for the report and the screenshots (default: <work>/report)")
    parser.add_argument("--zip", type=Path, help="run: the full Windows zip")
    parser.add_argument("--source-zip", type=Path, help="run: the small source zip (uv way)")
    parser.add_argument("--scenarios", default=",".join(s for s in SCENARIOS if s != "longpath"), help="run: comma-separated (default: all but longpath; choices: %s)" % ", ".join(SCENARIOS))
    parser.add_argument("--base", default=BASE, help="the folder the tests unpack into (default: %(default)s; the Documents folder of the user is C:\\Users\\tester\\Documents)")
    parser.add_argument("--version", default="11e", help="up: dockur/windows VERSION (default: %(default)s, Windows 11 Enterprise Evaluation)")
    parser.add_argument("--ram", default="4G", help="up: RAM of the Windows (default: %(default)s)")
    parser.add_argument("--cores", default="4", help="up: CPU cores (default: %(default)s)")
    parser.add_argument("--disk", default="64G", help="up: size of the Windows disk (default: %(default)s)")
    parser.add_argument("--purge", action="store_true", help="down: also remove the Windows disk, the downloaded image and the shared zips")
    args = parser.parse_args(list(argv) if argv is not None else None)
    args.work = args.work.resolve()
    args.report = (args.report or args.work / "report").resolve()
    return args


def main(argv: Optional[Iterable[str]] = None) -> int:
    args = parse_args(argv)
    global BASE, APP_FOLDER
    BASE, APP_FOLDER = args.base, args.base + "\\app 1"
    box = WinBox(args.work, args.report)
    if args.command == "up":
        box.prepare(args.version, args.ram, args.cores, args.disk)
        box.up()
        print("Windows is starting; waiting for the user `tester` (the first time: download and install, about 25 minutes). Screen: http://127.0.0.1:8006")
        box.wait_ready()
        box.ensure_tester()
        print("ready")
        return 0
    if args.command == "shot":
        print(box.shot(args.name))
        return 0
    if args.command == "down":
        print(box.down(args.purge))
        return 0
    if not args.zip or not args.source_zip:
        print("run needs --zip and --source-zip", file=sys.stderr)
        return 2
    suite = Suite(args)
    suite.box.prepare(args.version, args.ram, args.cores, args.disk)
    suite.box.wait_ready(5)
    print("profile folder of tester:", suite.box.detect_profile())
    suite.deliver_tools()
    wanted = [s.strip() for s in args.scenarios.split(",") if s.strip()]
    for name in SCENARIOS:
        if name not in wanted:
            continue
        print(f"\n=== {name} ===", flush=True)
        try:
            getattr(suite, "scenario_" + name if name != "identity" else "identity")()
        except Exception as error:                       # noqa: BLE001
            suite.report.add(name, "FAIL", f"{type(error).__name__}: {error}"[:600], 0, suite.screen(f"FAIL_{name}"))
        suite.report.save(args.report, "Windows sandbox install tests", "windows_report")        # after every scenario: a stop loses nothing
    suite.report.save(args.report, "Windows sandbox install tests", "windows_report")
    print(f"\n{len(suite.report.checks)} checks, {len(suite.report.failed)} failed. Report: {args.report / 'windows_report.md'}")
    return 1 if suite.report.failed else 0


if __name__ == "__main__":
    sys.exit(main())
