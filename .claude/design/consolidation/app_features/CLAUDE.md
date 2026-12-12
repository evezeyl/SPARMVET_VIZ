# Checklist: `CLAUDE.md` section 8 (Deployment Rules, ADR-071; lines 221-227; read only, NOT edited)

**Complete: yes, for section 8.** Method: the section read. Eve's yes is needed for any change of `CLAUDE.md`; this task changes nothing there. CLAUDE.md keeps these five rules as the short agent form; the page holds the design (section 6).

| Line(s) | Element | Disposition |
|---|---|---|
| 221 | Section title | CLAUDE.md keeps a pointer (agent rule) |
| 223 | 1. No CDN links anywhere; every frontend asset vendored in `app/src/www/vendor/` | design: copied to section 6 (Rule 1); CLAUDE.md keeps it as the agent rule |
| 224 | 2. Positive inclusion: only modules enabled in the app features file are registered and initialised | design: copied to section 6 (Rule 2, `server.py:126-127, 200-210, 277, 294, 310`); CLAUDE.md keeps it |
| 225 | 3. No secrets in source: credentials via environment variables or the KDE Wallet only | design: copied to section 1 (the bullet "No secrets in source") and section 2.3 (tokens never in a file); CLAUDE.md keeps it as the agent rule |
| 226 | 4. Cross-panel prohibition: a module's UI outputs are mounted inside that module's own gated panel | design: copied to section 6 (Rule 5); CLAUDE.md keeps it |
| 227 | 5. Vendor manifest updated with every vendored asset | design: copied to section 6 (Rule 4); CLAUDE.md keeps it |
