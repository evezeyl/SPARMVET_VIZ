# Cheatsheet: the words you type, and what they do

Pin this file. Written 2026-11-28 from `CLAUDE.md` section 4.3 and `my-mentoring/mentoring.md` section 4.

## Quota 
- avoid using MCP tool with reviewer ongoing - start new session agent for that eg. test starUML
-   -   **Opus coordinator:**routine work. Clear tasks with decided briefs, builders return pass/fail, merges one at a time, records.
    -   **Switch to Fable, or run a Fable session:**
        -   when the decision panel has to synthesise an open choice;
        -   when the reviewer finds records contradicting each other;
        -   when a bug crosses several files and the Opus coordinator has missed it twice;
        -   when requirements are ambiguous and a new design is needed;
        -   when the Opus coordinator repeats questions or forgets decisions.
-   On effort, start at high for the first batch. The coordinator's mistakes are expensive: a wrong brief wastes a builder run. If a few batches show no missed decisions or checks, drop to medium. The howto (§9, "Panel viewpoints on Opus, and measuring") already asks a scribe to log model, quota percent and mistakes caught per week. That log gives the evidence, so keep it.
-   I can sort the open tasks into "Opus is fine" and "needs Fable" if you want. 

## Which model coordinates (details: [HOW_TO_COORDINATE.md](HOW_TO_COORDINATE.md))
- Opus (effort high, medium later): decided work, clear briefs, merges. Fable: open choices needing a panel, contradicting records, a bug across many files missed twice. Switch only between phases, in a new session. Workers never change with the coordinator's model.

## In this project (SPARMVET_VIZ)
| You type | What happens |
|---|---|
| `-coordinate` | This session becomes the COORDINATOR (plans, orders, dispatches agents, reviews reports, merges; it writes no code). A guard hook enforces it. Any model can coordinate; you choose the model in the drop-down. Rules: `.claude/workflows/agent_dispatch_howto.md`. |
| `-solo` | Leaves coordinator mode: a normal session again. |
| `-researcher <persona>` | A research session as one persona: `scientist`, `architect`, `developer`, `user` or `statistician`. One round, at most 250 words plus sources, written to `tmpAI/panel/<topic>/<persona>.md`. It edits no repository file. <!-- audit:allow-old-word --> |
| `-handoff` | The session writes its state (done, open, next) to `.claude/logs/handoffs/handoff_active.md`. Use it before you close a session. |
| `-update-all` | Updates rules, workflows, knowledge, tasks, plan, ADRs, README and docs, and records the decisions. |
| `-review` | A review session like the one we have worked in: relays your decisions, asks you one question at a time. Instructions: `.claude/workflows/review_session.md`. |

## From your mentoring rules (any repository)
| You type | What happens |
|---|---|
| `-learn <topic>` | Queues the topic for the digest; no explanation in the work chat. |
| `-explain <topic>` | Explains now, short first. |
| `-digest` | Writes a digest entry for the work since the last one. |
| `-tutor` | This session becomes the learning session (read-only except the digest). |
| `-quiz <topic>` | One assessment exercise. |
| `-deep <topic>` | A dedicated learning session. |
| `-commit <draft>` | Reviews your commit message against the staged diff. |
| `-issue <draft>` | Reviews your issue draft. |
| `-sessionname` | Lists live sessions (name, tab title, folder). |

## Starting, continuing, closing a session
- A new session starts from files, not from chat. Read order for a new coordinator: `tmpAI/coordinator/STATE_NOW.md` first.
- New session or compact? `.claude/workflows/agent_dispatch_howto.md` section 8.
- A long chat costs more with every turn (the whole chat is re-read each turn). A fresh session that starts from a short file is cheaper.

## Commands you may want
- Start the demo instances (all commands, ports, clean state, checklist): [DEMO_CHEATSHEET.md](DEMO_CHEATSHEET.md) section A. (The deployment files are in `testing/deployments/`; the old path `config/deployment/demo/` does not exist.)
- Screenshot A with the developer demo above: choose recipe `1_test_data_ST22_dummy` in the list, group "Curiosity plots", tab "Phenotype Genome Length Fragmentation", mode Exploration (the red id warning: click "I have read this" first)
- Fast check of the code (seconds, no quota): `./.venv/bin/ruff check libs app --select E9,F821,F402,B017,B023`
- Headless tests: `PYTHONPATH=. ./.venv/bin/python -m pytest libs app/tests --ignore=app/tests/test_shiny_smoke.py --ignore=app/tests/test_shiny_smoke_blueprint.py --ignore=app/tests/test_export_download.py --ignore=app/tests/test_every_app_features_starts.py -q`
- Who is alive (session names, to message them): `~/Documents/Insync/gdrive/OBSWORK/20_GITS/my-mentoring/bin/sessions.py` (or type `-sessionname`)
- Your demo notes: `USER_DIRECTORY/cheatsheet_demo.md` and `202611_demo_requirement.md` in this folder


## Push image to docker hub
podman login docker.io          # password = your Docker Hub token (Read & Write)
podman tag localhost/sparmvet-demo:r8 docker.io/evezeyl/sparmvet-demo:0.1.0
podman push docker.io/evezeyl/sparmvet-demo:0.1.0
podman tag localhost/sparmvet-demo:r8 docker.io/evezeyl/sparmvet-demo:latest
podman push docker.io/evezeyl/sparmvet-demo:latest
