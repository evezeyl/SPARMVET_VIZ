# Checklist: .claude/rules/rules_verification_testing.md (section 9, and the export tests named elsewhere)

**Complete: yes.** The file is a rule file and is NOT changed by this task.

| Element of the source | Where it went |
|---|---|
| Section 9 "Science must be correct: what the user sees and does is what the export contains" | section 1 |
| Section 9 "The export holds what the user validated": the Result plus the steps sent to audit with a reason; exploration is a sandbox, never changes a plot, never exported (D-0327) | section 1 (rules 1 and 2) |
| Section 9 "Any new view of the data needs the same source in the export bundle, and the keys/hashes used must be recorded in it" | section 1 (rule 6) |
| Section 9 "Edge cases in every test set", "Tests must be able to fail", "Do not leave things that should be gone" | not about export: stays in the test rules (applies to the export tests too) |
| Section 9 "A shared component is tested once" (D-1014) | not about export: stays in the test rules |
| Section 8 export browser test `test_export_download.py` in the fixed smoke set (D-0798) | not about the export format: stays in the test rules; the test is named in section 14 |
