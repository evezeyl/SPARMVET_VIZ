#!/usr/bin/env python3
"""Make the pin of the system libraries that the shipped Linux Chromium needs and a bare Linux lacks (D-1112): the `[libs]` part of release/chromium.toml.

What it does (rootless podman, no sudo, network for the package lists): starts a bare Ubuntu 22.04 container, installs the packages that the browser's libraries come from (the list below is the
`not found` of `ldd chrome-headless-shell` on that bare image, then again until nothing is missing), reads which libraries the browser really loads from them, and writes for each package its name,
version, file in the archive, SHA-256 (the archive's own, from its package list), and the library files to take. Ubuntu 22.04 (glibc 2.35) is the oldest system the libraries are meant for:
a library built on an older glibc runs on a newer one, not the other way round. NSS also opens its helper libraries (libsoftokn3 and others) by name at run time: they are taken too.

The output is written to the file named by --out (default: stdout). Run it again when the browser version changes (a new Chromium may need other libraries) and review the diff.
Example: ./.venv/bin/python assets/scripts/make_chromium_libs_pin.py --browser tmpAI/chromium --out tmpAI/chromium_libs.toml
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

IMAGE = "docker.io/library/ubuntu:22.04"
# The packages the libraries of the browser come from on a bare image (ldd of chrome-headless-shell 158 on ubuntu:22.04, 2026-12-08); the script then installs what they depend on.
PACKAGES = ("libnss3 libnspr4 libatk1.0-0 libatk-bridge2.0-0 libatspi2.0-0 libdbus-1-3 libexpat1 libgbm1 libglib2.0-0 libx11-6 libxcb1 libxcomposite1 libxdamage1 libxext6 "
            "libxfixes3 libxkbcommon0 libxrandr2 libasound2")
# Libraries that ldd of the browser does not show on the image of the probe but that other systems lack (found by running the bundle on a bare Ubuntu 24.04 and Debian 12, which have dropped
# libpcre3: GLib needs libpcre.so.3) or that a library opens by name at run time (NSS's softoken needs SQLite). Added by hand; the check "run on every bare system" is the test that keeps this list true.
FORCED = {"libpcre3": ["libpcre.so.3"], "libsqlite3-0": ["libsqlite3.so.0"]}
NSS_EXTRA = ["libfreebl3.so", "libfreeblpriv3.so", "libsoftokn3.so", "libnssckbi.so", "libnssdbm3.so", "libfreebl3.chk", "libfreeblpriv3.chk", "libsoftokn3.chk", "libnssdbm3.chk"]

PROBE = r"""
export DEBIAN_FRONTEND=noninteractive
dpkg-query -W -f='${Package}\n' | sort > /out/pre.txt
apt-get update -qq >/dev/null
apt-get install -y -qq --no-install-recommends %(packages)s >/dev/null 2>&1
dpkg-query -W -f='${Package}\n' | sort > /out/post.txt
comm -13 /out/pre.txt /out/post.txt > /out/new.txt
ldd /c/chrome-headless-shell > /out/ldd.txt
awk '/=> \//{print $3}' /out/ldd.txt | sort -u > /out/libs.txt
: > /out/used.txt
while read f; do
  pkg=$(dpkg -S "$f" 2>/dev/null | head -1 | cut -d: -f1)
  [ -z "$pkg" ] && pkg=$(dpkg -S "$(readlink -f "$f")" 2>/dev/null | head -1 | cut -d: -f1)
  if grep -qx "$pkg" /out/new.txt; then echo "$(basename "$f")|$pkg" >> /out/used.txt; fi
done < /out/libs.txt
%(forced)s
cut -d'|' -f2 /out/used.txt | sort -u > /out/pkgs.txt
: > /out/info.txt
for p in $(cat /out/pkgs.txt); do
  v=$(dpkg-query -W -f='${Version}' $p)
  echo "$p|$v|$(apt-cache show $p=$v | awk '/^Filename:/{print $2; exit}')|$(apt-cache show $p=$v | awk '/^SHA256:/{print $2; exit}')" >> /out/info.txt
done
echo finished > /out/finished
"""


def probe(browser: Path) -> dict:
    with tempfile.TemporaryDirectory() as work:
        out = Path(work)
        script = out / "probe.sh"
        forced = "\n".join(f'echo "{name}|{package}" >> /out/used.txt' for package, names in FORCED.items() for name in names)
        script.write_text(PROBE % {"packages": PACKAGES, "forced": forced}, encoding="utf-8")
        result = subprocess.run(["podman", "run", "--rm", "-v", f"{browser.resolve()}:/c:ro,z", "-v", f"{work}:/out:z", IMAGE, "sh", "/out/probe.sh"],
                                capture_output=True, text=True, encoding="utf-8", timeout=1800)
        if not (out / "finished").is_file():
            sys.exit("The probe did not finish:\n" + (result.stderr or result.stdout)[-1500:])
        missing = [line for line in (out / "ldd.txt").read_text(encoding="utf-8").splitlines() if "not found" in line]
        if missing:
            sys.exit("Libraries are still missing after the install: " + "; ".join(m.strip() for m in missing) + "\nAdd their packages to PACKAGES.")
        used: dict[str, list[str]] = {}
        for line in (out / "used.txt").read_text(encoding="utf-8").splitlines():
            name, package = line.split("|")
            used.setdefault(package, []).append(name)
        packages = []
        for line in (out / "info.txt").read_text(encoding="utf-8").splitlines():
            name, version, filename, sha = line.split("|")
            if not filename or not sha:
                sys.exit(f"The archive has no file or hash for {name} {version}.")
            packages.append({"name": name, "version": version, "file": filename, "sha256": sha, "take": sorted(used.get(name, [])) + (NSS_EXTRA if name == "libnss3" else [])})
        return {"packages": packages}


def render(data: dict) -> str:
    lines = ['[libs]',
             'distribution = "Ubuntu 22.04 (jammy)"',
             'base = "http://archive.ubuntu.com/ubuntu/"',
             'glibc_minimum = "2.35"',
             'folder = "lib"', ""]
    for package in data["packages"]:
        lines += ["[[libs.package]]", f'name = "{package["name"]}"', f'version = "{package["version"]}"', f'file = "{package["file"]}"', f'sha256 = "{package["sha256"]}"',
                  "take = [" + ", ".join(f'"{n}"' for n in package["take"]) + "]", ""]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--browser", required=True, type=Path, help="the folder that holds chrome-headless-shell (the unpacked browser archive)")
    parser.add_argument("--out", type=Path, help="write the pin here (default: print it)")
    args = parser.parse_args()
    if not (args.browser / "chrome-headless-shell").is_file():
        sys.exit(f"{args.browser} holds no chrome-headless-shell.")
    text = render(probe(args.browser))
    if args.out:
        args.out.write_text(text, encoding="utf-8")
        print(f"written: {args.out} ({text.count('[[libs.package]]')} packages)")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
