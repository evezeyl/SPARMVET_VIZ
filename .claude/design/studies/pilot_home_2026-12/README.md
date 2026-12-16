# Pilot-user HOME study (2026-12-16): feasibility, and the choices to ask before the build (decision D-1369)

This study is the pilot-user HOME: a reporting filter for one deployment, switched in the deployment settings, never on screen. Its build comes after BLUEPRINT (D-1369); task PILOT-HOME, low priority.

## Is it feasible, and how?

Yes, feasible. The engine already exists and is tested (the audit copy, `app/modules/audit_view.py`; `app/tests/test_audit_view.py`), and a date range is supported.

The panel recommended option B: a switch on the current HOME, with a separate store for the view filters and the audit view code reused. The costs the architect states (reasoned, Sonnet hours): B 40 to 65 h; A (a separate HOME module) 70 to 115 h, of which 30 to 50 h is first extracting the HOME core out of `home_theater.py`; C (audit steps without a reason) is rejected because it removes the audit gatekeeper. B in slices: engine 6 to 9 h, state and handler 12 to 18 h, configuration 6 to 10 h, export 12 to 18 h, browser tests and docs 6 to 10 h.

The scientist's conditions for it:
- a filter block (place, column, operator, value, missing-value choice, keys) is written in every exported file, so that the result can be replayed;
- an active filter is always visible, and the filter is printed on the plots;
- the log recipe turns off the id completion and the "samples" wording (rows are counted, not entities).
The traps the scientist lists: a filter on a summary column does not change a total built before it; null and NaN are handled differently by the operators; date ends are inclusive by default; a datetime value written as a date drops the last day.

The user viewpoint:
- one default place, set by the recipe maker, where the filter sits; the screen says when a table has no such column ("2 of 9 tables have no Project column and are shown unfiltered");
- a permanent bar, "Showing: ... 412 of 5,230 rows", with Clear buttons; no pop-ups;
- no tier, audit or place words on this screen; the export name and title say that a filter is on.

Conflicts with decided lines (to be confirmed by Eve, not decided here): D-0327 (exploration changes no plot and is never exported), D-0311 (filters cleared when the tier changes), D-0361 (cleared on a mode switch), D-0005 (export rule). See `DECIDED.md`.

## Open choices to ask before the build

1. Where the filter is placed: the default place set by the recipe maker, a list where she chooses, or "this table and everything built from it".
2. The download buttons: one button per item, or a drop-down with one button.
3. The name of the mode (the screen words are PROVISIONAL).
4. Whether the bundle exports the filtered view (the architect's open point for Eve).
5. The id naming of the view steps (a naming decision for the code).

## Files of this study

- `DECIDED.md`: the decided lines and the code facts the pilot would touch (scout report).
- `user.md`: the user viewpoint.
- `scientist.md`: the scientist and data scientist viewpoint.
- `architect.md`: the architect viewpoint, options A, B and C with costs.

The scratch folder `tmpAI/panel/pilot_home/` holds the original scout run and its script (`sci_check.py`, not kept here).
