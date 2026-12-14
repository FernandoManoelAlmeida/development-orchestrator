# AGENTS.md — generic hub index

This file points. The project instance lives in `setting/`. Generic operation lives in `orchestrator/`.

On the first visit, the AI lists the root and first reads [`setting/README.md`](setting/README.md) and the other files in `setting/`. Then it builds the environment with `orchestrator/{agents,memory,rules,scripts,skills}`.

After clone, the AI tells the user how to start the template and offers the tutorial or skip. Configuration and languages wait until the user starts the template. The likely chat trigger is `Iniciar template` or an equivalent in any language. Init rule: [`setting/INIT.md`](setting/INIT.md). State: [`setting/init.json`](setting/init.json). Tutorial: [`setting/TUTORIAL.md`](setting/TUTORIAL.md). Languages: [`setting/LANGUAGE.md`](setting/LANGUAGE.md) and [`setting/language.json`](setting/language.json). Defaults: `en-US`. Repo writing language is asked only when that repository is installed.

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
| Subagents | [`orchestrator/agents/`](orchestrator/agents/) |
| Human README | [`README.md`](README.md) |

Child repos have their own `AGENTS.md`. The concrete path is in `setting/ROUTING.md`.

## Host adapter

The bootstrap detects the IDE and the AI. It creates only that host's adapter. It removes adapters of other hosts. Adapter folders hold links to `orchestrator/` and `setting/skills/`. The AI finds those links in the paths the host already loads.

If the host requires a stub (`CLAUDE.md`, `GEMINI.md`, `TRAE.md`, or equivalent), the stub only points to this file.

## Generic guardrails

- Commit only on an explicit request.
- Do not change `.git/config`.
- Never force push.
- Do not commit clones in `repos/` on the parent, except exceptions declared in `setting/GUARDRAILS.md`.
- New permanent script in `orchestrator/scripts/`: AskQuestion before writing.

Instance guardrails: [`setting/GUARDRAILS.md`](setting/GUARDRAILS.md).

## Harness

Canonical hooks: `orchestrator/scripts/harness/`. The host adapter points to those files.

Smoke:

```bash
python3 orchestrator/scripts/harness/smoke_routing.py
```

The smoke reads the generic fixture and [`setting/routing.json`](setting/routing.json).

## Bootstrap

CLI: `./orchestrator/scripts/bootstrap.sh`. Reads `setting/`, detects IDE/AI, applies the adapter, writes `setting/host.json`.
