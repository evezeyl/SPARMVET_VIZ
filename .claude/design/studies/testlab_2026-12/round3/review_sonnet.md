# Review (Sonnet) of data_matching_study.md: SOUND WITH CHANGES

## 1. Flags (reran home_cases.py and variant_proto.py; plus my own line-number test)
- Look-alike ids (U+200B, BOM inside, NFD Cafe, NBSP with strip off): CONFIRMED. Read as two ids, repeat check silent. Note: the NFD/NFC pair is only two ids if the metadata holds both forms.
- UTF-16 misleading "Column(s) not found": CONFIRMED. cp1252 smart quote: refused with "invalid utf-8", fine. CR-only: CONFIRMED refused/misleading.
- duplicate_ids wrong lines: CONFIRMED. File with a quoted line break in row 1: S1 reported on lines (2, 4), true lines are 2 and 6. The function counts rows, not file lines. A bug, as claimed. (Not a limit.)
- Excel damage silent (1.23457E+11, 2-Sep, 44806, 1.024 read as 1.024): CONFIRMED. 2023.0 not run in HOME by me beyond the study's output; the proto lists it as Excel-looking.
- Cleaning creates repeats: CONFIRMED (dup_after_trim: strip true gives S1 twice, detected; with strip false they stay two).
- Weak grouping: CONFIRMED. `S1-2`/`S12` and `S001`/`S01`/`S1` group together at "separator removed" / "leading zeros"; order of input does not change the result (True).

## 2. Decisions
- D-0707, D-0951, D-0593 to D-0596, D-0996, D-1159 to D-1164 all exist as DECIDED, EVE. The brief note "not yet in the ledger" is out of date for D-1159 to D-1164: the study should cite them as decided.
- D-0707 vs D-1161 tension: only partly real. D-0707 is about the LAB conversion script and says "trimmed where the recipe maker asks"; D-1161 (newer, her words) says leading/trailing spaces and odd characters "should be cleaned". So the newer line supersedes D-0707 for TEST_LAB, with no conflict for HOME. The REAL tension the study did not name is D-1161 vs D-0996 (trim stays the recipe's `strip`, app never changes an id). D-1161's own note says "check against D-0996". Resolution that fits both: TEST_LAB writes a corrected copy (not HOME); HOME keeps reading with `strip`. Question 1 should cite D-0996, not only D-0707.
- D-1164: HOME reads UTF-8 only; the study's "user names the encoding" agrees.

## 3. Sources and option B
- Source claims are plausible (OpenRefine clustering is syntactic; UAX #15 NFC; W3C advises against NFKC for matching; Excel 15 digits). Not independently re-fetched; X12 was read as abstract only, so it must not carry a claim. The 20% / 30.9% gene-name figures are the usual figures for Ziemann and Abeysooriya (not rechecked).
- Option B is sound: replay is byte-identical only if the invisible list, Unicode version and output writer (LF, no BOM, column order) are pinned and recorded, which the study does; nothing preselected and no copy while a group is undecided meets D-1160 ("user clicks to accept"). One shared reporting function is consistent with D-1161. Risks: (a) "automatic tier" cleans without a click, which is fine only because D-1161 asks for it, but it must be shown counted; (b) HOME must call the function only to report, with no cleaning (D-0595); (c) "no copy while undecided" can block a user who just wants end-space cleaning: allow writing with groups left "keep separate" explicitly.

## 4. Missed
- Duplicate ids in DATA tables (silent) and in the metadata after cleaning: the study notes it but not who decides rows to keep.
- Header cleaning vs recipe `original_name`: renaming a header in the copy breaks the recipe match; the copy must keep headers the recipe expects, or report the mapping.
- Decimal comma conversion changes values (not only ids): needs the same per-column choice and a changes.tsv entry.
- Mixed encodings inside one file; Excel `.xlsx` input (D-1162 lists it) not covered by this study.
- The set check (D-1160) acts across files; the study groups values per file set but does not say how a group spanning metadata and data is shown.

## 5. Questions for Eve (merged, 6, by what blocks most)
1. Trim end spaces in every cell of the copy, with HOME still using only the recipe's `strip` (D-0996)? Rec: yes, in the TEST_LAB copy only; every cell, ends only.
2. Fixed invisible-character list removed and NFC applied automatically, never NFKC? Rec: yes.
3. HOME's warning: capitals (D-0951) and invisible look-alikes together, same function and words as TEST_LAB? Rec: yes; other levels stay in TEST_LAB.
4. May the copy be written while some groups are "keep separate"? Rec: yes; only an undecided group blocks.
5. Replay on a changed file: reuse decided values for exactly the same values, ask for new groups? Rec: yes.
6. Record the UTF-16 misleading message as a limit and the duplicate_ids line numbers as a bug, with fixes in HOME (not TEST_LAB)? Rec: yes.
