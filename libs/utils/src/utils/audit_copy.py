# engine: python-polars (refuses a drop of a join key; it reads the name of the Polars drop action through utils.action_names and spells it only in text)
"""The audit copy of a recipe, in memory: a copy that only ADDS audit steps, each a plain step at the end of the `steps` of its tier (ONE form, D-1280: the same as the audit
recipe the export writes).

Two recipes (D-0102, D-0143): the `original_recipe` (what HOME opens; never changed by anything here) and the `audit_recipe` (a deep copy that
carries the steps of the audit). The FORM of the copy (D-1280): in each tier of a table, a join or a plot the recipe's own steps are never touched and the audit steps are
added after them in the same list `steps`; the engine runs `steps` as written (`utils.recipe_tiers.step_list`). An audit step is
the operation (`action` and its arguments) plus `id: audit_<8 hex>_<k>` (the mark that tells it from the recipe's own steps) and `comment: "<reason>"` (D-0790, D-0321). The audit may take its own
steps out again, any of them (D-0314: one undo control, "Remove step"); an original step can never be removed. "The copy minus its audit steps equals
the original, otherwise it blocks" (ADR-105 point 6, D-0040; `integrity_errors`).

Input and output: the RESOLVED recipe, a dictionary (the loader has merged every `!include`). Pure Python: no file, no data frame, no Shiny, no
other library of this repository except `utils.recipe_tiers` (the one reading of where the tiers and the audit lists are) and `utils.action_names`.
No function changes its argument except `add_step` and `remove_step`, which change the audit copy they are given and never anything else; a call that is
refused changes nothing, not even the counter.

HOW THE NUMBER `k` IS GIVEN (D-0321: "the number at the end of an audit step id counts the order in which the steps were created in that audit"). The
copy is an `AuditCopy`: the recipe dictionary (`.recipe`, what is keyed, checked, run and some day written to a file) and, beside it and outside it, the
audit's two facts: `audit_id` (the 8 hex characters of every id of this audit) and `created` (how many steps this audit ever created). `add_step` adds 1 to
`created` and writes `audit_<audit_id>_<created>`; `remove_step` never lowers it. So the number of a removed step is never given again inside one audit,
and the dictionary stays exactly the recipe (add then remove gives back the dictionary as it was). WHY not "the highest number now present plus 1": that
gives the number of a removed last step again. PROVISIONAL: where `created` and `audit_id` are kept when the audit is written to a file and read again is
the audit record's job (D-0333; not built here): until then they live in the `AuditCopy` object only.

WHAT AN AUDIT STEP MAY NOT BE (D-0322, D-0297): its action is one of `AUDIT_ACTIONS` (a filter, a column drop; a removal by key is the filter on the key column), and a
`polars_drop` never names a column that a join step later reads as a key, BY PLACE (D-0358, D-0297: where no later join reads it, as in a plot's own steps, the drop is allowed):
ONE rule, `utils.key_drop`, asked by `add_step` and by `integrity_errors`. `integrity_errors` also names an audit step written where no tier reads it (a tier 3 of a table or a
join, a tier 1 or tier 2 of a plot). The engine asks `integrity_errors` of every audit copy before it builds from it (`orchestrator.refuse_an_unsound_audit_form`).

PLACE (PROVISIONAL, the builder's form): a place is the id of a node of `utils.recipe_graph`, written `T1:<table>`, `T2:<table>` or
`T3:<plot>`. `<table>` is a schema or a join id (`T1`, `T2`), `<plot>` a plot id (`T3`). The same text names a tier in `all_audit_steps`.

Tiers that the copy creates: a table with no `tier2` (or a plot with no `tier3`) gets `tier2: {steps: [<the audit step>]}` when the first audit step is
added; the engine of a tier is NOT written, so the effective one stays (the tier's own `data_engine`, else the recipe's). A tier that holds nothing but
an empty `steps` is, for the integrity check, the same as an ABSENT tier (the engine runs nothing for either): so the copy minus its
audit steps equals the original even when the audit created the tier. When the last audit step of such a tier is removed, the tier goes again only if the ORIGINAL
did not write it there (`AuditCopy.original` says): add then remove gives back exactly the copy as it was.

PROVISIONAL, not decided and not built here: where the copy is written to a file, the date and initials of a step, the log of added and removed steps, the key
under `info` that names the original.

Consumed by: libs/utils/src/utils/table_keys.py (the audit parts of the keys), app/modules/audit_run.py (the run of a copy), libs/utils/tests/test_audit_copy.py.
If deleted: no audit copy can be made, checked or keyed.

# @deps
# provides: function:start_audit, function:add_step, function:remove_step, function:all_audit_steps, function:with_audit_steps, function:integrity_errors, function:live_steps, function:is_audit_id, function:audit_operation, function:parse_place, class:AuditCopy, class:AuditStep, class:AuditCopyError
# consumes: libs/utils/src/utils/key_drop.py (DropGate: a key column cannot be dropped where a join later reads it, D-0358, D-0297; `plans`: the engine's plan book of the original), libs/utils/src/utils/plan_book.py (PlanBook), libs/utils/src/utils/recipe_tiers.py (AUDIT_ID, is_audit_step, collection_bodies, collection_body, plot_entries, plot_entry, plot_targets, without_audit_steps, audit_step_places, old_form_places, TWO_LIST_REMOVED), libs/utils/src/utils/action_names.py (AUDIT_ACTIONS)
# consumed_by: libs/utils/src/utils/table_keys.py, app/modules/audit_run.py, libs/utils/tests/test_audit_copy.py, app/tests/test_audit_keys.py, app/tests/test_audit_run.py
# doc: .claude/knowledge/architecture_decisions.md#adr-101, .claude/knowledge/architecture_decisions.md#adr-105, .claude/design/home_audit_steps.md, .claude/design/recipe_format_spec.md (DEC18)
# @end_deps
"""
import copy
import re
import secrets
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Tuple

from utils import action_names, key_drop, recipe_tiers
from utils.action_names import AUDIT_ACTIONS
from utils.plan_book import PlanBook

# The keys of an audit step that are not part of its operation: the id and the reason, which is the step's `comment` (a note changes no data).
NON_OPERATION_KEYS = ("id", "comment")

_AUDIT_HEX = re.compile(r"^[0-9a-f]{8}$")
_TIER_OF_KIND = {"T1": "tier1", "T2": "tier2", "T3": "tier3"}
# A tier the copy may create and take away again; the tier 1 of a table is required by the format, so it is never removed.
_REMOVABLE_TIERS = ("tier2", "tier3")


class AuditCopyError(ValueError):
    """An audit-copy operation that cannot be done; the message says why in plain words and the copy is left as it was."""


@dataclass(frozen=True)
class AuditStep:
    """One audit step of a copy: the place of its list (`T1:<table>`, `T2:<table>`, `T3:<plot>`), its id and the step as written."""
    place: str
    step_id: str
    step: dict


@dataclass
class AuditCopy:
    """The audit copy of one original recipe, with the two facts of the audit that are not in the recipe (see the module text).

    recipe: the copy, a resolved dictionary: what is keyed, checked, run and written. original: a deep copy of the recipe the audit started from (it says
    which tiers the original wrote). audit_id: the 8 hex characters of every id. created: how many steps this audit ever created; it only goes up."""
    original: dict
    recipe: dict
    audit_id: str
    created: int = 0


def is_audit_id(value: Any) -> bool:
    """True for a text of the form `audit_<8 hex>_<k>`."""
    return isinstance(value, str) and bool(recipe_tiers.AUDIT_ID.match(value))


def audit_operation(step: dict) -> dict:
    """The operation an audit step stands for: the step without its id and its reason (its `comment`; ADR-101 point 2: "without reasons, dates or initials")."""
    return {k: v for k, v in step.items() if k not in NON_OPERATION_KEYS}


def parse_place(place: Any) -> Tuple[str, str]:
    """(`tier1`, `tier2` or `tier3`, the table or plot id) of a place such as `T2:J`; raises `AuditCopyError` for any other text."""
    kind, _, name = place.partition(":") if isinstance(place, str) else ("", "", "")
    if kind not in _TIER_OF_KIND or not name:
        raise AuditCopyError(f"{place!r} is not a place of the recipe: write T1:<table>, T2:<table> or T3:<plot> (for example T2:my_join).")
    return _TIER_OF_KIND[kind], name


def start_audit(original_recipe: dict, audit_id: Optional[str] = None) -> AuditCopy:
    """Begin an audit: a deep copy of the original, a deep copy of the original kept to compare with, an id of 8 hex characters (given, else drawn at random:
    it is a label that tells one audit from another and is in no key) and a counter at 0. The original is never changed."""
    if audit_id is None:
        audit_id = secrets.token_hex(4)
    if not isinstance(audit_id, str) or not _AUDIT_HEX.match(audit_id):
        raise AuditCopyError(f"{audit_id!r} is not an audit identifier: write 8 characters of 0-9 a-f.")
    return AuditCopy(copy.deepcopy(original_recipe), copy.deepcopy(original_recipe), audit_id, 0)


# ---------------------------------------------------------------------------------------------------------------------
# Where the lists are
# ---------------------------------------------------------------------------------------------------------------------


def _holders(recipe: dict) -> List[Tuple[str, str, str, dict]]:
    """(place, tier key, owner id, owner body) for every tier the audit may write to: the tier 1 and tier 2 of each table and join, then the
    tier 3 of each plot, each kind in the order of the recipe. The body is the table, join or plot entry itself (the live dictionary)."""
    found: List[Tuple[str, str, str, dict]] = []
    bodies = recipe_tiers.collection_bodies(recipe)
    for tier in ("tier1", "tier2"):
        for name, body in bodies.items():
            if isinstance(body, dict):
                found.append((f"T{tier[-1]}:{name}", tier, name, body))
    for name, entry in recipe_tiers.plot_entries(recipe).items():
        found.append((f"T3:{name}", "tier3", name, entry))
    return found


def _list_in(body: dict, tier: str, key: str) -> Optional[list]:
    held = body.get(tier)
    found = held.get(key) if isinstance(held, dict) else None
    return found if isinstance(found, list) else None


def live_steps(body: dict, tier: str) -> Optional[list]:
    """The LIVE list `steps` of a tier (not a copy), or None when the tier is not written as a mapping with a list."""
    return _list_in(body, tier, "steps")


def all_audit_steps(audit_recipe: dict) -> List[AuditStep]:
    """Every audit step of the copy with its place, in a fixed order: the tier 1 steps, then the tier 2 steps (tables and joins in the order of the
    recipe), then the tier 3 steps (plots in the order of the recipe); inside a tier, in list order. An audit step is a step that carries an audit id
    (`recipe_tiers.is_audit_step`): a step with no audit id is the recipe's own step, never listed here."""
    found: List[AuditStep] = []
    for place, tier, _, body in _holders(audit_recipe):
        for step in recipe_tiers.audit_steps_of(body, tier):
            found.append(AuditStep(place, step["id"], step))
    return found


# ---------------------------------------------------------------------------------------------------------------------
# Add and remove
# ---------------------------------------------------------------------------------------------------------------------


def _target(audit_recipe: dict, place: str) -> Tuple[str, str, dict]:
    """(tier key, owner id, owner body) of a place, or an `AuditCopyError` that says what the recipe lacks."""
    tier, name = parse_place(place)
    if tier == "tier3":
        body = recipe_tiers.plot_entry(audit_recipe, name)
        if not isinstance(body, dict):
            raise AuditCopyError(f"The recipe has no plot '{name}', so there is no {place} to add a step to.")
        return tier, name, body
    if name == recipe_tiers.METADATA_SCHEMA:
        raise AuditCopyError(recipe_tiers.METADATA_NOT_A_PLACE)                # D-0632
    body = recipe_tiers.collection_body(audit_recipe, name)
    if not isinstance(body, dict):
        raise AuditCopyError(f"The recipe has no table or join '{name}', so there is no {place} to add a step to.")
    if tier == "tier2" and name not in recipe_tiers.plot_targets(audit_recipe):
        raise AuditCopyError(f"No plot reads '{name}', so its tier 2 is applied nowhere and a step added to {place} would be skipped. "
                             f"Add the step to the tier 1 of '{name}', or to the tier 2 of a table that a plot reads.")
    held = body.get(tier)
    if held is not None and (not isinstance(held, dict) or _list_in(body, tier, "steps") is None):
        raise AuditCopyError(f"The {tier} of '{name}' is not written as a mapping with a list of steps, so no step can be added to {place}.")
    return tier, name, body


def _append(body: dict, tier: str, written: dict) -> None:
    if tier not in body:
        body[tier] = {"steps": []}
    body[tier]["steps"].append(written)


def _refuse_if_not_allowed(step: Any, recipe: dict, place: str, plans: Optional[PlanBook] = None) -> None:
    if not isinstance(step, dict) or not isinstance(step.get("action"), str):
        raise AuditCopyError("A step is a mapping with an action (for example {action: modif_filter, column: ..., op: ..., value: ..., na: ...}).")
    if step["action"] not in AUDIT_ACTIONS:
        raise AuditCopyError(f"An audit step is a filter, a column drop or a removal by key: {', '.join(AUDIT_ACTIONS)}. '{step['action']}' is not one of them.")
    problem = _key_drop(step, recipe, place, plans=plans)
    if problem:
        raise AuditCopyError(problem)


def _key_drop(step: Any, recipe: dict, place: str, gate: Optional[key_drop.DropGate] = None, plans: Optional[PlanBook] = None) -> Optional[str]:
    """The plain sentence when the step drops a key column AT THIS PLACE (D-0358, D-0297), or a column the app cannot follow to the end (D-0460: red, not written), else None: ONE rule,
    `utils.key_drop`. A caller that asks several times on one recipe passes the same `gate`; `plans` is the engine's plan book of the ORIGINAL recipe (the caller that has the engine gives it; without it the rule reads the names the recipe declares)."""
    if isinstance(step, dict) and step.get("action") == action_names.DROP:
        return (gate or key_drop.DropGate(recipe, plans)).problem(place, step.get("columns"))
    return None


def require_reason(reason: Any) -> None:
    """The one rule that an audit step has a reason: a text that is not empty and not only spaces (the audit gatekeeper). Raises `AuditCopyError`."""
    if not isinstance(reason, str) or not reason.strip():
        raise AuditCopyError("An audit step needs its reason: a text that is not empty.")


def add_step(audit: AuditCopy, place: str, step: dict, comment: str, plans: Optional[PlanBook] = None) -> str:
    """Write ONE audit step as a plain step at the end of the `steps` of `place`, after the ones already there, and return its id (changes the copy; a refused call changes nothing).

    `step` is the operation: `action` (one of `AUDIT_ACTIONS`) and its arguments, without `id` or `comment` (the copy writes the id and takes the reason
    from `comment`, the argument, and writes it as the step's `comment`). `comment` is the reason, a text that is not empty. The id is `audit_<audit_id>_<created + 1>`: see the module text for what the number counts.

    `plans`: the engine's plan book of the ORIGINAL recipe (`app/modules/plan_composer.py`), for the rule of a key drop (`utils.key_drop`); without it the rule reads only the
    names the recipe declares: a column behind a step it cannot read is then refused as not followed, and a key behind such a step is named as a key only by the run of the copy, which composes the engine's plan."""
    tier, _, body = _target(audit.recipe, place)
    _refuse_if_not_allowed(step, audit.recipe, place, plans)
    given = [k for k in ("id", "comment") if k in step]
    if given:
        raise AuditCopyError(f"The step already holds {', '.join(given)}; the copy writes the id, and the reason is the argument comment.")
    stale = [k for k in (recipe_tiers.OLD_AUDIT_LIST, recipe_tiers.OLD_AUDIT_REASON) if k in step]
    if stale:
        raise AuditCopyError(f"The step holds {', '.join(stale)}. {recipe_tiers.TWO_LIST_REMOVED}")
    require_reason(comment)
    written = copy.deepcopy(step)
    written["id"] = f"audit_{audit.audit_id}_{audit.created + 1}"
    written["comment"] = comment
    _append(body, tier, written)
    audit.created += 1
    return written["id"]


def with_audit_steps(original_recipe: dict, steps: Iterable[AuditStep]) -> dict:
    """The original plus these audit steps AS THEY ARE WRITTEN (their ids and reasons kept), each after the ones before it in its tier: a deep copy.
    For a caller that needs to rebuild part of a copy (the run names the step that cannot be applied by trying them one after the other)."""
    rebuilt = copy.deepcopy(original_recipe)
    for found in steps:
        tier, _, body = _target(rebuilt, found.place)
        _append(body, tier, copy.deepcopy(found.step))
    return rebuilt


def remove_step(audit: AuditCopy, step_id: str) -> None:
    """Take one audit step out of the copy, whichever it is (the one undo control, D-0314; changes the copy). An id that is not an audit id, or that no audit step has,
    is refused: an original step can never be removed. The counter does not go down.

    A tier that then holds nothing but an empty `steps` goes too when the ORIGINAL did not write it at that place (the add created it):
    so an add followed by a remove gives back exactly the dictionary the copy was before the add. The tier 1 of a table is never removed."""
    if not is_audit_id(step_id):
        raise AuditCopyError(f"{step_id!r} is not an audit id: only the audit steps of the copy can be removed, never a step of the original recipe.")
    written_by_original = {place for place, tier, _, body in _holders(audit.original) if tier in body}
    for place, tier, _, body in _holders(audit.recipe):
        listed = live_steps(body, tier)
        for index, step in enumerate(listed or []):
            if isinstance(step, dict) and step.get("id") == step_id:
                del listed[index]
                if tier in _REMOVABLE_TIERS and body[tier] == {"steps": []} and place not in written_by_original:
                    del body[tier]
                return
    raise AuditCopyError(f"No audit step of the copy has the id {step_id}, so nothing was removed.")


# ---------------------------------------------------------------------------------------------------------------------
# Integrity: the copy minus its audit steps equals the original
# ---------------------------------------------------------------------------------------------------------------------


def _without_empty_optional_tiers(recipe: dict) -> dict:
    """A copy of the recipe without an empty tier2 or tier3 (`{steps: []}` and nothing else): for the engine it is the same as none."""
    normal = copy.deepcopy(recipe)
    for _, tier, _, body in _holders(normal):
        if tier in _REMOVABLE_TIERS and body.get(tier) == {"steps": []}:
            del body[tier]
    return normal


def _short(value: Any, width: int = 60) -> str:
    text = repr(value)
    return text if len(text) <= width else text[:width - 3] + "..."


def _differences(original: Any, other: Any, path: str) -> List[str]:
    """Plain sentences about what differs between the original and the copy without its audit steps, `path` being where in the recipe."""
    here = path or "the recipe"
    if isinstance(original, dict) and isinstance(other, dict):
        found: List[str] = []
        for key in original:
            if key not in other:
                found.append(f"{path + '.' if path else ''}{key} was removed from the copy (the audit only adds steps).")
        for key in other:
            if key not in original:
                found.append(f"{path + '.' if path else ''}{key} was added to the copy outside the audit steps.")
        for key in original:
            if key in other:
                found.extend(_differences(original[key], other[key], f"{path + '.' if path else ''}{key}"))
        return found
    if isinstance(original, list) and isinstance(other, list) and path.endswith(".steps"):
        if original == other:
            return []
        if len(other) < len(original):
            return [f"An original step was removed from {here} ({len(original)} steps in the original, {len(other)} in the copy)."]
        if len(other) > len(original):
            return [f"A step that is not an audit step was added to {here} ({len(original)} steps in the original, {len(other)} in the copy)."]
        if sorted(map(repr, original)) == sorted(map(repr, other)):
            return [f"The original steps of {here} were reordered."]
        return [f"Original step {i} of {here} was changed (original {_short(a)}, copy {_short(b)})."
                for i, (a, b) in enumerate(zip(original, other), start=1) if a != b]
    if isinstance(original, list) and isinstance(other, list):
        if original == other:
            return []
        if len(original) != len(other):
            return [f"{here} was changed in the copy ({len(original)} entries in the original, {len(other)} in the copy)."]
        found = []
        for i, (a, b) in enumerate(zip(original, other)):
            found.extend(_differences(a, b, f"{path}[{i}]"))
        return found
    if original != other:
        return [f"{here} was changed in the copy (original {_short(original)}, copy {_short(other)})."]
    return []


def _unread_audit_steps(recipe: dict) -> List[Tuple[str, str]]:
    """(path, what it is) for every audit step written where the engine reads no such tier: a tier 3 of a table or a join, a tier 1 or tier 2 of a plot."""
    found: List[Tuple[str, str]] = []
    for name, body in recipe_tiers.collection_bodies(recipe).items():
        if recipe_tiers.audit_steps_of(body, "tier3"):
            found.append((f"{name}.tier3", "a table or a join has no tier 3"))
    for name, entry in recipe_tiers.plot_entries(recipe).items():
        for tier in ("tier1", "tier2"):
            if recipe_tiers.audit_steps_of(entry, tier):
                found.append((f"plot {name}.{tier}", "a plot has a tier 3 only"))
    return found


def integrity_errors(audit_recipe: dict, original_recipe: dict, plans: Optional[PlanBook] = None) -> List[str]:
    """Plain sentences about what makes the copy different from the original other than by audit steps; empty when the copy is sound.

    "The copy minus its audit steps must equal the original, otherwise it blocks" (ADR-105 point 6). Checks: neither recipe holds a key of the removed two-list form
    (`audit_steps`, `audit_comment`: refused with the new form named, D-1280); the original holds no audit step; the audit ids are not used twice; every audit step (a step with an
    audit id) has a reason (its `comment`, a text that is not empty) and an action that an audit may use, and drops no key column a join reads; no audit step stands where no tier
    reads it; and the copy without its audit steps equals the original (an original step changed, removed, reordered or added; a key changed, added or removed anywhere else).
    `plans`: the engine's plan book of the ORIGINAL recipe, for the rule of a key drop (see `add_step`)."""
    errors: List[str] = []
    gate: Optional[key_drop.DropGate] = None                 # built when the first audit step that drops a column needs it
    for which, recipe in (("original", original_recipe), ("audit copy", audit_recipe)):
        for where in recipe_tiers.old_form_places(recipe):
            errors.append(f"The {which} holds {recipe_tiers.OLD_AUDIT_LIST} at {where}. {recipe_tiers.TWO_LIST_REMOVED}")
    for where in recipe_tiers.audit_step_places(original_recipe):
        errors.append(f"The original recipe already holds audit steps (steps with an audit id) at {where}: it is not an original recipe.")
    seen: Dict[str, str] = {}
    for place, tier, owner, body in _holders(audit_recipe):
        held = live_steps(body, tier) or []
        audit_here = [(number, step) for number, step in enumerate(held, start=1) if recipe_tiers.is_audit_step(step)]
        if owner == recipe_tiers.METADATA_SCHEMA and tier != "tier3" and audit_here:
            errors.append(f"The audit steps of {place}: {recipe_tiers.METADATA_NOT_A_PLACE}")
            continue
        for number, step in audit_here:
            step_id = step["id"]
            where = f"step {number} of {place} ({step_id})"
            if step_id in seen:
                errors.append(f"The id {step_id} is used twice ({seen[step_id]} and {place}).")
            else:
                seen[step_id] = place
            reason = step.get("comment")
            if not isinstance(reason, str) or not reason.strip():
                errors.append(f"The audit {where} has no reason: comment is a text that is not empty.")
            if step.get("action") not in AUDIT_ACTIONS:
                errors.append(f"The audit {where} is '{step.get('action')}'; an audit step is one of {', '.join(AUDIT_ACTIONS)}.")
            if step.get("action") == action_names.DROP:
                gate = gate or key_drop.DropGate(audit_recipe, plans)
            problem = _key_drop(step, audit_recipe, place, gate)
            if problem:
                errors.append(f"The audit {where}: {problem}")
    for place, tier, owner, body in _holders(audit_recipe):
        for step in recipe_tiers.audit_before_own(body, tier):
            errors.append(f"The audit step {step.get('id')} of {place} stands before one of the recipe's own steps; an audit step stands after every one of them (D-1294).")
    for place, kind in _unread_audit_steps(audit_recipe):
        errors.append(f"An audit step is written at {place}, where no tier reads it ({kind}): nothing would run it.")
    errors.extend(_differences(_without_empty_optional_tiers(original_recipe),
                               _without_empty_optional_tiers(recipe_tiers.without_audit_steps(audit_recipe)), ""))
    return errors
