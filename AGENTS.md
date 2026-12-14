# AGENTS.md — generic hub index

This file points. The project instance lives in `setting/`. Generic operation lives in `orchestrator/`.

On the first visit, list the root. Read [`setting/README.md`](setting/README.md) and the other files in `setting/`. Build the environment with `orchestrator/{memory,rules,scripts,skills}`.

Start, tutorial, and languages: [`setting/INIT.md`](setting/INIT.md), [`setting/init.json`](setting/init.json), [`setting/TUTORIAL.md`](setting/TUTORIAL.md), [`setting/LANGUAGE.md`](setting/LANGUAGE.md), [`setting/language.json`](setting/language.json). If `"started": false`, follow INIT.md. Do not copy those rules here.

How to fill `setting/` in a fork: [`FILL-SETTING.md`](FILL-SETTING.md).

## Where to read

| Topic | Path |
|-------|------|
| Install and bootstrap | [`setting/README.md`](setting/README.md) |
| Init and tutorial | [`setting/INIT.md`](setting/INIT.md) · [`setting/init.json`](setting/init.json) · [`setting/TUTORIAL.md`](setting/TUTORIAL.md) |
| Languages (chat, template, repos) | [`setting/LANGUAGE.md`](setting/LANGUAGE.md) · [`setting/language.json`](setting/language.json) |
| Instance routing | [`setting/ROUTING.md`](setting/ROUTING.md) |
| Instance guardrails | [`setting/GUARDRAILS.md`](setting/GUARDRAILS.md) |
| Instance memory wings | [`setting/MEMORY.md`](setting/MEMORY.md) |
| Clone catalog | [`setting/repos.manifest.json`](setting/repos.manifest.json) |
| Instance smoke | [`setting/routing.json`](setting/routing.json) |
| Child skill proxies | [`setting/skills/`](setting/skills/) |
| Generic skills | [`orchestrator/skills/`](orchestrator/skills/) |
| Generic memory and handoff | [`orchestrator/memory/`](orchestrator/memory/) |
| Init and sync scripts | [`orchestrator/scripts/README.md`](orchestrator/scripts/README.md) |
| Orchestrator rules | [`orchestrator/rules/`](orchestrator/rules/) |
| Subagents | [`setting/SUBAGENTS.md`](setting/SUBAGENTS.md) |
| Human README | [`README.md`](README.md) |

Child repos have their own `AGENTS.md`. The concrete path is in `setting/ROUTING.md`.

## Host adapter

The git clone does not ship a host adapter. Bootstrap detects the current IDE/agent environment, applies that host's profile from [`orchestrator/hosts/registry.json`](orchestrator/hosts/registry.json), and writes [`setting/host.json`](setting/host.json) (adapter paths and `capabilities`).

Read [`orchestrator/hosts/README.md`](orchestrator/hosts/README.md). After bootstrap, use `host.json` — do not assume hooks or skill adapters exist until `capabilities` says so.

Root stubs such as `CLAUDE.md` / `GEMINI.md` / `TRAE.md`, when generated, only point to this file.

## Generic guardrails

- Commit only on an explicit request.
- Do not change `.git/config`.
- Force push only when the user allows. The shell hook asks before a force push.
- Do not commit clones in `repos/` on the parent, except exceptions declared in `setting/GUARDRAILS.md`.
- New permanent script in `orchestrator/scripts/`: AskQuestion before writing.

Instance guardrails: [`setting/GUARDRAILS.md`](setting/GUARDRAILS.md).

## Harness

Canonical hooks: `orchestrator/scripts/harness/`. The host adapter points to those files.

Smoke and tests:

```bash
python3 -m unittest discover -s orchestrator/scripts/harness -p 'test_*.py'
python3 orchestrator/scripts/harness/smoke_routing.py
python3 orchestrator/scripts/harness/validate_setting.py
```

The smoke reads the generic fixture and [`setting/routing.json`](setting/routing.json). Bootstrap: `python3 orchestrator/scripts/bootstrap.py` (or `bootstrap.sh` / `bootstrap.bat`) — see [`orchestrator/scripts/README.md`](orchestrator/scripts/README.md).
