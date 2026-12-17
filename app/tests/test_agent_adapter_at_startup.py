"""Starting the app builds no Claude adapter and the old adapter code is gone (BP-S21; it replaces the test of the old adapter built at start).

The old BLUEPRINT built its agent adapter when the app was imported (an auth probe, `claude -p ok`, several seconds; CONTROLS-FIX-1). The adapter, its module
(`blueprint_arch.agent_adapter`) and the bootloader call (`get_agent_adapter`) are removed. The helper of the new screen (`app/blueprint/helper_*`) makes its adapter only
when the user asks, inside `make_adapter`. This test imports the app in a child process, with the helper allowed (`developer`) and not (`standalone`), and checks that the old
module is not loaded, cannot be imported, and that the bootloader has no call that builds an adapter.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_agent_adapter_at_startup.py -q
"""
import subprocess
import sys
import textwrap
from pathlib import Path

from app.tests.fresh_user_data import with_fresh_user_data
from app.tests.subprocess_env import app_env

REPO = Path(__file__).resolve().parents[2]
LOCAL = "testing/deployments/local.yaml"

CHILD = textwrap.dedent("""
    import sys
    import app.src.main
    from app.src.bootloader import bootloader
    print("LOADED", sorted(m for m in sys.modules if m in ("blueprint_arch.agent_adapter", "blueprint_arch.agent_context")))
    try:
        import blueprint_arch.agent_adapter
        print("OLD_MODULE_IMPORTS True")
    except ImportError:
        print("OLD_MODULE_IMPORTS False")
    print("HAS_OLD_ADAPTER_CALL", hasattr(bootloader, "get_agent_adapter"))
""")


def _run(app_features, tmp_path):
    env = app_env(SPARMVET_APP_FEATURES=app_features, SPARMVET_DEPLOYMENT=with_fresh_user_data(LOCAL, tmp_path))
    out = subprocess.run([sys.executable, "-c", CHILD], cwd=REPO, env=env, capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, out.stderr[-1500:]
    return [line for line in out.stdout.splitlines() if line.startswith(("LOADED", "HAS_OLD", "OLD_MODULE"))]


def test_developer_builds_no_adapter_at_start(tmp_path):
    assert _run("developer", tmp_path) == ["LOADED []", "OLD_MODULE_IMPORTS False", "HAS_OLD_ADAPTER_CALL False"]


def test_an_app_features_without_the_agent_loads_none(tmp_path):
    assert _run("standalone", tmp_path) == ["LOADED []", "OLD_MODULE_IMPORTS False", "HAS_OLD_ADAPTER_CALL False"]
