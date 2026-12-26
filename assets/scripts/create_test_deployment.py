#!/usr/bin/env python3
# @deps
# provides: script:create_test_deployment
# consumes: config/app_features/ (the choices of --app-features), testing/deployments/ (writes deployment file), app/shared/helper_deployment.py (the `users` key, D-1157, D-1300)
# consumed_by: app/tests/test_create_test_deployment_users.py
# doc: docs/workflows/connector.qmd, .claude/knowledge/architecture_decisions.md#ADR-048
# @end_deps
"""
create_test_deployment.py
-------------------------
Scaffolds a SPARMVET deployment file for local development and testing.

The generated file follows the ADR-048 deployment schema and is placed in
testing/deployments/ for use as a dev fallback (Deployment Resolution Level 4).

Usage:
  ./.venv/bin/python assets/scripts/create_test_deployment.py \\
      --data_analysis_recipe_id 1_test_data_ST22_dummy \\
      --deployment_file my_test_run.yaml \\
      --description "AMR ST22 test run for local dev"

  # Optional overrides (defaults to standard test data paths):
  ./.venv/bin/python assets/scripts/create_test_deployment.py \\
      --data_analysis_recipe_id 1_test_data_ST22_dummy \\
      --deployment_file custom.yaml \\
      --description "Custom test" \\
      --project_root /data/my_pipeline \\
      --app-features pipeline-exploration-simple

The file says `users: one`: a test deployment is for one person, so the Claude login and the keyring may serve BLUEPRINT's Claude helper
(D-1157, D-1300; a deployment without the line counts as `many` and starts with the helper off when the app features file allows the Claude login).

See docs/workflows/connector.qmd for the full deployment schema (ADR-048).
"""
import argparse
import yaml
from pathlib import Path
import sys

APP_FEATURES_DIR = Path(__file__).resolve().parents[2] / "config" / "app_features"


def main():
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--data_analysis_recipe_id", required=True,
                        help="ID of the data analysis recipe to lock at startup (e.g., 1_test_data_ST22_dummy).")
    parser.add_argument("--deployment_file", required=True,
                        help="Output filename (e.g., local_test.yaml). Written to testing/deployments/.")
    parser.add_argument("--description", required=True,
                        help="Description of this test deployment, written as a comment at the top of the file (a deployment has no name key, D-0479).")
    parser.add_argument("--project_root", required=False, default=".",
                        help="Project root path (default: '.' — repository root).")
    parser.add_argument("--app-features", required=False, default="developer",
                        choices=sorted(p.stem for p in APP_FEATURES_DIR.glob("*.yaml")),
                        help="Default app features for this deployment (default: developer).")
    args = parser.parse_args()

    out_dir = Path("testing/deployments")
    out_dir.mkdir(parents=True, exist_ok=True)

    out_name = args.deployment_file
    if not out_name.endswith((".yaml", ".yml")):
        out_name += ".yaml"
    out_path = out_dir / out_name

    # ADR-048 deployment schema
    deployment = {
        "deployment_type": "filesystem",
        "project_root": args.project_root,
        "locations": {
            "data_analysis_recipes":    "testing/recipes/",
            "user_data": "tmp/UI_TEST/user/",
            "gallery":      "assets/gallery_data/",
        },
        "default_data_analysis_recipe": f"{args.data_analysis_recipe_id}.yaml",
        "default_app_features": args.app_features,
        "users": "one",
        "runtime": {
            "python_interpreter": "./.venv/bin/python",
        },
    }

    with open(out_path, "w", encoding="utf-8") as f:
        for line in args.description.splitlines() or [""]:
            f.write(f"# {line}\n")
        yaml.dump(deployment, f, sort_keys=False, default_flow_style=False)

    print(f"Deployment written: {out_path}")
    print(f"  data analysis recipe  : {args.data_analysis_recipe_id}")
    print(f"  app features   : {args.app_features}")
    print(f"  project root: {args.project_root}")
    print()
    print("To use: set SPARMVET_DEPLOYMENT env var, or place at ~/.sparmvet/deployment.yaml.")
    print("See docs/workflows/connector.qmd for the full deployment schema (ADR-048).")


if __name__ == "__main__":
    main()
