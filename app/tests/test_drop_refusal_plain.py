"""A refused column drop says why in one short sentence the user can read (demo walk 2026-12-05, finding 7; D-0861, D-0782 point b, D-0358, D-0460).

# @deps
# consumes: libs/utils/src/utils/key_drop.py (DropGate.plain_refusal, problem, later_use_problem), app/tests/test_audit_view.py (World)
# consumed_by: -
# doc: .claude/knowledge/decision_ledger.md (D-0861, D-0782, D-0358, D-0460), .claude/design/spaces/HOME.md sections 2 to 14
# @end_deps

What the design expects (stated before the run, D-0561), on the demo `1_test_data_ST22_dummy` with its real plan book:
- the refusal is the same DECISION as before (a drop is refused by `plain_refusal` exactly when `problem` or `later_use_problem` refuses it): only the words changed;
- the words name the column, the table and its tier, the tables and plots by the names the user sees, and carry no node id (`T1:ST22_Anchor`) and no step number ("step 8 of");
- the sentence is one sentence, short (the old one was several hundred characters and listed every join step);
- the counts of the walk: at the ResFinder table (tier 1) 9 columns, 5 refused with a real reason (1 join key, 4 read by a later step or drawn by a plot), 4 not refused (no step names them; a formula could);
- a plot that draws the column is named; a join key names the tables whose join needs it.

Mutation index (each seen failing): MUTATION P1 `plain_refusal` returns None for a certain join need; MUTATION P2 the sentence is built with the node id instead of the shown name.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_drop_refusal_plain.py -q
"""
import re

import pytest

from utils.table_keys import clear_data_analysis_recipe_cache
from app.tests.test_audit_view import World
from utils import key_drop
from utils.lineage_data import lineage_of

NODE_ID = re.compile(r"\bT[123]:\w")
STEP_NUMBER = re.compile(r"\bstep \d+ of\b")


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    made = World(tmp_path_factory.mktemp("plain_refusal"))
    made.lineage = lineage_of(made.loaded.raw, made.plans)
    made.gate = key_drop.DropGate(made.loaded.raw, made.plans)
    yield made
    clear_data_analysis_recipe_cache()


def columns_at(world, place):
    return [name for name, _ in world.lineage.node(place).columns]


def old_refusal(world, place, column):
    return world.gate.problem(place, [column]) or world.gate.later_use_problem(place, [column])


@pytest.mark.parametrize("place", ["T1:ResFinder", "T1:ST22_Anchor", "T2:hits_by_gene_count", "T3:hits_no_hit_labelled", "T1:QA_AMR_per_sample"])
def test_the_same_columns_are_refused_as_before_only_the_words_changed(world, place):
    """The rules of refusal are not changed: for every column of the place `plain_refusal` and the two long sentences agree on whether the drop is refused."""
    for column in columns_at(world, place):
        old, new = old_refusal(world, place, column), world.gate.plain_refusal(place, [column])
        assert (old is None) == (new is None), (place, column, old, new)


def test_at_the_resfinder_table_six_of_nine_columns_are_refused_with_a_real_reason_and_the_other_three_are_accepted(world):
    """The count of the walk: 1 join key, 5 columns a later step reads or a plot draws. `accession` (D-0111: it breaks a tie between two hits) is read only by the sort of this table's own tier 1,
    which has run before the drop, so the drop is accepted. The marker of the ids and the second phenotype column are read by formulas only: the app does not read formulas, so the drop is accepted
    and the warning names the steps (D-0356, D-0927). `status` is read by name by the step of ResFinder with metadata that fills it for a sample with no line left (item 528), so its drop is refused."""
    place = "T1:ResFinder"
    found = {c: world.gate.plain_refusal(place, [c]) for c in columns_at(world, place)}
    refused = {c: said for c, said in found.items() if said}
    assert len(found) == 9 and set(found) - set(refused) == {"accession", "ResFinder_not_in_original_data", "cge_predicted_phenotype"}
    assert "key of a later join" in refused["sample_id"]
    for column in ("gene", "predicted_phenotype", "identity", "overlap", "status"):
        assert "read by a later step" in refused[column], (column, refused[column])
    steps = world.gate.formula_steps(place, ["ResFinder_not_in_original_data"])
    assert steps and all(one in key_drop.drop_warning(steps) for one in steps)
    assert "drawn by the plots AMR Heatmap, " in refused["gene"], "the plots that draw the column are named by their names"
    assert "drawn by" not in refused["identity"] and refused["identity"].endswith("(T1: QA fanout exhibit)."), "no plot draws `identity`: only a later step reads it, and the sentence says so"


def test_the_words_are_one_short_sentence_with_the_names_the_user_sees(world):
    for place in ("T1:ResFinder", "T1:ST22_Anchor"):
        for column in columns_at(world, place):
            sentence = world.gate.plain_refusal(place, [column])
            if not sentence:
                continue
            assert sentence.startswith(f"Cannot drop {column!r} at ") and sentence.endswith(".") and sentence.count(". ") == 0, sentence
            assert not NODE_ID.search(sentence) and not STEP_NUMBER.search(sentence), f"no node id and no step number: {sentence}"
            assert len(sentence) < 260, (len(sentence), sentence)
            assert len(sentence) < len(old_refusal(world, place, column)), "shorter than the old sentence"


def test_the_table_and_tier_are_named_as_the_lineage_panel_names_them(world):
    assert world.gate.plain_refusal("T1:ResFinder", ["sample_id"]).startswith("Cannot drop 'sample_id' at T1: ResFinder: it is the key of a later join (")


def test_several_columns_are_named_each_with_its_reason(world):
    sentence = world.gate.plain_refusal("T1:Virulence_by_ST", ["sequence_type", "Selected_Virulence_Genes"])
    assert sentence.startswith("Cannot drop 'sequence_type', 'Selected_Virulence_Genes' at T1: Samples, their sequence type and virulence genes: ")
    assert "'sequence_type' is read by a later step" in sentence and "'Selected_Virulence_Genes' is read by a later step" in sentence and not NODE_ID.search(sentence)
    drawn = world.gate.plain_refusal("T3:gene_share_grid", ["gene_axis_text", "tile_count_label"])      # the figure draws the axis text and the number in the tile
    assert drawn.count("drawn by the plot Virulence genes by sequence type") >= 1 and "'gene_axis_text'" in drawn and "'tile_count_label'" in drawn and not NODE_ID.search(drawn), drawn


def test_a_column_nothing_reads_is_not_refused_and_a_non_list_is_not_judged(world):
    assert "VF_protein" in columns_at(world, "T1:ST22_Anchor") and world.gate.plain_refusal("T1:ST22_Anchor", ["VF_protein"]) is None
    assert world.gate.plain_refusal("T1:ResFinder", "sample_id") is None
    assert world.gate.plain_refusal("T1:ResFinder", []) is None
    assert world.gate.plain_refusal("T1:no_such_table", ["x"]) is None


# ---- D-0460: the suggestion of where the drop could be written stays, as one plain sentence, only when a place exists -------------

def _uncertain_world(tmp_path, kind):
    from app.tests.test_uncertain_drop_engine import B, HEAD, NUMBERS, T, TOTAL, plot, unpivot, world as make_world
    if kind == "melted":       # `a` is melted by the unpivot of the tier 2: no place can show that a drop works
        return make_world(tmp_path, {"T": T, "B": B}, {"T": {"tier1": [], "tier2": [unpivot(["a", "b"], ["sample_id", "c"])]}, "B": {}}, {}, {"Q": plot("T")})
    return make_world(tmp_path, {"T": NUMBERS, "B": B}, {"T": {"tier1": [], "tier2": [TOTAL]}, "B": {}}, {},
                      {"P": plot("T", tier3=[HEAD]), "R": plot("T", tier3=[unpivot(["q1"], ["sample_id"])])})


def test_the_suggestion_of_where_the_drop_can_be_written_is_one_plain_sentence_when_a_place_exists(tmp_path):
    """`q2` is refused at T1: T (the unpivot of plot R is not read) but survives at the table of plot P: the short refusal names that plot as the place and says the scope.
    MUTATION S1: `_plain_suggestion` returns "" -> this fails."""
    w = _uncertain_world(tmp_path, "q2")
    gate = key_drop.DropGate(w.original.raw, w.plans)
    assert gate.ways_out("T1:T", "q2") == (("T3:P_t3", "q2"),)
    said = gate.plain_refusal("T1:T", ["q2"])
    assert said.startswith("Cannot drop 'q2' at T1: T: it cannot YET be followed to the end by the app: ")
    assert said.count("Suggestion:") == 1 and " Suggestion: for 'q2' write the drop at the last place before a plot instead, for example T3: P_t3 (of T)." in said
    assert said.endswith("A drop written there removes the column for that plot only; the column stays in the other tables and plots.")
    assert not NODE_ID.search(said) and "T3:R" not in said and "R_t3" not in said, said


def test_no_suggestion_is_added_when_no_place_exists(tmp_path):
    """`a` is melted: the app finds no place it can show, so it promises nothing and adds no sentence (the short form says only why it is refused)."""
    w = _uncertain_world(tmp_path, "melted")
    gate = key_drop.DropGate(w.original.raw, w.plans)
    assert gate.ways_out("T1:T", "a") == ()
    said = gate.plain_refusal("T1:T", ["a"])
    assert said.startswith("Cannot drop 'a' at T1: T: it cannot YET be followed") and "Suggestion:" not in said and said.endswith(".")


def test_a_refusal_that_is_a_join_key_or_a_later_use_carries_no_suggestion(world):
    for column in ("sample_id", "gene"):
        assert "Suggestion:" not in world.gate.plain_refusal("T1:ResFinder", [column])
