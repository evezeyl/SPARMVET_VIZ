"""zip_write.py - the one way the app writes a zip, so that a setting of the computer never stops it.

# @deps
# provides: class:ZipWriter (a `zipfile.ZipFile` whose member times are always ones a zip can hold), function:zip_date_time, function:drop_unreadable_source_date_epoch
# consumed_by: app/handlers/export_handlers.py, app/modules/export_refusal.py, app/modules/session_manager.py, app/handlers/test_lab_handlers.py, libs/blueprint_arch/src/blueprint_arch/draft_session.py
# @end_deps

A zip holds no date before 1980 or after 2107. The standard library takes the time of a member from the variable `SOURCE_DATE_EPOCH` of the computer and
fails on a date outside these years, or on a value that is no number. Here the time is the nearest one the zip can hold (a value that is no number counts
as not set). The bytes of the members, their names and their compression are those of `zipfile.ZipFile`.
"""
import datetime
import os
import time
import zipfile

_FIRST = (1980, 1, 1, 0, 0, 0)
_LAST = (2107, 12, 31, 23, 59, 58)


def zip_date_time() -> tuple:
    """The date and time of a member written now: `SOURCE_DATE_EPOCH` when it is a number, else the clock, kept inside what a zip holds."""
    try:
        seconds = int(os.environ.get("SOURCE_DATE_EPOCH") or time.time())
    except ValueError:
        seconds = int(time.time())
    try:
        moment = tuple(time.localtime(seconds)[:6])
    except (OverflowError, OSError, ValueError):
        return _FIRST if seconds < 0 else _LAST
    if moment[0] < _FIRST[0]:
        return _FIRST
    return _LAST if moment[0] > _LAST[0] else moment


def drop_unreadable_source_date_epoch() -> bool:
    """Remove `SOURCE_DATE_EPOCH` from this process when no date can be made of it; True when removed.

    The programs that write figures and reports (matplotlib, Quarto, LaTeX) read the variable themselves and fail on such a value. A number they can read is left as it is.
    """
    value = os.environ.get("SOURCE_DATE_EPOCH")
    if not value:
        return False
    try:
        datetime.datetime.fromtimestamp(int(value), datetime.timezone.utc)
    except (OverflowError, OSError, ValueError):
        os.environ.pop("SOURCE_DATE_EPOCH", None)
        return True
    return False


class ZipWriter(zipfile.ZipFile):
    """`zipfile.ZipFile` for writing: member times come from `zip_date_time`; a file added with `write` whose own time is outside the zip's years is kept too."""

    def __init__(self, file, mode="w", *args, **kwargs):
        kwargs.setdefault("strict_timestamps", False)
        super().__init__(file, mode, *args, **kwargs)

    def writestr(self, zinfo_or_arcname, data, compress_type=None, compresslevel=None):
        if not isinstance(zinfo_or_arcname, zipfile.ZipInfo):
            info = zipfile.ZipInfo(zinfo_or_arcname, date_time=zip_date_time())
            info.compress_type, info.compress_level = self.compression, self.compresslevel
            # the rights `zipfile` itself gives a member named by text
            info.external_attr = (0o40775 << 16) | 0x10 if info.filename.endswith("/") else 0o600 << 16
            zinfo_or_arcname = info
        super().writestr(zinfo_or_arcname, data, compress_type, compresslevel)
