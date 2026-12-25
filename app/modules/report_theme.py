"""The theme file of `report.qmd` (no content): the look of the Quarto theme `cosmo` without its web fonts.

`cosmo` imports a font from another computer (Google). Rendering the report would ask for it, and so would every opening of
`report.html`. The export writes this small SCSS file beside `report.qmd` (in the bundle too, so that `quarto render report.qmd`
gives the same report): it switches the import off, so the letters come from the fonts of the reader's computer.
"""

# @deps
# provides: constant:REPORT_THEME, constant:REPORT_THEME_NAME
# consumed_by: app/handlers/export_handlers.py
# doc: .claude/design/export_specification.md
# @end_deps

REPORT_THEME_NAME = "report_theme.scss"

REPORT_THEME = """/*-- scss:defaults --*/
// No font is loaded from another computer: the fonts of the reader's computer are used.
$web-font-path: false;
"""
