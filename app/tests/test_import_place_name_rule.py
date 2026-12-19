"""An import whose recipe breaks the rule of the names of places is refused, whole, with a plain line and nothing written (FROM-EXPORT-FIX point 8; codes F09 and N02).

Run for real: a session zip made by a real manager from a recipe that breaks the rule, imported by the real reader (`SessionManager.import_session_zip`, which is `session_import.import_zip`,
the one reader of a bundle and of a session zip). Two ways to break it: a place whose id ends with `_audited` (F09: the export would write one file for two places) and two ids that differ only by
capitals (N02: `from:` could not tell them apart).

Mutation index (each seen failing): MUTATION N1 `_gate_refusal` and the checker are skipped for the recipe copy (the zip is imported).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_import_place_name_rule.py -q
"""
import tempfile
from pathlib import Path

import pytest

from app.modules.recipe_copy import FlatCopy
from app.modules.session_manager import SessionImportRefused, SessionManager
from app.tests import register_seed
from app.tests.register_seed import data_files, tiny_recipe_text
from app.tests.test_session_import_safety import BIG, KEY, _tree

NAMED_PLACE = "    tier2:\n      {name}: {{ui_label: X, steps: []}}\n"
TWIN = "  t:\n    ui_label: twin\n    from: [T]\n    tier1: {steps: []}\n"

BAD = {
    "f09_place_ends_with_audited": ("C", "    from: [T]\n    tier1: {steps: []}\n", "    from: [T]\n    tier1: {steps: []}\n" + NAMED_PLACE.format(name="c_audited"), "F09"),
    "n02_ids_that_differ_by_capitals": ("joins", "joins:\n  C:", "joins:\n" + TWIN + "  C:", "N02"),
}


def bad_text(case):
    _, old, new, _ = BAD[case]
    text = tiny_recipe_text("tiny")
    assert old in text
    return text.replace(old, new, 1)


def session_zip_of(text):
    """A session zip made by a real manager whose kept copy of the template is `text`."""
    with tempfile.TemporaryDirectory() as td:
        manager = SessionManager(Path(td))
        original = register_seed.tiny_copy
        register_seed.tiny_copy = lambda recipe_id: FlatCopy(recipe_id=recipe_id, text=text)
        try:
            register_seed.write_register(manager, KEY, data_files(Path(manager.root.parent) / "data"), label="bad")
        finally:
            register_seed.tiny_copy = original
        manager.write_t3_ghost(KEY, [], {})
        return manager.export_session_zip(KEY)


def test_a_sound_recipe_is_imported_so_that_the_refusals_below_are_about_the_names(tmp_path):
    manager = SessionManager(tmp_path / "user")
    assert manager.import_session_zip(session_zip_of(tiny_recipe_text("tiny")), limits=BIG) == KEY


@pytest.mark.parametrize("case", sorted(BAD))
def test_a_zip_whose_recipe_breaks_the_rule_of_the_names_of_places_is_refused_and_nothing_is_written(tmp_path, case):
    zipped = session_zip_of(bad_text(case))
    manager = SessionManager(tmp_path / "user")
    with pytest.raises(SessionImportRefused) as err:
        manager.import_session_zip(zipped, limits=BIG)
    text = str(err.value)
    assert text.startswith("The zip was refused and nothing was written"), text
    assert f"[{BAD[case][3]}]" in text and "does not pass the recipe check" in text and "Suggestion:" in text, text
    assert not manager.root.exists() or _tree(manager.root) == [], "nothing was written"
    assert not manager.root.exists() or not [p for p in manager.root.iterdir() if p.name.startswith(".")], "no temporary folder left"


def test_a_bundle_whose_recipe_breaks_the_rule_is_refused_too_and_nothing_is_written(tmp_path, monkeypatch):
    """The same reader reads a bundle. A real bundle exported by the real download path from a world whose recipe has a place `c_audited` (the export itself does not stop it), imported with
    Import bundle: refused by the check of the recipe with the same plain line, nothing written."""
    from app.tests.test_export_unread_tables import Wide
    from app.tests.test_session_part_writer import export, make_session, step

    class Bad(Wide):
        def write_data_analysis_recipe(self, **kwargs):
            super().write_data_analysis_recipe(**kwargs)
            entry = self.data_analysis_recipes_dir / "tiny.yaml"
            text = entry.read_text()
            marker = "    from: [T]\n    tier1: {steps: []}\n"
            assert marker in text
            entry.write_text(text.replace(marker, marker + NAMED_PLACE.format(name="c_audited").replace("{ui_label: X,", "{ui_label: X, from: C,"), 1))

    world = Bad(tmp_path / "exporting")
    nodes = [step("T1:T")]
    manager, sid = make_session(world, nodes, saves=2)
    _members, yielded = export(world, monkeypatch, nodes, manager, sid)
    importing = SessionManager(tmp_path / "user")
    with pytest.raises(SessionImportRefused) as err:
        importing.import_session_zip(yielded[0], limits=BIG, expect="bundle")
    text = str(err.value)
    assert text.startswith("The zip was refused and nothing was written") and "[F09]" in text and "c_audited" in text and "Suggestion:" in text, text
    assert not importing.root.exists() or _tree(importing.root) == [], "nothing was written"
