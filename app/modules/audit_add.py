"""ADDING a tried audit step to the audit pipeline, ONE PLACE AT A TIME: the pure rules of the audit entry (no Shiny, no file, no engine; the screen is `app/handlers/trial_handlers.py`).

The model (ledger D-0778 to D-0783, D-0790, D-0815, D-0817; replaces D-0669 "all places at once" and the separate tick of D-0670): a step is tried first (`audit_try.py`). The user types ONE reason for
the decision, looks at the table at a place and presses "Confirm and add" at THAT place: one act that records "User verified" (the moment of the click, D-0815, and the initials typed once, D-0677)
and writes the step at that place. The other places stay pending and unchanged until the user confirms them one by one; the trial of the remaining places is recomputed after each Add. A counter says
at how many places the decision is written and names the pending ones; the export lists, for each decision, the places written and not written.

What each node written this way records (PROVISIONAL names): `user_verified` (True), `verified_at`, `verified_by` (initials, "" = not recorded), `decision_places` (every place the decision was tried at:
what makes "not written" known after the trial is gone), `rows_before`/`rows_after`/`columns_before`/`columns_after` (the effect the user saw at that place when confirming). The keys of the audit copy do
not read these fields (`audit_places.nodes_signature`: id, place, kind, parameters).

PROVISIONAL (the builder's words and choices; the owner reads them): every sentence below; the labels "Confirm and add" and "User verified"; the field names above; that the reason is locked once the
first place of the decision is written (the same comment at every place); that nothing records WHO beyond typed initials (the app has no user identity, D-0677).

Consumed by: app/handlers/trial_handlers.py, app/handlers/audit_stack.py (the card), app/modules/audit_places.py (the export's records), app/handlers/export_handlers.py. If deleted: HOME's Audit mode cannot add a tried step.

# @deps
# provides: constant:ADD_ADVICE, function:decisions (S7: places set aside, rows measured again), constant:ADD_LABEL, constant:REASON_LABEL, function:can_add, function:reason_tags, constant:TAGS_LEAD, function:stamp_added, function:added_notice, function:verified_card_line, function:coverage_sentences, function:decisions, function:counter_line, function:written_places, function:pending_places, function:leave_question, function:several_places_line, function:note_line, constant:NOTE_LABEL, function:removal_notice, function:decision_ids
# consumes: nothing (pure)
# consumed_by: app/handlers/trial_handlers.py, app/handlers/audit_stack.py, app/modules/audit_places.py, app/handlers/export_handlers.py, app/tests/test_audit_add.py
# doc: .claude/design/spaces/HOME.md sections 2 to 14, .claude/rules/ui_implementation_contract.md#the-audit-gatekeeper, .claude/knowledge/decision_ledger.md (D-0778 to D-0783, D-0790)
# @end_deps
"""

from __future__ import annotations

import re
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from app.modules.button_words import ADD_LABEL

ADD_ADVICE = ("The audit is for small changes that make plots ready for publication, not for exploring data. "
              "Advice: add and check one step at a time.")      # D-0094; PROVISIONAL words; advice only, nothing is blocked
RECIPE_STAYS = "The recipe and its criteria stay as written."       # D-1995; PROVISIONAL words
REASON_LABEL = "Reason for this step (required, one for all places)"   # PROVISIONAL
REASON_PLACEHOLDER = "Why is this step needed?"          # PROVISIONAL
TAGS_LEAD = "Tags used in the reasons of this session:"      # PROVISIONAL
# a tag as a person writes it: # at the start of a word, at least one letter in it ("sample #3" is a number, not a tag)
_TAG = re.compile(r"(?<![\w#&/])#(?=[\w-]*[^\W\d_])[\w-]+")
REASON_NEEDED_LINE = "Write a reason to add this step. A step is never added without one."                                                                                 # PROVISIONAL
VERIFIED_TEXT = "User verified"                           # D-0670: her word
NOT_MARKED = "not marked as verified"                    # a step of an older session file; PROVISIONAL
ADD_HELP = "Confirm that you looked at the table at this place and add the step there with the reason above. The reason is saved as a comment of the step in the audit recipe."   # PROVISIONAL
INITIALS_LABEL = "Your initials (typed once, not checked)"                                  # D-0677; PROVISIONAL
NOTE_LABEL = "Note for this place (optional)"                                                 # D-0782 point 1; PROVISIONAL
NOTE_PLACEHOLDER = "Something to remember about this table (the reason above is kept for every place)"   # PROVISIONAL
NOTE_FIELD = "place_note"                                                                      # the key of a node that holds it; PROVISIONAL name


def can_add(reason: Any) -> Tuple[bool, str]:
    """(True, "") when the reason is not empty or only spaces, else (False, one plain line that says why the button is disabled). The one rule of the gatekeeper at Add (a step without a reason is never
    written, see the audit gatekeeper in `.claude/rules/ui_implementation_contract.md`)."""
    if str(reason or "").strip():
        return True, ""
    return False, REASON_NEEDED_LINE


def _places_word(total: int) -> str:
    return "place" if total == 1 else "places"


def decision_ids(nodes: Iterable[Mapping[str, Any]]) -> Tuple[str, ...]:
    """The distinct decision ids of the nodes, in order."""
    return tuple(dict.fromkeys(str(n.get("id")) for n in nodes))


def written_places(applied: Iterable[Mapping[str, Any]], ids: Iterable[str]) -> Tuple[str, ...]:
    """The places where at least one node of these decisions is already applied, in the order written."""
    wanted = set(ids)
    return tuple(dict.fromkeys(str(n.get("place")) for n in applied if str(n.get("id")) in wanted and n.get("place")))


def pending_places(intended: Sequence[str], applied: Iterable[Mapping[str, Any]], ids: Iterable[str]) -> Tuple[str, ...]:
    """The intended places of a decision where nothing is written yet (derived from the applied list: there is no second store of what is pending)."""
    done = set(written_places(applied, ids))
    return tuple(p for p in dict.fromkeys(intended) if p not in done)


def counter_line(title: str, written: int, total: int, pending_names: Sequence[str]) -> str:
    """The counter that is always visible while a decision is open: "Step '<title>': written at 2 of 4 places. Still pending: A, B. Nothing is written at a pending place." PROVISIONAL words
    (the study's: panel-user). A decision of ONE place that is not written yet says so in one sentence."""
    if total == 1 and written == 0 and len(pending_names) == 1:
        return f"Step '{title}' is not added yet. It would be written at {pending_names[0]}."
    head = f"Step '{title}': written at {written} of {total} {_places_word(total)}."
    if not pending_names:
        return head
    return f"{head} Still pending: {', '.join(pending_names)}. Nothing is written at a pending place."


def leave_question(n_pending: int) -> str:
    """The one question when the user leaves a decision that has pending places (D-0782 point 4): asked once. PROVISIONAL words."""
    return f"{n_pending} {_places_word(n_pending)} {'has' if n_pending == 1 else 'have'} no step. Leave {'it' if n_pending == 1 else 'them'} out?"


def note_line(node: Mapping[str, Any]) -> Optional[str]:
    """The line of a step card for the optional note of its place (D-0782 point 1), None when there is none. PROVISIONAL words."""
    note = str(node.get(NOTE_FIELD) or "").strip()
    return f"Note at this place: {note}" if note else None


def stamp_added(nodes: Iterable[dict], verified_at: str, who: str = "", intended: Sequence[str] = (), effects: Optional[Mapping[str, Any]] = None, note: str = "") -> List[dict]:
    """Copies of the nodes written at a place by "Confirm and add": each with `user_verified` True, `verified_at` (the moment of the click, D-0815), `verified_by` (the initials typed, "" = not
    recorded, D-0677), `decision_places` (every place the decision was tried at), and, when `effects` (`{place: PlaceEffect}`, duck-typed) holds the place, the rows and columns before and after that the
    user saw there, and `place_note` when the user wrote an optional note for this place (D-0782 point 1; the reason stays the one reason of the decision; a note changes no data and is in no key). The arguments are not changed.
    Nothing else of a node is touched."""
    out: List[dict] = []
    for node in nodes:
        place = str(node.get("place") or "")
        stamped = {k: v for k, v in node.items() if k not in ("user_verified", "verified_at", "verified_by", "decision_places", "rows_before", "rows_after", "columns_before", "columns_after", NOTE_FIELD)}
        stamped["user_verified"] = True
        stamped["verified_at"] = str(verified_at)
        stamped["verified_by"] = str(who or "").strip()
        stamped["decision_places"] = list(dict.fromkeys(intended)) or ([place] if place else [])
        if str(note or "").strip():
            stamped[NOTE_FIELD] = str(note).strip()
        effect = (effects or {}).get(place)
        if effect is not None:
            stamped["rows_before"], stamped["rows_after"] = int(effect.rows_before), int(effect.rows_after)
            stamped["columns_before"], stamped["columns_after"] = int(effect.columns_before), int(effect.columns_after)
        out.append(stamped)
    return out


def added_notice(place_name: str, written: int, total: int) -> str:
    """The one notice after Confirm and add: "Step added to the audit pipeline at <place>. Written at 1 of 3 places." PROVISIONAL words."""
    return f"Step added to the audit pipeline at {place_name}. Written at {written} of {total} {_places_word(total)}."


def jump_notice(added_text: str, plot_name: Optional[str], before: Optional[str], after: Optional[str]) -> Optional[str]:
    """The one line after a step for ONE plot moved the page to the place that step made (D-1514, D-1612, item 307; PROVISIONAL words): the notice of the add, then why the page moved.
    None when nothing moved (the place shown is the same, or no place was reached), so a step for every plot, or a jump that did not happen, says nothing more."""
    if after is None or after == before:
        return None
    named = f" ({plot_name})" if plot_name else ""
    return f"{added_text} Now showing the place of this plot{named}."


def verified_card_line(node: Mapping[str, Any]) -> Optional[str]:
    """The line of a step card in the right panel: "User verified, <time> (<initials>)" for a step that carries the mark, "not marked as verified" for an older step whose mark is False, None for a step of the
    old way (it says nothing about it)."""
    if "user_verified" not in node:
        return None
    if not node.get("user_verified"):
        return NOT_MARKED
    when = str(node.get("verified_at") or "").replace("T", " ")[:16]
    who = str(node.get("verified_by") or "").strip()
    tail = ", ".join(x for x in (when, who) if x)
    return f"{VERIFIED_TEXT} ({tail})" if tail else VERIFIED_TEXT


def _decision_title(record: Mapping[str, Any]) -> str:
    params = record.get("params") or {}
    detail = "; ".join(f"{k}={v}" for k, v in params.items() if k in ("column", "op", "value"))
    return f"{record.get('action', 'step')} ({detail})" if detail else str(record.get("action", "step"))


def decisions(records: Sequence[Mapping[str, Any]], name_of: Optional[Callable[[str], str]] = None, set_aside: Iterable[Tuple[str, str]] = ()) -> List[Dict[str, Any]]:
    """One entry for each decision (the records that share an id), in the order the steps were added, for the export and the card.

    Each entry: `id`, `title`, `intended` (every place the decision was tried at: the union of the `decision_places` of its records, else the places written), `written` (the places that still hold the
    step), `not_written` (intended minus written: a place the user left out or removed), `partial` (not_written is not empty), `rows` (`{place: (before, after)}` for the places where the user saw them),
    `verified` (`{place: (time, who)}`). A record of the old way (no `decision_places`) is intended at the places written only: it is never called partial. `name_of(place)` words a place (default: the id).

    S7: `set_aside` are the (decision id, place) of steps that are written and SET ASIDE after a metadata update (not applied, `metadata_update`; their records may be among `records`): such a
    place is listed in `set_aside`, not in `written` or `not_written`, and makes the decision `partial` (it is not applied there). `rows` are the rows measured again after the last metadata update when there are any (`remeasured`), else the
    rows the user saw when adding."""
    word = name_of or (lambda p: p)
    aside: Dict[str, List[str]] = {}
    for gid, place in set_aside:
        aside.setdefault(str(gid), []).append(str(place))
    groups: Dict[str, List[Mapping[str, Any]]] = {}
    for record in records:
        groups.setdefault(str(record.get("id")), []).append(record)
    out: List[Dict[str, Any]] = []
    for gid, group in groups.items():
        written = list(dict.fromkeys(str(r.get("place")) for r in group if r.get("place") and str(r.get("place")) not in aside.get(gid, [])))
        intended: List[str] = []
        for r in group:
            for p in (r.get("decision_places") or []):
                if p not in intended:
                    intended.append(str(p))
        for p in written:
            if p not in intended:
                intended.append(p)
        for p in aside.get(gid, []):
            if p not in intended:
                intended.append(p)
        set_aside_here = [p for p in intended if p in aside.get(gid, [])]
        not_written = [p for p in intended if p not in written and p not in set_aside_here]
        rows = {str(r.get("place")): _rows_of(r) for r in group if _rows_of(r)[0] is not None}
        verified = {str(r.get("place")): (str(r.get("verified_at") or ""), str(r.get("verified_by") or "")) for r in group if r.get("user_verified")}
        out.append({"id": gid, "title": _decision_title(group[0]), "reason": str(group[0].get("reason") or ""), "intended": intended, "written": written, "not_written": not_written,
                    "set_aside": set_aside_here, "partial": bool(not_written or set_aside_here), "rows": rows, "verified": verified, "words": {p: word(p) for p in intended}})
    return out


def _rows_of(record: Mapping[str, Any]) -> Tuple[Any, Any]:
    """The rows before and after at a record's place: measured again after the last metadata update (S7) when there are any, else as the user saw them when adding."""
    again = record.get("remeasured") or {}
    if again.get("not_known"):
        return None, None      # a removal changed what stands before the step and it could not be measured: not the older rows
    if again.get("rows_before") is not None:
        return again.get("rows_before"), again.get("rows_after")
    return record.get("rows_before"), record.get("rows_after")


def coverage_sentences(records: Sequence[Mapping[str, Any]], name_of: Optional[Callable[[str], str]] = None, set_aside: Iterable[Tuple[str, str]] = ()) -> List[str]:
    """One plain sentence for each decision, for README.txt and report.qmd (D-0782 point 5): the places written and not written, the rows before and after at each place written, and a flag when the
    decision is written at only some of its places (the figures would then disagree on the number of samples). PROVISIONAL words."""
    sentences: List[str] = []
    for d in decisions(records, name_of, set_aside):
        words = d["words"]
        parts = []
        for p in d["written"]:
            rows = d["rows"].get(p)
            parts.append(f"{words[p]} ({rows[0]} rows before, {rows[1]} after)" if rows and rows[0] is not None and rows[1] is not None else words[p])
        line = f"Step {d['title']}: written at {len(d['written'])} of {len(d['intended'])} {_places_word(len(d['intended']))}: {'; '.join(parts) if parts else 'none'}."
        if d["set_aside"]:
            line += f" SET ASIDE (written, not applied: it cannot run on the metadata of the session now) at: {', '.join(words[p] for p in d['set_aside'])}."
        if d["not_written"]:
            line += f" NOT written at: {', '.join(words[p] for p in d['not_written'])}."
        if d["partial"]:
            line += " PARTIAL DECISION: the tables and figures built from the places without the step keep the rows it removes elsewhere."
        sentences.append(line)
    return sentences


def several_places_line(written: Sequence[str], name_of: Callable[[str], str]) -> Optional[str]:
    """What the card of a step says BEFORE its bin is used, when the decision is written at SEVERAL places (D-0780; Eve 2026-12-01, FOR_EVE/QUESTIONS.md item 7): the step is written at N places (named), the bin
    removes it at THIS place only, and removing it everywhere needs a removal at each place. None when it is written at one place. PROVISIONAL words."""
    places = list(dict.fromkeys(str(p) for p in written if p))
    if len(places) < 2:
        return None
    return (f"This step is written at {len(places)} places: {', '.join(name_of(p) for p in places)}. The bin removes it at this place only; "
            f"to remove it everywhere, remove it at each place.")


def removal_notice(removed: Mapping[str, Any], remaining: Iterable[Mapping[str, Any]], name_of: Callable[[str], str]) -> str:
    """The notice after a removal at ONE place (D-0782 point 6; D-0817: no reason is asked): "Removed at <place> only. <other places> keeps this step until you remove it there." PROVISIONAL words."""
    here = str(removed.get("place") or "")
    others = [str(n.get("place")) for n in remaining if str(n.get("id")) == str(removed.get("id")) and n.get("place") and str(n.get("place")) != here]
    head = f"Step removed at {name_of(here)}."
    if not others:
        return head
    names = ", ".join(name_of(p) for p in dict.fromkeys(others))
    return f"{head} Removed at this place only: {names} keep{'s' if len(set(others)) == 1 else ''} this step until you remove it there."


def acts_on_words(n_places: int, only_plot: Optional[str] = None) -> str:
    """What the step being added acts on, said at the moment of adding (D-1995): one place, several places, or (`only_plot`, the plot's shown name) a step for one plot, which is written where
    only that plot reads it and so changes nothing else that is built from the place shown. PROVISIONAL words."""
    if only_plot:
        return f"This step acts on what the recipe has made for {only_plot}. No other plot changes. {RECIPE_STAYS}"
    at, of = ("this place", "it") if n_places == 1 else ("each of these places", "them")
    return f"This step acts on what the recipe has made at {at}, and on everything built from {of}. {RECIPE_STAYS}"


def reason_tags(nodes) -> tuple:
    """The tags (D-0026: a reason may hold hashtags) in the reasons of the audit steps `nodes`, each once, in the order of first use (D-1265). Read only: nothing is written into a box."""
    return tuple(dict.fromkeys(tag for node in nodes for tag in _TAG.findall(str(node.get("reason") or ""))))
