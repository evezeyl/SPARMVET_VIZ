"""The layout of the PDF form of `report.qmd` (no content): long hashes, keys and paths wrap, tables use the width of the page.

Only the `pdf` format of the report uses these; the HTML and Word forms do not. The filter is a Pandoc Lua filter that the export writes
beside `report.qmd` (in the bundle too, so that `quarto render report.qmd` gives the same PDF). It allows a line break after every
character of a word of 20 or more characters (a hash, a key, a path) and in inline code of that size; the text itself is unchanged,
so a copied hash is the same hash. The front matter of the pdf format (in the export handler) also sets the margin, a smaller table size and the filter name below.
"""

# @deps
# provides: constant:REPORT_PDF_FILTER, constant:REPORT_PDF_FILTER_NAME
# consumed_by: app/handlers/export_handlers.py, app/tests/test_report_pdf_layout.py
# doc: .claude/design/export_specification.md
# @end_deps

REPORT_PDF_FILTER_NAME = "report_pdf_layout.lua"

REPORT_PDF_FILTER = r'''-- Layout of the PDF form of the report: a long word may break after any character (text unchanged).
local LIMIT = 20

local escapes = {
  ["\\"] = "\\textbackslash{}", ["{"] = "\\{", ["}"] = "\\}", ["$"] = "\\$", ["&"] = "\\&",
  ["#"] = "\\#", ["^"] = "\\^{}", ["_"] = "\\_", ["%"] = "\\%", ["~"] = "\\~{}",
}

local function breakable(text)
  local out = {}
  for _, cp in utf8.codes(text) do
    local c = utf8.char(cp)
    out[#out + 1] = (escapes[c] or c) .. "\\allowbreak{}"
  end
  return table.concat(out)
end

local function longest_word(text)
  local longest = 0
  for word in text:gmatch("%S+") do
    local n = utf8.len(word) or #word
    if n > longest then longest = n end
  end
  return longest
end

function Code(el)
  if FORMAT:match("latex") and longest_word(el.text) >= LIMIT then
    return pandoc.RawInline("latex", "\\texttt{" .. breakable(el.text) .. "}")
  end
end

function Str(el)
  if FORMAT:match("latex") and longest_word(el.text) >= LIMIT then
    return pandoc.RawInline("latex", breakable(el.text))
  end
end
'''
