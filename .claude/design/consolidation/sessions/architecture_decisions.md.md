# Checklist: `.claude/knowledge/architecture_decisions.md` (ADRs that define sessions or ghost saves)

**Complete: yes for ADR-031, ADR-097 and ADR-101 point 1.** ADR-089, ADR-091, ADR-094 and ADR-107 were read as context and are about keys, configuration and the gate.

| Element | Where it went |
|---|---|
| ADR-031 (line 410), "Location 4 session states" | partly stale: sessions are in the app folder (Sessions section 2.1). The ADR entry should be marked `Superseded by` in part: noted in the report. |
| ADR-097 points 3 and 7 (restore verification "warns, never blocks") | overtaken by D-0711, D-0960, D-0961: a Restore refuses (section 8). The ADR needs the mark in part. The bundle part of ADR-097 stays. |
| ADR-101 point 1 (`session_key = R[:12]:D[:12]`) | overtaken by the stable-id register (section 1). The ADR needs the mark in part. |
| Line 1293 and 1297 (PK warning, `__legacy__` bucket) | FLOW-3-era text: not about sessions; belongs to the audit document |
| ADR-089 (keys of stored tables) | section 1 point 8 (the tables stay keyed by content) |
