Replaced by `rules_verification_testing.md` section 8 (the tests of a change); old record of the Phase 22 refactor verification, not a rule (CONSOL-RULES-SPLIT, D-1260, 2026-12-12).

## 7. Verification Protocol

The decomposition refactor (Phase 22) is **behaviour-neutral** — no logic changes, only structural relocation. Verification complete (2026-04-23):

1. **Import check**: `python -c "from app.src.server import server"` — ✅ passed.
2. **Navigator unit check**: `python -c "from blueprint_arch.data_analysis_recipe_navigator import build_sibling_map; print('OK')"` — ✅ passed (import path updated Phase 29, ADR-067).
3. **Live UI check**: UI smoke test by user — no major regressions detected. ✅
