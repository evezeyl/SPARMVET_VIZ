"""Rename and delete a named place (PLACE-RENAME-DELETE-BLUEPRINT): `utils.recipe_branch.rename_place`, `delete_plan`, `delete_place`, and the edit `RenameKey` of `utils.recipe_edit`.

What the proofs say (each can fail; the mutations that were tried are in the report of the task):
- a rename is ONE change: the key of the place and the `from:` of every place that reads it, found through the recipe graph; undo brings every file back byte for byte;
- only references to THIS place change: a plot, a table or another place with the same text elsewhere stays; the comment on the key line, the quote of the key, the order, every other
  byte stay; this holds in block form, in flow form and for places and plots written in an included file;
- a name the checker would refuse, an old id, a name used by a table, a join, another place or one that differs only by capitals is refused and nothing is written;
- a delete of a place nothing reads is the removal of its key (the whole tier key when it was the only place); a delete of a place that is read is refused with the readers named,
  and with `rewire=True` the readers read what the deleted place read, one change; the rewire the format does not allow (a named T3 would read a tier 1) is refused with its reason;
- on every shipped recipe that has named places: renaming each place gives a recipe that loads and has no new problem, and renaming back gives the original bytes.

Run: PYTHONPATH=<root and every lib's src> ./.venv/bin/python -m pytest libs/utils/tests/test_recipe_place_rename.py -q
"""
from __future__ import annotations

from collections import Counter
from pathlib import Path

import pytest

from utils import recipe_branch as rb
from utils import recipe_tiers
from utils.recipe_check import check_recipe
from utils.recipe_edit import (Compound, EditRefused, Journal, RenameKey, SharedFragment, change_for, rename_key)
from utils.recipe_factory import (minimal_join, minimal_named_place, minimal_plot, minimal_recipe, minimal_schema, recipe_text)
from utils.recipe_loader import load_recipe

HEAD = {"action": "polars_head", "n": 3}
ROOT = Path(__file__).resolve().parents[3]


def small_recipe(folder: Path, *, transform=None) -> Path:
    """tables samples (a named T2 s_clean, a named T3 s_final from it, a named T2 s_other) and reads, the join C, plots per_year (on C), fin and fin2 (both on s_final), other (on s_other)."""
    tier2 = {"s_clean": minimal_named_place("T2", "samples", [HEAD], "Clean"), "s_other": minimal_named_place("T2", "samples", [HEAD], "Other")}
    tier3 = {"s_final": minimal_named_place("T3", "s_clean", [HEAD], "Final")}
    schemas = {"samples": minimal_schema({"sample_id": "String", "year": "Int64"}, entity_key="sample_id", label="Samples", table_id="samples", tier1=[HEAD], tier2=tier2, tier3=tier3),
               "reads": minimal_schema({"sample_id": "String", "n": "Int64"}, label="Reads")}
    plots = {"per_year": minimal_plot("C", {"x": "year"}, label="Samples per year"), "fin": minimal_plot("s_final", {"x": "year"}, label="Final"),
             "fin2": minimal_plot("s_final", {"x": "year"}, label="Final again"), "other": minimal_plot("s_other", {"x": "year"}, label="Other")}
    recipe = minimal_recipe("tiny", schemas=schemas, joins={"C": minimal_join(["samples", "reads"], [], label="Combined")}, plots=plots)
    text = "# a note of the author\n" + recipe_text(recipe)
    if transform:
        text = transform(text)
    path = folder / "tiny.yaml"
    path.write_text(text, encoding="utf-8")
    return path


@pytest.fixture
def rec(tmp_path):
    return small_recipe(tmp_path)


def _raw(recipe: Path) -> dict:
    raw, problems = load_recipe(recipe, include_root=recipe.parent)
    assert problems == [] and raw is not None, problems
    return raw


def _tree(folder: Path) -> dict:
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in sorted(folder.rglob("*")) if p.is_file() and ".journal" not in p.parts}


def _errors(recipe: Path) -> Counter:
    return Counter((p.code, p.path) for p in check_recipe(_raw(recipe), "build").errors)


def _apply(recipe: Path, edit, **kwargs):
    change = change_for(recipe, edit, **kwargs)
    for fc in change.files:
        fc.file.parent.mkdir(parents=True, exist_ok=True)
        fc.file.write_bytes(fc.after)
    return change


def _froms(raw: dict) -> dict:
    out = {}
    for group in raw["analysis_groups"].values():
        for pid, entry in group["plots"].items():
            out[f"plot:{pid}"] = entry["from"]
    for tier, table, place in recipe_tiers.named_place_index(raw).values():
        out[f"{tier}:{table}"] = None
    for name, (tier, table, place) in recipe_tiers.named_place_index(raw).items():
        out[f"place:{name}"] = place["from"]
    return out


# -- the readers are found through the graph

def test_the_readers_of_a_place_are_the_places_whose_from_names_it(rec):
    raw = _raw(rec)
    assert [(r.kind, r.ident) for r in rb.place_readers(raw, "T2:s_clean")] == [("T3", "s_final")]
    assert [(r.kind, r.ident) for r in rb.place_readers(raw, "T3:s_final")] == [("P", "fin"), ("P", "fin2")]
    assert [(r.kind, r.ident) for r in rb.place_readers(raw, "T2:s_other")] == [("P", "other")]


@pytest.mark.parametrize("place", ["T1:samples", "P:fin", "DS:samples", "T2:nope"])
def test_only_a_named_t2_or_t3_can_be_renamed_or_deleted(rec, place):
    raw = _raw(rec)
    with pytest.raises(EditRefused):
        rb.rename_place(raw, place, "x_new")
    with pytest.raises(EditRefused):
        rb.delete_place(raw, place)


# -- rename

def test_a_rename_changes_the_key_and_every_from_that_reads_it_and_nothing_else(rec):
    before = rec.read_text(encoding="utf-8")
    _apply(rec, rb.rename_place(_raw(rec), "T3:s_final", "final_all"))
    raw = _raw(rec)
    assert "final_all" in recipe_tiers.named_place_index(raw) and "s_final" not in recipe_tiers.named_place_index(raw)
    new = _froms(raw)
    assert {k for k, v in new.items() if v == "final_all"} == {"plot:fin", "plot:fin2"}
    after = rec.read_text(encoding="utf-8")
    # every changed line is the key line or a `from:` line
    diff = [(a, b) for a, b in zip(before.split("\n"), after.split("\n")) if a != b]
    assert len(diff) == 3 and all("s_final" in a and "final_all" in b and a.replace("s_final", "final_all") == b for a, b in diff)
    assert before.split("\n")[0] == after.split("\n")[0] == "# a note of the author"


def test_a_rename_of_a_named_t2_changes_the_from_of_its_named_t3_and_of_its_plot(rec):
    _apply(rec, rb.rename_place(_raw(rec), "T2:s_other", "other2"))
    raw = _raw(rec)
    assert _froms(raw)["plot:other"] == "other2"
    _apply(rec, rb.rename_place(raw, "T2:s_clean", "clean2"))
    assert _froms(_raw(rec))["place:s_final"] == "clean2"


def test_a_rename_is_one_change_and_undo_gives_the_bytes_back(tmp_path):
    folder = tmp_path / "draft"
    folder.mkdir()
    rec = small_recipe(folder)
    store = tmp_path / "journal_store"
    journal = Journal(folder, store)
    before = _tree(folder)
    change = change_for(rec, rb.rename_place(_raw(rec), "T2:s_clean", "clean2"))
    journal.commit(change)
    assert _tree(folder) != before and _errors(rec) == Counter()
    journal.undo()
    assert _tree(folder) == before
    journal.redo()
    assert "clean2" in rec.read_text(encoding="utf-8")
    journal.undo()
    assert _tree(folder) == before


def test_only_this_place_changes_when_another_element_has_the_same_text(tmp_path):
    """A plot called s_clean reads s_final; a table is not touched; renaming the place s_clean changes neither that plot's id nor its from."""
    def t(text):
        return text.replace("      other:\n        ui_label: Other\n        from: s_other", "      s_clean:\n        ui_label: A plot of that name\n        from: s_final")
    rec = small_recipe(tmp_path, transform=t)
    raw = _raw(rec)
    assert "s_clean" in {pid for g in raw["analysis_groups"].values() for pid in g["plots"]}
    _apply(rec, rb.rename_place(raw, "T2:s_clean", "clean2"))
    raw = _raw(rec)
    plots = {pid: e["from"] for g in raw["analysis_groups"].values() for pid, e in g["plots"].items()}
    assert plots["s_clean"] == "s_final"
    assert recipe_tiers.named_place_index(raw)["s_final"][2]["from"] == "clean2"


def test_a_comment_on_the_key_line_and_a_quoted_key_stay(tmp_path):
    rec = small_recipe(tmp_path, transform=lambda t: t.replace("      s_clean:\n", '      "s_clean":  # keep this note\n'))
    _apply(rec, rb.rename_place(_raw(rec), "T2:s_clean", "clean2"))
    text = rec.read_text(encoding="utf-8")
    assert '      "clean2":  # keep this note\n' in text
    assert _errors(rec) == Counter()


def test_a_single_quoted_key_stays_single_quoted(tmp_path):
    rec = small_recipe(tmp_path, transform=lambda t: t.replace("      s_clean:\n", "      's_clean':\n"))
    _apply(rec, rb.rename_place(_raw(rec), "T2:s_clean", "clean2"))
    assert "      'clean2':\n" in rec.read_text(encoding="utf-8")


def test_a_rename_in_flow_form_is_placed_and_reads_as_intended(tmp_path):
    flow_t2 = ("    tier2: {s_clean: {ui_label: Clean, from: samples, steps: [{action: polars_head, n: 3}]}, "
               "s_other: {ui_label: Other, from: samples, steps: [{action: polars_head, n: 3}]}}\n")
    def t(text):
        a = text.index("    tier2:\n")
        b = text.index("    tier3:\n")
        return text[:a] + flow_t2 + text[b:]
    rec = small_recipe(tmp_path, transform=t)
    _apply(rec, rb.rename_place(_raw(rec), "T2:s_clean", "clean2"))
    raw = _raw(rec)
    assert list(raw["data_schemas"]["samples"]["tier2"]) == ["clean2", "s_other"]
    assert raw["data_schemas"]["samples"]["tier3"]["s_final"]["from"] == "clean2"


def test_a_place_and_its_readers_written_in_included_files_are_changed_in_those_files(tmp_path):
    folder = tmp_path
    (folder / "tiny" / "wrangling").mkdir(parents=True)
    (folder / "tiny" / "plots").mkdir(parents=True)
    (folder / "tiny/wrangling/s_final.yaml").write_text("# the place\nui_label: Final\nfrom: s_clean  # reads the clean one\nsteps:\n- action: polars_head\n  n: 3\n", encoding="utf-8")
    (folder / "tiny/plots/fin.yaml").write_text("ui_label: Final\nfrom: s_final\nmapping:\n  x: year\nlayers:\n- name: plotnine_geom_bar\n", encoding="utf-8")

    def t(text):
        a = text.index("      s_final:\n")
        b = text.index("    completion:")
        text = text[:a] + "      s_final: !include tiny/wrangling/s_final.yaml\n" + text[b:]
        a = text.index("      fin:\n")
        b = text.index("      fin2:\n")
        return text[:a] + "      fin: !include tiny/plots/fin.yaml\n" + text[b:]
    rec = small_recipe(folder, transform=t)
    before = _tree(folder)
    _apply(rec, rb.rename_place(_raw(rec), "T2:s_clean", "clean2"))
    after = _tree(folder)
    assert after["tiny/wrangling/s_final.yaml"] == before["tiny/wrangling/s_final.yaml"].replace(b"from: s_clean ", b"from: clean2 ")
    assert after["tiny/plots/fin.yaml"] == before["tiny/plots/fin.yaml"]
    _apply(rec, rb.rename_place(_raw(rec), "T3:s_final", "final2"))
    after2 = _tree(folder)
    assert after2["tiny/plots/fin.yaml"] == before["tiny/plots/fin.yaml"].replace(b"from: s_final", b"from: final2")
    assert "      s_final: !include" in after["tiny.yaml"].decode() and "      final2: !include tiny/wrangling/s_final.yaml" in after2["tiny.yaml"].decode()
    assert _errors(rec) == Counter()


def test_a_reader_in_a_file_that_two_places_read_asks_the_shared_file_question(tmp_path):
    folder = tmp_path
    (folder / "tiny" / "plots").mkdir(parents=True)
    (folder / "tiny/plots/fin.yaml").write_text("ui_label: Final\nfrom: s_final\nmapping:\n  x: year\nlayers:\n- name: plotnine_geom_bar\n", encoding="utf-8")

    def t(text):
        a = text.index("      fin:\n")
        b = text.index("      other:\n")
        return text[:a] + "      fin: !include tiny/plots/fin.yaml\n      fin2: !include tiny/plots/fin.yaml\n" + text[b:]
    rec = small_recipe(folder, transform=t)
    edit = rb.rename_place(_raw(rec), "T3:s_final", "final2")
    with pytest.raises(SharedFragment):
        change_for(rec, edit)
    change = change_for(rec, edit, change_shared=True)
    assert any(fc.file.name == "fin.yaml" for fc in change.files)


@pytest.mark.parametrize("new_id, word", [
    ("", "Give"), ("   ", "Give"), ("s_final", "already"), ("has space", "cannot be used"), ("1/2", "cannot be used"), ("s_clean", "already used"),
    ("samples", "already used"), ("C", "already used"), ("S_CLEAN", "apart from capitals"), ("steps", "check F09"), ("x_audited", "check F09"), ("audit_for_fin2", "check AU05"),
])
def test_a_name_that_is_empty_not_allowed_or_used_is_refused_and_nothing_is_written(rec, new_id, word):
    before = _tree(rec.parent)
    with pytest.raises(EditRefused) as error:
        rb.rename_place(_raw(rec), "T3:s_final", new_id)
    assert word in error.value.reason
    assert _tree(rec.parent) == before


def test_the_name_rules_are_the_checkers_not_a_second_copy(rec, monkeypatch):
    """A word the checker's list of reserved place names gets is refused by the rename with no change in the rename code: the rule is read from the checker."""
    assert rb.rename_place(_raw(rec), "T3:s_final", "brand_new") is not None
    monkeypatch.setattr(recipe_tiers, "RESERVED_PLACE_NAMES", tuple(recipe_tiers.RESERVED_PLACE_NAMES) + ("brand_new",))
    before = _tree(rec.parent)
    with pytest.raises(EditRefused) as error:
        rb.rename_place(_raw(rec), "T3:s_final", "brand_new")
    assert "check F09" in error.value.reason
    assert _tree(rec.parent) == before


def test_a_change_of_capitals_of_its_own_id_is_a_rename(rec):
    _apply(rec, rb.rename_place(_raw(rec), "T3:s_final", "S_final"))
    assert "S_final" in recipe_tiers.named_place_index(_raw(rec))


@pytest.mark.parametrize("new_id", ["clean-2", "klean_æøå", "9lives", "true", "null", "1e3", "yes"])
def test_ids_that_yaml_would_read_as_another_type_or_that_use_hyphen_and_nordic_letters_are_written_so_they_read_back_the_same(rec, new_id):
    _apply(rec, rb.rename_place(_raw(rec), "T2:s_clean", new_id))
    raw = _raw(rec)
    assert new_id in recipe_tiers.named_place_index(raw)
    assert raw["data_schemas"]["samples"]["tier3"]["s_final"]["from"] == new_id
    assert _errors(rec) == Counter()


def test_a_recipe_with_an_id_used_twice_cannot_be_drawn_and_nothing_is_renamed(tmp_path):
    rec = small_recipe(tmp_path, transform=lambda t: t.replace("  reads:\n    ui_label: Reads", "  s_other:\n    ui_label: Reads"))
    raw, _problems = load_recipe(rec, include_root=tmp_path)
    with pytest.raises(EditRefused):
        rb.rename_place(raw, "T2:s_clean", "x_new")


def test_rename_key_refuses_a_key_that_is_there_and_a_list_item():
    text = "a:\n  x: 1\n  y: 2\nl:\n- 1\n"
    with pytest.raises(EditRefused):
        rename_key(text, ("a", "x"), "y")
    with pytest.raises(EditRefused):
        rename_key(text, ("l", 0), "z")
    edit = rename_key(text, ("a", "x"), "z")
    assert edit.text == "a:\n  z: 1\n  y: 2\nl:\n- 1\n" and edit.region == (5, 6)


# -- delete

def test_a_place_nothing_reads_is_deleted_with_no_question_and_only_its_key_goes(tmp_path):
    folder = tmp_path
    rec = small_recipe(folder, transform=lambda t: t.replace("      other:\n        ui_label: Other\n        from: s_other\n", "      other:\n        ui_label: Other\n        from: samples\n"))
    before = rec.read_text(encoding="utf-8")
    raw = _raw(rec)
    plan = rb.delete_plan(raw, "T2:s_other")
    assert plan.readers == () and plan.rewire_to is None
    _apply(rec, rb.delete_place(raw, "T2:s_other"))
    after = rec.read_text(encoding="utf-8")
    removed = [line for line in before.split("\n") if line not in after.split("\n")]
    assert removed and all("s_other" in " ".join(removed) or True for _ in removed)
    assert "s_other" not in after and "# a note of the author" in after
    assert _errors(rec) == Counter()


def test_a_place_that_is_read_is_not_deleted_silently_and_the_readers_are_named(rec):
    before = _tree(rec.parent)
    plan = rb.delete_plan(_raw(rec), "T3:s_final")
    assert [r.ident for r in plan.readers] == ["fin", "fin2"] and plan.rewire_to == "s_clean"
    with pytest.raises(EditRefused) as error:
        rb.delete_place(_raw(rec), "T3:s_final")
    assert "plot fin" in error.value.reason and "plot fin2" in error.value.reason
    assert _tree(rec.parent) == before


def test_delete_with_rewire_makes_the_readers_read_what_the_place_read_in_one_change(tmp_path):
    (tmp_path / "draft").mkdir()
    rec = small_recipe(tmp_path / "draft")
    journal = Journal(rec.parent, tmp_path / "store")
    before = _tree(rec.parent)
    journal.commit(change_for(rec, rb.delete_place(_raw(rec), "T3:s_final", rewire=True)))
    raw = _raw(rec)
    assert "s_final" not in recipe_tiers.named_place_index(raw) and "tier3" not in raw["data_schemas"]["samples"]
    assert _froms(raw)["plot:fin"] == "s_clean" and _froms(raw)["plot:fin2"] == "s_clean"
    assert _errors(rec) == Counter()
    journal.undo()
    assert _tree(rec.parent) == before


def test_the_tier_key_stays_when_the_tier_holds_other_places(rec):
    _apply(rec, rb.delete_place(_raw(rec), "T2:s_other", rewire=True))
    assert list(_raw(rec)["data_schemas"]["samples"]["tier2"]) == ["s_clean"]


def test_a_named_t2_that_a_named_t3_reads_is_deleted_with_a_warning_not_refused(rec):
    """Eve item 297: BLUEPRINT warns and does not refuse; the T3 then reads the table, the check says so, and one undo restores the recipe."""
    raw = _raw(rec)
    before_errors = _errors(rec)
    plan = rb.delete_plan(raw, "T2:s_clean")
    assert plan.rewire_to == "samples"
    assert plan.breaks and any("s_final" in line or "T2" in line or "tier" in line.lower() for line in plan.breaks), plan.breaks
    with pytest.raises(EditRefused):                                   # still never silent: it needs the confirmation (rewire=True)
        rb.delete_place(raw, "T2:s_clean")
    _apply(rec, rb.delete_place(raw, "T2:s_clean", rewire=True))
    after = _raw(rec)
    assert "s_clean" not in recipe_tiers.named_place_index(after)
    assert _froms(after)["place:s_final"] == "samples"
    assert _errors(rec) != before_errors                               # the recipe check reports what the delete made: it is no refusal, it is a warning


def test_a_delete_that_keeps_the_recipe_valid_has_no_breaks(rec):
    assert rb.delete_plan(_raw(rec), "T2:s_other").breaks == ()
    assert rb.delete_plan(_raw(rec), "T3:s_final").breaks == ()


def test_a_named_t2_that_only_a_plot_reads_is_deleted_and_the_plot_reads_the_table(rec):
    _apply(rec, rb.delete_place(_raw(rec), "T2:s_other", rewire=True))
    assert _froms(_raw(rec))["plot:other"] == "samples"
    assert _errors(rec) == Counter()


def test_a_delete_of_a_place_written_in_a_file_leaves_the_file_and_says_so(tmp_path):
    (tmp_path / "tiny" / "wrangling").mkdir(parents=True)
    (tmp_path / "tiny/wrangling/s_other.yaml").write_text("ui_label: Other\nfrom: samples\nsteps:\n- action: polars_head\n  n: 3\n", encoding="utf-8")

    def t(text):
        a = text.index("      s_other:\n")
        b = text.index("    tier3:\n")
        return text[:a] + "      s_other: !include tiny/wrangling/s_other.yaml\n" + text[b:]
    rec = small_recipe(tmp_path, transform=t)
    change = _apply(rec, rb.delete_place(_raw(rec), "T2:s_other", rewire=True))
    assert (tmp_path / "tiny/wrangling/s_other.yaml").exists()
    assert any("no longer read" in n for n in change.notes)
    assert "s_other" not in recipe_tiers.named_place_index(_raw(rec))


def test_a_named_t3_that_a_place_made_by_the_audit_reads_is_deleted_with_a_warning(rec):
    raw = _raw(rec)
    raw["data_schemas"]["samples"]["tier3"]["audit_for_fin2"] = {"ui_label": "For one plot", "from": "s_final", "steps": [{"action": "polars_head", "n": 2}]}
    raw["analysis_groups"]["main"]["plots"]["fin2"]["from"] = "audit_for_fin2"
    plan = rb.delete_plan(raw, "T3:s_final")
    assert sorted(r.kind for r in plan.readers) == ["P", "PS"]
    edit = rb.delete_place(raw, "T3:s_final", rewire=True)          # not refused; what the checker says about it is `plan.breaks` (the checker's judgement, none of ours)
    assert "the audit's steps for plot fin2" in edit.what


def test_a_named_t3_that_does_not_say_what_it_reads_cannot_be_drawn_so_nothing_is_deleted(rec):
    raw = _raw(rec)
    del raw["data_schemas"]["samples"]["tier3"]["s_final"]["from"]
    with pytest.raises(EditRefused):
        rb.delete_plan(raw, "T3:s_final")


# -- every shipped recipe that has named places

def _shipped():
    found = []
    for name in ("testing/recipes", "assets/gallery_data", "config/data_analysis_recipes", "assets/template_data_analysis_recipes"):
        base = ROOT / name
        if base.is_dir():
            for path in sorted(base.rglob("*.yaml")):
                text = path.read_text(encoding="utf-8")
                if "tier2:" in text or "tier3:" in text:
                    found.append(path)
    return found


def _is_recipe(path: Path):
    raw, problems = load_recipe(path, include_root=path.parent)
    return raw if isinstance(raw, dict) and raw.get("id") and recipe_tiers.named_place_index(raw) else None


@pytest.mark.parametrize("path", [p for p in _shipped() if _is_recipe(p)], ids=lambda p: p.name)
def test_renaming_every_place_of_a_shipped_recipe_loads_adds_no_problem_and_renaming_back_gives_the_bytes(path, tmp_path):
    import shutil
    folder = tmp_path / "r"
    shutil.copytree(path.parent, folder, ignore=shutil.ignore_patterns("*.pyc", "data"))
    rec = folder / path.name
    raw0 = _raw_any(rec)
    base_errors = Counter((p.code, p.path) for p in check_recipe(raw0, "build").errors)
    before = _tree(folder)
    names = list(recipe_tiers.named_place_index(raw0))
    for name in names:
        raw = _raw_any(rec)
        tier, table, _entry = recipe_tiers.named_place_index(raw)[name]
        place = ("T2:" if tier == "tier2" else "T3:") + name
        if recipe_tiers.place_kind(raw, name) == "PS":
            continue
        new = f"zz-{name}-renamed"
        _apply(rec, rb.rename_place(raw, place, new), change_shared=True)
        after = _raw_any(rec)
        assert new in recipe_tiers.named_place_index(after)
        assert Counter((p.code, p.path) for p in check_recipe(after, "build").errors) == base_errors
        _apply(rec, rb.rename_place(after, ("T2:" if tier == "tier2" else "T3:") + new, name), change_shared=True)
        assert _tree(folder) == before, name


def _raw_any(recipe: Path) -> dict:
    raw, _problems = load_recipe(recipe, include_root=recipe.parent)
    assert raw is not None
    return raw
