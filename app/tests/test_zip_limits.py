"""Zip limits of the deployment file (D-0972, D-0973, D-1004): the defaults, the bundle import, the export warning, a bad value.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_zip_limits.py -q
"""
# @deps
# provides: test:zip_limits
# consumes: app/modules/session_manager.py, app/modules/session_import.py
# @end_deps
import io
import zipfile

import pytest

from app.modules.session_manager import (SessionImportLimits, SessionImportRefused, SessionManager,
                                         export_size_warning, session_import_limits_from)

MB = 1024 * 1024


def test_defaults_are_500_mb_and_2_gb():
    limits = SessionImportLimits.default()
    assert limits.max_zip_bytes == 500 * MB and limits.max_unpacked_bytes == 2048 * MB


def test_deployment_value_overrides_default():
    limits = session_import_limits_from({"session_import": {"max_zip_mb": 5}}, "dep.yaml")
    assert limits.max_zip_bytes == 5 * MB and limits.max_unpacked_bytes == 2048 * MB


@pytest.mark.parametrize("bad", [0, -3, "big", True, None])
def test_bad_value_refused_in_plain_words(bad):
    with pytest.raises(ValueError, match=r"session_import\.max_unpacked_mb in the deployment file dep\.yaml must be a number"):
        session_import_limits_from({"session_import": {"max_unpacked_mb": bad}}, "dep.yaml")


def _bomb(prefix: str = "") -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(prefix + "session.json", "{}")      # the member that makes the layout (a session zip, or a bundle when the prefix holds `/session/<id>/`)
        zf.writestr(prefix + "effective_run.yaml", "x: 1\n")
        zf.writestr(prefix + "pad.bin", b"\0" * (5 * MB))       # a few KB zipped, 5 MB unpacked
    return buf.getvalue()


def test_bundle_unpacked_limit_refuses_small_zip(tmp_path):
    data = _bomb("20261214_000000_x/session/s_20260101T000000_abc123/")
    assert len(data) < 50_000
    limits = SessionImportLimits(max_zip_bytes=10**9, max_unpacked_bytes=2 * MB, where="session_import.max_unpacked_mb in the deployment file x.yaml")
    mgr = SessionManager(tmp_path / "app")
    with pytest.raises(SessionImportRefused, match=r"would unpack to.*session_import\.max_unpacked_mb"):
        mgr.import_session_zip(data, limits=limits)


def test_session_unpacked_limit_refuses_small_zip(tmp_path):
    limits = SessionImportLimits(max_zip_bytes=10**9, max_unpacked_bytes=2 * MB, where="the test")
    mgr = SessionManager.__new__(SessionManager)
    mgr.writable = True
    with pytest.raises(SessionImportRefused, match="would unpack to"):
        mgr.import_session_zip(_bomb("s_20260101T000000_abc123/"), limits=limits)


def test_export_warning_above_limit_only():
    limits = SessionImportLimits(max_zip_bytes=1000, max_unpacked_bytes=10**9, where="session_import.max_zip_mb in dep.yaml")
    assert export_size_warning(1000, limits) is None
    line = export_size_warning(1001, limits)
    assert line and "session_import.max_zip_mb" in line and "1001" in line


def _forged(prefix: str) -> bytes:
    """A zip whose central directory declares 100 bytes for a member that really holds 5 MB (the declared size is what the limit check reads)."""
    import struct
    raw = bytearray(_bomb(prefix))
    # the central directory header (PK\x01\x02) of pad.bin: uncompressed size at offset 24
    pos = 0
    while True:
        pos = raw.find(b"PK\x01\x02", pos)
        assert pos >= 0
        name_len = struct.unpack_from("<H", raw, pos + 28)[0]
        if bytes(raw[pos + 46:pos + 46 + name_len]).endswith(b"pad.bin"):
            struct.pack_into("<I", raw, pos + 24, 100)
            break
        pos += 4
    return bytes(raw)


def test_forged_declared_size_fails_safely_and_writes_nothing(tmp_path):
    data = _forged("s_20260101T000000_abc123/")
    with zipfile.ZipFile(io.BytesIO(data)) as zf:       # the header now lies: declared 100, real 5 MB
        assert {i.filename: i.file_size for i in zf.infolist()}["s_20260101T000000_abc123/pad.bin"] == 100
        with pytest.raises(zipfile.BadZipFile):         # zipfile stops reading at the declared size (Bad CRC-32 / size)
            zf.read("s_20260101T000000_abc123/pad.bin")
    limits = SessionImportLimits(max_zip_bytes=10**9, max_unpacked_bytes=2 * MB, where="the test")   # the declared total passes the limit
    mgr = SessionManager.__new__(SessionManager)
    mgr.writable = True
    root_before = sorted(tmp_path.rglob("*"))
    with pytest.raises((ValueError, zipfile.BadZipFile)) as err:   # refused or failed: never imported
        mgr.import_session_zip(data, limits=limits)
    assert not isinstance(err.value, AttributeError)
    assert sorted(tmp_path.rglob("*")) == root_before   # nothing was written


def test_export_over_the_limit_warns_and_still_delivers_the_zip(tmp_path, monkeypatch):
    from app.tests.test_cache_chain import World
    from app.tests.test_export_download_path import _download_function, _run
    world = World(tmp_path)
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    small = SessionImportLimits(max_zip_bytes=1000, max_unpacked_bytes=10**9, where="session_import.max_zip_mb in the deployment file x.yaml")
    monkeypatch.setattr(SessionImportLimits, "default", classmethod(lambda cls: small))
    notes = []
    yielded = _run(_download_function(world, view, notes, monkeypatch))
    names = zipfile.ZipFile(io.BytesIO(yielded[0])).namelist()
    assert any(n.endswith("/README.txt") for n in names) and "EXPORT_NOT_CREATED.txt" not in names     # still delivered
    assert [m for t, m in notes if t == "warning" and "more than the zip limit" in m and "session_import.max_zip_mb" in m], notes
    # control: with the default limit there is no such warning
    monkeypatch.undo()
    notes2 = []
    _run(_download_function(world, view, notes2, monkeypatch))
    assert not [m for t, m in notes2 if "zip limit" in m]
