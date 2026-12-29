"""Which text encoding a file is in: the ONE detector of HOME's ingestion and of TEST_LAB (TL3; D-1164, D-1177, D-1190, D-1199).

HOME reads UTF-8 text only and refuses anything else (D-1190); TEST_LAB converts a file to UTF-8 and lets the user NAME its encoding (D-1164), with this module's
proposal beside the name. Both ask the same function, so they cannot disagree on what a file is (the detector-agreement test).

What it knows, standard library only:

- A byte-order mark names UTF-8, UTF-16 or UTF-32. Without a mark, a zero byte beside every other byte is UTF-16 (the form of Excel's "Unicode text", the verdict
  HOME gave before the move). UTF-16 with no mark and no ASCII text is not seen (a known limit, `current_limits.md`).
- Else the file is tried as UTF-8, whole or the first 64 KB. A file that decodes is UTF-8. The first byte that does not decode is named with its position (from the
  start of the file, counted in bytes), its LINE, and how that line reads in Windows-1252, the usual Windows export: Excel's "Text (tab delimited)" gives it.
- Windows-1252 and Latin-1 cannot be told apart from the bytes: they differ only at 80 to 9F. `preview` shows the lines with letters in both readings and warns when
  Latin-1 is named on a file that holds such bytes. Mac Roman is not recognised and not supported (D-1199): it reads as Windows-1252 and the wrong letters
  are in the preview line.
- Nothing is ever replaced by a substitute character: a reading of a line spells a byte with no letter as `\\x81`.

What it does not do: it does not convert, does not decide for the user, and does not know the flags of a deployment (the words that name TEST_LAB belong to the app
layer). It returns facts; the words of a refusal belong to the caller (ingestion raises its `IngestionError`, TEST_LAB writes its own sentences).

An incomplete UTF-8 sequence at the very end of a file is not seen by `detect` (as it was not before the move); the reader's own message tells it. `decode_failure`,
which TEST_LAB uses to say that a NAMED encoding cannot read a file, does see it.

Lines are physical lines, ended by CRLF, LF or a lone CR (a quoted line break is a line break here; the header is line 1). The lines of an encoding that is not
ASCII-compatible (UTF-16, UTF-32) are not told: `line` is None for them.

Consumed by: libs/ingestion/src/ingestion/ingestor.py (`check_text_encoding`), libs/test_lab/src/test_lab/reading.py (the proposal, the strict decode failure, the preview, the byte-order mark).
If deleted: HOME no longer refuses a file that is not UTF-8 before the column check.
"""
# @deps
# provides: function:only_cr_line_ends (D-1882), function:detect, function:decode_failure, function:line_reading, function:preview, function:propose, function:text_by_bytes, function:utf16_codec, class:Finding, class:BadByte, class:Preview, class:PreviewLine, class:Proposal
# consumes: standard library only (codecs, re, pathlib, dataclasses)
# consumed_by: libs/ingestion/src/ingestion/ingestor.py, libs/test_lab/src/test_lab/reading.py, libs/utils/tests/test_text_encoding.py, libs/ingestion/tests/test_ingest_encoding_line.py
# doc: .claude/design/studies/testlab_2026-12/round4/design.md#4.2, .claude/design/studies/testlab_2026-12/round4/design.md#6.3, .claude/design/current_limits.md, D-1164, D-1190, D-1199
# @end_deps
from __future__ import annotations

import sys
import codecs
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterator, Optional

UTF8 = "utf-8"
UTF16 = "utf-16"
UTF32 = "utf-32"
WINDOWS_1252 = "windows-1252"
LATIN_1 = "latin-1"

HEAD_BYTES = 65536                  # where the header is; the bytes looked at when the whole file is not read
CHUNK = 1 << 20                     # the size of one read of a whole file
WIDTH = 120                         # the characters of a line shown around the byte
PREVIEW_LINES = 3                   # lines with letters shown before anything is read in full

_BREAK = re.compile(rb"\r\n|\r|\n")
_HIGH = re.compile(rb"[\x80-\xff]")
_WINDOWS_ONLY = re.compile(rb"[\x80-\x9f]")      # the bytes where Windows-1252 has letters and symbols and Latin-1 has control characters
_WINDOWS_ONLY_BYTES = frozenset(range(0x80, 0xA0))
_CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]")

# Encodings whose bytes 00 to 7F are ASCII and whose line ends are single bytes: a line can be told from the bytes.
_ASCII_COMPATIBLE = {"utf-8", "utf-8-sig", "cp1252", "iso8859-1", "ascii"}

FAMILY_UTF8, FAMILY_UTF16, FAMILY_UTF32, FAMILY_WINDOWS_1252 = "UTF-8", "UTF-16", "UTF-32", "Windows-1252"

_BOMS = (
    (codecs.BOM_UTF32_LE, FAMILY_UTF32, UTF32), (codecs.BOM_UTF32_BE, FAMILY_UTF32, UTF32),        # before UTF-16: FF FE 00 00 starts with the UTF-16 LE mark
    (codecs.BOM_UTF16_LE, FAMILY_UTF16, UTF16), (codecs.BOM_UTF16_BE, FAMILY_UTF16, UTF16),
)


@dataclass(frozen=True)
class BadByte:
    """The first byte that does not decode: `position` counted in bytes from the start of the file (0 is the first byte), `line` (the header is line 1; None when the
    encoding is not ASCII-compatible), `value` (0 to 255)."""
    position: int
    line: Optional[int]
    value: int


@dataclass(frozen=True)
class Finding:
    """What the bytes of a file say it is.

    `family` is "UTF-8", "UTF-16", "UTF-32" or "Windows-1252" (an 8-bit text: Windows-1252 or Latin-1, which the bytes cannot tell apart); `encoding` is the Python codec
    name to propose (`utf-8`, `utf-16` with a mark, `utf-16-le` or `utf-16-be` without, `utf-32`, `windows-1252`); `bom` says a byte-order mark was found. For an 8-bit text
    `bad_byte` is the first byte that is not UTF-8 and `line_reading` how its line reads in Windows-1252."""
    family: str
    encoding: str
    bom: bool = False
    bad_byte: Optional[BadByte] = None
    line_reading: Optional[str] = None

    @property
    def is_utf8(self) -> bool:
        return self.family == FAMILY_UTF8


@dataclass(frozen=True)
class PreviewLine:
    """A line that holds a byte above 7F, as the named encoding reads it (`named`) and, for Windows-1252 and Latin-1, as the other one reads it (`other`)."""
    number: int
    named: str
    other: Optional[str] = None


@dataclass(frozen=True)
class Preview:
    """The lines with letters outside A to Z, read in the named encoding, before anything is read in full (D-1164).

    `windows_only` are the distinct bytes 80 to 9F found anywhere in the file (where the two names differ), `windows_only_line` the first line that holds one;
    `warning` is true when Latin-1 is named and such bytes are present (the only guard between the two names)."""
    encoding: str
    lines: tuple[PreviewLine, ...] = ()
    windows_only: tuple[int, ...] = ()
    windows_only_line: Optional[int] = None

    @property
    def warning(self) -> bool:
        return _normal(self.encoding) == "iso8859-1" and bool(self.windows_only)


@dataclass(frozen=True)
class Proposal:
    """TEST_LAB's proposal for a file: the finding (the verdict HOME's ingestion gives), the encoding to propose and the preview in it. It is a proposal only: the user names the encoding."""
    finding: Finding
    encoding: str
    preview: Optional[Preview] = field(default=None)


def _normal(encoding: str) -> str:
    return codecs.lookup(encoding).name


def _utf16_guess(head: bytes) -> bool:
    """True when the first bytes look like UTF-16 text: a byte-order mark, or a zero byte beside every other byte (the form of Excel's "Unicode text")."""
    if head[:2] in (codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE):
        return True
    sample = head[:400]
    if len(sample) < 4:
        return False
    return sample[1::2].count(0) > len(sample[1::2]) * 0.4 or sample[0::2].count(0) > len(sample[0::2]) * 0.4


def _mark_of(head: bytes) -> Optional[Finding]:
    """The finding of a byte-order mark of UTF-16 or UTF-32, or None."""
    for mark, family, encoding in _BOMS:
        if head.startswith(mark):
            return Finding(family, encoding, bom=True)
    return None


def _utf16_without_mark(head: bytes) -> Finding:
    sample = head[:400]
    little = sample[1::2].count(0) >= sample[0::2].count(0)       # an ASCII letter then a zero byte: little-endian
    return Finding(FAMILY_UTF16, "utf-16-le" if little else "utf-16-be")


def utf16_codec(path) -> str:
    """The codec that reads a file the user names "UTF-16": `utf-16` when it starts with a mark (the codec takes the mark away), `utf-16-le` or `utf-16-be` when it has
    none and its bytes say the order; `utf-16` when the file does not look like UTF-16 (the reader then does what Python does with the name)."""
    found = detect(path).encoding
    return found if found.startswith(UTF16) else UTF16


def utf16_stream_codec(path) -> str:
    """`utf16_codec` for reading a file piece by piece: Python's `utf-16` refuses, on a stream, a file without a mark, while decoding the whole file takes the byte order
    of the machine. So a file with no mark and no order read from its bytes gets the machine's order here too."""
    codec = utf16_codec(path)
    if codec != UTF16:
        return codec
    with open(path, "rb") as handle:
        if handle.read(2) in (codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE):
            return codec
    return f"utf-16-{sys.byteorder[0]}e"


def _lines(path: Path, cap: int = 0) -> Iterator[tuple[int, int, int, bytes]]:
    """The physical lines of a file as (number, start, end, content): `start` and `end` are byte offsets of the line without its line end (the header is line 1);
    `content` keeps at most `cap` bytes of it. A CRLF, an LF and a lone CR end a line, also when a CRLF is cut by the end of a chunk."""
    number, start, base, current, carry_cr = 1, 0, 0, bytearray(), False
    with open(path, "rb") as handle:
        while True:
            data = handle.read(CHUNK)
            if not data:
                break
            at = 0
            if carry_cr and data[:1] == b"\n":          # the second half of a CRLF that the chunk end cut: the line already ended
                at, start = 1, base + 1
            for match in _BREAK.finditer(data, at):
                if len(current) < cap:
                    current += data[at:match.start()][:cap - len(current)]
                yield number, start, base + match.start(), bytes(current)
                number, start, current, at = number + 1, base + match.end(), bytearray(), match.end()
            if len(current) < cap:
                current += data[at:][:cap - len(current)]
            carry_cr = data.endswith(b"\r")
            base += len(data)
    if base > start:                                     # the last line has no line end
        yield number, start, base, bytes(current)


def _locate(path: Path, position: int) -> tuple[int, int, int]:
    """The line that holds the byte at `position`: (number, start, end) in byte offsets."""
    last = (1, 0, 0)
    for number, start, end, _ in _lines(path):
        last = (number, start, end)
        if position <= end:
            return last
    return last


def _show(raw: bytes, codec: str) -> str:
    """The bytes as the codec reads them, tabs written `\\t`; a byte that has no letter in the codec, and a control character that would be invisible, is spelled
    `\\x81` (never a substitute character)."""
    text = raw.decode(codec, errors="backslashreplace").replace("\t", "\\t")
    return _CONTROL.sub(lambda m: "\\x%02x" % ord(m.group()), text)


def _window(path: Path, start: int, end: int, around: Optional[int], codec: str, width: int = WIDTH) -> str:
    """The line from byte `start` to `end` as the codec reads it, cut to `width` characters around byte `around` ("..." marks a cut). Single-byte codecs only."""
    low, high = start, end
    if end - start > width:
        centre = start if around is None else around
        low = max(start, centre - width // 2)
        high = min(end, low + width)
        low = max(start, high - width)
    with open(path, "rb") as handle:
        handle.seek(low)
        raw = handle.read(high - low)
    text = _show(raw, codec)
    return ("..." if low > start else "") + text + ("..." if high < end else "")


def line_reading(path, line: int, encoding: str = WINDOWS_1252, around: Optional[int] = None) -> Optional[str]:
    """How line `line` of the file (the header is line 1) reads in a named single-byte encoding (Windows-1252, Latin-1) or UTF-8, cut around byte `around` when it is long;
    None when there is no such line or the encoding is not ASCII-compatible."""
    codec = _normal(encoding)
    if codec not in _ASCII_COMPATIBLE:
        return None
    for number, start, end, _ in _lines(Path(path)):
        if number == line:
            return _window(Path(path), start, end, around, codec)
    return None


def _first_undecodable(path: Path, codec: str, *, limit: Optional[int], complete: bool) -> Optional[int]:
    """The position, in bytes from the start of the file, of the first byte that `codec` cannot decode, or None. The file is read in chunks (`limit`: only that many bytes);
    `complete` says the end of the file ends a character: an incomplete sequence there is a failure."""
    decoder = codecs.getincrementaldecoder(codec)("strict")
    fed = 0
    with open(path, "rb") as handle:
        while True:
            want = CHUNK if limit is None else min(CHUNK, limit - fed)
            if want <= 0:
                return None
            chunk = handle.read(want)
            held = len(decoder.getstate()[0])           # bytes of an earlier chunk that the decoder keeps until the character is complete
            try:
                decoder.decode(chunk, final=(not chunk) and complete)
            except UnicodeDecodeError as exc:
                return fed - held + exc.start
            if not chunk:
                return None
            fed += len(chunk)


def _bad_byte(path: Path, position: int, codec: str) -> BadByte:
    with open(path, "rb") as handle:
        handle.seek(position)
        raw = handle.read(1)
    value = raw[0] if raw else 0
    line = _locate(path, position)[0] if codec in _ASCII_COMPATIBLE else None
    return BadByte(position, line, value)


def detect(path, *, full: bool = False) -> Finding:
    """What the bytes of the file say it is (the verdict of HOME's ingestion before the column check). `full` reads the whole file in chunks (one pass); otherwise only the
    first 64 KB are looked at, which is where the header is."""
    path = Path(path)
    with open(path, "rb") as handle:
        head = handle.read(HEAD_BYTES)
    marked = _mark_of(head)
    if marked is not None:
        return marked
    if _utf16_guess(head):
        return Finding(FAMILY_UTF16, UTF16, bom=True) if head[:2] in (codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE) else _utf16_without_mark(head)
    position = _first_undecodable(path, "utf-8", limit=None if full else HEAD_BYTES, complete=False)
    bom = head.startswith(codecs.BOM_UTF8)
    if position is None:
        return Finding(FAMILY_UTF8, UTF8, bom=bom)
    bad = _bad_byte(path, position, "utf-8")
    _, start, end = _locate(path, position)
    return Finding(FAMILY_WINDOWS_1252, WINDOWS_1252, bom=bom, bad_byte=bad, line_reading=_window(path, start, end, position, "cp1252"))


_MARKS = re.compile(rb'[\t\r\n"]')


def _marks_outside_quotes(path):
    """(position, mark) of every tab, carriage return and line feed of a tab-separated file that stands outside a quoted field. A quote opens a quoted field only at the
    start of a field (as `csv.reader` reads it), so a quote in the middle of a value hides no line end. Read in blocks. For ASCII-compatible bytes only (UTF-8)."""
    quoted = False              # inside a quoted field
    closing = -1                # the position of a quote seen inside a quoted field: it closes it unless the next byte is a quote too
    field_start = 0             # the position at which a field starts
    base = 0
    with open(path, "rb") as handle:
        while data := handle.read(CHUNK):
            if base == 0 and data.startswith(codecs.BOM_UTF8):
                field_start = len(codecs.BOM_UTF8)
            for match in _MARKS.finditer(data):
                at, mark = base + match.start(), match.group()
                if closing >= 0:
                    doubled = mark == b'"' and at == closing + 1       # "" inside a quoted field is one quote: the field goes on
                    quoted, closing = doubled, -1
                    if doubled:
                        continue
                if quoted:
                    if mark == b'"':
                        closing = at
                    continue
                if mark == b'"':
                    quoted = at == field_start
                    continue
                field_start = at + 1
                yield at, mark
            base += len(data)


def only_cr_line_ends(path) -> bool:
    """True when a tab-separated file has lines that end with a carriage return only (the old Mac form, D-1882): a carriage return outside quotes ends a line and NO
    line feed ends one. Read no further than the first line feed that ends a line (`_marks_outside_quotes`)."""
    carriage = False
    for _, mark in _marks_outside_quotes(path):
        if mark == b"\n":
            return False
        carriage = carriage or mark == b"\r"
    return carriage


_LONE_CR = re.compile(rb"\r(?!\n)")


def _holds_lone_carriage_return(path) -> bool:
    """A cheap look, by blocks: is there any carriage return that no line feed follows, quoted or not?"""
    held = False                 # the block before ended with a carriage return
    with open(path, "rb") as handle:
        while data := handle.read(CHUNK):
            if held and not data.startswith(b"\n"):
                return True
            held = data.endswith(b"\r")
            if _LONE_CR.search(data, 0, len(data) - held):
                return True
    return held


def bare_carriage_return_line(path) -> Optional[int]:
    """The line (counted by line feeds, the first is 1) of the first carriage return outside quotes that no line feed follows, in a file whose other lines end with a
    line feed; None when there is none, or when the file has carriage returns only (`only_cr_line_ends`)."""
    if not _holds_lone_carriage_return(path):
        return None              # WHY: the look at the quotes below takes seconds on a large file
    pending = bare = None       # a carriage return not yet followed; the first one that stayed alone
    feeds = False
    for at, mark in _marks_outside_quotes(path):
        if pending is not None and not (mark == b"\n" and at == pending + 1) and bare is None:
            bare = pending
        pending = at if mark == b"\r" else None
        feeds = feeds or mark == b"\n"
        if feeds and bare is not None:
            break
    bare = pending if bare is None else bare
    if bare is None or not feeds:
        return None
    line, left = 1, bare
    with open(path, "rb") as handle:
        while left > 0 and (data := handle.read(min(CHUNK, left))):
            line += data.count(b"\n")
            left -= len(data)
    return line


def decode_failure(path, encoding: str) -> Optional[BadByte]:
    """The first byte that the NAMED encoding cannot decode (strictly: nothing is replaced), with its position and line, or None when the whole file decodes. Used to say
    "cannot be read as UTF-8: line 2, byte 17". An incomplete character at the end of the file counts."""
    path = Path(path)
    codec = _normal(encoding)
    position = _first_undecodable(path, codec, limit=None, complete=True)
    return None if position is None else _bad_byte(path, position, codec)


def preview(path, encoding: str, max_lines: int = PREVIEW_LINES) -> Optional[Preview]:
    """The first `max_lines` lines that hold a byte above 7F as `encoding` reads them (Windows-1252 and Latin-1 also as the other one reads them), and where Windows-1252 and
    Latin-1 differ (bytes 80 to 9F anywhere in the file). None for an encoding that is not ASCII-compatible (its lines cannot be told from the bytes)."""
    path = Path(path)
    codec = _normal(encoding)
    if codec not in _ASCII_COMPATIBLE:
        return None
    other = {"cp1252": "iso8859-1", "iso8859-1": "cp1252"}.get(codec)
    shown: list[PreviewLine] = []
    found: set[int] = set()
    first: Optional[int] = None
    floor = -1                                      # the last byte of the last line shown: later bytes of that line are not shown again
    with open(path, "rb") as handle:
        base = 0
        while True:
            data = handle.read(CHUNK)
            if not data:
                break
            found |= set(data) & _WINDOWS_ONLY_BYTES
            if first is None and (hit := _WINDOWS_ONLY.search(data)):
                first = base + hit.start()
            at = max(0, floor + 1 - base)
            while len(shown) < max_lines and (hit := _HIGH.search(data, at)):
                around = base + hit.start()
                number, start, end = _locate(path, around)
                shown.append(PreviewLine(number, _window(path, start, end, around, codec), _window(path, start, end, around, other) if other else None))
                floor = end
                at = max(hit.end(), floor + 1 - base)
            base += len(data)
    line = _locate(path, first)[0] if first is not None else None
    return Preview(encoding, tuple(shown), tuple(sorted(found)), line)


def text_by_bytes(raw: bytes) -> str:
    """The text of a file read BY BYTES, for a search: a byte order mark (UTF-8 or UTF-16) is taken off, and bytes that are not UTF-8 are read as Latin-1 (that
    never fails), so that a file saved in another encoding is still searched and never hidden. Not for editing: a file that is edited must be UTF-8."""
    if raw.startswith(codecs.BOM_UTF8):
        raw = raw[len(codecs.BOM_UTF8):]
    elif raw.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        try:
            return raw.decode("utf-16")
        except UnicodeDecodeError:
            pass
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("latin-1")


def propose(path) -> Proposal:
    """TEST_LAB's proposal for a file: HOME's own verdict (`detect`, the whole file), the encoding it names, and the preview of the lines with letters in it. A proposal only."""
    finding = detect(path, full=True)
    return Proposal(finding, finding.encoding, preview(path, finding.encoding))
