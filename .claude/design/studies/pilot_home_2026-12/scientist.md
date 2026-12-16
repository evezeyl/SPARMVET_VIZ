# Pilot HOME: scientist and data scientist viewpoint (panel-scientist, 2026-12-16)
Scratch run: tmpAI/panel/pilot_home/sci_check.py. V = verified (read or run), R = reasoned.

## Big view
1. With no audit, an export is reproducible only if EACH file carries its own filter block (place, column, operator, value, missing-value choice, recipe and data keys). Today none exists: exploration is never exported (D-0327; export_handlers.py:2418).
2. A filter that recomputes downstream is D-0179's rule; it is the opposite of D-0327, D-0311, D-0361. Lifting them for one deployment MOVES the property (what you see = what you export) only if the filter is written beside every export; otherwise it is LOST.
3. Samples: a data table with repeated ids is not refused (metadata only). Id completion, "Samples removed" and the entity-id audit log mislead on logs. Join fan-out is the real danger.
4. Date filter sound for Date columns; traps: datetime columns and NaN.
5. Recommend the pilot HOME only if (a) a filter block is mandatory in every export, (b) an active filter is always visible, (c) the log recipe turns off completion and sample wording.

## Risks
| Risk | What can go wrong | Protection | Evidence |
|---|---|---|---|
| Export silent about filters | filtered file says nothing | none (by design) | export_handlers.py:1176, 1562, 2418 (V) |
| Filter left on | 3-month figure read as the year | today cleared (D-0311, D-0361); pilot wants kept | DECIDED.md (V) |
| Plot title not "filtered" | taken as complete | nothing in code | (R) |
| Filter at T2 vs a T3 total | totals differ silently | "place or above" rule exists for audit only | audit_places.py:81-89, audit_view.py:89-109 (V) |
| Before vs after a summary | filter on a summary column hides rows, total still counts all | must show rows in/out and tables recomputed | (R) |
| Missing values | nulls leave with gt/lt/eq, stay with ne under keep | explicit na choice | missing_values.py:39-47 (V) |
| NaN | passes gt 2.0 and ne, fails le and eq; na never touches it | count_missing sentence only | sci_check.py (V) |
| Date inclusive ends | between inclusive both ends by default | closed parameter | filter_values.py:374-390 (V, run) |
| Datetime column | date-only text refused; "2025-05-31 00:00:00" drops the last day | refusal message; no end-of-day rule | run (V) |
| Time zone | read in the column's zone; DST gaps refused; naive column zone not stated | _wall_clock_in_zone | filter_values.py:285-299 (V) |
| Empty result | not tested | unknown | not checked |
| Duplicate ids | metadata refused, data table passes | metadata only | file_check.py:109-116, id_completion.py:539 (V) |
| Id completion | union of ids over tables with is_entity_id: projects and log tables give each other fake lines, counts inflate | marker column | id_completion.py:5-14 (V) |
| Join fan-out | left join onto a log multiplies rows, totals double | 1:1 / m:1 validation exists, recipe maker's choice | join_diagnosis.py:24-25, 69-86 (V check, R risk) |
| Wording | "Samples removed" (entities, not rows); "Sample left-only/right-only" | none | export_handlers.py:2087; audit_steps_table.py:104-108; audit_log_use.py:25; blueprint_handlers.py:2206-2230 (V) |
| J16, J17, S10, S11 | only with metadata_schema; log recipe without metadata untouched | rule text | rules_data_analysis_recipe_structure.md:240-244 (V text only) |

## Detail
(a) Minimum in or beside each file: filter list (place, column, operator, value or range, closed ends, na choice, column type and zone); rows before and after; recipe key, data key, app version; for plots the filter printed ON the figure (subtitle); "No filter" stated as plainly; the filter block machine-readable (a recipe fragment) so it can be replayed (like the pinned reshuffle seed); each T3 file says "recomputed from T2 filtered" when relevant.
(b) Log recipe: no completion and no is_entity_id (E02 asks for it only with entity.population: a recipe choice, not a code change; not run); "rows removed" wording.
(d) D-0327 protection moves to the filter block; D-0179 kept (same logic); D-0016 source never changes either way, "no audit" only drops the reason (offer an optional note = the manager's question); D-0311/D-0361 protection lost, must be replaced by an always-visible banner.
User must be told: rows kept per filter, tables and plots recomputed, a filter on a summary does not change a total built before it, null and NaN handling, inclusive ends and end-of-day for datetimes, that a filter is on.
Not checked: empty result, Data Import notice counts, running J16-S11, NaN on a real recipe.
