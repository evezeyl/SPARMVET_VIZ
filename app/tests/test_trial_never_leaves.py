"""A tried audit step can never reach a saved session, an export, a session zip or the audit log (trial slice T0; ledger D-0327, D-0005, D-1581;
`.claude/design/studies/home_trial_exploration_2026-12/DESIGN.md` section 4.1). Nothing the user sees changes: these are guards and proofs.

What is proved:
- the guard (`app/modules/trial_guard.py`): the placeholder reason is refused at the writer of a save (`SessionManager.write_t3_ghost`, so also `save_audit_session`, the temporary session of an export
  and the session zip), at the export, and at the writer of a log record (`audit_log.step_added_record`); one function, the text read from one constant; edge cases: no step, an ordinary
  reason that contains the word "trial", spaces and letter case of the placeholder, a step removed from the list, an old save (no reason key);
- the import test: the export, session and log modules import neither `audit_trial` nor `audit_try` and take no parameter named after a trial;
- with a trial ON (made as today, in the trial's own folder) an export, a session save, a session zip and the audit log are equal to those made without it (times and the hash chain of times masked);
  the steps check C4 gives the same answer;
- the folders of the stored tables (`tables`, `audit_tables`, the anchors) and the sessions and logs are byte for byte the same before and after a Try.

Mutation index (each seen failing, see tmpAI/reports/trial_guards.md): MUTATION G1 `is_trial_reason` always False; MUTATION G2 the call in `write_t3_ghost` removed; MUTATION G3 the call in the export
removed; MUTATION G4 the call in `step_added_record` removed; MUTATION G5 `audit_session_save` imports `audit_trial`; MUTATION G7 a module imported by a writer imports `audit_trial`; MUTATION G8 the save handler loses its own `except TrialStepRefused`; MUTATION G9 the data file changes in one scene (the byte-equal test must fail).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_trial_never_leaves.py -q
"""
import ast
import hashlib
import io
import re
import shutil
import zipfile
from pathlib import Path

import pytest
from PIL import Image

from app.modules import audit_log
from app.modules.app_root import app_folder
from app.modules.audit_session_save import save_audit_session
from app.modules.audit_trial import PlaceTrial
from app.modules.steps_effect import TRIAL_FOLDER
from app.modules.audit_view import PlaceAudit
from app.modules.steps_effect import StepsEffect
from app.modules.session_manager import normalise_audit_steps
from app.modules.session_part import steps_check
from app.modules.trial_guard import COPY_REASON, TRIAL_REASON, TrialStepRefused, is_trial_reason, refuse_trial_steps, trial_steps_refusal
from app.tests import test_session_part_writer as spw
from app.tests.test_export_unread_tables import Wide
from utils.table_keys import clear_data_analysis_recipe_cache

REPO = Path(__file__).resolve().parents[2]


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def node(reason="keep group A", step_id="fixed1", value="A"):
    return {**spw.step("T1:T", reason=reason, value=value), "id": step_id, "created_at": "t"}


# ---------------------------------------------------------------------------------------------------------------------
# The guard itself
# ---------------------------------------------------------------------------------------------------------------------


PLACEHOLDERS = pytest.mark.parametrize("word", [TRIAL_REASON, COPY_REASON], ids=["tried", "counted"])


@PLACEHOLDERS
def test_the_placeholder_reason_is_refused_with_one_plain_line(word):
    text = trial_steps_refusal([node(reason=word, step_id="abc")])
    assert "abc" in text and "never saved, exported or logged" in text
    with pytest.raises(TrialStepRefused, match="words the app keeps"):
        refuse_trial_steps([node(), node(reason=word)])


@pytest.mark.parametrize("engine", [StepsEffect, PlaceTrial])
def test_the_word_each_engine_writes_into_its_copy_is_one_the_writers_refuse(engine):
    assert is_trial_reason(engine.COPY_REASON)


def test_an_ordinary_reason_that_holds_the_word_of_a_count_passes():
    for reason in (f"{COPY_REASON} in the old notebook", f"was {COPY_REASON}", "counted, never stored."):
        assert trial_steps_refusal([node(reason=reason)]) == "", reason


@pytest.mark.parametrize("steps", [None, [], [node()], [node(reason="a trial of the lab notebook"), node(reason="Trial run, sample failed QC")], [{"id": "old", "node_type": "filter_row"}]])
def test_no_step_an_ordinary_reason_with_the_word_trial_and_an_old_step_pass(steps):
    assert trial_steps_refusal(steps) == "" and refuse_trial_steps(steps) is None


@pytest.mark.parametrize("variant", [made for word in (TRIAL_REASON, COPY_REASON) for made in (word.upper(), "  " + word + "  ", word.replace(" ", "   "), word.lower())])
def test_spaces_and_letter_case_of_the_placeholder_do_not_hide_it(variant):
    assert is_trial_reason(variant) and trial_steps_refusal([node(reason=variant)])


def test_a_step_removed_from_the_list_is_not_refused():
    tried = node(reason=TRIAL_REASON, step_id="gone")
    assert trial_steps_refusal([tried])
    assert trial_steps_refusal([s for s in [tried, node()] if s["id"] != "gone"]) == ""


def test_the_text_is_read_from_one_constant():
    from app.modules import audit_trial
    assert audit_trial.TRIAL_REASON is TRIAL_REASON
    for path in ("app/modules/audit_trial.py",):
        assert 'TRIAL_REASON = "' not in (REPO / path).read_text(), "the text is defined once, in trial_guard.py"
    assert 'COPY_REASON = "' not in (REPO / "app/modules/steps_effect.py").read_text(), "the text is defined once, in trial_guard.py"
    assert "TRIAL_REASON" not in (REPO / "app/modules/steps_effect.py").read_text(), "the run of steps the export uses holds no placeholder of a trial"


# ---------------------------------------------------------------------------------------------------------------------
# The writers refuse it
# ---------------------------------------------------------------------------------------------------------------------


@PLACEHOLDERS
def test_a_save_of_the_session_refuses_a_tried_step_and_writes_nothing(tmp_path, word):
    world = Wide(tmp_path)
    manager, sid = spw.make_session(world, [node()])
    before = spw.session_files_on_disk(manager, sid)
    with pytest.raises(TrialStepRefused):
        manager.write_t3_ghost(sid, [node(), node(reason=word, step_id="t1")])
    assert spw.session_files_on_disk(manager, sid) == before, "a refused save leaves the session as it was"
    warning = save_audit_session({"session_id": sid, "audit_pipeline": [node(reason=word)], "t3_plot_overrides": {}}, manager)
    assert warning and "words the app keeps" in warning, "the one function that saves tells the user, it never raises"
    assert "writable" not in warning and "directory" not in warning, "a refused trial step is not a problem of the folder"
    assert spw.session_files_on_disk(manager, sid) == before


@PLACEHOLDERS
def test_the_export_refuses_a_tried_step_with_and_without_a_session(tmp_path, monkeypatch, word):
    world = Wide(tmp_path)
    manager, sid = spw.make_session(world, [node()])
    tried = [node(), node(reason=word, step_id="t1")]
    for kind, (mgr, session_id) in {"saved session": (manager, sid), "no session": (None, "")}.items():
        members, yielded = spw.export(world, monkeypatch, tried, mgr, session_id)
        assert list(members) == ["EXPORT_NOT_CREATED.txt"], kind
        assert "words the app keeps" in members["EXPORT_NOT_CREATED.txt"].decode(), kind
    members, _ = spw.export(world, monkeypatch, [node(reason="a trial of the lab notebook")], None, "")
    assert "EXPORT_NOT_CREATED.txt" not in members, "an ordinary reason with the word trial exports"


def test_after_a_refused_export_the_same_export_works_again(tmp_path, monkeypatch):
    """The refusal sets no state (it yields the blocked zip and returns, as the C4 refusal does): the same download function exports the next time."""
    from types import SimpleNamespace
    from app.tests.audit_export_harness import FLAGS, audit_kwargs
    from app.tests.test_export_download_path import _download_function, _run
    world = Wide(tmp_path)
    manager, sid = spw.make_session(world, [node()])
    state = {"audit_pipeline": [node(), node(reason=TRIAL_REASON, step_id="t1")], "session_id": sid, "t3_plot_overrides": {}}
    kwargs = audit_kwargs(world, [node()])
    kwargs["home_state"], kwargs["session_manager"] = SimpleNamespace(get=lambda: state), manager
    download = _download_function(world, world.orch.compute_data_analysis_recipe_keys("tiny"), [], monkeypatch, flags=FLAGS, **kwargs)
    refused = zipfile.ZipFile(io.BytesIO(_run(download)[0]))
    assert refused.namelist() == ["EXPORT_NOT_CREATED.txt"]
    state["audit_pipeline"] = [node()]                      # the user discards the trial
    again = zipfile.ZipFile(io.BytesIO(_run(download)[0]))
    assert "EXPORT_NOT_CREATED.txt" not in again.namelist() and any(n.endswith("audit_steps.yaml") for n in again.namelist())


@PLACEHOLDERS
def test_the_audit_log_refuses_a_record_of_a_tried_step(word):
    with pytest.raises(TrialStepRefused):
        audit_log.step_added_record(node(reason=word), what_words="w", place_words="p", initials="x")
    record = audit_log.step_added_record(node(), what_words="w", place_words="p", initials="x")
    assert record["reason"] == "keep group A"
    assert audit_log.step_removed_record(node(reason=TRIAL_REASON), place_words="p", initials="x")["step_id"] == "fixed1", "a removal record has no reason to guard"


# ---------------------------------------------------------------------------------------------------------------------
# The import test
# ---------------------------------------------------------------------------------------------------------------------

PATTERNS = ("app/modules/export_*.py", "app/modules/session_*.py", "app/modules/audit_log*.py", "app/modules/audit_steps_*.py", "app/modules/audit_places.py", "app/modules/audit_session_save.py",
            "app/modules/trial_guard.py", "app/handlers/export_*.py", "app/handlers/session_*.py")
WRITERS = tuple(sorted({p.relative_to(REPO).as_posix() for pattern in PATTERNS for p in REPO.glob(pattern)}))      # a new module that matches a pattern is covered by itself
FORBIDDEN = {"audit_trial", "audit_try"}
# The one existing import of this kind: `stage_sentence` is a pure function (the words of a condition), read by the export's step table. Nothing of a trial passes through it.
ALLOWED = {("app/modules/audit_steps_table.py", "audit_try", "stage_sentence")}


def _app_module_files(path: str):
    """The files of `app/modules` that `path` imports (`from app.modules.x import ...`, `from app.modules import x`)."""
    found = set()
    for n in ast.walk(ast.parse((REPO / path).read_text())):
        if isinstance(n, ast.ImportFrom) and (n.module or "").startswith("app.modules"):
            names = [n.module.split(".")[2]] if n.module.count(".") >= 2 else [a.name for a in n.names]
            found |= {f"app/modules/{x}.py" for x in names if (REPO / f"app/modules/{x}.py").is_file()}
    return found


def _imports(path: str):
    tree = ast.parse((REPO / path).read_text())
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                yield a.name.split(".")[-1], None
        elif isinstance(n, ast.ImportFrom):
            module = (n.module or "").split(".")[-1]
            if module:
                for a in n.names:
                    yield module, a.name
            for a in n.names:      # `from app.modules import audit_trial`
                yield a.name, None


def _parameters(path: str):
    tree = ast.parse((REPO / path).read_text())
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            a = n.args
            for arg in [*a.posonlyargs, *a.args, *a.kwonlyargs, a.vararg, a.kwarg]:
                if arg is not None:
                    yield n.name, arg.arg


@pytest.mark.parametrize("path", WRITERS)
def test_the_export_session_and_log_modules_import_no_trial_module(path):
    for module, name in _imports(path):
        if module in FORBIDDEN:
            assert (path, module, name) in ALLOWED, f"{path} imports {module}: a trial must not reach what is saved, exported or logged"


def test_the_patterns_find_the_modules():
    assert len(WRITERS) >= 15 and {"app/modules/session_manager.py", "app/handlers/export_handlers.py", "app/modules/audit_log.py", "app/modules/audit_steps_table.py"} <= set(WRITERS)


@pytest.mark.parametrize("path", WRITERS)
def test_what_those_modules_import_from_app_modules_imports_no_trial_module_either(path):
    """One level deeper (what `path` imports from `app/modules`). Not further: the whole chain reaches shared helpers that use a trial for HOME, and the question that
    matters is whether a TRIAL value is handed to a writer, which the parameter and reason tests above and the byte-equal test answer; a deeper walk would only list helpers."""
    for deeper in sorted(_app_module_files(path)):
        for module, name in _imports(deeper):
            if module in FORBIDDEN:
                assert (deeper, module, name) in ALLOWED, f"{path} imports {deeper}, which imports {module}"


@pytest.mark.parametrize("path", WRITERS)
def test_the_export_session_and_log_modules_take_no_parameter_named_after_a_trial(path):
    named = [(f, p) for f, p in _parameters(path) if re.search(r"trial|tried|tentative", p, re.I)]
    assert not named, f"{path}: a function takes a parameter named after a trial: {named}"


def test_the_import_test_can_fail(tmp_path):
    """The two scanners see an import and a parameter in a sample file."""
    sample = tmp_path / "sample.py"
    sample.write_text("from app.modules.audit_trial import PlaceTrial\nfrom app.modules import audit_try\ndef export(x, trial_reader=None):\n    pass\n")
    global REPO
    saved, REPO = REPO, tmp_path
    try:
        assert {m for m, _ in _imports("sample.py")} >= FORBIDDEN
        assert ("export", "trial_reader") in set(_parameters("sample.py"))
    finally:
        REPO = saved


# ---------------------------------------------------------------------------------------------------------------------
# With a trial on, what is saved and exported is the same
# ---------------------------------------------------------------------------------------------------------------------

TIME = re.compile(r"\d{4}-\d\d-\d\d[T _][\d:.]+(?:[+-]\d\d:?\d\d|Z)?|\d{8}[T_]\d{6}\d*|s_\d{8}T\d{6}_[0-9a-f]{6}")
# The hashes that change with a time, by name: the hash chain of the audit log (each record holds its time), the hash of `audit_steps.yaml` (it holds the time of the export) and the hashes
# of the session-part files that hold a time (the log, the register, a save), as `effective_run.yaml` lists them. Every other sha256 (data, recipe, steps, tables) is compared.
TIME_HASH_KEYS = r"hash|prev|bundle_log_last_hash|last_record_hash|audit_steps_yaml|Last record hash|last record hash"
TIME_HASH = re.compile(rf'("?(?:{TIME_HASH_KEYS})"?\s*[:=]?\s*"?)[0-9a-f]{{64}}')
# `effective_run.yaml` lists the sha256 of every file of the bundle: only the files that hold a time (a picture's metadata, the README, the logs, the lineage graph, the report, the id log, the session
# part) are masked, the tables and the other files are compared.
TIME_FILES = r"(?:[^\s:]*\.png|README\.txt|id_log\.yaml|lineage/lineage_graph\.json|report\.qmd|audit_log\.jsonl|audit_log\.md|audit_steps\.yaml|session/[^\s:]*)"
TIME_FILE_HASH = re.compile(rf'(\n\s+{TIME_FILES}: )[0-9a-f]{{64}}')
HEX = re.compile(r"\b[0-9a-f]{64}\b")


def normalised(name: str, data: bytes):
    """Pictures as pixels (their metadata holds a time); text with every time masked, and, where the hash of a time is kept, every sha256 masked too."""
    if name.endswith(".png"):
        return Image.open(io.BytesIO(data)).convert("RGB").tobytes()
    text = TIME.sub("<time>", data.decode("utf-8", "replace"))
    text = TIME_HASH.sub(r"\1<time hash>", text)
    return TIME_FILE_HASH.sub(r"\1<time hash>", text) if name.endswith("effective_run.yaml") else text


def scene(tmp_path, monkeypatch, with_trial):
    """The same session, the same export, the same save and the same session zip, with a trial open (made in the trial's own folder, as HOME does) or not."""
    clear_data_analysis_recipe_cache()
    for child in tmp_path.iterdir():
        shutil.rmtree(child) if child.is_dir() else child.unlink()
    world = Wide(tmp_path)
    nodes = [node()]
    manager, sid = spw.make_session(world, nodes)
    if with_trial:
        audit = PlaceAudit(world.orch, world.root / "user" / "anchors", world.root / "user" / "audit_anchors")
        trial = PlaceTrial(world.orch, audit, world.root / "user" / TRIAL_FOLDER)
        result = trial.try_step("tiny", nodes, [spw.step("T1:T", reason="", value="B")])
        assert result.error is None and any(trial.trial_dir.rglob("*.parquet")), "the trial is really on"
    state = {"session_id": sid, "audit_pipeline": nodes, "t3_plot_overrides": {}}
    assert save_audit_session(state, manager) is None
    members, _ = spw.export(world, monkeypatch, nodes, manager, sid)
    zipped = zipfile.ZipFile(io.BytesIO(manager.export_session_zip(sid)))
    log = next((world.root / "user").rglob("*.audit_log.jsonl"))
    check = steps_check(manager, sid, normalise_audit_steps(nodes), {})
    return {
        "export": {TIME.sub("<time>", k): normalised(k, v) for k, v in members.items()},
        "session zip": {TIME.sub("<time>", n): normalised(n, zipped.read(n)) for n in zipped.namelist()},
        "audit log": normalised(log.name, log.read_bytes()),
        "steps check C4": check,
    }


def test_with_a_trial_on_the_export_the_save_the_zip_the_log_and_the_check_are_the_same(tmp_path, monkeypatch):
    without = scene(tmp_path, monkeypatch, with_trial=False)
    with_trial = scene(tmp_path, monkeypatch, with_trial=True)
    assert without["steps check C4"] == ("real", "") == with_trial["steps check C4"]
    assert any(n.endswith("audit_steps.yaml") for n in without["export"]) and len(without["session zip"]) > 3 and "export_made" in without["audit log"]
    for what in without:
        a, b = without[what], with_trial[what]
        if isinstance(a, dict):
            assert set(a) == set(b), f"{what}: the files differ"
            assert {k for k in a if a[k] != b[k]} == set(), f"{what}: these files differ"
        else:
            assert a == b, what


# ---------------------------------------------------------------------------------------------------------------------
# The stored folders do not change at a Try
# ---------------------------------------------------------------------------------------------------------------------


def folders_hashed(world) -> dict:
    user = world.root / "user"
    app = user / "SPARMVET-VIZ_APP"
    out = {}
    for key in ("tables", "audit_tables", "sessions", "logs"):
        folder = app_folder(user, key)
        out[key] = {p.relative_to(folder).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(folder.rglob("*")) if p.is_file()} if folder.is_dir() else {}
    for name in ("anchors", "audit_anchors"):
        folder = user / name
        out[name] = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(folder.glob("*.parquet"))} if folder.is_dir() else {}
    return out


def test_the_stored_folders_are_unchanged_by_a_try_and_by_its_discard(tmp_path, monkeypatch):
    world = Wide(tmp_path)
    nodes = [node()]
    manager, sid = spw.make_session(world, nodes)
    spw.export(world, monkeypatch, nodes, manager, sid)           # everything the export needs is built and stored
    audit = PlaceAudit(world.orch, world.root / "user" / "anchors", world.root / "user" / "audit_anchors")
    trial = PlaceTrial(world.orch, audit, world.root / "user" / TRIAL_FOLDER)
    audit.run_of("tiny", nodes, None)      # HOME builds the audited tables of the applied steps into the audit folder; the export now builds its own in a scratch folder it removes
    before = folders_hashed(world)
    assert before["tables"] and before["audit_anchors"] and before["sessions"], "the folders hold something to compare"
    result = trial.try_step("tiny", nodes, [spw.step("T1:T", reason="", value="B")])
    assert result.error is None and any(trial.trial_dir.rglob("*.parquet"))
    assert folders_hashed(world) == before
    trial.discard()
    assert folders_hashed(world) == before
