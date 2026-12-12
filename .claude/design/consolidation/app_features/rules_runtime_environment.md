# Checklist: `.claude/rules/rules_runtime_environment.md` sections 2 and 5 (read only, NOT edited)

**Complete: yes, for the parts named.** Method: sections 1 to 5 read; only section 5 (the interpreter) and the standing permit of section 2 touch deployment design. The rest (venv, directory governance, libraries policy, engine marks) is an agent and architecture rule and stays.

| Line(s) | Element | Disposition |
|---|---|---|
| 13-21 | 1. System and IDE truths: the venv, `./.venv/bin/python`, the path map | agent rule: stays |
| 23-25, 27, 31-36 | 2. Directory governance: the master root, `.aiignore`, the folder list, the logs authority | agent rule: stays |
| 29 | The standing permit to read `USER_DIRECTORY/` (D-0882) | agent rule: stays; the folder as the simulated user place: page section 2.4 (the bullet on the development deployment, `user_data: "USER_DIRECTORY/"` at `testing/deployments/local.yaml:21`) |
| 41-97 | 3. Modular monorepo and editable packages; 4. Clear Lines library policy; engine marks (D-0458) | belongs to the architecture documents and stays an agent rule; not deployment design |
| 99-102 | 5. Python interpreter authority: "The path MUST be defined in the deployment file in config/deployment/ (`runtime: {python_interpreter: ...}`). UI components and scripts MUST fetch this path via the Bootloader" | replaced by D-0263 (the app is the only interpreter; child processes use `sys.executable`; the `python_interpreter` key is removed from the deployment files and from this section): the file was not changed (the decision says its change is Eve's), so it is stale; page section 2.3 and Built differs 1 |
