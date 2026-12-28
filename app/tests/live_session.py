"""A session with a record on disk, under the id a test names: every write of a session's logs asks for one (D-0683, D-0982).

# @deps
# provides: function:live_session
# consumes: app/modules/session_register.py, app/modules/app_root.py
# @end_deps
"""
from pathlib import Path

from app.modules import session_register as sr
from app.modules.app_root import app_folder


def live_session(user_data, session_id: str) -> str:
    """Write the record of `session_id` under `user_data` when there is none (the sessions folder that cannot be made is left to the test that wants it)."""
    try:
        folder = Path(app_folder(user_data, "sessions")) / session_id
        if not sr.register_path(folder).exists():
            folder.parent.mkdir(parents=True, exist_ok=True)
            sr.write_register(folder, sr.new_register("a_recipe", "0" * 64, {}, session_id=session_id))
    except (NotADirectoryError, FileExistsError):
        pass      # the test put a file where the folder of the user would be
    return session_id
