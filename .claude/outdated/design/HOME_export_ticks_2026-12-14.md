Replaced on 2026-12-14 by D-1292, D-1311, D-1315 and ADR-108 (live file: `.claude/design/spaces/HOME.md`): the export holds the session and writes no audited recipe file (ADR-108, D-1292, D-1311; built ES-2 to ES-6).

Old wording (as it stood before 2026-12-14):

- - **Two ticks**, "Publication" and "Reproducibility", and one Export button; at least one tick must be on, else the button is off with a reason (D-0298, which replaces in part D-0295 and D-0013). A short line beside "Reproducibility" warns about raw data; no confirmation box (D-0301). **Built differs:** the panel has ONE checkbox, "Also include a reproducibility/reimport bundle", and the publication part is always made (`app/handlers/export_handlers.py:801-804`, read at `:1205`); a raw-data warning exists, but AFTER the export, as a 12-second notice ("This reproducibility bundle includes your actual raw data files ... anonymise it before sharing", `app/handlers/export_handlers.py:1840-1848`) and in the README; the short line BESIDE the tick that D-0301 asks for is not built. `export_specification.md` section 2 marks the same gap.

- - **Import a reproducibility bundle** sits in this panel. It becomes a session of its template, and the message says where to find it (D-1053; `session_register.md` section 10.4).
