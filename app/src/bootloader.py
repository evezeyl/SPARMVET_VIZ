# @deps
# provides: constant:APP_FOLDER, function:app_file (a file that belongs to the app, found from the app's own folder), function:told_at_start, constant:PUT_BACK, method:get_base_css_path, Bootloader (class), bootloader (global singleton instance), SidebarConfig (dataclass), method:get_palettes, method:get_contact, method:get_session_import_limits (D-0283), method:get_session_growth_limits, attr:available_data_analysis_recipes, attr:rejected_data_analysis_recipes (ADR-094 HOME load gate, structure check only since D1), method:data_status (the data check of one chosen recipe, D-0760/D-0768), method:named_recipe_failure (D-0767), property:recipe_named, method:recipe_selector_choices (D2), method:recheck_changed_data_analysis_recipes + attr:data_analysis_recipe_gate_version + attr:discovered_data_analysis_recipes (GATE-GAP-1), method:get_default_data_analysis_recipe (None = no recipe chosen, D2), attr:has_usable_data_analysis_recipe (issue #38 empty-state gate), attr:rejected_gallery_examples, attr:stale_gallery_pictures (D-0400), attr:gallery_index_status (gallery check at start, DEC48), method:take_stored_tables_notice (the one notice of the cache version sweep)
# consumes: libs/utils/src/utils/portable_names.py (nfc, collision_groups: the recipe id is the file name in NFC, two names that are one id are refused), app/modules/app_root.py (build_app_root, app_root, app_folder), yaml, os, pathlib, typing, dataclasses, connector (get_connector), utils.config_loader (project_root_of, inside_root), utils.recipe_loader (load_recipe: the list of the files the loader reads, for the watch list of recipes), utils.table_keys (CACHE_VERSION_META, ENGINE_CACHE_VERSION, stored_tables_rebuilt_notice: the sweep of stored tables of another cache version at start, D-0240), libs/transformer/src/transformer/anchor.py (remove_tables_of_other_version, deferred import), app.modules.steps_effect (clean_trials: the trial folders of tried audit steps are removed at start, deferred import), app.modules.deployment_error, app/modules/check_key.py (recipe_key, data_files_key), app/shared/reuse.py (kept_result), app.shared.gate (validate_data_analysis_recipe, checker_advices — HOME's gate, with name_check=name_problem of app.modules.name_budget), app.modules.home_data_check (check_data_analysis_recipe_data, data_paths_of), app.modules.data_analysis_recipe_validator (read_data_analysis_recipe_header, resolve_contact, DataStatus — ADR-094), app.modules.gallery_examples (check_gallery_at_start, deferred import), app.modules.renamed_keys, app.modules.session_manager (session_import_limits_from, deferred import), utils.path_expansion, utils.recipe_guide (max_kb_from, set_max_kb: the limit of a shown guide, D-1768), app/shared/build.py (STORED_SEPARATOR), app/shared/helper_deployment.py (helper_off_reason, D-1300)
# consumed_by: app.src.server, app.src.ui, app.handlers.home_theater, app.handlers.gallery_handlers, app.modules.sidebar_registry
# doc: ADR-031, ADR-026, ADR-048, ADR-073, ADR-076, ADR-078, ADR-087, ADR-094 (issue #38 closure note), project_conventions.md §"Deployment Resolution"
# @end_deps
# app/src/bootloader.py
#
# Deployment resolution chain (ADR-048 §4) — first match wins:
#   Level 1: SPARMVET_DEPLOYMENT env var       — Galaxy XML, IRIDA, Docker Compose, systemd
#   Level 2: ~/.sparmvet/deployment.yaml        — local PC (scientist/admin places once)
#   Level 3: /etc/sparmvet/deployment.yaml      — institutional server (sysadmin places at deploy)
#   Level 4: testing/deployments/local.yaml — developer repo fallback
#
# Connector lifecycle (ADR-048 §5, Option B):
#   After deployment load, the appropriate connector is instantiated via get_connector().
#   connector.fetch_data() runs first (no-op for filesystem/Galaxy; downloads for IRIDA).
#   connector.resolve_paths() is then the authoritative source for all location paths.
#   get_location() reads from those resolved paths directly.
import yaml
import os
import sys
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Any

from app.modules.app_features_validator import ignored_requirements
from app.modules.deployment_error import DeploymentError, exit_if_errors
from utils.deployment_error import CONTAINER_PAGE, DEPLOYMENT_GUIDE
from app.modules.data_analysis_recipe_validator import read_data_analysis_recipe_header, resolve_contact, DataStatus, find_data_analysis_recipes, data_status_of
from app.shared.helper_deployment import helper_off_reason
from app.shared.gate import validate_data_analysis_recipe
from app.modules.name_budget import name_problem
from app.modules.home_data_check import check_data_analysis_recipe_data, data_paths_of
from app.modules.check_key import data_files_key, recipe_key
from app.shared.reuse import kept_result
from utils.config_loader import inside_root, project_root_of
from utils.example_data import example_data_file_of
from utils.size_limits import size_limits_from
from utils.recipe_loader import load_recipe
from utils.table_keys import CACHE_VERSION_META, ENGINE_CACHE_VERSION, stored_tables_rebuilt_notice, files_signature
from utils.path_expansion import expand_deployment_paths
from utils import location_overrides, portable_names, recipe_guide
from app.modules.app_root import AppRootError, app_folder, app_root, blueprint_folder_inside_home, build_app_root
from app.modules.recipe_start import NO_RECIPE_PROMPT, initial_recipe
from app.modules.pipeline_data import PIPELINE_DATA_KEY, resolve_pipeline_data
from app.modules.import_switch import Uploads
from app.modules.renamed_keys import (
    renamed_app_features_key_errors,
    renamed_deployment_key_errors,
    renamed_env_var_errors,
)

# The folder of the app itself (it holds app/, config/ and libs/). Every file that belongs to the app is found from here, never from the folder the app happens to be started from:
# that folder may hold no such file, or another one (another style sheet, other colours of the same palette name).
APP_FOLDER = Path(__file__).resolve().parents[2]


def app_file(relative: str) -> Path:
    """The full path of a file that belongs to the app, given from the app's own folder (`config/ui/theme.css`)."""
    return APP_FOLDER / relative


BASE_STYLESHEET = "config/ui/theme.css"
PALETTES_FILE = "config/palettes.yaml"
TESTLAB_RIGHT_FILE = "config/ui/sidebars/testlab_standard_right.yaml"
# (file, the flag that makes the app read it, or None): without one of them the page cannot be made, so the app does not start
NEEDED_APP_FILES = ((BASE_STYLESHEET, None), (TESTLAB_RIGHT_FILE, "test_lab_enabled"), ("app/src/www/formula_columns.js", "blueprint_enabled"))
# (file, the flag, what is missing without it): the app starts and says it. Words PROVISIONAL.
TOLD_APP_FILES = (
    ("app/src/help/home.md", None, "the help button of that user space shows no text"),
    ("app/src/help/gallery.md", "gallery_enabled", "the help button of that user space shows no text"),
    ("app/src/help/blueprint.md", "blueprint_enabled", "the help button of that user space shows no text"),
    ("app/src/help/test_lab.md", "test_lab_enabled", "the help button of that user space shows no text"),
    ("config/ui/agents/recipe_agent.md", "blueprint_agent_enabled", "the Claude helper is off"),
)
PUT_BACK = "Put the file back from the release or the repository the app came from"


def told_at_start(text: str) -> None:
    """One plain line at the start for the person who runs the app. On the error stream: the release writes what the app prints into a log and leaves only errors in the window."""
    print(f"[Bootloader] WARNING: {text}", file=sys.stderr, flush=True)


def tell_passed_over_app_features(name: str, used: Path) -> None:
    """A short name means a file of the app. A different file of the same name under the start folder is not used: say so, so that nobody takes its flags for those of the run. Words PROVISIONAL."""
    other = (Path.cwd() / "config" / "app_features" / f"{name}.yaml").resolve()
    if other == used or not other.is_file() or not used.is_file():
        return
    try:
        if other.read_bytes() == used.read_bytes():
            return
    except OSError:
        pass      # one of them cannot be read, so they cannot be called the same
    told_at_start(f"the app features '{name}' are read from {used}; the file {other} in the folder the app was started from is not used (to use it, name it by its path).")


def empty_recipes_folder_message(folder, listed, settings_path) -> str:
    """The plain stop when the recipes folder holds no recipe at all: what is wrong, where the app looked, and what to do (no developer words)."""
    return "\n".join([
        "",
        "SPARMVET-VIZ cannot start: its recipes folder is empty, or it is not the folder you meant.",
        f"  The app looked in:  {folder}",
        f"  The settings list these recipes: {', '.join(listed)}, and none of them is there.",
        "  What to do:",
        "    - If you moved to a new copy of the app (an update): copy the recipe files (the .yaml files and the folders next to them) from the recipes folder of the old copy into the folder above.",
        f"    - If you keep your recipes in another folder: write its full path after data_analysis_recipes in the settings file ({settings_path}) and start again.",
        "  Nothing was changed. Start the app again when the recipes are in place.",
        ""])



# TEST_LAB brings its right panel (D-1888): the decisions of the open tool and Undo are in that panel, in the slot below.
TESTLAB_DECISIONS_SLOT = "test_lab_decisions"


@dataclass
class SidebarConfig:
    """Resolved sidebar configuration for one workspace × side combination (ADR-073)."""
    visible: bool = True
    panels: list = field(default_factory=list)



def _testlab_right_panel(written) -> "SidebarConfig":
    """TEST_LAB's right panel when the lab is on (D-1888): the standard one when none is written or it says `visible: false`; a written one is kept,
    and the decisions slot (with Undo) is added when it lacks it."""
    if not written or not written.get("visible", True):
        written = yaml.safe_load(app_file(TESTLAB_RIGHT_FILE).read_text(encoding="utf-8"))
    panels = list(written.get("panels") or [])
    if not any(isinstance(p, dict) and p.get("type") == TESTLAB_DECISIONS_SLOT for p in panels):
        panels.append({"type": TESTLAB_DECISIONS_SLOT})
    return SidebarConfig(visible=True, panels=panels)

_RESOLUTION_LEVEL_LABELS = {
    1: "SPARMVET_DEPLOYMENT env var",
    2: "~/.sparmvet/deployment.yaml (user-level)",
    3: "/etc/sparmvet/deployment.yaml (system-level)",
    4: "testing/deployments/local.yaml (dev fallback)",
}


_KEPT_CHECKS = 4      # checks that passed kept per browser session, of each kind


class Bootloader:
    """
    System Bootloader (ADR-031, ADR-026, ADR-048).
    Handles path authority, UI app features feature toggling, and deployment resolution.

    Deployment resolution chain (ADR-048 §4):
        1. SPARMVET_DEPLOYMENT env var  — explicit path; used by Galaxy/IRIDA/Docker
        2. ~/.sparmvet/deployment.yaml  — user-level; local PC without env var
        3. /etc/sparmvet/deployment.yaml — system-level; admin-placed on server
        4. testing/deployments/local.yaml — repo dev fallback

    See project_conventions.md §"Deployment Resolution" for full details.
    """
    # ADR-031: Static Cache Layer
    _app_features_cache: Dict[str, Dict[str, Any]] = {}
    _deployment_cache: Dict[str, Dict[str, Any]] = {}          # keyed by resolved deployment path string
    _resolved_locations_cache: Dict[str, Dict[str, Path]] = {}  # keyed by resolved deployment path string

    # Hierarchical Asset Cache: data_analysis_recipe_id -> dataset_id -> plot_id -> asset_type -> asset
    _asset_cache: Dict[str, Dict[str, Dict[str, Dict[str, Any]]]] = {}

    def get_cached_asset(self, data_analysis_recipe_id: str, dataset_id: str, plot_id: str, asset_type: str) -> Any:
        try:
            return self._asset_cache[data_analysis_recipe_id][dataset_id][plot_id][asset_type]
        except KeyError:
            return None

    def set_cached_asset(self, data_analysis_recipe_id: str, dataset_id: str, plot_id: str, asset_type: str, asset: Any):
        if data_analysis_recipe_id not in self._asset_cache:
            self._asset_cache[data_analysis_recipe_id] = {}
        if dataset_id not in self._asset_cache[data_analysis_recipe_id]:
            self._asset_cache[data_analysis_recipe_id][dataset_id] = {}
        if plot_id not in self._asset_cache[data_analysis_recipe_id][dataset_id]:
            self._asset_cache[data_analysis_recipe_id][dataset_id][plot_id] = {}
        self._asset_cache[data_analysis_recipe_id][dataset_id][plot_id][asset_type] = asset

    def __init__(self, app_features: str | None = None):
        exit_if_errors(renamed_env_var_errors(os.environ))
        # App features resolved after deployment load — see step 2 below
        self._app_features_kwarg = app_features

        # 1. Path Authority — 4-level deployment resolution (ADR-048 §4)
        self.deployment_path, self.deployment_level = self._resolve_deployment_path()
        print(
            f"[Bootloader] Deployment resolved at level {self.deployment_level} "
            f"({_RESOLUTION_LEVEL_LABELS[self.deployment_level]}): {self.deployment_path}"
        )

        # Load deployment (cached by resolved absolute path)
        _cache_key = str(self.deployment_path.resolve())
        if _cache_key not in self._deployment_cache:
            self._deployment_cache[_cache_key] = self._load_deployment_config()
        self.deployment_config = self._deployment_cache[_cache_key]
        exit_if_errors(renamed_deployment_key_errors(self.deployment_config, str(self.deployment_path)))
        # D-1096, D-1101: the environment variables of the folders win over the settings file; the cached dict is shared, so the app works on a copy
        self.deployment_config, self.location_origins = self._apply_location_overrides(self.deployment_config)
        if self.deployment_level == 4 and not self.deployment_config.get("project_root") and Path.cwd().resolve() != APP_FOLDER:
            # The development file belongs to the app, so its folders are those of the app. Started in the app's folder they are the same folders, and keep their short names in every message.
            self.deployment_config = {**self.deployment_config, "project_root": str(APP_FOLDER)}
        _switch = (self.deployment_config.get("branding") or {}).get("show_recipe_name", True)
        if not isinstance(_switch, bool):
            exit_if_errors([DeploymentError(
                component="Bootloader",
                problem=f"branding.show_recipe_name must be true or false, not {_switch!r}.",
                location=f"branding.show_recipe_name in {self.deployment_path}",
                fix="Write show_recipe_name: true (the recipe's name is shown in the HOME banner) or show_recipe_name: false (no recipe banner), "
                    "or delete the key (it is read as true).",
                who="operator",
                reference=DEPLOYMENT_GUIDE,
            )])

        # ADR-048 deployment fields (all optional in local dev deployment)
        project_root_str = self.deployment_config.get("project_root")
        self.project_root: Path | None = Path(project_root_str) if project_root_str else None
        self.default_data_analysis_recipe: str | None = self.deployment_config.get("default_data_analysis_recipe")
        self.default_app_features: str | None = self.deployment_config.get("default_app_features")
        # W6 (D-0974, D-0976, D-1007): the file a pipeline writes to hand its data to the app: the deployment's `pipeline_data`, which SPARMVET_PIPELINE_DATA overrides for one run.
        # None: not a pipeline run. Checked in `_validate_deployment`; read by every view's orchestrator (`server.py`).
        _pipeline = resolve_pipeline_data(self.deployment_config, os.environ)
        self.pipeline_data: Path | None = _pipeline.path
        self.pipeline_data_source: str = _pipeline.source
        self.deployment_type: str = self.deployment_config.get("deployment_type", "filesystem")

        # Connector lifecycle (ADR-048 §5, Option B):
        # fetch_data() runs once at startup — no-op for filesystem/Galaxy, downloads for IRIDA.
        # resolve_paths() is then the single authoritative source for all location paths.
        _cache_key = _cache_key + "|" + repr((self.deployment_config.get("project_root"), sorted((self.deployment_config.get("locations") or {}).items())))   # the variables are part of what was resolved
        if _cache_key not in self._resolved_locations_cache:
            try:
                from connector import get_connector
                _conn = get_connector(self.deployment_config)
                print(f"[Bootloader] Connector: {_conn.__class__.__name__} — fetch_data()")
                _conn.fetch_data()
                self._resolved_locations_cache[_cache_key] = _conn.resolve_paths()
            except Exception as _exc:
                exit_if_errors([DeploymentError(
                    component="Bootloader",
                    problem=f"Connector initialisation failed: {_exc}",
                    location=str(self.deployment_path),
                    fix=(
                        "Check that all credentials and endpoints declared in the deployment "
                        "deployment are reachable. For IridaConnector: verify SPARMVET_IRIDA_TOKEN "
                        "is set and the IRIDA server is accessible. For BioBlendConnector: verify "
                        "GALAXY_URL and GALAXY_API_KEY. For FilesystemConnector: verify path "
                        "entries under 'locations:' exist on disk."
                    ),
                    who="operator",
                )])
        self._resolved_locations: Dict[str, Path] = self._resolved_locations_cache[_cache_key]

        # Keep raw locations dict for backward compat (key validation only)
        self.locations = self.deployment_config.get("locations", {})

        # D-1596: the folders a data file named by an example-data list or by the pipeline may lie in, built here ONCE from the resolved deployment (the project folder, the
        # existing `locations` keys, the folder of the pipeline data file); every reader of such a list is handed this.
        from utils.data_folders import folders_from
        self.allowed_data_folders: tuple = folders_from(APP_FOLDER, self.project_root, self._resolved_locations, self.pipeline_data)      # the folder of the app itself, not the folder it was started from

        # Validate required location keys
        self._validate_deployment()

        # 1a. BLUEPRINT's folder must not sit inside the folder HOME reads recipes from (BP-S12c, D-1144; words PROVISIONAL). Checked before anything is made.
        _inside = blueprint_folder_inside_home(self.get_location("user_data"), self.get_location("data_analysis_recipes"))
        if _inside:
            exit_if_errors([DeploymentError(
                component="Bootloader",
                problem=_inside,
                location=f"locations.user_data and locations.data_analysis_recipes in {self.deployment_path}",
                fix="Name a user directory that is not inside the recipes folder, or a recipes folder that does not contain the user directory.",
                who="operator",
            )])

        # 1b. The app's own folder in the user's place (session register slice S2, M742): built here, once, creating only what is missing.
        try:
            self.app_root_report = build_app_root(self.get_location("user_data"))
        except AppRootError as error:
            exit_if_errors([DeploymentError(
                component="Bootloader",
                problem=str(error),
                location=f"locations.user_data in {self.deployment_path}",
                fix="Free the place named in the line above (a file where the app needs a folder), or name another directory as locations.user_data.",
                who="operator",
                reference=DEPLOYMENT_GUIDE,
            )])
        print(f"[Bootloader] {self.app_root_report.text()}")

        # 2. App features logic — resolution order: kwarg > env var > deployment default_app_features > error
        self.app_features = (
            self._app_features_kwarg
            or os.environ.get("SPARMVET_APP_FEATURES")
            or self.default_app_features
        )
        if not self.app_features:
            exit_if_errors([DeploymentError(
                component="Bootloader",
                problem="No app features configured — cannot determine which feature flags to load.",
                location=(
                    "Resolution order checked: app_features= kwarg, SPARMVET_APP_FEATURES env var, "
                    f"default_app_features in {self.deployment_path} — all absent."
                ),
                fix=(
                    "Set the SPARMVET_APP_FEATURES environment variable (e.g. SPARMVET_APP_FEATURES=developer), "
                    f"or add 'default_app_features: developer' to {self.deployment_path}."
                ),
                who="operator",
            )])
        self.set_app_features(self.app_features)

        # 2b. The files of the app itself: a missing one is said here, before a user meets it.
        self._check_app_files()
        self.get_palettes()

        # 3. Data analysis recipes folder (agnostic discovery) + HOME structure gate (ADR-107, which supersedes ADR-094 on the gate).
        # Every discovered recipe gets its STRUCTURE check once at startup (a recipe with a bug never reaches
        # HOME's selector or its default slot: it is reported, with a contact, and the app keeps running on the
        # recipes that pass). The DATA is checked when the user chooses a recipe (`data_status`), never at start
        # and never removes a recipe from the list (D-0760, D-0768).
        self.data_analysis_recipes_dir = self.get_location("data_analysis_recipes")
        self._all_data_analysis_recipes = self._discover_data_analysis_recipes()
        self._gate_lock = threading.RLock()
        self.data_analysis_recipe_gate_version = 0
        self.available_data_analysis_recipes, self.rejected_data_analysis_recipes = (
            self._validate_data_analysis_recipes(self._all_data_analysis_recipes)
        )
        self._gate_state = {name: self._watch(path) for name, path in self._all_data_analysis_recipes.items()}
        self._recipe_scan_cache: dict[str, tuple] = {}   # recipe name -> (stat key of its files and folders, recipe files, content signature, data files): `_recipe_scan`
        self._copy_gate_cache: dict[str, tuple] = {}   # (run file of a session's copy of its template (W2), template) -> (signatures of the files of both, structure problems): `copy_gate`
        self._data_status_cache: dict[tuple, tuple] = {}   # (recipe name, the per-session mapping asked with) -> (signature of its files and data files, DataStatus): `data_status`
        self.default_data_analysis_recipe_name = self._resolve_default_data_analysis_recipe()

        # 4. Gallery check at start (DEC48, ADR-071): only when the Gallery is mounted. An example that fails is
        # left out of the index with its reason; the app never stops because of one.
        self._check_gallery_if_enabled()

        # 5. Stored tables: a writer killed in the middle leaves a hidden temporary file the size of a table (STALE-KEY-STORE-1).
        # Leftovers older than a short age are removed; a recent file may be a write in progress by another process.
        from transformer.anchor import remove_orphan_temporaries, remove_tables_of_other_version, remove_tables_without_separator
        from app.shared.build import STORED_SEPARATOR
        from app.shared.write_failure import write_failure_text
        anchors = self.get_app_folder("tables")
        # D-1553: the clean-up is not needed to run. A store folder that cannot be read or cleaned gives ONE plain line here and the app goes on; the first action that needs the
        # store says it again with the real cause (`opening_build.check_store`). A wrong cause is never named: the line carries the system's own reason.
        try:
            for removed in remove_orphan_temporaries(anchors):
                print(f"[Bootloader] Removed the leftover temporary file of a killed writer: tables/{removed}")
        except OSError as error:
            print("[Bootloader] " + write_failure_text("The stored tables, to clean up the leftover files of a killed writer", anchors, error, reading=True) + " The app starts anyway.")

        # 5b. Tried audit steps (the review of a step before it is applied): the trial folders are scratch, never read after a restart; a process killed in the middle leaves them here.
        # Scratch only: whatever goes wrong here (an unreadable folder, a link, an import) must never stop the start.
        try:
            from app.modules.steps_effect import TRIAL_FOLDER, clean_trials
            for removed in clean_trials(self.get_app_folder("audit_trial")):
                print(f"[Bootloader] Removed the leftover trial folder of an audit step that was tried: {TRIAL_FOLDER}/{removed}")
        except Exception as error:
            print(f"[Bootloader] The leftover trial folders of tried audit steps could not be cleaned ({type(error).__name__}: {error}); the app starts anyway.")

        # 5c. The intake folders of the views of an earlier run (W4a, `app/modules/session_data.py`): uploads and template copies of views that never became a session. Scratch only:
        # a file there was never part of a session (a session holds its own copies in its folder, D-1034).
        try:
            from app.modules.session_data import INTAKE_FOLDER_KEY, clean_intake
            from utils.links import is_any_link
            intake_root = self.get_app_folder(INTAKE_FOLDER_KEY)
            if is_any_link(intake_root):      # words PROVISIONAL
                print(f"[Bootloader] The intake folder {intake_root} is a link to another folder, so it was not cleaned: the app does not remove anything through a link.")
            clean_intake(intake_root)
        except Exception as error:
            print(f"[Bootloader] The leftover intake folders of earlier views could not be cleaned ({type(error).__name__}: {error}); the app starts anyway.")

        # 5d. The working copies of TEST_LAB's "Prepare and check files" of an earlier run (`app/modules/testlab_work.py`): named by their owner process like an intake folder; only a folder of that form whose process is gone is removed, anything else is left and said once.
        try:
            from app.modules.testlab_work import WORK_FOLDER_KEY, sweep as _sweep_work
            _sweep_work(self.get_app_folder(WORK_FOLDER_KEY))
        except Exception as error:
            print(f"[Bootloader] The leftover working copies of TEST_LAB could not be cleaned ({type(error).__name__}: {error}); the app starts anyway.")

        # 6. Stored tables of another cache version (D-0240): removed here, once, and the user is told in one sentence. A second
        # start finds none (they are gone), and a folder with nothing stored, or only tables of this version, says nothing.
        self._stored_tables_notice_lock = threading.Lock()
        self._stored_tables_notice: str | None = None
        stored_versions: list = []
        try:
            old_tables = remove_tables_of_other_version(anchors, CACHE_VERSION_META, ENGINE_CACHE_VERSION, stored_versions)
        except OSError as error:
            old_tables = []
            print("[Bootloader] " + write_failure_text("The stored tables, to clean up those of another cache version", anchors, error, reading=True) + " The app starts anyway.")
        if old_tables:
            print(f"[Bootloader] Removed {len(old_tables)} stored table(s) of another cache version (they are rebuilt when a recipe "
                  f"is opened): {', '.join('tables/' + name for name in old_tables)}")
            self._stored_tables_notice = stored_tables_rebuilt_notice(stored_versions)
        # 6b. Stored tables of the older naming (no recipe id in the file name, D-0771): they belong to no recipe and cannot be served; removed once, here and in the
        # audit folder, and again when a recipe is opened (`opening_build.run_opening`). A second start finds none.
        for folder_key in ("tables", "audit_tables"):
            try:
                unnamed = remove_tables_without_separator(self.get_app_folder(folder_key), STORED_SEPARATOR)
            except OSError as error:
                print("[Bootloader] " + write_failure_text(f"The stored tables ({folder_key}), to clean up those of the older naming", self.get_app_folder(folder_key), error, reading=True) + " The app starts anyway.")
                continue
            if unnamed:
                print(f"[Bootloader] Removed {len(unnamed)} stored table(s) of the older naming (the recipe id was not in the file name; they are rebuilt when a recipe "
                      f"is opened): {', '.join(folder_key + '/' + name for name in unnamed)}")

    def _check_app_files(self) -> None:
        """Say at the start which files of the app itself are missing (only those this start reads: a file of a user space that is off is not asked for). Without a style sheet, or a file the
        page is made from, the app stops with one plain error for each; for the others it starts and says what is missing. The palettes have a line of their own (`get_palettes`),
        a script of the page has its line in `app/src/ui.py`."""
        def missing(name: str, flag: str | None) -> bool:
            return (flag is None or self.is_enabled(flag)) and not app_file(name).is_file()

        errors = [DeploymentError(
            component="Bootloader",
            problem=f"A file of the app is missing: {name}.",
            location=str(app_file(name)),
            fix=f"{PUT_BACK}, then start again.",
            who="operator",
        ) for name, flag in NEEDED_APP_FILES if missing(name, flag)]
        own = self._own_stylesheet()
        if own is not None and not own.is_file():
            errors.append(DeploymentError(
                component="Bootloader",
                problem=f"The style sheet the deployment names is not there: {own}.",
                location=f"branding.theme_css in {self.deployment_path}; looked for as {own.absolute()}",
                fix="Write the full path of the style sheet (a relative path starts at the folder the app is started from), or remove theme_css to use the look of the app.",
                who="operator",
                reference=DEPLOYMENT_GUIDE,
            ))
        exit_if_errors(errors)
        for name, flag, without in TOLD_APP_FILES:
            if missing(name, flag):
                told_at_start(f"a file of the app is missing: {app_file(name)}. Without it {without}. {PUT_BACK}.")

    def take_stored_tables_notice(self) -> str | None:
        """The one sentence that tells the user that the stored tables are rebuilt, the first time it is asked for after a start
        that removed tables of another cache version; None every time after, and at a start that removed nothing. PROVISIONAL
        wording (`table_keys.stored_tables_rebuilt_notice`)."""
        with self._stored_tables_notice_lock:
            text, self._stored_tables_notice = self._stored_tables_notice, None
            return text

    def _check_gallery_if_enabled(self) -> None:
        """ADR-071: the gallery is touched only when `gallery_enabled` is on."""
        self.rejected_gallery_examples: dict[str, list[str]] = {}
        self.stale_gallery_pictures: dict[str, str] = {}
        self.gallery_index_status = "not_run"
        if self.is_enabled("gallery_enabled"):
            self._check_gallery_examples()

    def _check_gallery_examples(self) -> None:
        """Run the full gallery check once at startup; record what was left out (same reasons as the index rebuild)."""
        from app.modules.gallery_examples import check_gallery_at_start
        try:
            examples, self.gallery_index_status = check_gallery_at_start(self.get_location("gallery"))
        except Exception as error:  # a broken gallery folder must not stop the app
            self.gallery_index_status = "failed"
            print(f"[Bootloader] WARNING: the gallery check could not run: {error}")
            return
        self.rejected_gallery_examples = examples.rejected
        # D-0400 (built): the stored key of each picture against the files now; the picture is not drawn nor compared
        from viz_gallery.picture_key import stale_pictures
        self.stale_gallery_pictures = stale_pictures(self.get_location("gallery"), examples.accepted)
        for name, reason in self.stale_gallery_pictures.items():
            print(f"[Bootloader] WARNING: gallery example '{name}': {reason}")
        for name, reasons in examples.rejected.items():
            print(f"[Bootloader] WARNING: gallery example '{name}' is left out: {'; '.join(reasons)}")

    def _apply_location_overrides(self, config: dict) -> tuple[dict, Dict[str, str]]:
        """The deployment's folders after the environment variables SPARMVET_USER_DATA, SPARMVET_RECIPES_DIR and SPARMVET_GALLERY_DIR (D-1096, D-1101). A copy of the deployment is
        returned; the variables are applied before the connector resolves the paths, so its check that a folder exists runs on the final path. Says at the start where each folder came from."""
        where = str(self.deployment_path)
        try:
            locked = location_overrides.read_locked(config, where)
            applied = location_overrides.apply_to_locations(config.get("locations") or {}, f"settings file {where}", os.environ, locked)
        except location_overrides.LocationOverrideError as error:
            exit_if_errors([DeploymentError(
                component="Bootloader",
                problem=str(error),
                location=f"{where} and the environment",
                fix="Correct the environment variable or the settings file as the problem says, then start the app again.",
                who="operator",
                reference=CONTAINER_PAGE,
            )])
            raise
        for key, value in applied.locations.items():
            if key in location_overrides.LOCATION_VARIABLES:
                print(f"[Bootloader] folder {key}: {value}   (from the {applied.origins[key]})")
        if applied.locations == (config.get("locations") or {}):
            return config, applied.origins
        return {**config, "locations": applied.locations}, applied.origins

    def _resolve_deployment_path(self) -> tuple[Path, int]:
        """
        Resolve the deployment path via the 4-level priority chain (ADR-048 §4).

        Returns (resolved_path, level) where level ∈ {1, 2, 3, 4}.

        Raises FileNotFoundError if:
        - SPARMVET_DEPLOYMENT is set but points to a non-existent file (hard error — misconfiguration).
        - No deployment is found at any level (shows all checked paths in the message).

        Resolution order (first match wins):
            1. SPARMVET_DEPLOYMENT env var  — Galaxy XML, IRIDA container launch, Docker Compose, systemd
            2. ~/.sparmvet/deployment.yaml  — local PC (scientist or admin places this once at setup)
            3. /etc/sparmvet/deployment.yaml — institutional server (sysadmin places at deploy time)
            4. testing/deployments/local.yaml — developer running from repo root
        """
        # Level 1: explicit env var — fail hard if set but missing (misconfiguration, not "not found")
        env_deployment = os.environ.get("SPARMVET_DEPLOYMENT")
        if env_deployment:
            p = Path(env_deployment)
            if not p.exists():
                exit_if_errors([DeploymentError(
                    component="Bootloader",
                    problem=(
                        f"SPARMVET_DEPLOYMENT env var is set to '{env_deployment}' "
                        f"but the file does not exist."
                    ),
                    location=f"SPARMVET_DEPLOYMENT={env_deployment}",
                    fix=(
                        f"Either create the deployment file at '{env_deployment}', "
                        f"correct the path in SPARMVET_DEPLOYMENT, or unset the variable "
                        f"to fall through to lower-priority deployment locations."
                    ),
                    who="operator",
                )])
            return p, 1

        # Level 2: user-level config
        user_deployment = Path.home() / ".sparmvet" / "deployment.yaml"
        if user_deployment.exists():
            return user_deployment, 2

        # Level 3: system-level config
        system_deployment = Path("/etc/sparmvet/deployment.yaml")
        if system_deployment.exists():
            return system_deployment, 3

        # Level 4: dev repo fallback
        dev_fallback = app_file("testing/deployments/local.yaml")
        if dev_fallback.exists():
            return dev_fallback, 4

        exit_if_errors([DeploymentError(
            component="Bootloader",
            problem="No deployment found at any resolution level.",
            location=(
                f"Checked: (1) SPARMVET_DEPLOYMENT env var (not set), "
                f"(2) {Path.home() / '.sparmvet' / 'deployment.yaml'} (not found), "
                f"(3) /etc/sparmvet/deployment.yaml (not found), "
                f"(4) {dev_fallback} (not found)"
            ),
            fix=(
                "Set SPARMVET_DEPLOYMENT to an absolute path to your deployment file, "
                f"or put the file at {Path.home() / '.sparmvet' / 'deployment.yaml'}."
            ),
            who="operator",
            reference=DEPLOYMENT_GUIDE,
        )])
        raise FileNotFoundError("unreachable")  # satisfies type checker

    def _validate_deployment(self) -> None:
        """Exit with DeploymentError if required location keys are missing from resolved paths."""
        errors = []
        _setting = self.deployment_config.get(PIPELINE_DATA_KEY)
        if _setting is not None and not (isinstance(_setting, str) and _setting.strip()):
            errors.append(DeploymentError(
                component="Bootloader",
                problem=f"{PIPELINE_DATA_KEY} must be the path of the pipeline's data file, not {_setting!r}.",
                location=f"{PIPELINE_DATA_KEY} in {self.deployment_path}",
                fix=f"Write {PIPELINE_DATA_KEY}: \"<path of the file the pipeline writes>\", or delete the key (no pipeline hands data to this deployment).",
                who="operator",
                reference=DEPLOYMENT_GUIDE,
            ))
        try:
            self.get_session_import_limits()
        except ValueError as exc:
            errors.append(DeploymentError(
                component="Bootloader",
                problem=str(exc),
                location=f"session_import in {self.deployment_path}",
                fix="Write session_import.max_zip_mb and session_import.max_unpacked_mb as numbers above 0 (megabytes), or remove the block to use the defaults.",
                who="operator",
            ))
        try:
            self.get_session_growth_limits()
        except ValueError as exc:
            errors.append(DeploymentError(
                component="Bootloader",
                problem=str(exc),
                location=f"session_growth in {self.deployment_path}",
                fix="Write session_growth.folder_limit_gb as a number of gigabytes above 0 and session_growth.sessions_limit as a whole number above 0. Remove a key to use its default (10 GB, 20 sessions).",
                who="operator",
            ))
        try:
            self.get_size_limits()
        except ValueError as exc:
            errors.append(DeploymentError(
                component="Bootloader",
                problem=str(exc),
                location=f"size_limits in {self.deployment_path}",
                fix="Write size_limits.max_data_file_mb and size_limits.max_step_rows as whole numbers above 0, or remove the block to use the defaults.",
                who="operator",
            ))
        try:
            self.get_plot_limits()
        except ValueError as exc:
            errors.append(DeploymentError(
                component="Bootloader",
                problem=str(exc),
                location=f"plot_limits in {self.deployment_path}",
                fix="Write the key of plot_limits as a whole number above 0, or remove the key to use the default.",
                who="operator",
            ))
        try:
            recipe_guide.set_max_kb(recipe_guide.max_kb_from(self.deployment_config, str(self.deployment_path)))
        except ValueError as exc:
            errors.append(DeploymentError(
                component="Bootloader",
                problem=str(exc),
                location=f"{recipe_guide.SETTING_BLOCK} in {self.deployment_path}",
                fix=f"Write {recipe_guide.SETTING_BLOCK}.{recipe_guide.SETTING_KEY} as a number of kB above 0 and at most {recipe_guide.HIGHEST_MAX_KB}, or remove the block to use {recipe_guide.DEFAULT_MAX_KB} kB.",
                who="operator",
                reference=DEPLOYMENT_GUIDE,
            ))
        exit_if_errors(errors)
        required = {"data_analysis_recipes", "user_data", "gallery"}
        missing = required - set(self._resolved_locations.keys())
        if missing:
            exit_if_errors([DeploymentError(
                component="Bootloader",
                problem=(
                    f"Deployment is missing required location keys: "
                    f"{sorted(missing)}"
                ),
                location=str(self.deployment_path),
                fix=(
                    f"Add the missing keys to the 'locations:' block in {self.deployment_path}. "
                    f"Required keys: data_analysis_recipes, user_data, gallery, each with the path of a folder."
                ),
                who="operator",
                reference=DEPLOYMENT_GUIDE,
            )])

    def set_app_features(self, app_features: str):
        """Load an app features file from a path or a short name.

        Accepts:
          - Absolute path: /path/to/my_app_features.yaml
          - Relative path: config/app_features/developer.yaml
          - Short name: developer  →  config/app_features/developer.yaml of the app's own folder, whatever folder the app is started from
        """
        self.app_features = app_features
        p = Path(app_features)
        if "/" in app_features or "\\" in app_features or app_features.endswith(".yaml"):
            self.app_features_path = p.resolve()
        else:
            # Short name: a file in config/app_features/
            self.app_features_path = app_file(f"config/app_features/{app_features}.yaml").resolve()
            tell_passed_over_app_features(app_features, self.app_features_path)

        cache_key = str(self.app_features_path)
        if cache_key not in self._app_features_cache:
            self._app_features_cache[cache_key] = self._load_app_features_config()

        self.config = self._app_features_cache[cache_key]
        print(f"[Bootloader] App features: {self.app_features} → {self.app_features_path}")
        # Operator lock: app_features_override in the deployment file is absolute, for example
        # data_ingestion_enabled: false when a pipeline always pushes the data. Applied per
        # instance, never into the cache shared by the class (it is keyed by file only).
        self.flags = {**self.config.get("flags", {}),
                      **(self.deployment_config.get("app_features_override") or {})}
        self.automation = self.config.get("automation", {})
        # D-1300: the Claude helper is on, the command line is allowed and the deployment does not say `users: one`: the app starts with the helper OFF for
        # this run (the flag is switched off here, so no adapter is made and no handler registers) and BLUEPRINT says why. The validator says it at start.
        self.helper_off_reason: str = helper_off_reason(self.config.get("blueprint_agent"), self.deployment_config.get("users"),
                                                        bool(self.flags.get("blueprint_agent_enabled", False)))
        if self.helper_off_reason:
            self.flags["blueprint_agent_enabled"] = False
        written = (((self.config.get("workspaces") or {}).get("test_lab") or {}).get("right_sidebar"))
        if self.is_enabled("test_lab_enabled") and isinstance(written, dict) and not written.get("visible", True):
            print(f"[Bootloader] workspaces.test_lab.right_sidebar.visible: false in {self.app_features_path} is not followed: TEST_LAB is on, and its decisions and Undo are in that panel.")

    @property
    def app_features_id(self) -> str:
        """The id of the app features file: its file name without the ending (the launch value may be a path)."""
        return self.app_features_path.stem

    @property
    def app_features_label_with_id(self) -> str:
        """What the export writes for the app features file: the ui_label with the file name beside it, for example "Web Demo (web-demo)" (D-0497).

        Without a ui_label it is the file name alone.
        """
        label = self.config.get("ui_label")
        return f"{label} ({self.app_features_id})" if label else self.app_features_id

    def _discover_data_analysis_recipes(self) -> Dict[str, str]:
        """Scans the project directory for YAML data analysis recipes.

        Decision (issue #38): this runs once, inside `Bootloader.__init__`, against the
        module-level `bootloader` singleton (`bottom of this file) — not per session and not
        re-run while the server is running. A recipe added, fixed, or removed on disk after
        the process started is not picked up until the app is restarted. Rescanning per
        session (or on a timer) is a separate, bigger change — live rescan would also need to
        invalidate `load_data_analysis_recipe`'s in-memory cache (`libs/utils/src/utils/table_keys.py`)
        and any session already using a now-removed recipe — and is not needed to close this
        issue: the common deployment pattern is "restart after changing recipes", same as any
        other app features/deployment config change today."""
        mf_files = find_data_analysis_recipes(self.data_analysis_recipes_dir)      # the example-data files (`<id>.data.yaml`, D-1022) are not recipes
        # the recipe id is the file name in NFC (D-1283): a macOS file name can arrive in the other Unicode form than the name typed in the deployment file or in `id:`; and two file names that
        # differ only by capitals or by the Unicode form are one id (D-1286), which a file system that ignores either would put in one file: refused in plain words, never chosen between
        same = portable_names.collision_groups(f.stem for f in mf_files)
        if same:
            exit_if_errors([DeploymentError(
                component="Bootloader",
                problem=f"Two data analysis recipe files have the same name when capitals and the Unicode form of a letter are ignored: {', '.join(' and '.join(repr(n) for n in g) for g in same)}.",
                location=f"data analysis recipes folder: {self.data_analysis_recipes_dir}",
                fix="Rename or remove one of each pair: the file name is the id of the recipe, and Windows and macOS would keep only one of the two files.",
                who="operator"
            )])
        found = {portable_names.nfc(f.stem): str(f) for f in mf_files}
        # D-0872 (PROVISIONAL key name): a deployment may list the recipes HOME offers, so that recipes made only for tests stay out of it.
        # Without the key every recipe of the folder is offered. A listed name that is not in the folder is refused in plain words.
        listed = self.deployment_config.get("listed_data_analysis_recipes")
        if listed is None:
            return found
        if not isinstance(listed, list) or not all(isinstance(n, str) for n in listed):
            exit_if_errors([DeploymentError(
                component="Bootloader",
                problem="listed_data_analysis_recipes must be a list of recipe names.",
                location=f"listed_data_analysis_recipes in {self.deployment_path}",
                fix="Write the file names, without .yaml, of the data analysis recipes HOME offers, one per line, or remove the key to offer every recipe of the folder.",
                who="operator"
            )])
        listed = [portable_names.nfc(n) for n in listed]
        missing = [n for n in listed if n not in found]
        if missing and not found:
            # an empty or wrong recipes folder is the mistake of a person who started a new copy of the app: one plain message, no code of the developers
            print(empty_recipes_folder_message(self.data_analysis_recipes_dir, listed, self.deployment_path), file=sys.stderr)
            sys.exit(1)
        if missing:
            exit_if_errors([DeploymentError(
                component="Bootloader",
                problem=f"The deployment lists data analysis recipes that are not in the recipes folder: {missing}.",
                location=f"listed_data_analysis_recipes in {self.deployment_path} (data analysis recipes folder: {self.data_analysis_recipes_dir})",
                fix=f"Use the file name without .yaml of a recipe of that folder. Found: {sorted(found) or 'none'}.",
                who="operator"
            )])
        return {n: found[n] for n in listed}

    def _contact_of(self, path: str) -> str | None:
        """The contact HOME shows for a rejected recipe: its own `info.contact`, else the deployment's, else None (ADR-094; read without loading the recipe)."""
        header = read_data_analysis_recipe_header(path)
        info = header.get("info") if header else None
        return resolve_contact(info, self.get_contact())

    def recipe_contact(self, name: str) -> str | None:
        """The contact HOME shows for a recipe (its `info.contact`, else the deployment's, else None)."""
        path = self._all_data_analysis_recipes.get(name)
        return self._contact_of(path) if path else self.get_contact()

    def _gate_one(self, path: str, correctable: str | None = None) -> tuple[list, str | None]:
        """The STRUCTURE check of the HOME load gate on one recipe: (problems, contact of a rejection).

        Only this check decides whether a recipe is listed (D1, D-0698); it is the same function BLUEPRINT's Validate action runs (VALIDATE-UI-1).
        The data is checked apart, when the user chooses the recipe (`data_status`): a recipe whose data is not there is still listed. The advices of the
        checker are for the recipe's author and are not read here: BLUEPRINT shows them."""
        problems = validate_data_analysis_recipe(path, home_gate=True, name_check=name_problem,      # S11 (D-0773) is HOME's rule only
                                                 correctable=correctable or path)                    # where a problem is said to be (D-0342)
        return (problems, self._contact_of(path)) if problems else ([], None)

    def _apply_gate(self, name: str, path: str, available: dict, rejected: dict) -> None:
        """The structure check on one recipe, the result written in the dictionaries given (the caller replaces the live ones as a whole).

        Only this decides the listing (D-0766): a recipe with a bug (its structure check fails, an included file is missing, a YAML error) is rejected
        and shown under the selector with its reason and contact. The data of a recipe never removes it (D-0760): it is checked when the user chooses
        the recipe (`data_status`)."""
        for d in (available, rejected):
            d.pop(name, None)
        problems, contact = self._gate_one(path)
        if problems:
            rejected[name] = {"problems": [str(p) for p in problems], "contact": contact}
            return
        available[name] = path

    def copy_gate(self, path: str, template: str | None = None, kept_for=None) -> list[str]:
        """The STRUCTURE check of the HOME load gate on the run file of a session's flat copy of its template (W2, D-1002): the plain problems, empty when it passes. The same function as for a recipe on disk
        (`_gate_one`); kept while the files of the copy keep their size and modification time, because HOME asks on every draw.

        `kept_for` (the orchestrator of one browser session): a copy whose bytes are those of a copy that passed the whole check is not checked again (`app.modules.check_key`).
        Only a pass is kept: a refusal is made again each time, so that it names the lines of the files it is about."""
        _, copy_signature, _ = self._recipe_scan(f"copygate:{path}", path, data=False)
        signature = (copy_signature, self._template_signature(template))      # a message says a line of the template: it is made again when the template changes
        key = (path, template)
        held = self._copy_gate_cache.get(key)
        if held is not None and held[0] == signature:
            return held[1]
        def check() -> list:
            return self._gate_one(path, template)[0]      # the user corrects the template, not the copy: a line is said only where the two hold the same

        problems = check() if kept_for is None else kept_result(
            kept_for, "_kept_structure_checks", _KEPT_CHECKS, lambda: recipe_key(path, self._recipe_files(path)), check, lambda found: not found)
        result = [str(p) for p in problems]
        self._copy_gate_cache = {**self._copy_gate_cache, key: (signature, result)}
        return result

    def _template_signature(self, template: str | None) -> tuple | None:
        """The content signature of every file of the template (its included files too), None without a template."""
        return None if template is None else self._recipe_scan(f"template:{template}", template, data=False)[1]

    def data_status(self, name: str, session_files: dict | None = None, recipe_path: str | None = None, session_only: bool = False, kept_for=None) -> DataStatus:
        """The data check of ONE recipe, made when the user chooses it (D-0768: no periodic check, nothing at start).

        The result is kept while the files of the recipe and its data files keep their size and modification time (only `stat` is read to know),
        so HOME can ask on every draw. A recipe that is not listed has no data status (usable, empty): its own reason is shown instead.
        `session_files` (S5): the per-session mapping of the view that asks (`DataOrchestrator.session_files`): the tables of an upload are checked in the copy
        the app kept, as that view reads them, so a recipe whose own file is missing is usable in a view that uploaded it. `session_only` (W4b): the view reads this recipe
        only from the session (`DataOrchestrator.reads_only_session`): a table with no file in `session_files` is missing, never read at the recipe's path (D-0968).

        `kept_for` (the orchestrator of one browser session): a session's copy of a template that is read only from the session is not checked again when a check of the SAME
        BYTES passed in this browser session, at another place (the view's intake folder, then the session's own folder). What that answer rests on: the hashes of the recipe
        file and of every data file of the mapping are read from the disk at this call, so it proves that the files the view reads now hold the bytes that passed the whole
        check; with the same recipe file name, settings of the check and names of the data files. Only a check that found no problem and made every check is kept, so a
        refused or a faulty file is always read and checked again and named as it is."""
        if recipe_path is not None:
            # W2: the view runs the session's flat copy of its template: the check is made on THAT file (its structure first, then its data), whatever the recipe on disk is
            template = self._all_data_analysis_recipes.get(name)
            problems = self.copy_gate(str(recipe_path), template, kept_for=kept_for)
            if problems:
                return DataStatus(other=tuple(f"the session's copy of the template does not pass its checks: {p}" for p in problems))
            path = str(recipe_path)
            scan_name = f"copy:{path}"
        else:
            path = self._all_data_analysis_recipes.get(name)
            if path is None or name not in self.available_data_analysis_recipes:
                return DataStatus()
            scan_name = name
        _, recipe_signature, data_files = self._recipe_scan(scan_name, path)
        mapped = tuple(sorted((table, str(f.path)) for table, f in (session_files or {}).items()))
        template_signature = self._template_signature(self._all_data_analysis_recipes.get(name)) if recipe_path is not None else None      # its lines are said
        signature = (recipe_signature, self._data_stat_signature(data_files + [p for _, p in mapped]), mapped, template_signature)
        cache_key = (scan_name, mapped, bool(session_only))
        held = self._data_status_cache.get(cache_key)
        if held is not None and held[0] == signature:
            return held[1]
        uploads, session_panel = Uploads.of_setup(self.is_enabled), self.is_enabled("session_management_enabled")

        def make_check():
            return check_data_analysis_recipe_data(path, with_ids=False, session_files=session_files or None,
                                                   session_only=bool(session_only), allowed_data_folders=self.allowed_data_folders,
                                                   uploads=uploads, session_copy=recipe_path is not None, session_panel=session_panel,
                                                   correctable=self._all_data_analysis_recipes.get(name))

        def key_of() -> tuple | None:
            recipe, files = recipe_key(path, self._recipe_files(path)), data_files_key(session_files or {})
            return None if recipe is None or files is None else (recipe, files, uploads, session_panel, tuple(map(str, self.allowed_data_folders or ())))

        try:
            # Kept only where every file that is read is in the key: a session's copy, read only from the session.
            if kept_for is not None and recipe_path is not None and session_only:
                check = kept_result(kept_for, "_kept_data_checks", _KEPT_CHECKS, key_of, make_check,
                                    lambda found: not found.problems and not found.incomplete)
            else:
                check = make_check()
            status = data_status_of(check)
        except Exception as e:
            status = DataStatus(other=(f"the check of the data could not run: {e}",))
        self._data_status_cache = {**self._data_status_cache, cache_key: (signature, status)}
        return status

    def _recipe_scan(self, name: str, path: str, data: bool = True) -> tuple[list[str], tuple, list[str]]:
        """(recipe files, their content signature, the data files the recipe reads) of one recipe, cheap on repeated calls.

        HOME asks `data_status` on every draw, and reading, parsing and hashing every recipe file each time is wasteful. The scan is kept
        while only a `stat` of the recipe files and of the folders around them is unchanged (size, modification time, inode and change time:
        the kernel sets the last two, so a copy that keeps the size and the modification time is still seen); any difference scans again."""
        files = self._recipe_scan_cache.get(name)
        # the data list `<id>.data.yaml` is watched with the recipe files: it names the data files, so after an edit of it in place the scan is made again
        listing = [str(example_data_file_of(Path(path)))] if data else []
        if files is not None and files[0] == self._stat_key(files[1] + listing, self._recipe_dirs(files[1])):
            return files[1], files[2], files[3]
        recipe_files = self._recipe_files(path)
        recipe_signature = files_signature(recipe_files)
        data_files = [str(p) for p in data_paths_of(path, self.allowed_data_folders)] if data else []
        key = self._stat_key(recipe_files + listing, self._recipe_dirs(recipe_files))
        self._recipe_scan_cache = {**self._recipe_scan_cache, name: (key, recipe_files, recipe_signature, data_files)}
        return recipe_files, recipe_signature, data_files

    @staticmethod
    def _recipe_dirs(recipe_files: list[str]) -> list[str]:
        """The folders of the recipe's files: a file that appears or goes changes its folder."""
        return sorted({os.path.dirname(f) for f in recipe_files})

    @staticmethod
    def _stat_key(files: list[str], dirs: list[str]) -> tuple:
        return (Bootloader._data_stat_signature(files), Bootloader._data_stat_signature(dirs))

    def _validate_data_analysis_recipes(self, candidates: Dict[str, str]) -> tuple[Dict[str, str], Dict[str, dict]]:
        """HOME load gate (ADR-094, split by D1, answers of 2026-11-29): split discovered recipes into listed and rejected.

        Runs at startup, and again for a recipe whose files changed (`recheck_changed_data_analysis_recipes`, GATE-GAP-1).
        Only the STRUCTURE check decides (D-0766); the data of a recipe never unlists it (D-0760)."""
        available: Dict[str, str] = {}
        rejected: Dict[str, dict] = {}
        for name, path in candidates.items():
            self._apply_gate(name, path, available, rejected)
        return available, rejected

    @staticmethod
    def _recipe_files(path: str) -> list[str]:
        """The files a recipe is made of: the recipe and every file the loader reads for it (every `!include` at any depth, resolved as the loader resolves it, also a
        missing or broken one, so that its repair is seen). The list is the loader's own (`load_recipe(opened=...)`), never a text scan, so a recipe that does not load
        is listed as far as it was read. A target the loader refuses (check T11) is not listed and the loader reports it."""
        entry = os.path.abspath(path)
        opened: list[str] = []
        try:
            load_recipe(entry, opened=opened)
        except Exception:  # noqa: BLE001 - a recipe that cannot be read at all (not text, a file that includes itself) is judged by the gate; what was read stays watched
            pass
        return sorted({entry, *opened})

    def _watch(self, path: str) -> tuple[list[str], tuple]:
        files = self._recipe_files(path)
        return files, files_signature(files)

    def recheck_changed_data_analysis_recipes(self) -> list[str]:
        """Run the HOME load gate again for every recipe whose files changed since it was last checked (GATE-GAP-1).

        Not periodic (D-0768): it is called when a user chooses a recipe or enters HOME (`recipe_gate_handlers`) and after each save in Blueprint, so a
        recipe saved in Blueprint that now fails leaves `available_data_analysis_recipes`, enters `rejected_data_analysis_recipes` with its problems and
        contact, and one that is repaired comes back. Returns the names that were checked (empty when no file changed: no check runs). The dictionaries
        are replaced, never changed in place, because other sessions may be reading them. The set of recipes is the one found at startup (ADR-094:
        a new recipe file needs a restart). The data of a recipe is not part of this: see `data_status`."""
        with self._gate_lock:
            changed = [name for name, (files, signature) in self._gate_state.items() if files_signature(files) != signature]
            if not changed:
                return []
            available = dict(self.available_data_analysis_recipes)
            rejected = dict(self.rejected_data_analysis_recipes)
            for name in changed:
                path = self._all_data_analysis_recipes[name]
                self._apply_gate(name, path, available, rejected)
                self._gate_state[name] = self._watch(path)
            self.available_data_analysis_recipes = available
            self.rejected_data_analysis_recipes = rejected
            self.data_analysis_recipe_gate_version += 1
            return changed

    @staticmethod
    def _data_stat_signature(paths) -> tuple:
        """(path, size, modification time, inode, change time) of each file: the files themselves are never read to know whether they changed.

        The change time and the inode are set by the kernel and cannot be set by a user, so a copy that keeps the size and the modification
        time (`cp -p`, `touch -r`) is still seen. No hash of a data file at every read (D-0744: the integrity of the file system is the job
        of the system the app runs on)."""
        found = []
        for path in sorted(str(p) for p in paths):
            try:
                st = os.stat(path)
                found.append((path, st.st_size, st.st_mtime_ns, st.st_ino, st.st_ctime_ns))
            except OSError:
                found.append((path, -1, -1, -1, -1))
        return tuple(found)

    def get_session_import_limits(self):
        """The size limits of an imported session zip, from `session_import:` of the deployment file (D-0283)."""
        from app.modules.session_manager import session_import_limits_from
        return session_import_limits_from(self.deployment_config, str(self.deployment_path))

    def get_session_growth_limits(self):
        """The limits of the growth warning of the stored sessions, from `session_growth:` of the deployment file (PROVISIONAL key; Eve 2026-12-02)."""
        from app.modules.session_growth import growth_limits_from
        return growth_limits_from(self.deployment_config, str(self.deployment_path))

    def get_size_limits(self):
        """The largest data file and the most lines one step makes, from `size_limits:` of the deployment file (PROVISIONAL key names); a missing key keeps the default."""
        return size_limits_from(self.deployment_config, str(self.deployment_path))

    def get_plot_limits(self) -> dict:
        """The limits of a plot that depend on the computer, from `plot_limits:` of the deployment file (PROVISIONAL key names); a missing key keeps the library's default."""
        from app.modules.plot_limits import plot_limits_from
        return plot_limits_from(self.deployment_config, str(self.deployment_path))

    def get_contact(self) -> str | None:
        """The deployment's own contact (ADR-094 fallback tier), or None if not configured."""
        return (self.deployment_config.get("branding") or {}).get("contact") or None

    def _resolve_default_data_analysis_recipe(self) -> str | None:
        """SPARMVET_DATA_ANALYSIS_RECIPE, then default_data_analysis_recipe of the deployment.

        A named data analysis recipe that does not exist on disk at all, or a hidden selector
        with nothing named, is an operator mistake and stops the app (ADR-077, ADR-091) — same
        as before. A named data analysis recipe that exists but failed the structure check of the gate (ADR-107)
        is different: the operator did not make a typo, the recipe's content is wrong. With the
        selector visible HOME opens on the empty choice and shows the error of the named recipe
        (D-0767: no other recipe is picked for the user); with the selector hidden there is no
        user-facing way to pick differently, so it is still fatal, but the message says why (and
        who to contact) instead of suggesting a spelling fix.
        """
        source, name = None, None
        if os.environ.get("SPARMVET_DATA_ANALYSIS_RECIPE"):
            source, name = "SPARMVET_DATA_ANALYSIS_RECIPE", os.environ["SPARMVET_DATA_ANALYSIS_RECIPE"]
        elif self.default_data_analysis_recipe:
            source, name = "default_data_analysis_recipe", str(self.default_data_analysis_recipe)
        if name:
            if name in self.available_data_analysis_recipes:
                return name
            if name not in self._all_data_analysis_recipes and (self.data_analysis_recipes_dir / (name + ".yaml")).is_file():
                # D-0872 (words PROVISIONAL): the recipe exists, the deployment's list leaves it out; say that, not "not found".
                exit_if_errors([DeploymentError(
                    component="Bootloader",
                    problem=f"The data analysis recipe '{name}' named by {source} exists, but this deployment's list of recipes does not include it.",
                    location=f"{source} and listed_data_analysis_recipes in {self.deployment_path}",
                    fix=(f"Add '{name}' to listed_data_analysis_recipes in the deployment file, or name a listed recipe. "
                         f"Listed: {sorted(self._all_data_analysis_recipes) or 'none'}."),
                    who="operator"
                )])
            if name not in self._all_data_analysis_recipes:
                exit_if_errors([DeploymentError(
                    component="Bootloader",
                    problem=f"The data analysis recipe '{name}' named by {source} was not found.",
                    location=f"{source} (data analysis recipes folder: {self.data_analysis_recipes_dir})",
                    fix=("Use the file name without .yaml of a data analysis recipe in the data analysis recipes folder. "
                         f"Found: {sorted(self._all_data_analysis_recipes) or 'none'}."),
                    who="operator"
                )])
            # Exists on disk, but failed the structure check of the gate (ADR-107).
            rejection = self.rejected_data_analysis_recipes.get(name, {})
            if not self.get_data_analysis_recipe_selector().get("visible", True):
                exit_if_errors([DeploymentError(
                    component="Bootloader",
                    problem=f"The data analysis recipe '{name}' named by {source} failed validation.",
                    location=f"{source} ({self.data_analysis_recipes_dir / (name + '.yaml')})",
                    fix=("Fix the recipe's structure, or point " + source + " at a different recipe. "
                         f"Problems: {'; '.join(rejection.get('problems', [])) or 'see validation output'}. "
                         f"Contact: {rejection.get('contact') or 'not configured for this deployment'}."),
                    who="operator"
                )])
            # Selector visible: do not crash, do not silently use a broken recipe and do not pick another one for the user (D-0767):
            # HOME opens on the empty choice and shows the error of the named recipe (`named_recipe_failure`).
            return None
        if not self.get_data_analysis_recipe_selector().get("visible", True):
            exit_if_errors([DeploymentError(
                component="Bootloader",
                problem="The app features hide the data analysis recipe selector but no data analysis recipe is named.",
                location="default_data_analysis_recipe in the deployment file and SPARMVET_DATA_ANALYSIS_RECIPE",
                fix="Name the data analysis recipe that opens: set default_data_analysis_recipe in the deployment file "
                    "(or SPARMVET_DATA_ANALYSIS_RECIPE for one run).",
                who="operator"
            )])
        return None

    def get_default_data_analysis_recipe(self) -> str | None:
        """The data analysis recipe HOME opens with at start, or None when HOME opens with no recipe chosen (D2, D-0741).

        The launch variable, then the deployment default (`recipe_start.initial_recipe`). With the recipe selector visible and nothing named
        the answer is None: the user chooses and nothing is built or read until then. A hidden selector (a static deployment) is unchanged:
        the first available recipe when nothing is named (the case is refused at start by `_resolve_default_data_analysis_recipe`).
        "Available" means it passed the structure check (ADR-094): a rejected recipe is never silently picked, and no other recipe is picked in its place (D-0767)."""
        if self.default_data_analysis_recipe_name:
            return self.default_data_analysis_recipe_name   # named and usable at start: it stays the recipe of HOME even if the gate drops it later (HOME then says it is not available)
        return initial_recipe(
            bool(self.get_data_analysis_recipe_selector().get("visible", True)),
            os.environ.get("SPARMVET_DATA_ANALYSIS_RECIPE") or None,
            self.default_data_analysis_recipe,
            self.available_data_analysis_recipes,
        )

    @property
    def recipe_named(self) -> bool:
        """True when the run (`SPARMVET_DATA_ANALYSIS_RECIPE`) or the deployment (`default_data_analysis_recipe`) names the recipe HOME opens."""
        return bool(os.environ.get("SPARMVET_DATA_ANALYSIS_RECIPE") or self.default_data_analysis_recipe)

    def recipe_selector_choices(self, names, copy_only=()) -> dict:
        """The choices of the recipe selector: the empty choice first, always (D-0765: the user can go back to it from any recipe and choose another),
        then the recipes. `copy_only` (D-1252): the recipes of this view that run only on a session's own copy (no template in this deployment); their label says so (PROVISIONAL words)."""
        copy_only = set(copy_only)
        return {"": NO_RECIPE_PROMPT, **{name: (f"{name} (session copy, no template here)" if name in copy_only else name) for name in names}}

    def named_recipe_failure(self) -> tuple[str, dict] | None:
        """(name, record of its rejection) when the run or the deployment names the recipe HOME opens and that recipe has a bug (D-0767), else None.

        HOME then opens on the empty choice and shows the error of the named recipe; with a hidden selector the app has not started (`_resolve_default_data_analysis_recipe`)."""
        name = os.environ.get("SPARMVET_DATA_ANALYSIS_RECIPE") or (str(self.default_data_analysis_recipe) if self.default_data_analysis_recipe else None)
        record = self.rejected_data_analysis_recipes.get(name) if name else None
        return (name, record) if record else None

    @property
    def discovered_data_analysis_recipes(self) -> Dict[str, str]:
        """Every recipe file found at startup (name -> path), whether it passed the load gate or not."""
        return dict(self._all_data_analysis_recipes)

    @property
    def has_usable_data_analysis_recipe(self) -> bool:
        """True once at least one data analysis recipe has passed the ADR-094 load gate."""
        return bool(self.available_data_analysis_recipes)

    def _load_deployment_config(self) -> Dict[str, Any]:
        """Loads the deployment file."""
        if not self.deployment_path.exists():
            exit_if_errors([DeploymentError(
                component="Bootloader",
                problem=f"Deployment file not found: {self.deployment_path}",
                location=str(self.deployment_path),
                fix=(
                    "Ensure the deployment file exists at the resolved path, "
                    "or set SPARMVET_DEPLOYMENT to the path of your deployment file."
                ),
                who="operator",
                reference=DEPLOYMENT_GUIDE,
            )])
            return {}  # unreachable

        try:
            with open(self.deployment_path, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f) or {}
            # ~ and ${VAR} in the folders of the deployment (ADR-091); an unset variable stops the app
            exit_if_errors(expand_deployment_paths(data, str(self.deployment_path)))
            return data
        except Exception as e:
            exit_if_errors([DeploymentError(
                component="Bootloader",
                problem=f"Failed to parse deployment '{self.deployment_path}': {e}",
                location=str(self.deployment_path),
                fix=(
                    f"Check {self.deployment_path} for YAML syntax errors. "
                    f"Run: python -c \"import yaml; yaml.safe_load(open('{self.deployment_path}'))\" "
                    f"to surface the parse error line."
                ),
                who="operator",
            )])
            return {}  # unreachable

    def _load_app_features_config(self) -> Dict[str, Any]:
        """Loads UI feature toggles from the app features file and applies dependency cascade.

        Cascade rules (rules_app_features_flags.md §107–127):
          - interactivity_enabled=False suppresses t3_sandbox/comparison/session/export_graph/audit_report
          - import_helper_enabled=False suppresses data_ingestion_enabled
          - Deployment data_ingestion_enabled:false is an absolute override

        Group D cascades (data_analysis_recipe_edit_enabled, blueprint_agent_enabled) are NOT
        silently suppressed here — they are fatal validator errors raised by
        AppFeaturesValidator at startup (Rule 7). If you wrote them on while
        blueprint_enabled=False, the app refuses to start. See
        rules_app_features_flags.md Cascade Enforcement §4–5.
        A WARNING is printed for each flag that was True in the template and forced False.

        Supports !include in app features files (paths relative to the template file).
        Uses a subclass of SafeLoader to avoid polluting the global constructor registry.
        """
        path = self.app_features_path
        if not path.exists():
            from app.modules.renamed_keys import RENAMED_APP_FEATURES_NAMES
            renamed = RENAMED_APP_FEATURES_NAMES.get(path.stem)
            exit_if_errors([DeploymentError(
                component="Bootloader",
                problem=(f"App features file not found: {path}"
                         + (f" ('{path.stem}' was renamed to '{renamed}')" if renamed else "")),
                location=str(path),
                fix=(
                    (f"Use '{renamed}' in SPARMVET_APP_FEATURES or default_app_features. " if renamed else "") +
                    f"Ensure the app features file exists at {path}. "
                    f"Valid names (files in config/app_features/): "
                    f"pipeline-static, pipeline-exploration-simple, pipeline-exploration-advanced, "
                    f"standalone, developer, qa. "
                    f"Check SPARMVET_APP_FEATURES env var or default_app_features in the deployment."
                ),
                who="operator",
                reference="config/app_features/",
            )])
            return {}  # unreachable

        try:
            class _TemplateLoader(yaml.SafeLoader):
                pass

            def _include_constructor(loader: yaml.SafeLoader, node: yaml.Node) -> Any:
                rel = loader.construct_scalar(node)
                abs_inc = path.parent / rel
                try:
                    with open(abs_inc, encoding="utf-8") as inc_f:
                        return yaml.safe_load(inc_f) or {}
                except FileNotFoundError:
                    print(f"[Bootloader] WARNING: !include target not found: {abs_inc}")
                    return {}

            _TemplateLoader.add_constructor("!include", _include_constructor)

            with open(path, "r", encoding="utf-8") as f:
                config = yaml.load(f, Loader=_TemplateLoader) or {}
            exit_if_errors(renamed_app_features_key_errors(config, str(path)))
        except Exception as e:
            exit_if_errors([DeploymentError(
                component="Bootloader",
                problem=f"Failed to parse app features file '{path}': {e}",
                location=str(path),
                fix=(
                    f"Check {path} for YAML syntax errors. "
                    f"Run: python -c \"import yaml; yaml.safe_load(open('{path}'))\" "
                    f"to surface the parse error line. "
                    f"Also verify that all !include paths under 'workspaces:' exist in "
                    f"config/ui/sidebars/."
                ),
                who="operator",
                reference="config/app_features/",
            )])
            return {}  # unreachable

        features = config.get("flags", {})

        # Backward compat: old templates may still have export_bundle_enabled /
        # export_graph_enabled. Map them to export_enabled (either old flag true → true).
        if "export_enabled" not in features:
            features["export_enabled"] = (
                features.pop("export_bundle_enabled", False)
                or features.pop("export_graph_enabled", False)
            )
        else:
            features.pop("export_bundle_enabled", None)
            features.pop("export_graph_enabled", None)

        # FLAG-2: mirror data_analysis_recipe_selector.visible into features for is_enabled() access.
        ms = config.get("data_analysis_recipe_selector", {})
        if "data_analysis_recipe_selector_visible" not in features:
            features["data_analysis_recipe_selector_visible"] = bool(ms.get("visible", True))

        # Groups B and C: a flag whose master gate is off is switched off with a warning. The pairs are the "ignored" requirements of
        # AppFeaturesValidator (`ignored_requirements()`), the same table that writes the comments of the app features files (question 331).
        # comparison_mode_enabled is NOT among them: with interactivity off it is refused at start by
        # AppFeaturesValidator (Rule 6b, D-1535), never rewritten here.
        for child, master in ignored_requirements():
            if not features.get(master, False) and features.get(child, False):
                print(
                    f"[Bootloader] WARNING: {child}=True ignored — "
                    f"{master}=False in {path.name}"
                )
                features[child] = False

        # NOTE: Group D cascades (data_analysis_recipe_edit_enabled, blueprint_agent_enabled) are
        # intentionally NOT silently suppressed here. AppFeaturesValidator Rule 7 raises a
        # fatal error at startup if a template declares them on while blueprint_enabled=False.
        # The flag value passes through this loader unchanged so the validator sees the
        # user's actual intent (rather than a silently-rewritten "safe" version).

        config["flags"] = features
        return config

    def get_location(self, key: str) -> Path:
        """Returns the resolved path for a specific location key.

        Paths come from connector.resolve_paths() — project_root and deployment
        context are already applied. This is the authoritative source.
        """
        if key not in self._resolved_locations:
            raise KeyError(f"Location key '{key}' not defined in connector.")
        return self._resolved_locations[key]

    def get_app_root(self) -> Path:
        """The app's own folder in the user's place: `<user_data>/SPARMVET-VIZ_APP` (built at start; `app/modules/app_root.py`)."""
        return app_root(self.get_location("user_data"))

    def get_app_folder(self, key: str) -> Path:
        """One named folder of the app's own folder (`app_root.FOLDERS`): the ONE place every writer asks for its folder."""
        return app_folder(self.get_location("user_data"), key)

    # Features that default TRUE when not declared in an app features file.
    # Everything else defaults False (opt-in).
    _FEATURES_DEFAULT_TRUE = {"show_app_features_badge", "bundle_import_enabled", "session_zip_import_enabled"}

    def is_enabled(self, feature: str) -> bool:
        """Checks if a UI feature is enabled."""
        default = feature in self._FEATURES_DEFAULT_TRUE
        return self.flags.get(feature, default)

    def get_base_css_path(self) -> Path:
        """The style sheet of the app: always loaded, and found in the app's own folder."""
        return app_file(BASE_STYLESHEET)

    def _own_stylesheet(self) -> Path | None:
        """The style sheet the deployment names (`branding.theme_css`), as it is written there, or None. A relative path starts at the folder the app is started from."""
        written = (self.deployment_config.get("branding") or {}).get("theme_css")
        return Path(str(written)) if written else None

    def get_theme_css_path(self) -> Path:
        """The style sheet loaded after the app's own: the one the deployment names, else the app's own (then nothing is added)."""
        return self._own_stylesheet() or self.get_base_css_path()

    def get_ui_banner(self) -> dict | None:
        """Returns the banner dict {logo_url, ui_label, description} of the deployment's branding, or None."""
        return (self.deployment_config.get("branding") or {}).get("banner") or None

    def get_tab_icon(self) -> str:
        """The image of the browser tab: `branding.tab_icon` of the deployment file (a path or an address; the release names the institute's emblem), or "" when it names none. Separate from
        the banner's logo so that giving the tab an icon does not put a logo on the page (D-1113)."""
        value = (self.deployment_config.get("branding") or {}).get("tab_icon", "")
        return value if isinstance(value, str) else ""

    def show_recipe_name(self) -> bool:
        """The switch of the recipe banner in HOME: `branding.show_recipe_name` of the deployment file, read as true when absent (D-0474)."""
        return (self.deployment_config.get("branding") or {}).get("show_recipe_name", True) is not False

    def get_data_analysis_recipe_selector(self) -> dict:
        """Returns the data_analysis_recipe_selector block: {visible: bool}."""
        return self.config.get("data_analysis_recipe_selector", {"visible": True})

    def get_sidebar_config(self, workspace: str, side: str) -> "SidebarConfig":
        """Returns the resolved sidebar configuration for the given workspace and side.

        Reads workspaces.<workspace>.<side>_sidebar from the active app features file.
        !include references in the template are resolved at load time by _load_app_features_config().

        Default when not defined: left=visible with no panels, right=not visible. TEST_LAB's right panel comes with the lab (D-1888).
        """
        workspaces = self.config.get("workspaces", {})
        ws_cfg = workspaces.get(workspace, {})
        sb_data = ws_cfg.get(f"{side}_sidebar")
        if workspace == "test_lab" and side == "right" and self.is_enabled("test_lab_enabled"):
            return _testlab_right_panel(sb_data)
        if not sb_data:
            return SidebarConfig(visible=(side == "left"), panels=[])
        return SidebarConfig(
            visible=bool(sb_data.get("visible", True)),
            panels=sb_data.get("panels", []),
        )

    def get_testing_mode(self) -> bool:
        """Returns testing_mode flag (true = pre-fill data selector from data analysis recipe defaults)."""
        return bool(self.config.get("testing_mode", True))

    def get_automation_setting(self, key: str, subkey: str) -> Any:
        """Returns automation settings (e.g., ghost_save frequency)."""
        return self.automation.get(key, {}).get(subkey)

    def get_python_path(self) -> str:
        """Retrieves the configured Python interpreter path (ADR-031)."""
        runtime = self.deployment_config.get("runtime", {})
        path = runtime.get("python_interpreter")
        if not path:
            raise KeyError(
                "Deployment file missing 'runtime.python_interpreter' definition.")
        return str(path)

    # Built-in SPARMVET brand palette — always present so the system has a safe default.
    # Uses the authoritative brand colors from rules_css_style_spec.md §1c.
    _BUILTIN_PALETTES: dict = {
        "sparmvet_brand": [
            "#345beb",  # Blue — primary action
            "#10a395",  # Teal — export/upload
            "#ffc107",  # Amber — warning/pending
            "#d62828",  # Red — error/destructive
            "#6c757d",  # Grey — muted
            "#6a4c93",  # Violet — audit nodes
        ]
    }

    def get_palettes(self) -> dict:
        """Load deployment palette registry from config/palettes.yaml of the app's own folder (BP-COLOR-2); read at the start.

        Returns {name: [hex, ...]} merged dict: built-in SPARMVET palettes plus any
        deployment-defined palettes from config/palettes.yaml. Deployment palettes override
        built-ins when names collide (intentional — institutions can rebrand defaults).

        Never returns an empty dict — the built-in 'sparmvet_brand' palette is always
        present so callers always have at least one option.

        Diagnostics: a file that is missing or cannot be loaded is said at the start (a plot
        that names one of its palettes is then drawn in other colours), with the file path.
        """
        if hasattr(self, "_palettes_cache"):
            return self._palettes_cache

        # Always start from built-ins — deployment palettes are merged on top
        result = dict(self._BUILTIN_PALETTES)

        palette_path = app_file(PALETTES_FILE)
        if not palette_path.exists():
            told_at_start(f"the palette file of the app is missing: {palette_path}. A plot that names one of its palettes is drawn in the standard colours, not in the colours of that "
                          f"palette. Only the built-in palettes are known ({', '.join(result)}). {PUT_BACK}; to have no palettes of your own on purpose, write a file that holds "
                          f"only the line   palettes: {{}}")
        else:
            try:
                with open(palette_path, encoding="utf-8") as f:
                    raw = yaml.safe_load(f)
                if not isinstance(raw, dict):
                    raise ValueError(
                        f"Expected a YAML mapping at the top level, got {type(raw).__name__}. "
                        f"The file must start with 'palettes:' and contain named palette entries."
                    )
                deployment_palettes = raw.get("palettes")
                if not isinstance(deployment_palettes, dict):
                    raise ValueError(
                        f"'palettes:' key is missing or not a mapping. "
                        f"Each palette must be a named list of hex strings, e.g.:\n"
                        f"  palettes:\n"
                        f"    my_palette:\n"
                        f"      - \"#1D5B8B\"\n"
                        f"      - \"#E8A020\""
                    )
                # Validate individual entries and warn on bad ones (don't discard the whole file)
                loaded_count = 0
                for name, colors in deployment_palettes.items():
                    if not isinstance(colors, list) or not colors:
                        print(
                            f"[Bootloader] WARNING: palette '{name}' in "
                            f"'{palette_path}' is not a non-empty list — skipped. "
                            f"Each palette must be a list of hex strings."
                        )
                        continue
                    result[name] = [str(c) for c in colors]
                    loaded_count += 1
                print(
                    f"[Bootloader] Loaded {loaded_count} deployment palette(s) from "
                    f"'{palette_path}': {[k for k in deployment_palettes if k in result]}"
                )
            except Exception as exc:
                told_at_start(f"the palette file of the app cannot be read: {palette_path}: {exc}. A plot that names one of its palettes is drawn in the standard colours, not in the "
                              f"colours of that palette. Only the built-in palettes are known ({', '.join(result)}). Correct the file, then start again.")
                # result already contains built-ins — no data loss

        self._palettes_cache = result
        return self._palettes_cache


# Global Instance for UI/Server discovery
bootloader = Bootloader()
