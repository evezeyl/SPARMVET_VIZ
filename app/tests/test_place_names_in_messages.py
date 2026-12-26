"""Every message names a place as HOME does ("T2: <label>", D-1704, D-1766), one test for each kind of message, and one that walks the message texts for the old forms.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_place_names_in_messages.py -q
MUTATION M1: `place_names.place_name` returns the node id -> every message test fails. MUTATION M2: an f-string "The tier 2 '{x}'" written back into `app/shared/build.py` -> the walk fails.
"""
import ast
import re
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import pytest
from shiny import reactive

from app.handlers import audit_stack
from app.modules import audit_log, export_audit_check, template_notice
from app.shared import opening_build
from app.modules.audit_log_use import LogResult
from app.modules.audit_log import EVENT_ADDED, EVENT_REMOVED  # noqa: F401 - the two events the log view names places in
from app.modules.audit_run import RecipeFault
from app.modules.session_manager import key_drop_notice, split_key_drops
from app.shared import build
from app.tests.home_harness import Home, ViewWorld
from utils.key_drop import DropGate
from utils.place_names import place_namer
from utils.recipe_graph import build_graph
from utils.table_keys import clear_data_analysis_recipe_cache, load_data_analysis_recipe

ROOT = Path(__file__).resolve().parents[2]
AUDIT = ("interactivity_enabled", "t3_sandbox_enabled", "comparison_mode_enabled", "session_management_enabled", "export_enabled")

RAW = {
    "id": "r",
    "data_schemas": {
        "Prøver": {"ui_label": "Prøver fra Ås", "input_fields": {"id": {"type": "String", "is_entity_id": True}, "g": {"type": "String"}}, "tier1": {"steps": []},
                   "tier2": {"one": {"ui_label": "Per prøve", "from": "Prøver", "steps": [{"action": "polars_head", "n": 5}]}}},
        "other": {"input_fields": {"id": {"type": "String", "is_entity_id": True}}, "tier1": {"steps": []}},
    },
    "joins": {"J": {"ui_label": "Joined", "from": ["Prøver", "other"], "tier1": {"steps": [{"action": "polars_join", "right_ingredient": "other", "on": ["id"], "how": "left", "maintain_order": "left_right"}]}}},
    "analysis_groups": {"g": {"ui_label": "G", "plots": {"p": {"ui_label": "P", "from": "J"}}}},
}
NAME = "T1: Prøver fra Ås"


def test_a_column_drop_refused_names_the_place_as_home_does():
    said = DropGate(RAW).problem("T1:Prøver", ["id"])
    assert NAME in said and "T1: Joined" in said and "T1:Prøver" not in said and "(Table, T1)" not in said
    plain = DropGate(RAW).plain_refusal("T1:Prøver", ["id"])
    assert NAME in plain and "(Table, T1)" not in plain


def test_the_restore_notice_names_the_place_as_home_does_and_the_stored_step_keeps_its_id():
    step = {"id": "a1", "node_type": "drop_column", "place": "T1:Prøver", "params": {"column": "id"}, "reason": "r"}
    kept, refused = split_key_drops([step], RAW)
    assert not kept and refused[0]["place"] == "T1:Prøver", "the machine value stays the node id"
    assert f"written at {NAME}" in key_drop_notice(refused, 0)


def test_the_blocked_export_notice_names_the_place_as_home_does():
    failure = export_audit_check.StepFailure("a1", "T2:one", "no such column", "words", "r", [])
    said = export_audit_check.blocked_audit_notice([failure], place_namer(RAW, build_graph(RAW)))
    assert "The place: T2: Per prøve (of Prøver)" in said and "T2:one" not in said


def test_a_fault_of_the_recipe_names_the_place_as_home_does_and_keeps_the_id():
    fault = RecipeFault("T2:one", ["a1"], "boom", "T2: Per prøve")
    assert "the place T2: Per prøve cannot be built" in str(fault) and fault.fault_place == "T2:one"


def test_the_opening_problems_name_the_place_as_home_does():
    label = opening_build._place_label
    assert label(RAW, opening_build.BuildItem(opening_build.TIER1, "Prøver", "k", "Prøver")) == NAME
    assert label(RAW, opening_build.BuildItem(opening_build.TIER2, "one", "k", "Prøver")) == "T2: Per prøve (of Prøver)"


def test_a_build_error_and_its_tip_name_the_place_as_home_does():
    assert build._place_shown(RAW, "one", 2) == "T2: Per prøve (of Prøver)"
    assert build._in_recipe(RAW, "one", 2) == "T2: Per prøve (of Prøver) (its id there is 'one')"
    assert build._in_recipe(RAW, "other") == "T1: other"


OLD_FORMS = re.compile(r"\(tier [123]\)|\btier [23] '\{\}'|\btier 1 of the (?:table|join) '\{\}'|named T[23] '\{\}'|\(Table, T[123]\)|\b(?:Table|Place) \{\} \(tier")
# Texts for the terminal and for the check of a recipe FILE, which name ids and YAML paths on purpose.
ALLOWED_FILES = {"libs/utils/src/utils/recipe_branch.py", "libs/utils/src/utils/recipe_check.py"}


def _message_texts(path: Path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    docstrings = {id(n.body[0].value) for n in ast.walk(tree) if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef))
                  and n.body and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant)}
    parts = {id(v) for n in ast.walk(tree) if isinstance(n, ast.JoinedStr) for v in n.values}
    printed = {id(a) for n in ast.walk(tree) if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "print" for a in n.args}
    for node in ast.walk(tree):
        if id(node) in docstrings or id(node) in parts or id(node) in printed:
            continue
        if isinstance(node, ast.JoinedStr):
            yield node.lineno, "".join(v.value if isinstance(v, ast.Constant) else "{}" for v in node.values)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            yield node.lineno, node.value


@pytest.mark.parametrize("folder", ["app", "libs"])
def test_no_message_text_names_a_place_the_old_way(folder):
    files = [p for p in (ROOT / folder).rglob("*.py") if "tests" not in p.parts and (folder == "app" or "src" in p.parts)]
    assert len(files) > 50, "the walk found the sources"
    found = [f"{p.relative_to(ROOT)}:{line}: {text[:100]}" for p in files if str(p.relative_to(ROOT)) not in ALLOWED_FILES
             for line, text in _message_texts(p) if OLD_FORMS.search(text)]
    assert not found, "\n".join(found)


def test_the_walk_can_fail():
    for text in ("Table {} (tier 1)", "The tier 2 '{}' cannot be applied", "the place x (Table, T1)", "named T3 '{}'"):
        assert OLD_FORMS.search(text), text


# --- a place the audit made for one plot (`T2:audit_for_p_table` in the world of `home_harness`): every message names it, none shows its id. MUTATION: `with_places_for_plots` returns the recipe as is ---

MADE = "T2:audit_for_p_table"
MADE_NAME = "T2: steps for this plot (of T)"
MAKER = {"id": "d0", "node_type": "drop_column", "params": {"column": "score"}, "reason": "no score", "place": "T1:T", "for_plot": "p_table", "created_at": "2026-11-24T10:00:00"}
AT_MADE = {"id": "f9", "node_type": "filter_row", "params": {"column": "group", "op": "ne", "value": "zzz", "dtype": "String", "na": "remove"}, "reason": "later", "place": MADE,
           "created_at": "2026-11-24T10:00:01"}


@pytest.fixture
def world(tmp_path):
    clear_data_analysis_recipe_cache()
    yield ViewWorld(tmp_path)
    clear_data_analysis_recipe_cache()


def test_the_removal_notice_and_the_stored_log_record_name_a_made_place(world, monkeypatch):
    home = Home(world, monkeypatch, view="T3", mode="audit", flags=AUDIT, subtab="subtab_p_table", home_state={"audit_pipeline": [MAKER, AT_MADE], "audit_saves_count": 0})
    with reactive.isolate():
        home.effects["_sync_shape_key"]()
    recorded, clicks = [], {}
    monkeypatch.setattr(audit_stack, "save_audit_session", lambda state, manager, notif_log=None: None)
    monkeypatch.setattr(audit_stack, "record_removed", lambda user_data, state, recipe_id, nodes, **k: recorded.extend(k["place_words"](n) for n in nodes) or LogResult(True, None))
    button = f"t3_delete_{audit_stack._delete_suffix(AT_MADE)}"

    class Input:
        def __getattr__(self, name):
            return lambda: clicks.get(name, 0)

    audit_stack.define_server(Input(), home._output, mock.MagicMock(), active_cfg=lambda: home.cfg, active_collection_id=lambda: "T", home_mode=home.mode, home_state=home.home_state,
                              session_manager=mock.MagicMock(), notification_log=reactive.Value([]), bootloader=mock.MagicMock(), open_recipe=home.open_recipe)
    clicks[button] = 1
    with reactive.isolate():
        home.effects["_handle_delete"]()
    said = [text for _kind, text in home.notes if "removed" in text]
    assert said and MADE_NAME in said[-1] and MADE not in said[-1], home.notes
    assert recorded == [MADE_NAME], "the record of the audit log is kept for good"


def test_the_restore_notice_names_a_made_place(world, monkeypatch):
    monkeypatch.setattr(DropGate, "problem", lambda self, place, columns: "it is needed later" if place == MADE else None)      # the rule itself judges nothing at a made place; the naming is tested
    drop = {"id": "d9", "node_type": "drop_column", "params": {"column": "sample_id"}, "reason": "r", "place": MADE, "created_at": "2026-11-24T10:00:02"}
    raw = load_data_analysis_recipe(world.orch.recipe_file("tiny")).raw
    _kept, refused = split_key_drops([MAKER, drop], raw)
    assert [r["place_words"] for r in refused if r["place"] == MADE] == [MADE_NAME] and MADE_NAME in key_drop_notice(refused, 1)


def test_the_new_session_question_names_a_made_place(world, monkeypatch):
    raw = load_data_analysis_recipe(world.orch.recipe_file("tiny")).raw
    monkeypatch.setattr(template_notice.rc, "read_kept", lambda folder, record: SimpleNamespace(raw=raw))
    manager = mock.MagicMock()
    manager.scan_t3_ghosts.return_value = ([{"audit_pipeline": [MAKER, AT_MADE]}], [])
    manager.read_register.return_value = {}
    manager.get_session_label.return_value = "s"
    question = template_notice.new_session_question(manager, "s_1")
    assert dict(question.where) == {"T1: T": 1, MADE_NAME: 1}


def test_the_human_view_of_the_log_says_the_names_not_the_ids():
    common = {"time": "t", "who": "u", "step_id": "a1", "hash": "h"}
    records = [{**common, "seq": 1, "event": EVENT_ADDED, "place": "T1:T", "place_words": "T1: Table of samples", "what": "x", "reason": "r"},
               {**common, "seq": 2, "event": EVENT_REMOVED, "place": "T2:one", "place_words": "T2: One (of T)", "still_written_at": ["T1:T"]}]
    text = audit_log.render_view(records)
    assert "Still written at: T1: Table of samples" in text and "Still written at: T1:T" not in text


def test_a_table_notice_is_not_satisfied_by_a_longer_table_name():
    raw = {"data_schemas": {"a": {"ui_label": "Data", "tier1": {"steps": []}}, "b": {"ui_label": "Data extra", "tier1": {"steps": []}}}}
    item = opening_build.BuildItem(opening_build.TIER1, "a", "k", "a")
    assert opening_build._table_problem(raw, item, ValueError("join with T1: Data extra failed")).startswith("T1: Data cannot be built: ")
    assert opening_build._table_problem(raw, item, ValueError("T1: Data has no column x")) == "T1: Data has no column x"
