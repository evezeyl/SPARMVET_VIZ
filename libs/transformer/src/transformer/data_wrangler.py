# engine: python-polars (runs the steps of a tier on a Polars LazyFrame)
# @deps
# provides: class:DataWrangler, method:tier_steps, method:run, function:failed_step_words, function:step_at_fault
# consumes: libs/transformer/src/transformer/actions/ (all registered actions via registry)
#           libs/utils/src/utils/pipeline_error.py (PipelineError — DIAG-RUNTIME-WRANGLER-1)
#           libs/utils/src/utils/build_failure.py (computed_failure, first_failing_step, short_engine_text, without_counts: the number of the step that is wrong)
#           libs/utils/src/utils/recipe_tiers.py (OLD_AUDIT_LIST, TWO_LIST_REMOVED: the removed second list of a tier is refused with the new form named)
# consumed_by: libs/transformer/src/transformer/engine_python_polars.py (the entry that app/shared/engines.py hands to app/modules/orchestrator.py), app/modules/data_analysis_recipe_validator.py (tier_steps), libs/transformer/tests/debug_assembler.py, libs/transformer/tests/debug_wrangler.py
# doc: .claude/rules/rules_data_engine.md, .claude/knowledge/architecture_decisions.md#ADR-094
# @end_deps
import logging
import polars as pl
from typing import Any, Callable, Dict, List
# Import the registry functions
from transformer.registry import get_action_function, unknown_action_fix
from utils.step_migration import removed_action_catalog
from utils.action_names import JOIN
from utils.errors import TransformationError, DataAnalysisRecipeError, SPARMVET_Error
from utils.recipe_tiers import NAMED_TIERS, OLD_AUDIT_LIST, TWO_LIST_REMOVED, named_places
from utils.pipeline_error import PipelineError
from utils.build_failure import computed_failure, first_failing_step, narrowing, short_engine_text, without_counts


def failed_step_words(step_number: int, action_name: str, exc: BaseException) -> str:
    """The plain sentence for a step that failed: which step and action, and what is wrong, with no name of an internal error class and no query plan (an error of our own says
    what is wrong in its own text). The technical text goes to the log."""
    head = f"step {step_number} ('{action_name}') failed"
    if isinstance(exc, SPARMVET_Error):
        said = str(exc)
        own = f"step {action_name}: "                      # the actions begin their sentence with this; the step is already named here
        return f"{head}: {said[len(own):] if said.startswith(own) else said}"
    logging.getLogger(__name__).info("%s: %s: %s", head, type(exc).__name__, exc)
    if isinstance(exc, pl.exceptions.ColumnNotFoundError):
        return f"{head}: {short_engine_text(exc)}"
    if isinstance(exc, pl.exceptions.SchemaError):
        return f"{head}: the types do not fit: {short_engine_text(exc)}"
    what = f"the key {exc} was not found" if isinstance(exc, KeyError) else short_engine_text(exc)
    return f"{head} with an unexpected error: {what}"


def step_at_fault(read: list, frames: list, steps: list, number: int, exc: BaseException, rerun: Callable[[list], Any] = None) -> tuple:
    """(the sentence, the number of the step that is wrong or None) when step `number` (1-based) of `steps` raised `exc`.

    A table is lazy: a step that names a missing column is often told only by a LATER step that is the first to read the column names. `read` holds the tables
    the steps read (the one they start from, and the right tables of the joins so far), `frames[k]` the table after step k. A table that is read and cannot be
    computed: the fault is not in these steps and no number is given. Otherwise the step to correct (`first_failing_step`), and no number when the app cannot be
    sure which one it is. Nothing here runs unless a step failed."""
    try:
        for table in read:
            broken = computed_failure(table)
            if broken is not None:
                return f"A table that these steps read cannot be built: {short_engine_text(without_counts(broken))}", None
        def prefix(k: int) -> pl.LazyFrame:
            if k == number:
                raise exc       # the whole list, as far as it was run: it fails with `exc`
            return frames[k]

        found, error = first_failing_step(prefix, number, narrowing(rerun, steps) if rerun else None)
    except (Exception, pl.exceptions.PanicException):   # the search for the step never replaces the failure by another one
        return f"A step failed, and the app could not find which one: {short_engine_text(exc)}", None
    if found is None:
        return f"A step failed, and the app could not find which one: {short_engine_text(without_counts(exc))}", None
    number = found
    action = steps[number - 1].get("action")
    if error is exc or isinstance(error, (pl.exceptions.ColumnNotFoundError, pl.exceptions.SchemaError)) or not isinstance(error, pl.exceptions.PolarsError):
        return failed_step_words(number, action, error), number
    logging.getLogger(__name__).info("step %s ('%s') failed: %s", number, action, error)
    return f"step {number} ('{action}') failed: {short_engine_text(without_counts(error))}", number


class DataWrangler:
    """
    Applies the steps of a recipe to a Polars LazyFrame, one after the other.

    A step names an action of the central Action Registry and carries its parameters; the action judges the step
    (`utils.ui_schema.step_problems`) and fails on any problem. Nothing is guessed here: no column alias is read,
    no column list is injected, nothing is added to the step.
    """

    @staticmethod
    def tier_steps(body: Any, tier: str) -> List[Dict[str, Any]]:
        """
        The step list of one tier of a table, a join or a plot entry (D-0250) that the engine RUNS: `body[tier]["steps"]`, as written. An audit step is a plain step of
        this list (it carries an audit id, D-1280); a tier that holds the key `audit_steps` of the removed two-list form is refused with a plain error that names the
        new form, never run with fewer or more steps.

        `body` is the table (or join, or for tier3 the plot entry) mapping itself. A tier is written as its own key, a mapping with the
        list under `steps` and an optional `data_engine`; a tier that is not written gives no steps. The old shapes
        are refused with a message that names the key and what to write now; none is read (no shim): a recipe in
        another shape is not run with fewer steps and no word.

        Args:
            body: the table or join mapping (empty or None gives no steps).
            tier: 'tier1' or 'tier2' of a table or a join; 'tier3' of a plot entry.
        """
        if tier not in ("tier1", "tier2", "tier3"):
            raise ValueError(f"tier must be 'tier1', 'tier2' or 'tier3', not {tier!r}")
        if not body:
            return []
        if not isinstance(body, dict):
            raise DataAnalysisRecipeError(
                f"A table or a join is a mapping, not {type(body).__name__}.",
                tip="Write the table or the join as a mapping with its tiers (tier1: {steps: [...]}, tier2: {steps: [...]}).")
        for old, what in (("wrangling", "the tiers are written directly in the table, each as a mapping with steps"),
                          ("steps", "the tiers are written directly in the join, each as a mapping with steps")):
            if old in body:
                raise DataAnalysisRecipeError(
                    f"'{old}' is not a key of a table or a join any more: {what}.",
                    tip="Move the steps to tier1: {steps: [...]} and to the named places of tier2, directly in the table or the join.")
        if tier not in body:
            return []
        held = body[tier]
        if not isinstance(held, dict):
            raise DataAnalysisRecipeError(
                f"{tier} is written as {'a list' if isinstance(held, list) else repr(held)}, not as a mapping with steps.",
                tip=f"Write {tier}: {{steps: [...]}} (the list under steps).")
        if OLD_AUDIT_LIST in held:
            raise DataAnalysisRecipeError(f"{tier} has the key {OLD_AUDIT_LIST}, which is not used any more.", tip=TWO_LIST_REMOVED)
        if tier in NAMED_TIERS and named_places(body, tier):
            # A table's tier 2 or tier 3 holds NAMED places (the `from:` form), read by the one reader of the form in utils; the engine runs one place at a time.
            raise DataAnalysisRecipeError(
                f"{tier} of this table holds named places ({', '.join(named_places(body, tier))}); the engine reads one place at a time.",
                tip=f"Hand in one place as {{{tier}: {{data_engine?, steps}}}} (app.shared.build builds it from the place).")
        extra = sorted(k for k in held if k not in ("data_engine", "steps"))
        if extra:
            raise DataAnalysisRecipeError(
                f"{tier} has the key(s) {', '.join(map(str, extra))}; a tier holds data_engine and steps only.",
                tip=f"Write the steps under {tier}.steps.")
        steps = held.get("steps")
        if not isinstance(steps, list):
            raise DataAnalysisRecipeError(
                f"{tier} has no list of steps.", tip=f"Write {tier}: {{steps: []}} when the tier is empty.")
        # Performance heuristic: relational joins belong in Tier 1 (computed once and shared by every plot)
        if tier == "tier2":
            for act in steps:
                if isinstance(act, dict) and act.get("action") == JOIN:
                    raise DataAnalysisRecipeError(
                        f"Performance Alert: Action '{act.get('action')}' found in Tier 2.",
                        tip="Relational joins are foundational. Please move this step to 'tier1' (The Trunk) to ensure it is only computed once and shared across all dependent plots.")
        return steps

    def run(self, lf: pl.LazyFrame, wrangling_rules: List[Dict[str, Any]]) -> pl.LazyFrame:
        """
        Applies a list of declarative wrangling rules sequentially to the LazyFrame.
        Each rule is a dictionary containing an 'action' and parameters.
        Pass the output of tier_steps() for tiered execution.
        """
        if not wrangling_rules:
            return lf

        transformed_lf = lf
        frames = [lf]       # the table after each step (lazy, nothing is computed), read only when a step fails (`step_at_fault`)

        for step_idx, rule in enumerate(wrangling_rules, start=1):
            action_name = rule.get("action")
            if not action_name:
                pe = PipelineError(
                    component="DataWrangler",
                    problem=f"Wrangling step {step_idx} is missing the 'action' key.",
                    location=f"wrangling step {step_idx}",
                    fix=(
                        "Every wrangling step must use the canonical 'action:' key format. "
                        "Shorthand like '- mutate: [...]' is silently ignored by the engine."
                    ),
                    who="data_analysis_recipe_author",
                    category="wrangling",
                    surface="plot_overlay",
                    severity="error",
                    evidence={"step_keys": str(list(rule.keys()))},
                )
                print(pe.format())
                raise TransformationError(pe.problem, tip=pe.fix, pipeline_error=pe)

            # Fetch and execute the action (ADR-079 Phase 2 — DIAG-RUNTIME-WRANGLER-1).
            try:
                action_func = get_action_function(action_name)
            except ValueError as exc:
                pe = PipelineError(
                    component="DataWrangler",
                    problem=f"Action '{action_name}' is not registered.",
                    location=f"wrangling step {step_idx}",
                    fix=str(exc) if action_name in removed_action_catalog() else unknown_action_fix(action_name),
                    who="data_analysis_recipe_author",
                    category="wrangling",
                    surface="plot_overlay",
                    severity="error",
                )
                print(pe.format())
                raise TransformationError(pe.problem, tip=pe.fix, pipeline_error=pe) from exc

            try:
                transformed_lf = action_func(transformed_lf, dict(rule))
                frames.append(transformed_lf)
            except pl.exceptions.ColumnNotFoundError as exc:
                problem, number = step_at_fault([lf], frames, wrangling_rules, step_idx, exc, lambda some: self.run(lf, some))
                pe = PipelineError(
                    component="DataWrangler",
                    problem=problem,
                    location=f"wrangling step {number}" if number else "wrangling",
                    fix="Verify the column name in the action spec matches the data schema exactly.",
                    who="data_analysis_recipe_author",
                    category="wrangling",
                    surface="plot_overlay",
                    severity="error",
                    evidence={"polars_error": str(exc)},
                )
                print(pe.format())
                raise TransformationError(pe.problem, tip=pe.fix, pipeline_error=pe) from exc
            except Exception as exc:
                problem, number = step_at_fault([lf], frames, wrangling_rules, step_idx, exc, lambda some: self.run(lf, some))
                pe = PipelineError(
                    component="DataWrangler",
                    problem=problem,
                    location=f"wrangling step {number}" if number else "wrangling",
                    # an action that refuses its step says the way out in its `tip`: kept (an unexpected error has none; nor is it kept for another step)
                    fix=(getattr(exc, "tip", None) if number == step_idx else None) or "Review the action parameters and the data state at this step.",
                    who="data_analysis_recipe_author",
                    category="wrangling",
                    surface="plot_overlay",
                    severity="error",
                    evidence={"error_type": type(exc).__name__, "error_detail": str(exc)[:200]},
                )
                print(pe.format())
                raise TransformationError(pe.problem, tip=pe.fix, pipeline_error=pe) from exc

        return transformed_lf

    def wrangle(self, dataframe: pl.DataFrame, wrangling_rules: List[Dict[str, Any]]) -> pl.DataFrame:
        """
        Convenience wrapper bridging Eager DataFrames to Lazy execution.
        """
        lf = dataframe.lazy()
        result_lf = self.run(lf, wrangling_rules)
        return result_lf.collect()


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(
        description="Manual execution hook for testing.")
    parser.add_argument("--test", action="store_true", help="Run in test mode")
    args = parser.parse_args()
    if args.test:
        print(f"Executing {__file__} in test mode.")
