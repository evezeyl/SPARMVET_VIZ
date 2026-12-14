RETIRED 2026-11-28: every open question moved to FOR_EVE/QUESTIONS.md (ids Q-...); answered ones are in the ledger.

# For the owner's return: the questions that do not block a build (started 2026-11-26, night)

## FIRST, one yes that only you can give (2026-11-27)
The statistician viewpoint (`panel-statistician`) is built on a branch and NOT merged. Its own task says it is put in place only on your yes typed in the coordinator session; the order reached me as a relay. Type "yes, merge the statistician agent" in the coordinator session to release it. The lines of the guard hook and of `CLAUDE.md` that only you change are in `tmpAI/status/PANEL_STATISTICIAN_LINES_FOR_HER.md`.

One list, fewest first by what each touches. Each has options and a recommendation. Until she answers, the build goes on with the recommendation, marked PROVISIONAL in the code and the rule files. A question that really holds a slice is NOT put here: it goes to the review session at once.

## A. The new Audit flow (built on the recommendation)
| # | Question | Options | Built as (provisional) |
|---|---|---|---|
| 1 | A restored session with audit steps: which item is shown first? | the first plot of the recipe / the plot she last had open (not saved today) / nothing, "choose a place" | the first plot, with the band saying "Restored session: N audit steps are applied" |
| 2 | Leaving Audit mode: does Exploration follow the plot last shown in Audit? | keeps its own tab / follows | keeps its own tab |
| 3 | Several places chosen: which is shown? | the first clicked / the first in the order of the data | the first clicked; the title says "N other places chosen, not shown" |
| 4 | She shows table A, builds a condition, then chooses B without pressing "Show", and tries | refuse with "Show your selection first" / build anyway and check the condition fits B | refuse with that sentence |
| 5 | The label of the button that displays the selection | "Show selection" / "Show" | "Show selection" |
| 6 | Column drops in Audit mode | only at a plot's Result data (T3) first, other places later / every place at once | at T3 first |
| 7 | The words of the three states | as proposed ("Original (as read)", "Audited: your applied steps", "TRIAL: with the step you are trying. Not applied, not saved, not exported.") / hers | as proposed |
| 8 | What the right panel lists while a TABLE is shown | the steps written at that table or above it on its path / all steps | at that table or above it |
| 9 | The mode toggle beside the recipe title replaces the older record "at the left of the group tabs" (ADR-099 point 2) | confirm | built |
| 10 | The number of ids the human view of the audit log shows per place, and the limits and words of the size warning | proposal in `tmpAI/panel/audit_log/DESIGN_FOR_THE_OWNER.md`, last sections | not built (the log build waits) |

## B. The lineage panel (built; she has not looked yet)
| # | Question | Options | Built as |
|---|---|---|---|
| 11 | The headings above the map | "Original tables / Level 1, 2, ..." (a column is a level, not a tier: the demo has a column that mixes tiers) / a layout that really groups by tier (needs arrows inside a column) / no headings, a legend of the tier colours | "Original tables / Level N" with a hover text |
| 12 | The wording of rows with no value in a filter step | A "rows with no year are removed" / B "rows with no year record are removed" / C "rows where year is missing are removed" / D "an empty year does not pass" | B |
| 13 | A whole decimal typed for a decimal column | shown "2024" / shown "2024.0" | "2024" (display only; nothing stored changes) |
| 14 | A short tag for what a joined table is made of ("= A + B + meta") | add / leave | not built |

## C. Records, the model and the cleanup
| # | Question | Options | Recommendation |
|---|---|---|---|
| 15 | The re-base before export (two decided lines: the export of an audit is refused until the user re-bases after a change of the original; a broken step blocks the export). Nothing builds it and the place model changes its shape | keep as decided and build it in the new flow / replace: the trial already shows a step that cannot run, and the export already refuses when a step cannot be written / decide after the demo | decide after the demo; the task is back in the list |
| 16 | One ordered list of all steps of a table (recipe steps and audit steps together, the insertion point visible, counts per table): still wanted beside the lineage panel and "My adjustments"? | yes / the panel and the list cover it | ask after she has used the new flow |
| 17 | The export refuses when an audit step cannot be written as a recipe step (the builder's choice) | refuse (as built) / leave the plot out and name it | refuse |
| 18 | The 406 dated audit reports under `.claude/logs/` | leave (they are the archive; a rule says logs are never replaced) / move the processed ones to outdated | leave |
| 19 | UML: "(PROV.)" in six names; the eight components that exist in both models (linked by a tag today); the redraws of HOME-VIEW-MATRIX and HOME-AUDIT-GUARDRAILS; merge the two HOME wireframes | | after the demo |
| 20 | `CLAUDE.md`: add the page "what is true now" to its table of design files (agents may not edit that file) | the line is in the records report | hers to add |

| 21 | Two browser tabs on the same recipe and data share one audit folder: an apply in one tab can change what the other tab's remembered result reads (existed before today; found by the review of the trial engine) | a key check each time a stored audit table is read (a mismatch says "this table was rebuilt by another session, reload") / an audit folder per session (costs rebuilding) / leave | the key check, built with the slice that wires the trial into HOME |
| 22 | Two app processes sharing one user place: at start, the clean-up of tried steps removes every trial folder, also another process's | a mark of the process in the folder name / separate user places per process / leave (no such deployment today) | leave until a deployment needs it; noted in the code |
| 23 | The boundary rule says agents strictly respect `.aiignore`; the archive is now ignored, but a manifest in it is meant to be read when a task names it | add one sentence to the rule file / leave | add the sentence <!-- audit:allow-old-word --> |

## C2. New from slice 3a (the shown item; built, in review 2026-11-26 evening)
| # | Question | Options | Built as (provisional) |
|---|---|---|---|
| 24 | A real fault was found and fixed: audit steps of one recipe were applied to a table of the same name in another recipe after a change of recipe (38 rows shown where 42 are built, with no word). On a change of recipe, what happens to the steps? | set aside for their own recipe and back when she returns to it, with a notice / emptied, with a notice | set aside (an existing test already expected them back) |
| 25 | "No recipe selected at app start": you said yes; NOT built. It changes how every recipe opens (14 readers take "the first recipe" as default; the test deployment names no default, so every browser test opens the first recipe today) | build it as a slice of its own after the demo flow (about 1 session) / before / drop | after the demo flow; the plan is in the task HOME-NO-RECIPE-AT-START |
| 26 | Until the step bar exists: "Send to Audit" and the column drop are offered only while the Result data (T3) of the OPEN plot is shown; a step at a table is written from the lineage button, with the table chosen but not shown | accept as interim / refuse there too (then no step at a table until the step bar) | interim |
| 27 | A restored session shows the open plot (not "the first plot of the recipe" as question 1 proposed), so that the band agrees with the plot area | open plot / first plot | open plot |
| 28 | A plot tab that is already open cannot be clicked to show its plot again (after a table was shown): she uses the plot's square in the lineage | accept until the tabs go (next slice) | accepted |

## C3. New from slice 3b (one plot area in Audit mode; built, in review)
| # | Question | Options | Built as (provisional) |
|---|---|---|---|
| 29 | While a TABLE is shown, the plot area holds a note ("No figure: <table> is a table, not the Result data (T3) of a plot", then the names of the plots built from it) and no plot is "open", so "Send to Audit" is not offered there | as built / keep the last plot in the area beside the table | as built: a step is never written at a plot she is not looking at |
| 30 | Pending steps written at a place the right panel does not list: one line says "N pending steps written elsewhere and not listed here" | one line / list every pending step in every view | one line (goes away when the staged cards go) |
| 31 | The session panel (left) redraws on any change of the HOME state and closes a session group she had opened (existed before; found now) | fix it so that it redraws only when sessions change / leave | fix, a small task after the flow |
| 32 | The words of the plot area: "Plot shown: <name>", "Table shown", "To see a figure, choose a plot in Path of the data and press Show." | as built / hers | as built |

## C4. New from FLOW-1 (Try a step before applying; built, in review 2026-11-27)
| # | Question | Options | Built as (provisional) |
|---|---|---|---|
| 33 | While a trial exists, how does she look at the other items it changes? Choosing a place in the lineage changes the places chosen, which ends the trial | "Show" buttons inside the trial panel, one per place and per reached item / choosing in the lineage does not end the trial | "Show" buttons in the trial panel |
| 34 | While a trial exists, showing another item does not clear the condition (it would end the trial the moment she looks at its effect); it is cleared when the trial ends and another table is shown | as built / clear at once | as built |
| 35 | Where the trial panel sits and its words ("Try", "Discard", "the step removes N rows of M here", "What these places reach: ...") | under the Filters buttons (as built) / near the preview title (comes with the step bar) | under the Filters buttons until the step bar |
| 36 | A step that removes no row (for example "!=" with rows of no value kept) says so plainly and the item is not shown as a trial | as built | as built |

## C5. New from FLOW-2 ("User verified", the reason, "Add to audit pipeline"; built, in review 2026-11-27)
| # | Question | Options | Built as (provisional) |
|---|---|---|---|
| 37 | The time written with "User verified" | the moment she ticked / the moment of "Add" | the moment she ticked |
| 38 | A new Try of the same condition at the same places: are the ticks kept? | reset at every Try / kept when nothing changed | reset |
| 39 | The reason she typed, when a trial ends without being added | kept as a draft for the next trial / cleared | kept until an Add |
| 40 | The amber "Pending" badge is on from the start of Audit mode with nothing pending (existed before) | remove it with the staged cards (next slice) / keep | remove with the staged cards |
| 41 | Removing an applied step needs no reason and now saves the session at once (before, a Restore brought the removed step back) | as built | as built (the reason of a removal comes with the audit log: you said none is needed) |
| 42 | Two tabs on the same recipe and data: each now rebuilds its own audited tables when the other has changed them (correct, slower) | as built / an audit folder per session | as built (answers point 21) |

## C5b. New from FLOW-3 (the old way removed, one rename; built, in review 2026-11-27)
| # | Question | Options | Built as (provisional) |
|---|---|---|---|
| 43 | The name of the one list of audit steps in the app's state and in the session file | `audit_pipeline` / `audit_steps` (already the name of a recipe key, so it would be confused and a guard test refuses it) | `audit_pipeline` |
| 44 | Session files saved before this change (format 5) are refused as a whole, never converted (your rule), also a session with no audit step: its group shows in the panel with one line and a delete button | as built / let a session without audit steps through | as built. Your own old session files (in each deployment's user place, `_sessions/`) will be refused after the merge: delete them from the panel or by hand |
| 45 | A column drop is tried and added like a condition, but only at a plot's Result data (T3), as before | T3 only for now / every place | T3 only (it is a row of the limits page) |
| 46 | The file names of the export and the session (`t3_steps.yaml`, `t3_<time>.json`) still say "t3" though they hold steps of every tier | rename later with the audit log / keep | keep for now |
| 47 | The expiry of the "removed" notes in the rule files | "Phase 40" (the builder's guess) / a date | to set |

## C5c. New from the step bar (built, in review 2026-11-27 night)
| # | Question | Options | Built as (provisional) |
|---|---|---|---|
| 48 | The step bar is built above the preview title (what it acts on, the step in words, one Try, the fold-out with the places, "User verified", the reason, "Add to audit pipeline", Discard, the column drop). But the FORM that builds a condition (column, operator, value) could NOT be moved into it: it stays in the Filters panel on the left. Moving it between the panel and the bar at each mode switch made the browser report duplicate elements | (a) leave: build the condition on the left, try and add in the bar / (b) ONE form in the bar in BOTH modes, the Filters panel then says one line (this changes Exploration: its form moves above the table) / (c) a two-step mount at each mode switch (works in principle, slower at the switch, about one more session, risk for the typed value) | (a). My recommendation: use it as it is in your manual test, then choose; (b) is the cleanest if you accept the change in Exploration |
| 49 | In the bar, "Try" is shown but disabled with one sentence saying why, when it cannot run (before, the button was hidden) | as built / hidden | as built |
| 50 | A plain switch "Condition on rows / Drop columns" (one kind at a time) | as built / tabs | as built |

## C5d. New from the Restore guard and the gaps page (built on a branch, in review 2026-11-28)
| # | Question | Options | Built as (provisional) |
|---|---|---|---|
| 51 | A session file that lacks the hash of a data file (on either side) at Restore | refused, "could not be compared" / warned and restored (as before) | refused |
| 52 | A session saved on an EDITED version of the same recipe (same name, other content): today a warning, then its steps are applied | keep the warning / refuse like other data (an edited recipe is another recipe) / refuse only when a step's place or column no longer exists | not changed; your call |
| 53 | Is a table that is empty on purpose ever valid? (It decides whether a data file that reads as zero rows can be refused at upload and at start) | never valid: refuse / valid: warn only | not built |
| 54 | STILL OPEN, proven by a test: in a RUNNING session, when a data file is replaced while audit steps exist, the steps stay and the next save puts them under the new data. Your rule says an audit is tied to its data | fix next: steps set aside for their own data, an empty audit on the new data; only a metadata change keeps them | the next HOME slice |
| 55 | The gaps page gives a recommendation per gap (`.claude/design/home_guardrail_gaps.md`): seven need your decision (the upload store by hash; zero-row files; the pair-table ids; the plot-id check at start; two processes on one user place; the one-row join; the running-session rule) | read the summary table at its top | none built except the Restore guard |

## C6. Registered on your order, not started (channel block M715, 2026-11-27)
A research goal for AFTER HOME and the Gallery: how to make the unfinished prototype available to colleagues for testing, safely. To study: a local clone with a locked install; a rootless container run with Apptainer; a small hosted demo; what assurance a system administrator needs; the restrictions of the app itself; a new verification of the risk that a recipe expression is evaluated as code (AR1). Task name: PROTOTYPE-SAFE-SHARING-STUDY (written into the task list with the records pass after FLOW-3). No question for you now.

## C7. Registered on your order (channel block M716, 2026-11-27); studies and plans, nothing built
- Addenda to the prototype-sharing study: a `panel-security` viewpoint is to be created (its merge waits for your word typed in the coordinator session, like the statistician); the app installed and working inside a rootless image; the check that no malicious code runs through a recipe is a first-class point; the existing Dockerfile is a placeholder and gets a plan, not a build.
- A HOME study for the demo, after the HOME build tasks and before the Gallery: a recipe with no default data, a small dataset uploaded, then a much larger one, and going back to each dataset's session. You get one short page with a recommendation, through the review session. Known already and central to it: Data Import replaces the recipe's data file in place with no copy, so the small dataset is gone from the app when the large one is uploaded.

## D. Parked by her (no answer needed now)
A way for a recipe to assert the number of rows of a table (exactly one row for your information table): after the demo, because it changes the recipe format; until then nothing warns when such a table has two rows (every row doubles) or none (the table empties), and it is on the limits page. The recipe switch (original or audit recipe): after the demo. The audit log build: when the quota allows. How a deployment says it is shared: with the deployment study. A recipe of tables only: kept refused.

## E. Waiting in the task list
139 open tasks wait for her (deployment and data about 12, export 8, the Gallery and documentation 5, about 25 that need her yes to edit rule or ADR text, studies, housekeeping). They are in `.claude/tasks/tasks.md`, each with a plain line "waits for"; the question files of 2026-11-26 are in this folder. Proposal: a few sittings by cluster after the demo, not one at a time.
