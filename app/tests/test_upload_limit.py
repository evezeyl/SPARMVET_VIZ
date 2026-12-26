"""A browser upload that is too large is refused at shiny's `uploadInit`, before a byte of the file is sent (`app/shared/upload_limit.py`).

# @deps
# consumes: app/shared/upload_limit.py, libs/utils/src/utils/size_limits.py, shiny (the uploadInit message and its private handler table)
# @end_deps
"""
import asyncio
import inspect

import pytest
from shiny.session._session import AppSession
from shiny.types import SafeException

from app.shared import upload_limit
from utils import size_limits
from utils.size_limits import MB

ZIP_BYTES = 3 * MB


def test_a_data_file_is_refused_just_above_its_limit_and_a_zip_above_the_limit_of_zips():
    with size_limits.using(max_data_file_mb=1):
        assert upload_limit.refusal_of([{"name": "a.tsv", "size": MB}], ZIP_BYTES) is None
        said = upload_limit.refusal_of([{"name": "a.tsv", "size": MB + 1}], ZIP_BYTES)
        assert "'a.tsv' is too large" in said and "Nothing was sent." in said and "size_limits.max_data_file_mb" in said
        assert upload_limit.refusal_of([{"name": "s.ZIP", "size": ZIP_BYTES}], ZIP_BYTES) is None      # a zip is not a data file
        said = upload_limit.refusal_of([{"name": "s.zip", "size": ZIP_BYTES + 1}], ZIP_BYTES)
        assert "'s.zip' is too large" in said and "session_import.max_zip_mb" in said
        both = upload_limit.refusal_of([{"name": "a.tsv", "size": 1}, {"name": "b.tsv", "size": 2 * MB}], ZIP_BYTES)
        assert "'b.tsv'" in both


def test_shiny_still_has_the_handler_this_guard_puts_itself_in_front_of():
    """A new shiny version that moves it must be seen here, not by a user."""
    assert "_message_handlers" in inspect.getsource(AppSession.__init__)
    assert 'set_message_handler("uploadInit"' in inspect.getsource(AppSession._init_message_handlers)


class Session:
    def __init__(self):
        async def shiny_answer(files):
            self.asked.append(files)
            return {"jobId": "1"}

        self.asked, self._message_handlers = [], {"uploadInit": (shiny_answer, None)}

    def set_message_handler(self, name, handler):
        self.answer = handler


def test_shiny_answers_a_file_within_the_limit_and_is_never_asked_about_a_large_one():
    session, shown = Session(), []
    upload_limit.install(session, zip_bytes=ZIP_BYTES, on_refused=shown.append)
    with size_limits.using(max_data_file_mb=1):
        assert asyncio.run(session.answer([{"name": "a.tsv", "size": MB}])) == {"jobId": "1"}
        with pytest.raises(SafeException, match="too large"):
            asyncio.run(session.answer([{"name": "a.tsv", "size": MB + 1}]))
    assert len(session.asked) == 1 and len(shown) == 1 and "'a.tsv' is too large" in shown[0]


@pytest.mark.parametrize("handlers", ["no attribute", {}, None, {"uploadInit": None}, {"uploadInit": ()}, {"uploadInit": ("text", None)}])
def test_with_another_form_of_shiny_the_session_starts_without_the_check_and_says_so(handlers, caplog):
    session = Session()
    if handlers == "no attribute":
        del session._message_handlers
    else:
        session._message_handlers = handlers
    upload_limit.install(session, zip_bytes=ZIP_BYTES, on_refused=lambda said: None)
    assert not hasattr(session, "answer")      # shiny's own answer is left in place
    assert [r.levelname for r in caplog.records] == ["WARNING"]
