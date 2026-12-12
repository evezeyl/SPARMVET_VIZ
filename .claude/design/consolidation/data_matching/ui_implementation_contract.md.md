# Checklist: `.claude/rules/ui_implementation_contract.md` (section 9 step 2 and 3, section 10, matching parts)

**Complete for its matching part: yes.** Method: sections 9 (line 332) and 10 (line 368) read in full. The contract stays (rule file, consolidated by HOME).

| Line(s) | Element | Disposition |
|---|---|---|
| 332-345 | Section 9 purpose, flow step 1 | HOME document (Data Import) |
| 344 | Step 2: the check is the ingestion's own full read; format by name; refusals in plain words; non-UTF-8 told by `utils.text_encoding` with byte, line and Windows-1252 reading; `NotUtf8Error`; the TEST_LAB way out only where `test_lab_enabled`; repeated metadata ids refused | data_matching.md sections 6, 7 |
| 345 | Step 3: format of the file by `source.type` (D-1000) | data_matching.md section 7 |
| 346-358 | Steps 4 to 8: all files or none, copies, notices | HOME document and session_register.md |
| 360-366 | Ids after a replacement; what is not replaced; status | data_engine.md section 3; data_matching.md section 1 |
| 368-395 | Section 10: data ingestion and Excel converter ("Deferred", `ExcelHandler`) | Excel conversion is carried in TEST_LAB.md sections 5 and 6 (D-1189, D-1195); data_matching.md section 10 |
