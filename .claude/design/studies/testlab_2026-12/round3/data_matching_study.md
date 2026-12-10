# TEST_LAB round 3: data-matching problems and the helper (scientist, data scientist)

2026-12-10. Runs: `tmpAI/panel/testlab_study/scratch/round3/` (`home_cases.py`: HOME's read; `variant_proto.py`: grouping). Labels: V = run, R = read, X = source (end), Re = reasoned. D-1159 to D-1164 are taken from the brief; they are not yet in the ledger.

## Flagged first

1. **Invisible variants: two samples that look identical** (V). With `strip: true`, `S1<U+200B>`, `<U+FEFF>S1`, NFD `Café` stay distinct; the metadata repeat check (`id_completion.py:434`) misses them; no warning.
2. **UTF-16 file** (Excel "Unicode text", X5): refused with "Column(s) ... not found", not with "encoding" (V). This is not on `current_limits.md`.
3. **Excel damage that cannot be undone reads silently** (V): ids `1.23457E+11`, `2-Sep`, `44806`. `1.024` (thousands dot) is read as 1.024.
4. **Bug** (V): `duplicate_ids` reports lines 2, 3 when the repeat is on file line 4 (a quoted cell holds a line break). Its docstring promises the line numbers of the file.
5. **Cleaning can create repeats**: `S1` and `S1␠` become `S1` twice (V). The checks must run again on the copy.
6. **Two keys merge different samples** (V): removing separators groups `S1-2` with `S12`; removing leading zeros groups `S001`, `S01` and `S1`. They may only give weak suggestions.
7. **D-0707** trims "where the recipe maker asks"; Eve now says end spaces are cleaned. Its dropped empty lines shift line numbers: the change list keeps the originals.

## 1. Catalogue

| Problem | Example | Why (source) | HOME today | Fix |
|---|---|---|---|---|
| End spaces | `S1␠` | inconsistent entry (X12) | strip: trimmed; no strip: 2 ids (V) | auto |
| NBSP, odd spaces | `S1<NBSP>` | web paste | as spaces (V) | auto |
| Zero-width, inner BOM, soft hyphen | `S1<U+200B>` | paste, joined files | kept (V) | auto, fixed list |
| NFC/NFD | `Café` | canonically equal (X6) | 2 ids (V) | auto NFC; never NFKC, which "removes meaning" (X7) |
| BOM, CRLF; CR-only | - | Excel, Windows, old Mac | copes; CR-only: 0 rows or misleading (V) | auto |
| Latin-1, cp1252, UTF-16 | `é`, `“` | Windows, X5 | refused; UTF-16 misleading (V) | user names it |
| Mojibake | `NorgÃ©` | wrong decode earlier (X8) | silent (V) | suggest |
| Header spaces/case | `sample_id␠` | - | refused, expected header named (V) | trim auto; case suggest |
| Case | `S1`/`s1` | - | 2 ids, no warning (V; D-0951 unbuilt) | suggest |
| Dashes, separators | `S–009`/`S_009`/`S009` | autocorrect; confusables (X9) | only "not in metadata" (R `id_completion.py:395`) | suggest (no separator: weak) |
| Leading zeros | `001`/`1` | Excel (X3) | 2 ids (V) | user; width unknown |
| Name turned into a date | `SEPT2`→`2-Sep` | 20% (X2a), 30.9% (X2b) of papers; Excel default (X3) | silent (V) | flag; retype from the source |
| >15 digits, sci notation | `1.23457E+11` | X3, X4 | silent (V) | flag; cannot be undone |
| `2023.0` | - | Excel | Int64 refused; String: 2 values (V) | suggest per column |
| Decimal comma, thousands | `0,5`, `1.024` | locale (X10) | refused; `1.024` silent (V) | suggest per column |
| Missing words | `N/A`, `na` | - | String keeps them (V) | list; recipe `null_values` |
| Synonyms | `Norway`/`NO`/`Norge` | instance conflicts (X11); clustering is syntactic (X1) | silent | list with counts; user maps |
| Repeats | - | X11 | metadata refused; data silent (V) | identical rows: suggest; differing: user |
| Line break in a cell | `"Nor⏎way"` | Alt+Enter | read; wrong lines (V) | suggest a space |
| Empty or tab-only lines | - | Excel | listed as lines with no usable id (V) | auto drop (D-0707), lines mapped |

## 2. Proposals

**Shared function** (`libs/utils`, changes nothing): `value_variants(values with file, column, line) -> groups`. Each group has a level (invisible, case, dash, separator kind, separator removed, leading zeros), its members, counts and lines. Sorted; input order does not change it (V). HOME calls it on ids *as read* for the D-0951 warning. TEST_LAB calls it on raw values for suggestions. One fixed, versioned invisible list (Unicode 16.0.0 recorded, V) serves HOME's warning words and TEST_LAB's automatic cleaning.

**A. Clean and report.** The automatic tier: the encoding the user named, NFC, the invisible list, NBSP to space, end trim, line ends, BOM, empty lines. A grouped report; the user edits the sources. No "accept" (brief).

**B. Clean, then grouped suggestions (recommended).** The same automatic tier, counted with lines. Groups come strongest first, each with "use `S009` for all / keep separate / type a value". **Nothing is preselected**, and no copy is written while a group is undecided. An id choice covers the id column of the set; a field choice covers its own column only (`NO` in `country` is not `NO` in `carbapenemase`). The checks run again on the copies.

**C. B plus edit distance and vocabularies.** "Many false positives" (X1); for ids, the earlier 0.75 mis-pairing (INV 3.2).

**Words on screen (B):**
- "Cleaned automatically in 3 files: 14 end spaces, 2 non-breaking spaces, 1 zero-width character (metadata line 9), 3 empty lines removed. Nothing else changed."
- "Only capitals differ: `S010` (metadata), `s010` (amr line 12). Choose one or keep them separate; HOME treats them as two samples."
- "After cleaning, `S1` appears twice in metadata (lines 2, 3); HOME will refuse it."
- "`2-Sep` (mlst line 5) looks like a name Excel turned into a date. It cannot be recovered here: correct it from the source."

**Output:** `<file>.tsv` (UTF-8, LF, no BOM); `changes.tsv` (file, original line, new line, column, before and after with invisibles shown as `<NBSP>`, rule, automatic/user); `choices.yaml` (versions of the tool, the rules and Unicode; each input's sha256 and named encoding; each group's members and decision; the number choices per column). **Replay:** same inputs and choices, byte-identical copies. On a changed input, choices apply only to the exact values listed; new groups wait; the sha256 difference is stated.

## 3. Tests that can fail

- Replay gives byte-identical copies, whatever the input order.
- NFC is idempotent; `²` and full-width digits stay unchanged (no NFKC).
- The original line numbers survive dropped lines and cell line breaks.
- No copy is written while a group is undecided.
- A field choice does not reach another column.
- `S1-2`/`S12` and `S01`/`S001` are never in a strong group.
- A repeat created by cleaning is reported.
- HOME and TEST_LAB import the same function, and HOME's frame hash is unchanged by the warning.
- A named encoding that fails is refused (no replacement characters); cp1252 and Latin-1 differ at byte `0x93`.
- Breaking `invisible()` makes tests fail.

**Recommendation: B.** Eve's request (counted cleaning, suggestions accepted per group), no defaults, replayable. A gives no help; C pairs ids falsely.

## 4. Questions for Eve

1. Trim end spaces in every cell, or only in ids (D-0707: "where the recipe maker asks")? Rec: every cell, ends only; inner spaces never collapsed automatically.
2. Remove the fixed invisible list and apply NFC automatically; NFKC never? Rec: yes.
3. HOME's warning: capitals only (D-0951), or invisible characters too? Rec: both; the other levels stay in TEST_LAB.
4. Drop empty lines with the original numbers kept? Rec: yes.
5. Replay on a changed file: reuse the decided values and ask for new groups? Rec: yes.
6. File flags 2 and 4 as a limit and a bug? Rec: yes.

## Sources
X1 [OpenRefine clustering](https://openrefine.org/docs/technical-reference/clustering-in-depth); X2a [Ziemann 2016](https://pmc.ncbi.nlm.nih.gov/articles/5359807); X2b [Abeysooriya 2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC8357140); X3 [Excel conversions](https://support.microsoft.com/en-us/excel/set-automatic-data-conversions); X4 [Excel 15 digits](https://support.microsoft.com/en-us/excel/keeping-leading-zeros-and-large-numbers); X5 [UTF-16 export](https://donatstudios.com/CSV-An-Encoding-Nightmare); X6 [UAX #15](https://unicode.org/reports/tr15/); X7 [W3C string matching](https://www.w3.org/TR/charmod-norm/); X8 [ftfy](https://pypi.org/project/ftfy/); X9 [UTS #39](https://unicode.org/reports/tr39/); X10 [Excel separators](https://support.microsoft.com/en-us/Excel/change-the-character-used-to-separate-thousands-or-decimals); X11 [Rahm & Do 2000](https://dbs.uni-leipzig.de/en/publication/title/data_cleaning_problems_and_current_approaches); X12 Broman & Woo 2018, doi:10.1080/00031305.2017.1375989 (abstract only read).
