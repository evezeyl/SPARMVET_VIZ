# Questions for Eve

Owner: the coordinator.

**Rules (short).**
- A question is listed here only when the ledger (`.claude/knowledge/decision_ledger.md`) does not answer it. Search the ledger first and name the lines checked.
- Only Eve decides. Until she answers, the build goes on with the recommendation, marked PROVISIONAL.
- When Eve is answering, no agent writes in this file. Agents write here only after she says she is done.
- Her answers go to the ledger. They never stay only here. An answered item is removed from this file once the ledger has it.
- Sections with no open question are not listed.

## HOME, not blocking

### 161. Table ids with Nordic letters (asked 2026-12-12)

A table id with æ, ø or å passes the recipe check. But the default marker column `<table id>_not_in_original_data` must be ASCII (check E06), so the refusal's suggested example is refused again. Source: `tmpAI/reports/nordic_chars_builder.md`, defect 2.
Options: (a) table ids must be ASCII, refused at the recipe check with a plain message; (b) the default marker is built from an ASCII form of the id (å to aa, ø to oe, æ to ae).
Recommendation: (a). Table ids reach file names, stored tables and Windows paths; the visible name (`ui_label`) keeps the letters. Alternative: (b).
Your answer:

### 162. Export bundle name with Nordic letters (asked 2026-12-12)

The bundle label keeps only A-Z, 0-9, `_` and `-`. So "Åse" and "Øse" both become "_se". The time stamp keeps the bundles apart, but the label does not tell them apart. Source: `tmpAI/reports/nordic_chars_builder.md`, defect 3.
Options: (a) keep the rule; (b) transliterate (Åse to Aase); (c) keep the letters (UTF-8 zip names, a risk with old Windows tools).
Recommendation: (b) transliterate. Alternative: (a) or (c).
Your answer:

## Other (records, documents, process)

### 163. The archive folder `.claude/outdated/` and the rule that git history is the record (asked 2026-12-12)

D-0769 and D-0770 move the old wording of an overwritten rule into `.claude/outdated/` (in the repository; `rules_legacy_management.md` section 2b). The answer to item 157 (ledger D-1255, D-1256) says obsolete documents are removed from the repository and kept only in the git history.
Question: does `.claude/outdated/` stay, or is its content removed too (after checking that it is pushed), so that old wording is found through git history only?
Recommendation: remove `.claude/outdated/` the same way after checking it is pushed, and change rule 2b so that the old wording is simply deleted (the commit message names what replaced it). Agents then cannot read old rules by mistake.
Alternative: keep the archive folder as it is.
Your answer:

## Counts

2026-12-12: open items 3 (161, 162, 163). Items 154, 157, 158, 159 and 160 are answered and in the ledger (D-1250 to D-1256). Ledger total 1260: EVE 1237, AGENT 16, NOT STATED 3, REVIEW SESSION 4 (the same split as the header of the ledger). D-1257 and D-1258 come from the coordinator chat of 2026-12-12, not from an item of this file. D-1259 and D-1260 (the ADR log folded into the design documents; the structure of the design consolidation) come from her chat answer of 2026-12-12, not from an item of this file.
