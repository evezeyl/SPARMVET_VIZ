# Checklist: .claude/design/spaces/HOME.md (Export, import, sessions part; line 59-61, and the audit lines that name the export)

**Complete: yes.** HOME.md is rewritten in place by the HOME consolidation (not this task); after it, its Export part should be the screen plus a pointer to the new page.

| Element of the source | Where it went |
|---|---|
| Audit point 3: the audit steps are registered in a copy of the recipe; the export is that copy | section 4 |
| Audit point 5: step-by-step counts (attrition table), the figure caption from the counts | section 6 (target only: D-0026 decides the attrition count per step and the caption count; not built) |
| Audit point 6: three levels of message; every filter states `na` | not about export: HOME audit document (the checks) |
| Audit point 7: original plots stay as evidence: the immutable Result, the Compare reference, and in the export the original plot of every plot that is really affected | section 5 (D-0147; built state not stated) |
| Export bullet: one bundle with audited plots, the original Result plot, original and audit data, steps with reasons and the event log, the exclusion table, the attrition table, the verification legs, the key of every node | section 3 (what is built), section 5, section 6 (target only: exclusion table, attrition table, key of every node) |
| Export bullet: "one tick adds the recipe and the raw data (with a warning about sensitive data)" | section 2 and section 4; one tick or two is settled by D-0298 ("Settled, no question" table, documentation fix D3) |
| Export bullet: "Exploration is never exported" | section 1 |
| Export bullet: "The export is refused when the recipe or the data changed since the view was opened" | section 9 |
| Import bullet: its own function, on only by the configuration, authorised person (D-0030) | section 13 |
| Import bullet: the recipe must be valid; a bundle by another app version blocks; the same validation as HOME's gate and BLUEPRINT's Validate; a rule that formulas use only an allowed list | section 13 (the formula allow-list belongs to the recipe-format document) |
| Import bullet: verification legs reported match, mismatch or not checked and do not block; own files differing from the recorded hashes need an acknowledgment (decided in principle) | section 13; the acknowledgment is not asked: D-1272 (settled; replaces in part D-1271) |
| Import bullet: the import writes a new recipe and session, never into the live state | section 13 (the bundle becomes its own session, D-1053) |
| Sessions bullet: session holds recipe and data references, restore, refused sessions, the log of added and removed steps always in the session | not about export: sessions document; the log in the bundle: section 8 |
| Hashes bullet: a series of labelled parts per node; the data hash is the full content once per session | section 6 (keys); the node-key detail: the data-engine document |
| Functionalities table row "Export / Import": built in part / target | section 2 to section 13 |
| Gating: Import has its own flag; export requires audit | section 2, section 13 |
