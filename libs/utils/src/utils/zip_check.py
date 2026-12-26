"""The checks of a zip from somebody else that come before its content is read, for every reader of an import (HOME's sessions and bundles,
BLUEPRINT's sessions): sizes, count, names, kinds and compression of the members.

A check returns a CODE, never a sentence; the limits are numbers the caller hands in. Wording and limits belong to the caller.

`portable=False` judges only what makes a member unsafe to write on any system (an absolute path, `..`, a backslash, a name too long, the same
name twice, a null character, a link or a special file). `portable=True` also refuses what two systems read differently, so that no member
silently replaces another, and what cannot be written everywhere: a `.` or empty part, a character Windows does not allow, a dot or space at the
end of a part, a device name, two names that differ only by capitals or by the Unicode form, a file that is also a folder, an encrypted member,
a compression other than stored or deflate.

Pure: stdlib and `utils.portable_names`. Writes nothing.
"""
from __future__ import annotations

# @deps
# provides: function:unpacks_to_more_than, function:size_problem, function:names_problem, function:read_member, exception:ZipUnreadable, constant:MAX_NAME_CHARS, constant:MAX_PART_BYTES
# consumes: libs/utils/src/utils/portable_names.py
# consumed_by: libs/test_lab/src/test_lab/reading.py, app/modules/session_import.py, app/modules/session_manager.py, libs/blueprint_arch/src/blueprint_arch/draft_session.py, libs/utils/tests/test_zip_check.py
# doc: tmpAI/briefs/blueprint_sessions_plan.md (slice 1 and its addendum)
# @end_deps

import copy
import unicodedata
import zipfile
import zlib
from typing import Optional, Sequence, Set, Tuple

from utils.portable_names import FORBIDDEN_IN_NAMES, WINDOWS_RESERVED, fold_key

MAX_NAME_CHARS = 500
MAX_PART_BYTES = 200

# sizes
ZIP_TOO_LARGE, TOO_MANY_MEMBERS, UNPACKED_TOO_LARGE = "zip_too_large", "too_many_members", "unpacked_too_large"
# every reader
EMPTY_NAME, ABSOLUTE, PARENT_PART, BACKSLASH, TOO_LONG, SAME_NAME, NULL_CHARACTER, SPECIAL_FILE = (
    "empty_name", "absolute", "parent_part", "backslash", "too_long", "same_name", "null_character", "special_file")
# portable only
ENCRYPTED, COMPRESSION, NOT_PLAIN, FORBIDDEN_CHARACTER, END_DOT_OR_SPACE, DEVICE_NAME, SAME_NAME_ELSEWHERE, FILE_AND_FOLDER = (
    "encrypted", "compression", "not_plain", "forbidden_character", "end_dot_or_space", "device_name", "same_name_elsewhere", "file_and_folder")

_IFMT, _IFREG, _IFDIR = 0o170000, 0o100000, 0o040000


class ZipUnreadable(Exception):
    """A member cannot be unpacked; `code` is UNPACKED_TOO_LARGE, or None when the member is damaged."""

    def __init__(self, code: Optional[str] = None) -> None:
        super().__init__(code or "damaged member")
        self.code = code


def size_problem(zip_bytes: int, infos: Optional[Sequence[zipfile.ZipInfo]], *, max_zip_bytes: int, max_unpacked_bytes: int,
                 max_members: Optional[int] = None) -> Optional[str]:
    """The size of the zip file; with `infos` (the zip is open), also the number of members and their declared unpacked size."""
    if zip_bytes > max_zip_bytes:
        return ZIP_TOO_LARGE
    if infos is None:
        return None
    if max_members is not None and len(infos) > max_members:
        return TOO_MANY_MEMBERS
    if sum(i.file_size for i in infos) > max_unpacked_bytes:
        return UNPACKED_TOO_LARGE
    return None


def _unsafe(info: zipfile.ZipInfo, seen: Set[str], max_name: int, max_part: int) -> Optional[str]:
    name = info.filename
    parts = name.replace("\\", "/").split("/")
    if not name:
        return EMPTY_NAME
    if name.startswith(("/", "\\")) or (len(name) > 1 and name[1] == ":" and name[0].isalpha() and (len(name) == 2 or name[2] in "/\\")):
        return ABSOLUTE
    if ".." in parts:
        return PARENT_PART
    if "\\" in name:
        return BACKSLASH
    if len(name) > max_name or any(len(p.encode("utf-8", "replace")) > max_part for p in parts):
        return TOO_LONG
    if name in seen:
        return SAME_NAME
    if "\x00" in name:
        return NULL_CHARACTER
    if ((info.external_attr >> 16) & _IFMT) not in (0, _IFREG, _IFDIR):
        return SPECIAL_FILE
    return None


def _not_portable(info: zipfile.ZipInfo) -> Optional[str]:
    if "\x00" in info.orig_filename:          # `filename` is cut at the null character
        return NULL_CHARACTER
    if info.flag_bits & 0x1:
        return ENCRYPTED
    if info.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
        return COMPRESSION
    parts = info.filename.split("/")
    if info.is_dir():
        parts = parts[:-1]
    for part in parts:
        if part in ("", "."):
            return NOT_PLAIN
        if any(c in FORBIDDEN_IN_NAMES or unicodedata.category(c).startswith("C") for c in part):
            return FORBIDDEN_CHARACTER
        if part[-1] in " .":
            return END_DOT_OR_SPACE
        if part.split(".")[0].rstrip(" ").upper() in WINDOWS_RESERVED:
            return DEVICE_NAME
    return None


def names_problem(infos: Sequence[zipfile.ZipInfo], *, portable: bool = False, max_name: int = MAX_NAME_CHARS,
                  max_part: int = MAX_PART_BYTES) -> Optional[Tuple[zipfile.ZipInfo, str]]:
    """The first member that is refused and why (a code), or None. Nothing is unpacked."""
    seen: Set[str] = set()
    files: Set[str] = set()          # comparison keys of the files, and of every folder a member lies in
    folders: Set[str] = set()
    for info in infos:
        problem = _unsafe(info, seen, max_name, max_part)
        seen.add(info.filename)
        if problem is None and portable:
            problem = _not_portable(info)
        if problem is None and portable and not info.is_dir():
            parts = fold_key(info.filename).split("/")
            key = "/".join(parts)
            above = {"/".join(parts[:n]) for n in range(1, len(parts))}
            if key in files:
                problem = SAME_NAME_ELSEWHERE
            elif key in folders or above & files:
                problem = FILE_AND_FOLDER
            files.add(key)
            folders |= above
        if problem:
            return info, problem
    return None


def read_member(archive: zipfile.ZipFile, info: zipfile.ZipInfo, max_bytes: int) -> bytes:
    """One member unpacked a piece at a time, never more than `max_bytes` kept: a declared size is not believed."""
    pieces, total = [], 0
    try:
        with archive.open(info) as handle:
            while True:
                piece = handle.read(1 << 16)
                if not piece:
                    break
                total += len(piece)
                if total > max_bytes:
                    raise ZipUnreadable(UNPACKED_TOO_LARGE)
                pieces.append(piece)
    except (zipfile.BadZipFile, zlib.error, EOFError, OSError, RuntimeError, NotImplementedError, ValueError):
        raise ZipUnreadable()
    return b"".join(pieces)


def unpacks_to_more_than(path, most: int) -> bool:
    """True when the members of the zip at `path` hold more than `most` bytes once unpacked: by the sizes the zip says, and by the bytes that really come out.

    The sizes in the list of a zip can lie, so every member is unpacked a piece at a time, past the size it says, and counted; nothing is kept and the
    count stops above `most`. A zip made with another compression than the usual two cannot be counted this way and is refused (`zipfile.BadZipFile`, which a
    member that does not agree with its own check sum raises too)."""
    with zipfile.ZipFile(path) as archive:
        infos = archive.infolist()
        if sum(info.file_size for info in infos) > most:
            return True
        total = 0
        for info in infos:
            if info.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
                raise zipfile.BadZipFile(f"'{info.filename}' is packed in a way that is not used by Excel workbooks")
            probe = copy.copy(info)
            probe.file_size = 1 << 62   # read to the true end of the packed bytes, past what the list says; a piece at a time, so memory stays small
            with archive.open(probe) as member:
                while chunk := member.read(1 << 20):
                    total += len(chunk)
                    if total > most:
                        return True
    return False
