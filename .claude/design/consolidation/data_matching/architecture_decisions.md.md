# Checklist: `.claude/knowledge/architecture_decisions.md` (ADR-084 only)

**Complete for its matching part: yes.** Method: ADR-084 (line 4009 to 4092) read in full. The ADR log is not a second source (D-1259); the ADR log is removed and its citations are repointed to the consolidated pages and the ledger lines, not marked superseded (D-1259); proposal in data_matching.md.

| Point | Element | Disposition |
|---|---|---|
| 1 | Stateless toolbox | kept (D-1187); data_matching.md section 8 |
| 2 | Own library `libs/id_reconciliation` | repoint to data_matching.md section 8 and D-1175, D-1187 (retires, TL10) |
| 3 | Pattern helper in `libs/utils` shared with BLUEPRINT's Join Designer | utils part built; sharing not built; data_matching.md section 8 and Built differs (retires with TL10, task TL10-ID-PATTERNS-RETIRE; agent-only) |
| 4 | Synthetic config firewall | TEST_LAB.md section 2 and section 12 |
| 5 | Single-key reconciliation boundary | pairwise part repointed to D-1147, D-1160; the single-key and composite-key part is agent-only and settled by D-1163, D-1181, D-0702, D-1169 (data_matching.md section 8) |
| 6 | Bootstrapper bakes id steps into tier 1 | reconsidered by D-1175 (id fixes in copies); scaffolder to BLUEPRINT (D-1163) |
| 7 | Gate `test_lab_enabled` | D-1185; TEST_LAB.md section 14 |
