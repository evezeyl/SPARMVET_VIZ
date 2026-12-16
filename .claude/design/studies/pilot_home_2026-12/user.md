# Pilot HOME: user viewpoint (panel-user, 2026-12-16; read HOME.md, DECIDED.md; no app run)

Big view: today's HOME cannot do it (Exploration never changes a plot, D-0327, HOME.md:164; Audit needs reasons and places). It is a reporting filter: "this project, these 3 months", followed by every table and plot, visible, removable. One bar on top: "Showing: Project A, 1 Jan to 31 Mar. 412 of 5,230 rows. [Clear]".
Recommendation: ONE filter place at the start of the data, chosen by the recipe maker; her screen never names it. Flag: a filter that changes plots must show in the export (names, titles, README); conflicts with D-0327, D-0311, D-0361.

| Moment | She needs to see | Risk if missing | Suggestion |
|---|---|---|---|
| Opening a filter | "Project" list, "Dates" from/to, the data's own range | picks blind | range line as D-0915 (HOME.md:207) |
| Before Apply | "keeps 412 of 5,230 rows; every table and plot follows" | hidden consequence | count before Apply (like Try, HOME.md:353) |
| Filter on | top bar + badge on each table and plot, inside the picture | partial plot sent to the manager | badge in an exported image needs a decision (HOME.md:219) |
| Removing | Clear per chip, Clear all; "Showing all 5,230 rows" | unsure if still on | |
| Empty result | "No rows match ...; Project A runs from 4 Apr to 19 Dec"; filter stays | blank plot looks like a bug | never change the filter by itself |
| Export | name and title say the filter | file mistaken for full data | see 4 |

Detail:
1. Place: (a) table names and (d) lineage panel worst (tier words). (c) a list asks her to choose. (e) a default place chosen by the recipe maker: recommended; the screen must say when a table has no Project column ("2 of 9 tables have no Project column and are shown unfiltered"). (b) "filter this table and everything built from it" with a list of what changes: acceptable fallback.
2. Always visible: top bar, badges, file name, README line "Filtered: Project A, 2025-01-01 to 2025-03-31, 412 of 5,230 rows". No pop-ups. Her filter must survive view, mode and template changes (today cleared, HOME.md:166-173).
3. Dates: two pickers, both ends included and said so; a reversed range said in words (today silently reordered, HOME.md:207); project and dates as separate chips.
4. Individual export: per-item export not built (D-1316, HOME.md:482-483). Left panel lists every table and plot with Download; tables CSV, plots PNG and SVG; name e.g. ProjectA_2025-01-01_to_2025-03-31_laboratory-activity.csv, "all-data" when no filter; the filter in a first line or a side file.
5. Must not appear: audit, Exploration, Source, T1-T3, tier, place, Path of the data, lineage, Result data, Confirm and add, User verified, Try, trial, Compare, Reshuffle, reason, id log, entity, key, left-only; "Reproducibility bundle", "session" (use "Save my work"). The id warning and "Samples removed" count the wrong unit for logs: say "rows".
