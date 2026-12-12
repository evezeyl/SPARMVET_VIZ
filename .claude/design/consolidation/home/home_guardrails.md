# Checklist: `.claude/design/home_guardrails.md`

**Complete: yes.** Method: the whole file (110 lines) read, every section and the stale-row check against the ledger. The page STAYS as its own page (D-0696); nothing moves into HOME.md. HOME.md section 23 links it ("Every guardrail of HOME and the audit ..."). So every row below is "linked from HOME.md section 23 (stays, D-0696)". The table lists the sections and, as findings, the rows that are stale (they contradict a later DECIDED ledger line or a built state stated in HOME.md). Nobody changed the page.

| Line(s) | Element | Disposition |
|---|---|---|
| 1-6 | Title, purpose, who keeps it, last check, state words | linked from HOME.md section 23 (stays, D-0696) |
| 8-14 | Section 1: a stored table is only served under its key (3 rows) | linked from HOME.md section 23 (stays, D-0696); the key rules belong to data engine document |
| 16-23 | Section 2: the export holds what the user validated (4 rows) | linked from HOME.md section 23 (stays, D-0696); the export checks also in export format (export_specification.md) |
| 25-33 | Section 3: the view is the view the step is made on (5 rows) | linked from HOME.md section 23 (stays, D-0696); the screen behaviour is in HOME.md sections 5, 10, 11 |
| 35-43 | Section 4: where a step may be written (5 rows) | linked from HOME.md section 23 (stays, D-0696); HOME.md sections 8, 11 |
| 45-53 | Section 5: a trial changes nothing; an added step needs a reason (5 rows) | linked from HOME.md section 23 (stays, D-0696); HOME.md sections 11, 12 |
| 55-63 | Section 6: sessions (5 rows) | linked from HOME.md section 23 (stays, D-0696); the session rules belong to sessions (session_register.md) |
| 65-72 | Section 7: the ids (4 rows) | linked from HOME.md section 23 (stays, D-0696); HOME.md section 19; data engine document |
| 74-84 | Section 8: opening a recipe and bringing in data (7 rows) | linked from HOME.md section 23 (stays, D-0696); HOME.md sections 3, 16 |
| 86-92 | Section 9: reproducibility (3 rows) | linked from HOME.md section 23 (stays, D-0696); HOME.md section 14; plot engine document |
| 94-109 | Section 10: known gaps G1b to G12 (rows) | linked from HOME.md section 23 (stays, D-0696); each gap is also on `current_limits.md` and `home_guardrail_gaps.md` |
| 110 | Gap G13: demo slices D1 to D4 | linked from HOME.md section 23 (stays, D-0696); see the stale list |

## Stale rows (findings, nothing changed)

| Line | Row | Why it is stale | Replaced by |
|---|---|---|---|
| 61 | A session file of another format: "the current format is 8" | The session format number is 10 (contract 12d, `current_limits.md` row 82) | D-0978, D-1024 |
| 99 | G2: "LEFT: it still makes a new session by itself without asking (the dialog before Apply is slice S8)" | Slice S8 is built (2026-11-30, `current_limits.md` row 70); and a session is not opened by itself (D-1057, D-1058) | D-1057, D-1058 |
| 98 | G1b: "a file replaced by hand ... is a new session at once" | Consistent with D-1062, but it does not state that the user chooses (D-1057, D-1058) | D-1057, D-1058, D-1062 |
| 72 | "X5 (one plot id in two recipes)"; decision D-0534 | D-0534 is replaced by D-0771; D-1168 confirms unique per recipe; the adaptation of X5 is open (task PLOT-ID-RULE-CONFLICT) | D-0771, D-1168 |
| 109 | G12: the follow-ups (D-0928, D-0929) "on branch `task/audit-followups`, not merged" | The contract (12g follow-ups) states them built on 2026-12-01 and the branch is not in the list of unmerged branches of this checkout; not verified in `dev` | D-0928, D-0929 |
| 110 | G13: "D3, D4: decided, not built"; "D1 and D2 are built on branch `task/d1-d2-checks-split`" | `rules_data_engine.md` and the contract describe D1 and D2 as the gate of ADR-107; the record of each upload and the choice at upload (S4, S5, S8) are built | D-0760 to D-0768, D-1034 |
| 101 | G4: a no-break space inside an id is not removed; no hint | NOT stale: the look-alike warning is decided, not built (task ID-LOOKALIKE-WARN-1; HOME.md section 19); when built it gives one line per kind (invisible character, capitals) | D-1161, D-1178, D-1205 (decided, not built) |
| 108 | G11: "G11 who marked ... initials ... built" | Consistent (initials typed once per session, not checked); the test of "who" is still missing in the row | none |
| 5 | "Last check: 2026-11-27 ... 2026-11-29" | The stated last check is older than the sessions work of 2026-12-02 to 2026-12-06 (the page names format 8 and S8 as open); not re-verified by this pass | none |
