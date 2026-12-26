"""The Claude helper as a tab of BLUEPRINT's centre panel (slice BP-S20; design BLUEPRINT.md sections 7.2, 7.3 and 8.1, 8.2; D-1143, D-1146, D-1150, D-1154, D-1157, D-1300, D-1364).

What the person sees: the tab "Claude", the last tab of the centre. In it: the two switches of section 7.3 (the deployment's, which is not the person's to change, and the
person's own), the choice of backend when the deployment allows both, the key field, a line that says what is sent, the message box, and the answer. A proposal is shown as
the DIFF of each file of the draft and the check before and after (section 7.2): "Claude proposes 2 changes (shown below). After them: 1 error, 3 warnings (now: 2 errors).
Nothing changes until you click Apply." Apply makes ONE change of the draft (origin `claude`); the screen's Undo takes it back. Discard changes nothing. Claude never writes.
The changes to the recipe are taken with one tick and every text with its own (D-1970, `helper_ticks.py`); only what is ticked is applied, after the same check.

What it does not do: it does not choose for the person (a backend is chosen by the person when both are allowed, rows of the files are sent only after a Yes, a proposal is applied only on
a click, an unusable proposal is shown as not applicable with its reason and nothing is changed). Building never depends on it: with the helper off at either level nothing here
is made (ADR-071): no adapter, no `anthropic`, no `claude` command.

HOW IT IS MOUNTED. The screen (`screen.py`) may not import a `helper_*` module (rule 6 of the import boundary: building works with the helper off). The composition root
(`ui.py`, `server.py`) makes a `HelperPanel` from the bootloader and gives it to the screen in `BlueprintSettings.helper`; the screen calls `tab_ui()` where the tab is
drawn and `mount(...)` once in its server. With the flag `blueprint_agent_enabled` off and no reason to say, `HelperPanel.from_bootloader` gives None: no tab at all. With the
flag on but the helper not usable (the command line on a deployment for several users, D-1300; no model named; the block of the deployment wrong) the tab exists and says why.

PROVISIONAL (the builder's; the owner has not seen them): every sentence that design 8.2 does not give; the file of the person's choices (`helper_preferences.json` in BLUEPRINT's
own folder: there is no per-user settings store in the app); the question goes to the helper in a background thread so that the server stays free; a proposal that would change a
fragment other places read goes into this recipe's own copy of the file, never into the shared file (D-1388); the place being edited is not sent as "This place" of the
instructions (part 6 of 7.1) - the draft's text is sent whole.

# @deps
# provides: constant:DATA_WARNING, class:HelperPanel, function:files_summary, function:before_sending_sentence, function:unread_sentence, function:diff_of, function:check_after, function:proposal_sentence, function:own_copy_sentence, function:path_warning, function:path_keys, function:file_paths, function:offer_box, function:refused_because, function:ticked_change
# consumes: app/blueprint/helper_access.py, helper_request.py, helper_proposal.py, helper_adapters.py (AskFailed), helper_ticks.py, app/blueprint/check_service.py (CheckService), app/blueprint/settings.py (ScreenHooks), libs/utils/src/utils/recipe_edit.py (Change, EditRefused)
# consumed_by: app/src/ui.py, app/src/server.py, app/tests/test_blueprint_helper_tab.py, app/tests/blueprint_helper_app.py, app/tests/test_blueprint_helper_browser.py, app/tests/test_blueprint_helper_paths.py, app/tests/test_blueprint_helper_ticks.py, app/tests/test_blueprint_helper_ticks_browser.py
# doc: .claude/design/spaces/BLUEPRINT.md (sections 7.2, 7.3, 8.1, 8.2), config/ui/theme.css (section 39)
# @end_deps
"""
from __future__ import annotations

import asyncio
import difflib
import hashlib
import json
import re
import shutil
import tempfile
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Callable, List, Optional, Sequence, Tuple

from shiny import reactive, render, ui
from shiny.types import SilentException

from app.blueprint.check_service import BuildReport, CheckService
from app.blueprint.helper_access import (BACKEND_API, BACKEND_CLI, ApiKeyHolder, DeploymentHelper, HelperOff, HelperPreferences, KeyStoreError, deployment_helper,
                                         key_holder, load_preferences, make_adapter, save_preferences, status)
from app.blueprint.helper_adapters import AskFailed
from app.blueprint.helper_contact import MAX_SEARCHED, redact
from app.blueprint.helper_proposal import NotApplicable, Proposal, Reviewed, apply_reviewed, review
from app.blueprint.helper_request import (DataConsent, DataNotSent, HelperUnavailable, Turn, build_request, offer_data,
                                          problem_paths, recipe_files_text,
                                          recipe_paths, row_paths, talk_paths)
from app.blueprint.helper_ticks import Parts, chosen, label, left_over, split
from app.blueprint.settings import ScreenHooks
from app.blueprint.typed_values import TextDrafts, resend_after_redraw
from utils.recipe_edit import Change, EditRefused

PREFERENCES_FILE = "helper_preferences.json"
_BACKEND_WORDS = {BACKEND_CLI: "your Claude login (the claude command)", BACKEND_API: "the API"}
# Said beside the helper in every state (items 503, 504, 505).
OWN_WAY_LINE = ("This app is a connector to Claude, not Claude Code, and it ships no claude program. Use the claude program that you installed yourself, "
                "or your own API key. Do not let others use your program, plan or key: this app cannot see who reaches it. "
                "A sign-in given by variables (gateway, cloud) is not passed on.")


# The warning under the question about rows, above its buttons (item 534; words PROVISIONAL).
DATA_WARNING = "Do not send confidential data. You decide, and you are responsible for what is sent."


# -- the words and the pure parts (tested without a browser) ---------------------------------------------------------------------------------------------------

def files_summary(session: Any) -> Tuple[int, int]:
    """The number of recipe files and of lines the request sends (the text it sends, counted from the same function)."""
    text = recipe_files_text(session)
    files = len(re.findall(r"^### .+\n```yaml\n", text, flags=re.M)) + len(re.findall(r"^### .+\n\(this file (?:cannot be read|is not sent)", text, flags=re.M))
    lines = sum(len(block.splitlines()) for block in re.findall(r"```yaml\n(.*?)\n```", text, flags=re.S))
    return files, lines


def before_sending_sentence(session: Any, backend: Optional[str], problems: int) -> str:
    """Design 8.2, "Claude, before sending": a word for every kind of part a request can hold (`app/tests/test_blueprint_helper_tab.py` fails when a part has
    none). No row of the data files goes without a Yes to the rows shown (D-1143, D-1391); names and values written in the recipe or repeated in the conversation
    go with that text, and the sentence says so. The contact is taken out (question 561)."""
    files, lines = files_summary(session)
    way = _BACKEND_WORDS.get(backend or "", "Claude")
    return (f"Claude (through {way}) will receive the app's instructions with its list of steps and plot parts, the descriptions of steps your message names, "
            f"the recipe text ({files} file{'' if files == 1 else 's'}, {lines} lines), the {problems} problem{'' if problems == 1 else 's'} of the check, "
            "this conversation and your message, with the folders the app knows replaced. "
            "No rows of your files are sent unless you say yes to the rows shown. "
            "The contact of your recipe is not sent; other text of the recipe, your message and this conversation are sent as written and may hold names.")


def unread_sentence(session: Any) -> str:
    """The words when a recipe file is not sent because it does not read as YAML and may hold the contact, and when the contact is too long to be searched;
    empty otherwise (PROVISIONAL words)."""
    folder = Path(session.recipe_folder)
    safe = redact(session.recipe_file)
    names = sorted(file.relative_to(folder).as_posix() if file.is_relative_to(folder) else file.name for file in safe.withheld)
    said = []
    if names:
        said.append(f"{', '.join(names)} cannot be read as YAML, so Claude does not get it: correct the line named in the problems of the check, "
                    "then ask again.")
    if safe.too_long:
        said.append(f"The contact of the recipe is longer than {MAX_SEARCHED} characters, so the app does not search it: it is not sent, and of each problem "
                    "of the check only its kind and line are sent. Shorten the contact under Info card.")
    return " ".join(said)


def file_paths(session: Any) -> List[Tuple[str, str]]:
    """The paths the parts of a request that are read from the draft hold: the recipe text and the problems of the check."""
    return recipe_paths(session) + problem_paths(session)


def offer_box(held: Any, ident: Callable[[str], str]) -> Any:
    """The question about rows: the rows that would be sent, the warnings and the two buttons."""
    return ui.div(ui.div(held.question, id=ident("helper_offer")), ui.tags.pre(held.text, class_="spv-bp-pre"),
                  ui.div(DATA_WARNING, class_="spv-bp-warn", id=ident("helper_warning")),
                  path_warning(row_paths(held.text), ident("helper_row_paths")),
                  ui.input_action_button("helper_data_yes", "Yes, send these rows", class_="spv-bp-btn spv-bp-primary"),
                  ui.input_action_button("helper_data_no", "No, send nothing", class_="spv-bp-btn"), class_="spv-bp-shared")


def path_keys(found: Sequence[Tuple[str, str]]) -> List[str]:
    """One key for each path named: what the page reports back once the warning stands on it (no text of the person goes into the script)."""
    return list(dict.fromkeys(hashlib.sha256(path.encode("utf-8", "replace")).hexdigest() for path, _ in found))


def path_warning(found: Sequence[Tuple[str, str]], tag: str) -> Any:
    """The warning that the text to be sent holds paths, each named with its place; None when there is none (item 598, words PROVISIONAL)."""
    if not found:
        return None
    return ui.div(ui.div("The text to be sent holds a path to a folder. It is sent as written, and a folder name can hold the name of a person. "
                         "Change the text first if it should not be sent. Each is shown from its start to the closing quote or the end of the line, "
                         "so more than the path may be shown."),
                  ui.tags.ul([ui.tags.li(ui.tags.code(path), f" ({where})") for path, where in found]), class_="spv-bp-warn", id=tag)


def own_copy_sentence(shared_file: str, new_file: str) -> str:
    """The words when a change falls in a file other places read (D-1388, PROVISIONAL words): the helper changes only this recipe, so the change goes into an own copy."""
    return (f"The file {shared_file} is read at other places too. Claude changes only the recipe you are working on, so this recipe gets its own copy ({new_file}) "
            f"and the change goes there. The other places keep reading {shared_file}, unchanged.")


def proposal_sentence(changes: int, after_line: str, before_line: str) -> str:
    """Design 8.2, "Claude, proposal"."""
    return (f"Claude proposes {changes} change{'' if changes == 1 else 's'} (shown below). After them: {after_line} (now: {before_line}). "
            "Nothing changes until you click Apply.")


def _text_of(data: Optional[bytes]) -> List[str]:
    return [] if data is None else data.decode("utf-8", errors="replace").splitlines()


def diff_of(change: Change, folder: Path) -> List[Tuple[str, List[str]]]:
    """The diff of each file the change writes: `(file name relative to the recipe folder, unified-diff lines)`. A new file is all additions, a removed file all removals."""
    out = []
    for item in change.files:
        try:
            name = Path(item.file).relative_to(folder).as_posix()
        except ValueError:
            name = Path(item.file).name
        lines = list(difflib.unified_diff(_text_of(item.before), _text_of(item.after), fromfile=f"{name} (now)", tofile=f"{name} (after Apply)", lineterm="", n=2))
        out.append((name, lines))
    return out


def check_after(session: Any, change: Change, name_check: Any) -> BuildReport:
    """The build check of the draft AS IF the change were written. The yaml files of the recipe's folder are copied to a throw-away folder, the change is written there, and the
    check reads that copy: the draft is not touched (design 7.2: the check before and after)."""
    source = Path(session.recipe_folder)
    with tempfile.TemporaryDirectory(prefix="bp_helper_check_") as tmp:
        copy = Path(tmp)
        for path in source.rglob("*"):
            if path.is_file() and path.suffix in (".yaml", ".yml") and "journal" not in path.relative_to(source).parts:
                target = copy / path.relative_to(source)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, target)
        for item in change.files:
            try:
                target = copy / Path(item.file).relative_to(source)
            except ValueError:
                continue                                       # a file outside the recipe's folder is not part of the check copy
            if item.after is None:
                target.unlink(missing_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(item.after)
        recipe = copy / Path(session.recipe_file).relative_to(source)
        return CheckService(name_check=name_check, data_folders=session.data_folders).build_check(recipe)


def refused_because(session: Any, proposal: Proposal, known: Sequence[BuildReport], name_check: Any) -> Tuple[Optional[Reviewed], str]:
    """The reviewed change of a ticked part of a proposal, or None and why it is not applied: it cannot be placed, or leaving items out causes an error of the check,
    one that no report of `known` has (the draft now, and the whole proposal, which is applied as it is when everything is ticked). Nothing is written. PROVISIONAL."""
    result = review(session, proposal)
    if isinstance(result, NotApplicable):
        return None, result.reason
    held = {(f.code, f.path, f.message) for report in known for f in report.errors}
    new = [f for f in check_after(session, result.change, name_check).errors if (f.code, f.path, f.message) not in held]
    if new:
        more = f" (and {len(new) - 1} more)" if len(new) > 1 else ""
        return None, f"with only what is ticked, the check of the recipe finds: [{new[0].code}] {new[0].path}: {new[0].message.rstrip('.')}{more}"
    return result, ""


def ticked_change(session: Any, parts: Parts, whole: Reviewed, after: BuildReport, take: bool, taken: set, report: BuildReport,
                  name_check: Any) -> Tuple[Optional[Reviewed], str, bool]:
    """What Apply writes for these ticks: (the change or None, why not, True when the proposal no longer holds). `whole` and `after` are the whole proposal and its
    check, `report` the check of the draft now. None with no reason: nothing is ticked. Nothing is written."""
    if take and len(taken) == len(parts.texts):
        return whole, "", False                                  # `apply_reviewed` refuses it when a file changed since
    session.reread()
    if session.recipe()[0] != parts.before:
        return None, "the draft changed since Claude's proposal. Nothing was changed. Ask again.", True
    part = chosen(parts, take, taken)
    if not part.edits:
        return None, "", False
    reviewed, why = refused_because(session, part, (report, after), name_check)
    return reviewed, "" if reviewed else f"{why}. Nothing was changed. Tick other items, or ask again.", False


# -- the panel -----------------------------------------------------------------------------------------------------------------------------------------------

AdapterFactory = Callable[..., Any]


class HelperPanel:
    """What the composition root makes from the deployment, once. `deployment`: level 1 (`DeploymentHelper`, enabled or off with its reason); `adapter_factory`: how an adapter is
    made (default `make_adapter`; the tests give a fake one, no real call is ever made by a test)."""

    def __init__(self, deployment: DeploymentHelper, *, adapter_factory: AdapterFactory = make_adapter) -> None:
        self.deployment = deployment
        self.adapter_factory = adapter_factory

    @classmethod
    def from_bootloader(cls, bootloader: Any, *, adapter_factory: AdapterFactory = make_adapter) -> Optional["HelperPanel"]:
        """None when the deployment does not offer the helper and has nothing to say (the flag is off: no tab, ADR-071). The helper switched off for the run (D-1300: the command
        line on a deployment that is not `users: one`) gives a panel that says why. Otherwise the deployment's side as `deployment_helper` reads it."""
        reason = getattr(bootloader, "helper_off_reason", "")
        if reason:
            return cls(DeploymentHelper(False, reason=reason), adapter_factory=adapter_factory)
        if not bootloader.is_enabled("blueprint_agent_enabled"):
            return None
        return cls(deployment_helper(True, (bootloader.config or {}).get("blueprint_agent"), blueprint_enabled=bootloader.is_enabled("blueprint_enabled"),
                                     users=(bootloader.deployment_config or {}).get("users")), adapter_factory=adapter_factory)

    # -- the tab ----------------------------------------------------------------------------------------------------------------------------------------------
    def tab_ui(self):
        """The tab, the last of the centre. Called inside the screen's module, so the ids belong to the screen's namespace."""
        return ui.nav_panel("Claude", ui.div(ui.div(OWN_WAY_LINE, class_="spv-bp-note"), ui.output_ui("helper_controls"), ui.output_ui("helper_ask_box"), ui.output_ui("helper_view"), class_="spv-bp-helper", id="helper_tab"), resend_after_redraw("spv-bp-askbox"),
                            value="Claude")

    # -- the server, mounted once by the screen ---------------------------------------------------------------------------------------------------------------
    def mount(self, input, output, session, hooks: ScreenHooks) -> None:
        deployment = self.deployment
        factory = self.adapter_factory
        file = Path(hooks.folder) / PREFERENCES_FILE
        loaded = load_preferences(file) if deployment.enabled else None
        prefs: reactive.Value[HelperPreferences] = reactive.Value(loaded.preferences if loaded else HelperPreferences())
        notice: reactive.Value[str] = reactive.Value(loaded.notice if loaded else "")          # the last plain line of the panel
        holder: Optional[ApiKeyHolder] = key_holder(deployment) if deployment.enabled else None
        key_rev = reactive.Value(0)
        convo: reactive.Value[Tuple[Turn, ...]] = reactive.Value(())
        consents: reactive.Value[Tuple[DataConsent, ...]] = reactive.Value(())     # the Yes of the question just answered: used by ONE request, then dropped (D-1391)
        sent_log: reactive.Value[Tuple[DataConsent, ...]] = reactive.Value(())     # what was sent earlier in this conversation: only for the wording of the next question
        offer: reactive.Value[Optional[Any]] = reactive.Value(None)           # a DataOffer waiting for the person's Yes or No
        pending: reactive.Value[Optional[dict]] = reactive.Value(None)        # the proposal shown, waiting for Apply or Discard
        last_sent: reactive.Value[str] = reactive.Value("")                   # exactly what the last question sent (design 7.3: "Show exactly what is sent")
        inflight: reactive.Value[Optional[dict]] = reactive.Value(None)
        owner: reactive.Value[Any] = reactive.Value(None)                     # the draft session the conversation and the proposal belong to

        if holder is not None:
            session.on_ended(holder.end)                                      # the typed key is forgotten when the session ends

        def state():
            return status(deployment, prefs.get())

        serial = {"n": 0}                           # numbers the proposals, so that the ticks of one are never read for another

        def tick_id(p: dict, part: Any) -> str:
            return f"helper_tick_{p['serial']}_{part}"

        def ticked(p: dict, part: Any) -> bool:
            """A tick the page has not reported yet is on, as it is drawn."""
            box = input[tick_id(p, part)]
            return bool(box()) if box.is_set() else True

        def ticks(p: dict) -> Tuple[bool, set]:
            parts: Parts = p["parts"]
            return (ticked(p, "changes") if parts.changes else True), {n for n in range(len(parts.texts)) if ticked(p, n)}

        def note(text: str) -> None:
            notice.set(text)

        questions = TextDrafts()                    # what is in the question box, per draft, kept while the box is drawn again (cleared by emptying it)
        asked: dict = {"key": None}                 # the draft the box on the page belongs to

        @reactive.effect
        def _keep_question():
            value = input.helper_message()
            if asked["key"] is not None:
                questions.typed(asked["key"], "", value)

        def own(m: Any) -> None:
            """A conversation belongs to one draft: another draft starts a new one (what was said about the first is not said about the second)."""
            if m is not None and owner.get() is not m.session:
                owner.set(m.session)
                convo.set(())
                consents.set(())
                sent_log.set(())
                offer.set(None)
                pending.set(None)
                last_sent.set("")

        # -- the two levels, the choice of backend, the key -------------------------------------------------------------------------------------------------------
        @render.ui
        def helper_controls():
            key_rev.get()
            if not deployment.enabled:
                return ui.div(ui.span("Claude helper: off. ", class_="spv-bp-h"), ui.span(deployment.reason), id=hooks_id("helper_off"), class_="spv-bp-note spv-bp-helper-off")
            p = prefs.get()
            s = state()
            parts = [ui.input_switch("helper_on", "Use the Claude helper", value=p.on)]
            if p.on and len(deployment.backends) > 1:
                # a first line that is no choice: a radio would show its first option as chosen and the app would choose for the person
                parts.append(ui.input_select("helper_backend", "How Claude is reached", {"": "Choose ...", **{b: _BACKEND_WORDS[b] for b in deployment.backends}}, selected=p.backend or ""))
            if not p.on:
                parts.append(ui.div(s.reason, class_="spv-bp-note", id=hooks_id("helper_user_off")))
            elif s.reason:
                parts.append(ui.div(s.reason, class_="spv-bp-note", id=hooks_id("helper_status")))
            if s.usable and s.backend == BACKEND_API and holder is not None:
                parts.append(ui.div(ui.div(holder.describe(), class_="spv-bp-note", id=hooks_id("helper_key_state")),
                                    ui.input_password("helper_key", "API key (kept in this session only)", width="320px"),
                                    ui.input_action_button("helper_key_use", "Use this key", class_="spv-bp-btn"),
                                    *([ui.input_action_button("helper_key_remember", "Remember on this computer", class_="spv-bp-btn"),
                                       ui.input_action_button("helper_key_forget", "Forget the remembered key", class_="spv-bp-btn")] if holder.keyring_offered else [])))
                if holder.problem:
                    parts.append(ui.div(holder.problem, class_="spv-bp-note spv-bp-bad"))
            return ui.div(*parts)

        def hooks_id(name: str) -> str:
            return session.ns(name)

        @reactive.effect
        @reactive.event(input.helper_on)
        def _switch():
            value = bool(input.helper_on())
            if not deployment.enabled or value == prefs.get().on:
                return
            new = replace(prefs.get(), on=value)
            prefs.set(new)
            _save(new)

        @reactive.effect
        @reactive.event(input.helper_backend)
        def _backend():
            choice = input.helper_backend()
            if not deployment.enabled or choice == prefs.get().backend or choice not in deployment.backends:
                return
            new = replace(prefs.get(), backend=choice)
            prefs.set(new)
            _save(new)

        def _save(new: HelperPreferences) -> None:
            try:
                save_preferences(file, new)
            except OSError as error:
                note(f"Your choice could not be kept for the next time ({error.strerror}). It holds for this session.")

        @reactive.effect
        @reactive.event(input.helper_key_use)
        def _key_use():
            if holder is None:
                return
            try:
                holder.type_key(input.helper_key() or "")
            except ValueError as error:
                note(str(error))
            else:
                note("")
            key_rev.set(key_rev.get() + 1)

        @reactive.effect
        @reactive.event(input.helper_key_remember)
        def _key_remember():
            if holder is None:
                return
            try:
                holder.remember()
                note("The key is remembered on this computer.")
            except KeyStoreError as error:
                note(str(error))
            key_rev.set(key_rev.get() + 1)

        @reactive.effect
        @reactive.event(input.helper_key_forget)
        def _key_forget():
            if holder is None:
                return
            try:
                holder.forget_remembered()
                holder.forget_typed()
                note("The remembered key is removed from this computer.")
            except KeyStoreError as error:
                note(str(error))
            key_rev.set(key_rev.get() + 1)

        # -- asking ----------------------------------------------------------------------------------------------------------------------------------------------
        @render.ui
        def helper_ask_box():
            hooks.rev.get()
            if not deployment.enabled or not state().usable:
                return ui.div()
            m = hooks.model()
            if m is None:
                return ui.div()
            sentence = before_sending_sentence(m.session, state().backend, len(m.report().findings))
            unread = unread_sentence(m.session)
            asked["key"] = str(m.session.folder)
            typed = questions.shown(asked["key"], "")[0]
            input["helper_message"].freeze()          # what the server holds is of the box before this one
            return ui.div(ui.div(sentence, class_="spv-bp-note", id=hooks_id("helper_before")),
                          ui.div(unread, class_="spv-bp-warn", id=hooks_id("helper_unread")) if unread else None,
                          ui.input_text_area("helper_message", "What do you want Claude to help with?", value=typed, rows=3, width="100%",
                                             placeholder="for example: keep only the rows with score at least 90"),
                          ui.output_ui("helper_paths"),
                          ui.input_action_button("helper_ask", "Ask Claude", class_="spv-bp-btn spv-bp-primary"), class_="spv-bp-askbox")

        # Paths are named above Ask (item 598), apart from the box, so that typing does not draw the box again.
        seen_paths: set = set()                      # the keys of the paths the page has reported as shown

        @reactive.effect
        def _paths_seen():
            seen_paths.update(input.helper_paths_seen() or ())

        @reactive.calc
        def _file_paths():
            hooks.rev.get()
            m = hooks.model()
            return [] if m is None else file_paths(m.session)

        def _sent_paths(m: Any, message: str) -> list:
            return _file_paths() + talk_paths(m.session, message, convo.get() if owner.get() is m.session else ())

        @render.ui
        def helper_paths():
            hooks.rev.get()
            m = hooks.model()
            if not deployment.enabled or not state().usable or m is None:
                return None
            try:
                message = input.helper_message()
            except SilentException:                  # the box has not reported yet
                message = ""
            found = _sent_paths(m, (message or "").strip())
            if not found:
                return None
            report = f"Shiny.setInputValue({json.dumps(hooks_id('helper_paths_seen'))}, {json.dumps(path_keys(found))});"
            return ui.div(path_warning(found, hooks_id("helper_path_warning")), ui.tags.script(ui.HTML(report)))

        @reactive.extended_task
        async def ask_task(adapter, request):
            return await asyncio.to_thread(adapter.ask, request)        # a call may take minutes: the server stays free for the other sessions

        def start(message: str) -> None:
            m = hooks.model()
            if m is None:
                return
            own(m)
            try:
                adapter = factory(deployment, prefs.get(), holder)
            except HelperOff as error:
                note(str(error))
                return
            granted = consents.get()
            consents.set(())                                  # a Yes is for this one request only; the next time rows would be sent the app asks again (D-1391)
            try:
                request = build_request(m.session, message, conversation=convo.get(), consents=granted)
            except HelperUnavailable as error:
                note(str(error))
                return
            sent_log.set(sent_log.get() + granted)
            note("")
            pending.set(None)
            inflight.set({"message": message, "request": request, "session": m.session})
            last_sent.set(request.shown())
            ask_task.invoke(adapter, request)

        @reactive.effect
        @reactive.event(input.helper_ask)
        def _ask():
            message = (input.helper_message() or "").strip()
            if not message:
                note("Write what you want help with first. Nothing was sent.")
                return
            m = hooks.model()
            if m is not None:                        # a path the page has not shown yet: show it first, the next press sends (item 598)
                if input.helper_paths_seen.is_set():
                    seen_paths.update(input.helper_paths_seen() or ())
                if any(key not in seen_paths for key in path_keys(_sent_paths(m, message))):
                    note("Nothing was sent yet: the text holds a path, named above Ask Claude. Press Ask Claude again to send it as written.")
                    return
            start(message)

        @reactive.effect
        def _received():
            outcome = ask_task.status()
            if outcome not in ("success", "error"):
                return
            with reactive.isolate():
                job = inflight.get()
                if job is None:
                    return
                inflight.set(None)
                try:
                    answer = ask_task.result()
                except Exception:       # noqa: BLE001 - whatever the adapter raised: the person gets one plain sentence, never a trace
                    note("The Claude helper stopped with an error that the app does not know. Nothing was changed.")
                    return
                m = hooks.model()
                if m is None or m.session is not job["session"]:
                    return                                   # the person went to another draft meanwhile: the answer is not about the draft in front of them
                _answer(m, job, answer)

        def _answer(m: Any, job: dict, answer: Any) -> None:
            if isinstance(answer, AskFailed):
                note(answer.message)
                return
            assert isinstance(answer, Proposal)
            words = answer.explanation.strip() + (("\n" + answer.question.strip()) if answer.question.strip() else "")
            convo.set(convo.get() + (Turn("person", job["message"]), Turn("helper", words.strip())))
            if answer.data_request is not None:
                try:
                    offer.set(offer_data(m.session, answer.data_request, sent=sent_log.get()))
                except DataNotSent as error:
                    note(str(error))
                return
            if not answer.edits:
                return                                       # words only: an explanation or a question; nothing to apply
            result = review(m.session, answer)
            if isinstance(result, NotApplicable):
                if result.contact_kept and not result.proposal.edits:
                    note(f"{result.contact_kept} The proposal held nothing else to apply, so nothing was changed. You can change the contact under Info card.")
                    return
                note(f"Claude's proposal cannot be applied: {result.reason}. Nothing was changed.")
                return
            before = m.report()
            try:
                after = check_after(m.session, result.change, m.settings.name_check)
            except OSError as error:
                note(f"The check of the proposal could not run ({error.strerror}). Nothing was changed.")
                return
            if result.contact_kept:
                note(result.contact_kept)
            serial["n"] += 1
            parts = split(m.session.recipe()[0], result.proposal)
            for n in range(len(parts.texts)):
                _line_output(serial["n"], n)
            pending.set({"serial": serial["n"], "parts": parts,
                         "proposal": result.proposal, "reviewed": result, "session": m.session, "before": before.line, "after": after.line, "report": after,
                         "diff": diff_of(result.change, Path(m.session.recipe_folder))})

        def _line_output(number: int, n: int) -> None:
            """The line under the box of text `n` of proposal `number`."""
            def body():
                p = pending.get()
                if p is None or p["serial"] != number:
                    return None
                line = left_over(p["parts"], *ticks(p)).get(n)
                return ui.div(line, class_="spv-bp-tickline") if line else None

            body.__name__ = f"helper_line_{number}_{n}"
            render.ui(body)

        # -- the person's Yes or No to a request for data --------------------------------------------------------------------------------------------------------
        @reactive.effect
        @reactive.event(input.helper_data_yes)
        def _data_yes():
            held = offer.get()
            if held is None:
                return
            consent = held.answer(True)
            offer.set(None)
            consents.set(consents.get() + (consent,))
            last = [t for t in convo.get() if t.role == "person"]
            start(last[-1].text if last else "Go on.")

        @reactive.effect
        @reactive.event(input.helper_data_no)
        def _data_no():
            if offer.get() is None:
                return
            offer.set(None)
            note("No rows of your files were sent. You can answer Claude in your own words or ask differently.")

        # -- Apply, Discard ---------------------------------------------------------------------------------------------------------------------------------------
        @reactive.effect
        @reactive.event(input.helper_apply)
        def _apply():
            held = pending.get()
            m = hooks.model()
            if held is None or m is None or held["session"] is not m.session:
                pending.set(None)
                return
            parts: Parts = held["parts"]
            take, taken = ticks(held)
            try:
                reviewed, why, gone = ticked_change(m.session, parts, held["reviewed"], held["report"], take, taken, m.report(), m.settings.name_check)
                if reviewed is None:
                    if gone:
                        pending.set(None)
                    if why:
                        note(f"Not applied: {why}")
                    return                                   # no reason: nothing ticked, the button is off
                line = apply_reviewed(m.session, reviewed)
            except EditRefused as error:
                pending.set(None)
                note(f"Not applied: {error.reason}. The draft changed since Claude's proposal, or the proposal no longer fits it. Nothing was changed. Ask again.")
                return
            except OSError as error:
                pending.set(None)
                note(f"The computer could not write the change ({error.strerror}). Nothing was changed.")
                return
            pending.set(None)
            note("")
            hooks.say(f"Applied: '{line.get('what', '')}'. Undo takes it back.")
            hooks.changed()

        @reactive.effect
        @reactive.event(input.helper_discard)
        def _discard():
            pending.set(None)
            note("Discarded. Nothing was changed.")

        # -- what is shown -----------------------------------------------------------------------------------------------------------------------------------------
        @render.ui
        def helper_view():
            hooks.rev.get()
            if not deployment.enabled:
                return ui.div()
            parts: List[Any] = []
            if notice.get():
                parts.append(ui.div(notice.get(), class_="spv-bp-note spv-bp-helper-note", id=hooks_id("helper_note")))
            if not state().usable:
                return ui.div(*parts)
            m = hooks.model()
            if ask_task.status() == "running":
                parts.append(ui.div("Claude is working on it ...", class_="spv-bp-note", id=hooks_id("helper_busy")))
            mine = m is not None and owner.get() is m.session
            if mine:
                for turn in convo.get():
                    parts.append(ui.div(ui.span("You: " if turn.role == "person" else "Claude: ", class_="spv-bp-h"), ui.span(turn.text), class_="spv-bp-helper-turn"))
                if offer.get() is not None:
                    parts.append(offer_box(offer.get(), hooks_id))
                p = pending.get()
                if p is not None and p["session"] is m.session:
                    parts.append(_proposal_box(p))
                if last_sent.get():
                    parts.append(ui.tags.details(ui.tags.summary("Show exactly what is sent"), ui.tags.pre(last_sent.get(), class_="spv-bp-pre"), id=hooks_id("helper_sent")))
            return ui.div(*parts)

        def _proposal_box(p: dict):
            proposal: Proposal = p["proposal"]
            files = []
            for name, lines in p["diff"]:
                rows = []
                for line in lines:
                    if line.startswith(("---", "+++")):
                        continue
                    kind = "add" if line.startswith("+") else "del" if line.startswith("-") else "ctx"
                    rows.append(ui.tags.span(line, class_=f"spv-bp-diff-{kind}"))
                    rows.append("\n")
                files.append(ui.div(ui.span(name, class_="spv-bp-h"), ui.tags.pre(*rows, class_="spv-bp-pre spv-bp-diff")))
            whys = ui.tags.ul(*[ui.tags.li(item.why) for item in proposal.edits])
            copies = [ui.div(own_copy_sentence(shared, new), class_="spv-bp-note", id=hooks_id("helper_own_copy")) for shared, new in p["reviewed"].own_copies]
            return ui.div(ui.div(proposal_sentence(len(proposal.edits), p["after"], p["before"]), class_="spv-bp-h", id=hooks_id("helper_proposal_text")),
                          *copies, *files, ui.div(*_tick_boxes(p, whys), id=hooks_id("helper_ticks")), ui.output_ui("helper_apply_box"),
                          class_="spv-bp-shared", id=hooks_id("helper_proposal"))

        def _tick_boxes(p: dict, whys: Any) -> list:
            parts: Parts = p["parts"]
            # Claude's line for each edit stands above the boxes: under one box it would read as belonging to that box alone.
            boxes: List[Any] = [whys, ui.div("Untick what you do not want. Only what is ticked is applied.", class_="spv-bp-note")]
            with reactive.isolate():                  # a redraw keeps the ticks; a tick must not draw its own box again (R4)
                if parts.changes:
                    boxes.append(ui.input_checkbox(tick_id(p, "changes"), "The changes to the recipe, all together", value=ticked(p, "changes")))
                if parts.texts:
                    boxes.append(ui.div("Texts, each with its own tick", class_="spv-bp-h"))
                for n, item in enumerate(parts.texts):
                    value = " / ".join(item.new) if isinstance(item.new, list) else item.new
                    words = label(parts, item) + (f": {value}" if value is not None else "")
                    boxes.append(ui.input_checkbox(tick_id(p, n), words, value=ticked(p, n), width="100%"))
                    boxes.append(ui.output_ui(f"helper_line_{p['serial']}_{n}"))
            return boxes

        @render.ui
        def helper_apply_box():
            p = pending.get()
            if p is None:
                return None
            take, taken = ticks(p)
            parts: Parts = p["parts"]
            nothing = not chosen(parts, take, taken).edits
            lines = []
            if nothing:
                on = bool(taken) or (parts.changes and take)
                lines.append(ui.div("Nothing that can be applied is ticked." if on else "Nothing is ticked, so there is nothing to apply.", class_="spv-bp-note"))
            return ui.div(ui.div(*lines, id=hooks_id("helper_left_over")),
                          ui.input_action_button("helper_apply", "Apply", class_="spv-bp-btn spv-bp-primary", disabled=nothing),
                          ui.input_action_button("helper_discard", "Discard", class_="spv-bp-btn"))
