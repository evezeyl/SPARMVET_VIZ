"""
Tests for DataWrangler.tier_steps(): the steps of one tier of a table or a join (D-0250).

A tier is its own key, a mapping with `steps` (and an optional `data_engine`). The old shapes are refused with the key
named; none is read.

Run from project root:
    PYTHONPATH=. .venv/bin/python -m pytest libs/transformer/tests/test_data_wrangler.py -v
"""
import pytest

from transformer.data_wrangler import DataWrangler
from utils.errors import DataAnalysisRecipeError

SORT = {"action": "polars_sort", "by": ["Year"]}
CAST = {"action": "polars_cast", "columns": ["Year"], "dtype": "String"}


class TestOldShapesAreRefused:
    """The old shapes raise DataAnalysisRecipeError with the key named; the steps are not read from them (D-0050)."""

    def test_a_wrangling_key_is_refused_and_named(self):
        with pytest.raises(DataAnalysisRecipeError) as caught:
            DataWrangler.tier_steps({"wrangling": {"tier1": [SORT]}}, "tier1")
        assert "wrangling" in str(caught.value)
        assert "tier1: {steps: [...]}" in caught.value.tip and "assets/" not in caught.value.tip

    def test_a_steps_container_of_a_join_is_refused_and_named(self):
        with pytest.raises(DataAnalysisRecipeError) as caught:
            DataWrangler.tier_steps({"ingredients": [], "steps": {"tier1": [SORT]}}, "tier1")
        assert "'steps'" in str(caught.value)

    @pytest.mark.parametrize("tier", ["tier1", "tier2"])
    def test_a_tier_written_as_a_list_is_refused(self, tier):
        with pytest.raises(DataAnalysisRecipeError) as caught:
            DataWrangler.tier_steps({tier: [SORT]}, tier)
        assert tier in str(caught.value) and "list" in str(caught.value)

    def test_a_tier_that_is_empty_in_the_file_is_refused_not_read_as_no_steps(self):
        with pytest.raises(DataAnalysisRecipeError):
            DataWrangler.tier_steps({"tier1": None}, "tier1")

    def test_a_tier_without_a_steps_list_is_refused(self):
        with pytest.raises(DataAnalysisRecipeError):
            DataWrangler.tier_steps({"tier1": {"data_engine": "python-polars"}}, "tier1")

    def test_an_unknown_key_inside_a_tier_is_refused(self):
        with pytest.raises(DataAnalysisRecipeError) as caught:
            DataWrangler.tier_steps({"tier1": {"steps": [], "tier2": {"steps": []}}}, "tier1")
        assert "tier2" in str(caught.value)

    def test_a_body_that_is_not_a_mapping_is_refused(self):
        with pytest.raises(DataAnalysisRecipeError):
            DataWrangler.tier_steps([SORT], "tier1")

    def test_a_tier_name_other_than_tier1_and_tier2_is_a_programming_error(self):
        with pytest.raises(ValueError, match=r"tier must be 'tier1', 'tier2' or 'tier3', not 'all'"):
            DataWrangler.tier_steps({"tier1": {"steps": []}}, "all")


class TestTheNewShape:
    """Tiers written as their own keys are read."""

    def test_an_empty_body_gives_no_steps(self):
        assert DataWrangler.tier_steps(None, "tier1") == []
        assert DataWrangler.tier_steps({}, "tier1") == []

    def test_tier1_is_returned(self):
        result = DataWrangler.tier_steps({"tier1": {"steps": [SORT]}, "tier2": {"steps": []}}, "tier1")
        assert result == [SORT]

    def test_the_two_tiers_stay_separate(self):
        body = {"tier1": {"steps": [SORT]}, "tier2": {"steps": [CAST]}}
        assert DataWrangler.tier_steps(body, "tier1") == [SORT]
        assert DataWrangler.tier_steps(body, "tier2") == [CAST]

    def test_a_tier_that_is_not_written_gives_no_steps(self):
        assert DataWrangler.tier_steps({"tier1": {"steps": [SORT]}}, "tier2") == []

    def test_an_empty_tier_gives_no_steps(self):
        assert DataWrangler.tier_steps({"tier1": {"steps": []}}, "tier1") == []

    def test_the_engine_of_a_tier_is_not_a_step(self):
        body = {"tier1": {"data_engine": "python-polars", "steps": [SORT]}}
        assert DataWrangler.tier_steps(body, "tier1") == [SORT]


class TestPerformanceHeuristic:
    def test_a_join_in_tier2_is_refused(self):
        with pytest.raises(DataAnalysisRecipeError) as caught:
            DataWrangler.tier_steps({"tier2": {"steps": [{"action": "polars_join", "right_ingredient": "B"}]}}, "tier2")
        assert "Tier 2" in str(caught.value)

    def test_a_join_in_tier1_is_fine(self):
        step = {"action": "polars_join", "right_ingredient": "B"}
        assert DataWrangler.tier_steps({"tier1": {"steps": [step]}}, "tier1") == [step]


class TestTheAuditSteps:
    """D-1280: an audit step is a plain step of the tier's `steps`, with an audit id and its reason in `comment`. The engine runs `steps` as written; the removed second list
    `audit_steps` is refused in every tier, with the new form named, never run and never skipped."""

    AUDIT_FILTER = {"action": "modif_filter", "column": "v", "op": "gt", "value": 1, "na": "keep", "id": "audit_1a2b3c4d_1", "comment": "why"}
    AUDIT_DROP = {"action": "polars_drop", "columns": ["w"], "id": "audit_1a2b3c4d_2", "comment": "why"}

    def body(self):
        return {"tier1": {"steps": [SORT, self.AUDIT_FILTER, self.AUDIT_DROP]}, "tier2": {"steps": [CAST]}}

    def test_a_tier_runs_the_steps_as_written_the_audit_steps_among_them(self):
        assert DataWrangler.tier_steps(self.body(), "tier1") == [SORT, self.AUDIT_FILTER, self.AUDIT_DROP]
        assert DataWrangler.tier_steps(self.body(), "tier2") == [CAST], "a tier with no audit step is as it was"

    def test_a_tier_that_holds_only_audit_steps_runs_them(self):
        assert DataWrangler.tier_steps({"tier2": {"steps": [self.AUDIT_FILTER]}}, "tier2") == [self.AUDIT_FILTER]

    def test_there_is_no_audit_argument_any_more(self):
        with pytest.raises(TypeError):
            DataWrangler.tier_steps(self.body(), "tier1", audit=True)

    @pytest.mark.parametrize("tier", ["tier1", "tier2", "tier3"])
    def test_the_removed_second_list_is_refused_in_plain_words_in_every_tier_even_empty(self, tier):
        for held in ([self.AUDIT_FILTER], []):
            with pytest.raises(DataAnalysisRecipeError, match="audit_steps, which is not used any more") as caught:
                DataWrangler.tier_steps({tier: {"steps": [SORT], "audit_steps": held}}, tier)
            assert "plain step" in caught.value.tip and "comment" in caught.value.tip, "the refusal names the new form"

    def test_another_key_in_a_tier_is_still_refused(self):
        with pytest.raises(DataAnalysisRecipeError, match="a tier holds data_engine and steps only"):
            DataWrangler.tier_steps({"tier1": {"steps": [], "note": "x"}}, "tier1")

    def test_the_audit_steps_run_after_the_authors_steps_on_data(self):
        """Head 1 of the sorted rows, THEN the audit filter: the filter sees the one row the author's steps left."""
        import polars as pl
        body = {"tier1": {"steps": [{"action": "polars_sort", "by": ["v"], "descending": [True], "maintain_order": True}, {"action": "polars_head", "n": 1},
                                    {"action": "modif_filter", "column": "v", "op": "eq", "value": 1, "na": "remove", "id": "audit_1a2b3c4d_1", "comment": "w"}]}}
        lf = pl.LazyFrame({"v": [1, 2, 3]})
        steps = DataWrangler.tier_steps(body, "tier1")
        assert DataWrangler().run(lf, steps).collect()["v"].to_list() == [], "3 is the only row after head 1; the audit filter v = 1 then leaves nothing"
        swapped = steps[2:] + steps[:2]
        assert DataWrangler().run(lf, swapped).collect()["v"].to_list() == [1], "the reverse order would give another table: the order is the format's, not free"


class TestNamedPlaces:
    """A table's tier2 and tier3 hold named places (the from: form): the engine reads one place at a time and says so (S4)."""

    PLACE = {"ui_label": "x", "from": "t", "steps": [CAST]}

    @pytest.mark.parametrize("tier", ["tier2", "tier3"])
    def test_a_table_with_named_places_is_refused_with_the_names_and_the_way(self, tier):
        with pytest.raises(DataAnalysisRecipeError, match="holds named places \\(p1, p2\\)") as caught:
            DataWrangler.tier_steps({tier: {"p1": self.PLACE, "p2": self.PLACE}}, tier)
        assert "one place" in caught.value.tip

    @pytest.mark.parametrize("tier", ["tier2", "tier3"])
    def test_one_place_handed_in_runs_its_steps_and_a_flat_list_or_unknown_key_is_still_refused(self, tier):
        assert DataWrangler.tier_steps({tier: {"steps": [CAST]}}, tier) == [CAST]
        with pytest.raises(DataAnalysisRecipeError, match="not as a mapping"):
            DataWrangler.tier_steps({tier: [CAST]}, tier)
        with pytest.raises(DataAnalysisRecipeError, match="a tier holds data_engine and steps only"):
            DataWrangler.tier_steps({tier: {"steps": [CAST], "note": "x"}}, tier)
