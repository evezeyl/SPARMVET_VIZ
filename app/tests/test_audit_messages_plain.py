"""No message about an audit step shows a name of the app's files or code (AUDIT-MESSAGES-PLAIN-1), and the way out it gives fits where the file is.

# @deps
# consumes: app/modules/renamed_keys.py, app/modules/audit_places.py, app/modules/session_import.py, libs/utils/src/utils/t3_translator.py, libs/utils/src/utils/audit_copy.py, app/modules/export_audit_check.py
# @end_deps
"""
import re

import pytest

from app.modules.audit_places import audit_copy_for, node_facts
from app.modules.export_audit_check import StepFailure, blocked_audit_notice, failure_of
from app.modules.renamed_keys import audit_step_defect, refused_audit_step_problem
from app.modules.session_manager import LegacySessionError, SessionManager
from app.tests.from_s5_recipes import raw as small
from app.tests.register_seed import write_raw_save
from utils.audit_copy import AuditCopyError, parse_place
from utils.recipe_graph import build_graph
from utils.t3_translator import UntranslatableNode, translate_t3_node

REMOVED = "developer_" + "raw_yaml"
INTERNAL = ("filter_row", "exclusion_row", "drop_column", REMOVED, "aesthetic_override", "mystery_step", "audit_pipeline", "t3_", "node_type", "modif_", "polars_", "PS:")
AS_WRITTEN_PLACE = re.compile(r"T[123]:\S")      # "T1:table" as a file writes it; "T1: the name" with a space is the app's own name of a place
KINDS = ("filter_row", "exclusion_row", "drop_column", REMOVED, "aesthetic_override", "mystery_step", None)
PARAMS = ({}, {"column": "x"}, {"column": "x", "op": "ge"}, {"column": "x", "value": 2}, {"column": "x", "op": "ge", "value": 2}, {"column": "x", "op": "zz", "value": 2},
          {"column": "x", "op": "between", "value": 2}, {"column": "x", "op": "ge", "value": "two", "dtype": "Int64"}, {"column": "x", "op": "has_value"})


def nodes():
    for kind in KINDS:
        for params in PARAMS:
            node = {"id": "n1", "params": params, "reason": "keep these", "place": "T3:t3a"}
            if kind is not None:
                node["node_type"] = kind
            yield node


def assert_plain(text: str) -> None:
    for name in INTERNAL:
        assert name not in text, f"{name!r} in: {text}"
    assert not AS_WRITTEN_PLACE.search(text), text


def test_no_refusal_of_a_step_shows_an_internal_name():
    seen = 0
    for node in nodes():
        for place_required, step in ((False, node), (True, {k: v for k, v in node.items() if k != "place"})):
            for origin in ("stored", "zip", "bundle"):
                text = refused_audit_step_problem([step], "The file", place_required=place_required, origin=origin)
                if text:
                    seen += 1
                    assert_plain(text)
        assert_plain(node_facts(node)["step_words"])
        try:
            translate_t3_node(node)
        except UntranslatableNode as refused:
            seen += 1
            assert_plain(str(refused))
    assert seen > 50


def test_no_failure_of_the_audit_copy_shows_an_internal_name():
    seen = 0
    for node in nodes():
        try:
            audit_copy_for(small(), [node])
        except (AuditCopyError, UntranslatableNode) as refused:
            seen += 1
            assert_plain(str(refused))
    assert seen > 30
    with pytest.raises(AuditCopyError) as caught:
        parse_place("nowhere")
    assert_plain(str(caught.value))


def test_the_export_notice_words_the_step_without_a_name_of_the_code():
    recipe = small()
    graph = build_graph(recipe)
    good = {"id": "f1", "node_type": "filter_row", "params": {"column": "id", "op": "ge", "value": 2}, "reason": "keep high", "place": "T3:t3a"}
    audit = audit_copy_for(recipe, [good])
    from utils.audit_copy import all_audit_steps
    (written,) = all_audit_steps(audit.recipe)
    error = ValueError("a fault")
    error.step_id = written.step_id
    failure = failure_of(error, audit.recipe, graph, [])
    assert "id" in failure.step_words and "2" in failure.step_words
    assert_plain(failure.step_words)
    notice = blocked_audit_notice([failure])
    assert_plain(notice if isinstance(notice, str) else str(notice))


def test_the_row_step_that_needs_something_says_which_kind_in_words():
    assert audit_step_defect({"node_type": "exclusion_row", "params": {"column": "x", "op": "eq"}}).startswith("a row exclusion needs the value")
    assert audit_step_defect({"node_type": "drop_column"}).startswith("a column removal needs the column")


def test_the_way_out_fits_where_the_file_is():
    step = {"node_type": "mystery_step"}
    stored = refused_audit_step_problem([step], "w", origin="stored")
    zipped = refused_audit_step_problem([step], "w", origin="zip")
    bundle = refused_audit_step_problem([step], "w", origin="bundle")
    assert "Delete Session" in stored and "Nothing was imported" not in stored
    assert "Nothing was imported" in zipped and "Delete" not in zipped and "audit_steps.yaml" not in zipped
    assert "Nothing was imported" in bundle and "audit_steps.yaml" in bundle and "Delete" not in bundle
    for text in (stored, zipped, bundle):
        assert "new session from the template" in text and "For a maintainer" not in text
    with pytest.raises(ValueError):
        refused_audit_step_problem([step], "w", origin="else")


def test_an_imported_session_zip_gets_the_way_out_of_a_zip(tmp_path):
    source = SessionManager(tmp_path / "from")
    key = "s_20261115T100000_abc123"
    from app.modules.session_manager import SESSION_FORMAT_VERSION
    write_raw_save(source, key, {"session_id": key, "saved_at": "2026-11-15T10:00:00", "schema_version": SESSION_FORMAT_VERSION,
                                 "audit_pipeline": [{"id": "u", "node_type": "mystery_step", "place": "T3:t3a"}]})
    with pytest.raises(LegacySessionError, match="Nothing was imported") as caught:
        SessionManager(tmp_path / "to").import_session_zip(source.export_session_zip(key))
    assert "Delete Session" not in str(caught.value)
