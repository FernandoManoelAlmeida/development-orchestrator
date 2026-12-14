# Routing of this instance

The AI reads this file after [`README.md`](README.md). Root `AGENTS.md` only points to `setting/`.

Fill the table when child repos exist. See [`FILL-SETTING.md`](../FILL-SETTING.md).

| User goal | Repo | Detailed instructions |
|-----------|------|------------------------|
| (fill in) | `repos/<id>` | [`AGENTS.md`](../repos/<id>/AGENTS.md) |
| Start the template / tutorial | hub | [`INIT.md`](INIT.md) + [`init.json`](init.json) + [`TUTORIAL.md`](TUTORIAL.md) |
| Languages (chat, template, repos) | hub | [`LANGUAGE.md`](LANGUAGE.md) + [`language.json`](language.json) |
| Init scripts | hub | [`orchestrator/scripts/README.md`](../orchestrator/scripts/README.md) |
| Git sync of hub and clones | hub | [`orchestrator/scripts/sync_repos/`](../orchestrator/scripts/sync_repos/) + skill `sync-repos` |
| Resume / handoff | hub | [`orchestrator/memory/`](../orchestrator/memory/) + [`MEMORY.md`](MEMORY.md) |
| Task offload | hub | [`SUBAGENTS.md`](SUBAGENTS.md) |
| Generic skills | hub | [`orchestrator/skills/README.md`](../orchestrator/skills/README.md) |
| Clone/update children | hub | `python3 orchestrator/scripts/bootstrap.py` |

## Operating rules

- Work inside the relevant child repo.
- Commit only on an explicit request.
- Do not change `.git/config`.
- Force push only when the user allows. The shell hook asks before a force push.
- Do not commit clones in `repos/` on the parent, except exceptions in [`GUARDRAILS.md`](GUARDRAILS.md).

## Paths

```
<hub>/
├── setting/
├── orchestrator/
└── repos/
```

Child repos have their own `AGENTS.md`. The concrete path goes in this table.

## Cross-repo flows

No automatic sync between child repos. Declare a cross-repo flow here only when this instance needs one.

## Child summary

| Child | Short role | AGENTS |
|-------|------------|--------|
| (fill in) | | |
