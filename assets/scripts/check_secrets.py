#!/usr/bin/env python3
"""Refuse a password, secret, token or API key written as text in the files of the repository.

Without options: checks every file git tracks in the working tree.
--install-hook: writes git's own pre-push hook into this repository (once per clone; all its worktrees share it).
--pre-push: what that hook runs. It reads from standard input the refs git is about to push, ALL of them, and checks what no remote has yet: the lines each new commit adds (a value
added and removed again is still pushed), the commit and tag messages, and the files at each pushed tip; then gitleaks, with its values redacted, when it is installed
(its few allowed places are in `.gitleaks.toml`). A push from a folder whose branch has no copy of this script is let through with a line that says it was not checked.

A finding is printed as file, line and kind. The value is never printed.

What it finds, line by line: a name like password, passwd, pwd, secret, token or api key given a text value (also without quotes in settings, `.env*` and shell files, and as the
default of `os.environ.get` / `os.getenv`); `net user <name> <word>`; `PASSWORD=<word>` (and `..._PWD=`, `..._TOKEN=`, `..._SECRET=`, `..._API_KEY=`), as in a podman or docker call;
the Windows autologon value `DefaultPassword ... /d <word>`.
What it cannot see: a value under another name (`pw`, `pass`, `passphrase`, `credential`, `access_key`, `private_key`); a value built from parts, in brackets or after `or`; a list
of arguments (`["net", "user", name, word]`, `"--password", word`); `-u user:word`, `sshpass -p word`, `user:word@host`; `ConvertTo-SecureString`; a value on the line after its
name; an unquoted value in a Python or Markdown file that is not in capitals, or followed by more words in YAML; a value that starts like a placeholder ($ % < { * [ & ! | >) or
holds `{`; the content of binary and compressed files; files git does not track; a test machine's folder. The push check also misses: `git push --no-verify`; a clone without
the hook; changes made on GitHub; commits any remote already has; without gitleaks, everything only gitleaks knows.
Placeholders are allowed (`<token>`, `$VAR`, `%VAR%`, `{name}`, `__NAME__`); the made-up values of the tests are listed in ALLOWED_IN_TESTS and count only under a `tests` folder.

Exit code 0: nothing found. 1: found, or the check could not be done.
Install: ./.venv/bin/python assets/scripts/check_secrets.py --install-hook
Example: ./.venv/bin/python assets/scripts/check_secrets.py
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Iterable, List, NamedTuple, Optional, Tuple

ALLOWED_IN_TESTS = frozenset({"sk-should-not-pass", "tok-should-not-pass", "app-key", "other-app-key", "SECRETCONTENT", "SHORTCODEVALUE"})
# (file, value) pairs looked at one by one, not secrets: the NAME of a settings key; the word shown for an empty cell; a made-up text of a test of hostile sessions; an invented path of
# a test of a failed write; the planted value of the hygiene check's test; the name of a constant that holds a made-up key in a browser test (older commits hold the last five, so a rename would leave the push
# check red). Only that value in that file is let through.
NOT_SECRETS = frozenset({
    ("libs/test_lab/src/test_lab/anonymiser.py", "pseudonymisation_secret"),
    ("app/blueprint/form_text.py", "(empty cell)"),
    ("libs/blueprint_arch/tests/test_session_hostile.py", "secret: sentinel-3f9a\\n"),
    ("app/tests/test_testlab_write_fault.py", "/somewhere/of/the/app/out_3/data.tsv"),
    ("app/tests/test_hygiene_check.py", "hunter2-planted-secret"),
    ("app/tests/test_typed_key_stays_out_browser.py", "PLANTED"),
    # the invented key of a stand-in upload: an earlier commit holds it (the file no longer does), and the push check reads the lines of every commit
    ("app/tests/test_release_versions.py", "placeholder"),
})
SKIPPED = ("app/src/www/vendor/",)                     # third-party JavaScript, minified
SETTINGS_SUFFIXES = (".yaml", ".yml", ".env", ".ini", ".cfg", ".conf", ".toml", ".sh", ".bat", ".cmd", ".ps1", ".properties", "Dockerfile")

_WORD = r"(?:passw(?:or)?d|passwd|(?<![a-z])pwd(?![a-z])|secret|token|api[_-]?key)"
_NAME = rf"(?<![\w.-])[\w.-]*?{_WORD}[\w-]*"                 # starts only at the start of a word: a long line is read once, not once per character
_HINT = re.compile(rf"(?i){_WORD}|net\s+user")                   # no rule can match a line without one of these (cheap, and most lines have none)
RULES = (
    ("text value for a secret name", re.compile(rf"""(?i){_NAME}["']?\]?\s*(?::\s*(?:str|Optional\[str\]|str\s*\|\s*None)\s*)?(?:=|:)\s*[rbuf]{{0,2}}(?P<q>["'])(?P<value>(?:(?!(?P=q)).)*)(?P=q)""")),
    ("default value for a secret name", re.compile(rf"""(?i)(?:environ\.get|getenv)\(\s*["']{_NAME}["']\s*,\s*[rbuf]{{0,2}}(?P<q>["'])(?P<value>(?:(?!(?P=q)).)*)(?P=q)""")),
    ("NAME=word (environment, podman or docker)", re.compile(r"""(?<![A-Z0-9_])[A-Z0-9_]*(?:PASSWORD|PASSWD|SECRET|TOKEN|API_KEY|_PWD(?==[^/]))=(?P<value>[^\s"',;)\\`|]+)""")),
    ("net user <name> <word>", re.compile(r"""\bnet\s+user\s+(?!/)\S+\s+(?:"(?P<quoted>[^"]*)"|(?P<value>[^\s/"`|>&][^\s`|]*))""")),
    ("autologon DefaultPassword", re.compile(r"""DefaultPassword\b.*?/d\s+"?(?P<value>[^\s"]+)""")),
)
SETTINGS_RULE = ("unquoted value in a settings file", re.compile(rf"""(?i)^\s*(?:-\s+|export\s+|set\s+|ENV\s+)?{_NAME}\s*[:=]\s*(?P<value>[^\s"'#]+)\s*(?:#.*)?$"""))


class Finding(NamedTuple):
    where: str
    line: int
    kind: str

    def __str__(self) -> str:
        return f"{self.where}:{self.line}: {self.kind} (value not shown)"


def _is_placeholder(value: str) -> bool:
    return not value or value[0] in "$%<{*[&!|>" or value.startswith(("__", "...")) or "{" in value or value in ("null", "None", "true", "false", "~")


def _in_tests(path: str) -> bool:
    return "tests" in Path(path).parts


def _is_not_a_secret(path: str, match: re.Match, value: str) -> bool:
    name = match.group(0)[:match.start("value") - match.start()].lower()
    if re.search(r"(?:env|var|variable)[\"'\]]*\s*[:=(]?\s*(?::\s*str\s*=\s*)?[rbuf\"' ]*$", name) and re.fullmatch(r"[A-Z][A-Z0-9_]+", value):
        return True                                             # `token_env: "SOME_TOKEN_NAME"`: the name of the environment variable that holds the value
    if "id-token" in name and value in ("read", "write", "none"):
        return True                                             # a permission of a GitHub workflow
    return len(value) < 3 or (path, value) in NOT_SECRETS or (_in_tests(path) and value in ALLOWED_IN_TESTS)


def check_line(path: str, line: str) -> Optional[str]:
    """The kind of the first rule the line breaks, or None."""
    if not _HINT.search(line):
        return None
    name = path.rsplit("/", 1)[-1]
    rules = RULES + ((SETTINGS_RULE,) if name.endswith(SETTINGS_SUFFIXES) or name.startswith(".env") else ())
    for kind, rule in rules:
        for match in rule.finditer(line):
            groups = match.groupdict()
            value = groups.get("value") if groups.get("value") is not None else groups.get("quoted") or ""
            if _is_placeholder(value) or ("value" in groups and groups["value"] is not None and _is_not_a_secret(path, match, value)):
                continue
            return kind
    return None


def check_text(path: str, data: bytes) -> List[Finding]:
    if path.startswith(SKIPPED) or b"\0" in data:
        return []
    lines = data.decode("utf-8", errors="replace").splitlines()
    return [Finding(path, number, kind) for number, line in enumerate(lines, 1) if (kind := check_line(path, line))]


def _git(root: Path, *args: str, stdin: Optional[bytes] = None) -> bytes:
    return subprocess.run(["git", "-C", str(root), "-c", "core.quotePath=false", *args], input=stdin, capture_output=True, check=True).stdout


def check_working_tree(root: Path) -> List[Finding]:
    found: List[Finding] = []
    for name in _git(root, "ls-files", "-z").decode("utf-8").split("\0"):
        path = root / name
        if name and path.is_file() and not path.is_symlink():
            found += check_text(name, path.read_bytes())
    return found


def check_commit_files(root: Path, commits: Iterable[str]) -> List[Finding]:
    """The files as they are in the `commits` (the pushed tips), whatever the working tree holds; a file that several of them share is read once."""
    blobs: dict = {}
    for commit in commits:
        for entry in _git(root, "ls-tree", "-r", "-z", commit).decode("utf-8").split("\0"):
            if entry:
                meta, name = entry.split("\t", 1)
                if meta.split()[1] == "blob":
                    blobs[(meta.split()[2], name)] = None
    out = _git(root, "cat-file", "--batch", stdin="".join(f"{sha}\n" for sha, _ in blobs).encode())
    found: List[Finding] = []
    at = 0
    for _, name in blobs:
        end = out.index(b"\n", at)
        size = int(out[at:end].split()[2])
        found += check_text(name, out[end + 1:end + 1 + size])
        at = end + 2 + size
    return found


def check_messages(root: Path, revisions: List[str], tags: Iterable[str]) -> List[Finding]:
    """The messages of the new commits and of the pushed annotated tags."""
    texts = [block for block in _git(root, "log", "--format=%x00%h%n%B", *revisions).decode("utf-8", errors="replace").split("\0") if block]
    for tag in tags:
        texts.append(f"{tag[:9]}\n" + _git(root, "cat-file", "tag", tag).decode("utf-8", errors="replace").partition("\n\n")[2])
    found: List[Finding] = []
    for block in texts:
        name, *lines = block.split("\n")
        found += [Finding(f"message of {name}", number, kind) for number, line in enumerate(lines, 1) if (kind := check_line("message", line))]
    return found


def check_added_lines(root: Path, revisions: Iterable[str]) -> List[Finding]:
    """The lines that the commits of `revisions` add, also in merges."""
    out = _git(root, "log", "-p", "-m", "--unified=0", "--no-color", "--no-ext-diff", "--no-textconv", "--src-prefix=a/", "--dst-prefix=b/", "--format=commit %h", *revisions)
    found: List[Finding] = []
    commit, path, number, header = "", "", 0, False
    for line in out.decode("utf-8", errors="replace").split("\n"):
        if line.startswith("commit "):
            commit = line.split()[1]
        elif line.startswith("diff --git "):
            header, path = True, ""
        elif header and line.startswith("+++ "):
            path = line[6:].rstrip("\t") if line.startswith("+++ b/") else ""
        elif line.startswith("@@"):
            header = False
            number = int(re.search(r"\+(\d+)", line).group(1))
        elif not header and line.startswith("+"):
            if path and not path.startswith(SKIPPED) and (kind := check_line(path, line[1:])):
                found.append(Finding(f"commit {commit} {path}", number, kind))
            number += 1
    return found


def check_push(root: Path, refs: Iterable[str]) -> Tuple[List[Finding], List[str]]:
    """Check what a push publishes. `refs` are the lines git gives a pre-push hook: `<local ref> <local sha> <remote ref> <remote sha>`, one for each ref pushed.

    Returns the findings and the `git log` arguments of the commits that no remote has yet (empty when there is nothing to check).
    """
    tips: List[str] = []
    published: List[str] = []
    tags: List[str] = []
    for line in refs:
        if not line.strip():
            continue
        _, local, _, remote = line.split()
        if set(local) == {"0"}:
            continue                                            # the ref is deleted: nothing is sent
        if _git(root, "cat-file", "-t", local).strip() == b"tag":
            tags.append(local)
        tips.append(_git(root, "rev-parse", "--verify", f"{local}^{{commit}}").decode().strip())
        if set(remote) != {"0"} and subprocess.run(["git", "-C", str(root), "cat-file", "-e", f"{remote}^{{commit}}"], capture_output=True).returncode == 0:
            published.append(f"^{remote}")                      # after a forced push elsewhere this computer may not hold that commit
    if not tips:
        return [], []
    revisions = [*tips, *published, "--not", "--remotes"]
    new_tips = [tip for tip in tips if _git(root, "rev-list", "--max-count=1", tip, *published, "--not", "--remotes")]
    found = check_messages(root, revisions, tags) + check_added_lines(root, revisions) + check_commit_files(root, new_tips)
    return found, revisions


def run_gitleaks(root: Path, revisions: List[str]) -> bool:
    """True when gitleaks found nothing or is not installed. Its output is redacted."""
    program = shutil.which("gitleaks")
    if not program:
        print("gitleaks is not installed: only the checks of this script were run")
        return True
    allowed = root / ".gitleaks.toml"
    config = [f"--config={allowed}"] if allowed.is_file() else []
    done = subprocess.run([program, "git", "--redact", "--no-banner", "--verbose", *config, f"--log-opts={' '.join(revisions)}", str(root)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if done.returncode != 0:
        print(done.stdout + done.stderr, file=sys.stderr)
    return done.returncode == 0


HOOK_MARK = "written by assets/scripts/check_secrets.py --install-hook"
HOOK = f"""#!/bin/sh
# pre-push hook, {HOOK_MARK}. git gives it every pushed ref on standard input.
root=$(git rev-parse --show-toplevel) || exit 1
check="$root/assets/scripts/check_secrets.py"
if [ ! -f "$check" ]; then
    echo "pre-push: NOT checked for passwords: this branch has no assets/scripts/check_secrets.py" >&2
    exit 0
fi
python="$(git rev-parse --path-format=absolute --git-common-dir)/../.venv/bin/python"
[ -x "$python" ] || python=python3
exec "$python" "$check" --root "$root" --pre-push
"""


def install_hook(root: Path) -> int:
    hook = root / _git(root, "rev-parse", "--git-path", "hooks/pre-push").decode().strip()
    if hook.exists() and HOOK_MARK not in hook.read_text(encoding="utf-8", errors="replace"):
        print(f"{hook} holds another hook: it was not changed. Move it away, or call this script from it.", file=sys.stderr)
        return 1
    hook.parent.mkdir(parents=True, exist_ok=True)
    hook.write_text(HOOK, encoding="utf-8")
    hook.chmod(0o755)
    print(f"installed {hook}")
    return 0


def main(argv: Optional[Iterable[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="the repository (default: the current folder)")
    parser.add_argument("--pre-push", action="store_true", help="check what is being pushed (the hook; reads git's ref lines on standard input), and run gitleaks when it is installed")
    parser.add_argument("--install-hook", action="store_true", help="write the pre-push hook of this repository")
    args = parser.parse_args(argv)
    try:
        root = Path(_git(args.root, "rev-parse", "--show-toplevel").decode().strip())
        if args.install_hook:
            return install_hook(root)
        if args.pre_push:
            if sys.stdin.isatty():                              # run by hand: the branch that is checked out
                head = _git(root, "rev-parse", "HEAD").decode().strip()
                refs = [f"HEAD {head} - {'0' * len(head)}"]
            else:
                refs = sys.stdin.read().splitlines()
            found, revisions = check_push(root, refs)
            leaks_ok = not revisions or run_gitleaks(root, revisions)
        else:
            found, leaks_ok = check_working_tree(root), True
    except subprocess.CalledProcessError as error:
        print(f"the check could not be done: git failed: {error.stderr.decode(errors='replace').strip()}", file=sys.stderr)
        return 1
    for finding in found:
        print(finding, file=sys.stderr)
    if found or not leaks_ok:
        print("A password, secret, token or key seems to be written as text. Take it out of the files AND of the commits not yet pushed.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
