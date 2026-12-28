"""write_anchor must store the table where fsync of a read-only handle fails, as on Windows (the portable release failed with EBADF on the Windows runner)."""
import errno
import os

import polars as pl

from transformer.anchor import read_anchor_if_key, write_anchor


def test_write_anchor_stores_under_windows_fsync_rules(tmp_path, monkeypatch):
    real_fsync, real_builtin_open = os.fsync, open
    read_only = set()

    def fake_fsync(fd):
        if fd in read_only:
            raise OSError(errno.EBADF, "Bad file descriptor")
        return real_fsync(fd)

    def tracking_open(path, mode="r", *a, **k):
        handle = real_builtin_open(path, mode, *a, **k)
        (read_only.add if mode in ("r", "rb") else read_only.discard)(handle.fileno())
        return handle

    monkeypatch.setattr(os, "fsync", fake_fsync)
    monkeypatch.setattr("builtins.open", tracking_open)
    path = tmp_path / "t.parquet"
    write_anchor(pl.DataFrame({"a": [1, 2]}).lazy(), path, key="k1")
    assert path.is_file()
    assert pl.read_parquet(path)["a"].to_list() == [1, 2]
