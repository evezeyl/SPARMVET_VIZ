# Checklist: `.claude/rules/rules_data_engine.md` (CONSOL-RULES-SPLIT, D-1260)

Method. The file (108 lines) was read in full. Sections 2 to 7 are rules for agents (MUST) and stay unchanged; section 1 is the design of the lifecycle, the stored tables, the keys, the build, the trial and the opening, which `.claude/design/data_engine.md` holds (the checklist `consolidation/data_engine/rules_data_engine.md.md` maps each line of section 1 to a section of that page; names without a page home were carried to its section "Code names and carried statements from the rules files (D-1260)"). Five rules for agents inside old section 1 were kept as bullets: the Instruction, the Bifurcation Point Rule, "every writer and reader asks the helper", "never reuse an anchor by file name alone", and the ban on a second definition of the shared build in HOME (sentences copied as they were). The citation "ADR-035" of section 5 was wrong (ADR-106) and is corrected.

| Lines | Starts with | Class | Destination | Where / why |
|---|---|---|---|---|
| 1-12 | --- | A | rules file | stays in the rules file (a rule for agents or a marker that must stay) |
| 13-47 | 1. The 3-Tier Tree Data Lifecycle | C | .claude/design/data_engine.md | data_engine.md sections 2 to 4 and 6 to 11 (all of old section 1 is there, per consolidation/data_engine/rules_data_engine.md.md); five rules kept in the rules file |
| 48-90 | 2. Wrangling Decorator Standards (The Law of Decorators) | A | rules file | stays in the rules file (a rule for agents or a marker that must stay) |
| 91-91 | 5. The Polars Parity Mandate (ADR-035) | C | .claude/design/data_engine.md | section 5: Polars parity: rule stays; wrong ADR-035 citation fixed (ADR-106) |
| 92-109 | To ensure the SPARMVET pipeline remains a "State of the Art" analytical engine,  | A | rules file | stays in the rules file |
