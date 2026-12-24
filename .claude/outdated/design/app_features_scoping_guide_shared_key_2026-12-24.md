Replaced on 2026-12-24 by D-1857 (no API key of a deployment); live text: .claude/design/app_features_scoping_guide.md

# Old line of section 7

  - **The block `blueprint_agent:` of an app features file.** Keys: `enabled`, `backends` (a list of `claude_cli` and `claude_api`), `model`, `api_key_env` (the NAME of the environment variable that holds the key, never the key), `key`. Only `developer` and `qa` carry the block; with no block or no `backends` the helper is off; `developer` allows `claude_cli`, `qa` has `enabled: false`. The older key `backend` is removed: a file that has it is refused at start. A model on the user's own computer is a written wish, not planned; its address and a Gallery setting are not keys of the file (D-1782).
