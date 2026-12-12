# Questions for Eve

Owner: the coordinator.

**Rules (short).**
- A question is listed here only when the ledger (`.claude/knowledge/decision_ledger.md`) does not answer it. Search the ledger first and name the lines checked.
- Before a question is put to her or called settled, the records are verified across all of them (rule D-1262, 2026-12-12). Conflicting records are shown side by side.
- Only Eve decides. Until she answers, the build goes on with the recommendation, marked PROVISIONAL.
- When Eve is answering, no agent writes in this file. Agents write here only after she says she is done.
- Her answers go to the ledger. They never stay only here. An answered item is removed from this file once the ledger has it.
- Sections with no open question are not listed.

**Checked 2026-12-12:** questions 162 to 191 were checked against all records on 2026-12-12. The ones that were revised, settled or need no decision were recorded and removed (see the ledger lines D-1267 to D-1282 and the marks in the "Superseded lines" section of the ledger). Question 161 (Nordic letters, with former 162 and 179) was answered on 2026-12-12 (option A, ledger D-1279) and removed. Question 175 (the form of the audit recipe) was answered on 2026-12-12 (option b, ledger D-1280) and removed. Question 187 (the column headings of the map) was answered on 2026-12-12 (option a, ledger D-1281, with the names of D-1282) and removed. Of those, none is left open; the five below (198 to 202) are new, from the build of AUDIT-ONE-FORM (2026-12-12).

## Open questions

All five come from the build of AUDIT-ONE-FORM (D-1280, branch `task/audit-one-form`). Ledger checked: D-1280 states none of the five choices (it fixes the one form, the audit id and the reason in `comment`). Until you answer, the option built is used and marked PROVISIONAL in `recipe_format_spec.md` and `export_specification.md`.

**198. How does the checker tell an audit recipe?** (Needed because D-0354 says `info.audit_of` is legal only in an audit recipe, and a step with an audit id is legal only there.)
- Built: a recipe of the profile `audit`, or of `run` or `build` with a text in `info.audit_of` (the exported audit recipe then opens in HOME's gate). Weak point: whoever types `audit_of` by hand gets audit ids accepted.
- Option b: the profile `audit` only; HOME could not open an exported audit recipe until D-0690 (HOME reads an audit recipe, parked) is built.
- Recommendation: keep the built option until D-0690.
- Also built with it: the key-drop part of ST08 (a drop of a key column a later join reads) judges in the profile `audit` (by names, as AU04 did) and in `run` or `build` only when the engine's plan is given; no app caller gives it, so HOME's gate does not judge it (by names alone it would refuse the app's own export). The audit copy and the engine still judge it with the plan.

**199. What does the `comment` of an exported audit step hold?**
- Built: the reason, then "; Note at this place: <note>" when the place has a note. The date and the verification stay in `audit_steps.yaml`; the comment of the tier links each audit id to its step there.
- Option b: the reason only (the note stays only in `audit_steps.yaml`). Option c: the old form, with the date and "Audit step <id>" in the comment.
- Recommendation: keep the built option (the note is what the user wrote at the place; the recipe stays readable alone).

**200. Does the reproducibility part of the export carry the audit ids?**
- Built: no. It carries the same steps as plain steps, under the id of the ORIGINAL (a recipe that is not an audit recipe may hold no audit id, and `audit_of` may not equal its own id). The audit recipe, a separate file, carries the ids.
- Option b: wait for D-1268 (one audited file; task EXPORT-REPRODUCIBILITY-TWO-PARTS) and then have one file with ids. Option c: allow audit ids in the reproducibility part (needs a change of rule ST08).
- Recommendation: keep the built option as a bridge until D-1268 is built.

**201. May an audit step stand before one of the recipe's own steps (a hand-made file only)?** The app never writes it: it appends at the end of the tier.
- Built: allowed. The steps run in the order written and the key of the table keeps the position, so the result is never silently the same as another order.
- Option b: refuse it in the checker (an audit step comes after the own steps, as D-0332 said). Option c: other.
- Recommendation: option b is simpler to explain; the built option costs a few lines in the key. Your choice.

**202. A new audit on an exported audit recipe (a new limit, see `current_limits.md`, Audit).** Before this branch the exported audit recipe held plain steps and could be audited again. Now it holds audit ids, and the app refuses an original that already holds audit steps.
- (a) Keep the refusal (the user audits the original, then exports again). Built.
- (b) Allow a new audit on an exported audit recipe: its existing audit steps stay as they are, and the new ids continue the numbering of D-0321.
- (c) Other.
- Related: D-0690 (HOME reading an audit recipe, parked after the demo).
- Recommendation: (a) until D-0690; then decide (b) with it. When the refusal is shown, `integrity_errors` also gives a second line, "An original step was removed (17 in the original, 16 in the copy)", which is confusing because no step was removed; it is worth fixing together with option (b) (code not changed now).

*Note (not a question):* Restore does not judge the recipe of a session's copy (it checks the copy's bytes and the save's hash). A copy that holds the removed `audit_steps` key is refused by the gate when HOME opens it and by the engine at a build, with a plain line that names the new form; so it is not silent and it changes no result. The user may first see "restored" and then the refusal.

## Counts

2026-12-12, after the records pass: open questions 5 (198 to 202, from AUDIT-ONE-FORM; above). Question 161 (with 162 and 179) was answered on 2026-12-12 (D-1279); 175 (D-1280); 187 (D-1281). Questions 163, 164 to 169, 170 to 174, 176 to 178, 180 to 186 and 188 to 191 were recorded or removed on 2026-12-12 (ledger D-1267 to D-1278 and the marks of the "Superseded lines" section); 178 and 180 were removed earlier (D-0046, D-1261).
