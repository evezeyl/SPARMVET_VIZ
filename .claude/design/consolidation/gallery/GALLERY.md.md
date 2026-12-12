# Checklist: the old page `.claude/design/spaces/GALLERY.md` (96 lines, 2026-11-08)

**Complete: yes.** Method: read in full (every line). GL = `.claude/design/spaces/GALLERY.md` (the new page). Disposition = where the point goes; state = DECIDED / PLANNED / PROVISIONAL / superseded / history.

| Lines | Element | Disposition and state |
|---|---|---|
| 1-5 | title "Example Inspiration & Community Browser", status "Partial build", last updated 2026-11-08 | replaced: GL header; the state is told in GL sections 12 to 14 |
| 7-17 | history box: the transplant was found "removed" then "alive", then removed for good (ADR-093) | history only; the rule it ends in is GL section 1 (DECIDED D-0008, ADR-093 carried) |
| 21-26 | Purpose: two roles, inspiration and community (contribute, request) | role 1 kept: GL section 1 (DECIDED D-0008, D-0796). Role 2: the "request an example" path is the GitHub button (built, GL section 8); "contribute" has no wired form (GL section 8: `submit_example` kept as a library function, D-0046; the form is not needed for the demo, D-0796); "browse contributions" has no decision and no task: GL section 12 (parked) |
| 28 | read-only; no handoff into HOME or BLUEPRINT; reuse by hand | GL section 1 (DECIDED ADR-093, D-0008) |
| 32-41 | Browsing table: browse, search, preview, inspect, info and contact, copy YAML | browse, preview, inspect: GL section 5 (built). Search: GL section 12 (PLANNED, RESEARCH-HELP-1; the old page says "by name, tag, plot type, data type, or keyword"; the built filters are the six axes and a dropdown, section 5). Info and contact: GL section 4 (DECIDED D-0902, D-0917, D-0937, D-0990; built). "Copy example YAML ... as a starting point in BLUEPRINT": reuse is a copy by hand (ADR-093); a copy button has no decision (F5): GL section 12, parked |
| 45-49 | Community table: request, contribute, browse contributions | see lines 21-26; "opens a pre-filled GitHub issue": built only as the plain GitHub button (`home_theater.py:2657`, address `home_theater.py:116`); no pre-filled issue, no guided PR form: not decided, not built (GL section 8) |
| 55-60 | Non-goals: no analysis, no recipe building, no user data, no write into another space | GL section 1 (DECIDED ADR-093) |
| 64-68 | Constraints: read-only data path; local-first (bundled gallery offline; community features degrade); positive inclusion ADR-071; no interactive handoff | read-only and no handoff: GL section 1. Local-first: GL section 9 (as built the gallery is offline; no network feature is built; the link check script needs the network and is not in the tests). Positive inclusion: GL section 9 (DECIDED ADR-071, `rules_ui_dashboard.md` and the scoping guide) |
| 72-77 | Code modules: `gallery_viewer.py`, `gallery_handlers.py` | GL section 10 (the modules as built, widened: `gallery_listing.py`, `libs/viz_gallery`, `gallery_examples.py`, the scripts) |
| 83-89 | Current state: browsing built; search not built; community not built (`submission_modal_ui` defined, called from nowhere); transplant removed | stale: the modal was removed (D-0046, `tasks.md`; `studies_gallery_check.md` rows 14-19); GL sections 5, 8, 12 |
| 93-96 | Open questions: search scope (local vs GitHub API), contribution workflow (PR vs issue), index format, sample data for previews, resolved note on the clone | search scope: GL section 12 (RESEARCH-HELP-1 waits for its spec); contribution: GL section 8 (the contact is the repository's issues, D-0937; `CONTRIBUTING.md` exists); index format: answered, GL section 2 (`gallery_index.json`, `registry` + `pivot`, built from the bundles); sample data: answered, each bundle holds its own `example_data.tsv` (GL section 2; invented data D-0901, section 6); the clone note: history |

Counts: 13 rows, all with a disposition.
