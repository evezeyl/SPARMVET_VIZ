# Questions for Eve

Owner: the coordinator.

**Rules (short).**
- A question is listed here only when the ledger (`.claude/knowledge/decision_ledger.md`) does not answer it. Search the ledger first and name the lines checked.
- Only Eve decides. Until she answers, the build goes on with the recommendation, marked PROVISIONAL.
- When Eve is answering, no agent writes in this file. Agents write here only after she says she is done.
- Her answers go to the ledger. They never stay only here. An answered item is removed from this file once the ledger has it.
- Sections with no open question are not listed.

## HOME, not blocking

### 158. Export button when there is no session at all (asked 2026-12-12)

After the export race fix of 2026-12-12, the Export button waits for the session. With no session at all (the user folder is not writable, or a recipe with no data), the button opens only after the 5-second idle fallback, with the notice "may not have been received", and not at once.
Recommendation: accept. Export without a session is the rare case and the notice tells it. Alternative: open the button at once when there is no session.
Your answer:

### 159. The typed value in the add-row filter form: which boxes (asked 2026-12-12)

D-0993 (the value typed in the add-row filter form stays after a visit to another user space) is built for text and number boxes. Should it also cover a value picked from a list, the two ends of "between" and the date boxes?
Recommendation: yes for all, the same rule. Alternative: only typed boxes.
Your answer:

### 160. Restore of an imported session whose template is not in this deployment (asked 2026-12-12)

A reproducibility bundle becomes its own session of the template it was made from (D-1053). When that template is absent from the deployment, no recipe can be opened, and Restore refuses with "no recipe is open. Open that recipe first", which the user cannot do. The session's own copy and data stay intact.
Recommendation: Restore runs the session on its own copy of the template (the copy is the session's record, D-0954) and says that the template itself is not in this deployment. Alternative: keep the refusal, with a clear sentence (the template X is not in this deployment; ask the person who runs it to add it).
Your answer:

## TEST_LAB

### 154. Batch stacking tool: what is still open (asked 2026-12-11, reduced 2026-12-12)

All 22 points are answered and in the ledger (D-1227 to D-1248). Three things are open.

1. The log file per run (D-1246). The record of the choices is written with the output. Proposal: also one log file per run (summary per file, rows dropped, ids left with no rows, the file of rows not kept). Recommendation: yes. Alternative: only the record of the choices.
   Your answer:
2. Cleaning before stacking, and the check after it (D-1228 against D-1247). D-1247 says cleaning comes before stacking, advised to the user; D-1228 says the user runs the file check on the combined files. Recommendation: keep both, the check after stacking is optional and TEST_LAB says so. Alternative: no check after stacking, only before.
   Your answer:
3. The order of work (study `tmpAI/study/batch_order/report.md`, order E). Convert, stack with the batch column, clean the combined files with the existing cleaning tool, then choose the repeated ids; look-alike ids that are only weak matches are listed as "possible, check". It reverses D-1247 and D-1216 in part (cleaning moves from before stacking to after it). Recommendation: order E, because the cleaning tool then sees all batches at once and the choice of repeated ids works on clean ids. Alternative: keep the current order (clean each batch, then stack).
   Your answer:

Building (slices TB1 to TB-D) waits for these three answers.

## Other (records, documents, process)

### 157. Should the link checker skip the studies folder? (asked 2026-12-12)

`assets/scripts/check_doc_links.py` reports about 400 dead paths; 309 of them are old paths inside dated studies in `.claude/design/studies`.
Recommendation: yes, skip `.claude/design/studies`. Studies are dated records, like the archives the script already skips. Alternative: keep checking them and fix the old paths.
Your answer:

## Counts

2026-12-12: open items 5 (154, 157, 158, 159, 160). Ledger total 1249 (EVE 1226, AGENT 16, NOT STATED 3, REVIEW SESSION 4).
