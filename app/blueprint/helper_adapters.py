"""The two backends of BLUEPRINT's Claude helper: the `claude` command line and the API (slice BP-S16; design of BLUEPRINT round 2, sections 7 and 7.2;
D-1143, D-1150, D-1146; ADR-076; finding F10).

One protocol: `available()` says yes or the plain reason; `ask(request)` sends the two texts of a `HelperRequest` (`app/blueprint/helper_request.py`)
unchanged and gives a `Proposal` (`app/blueprint/helper_proposal.py`) or an `AskFailed` with one plain sentence. Neither backend keeps a memory: the app
keeps the conversation and sends it each turn.

THE COMMAND LINE (`CliAdapter`). Every flag below is in `claude --help` of `claude` 2.1.291 (checked; `available()` reads the help of the installed
command and refuses when one is missing):
    claude --print --output-format json --json-schema <Proposal schema> --system-prompt-file instructions.md --tools "" --setting-sources ""
           --strict-mcp-config --disable-slash-commands --no-session-persistence --model <model>
with the message on standard input, run in a new folder that holds only `instructions.md`: the instructions go in a file, never as an argument (an argument
has a length limit, on Windows 32,767 characters for the whole command). The help text of the program names the flag only as `--system-prompt[-file]`; a
program whose help has neither spelling is too old and is refused. On Windows a command that is a `.cmd` or `.bat` file is refused: its arguments pass
through cmd.exe, which cuts a long text (8,191 characters) and reads quotes its own way. `--setting-sources ""` (D-1150): the person's own CLAUDE.md files, settings and hooks do not
load and the login is kept; `--system-prompt-file` replaces the command's own system text; `--tools ""` disables every tool (the command can read, write and run
nothing) and `--strict-mcp-config` with no config loads no tool server. The old adapter passed `--system`, which `claude` refuses, and had no tool limit
(F10); it stays until slice S21 and nothing here calls it. The command is the one the person installed; the app ships none. Every variable that can give a
sign-in or a key or send the request elsewhere is taken out of the command's environment (`_removed_from_the_command`), so the command line uses the person's
own login and never one handed over by the environment of the app (the API backend is the other choice of the toggle, D-1143).
Whether personal memory stays out is proved by the canary probe (`app/tests/test_blueprint_helper_canary.py`, run on request only).

THE API (`ApiAdapter`). The `anthropic` package is imported only when the API backend is used (a fake client is handed in by the tests; `anthropic` is in the app's requirements and `uv.lock` since S16b). The instructions are the `system` text (cached: the same text for the calls at one place), the message is one user message, and the
answer is asked in the Proposal form with structured output (`output_config.format`, a JSON schema). The key is the PERSON's (D-1857): the caller gives it (the
key typed in the panel or the one in the keyring, `helper_access.ApiKeyHolder`, slice S16b); no key is read from the environment, and without one nothing is sent.
The library would otherwise read `ANTHROPIC_API_KEY` or `ANTHROPIC_AUTH_TOKEN` itself, only when no key is given to it; and it adds the headers of
`ANTHROPIC_CUSTOM_HEADERS` over the key even then, so a header there that signs in is a reason to send nothing. The key is read at each call, never kept by the
adapter, and never put in an error text. It is sent only to `API_ADDRESS`, never to the `ANTHROPIC_BASE_URL` of the environment.

Consumed by: the Claude panel (slice S20) through `app/blueprint/helper_access.py` (the switch and the key, S16b). If deleted: BLUEPRINT has no Claude helper; building recipes is unaffected.

PROVISIONAL (the builder's; the owner has not seen them): the time limit (300 s); the folder made new for each call; which variables are taken out of the command's environment (so a person's own gateway or cloud sign-in by variable does not work);
`max_tokens` 16000; reading the command's answer from `structured_output`, else from `result` as JSON text (not checked against a real run: the canary probe
checks it); no server-side fallback to another model (a refusal is told, nothing goes to a model the person did not choose); every sentence.

# @deps
# provides: constant:INSTRUCTIONS_FILE_NAME, class:CliAdapter, class:ApiAdapter, class:Availability, class:AskFailed, constant:CLI_FLAGS, function:read_answer
# consumes: app/blueprint/helper_proposal.py (PROPOSAL_SCHEMA, parse_proposal, Proposal, ProposalRefused), app/blueprint/helper_request.py (HelperRequest)
# consumed_by: app/blueprint/helper_access.py (make_adapter, imported inside it only), app/blueprint/helper_tab.py (AskFailed), app/tests/test_blueprint_helper.py, app/tests/test_blueprint_helper_canary.py, app/tests/test_blueprint_helper_access.py
# doc: .claude/design/spaces/BLUEPRINT.md (sections 7, 7.2), .claude/knowledge/decision_ledger.md (D-1143, D-1150, D-1146, D-1857)
# @end_deps
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping, Optional, Union

from app.blueprint.helper_proposal import PROPOSAL_SCHEMA, Proposal, ProposalRefused, parse_proposal
from app.blueprint.helper_request import HelperRequest

# Every flag the command line needs; `available()` checks each in `claude --help`.
CLI_FLAGS = ("--print", "--output-format", "--json-schema", "--tools", "--setting-sources", "--strict-mcp-config",
             "--disable-slash-commands", "--no-session-persistence", "--model")
# `--system-prompt-file` has no line of its own in `claude --help` (2.1.291): the help writes `--system-prompt[-file]`; either spelling is accepted.
# The official command line reference (https://code.claude.com/docs/en/cli-reference, read 2026-12-25) has `--system-prompt-file`: "Load system prompt from a
# file, replacing the default prompt", and says the system prompt flags "work in both interactive and non-interactive modes". Not verified by a real call.
_FILE_FLAG = re.compile(r"--system-prompt-file(?![\w-])|--system-prompt\[-file\]")
INSTRUCTIONS_FILE_NAME = "instructions.md"
_SHELL_FILES = (".cmd", ".bat")
# The command gets only the person's own stored sign-in (items 504, 505): every variable named CLAUDE* or ANTHROPIC* is taken out of its environment, except the two
# it needs (the person's own folder, and the shell it uses on Windows). Whole families rather than single names, so that a name of a later program version is
# covered too; the rest of the environment (path, home, language, proxy, temporary folder, certificates) stays, so that the program runs as it does for the
# person. PROVISIONAL: a sign-in given by variables (gateway, cloud) is therefore not passed on.
_REMOVED_PREFIXES = ("ANTHROPIC", "CLAUDE")
_KEPT_NAMES = ("CLAUDE_CONFIG_DIR", "CLAUDE_CODE_GIT_BASH_PATH")
_REMOVED_NAMES = ("AWS_BEARER_TOKEN_BEDROCK",)        # a sign-in of another provider, outside the two families
# The only address the API key is sent to; `ANTHROPIC_BASE_URL` of the app's environment is not followed.
API_ADDRESS = "https://api.anthropic.com"


def _removed_from_the_command(name: str) -> bool:
    upper = name.upper()                                  # Windows does not tell the cases of a variable name apart
    return upper in _REMOVED_NAMES or (upper.startswith(_REMOVED_PREFIXES) and upper not in _KEPT_NAMES)
_SCHEMA_TEXT = json.dumps(PROPOSAL_SCHEMA, sort_keys=True, separators=(",", ":"))


@dataclass(frozen=True)
class Availability:
    ok: bool
    reason: str = ""


@dataclass(frozen=True)
class AskFailed:
    """The helper gave no proposal; one plain sentence. Nothing of the draft changed."""
    message: str


Answer = Union[Proposal, AskFailed]


def read_answer(data: Any) -> Answer:
    """A backend's JSON answer as a Proposal, or the plain reason it is not one."""
    try:
        return parse_proposal(data)
    except ProposalRefused as error:
        return AskFailed(f"Claude's answer is not a proposal the app can read ({error}). Nothing was changed.")


def _last_line(text: str, limit: int = 300) -> str:
    lines = [line.strip() for line in str(text or "").splitlines() if line.strip()]
    return (lines[-1] if lines else "no message")[:limit]


# -- the command line ----------------------------------------------------------------------------------------------------------------------------------------

class CliAdapter:
    """The `claude` command with a clean context and no tools. `command` is found on the PATH of `env` (default: this process's environment)."""

    def __init__(self, model: str, *, command: str = "claude", env: Optional[Mapping[str, str]] = None, timeout: float = 300.0,
                 run_folder: Optional[Path] = None, platform: Optional[str] = None) -> None:
        if not str(model or "").strip():
            raise ValueError("the command line needs the model to use (the deployment names it)")
        self.model = str(model)
        self.command = command
        self.env = dict(os.environ if env is None else env)
        self.timeout = timeout
        # For the canary probe only: run in this folder instead of a new empty one (the probe plants its canaries there).
        self.run_folder = run_folder
        self.platform = sys.platform if platform is None else platform

    def _executable(self) -> Optional[str]:
        return shutil.which(self.command, path=self.env.get("PATH"))

    def _shell_file_refusal(self, exe: str) -> str:
        """Why a Windows `.cmd` or `.bat` command is not used, or "" (also "" on every other system)."""
        ending = Path(exe).suffix.lower()
        if not (self.platform.startswith("win") and ending in _SHELL_FILES):
            return ""
        return (f"On Windows the {self.command} command found here is a {ending} file, which cuts a long text (limit 8,191 characters). "
                "Install the native claude program (claude.exe), or use the API; the Claude helper (command line) is off.")

    def _child_env(self) -> dict:
        return {k: v for k, v in self.env.items() if not _removed_from_the_command(k)}

    def available(self) -> Availability:
        exe = self._executable()
        if exe is None:
            return Availability(False, f"The {self.command} command is not installed on this computer; the Claude helper (command line) is off.")
        refusal = self._shell_file_refusal(exe)
        if refusal:
            return Availability(False, refusal)
        try:
            out = subprocess.run([exe, "--help"], capture_output=True, text=True, encoding="utf-8", timeout=60, env=self._child_env())
        except (OSError, subprocess.TimeoutExpired) as error:
            return Availability(False, f"The {self.command} command does not answer ({error.__class__.__name__}); the Claude helper (command line) is off.")
        helptext = out.stdout + out.stderr
        missing = [flag for flag in CLI_FLAGS if not re.search(rf"(?<![\w-]){re.escape(flag)}(?![\w-])", helptext)]
        if missing:
            return Availability(False, f"The installed {self.command} command does not support {', '.join(missing)}; the Claude helper (command line) is off.")
        if not _FILE_FLAG.search(helptext):
            return Availability(False, f"The installed {self.command} command is too old: it cannot read its instructions from a file "
                                       "(--system-prompt-file). Update it, or use the API; the Claude helper (command line) is off.")
        return Availability(True)

    def argv(self, exe: str, instructions: str) -> list:
        """The exact argument list of one call: `instructions` is the file with the instructions; the message goes on standard input."""
        return [exe, "--print", "--output-format", "json", "--json-schema", _SCHEMA_TEXT, "--system-prompt-file", instructions,
                "--tools", "", "--setting-sources", "", "--strict-mcp-config", "--disable-slash-commands", "--no-session-persistence",
                "--model", self.model]

    def ask(self, request: HelperRequest) -> Answer:
        exe = self._executable()
        if exe is None:
            return AskFailed(f"The {self.command} command is not installed on this computer. Nothing was sent.")
        refusal = self._shell_file_refusal(exe)
        if refusal:
            return AskFailed(f"{refusal} Nothing was sent.")
        try:
            if self.run_folder is not None:
                out = self._run(exe, request, Path(self.run_folder))
            else:
                with tempfile.TemporaryDirectory(prefix="sparmvet_helper_") as folder:
                    out = self._run(exe, request, Path(folder))
        except subprocess.TimeoutExpired:
            return AskFailed(f"The claude command gave no answer within {int(self.timeout)} seconds. Nothing was changed.")
        except OSError as error:
            return AskFailed(f"The claude command could not be started ({error.strerror or error}). Nothing was changed.")
        if out.returncode != 0:
            return AskFailed(f"The claude command stopped with an error: {_last_line(out.stderr or out.stdout)}. Nothing was changed.")
        try:
            result = json.loads(out.stdout)
        except ValueError:
            return AskFailed("The claude command did not answer in JSON. Nothing was changed.")
        if not isinstance(result, dict):
            return AskFailed("The claude command did not answer with a JSON object. Nothing was changed.")
        if result.get("is_error"):
            return AskFailed(f"The claude command reported an error: {_last_line(result.get('result'))}. Nothing was changed.")
        data = result.get("structured_output")
        if data is None:
            text = result.get("result")
            if not isinstance(text, str):
                return AskFailed("The claude command gave no proposal. Nothing was changed.")
            try:
                data = json.loads(text)
            except ValueError:
                return AskFailed("Claude answered in words, not with a proposal the app can read. Nothing was changed.")
        return read_answer(data)

    def _run(self, exe: str, request: HelperRequest, folder: Path) -> subprocess.CompletedProcess:
        instructions = folder / INSTRUCTIONS_FILE_NAME
        instructions.write_text(request.system, encoding="utf-8")
        try:
            return subprocess.run(self.argv(exe, INSTRUCTIONS_FILE_NAME), input=request.user_text, capture_output=True, text=True, encoding="utf-8",
                                  timeout=self.timeout, cwd=folder, env=self._child_env())
        finally:
            instructions.unlink(missing_ok=True)


# -- the API -------------------------------------------------------------------------------------------------------------------------------------------------

def _anthropic_client(key: str) -> Any:
    """The library's client with the person's key, no other sign-in and the fixed address. `key` must not be empty: with none the library reads one from the environment."""
    if not key:
        raise RuntimeError(_NO_KEY_TEXT)
    extra = [line.split(":", 1)[0].strip().lower() for line in os.environ.get("ANTHROPIC_CUSTOM_HEADERS", "").split("\n")]
    if "authorization" in extra or "x-api-key" in extra:
        raise RuntimeError("The variable ANTHROPIC_CUSTOM_HEADERS of this app holds a sign-in that would replace your own key; the person who sets up the "
                           "app must remove it.")
    import anthropic                                      # only when the API backend is used (ADR-071: off means never imported)
    return anthropic.Anthropic(api_key=key, base_url=API_ADDRESS)


_NO_KEY_TEXT = "No API key has been given."

_STATUS_WORDS = {400: "the request was refused by the API", 401: "the API key was refused", 403: "the API key may not use this model",
                 404: "the model or the address is not known to the API", 413: "the request is too large for the API",
                 429: "the API limits the number of requests now; try again later", 529: "the API is overloaded now; try again later"}


class ApiAdapter:
    """The API with the `anthropic` package. `key` gives the person's key at each call; `client_factory` makes the client from the key (default:
    `anthropic.Anthropic`, imported here only)."""

    def __init__(self, model: str, *, key: Callable[[], Optional[str]], client_factory: Optional[Callable[[str], Any]] = None,
                 max_tokens: int = 16000) -> None:
        if not str(model or "").strip():
            raise ValueError("the API needs the model to use (the deployment names it)")
        self.model = str(model)
        self._key = key
        self._client_factory = client_factory
        self.max_tokens = max_tokens

    def _factory(self) -> Callable[[str], Any]:
        if self._client_factory is not None:
            return self._client_factory
        try:
            import anthropic  # noqa: F401
        except ImportError:
            raise RuntimeError("The anthropic package is not installed in this app; the Claude helper (API) is off.")
        return _anthropic_client

    def available(self) -> Availability:
        if not self._key():
            return Availability(False, _NO_KEY_TEXT + " The Claude helper (API) is off.")
        try:
            self._factory()
        except RuntimeError as error:
            return Availability(False, str(error))
        return Availability(True)

    def body(self, request: HelperRequest) -> dict:
        """The exact body of one call."""
        return {
            "model": self.model,
            "max_tokens": self.max_tokens,
            "system": [{"type": "text", "text": request.system, "cache_control": {"type": "ephemeral"}}],
            "messages": [{"role": "user", "content": request.user_text}],
            "output_config": {"format": {"type": "json_schema", "schema": PROPOSAL_SCHEMA}},
        }

    def ask(self, request: HelperRequest) -> Answer:
        key = self._key()
        if not key:
            return AskFailed(_NO_KEY_TEXT + " Nothing was sent.")
        try:
            client = self._factory()(key)
        except RuntimeError as error:
            return AskFailed(f"{error} Nothing was sent.")
        try:
            response = client.messages.create(**self.body(request))
        except Exception as error:                        # the SDK's own error classes are not importable when the package is absent
            status = getattr(error, "status_code", None)
            words = _STATUS_WORDS.get(status) or (f"the API answered with status {status}" if status else
                                                  f"the API could not be reached ({error.__class__.__name__})")
            return AskFailed(f"The Claude helper (API) gave no answer: {words}. Nothing was changed.")
        stop = getattr(response, "stop_reason", None)
        if stop == "refusal":
            return AskFailed("Claude declined to answer this request. Nothing was changed.")
        if stop == "max_tokens":
            return AskFailed("Claude's answer was cut at its length limit. Nothing was changed.")
        text = next((getattr(b, "text", None) for b in getattr(response, "content", None) or [] if getattr(b, "type", None) == "text"), None)
        if not isinstance(text, str):
            return AskFailed("The API gave no proposal. Nothing was changed.")
        try:
            data = json.loads(text)
        except ValueError:
            return AskFailed("Claude answered in words, not with a proposal the app can read. Nothing was changed.")
        return read_answer(data)
