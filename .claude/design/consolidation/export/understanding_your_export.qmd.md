# Checklist: docs/user_guide/understanding_your_export.qmd (user documentation; stays; must follow the new page)

**Complete: yes.** The page is a user guide and is NOT changed by this task. After this page is accepted the guide must say "two ticks" (D-0298), the original recipe in the bundle (D-0389), the layout of D-0492 when built, and the T3 file rule ("Open for Eve" items 1 to 3).

| Element of the source | Where it went |
|---|---|
| "What is an export bundle?": plots, tables, audit record; the export shows what you see; `T3_data_<plot>.tsv` even with no audit when the recipe has own tier 3 | section 1, section 5, section 3 and "Open for Eve" item 3 |
| The audit recipe paragraph (`audit_recipe/<id>_audit.yaml`, the data files not copied) | section 4 |
| "This standard bundle never contains your original recipe or your raw data"; tick "Also include a reproducibility/reimport bundle" | section 2, section 4 and "Open for Eve" item 1; one tick or two: settled by D-0298 |
| `effective_run.yaml` content and sample; `seeds_per_plot`, `seed_source_per_plot`, `seeds_per_layer`, `seeds_added_to_recipe` | section 6 |
| The fingerprint analogy and the explanation of SHA-256 | not about the format: stays in the user guide |
| The contact (`contact`, `contact_source`, README `Contact` line) | section 6 |
| The five fingerprints (recipe, data batch, audit steps, tier keys, engine and commit) and the "engines" entry | section 6 |
| "Your export is checked too": the key check and `EXPORT_NOT_CREATED.txt` | section 9 |
| Comparing two exports field by field | section 6 (identical `effective_run.yaml`) |
| "Two things your export can be": the reproducibility add-on; baked steps; `ERROR.txt`; the old `t3_translation_skipped` | section 4 |
| "Importing someone else's reproducibility bundle": own session, the legs, "already a session here", no refusal on a mismatch, the message after import | section 13 |
| "Before you include your raw data" (anonymise first; the mapping file outside the project) | section 4 (sensitive data); the advice stays in the user guide |
| "Why does this matter" table and "What if the fingerprints don't match" table | not about the format: stays in the user guide |
| The lineage graph, how to read the flowchart (shapes), shared nodes, `lineage_per_plot` | section 10 |
| "The warning of the ids" and the id log in the export | section 10; the red warning on screen: HOME document |
| "The audit log and the decisions of the audit": `audit_log.jsonl`, `audit_log.md`, the chain, PARTIAL DECISION | section 8, section 7 |
| "Keep your export bundle intact" | not about the format: stays in the user guide |
