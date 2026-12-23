"""The right panel of a tool of TEST_LAB lists the choices the user made, in plain words (item 345). Headless: a reader of control values stands for the page.

# @deps
# consumes: app/testlab/choices.py, app/testlab/words.py
# doc: .claude/design/spaces/TEST_LAB.md (section 16), item 345
# @end_deps
"""
from pathlib import Path

import pytest

from app.testlab import choices, words


def _reader(values: dict):
    return lambda name: values.get(name)


def _tsv(tmp_path: Path, name: str, text: str) -> dict:
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return {"name": name, "datapath": str(path)}


@pytest.mark.parametrize("tool", sorted(choices.TOOLS_WITH_CHOICES))
def test_a_tool_with_no_choice_gives_nothing_so_the_panel_says_no_choice_made_yet(tool):
    assert choices.choices_of(tool, _reader({})) == ()
    assert words.RIGHT_NO_CHOICE == "No choice made yet."


def test_an_unknown_tool_has_no_choices():
    assert choices.choices_of("nothing", _reader({"tl_dummy_seed": "1"})) == ()


def test_dummy_data_lists_the_linked_columns_rows_seed_and_the_id_map(tmp_path):
    a = _tsv(tmp_path, "a.tsv", "sample\tfarm\tyear\ns1\tA\t2020\ns2\tB\t2021\n")
    values = {"tl_dummy_files": [a], "tl_dummy_id_0": "0", "tl_dummy_inv_0": ["2"], "tl_dummy_lines_0": "40", "tl_dummy_g_0_0": ["1", "2"],
              "tl_dummy_seed": "123", "tl_dummy_prefix": "ID", "tl_dummy_keep_map": True}
    made = choices.choices_of("dummy", _reader(values))
    assert made == ("Files: a.tsv.", "a.tsv: the id column is sample.", "a.tsv: columns made up from their type, no real value copied: year.", "a.tsv: 40 lines to make.",
                    "a.tsv: columns that belong together: farm, year.", "Seed: 123. The same files, choices and seed give the same files.", "A fake id starts with ID.",
                    "The id map with the real ids is given too: keep it with your real data, do not share it.")


def test_dummy_data_says_when_the_id_map_is_not_given_and_when_no_id_column_is_chosen(tmp_path):
    a = _tsv(tmp_path, "a.tsv", "sample\tfarm\ns1\tA\n")
    made = choices.choices_of("dummy", _reader({"tl_dummy_files": [a], "tl_dummy_id_0": "", "tl_dummy_keep_map": False}))
    assert "a.tsv: no id column chosen." in made
    assert made[-1] == "The id map with the real ids is not given."


def test_dummy_data_with_a_file_that_cannot_be_read_still_names_the_file(tmp_path):
    bad = {"name": "gone.tsv", "datapath": str(tmp_path / "gone.tsv")}
    made = choices.choices_of("dummy", _reader({"tl_dummy_files": [bad]}))
    assert made[0] == "Files: gone.tsv." and not any("id column" in m for m in made)


def test_the_older_generator_choices_are_listed_when_it_has_a_source():
    made = choices.choices_of("dummy", _reader({"tl_synth_columns": "a, b", "tl_synth_n_rows": 50, "tl_synth_mode": "stress_test"}))
    assert made == ("Column names of the older generator: a, b.", "Older generator: 50 rows, stress test (with errors).")


def test_anonymise_lists_the_file_the_id_column_and_what_is_taken_out(tmp_path):
    f = _tsv(tmp_path, "p.tsv", "id\tname\n1\tx\n")
    made = choices.choices_of("anonymise", _reader({"tl_anon_file": [f], "tl_anon_id_column": "id", "tl_anon_personal_cols": ["name"], "tl_anon_pattern": "sequential",
                                                    "tl_anon_prefix": "ANON"}))
    assert made == ("File to anonymise: p.tsv.", "Id column to replace: id.", "Personal columns taken out into the mapping file: name.", "The new ids are: numbered (ANON_0001).",
                    "A new id starts with: ANON.")
    none_out = choices.choices_of("anonymise", _reader({"tl_anon_file": [f], "tl_anon_pattern": "custom", "tl_anon_custom_fmt": "S{:03d}"}))
    assert "No personal column is taken out." in none_out and "Format of the new ids: S{:03d}." in none_out


def test_recipe_ids_and_scaffold_list_their_choices():
    r = choices.choices_of("recon", _reader({"tl_recon_file1": [{"name": "x.tsv"}], "tl_recon_file2": [{"name": "y.tsv"}], "tl_recon_ref_col": "a", "tl_recon_target_col": "b",
                                             "tl_recon_threshold": 0.7}))
    assert r == ("Reference file: x.tsv.", "Target file: y.tsv.", "Reference id column: a.", "Target id column: b.", "Certainty from which a match is kept: 0.7.")
    s = choices.choices_of("scaffold", _reader({"tl_scaffold_data_analysis_recipe_id": "my_recipe", "tl_scaffold_files": [{"name": "d.tsv"}], "tl_scaffold_join_key": "sample_id",
                                                "tl_scaffold_use_recon": False}))
    assert s == ("Recipe id: my_recipe.", "Data files: d.tsv.", "Join key column: sample_id.", "The id cleaning steps of the reconciliation are not used.")


def test_the_screen_reads_the_choices_and_the_old_sentence_is_gone():
    source = (Path(__file__).resolve().parents[2] / "app/testlab/screen.py").read_text(encoding="utf-8")
    assert "choices_of(tool.get(), _root_value)" in source
    assert not hasattr(words, "RIGHT_NO_DECISIONS")
