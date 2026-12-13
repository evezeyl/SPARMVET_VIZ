Replaced on 2026-12-12 by D-1152 (the live file): `anthropic` and `keyring` are declared in the app `pyproject.toml` only, not in `libs/blueprint_arch/pyproject.toml`; live file: `.claude/design/spaces/BLUEPRINT.md` (section 3 library table, section 7.2 API, section 16 row 6). Old wording, an archive, not a rule.

Line 216 (old):

| Draft session, journal, import and export, Claude adapters | `libs/blueprint_arch` | utils, pyyaml, `anthropic` (D-1143) and `keyring` (CONFIRM, 7.3), declared in its `pyproject.toml` | yes (Tier 2) |

Line 530 (old):

**API:** the system prompt is the same instructions file (7.1), sent as the `system` text; the `anthropic` Python SDK (a new dependency allowed by D-1143, declared in `libs/blueprint_arch/pyproject.toml` only; not installed today, verified). Where the key comes from and where it is held: 7.3. The answer is asked in the Proposal form (structured output or one tool whose input is the Proposal; whichever the SDK version supports, checked in S16).

Line 1000 (old):

| 6 | The new helper | the adapters (CLI with `--setting-sources ""`, API) and the panel (S16, S20) | `libs/blueprint_arch/src/blueprint_arch/recipe_agent.py` (instructions and the edit form) and `config/ui/agents/recipe_agent.md`, `recipe_agent.generated.md` are built; `keyring` and `anthropic` are in no `pyproject.toml`; the old adapter passes `--system` (`agent_adapter.py:277`) |

