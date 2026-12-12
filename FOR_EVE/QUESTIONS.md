# Questions for Eve

Owner: the coordinator.

**Rules (short).**
- A question is listed here only when the ledger (`.claude/knowledge/decision_ledger.md`) does not answer it. Search the ledger first and name the lines checked.
- Before a question is put to her or called settled, the records are verified across all of them (rule D-1262, 2026-12-12). Conflicting records are shown side by side.
- Only Eve decides. Until she answers, the build goes on with the recommendation, marked PROVISIONAL.
- When Eve is answering, no agent writes in this file. Agents write here only after she says she is done.
- Her answers go to the ledger. They never stay only here. An answered item is removed from this file once the ledger has it.
- Sections with no open question are not listed.

**Checked 2026-12-12:** questions 162 to 191 were checked against all records on 2026-12-12. The ones that were revised, settled or need no decision were recorded and removed (see the ledger lines D-1267 to D-1279 and the marks in the "Superseded lines" section of the ledger). Question 161 (Nordic letters, with former 162 and 179) was answered on 2026-12-12 (option A, ledger D-1279) and removed. Two open questions remain: 175 and 187.

## Design consolidation: export (asked 2026-12-12)

### 175. The form of the audit recipe an export writes (asked 2026-12-12; rewritten)

Today there are two forms of the audit recipe:
- **In memory** (the copy HOME runs): the recipe's own steps per tier, then a second list of audit steps with their reason (`audit_steps` and `audit_comment`). Decided on 2026-11-20 (D-0329, D-0332: "easier to see what has been modified"). Built: `audit_copy.py`, `recipe_tiers.py:42-44`, checks AU01 to AU04.
- **Exported** (the audit recipe in the bundle): the audit steps are plain steps at their place, with the reason as `comment` and the audit id. Decided later (D-0780, D-0782, D-0790, D-0977). Built: `audit_places.py:253-265`; tested alone.

History, so you see why this comes back: on 2026-11-29 you chose the plain-step form (D-0790, "yes to the proposal") on a note that said the two-list form was "never merged". That note was wrong: the two-list form was merged on 2026-11-20 (merge 40d391f6) and is still the form of the checker and of the audit copy. Your answer to question 165 (today: one recipe with the steps in it) fits the exported form.

Question: one form or two?

Options:
- **(a) Keep both forms, as built.** Pro: the screen keeps the two lists, so the difference from the recipe's own steps is shown. Con: two forms of one thing; the export and the screen can differ in layout.
- **(b) One form everywhere: plain steps with the reason in `comment` and the audit id.** Pro: one form, one file; what was added stays visible through the audit id and the comment. Con: the copy in memory no longer lists the audit steps apart from the recipe's own steps.
- **(c) Two lists in the export too (D-0332 as decided).** Pro: the export shows the same two lists as the screen. Con: it reverses D-0790 and D-0977 in part, and question 165 must be read again.

Recommendation: **(b).** It matches D-0780, D-0790, D-0977 and question 165 (all later than D-0332), and the audit id plus the comment keep "what was modified" visible. If you choose (b), a ledger line replaces D-0329 and D-0332 in part.

Your answer:

## Design consolidation: HOME (asked 2026-12-12)

### 187. The column heading of a map column that mixes tiers (asked 2026-12-12; residual)

You decided T1, T2, T3 instead of "Level N" (D-0859). It is built for the names and the hover texts of the dots. The headings of the columns still say "Original tables" or "Level N", because a column is a number of arrows away from the original tables, not a tier.

Use case you asked for: a joined table (built from two original tables) sits one arrow after them; the tier 2 of an original table also sits one arrow after it. Both fall in the same column. A heading "T1" would be wrong for one of them, "T2" for the other.

Options:
- **(a)** "Level N" for such a column, and "T1" only where a column holds the tier 1 of original tables.
- **(b)** "T1 + T2" for a mixed column.
- **(c)** No heading; only the hover text.

Recommendation: **(a).** An agent can add a picture from the demo recipe if you want to see the case before you answer.

Your answer:

## Counts

2026-12-12, after the records pass: open questions 2: 175 and 187 (residual). Question 161 (with 162 and 179) was answered on 2026-12-12 (D-1279). Questions 163, 164 to 169, 170 to 174, 176 to 178, 180 to 186 and 188 to 191 were recorded or removed on 2026-12-12 (ledger D-1267 to D-1278 and the marks of the "Superseded lines" section); 178 and 180 were removed earlier (D-0046, D-1261).
