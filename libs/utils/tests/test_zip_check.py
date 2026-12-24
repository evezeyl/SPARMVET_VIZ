"""`utils.zip_check`: the codes of the checks before an import reads a zip. Harmless members in memory and in tmp_path only.

Two sets of names: what every reader refuses (HOME's import uses this set only, so that what HOME accepts has not changed), and what a portable
reader refuses on top (BLUEPRINT's session import).
"""
from __future__ import annotations

import io
import zipfile

import pytest

from utils import zip_check as z


def _info(name: str, *, mode: int = 0, size: int = 0) -> zipfile.ZipInfo:
    info = zipfile.ZipInfo(name)
    info.external_attr = mode << 16
    info.file_size = size
    return info


def _code(names, **kwargs):
    found = z.names_problem([n if isinstance(n, zipfile.ZipInfo) else _info(n) for n in names], **kwargs)
    return None if found is None else found[1]


@pytest.mark.parametrize("portable", [False, True])
@pytest.mark.parametrize("names, code", [
    (["../x"], z.PARENT_PART), (["a/../../x"], z.PARENT_PART), (["/etc/x"], z.ABSOLUTE), (["C:/x"], z.ABSOLUTE), (["\\x"], z.ABSOLUTE),
    (["a\\x"], z.BACKSLASH), (["a/" + "x" * 201], z.TOO_LONG), (["a/b", "a/b"], z.SAME_NAME), ([_info("a/l", mode=0o120777)], z.SPECIAL_FILE),
    ([_info("a/p", mode=0o010644)], z.SPECIAL_FILE),
])
def test_what_every_reader_refuses(portable, names, code):
    assert _code(names, portable=portable) == code


PORTABLE_ONLY = [
    (["a/./b"], z.NOT_PLAIN), (["a//b"], z.NOT_PLAIN), (["a/x", "a/X"], z.SAME_NAME_ELSEWHERE), (["a/\u00e5", "a/a\u030a"], z.SAME_NAME_ELSEWHERE),
    (["a/x "], z.END_DOT_OR_SPACE), (["a./x"], z.END_DOT_OR_SPACE), (["a/NUL.yaml"], z.DEVICE_NAME), (["a/Lpt1"], z.DEVICE_NAME),
    (["a/x:y"], z.FORBIDDEN_CHARACTER), (["a/x\ty"], z.FORBIDDEN_CHARACTER), (["a/x", "a/x/y"], z.FILE_AND_FOLDER), (["a/X/y", "a/x"], z.FILE_AND_FOLDER),
]


@pytest.mark.parametrize("names, code", PORTABLE_ONLY)
def test_what_only_a_portable_reader_refuses(names, code):
    assert _code(names, portable=True) == code
    assert _code(names, portable=False) is None            # HOME's set, unchanged: a `:` in its session folder among others


def test_ordinary_names_pass_both():
    names = ["a/", "a/b.yaml", "a/c/d \u00e5.tsv", "a/.hidden", "a/CONTENT", "a/c/e"]
    assert _code(names, portable=True) is None and _code(names) is None


def test_the_size_checks_and_their_order():
    infos = [_info("a", size=60), _info("b", size=60)]
    limits = {"max_zip_bytes": 100, "max_unpacked_bytes": 100}
    assert z.size_problem(101, infos, **limits, max_members=1) == z.ZIP_TOO_LARGE
    assert z.size_problem(100, None, **limits) is None
    assert z.size_problem(100, infos, **limits, max_members=1) == z.TOO_MANY_MEMBERS
    assert z.size_problem(100, infos, **limits) == z.UNPACKED_TOO_LARGE
    assert z.size_problem(100, infos, max_zip_bytes=100, max_unpacked_bytes=120, max_members=2) is None


def test_a_member_is_read_no_further_than_the_room_left(tmp_path):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("a", b"0" * 100000)
    with zipfile.ZipFile(data) as archive:
        info = archive.infolist()[0]
        assert z.read_member(archive, info, 100000) == b"0" * 100000
        with pytest.raises(z.ZipUnreadable) as told:
            z.read_member(archive, info, 99999)
        assert told.value.code == z.UNPACKED_TOO_LARGE
