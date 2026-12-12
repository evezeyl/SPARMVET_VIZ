# Checklist: `.claude/design/home_guardrail_gaps.md`

**Complete: yes.** Method: the whole file (207 lines) read; every gap G1 to G13 compared with the ledger. The page is the companion of `home_guardrails.md` (it explains each known gap with options and a recommendation). It STAYS as a separate page (D-0696, same family as the guardrails page); HOME.md section 23 links `home_guardrails.md` and `current_limits.md` but does NOT name this page. So every row is "linked from HOME.md section 23 (stays, D-0696)" through the guardrails page (its section 10 points here), and this is reported as a small gap: HOME.md section 23 should name the gaps page. Nobody changed the page.

| Line(s) | Element | Disposition |
|---|---|---|
| 1-6 | Purpose, evidence words | linked from HOME.md section 23 via home_guardrails.md (stays, D-0696) |
| 8-24 | Summary table of G1 to G13 | same; see the stale list |
| 27-43 | G1 Restore on other data (closed by S1) | same; the Restore refusal belongs to sessions (session_register.md) |
| 45-63 | G2 an upload replaces the file, no copy; new session by itself | same; STALE (see below) |
| 65-79 | G3 CR-only file reads as zero rows | same; still a limit (`current_limits.md` row 15); D-0707 gives the cleaning in TEST_LAB |
| 81-95 | G4 invisible character inside an id | same; STALE (see below) |
| 97-112 | G9 a join through a key that is not unique doubles or empties the table | same; D-0706 puts the row-count rule on the LATER list |
| 114-129 | G5 one id column per table (pair tables) | same; belongs to data engine document in substance |
| 131-144 | G6 ids checked only before tier 1 | same; D-0702 |
| 146-162 | G7 plot ids and the set check X5 | same; STALE (see below) |
| 164-178 | G8 two processes or tabs on one user place | same |
| 180-193 | G10 formulas run through `eval` | same; D-0267, D-0273 |
| 195-197 | G11 who marked "User verified" | same; STALE (see below) |
| 199-201 | G12 the audit log is not built | same; STALE (see below) |
| 203-207 | G13 demo slices D1 to D4 | same; STALE (see below) |

## Stale rows (findings, nothing changed)

| Line(s) | Gap | Why it is stale | Replaced by |
|---|---|---|---|
| 13, 45-63 | G2 "the file is written at the path the recipe declares, over the old file"; "no copy"; options A, B, E | The upload is kept as a copy in the session's own folder and the user's file is never written (W4a); the dialog before Apply is built; a session is not opened by itself | D-0720, D-1034, D-1057, D-1058 |
| 12, 29-43 | G1 options A and B for the live case | S1 closed it; the data change moves the view to the session of those data | D-0712, D-1062 |
| 15, 81-95 | G4 "the id warning says the same id twice" | NOT stale: the look-alike warning is decided, not built (task ID-LOOKALIKE-WARN-1; HOME.md section 19); when built it gives one line per kind | D-1161, D-1178, D-1201, D-1205 (decided, not built) |
| 19, 146-162 | G7 "unique over all the recipes" | Unique per recipe; reuse between recipes; the adaptation of X5 is open | D-0771, D-1168 |
| 22, 195-197 | G11 "decided, not built" | Built: initials typed once per session, not checked | D-0677 |
| 23, 199-201 | G12 "the audit log is not built", "build waits (D-0682)" | Built 2026-12-01: one history file per session, a copy in every export | D-0679, D-0683, D-0894 |
| 24, 203-207 | G13 "decided, not built" | D1 and D2 built as ADR-107 changed them | D-0760 to D-0768 |
| 17, 114-129 | G5: "the recipe today avoids all three by declaring no id on the pair table" | Still the cgMLST recipe choice; D-1063 confirms that a pair table declares none | D-1063 |
