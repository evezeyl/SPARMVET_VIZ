# Checklist: `.claude/design/studies/blueprint_2026-12/round2/design.md` (795 lines, revision 6, 2026-12-10)

**Complete: yes, section by section.** Method: every heading and subsection of the study was read (the study is the base of the new page: its sections 1 to 12 keep their numbers in the page, the text is copied with `MINE` renamed `PROPOSAL`, the state of each slice added, and the two OPEN items closed). "Page n" is the section of `.claude/design/spaces/BLUEPRINT.md`. The study is not edited or deleted here (D-1258); it goes only together with D-1255 and the repointing of its 24 code files and 4 tests to the page.

| Study | Element | Disposition | State |
|---|---|---|---|
| header, revisions 1 to 6, tags, evidence labels, scratch scripts, governing lines | the history of the review rounds and the tag set (DECIDED, CONFIRM, MINE, OPEN) | page 0.1 (tags; MINE becomes PROPOSAL); the revision history stays in the study | history |
| 0 flags F1 to F11 | findings of the study | page 0.4: the table copied, plus a table of where each stands now | see page 0.4 |
| 1.1 import rule (D-1136) | the layered rule of what BLUEPRINT may import | page 1.1 | DECIDED D-1136; built (slice S1) |
| 1.2 where the shared build lives (D-1137, option a) | `app/shared/` | page 1.2 | DECIDED D-1137; built (S7 to S9) |
| 1.3 the draft and its text store (D-1139, option A) | text edits at the YAML reader's positions, re-read check, property test | page 1.3 | DECIDED D-1139; built (S10) |
| 1.4 the edit list and undo | whole-session undo, journal on disk, redo | page 1.4 | PROPOSAL (inside D-1144); built (S12) |
| 1.5 where each piece lives | table of modules and layers | page 1.5 | PROVISIONAL; checked against Clear Lines |
| 1.6 import-boundary test | the rules and the allow-list | page 1.6 | D-1136; built (S1); the allow-list shrinks at S21 |
| 1.7 fit with the renewal | the pieces that the renewal (WORKBENCH) reuses | page 1.7 | CONFIRM |
| 2.1 how the forms are made | `recipe_forms.form_of` | page 2.1 | PROPOSAL; built (S11) |
| 2.2 element table | every element of `recipe_spec.yaml` and its form | page 2.2 | DECIDED D-1105, D-1140; built (S11) |
| 2.3 what the spec lacks (D-1140) | `keys:` blocks, parameter `help`, `actions_at` | page 2.3 | DECIDED D-1140; built (S11) |
| 2.4 tests | the four tests of the forms | page 2.4 | built (S11) |
| 2.5 input fields (D-1153) | proposal from the file, type, delete; only for a table with none (D-1200); leading zeros as text (D-1188) | page 2.5 | DECIDED D-1153, D-1188, D-1200; built (S11c, S11d) |
| 3 places and steps | place rules; branching (D-1145, D-1149); copy of steps | page 3 | DECIDED D-1145, D-1149; headless built (S12a); the map S19 open |
| 4 preview | preview service on `app/shared/build.py`, own folder; cost; information BLUEPRINT gives (D-0374, D-0376) | page 4 | DECIDED D-1137; not built (S13) |
| 5 checks | build profile after each change; "What HOME would say"; Gallery check; problem-to-form | page 5 | DECIDED D-0009, D-0079; built (S14) |
| 6.1 own place and sessions (D-1144, D-1142, D-0847) | the folder, the journal, the cost of writing each change at once | page 6.1 | DECIDED D-1144; built (S12); the cost measured (170 to 210 ms, BP-S12) |
| 6.2 export for HOME (D-1134, D-1142) | export only when the check passes; dated name; example data; id clash warning | page 6.2 | DECIDED D-1142, D-1148; not built (S15; S15a built) |
| 6.3 import of a recipe (D-1105) | import never writes the original | page 6.3 | DECIDED D-1105; built (S12) |
| 6.4 export and import of a session | the zip; no key, no absolute path | page 6.4 | DECIDED D-1105; form PROPOSAL; built (S12) |
| 7 Claude panel | what the helper is | page 7 | DECIDED D-1138, D-1143 |
| 7.1 recipe agent | short instructions plus the detail at the place; `--setting-sources ""`; the app's part cannot be removed | page 7.1 | DECIDED D-1138, D-1141, D-1150, D-1204; the instructions built (S16a); the adapter not built (S16) |
| 7.2 proposals and tests | edits in a fixed form; fake CLI and API tests | page 7.2 | PROPOSAL; not built (S16) |
| 7.3 on or off, and the key | the two gates, the key, `users`, `backends` | page 7.3, 13 | DECIDED D-1143, D-1146, D-1151, D-1152, D-1157; not built (S16b, S16c) |
| 8.1 the screen | foldable side panels, centre for the table, plot, recipe text, problems | page 8.1, 13 (the text tab and the edit flag) | PROPOSAL (D-1105 suggestion); not built (S18) |
| 8.2 the words | the texts at the key moments | page 8.2 | PROPOSAL, waits for Eve (S17) |
| 8.3 seeing the detail (D-1154) | summary per action, engine help from `wraps` | page 8.3 | DECIDED D-1154; built (S11b) |
| 9 retiring the old code | the table of old files and what replaces them | page 9; the state in 18 rows 1 to 5 | DECIDED D-0885, D-0031; open (S21) |
| 10 slices | the table S1 to S21, D1, D2 with proofs | page 10, with a State column; plus S11d and BP-S12d in 16 | tasks.md |
| 11 questions Q1 to Q7 | answered, with items 112 and 113 open | page 11 as history; 112 and 113 closed (D-1156 replaced in part by D-1225; D-1157) | DECIDED |
| 12 build plan | steps 1 to 11 and what remains to prove | page 12 with a state paragraph | PROPOSAL |
| appendix | sample of the agent's instructions | page, last section ("Appendix"); the live text is `config/ui/agents/recipe_agent.md` and `recipe_agent.generated.md` | CONFIRM |
