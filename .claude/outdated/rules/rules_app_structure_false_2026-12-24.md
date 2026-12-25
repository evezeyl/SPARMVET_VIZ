> Replaced on 2026-12-24 in `.claude/rules/rules_app_structure.md` (D-1892): these sentences and examples did not agree with the code. The live file is right; nothing here is a rule.

---

2. **Module initialisation**: `TestLabStudio()`, `DataOrchestrator(...)`, `VizFactory(...)`.

---

3. **Shared reactive state** (`reactive.Value`): `anchor_path`, `snapshot_steps`, `current_app_features`, and the HOME view state

---

6. **`define_server(...)` delegation calls** — one per handler module, in dependency order.

---

Every handler module MUST expose exactly one entry point:

---

**Example signature:**
```python
# app/handlers/home_theater.py
def define_server(input, output, session, *,
                  active_cfg, tier1_anchor,
                  current_app_features, anchor_path, snapshot_steps,
                  orchestrator, viz_factory, bootloader):
```
