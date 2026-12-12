# Checklist: `.claude/knowledge/protocol_tiered_data.md` (30 lines)

Task CONSOL-RECIPE-FORMAT (2026-12-12). Target document: `.claude/design/recipe_format_spec.md` ("the spec"). Source left unchanged (D-1258).

**Complete: complete for its format part**

**Stays in the source** (it is the tier lifecycle text): CONSOL-DATA-ENGINE.

| Element of the source | Where it went |
|---|---|
| ADR-024 tier definitions (tier 1 anchor, tier 2 branch, tier 3 leaf) | tiers as keys: spec 7.5; the lifecycle belongs to the data engine document (planned task CONSOL-DATA-ENGINE) |
| "Tier 2 must not filter or select" | tier 2 may filter (D-0818 and others; section 21 O5, settled); the source line 15 is stale (task DOC-FIXES-2026-12-12 point a) |
