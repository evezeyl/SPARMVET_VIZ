# Unicode and Nordic letters through the conversion to UTF-8 (UNICODE-NORDIC-STUDY, D-1190)

Run 2026-12-10, `dev` at 237816f9. Evidence: scratch `tmpAI/unicode_nordic/` (`run.py`, `xl.py`, `.out`, fixtures in `f/`, `x/`). Method: a small file per format, HOME's `check_text_encoding` (full), the TEST_LAB proposal as designed (BOM -> UTF-16/UTF-8-sig; else UTF-8 if it decodes; else Windows-1252), decode, compare character by character. Symbols: `æøåÆØÅ éüß µ°± – — ' ' " "`, NBSP, `αβ`, and `Å` as NFC and NFD. Verified by run unless marked "reasoned".

## Findings

| Format | HOME says | Survives | What changes |
|---|---|---|---|
| UTF-8 (with or without BOM) | accepted | yes, all symbols, NFC and NFD kept as written | BOM: Polars strips it, header is clean (verified) |
| UTF-16 LE / BE with BOM | "looks like UTF-16" | yes, all | none |
| UTF-16 LE, no BOM (ASCII header) | "looks like UTF-16" (zero-byte rule) | yes if the converter uses utf-16-le/be | the TEST_LAB proposal must reuse the zero-byte rule, else it falls to cp1252 and gives `Ã¥`-style garbage |
| Windows-1252 | "Windows-1252 or Latin-1" | `æøå ÆØÅ éüß µ°± – — quotes NBSP` yes | `αβ` and any combining mark (NFD `å`) have no cp1252 form: they are gone at the source (Excel writes `?`; LibreOffice writes `?`, `--` for dashes) |
| Latin-1 | same text as cp1252 | `æøåÆØÅ éüß µ°± NBSP` yes | no dashes, curly quotes, `αβ` in the file at all; decoded as cp1252 the result is identical for these letters |
| cp1252 vs Latin-1 | cannot tell | the two differ only at bytes 80 to 9F (32 bytes: `– — ' ' " " € …`) | a Latin-1 file read as cp1252 shows `–` where Latin-1 has a control character, and the other way round; a file with no byte 80-9F is the same in both |
| cp1252 with byte 81, 8D, 8F, 90 or 9D | refused, named cp1252/Latin-1 | no: strict cp1252 fails on them | these five are undefined in cp1252 (defined as controls in Latin-1); the strict decode stops with line and byte; the user must name Latin-1 |
| Mac Roman | refused as "Windows-1252 or Latin-1" | no, silently wrong | decoded as cp1252, `æøå` becomes `¾¿Œ` and no error occurs (every byte is valid cp1252). Detector and proposal cannot see it |
| `.xlsx` | n/a (not text) | yes, all, incl. NFD `Å`, NBSP, `αβ` | openpyxl and calamine (`pl.read_excel`, already in the venv) return the strings exactly; no normalisation |
| `.xls` (made by LibreOffice) | n/a | yes, all, via calamine | needs nothing extra (`fastexcel`); `xlrd` is NOT installed and is not needed |
| Excel CSV / "Text (tab delimited)" | = cp1252 (Windows) or Mac Roman (Mac "Text (Mac)"), reasoned | see rows above | |
| Excel "CSV UTF-8" | = UTF-8 with BOM, reasoned | yes | |
| Excel "Unicode Text" | = UTF-16 LE with BOM, reasoned | yes | |

Other findings:
- NFC/NFD: no conversion normalises. UTF-8 and UTF-16 files keep NFD `A` + U+030A as two code points; xlsx too. So `Å7` NFD and NFC stay two different ids after conversion (known, D-1177; the cleaning assistant offers NFC). Only cp1252 and Latin-1 cannot carry NFD at all.
- `charset_normalizer` (in the venv) is not a usable detector here: `None` for the full-symbol cp1252, Latin-1 and Mac Roman files, `cp1250` for the short Nordic-only ones, `utf_16_be` for a Mac Roman file. Do not add it; keep the standard-library detector (design 4.2).
- Python `cp1252`, `latin-1`, `mac_roman`, `utf-16*`, `utf-8-sig` are all in the standard library. Nothing extra is needed for text; xlsx/xls use libraries already installed.
- Caveat of this run: LibreOffice's own cp1252 export transliterates dashes and quotes; real Excel's bytes (96 97 91 92 93 94) were not tested (no Excel). The "reasoned" rows rest on Microsoft's documented save formats.

## Proposed rows for `.claude/design/current_limits.md` (not applied; add after `task/id-encoding-fixes` is merged)

| Limit | Seen by the user | Workaround | What lifts it |
|---|---|---|---|
| A Mac Roman text file is not recognised: it is named "Windows-1252 or Latin-1" and read that way gives wrong letters (`æøå` as `¾¿Œ`) without an error | wrong letters after conversion | name Mac Roman by hand in TEST_LAB and check the preview line | Mac Roman in the encoding choices, the preview line is the guard |
| Windows-1252 and Latin-1 cannot be told apart | none, unless a dash or quote is present | check the preview of a line with a dash or curly quote | none possible; preview shown |
| Characters with no form in the source encoding (`α β`, a separate accent mark) are already lost when the file is saved from Excel as a Windows text | `?` where the letter was | save as "CSV UTF-8" or "Unicode Text", or use the `.xlsx` | none (the damage is in the source file) |
| A file with byte 81, 8D, 8F, 90 or 9D is refused as Windows-1252 | refusal with line and byte | name Latin-1 | none (strict decode on purpose) |
| `Å` written as letter + separate accent mark stays a different id from the one-piece `Å` | two ids that look equal | the cleaning assistant (NFC) | built in TEST_LAB set check |

## Test cases for NORWEGIAN-CHARS-TEST-1 (conversion part)

1. For each of UTF-8, UTF-8 BOM, UTF-16 LE/BE with BOM, UTF-16 LE without BOM (ASCII header), cp1252, Latin-1: a file `id\tname` with `Å1 Tromsø`, `Ø2 Bodø`, `Æ3 Ålesund`; detector verdict equals HOME's `check_text_encoding`; the converted UTF-8 equals the source text exactly.
2. cp1252 file with `– — ' ' " "` and NBSP converts exactly; the same bytes named Latin-1 give the "bytes 93/94 are control characters" warning.
3. cp1252 file with byte 0x81: strict decode refuses with line and byte; naming Latin-1 reads it.
4. Mac Roman `æøå` (bytes BE BF E5): the proposal says cp1252; the preview line shows the wrong letters (`¾¿å`... must be visible to the user); naming Mac Roman gives `æøå`. Mac Roman is not added to TEST_LAB (D-1199).
5. NFD `Å` as a UTF-8, UTF-16 and `.xlsx` cell stays NFD through conversion; the set check reports it as a look-alike of NFC `Å`. A cp1252 file cannot hold NFD: converting from it never produces NFD.
6. `αβ` in a UTF-8, UTF-16, `.xlsx` and `.xls` file survives; in cp1252/Latin-1 the writer is refused or warns, never a silent `?` (check the TEST_LAB writer never writes a substitute character).
7. `.xlsx` and `.xls` cells with `æøåÆØÅ éüß µ°± – — ' ' " "`, NBSP, `αβ`, NFD `Å` read as text identical; both read with `pl.read_excel(engine="calamine")`.
8. UTF-8 BOM file: header names have no `﻿` prefix through HOME's read.
9. Detector agreement: every fixture above, HOME refusal wording equals the TEST_LAB proposal's encoding family.
