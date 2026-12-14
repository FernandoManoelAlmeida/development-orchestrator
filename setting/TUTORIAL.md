# Tutorial

Read this file only when the user starts the template with the tutorial. Rule: [`INIT.md`](INIT.md).

Required configuration still runs if the user skips a step or the rest of the tutorial.

At each step, offer: do this step now, skip this step, or skip the rest of the tutorial.

Default language while the start languages are not chosen: `en-US`. After the user chooses chat language, speak in that language.

## Steps

### 1. How to start the hub

Explain:

- The AI first reads `setting/`.
- `AGENTS.md` is the generic index.
- `orchestrator/` holds rules, skills, scripts, memory, and agents.
- `repos/` holds child projects.
- Bootstrap: `./orchestrator/scripts/bootstrap.sh --host-only` configures the current IDE adapter.

### 2. Languages

Ask:

1. Chat language with the agent.
2. Template-file language.

Default: `en-US`. Store in [`language.json`](language.json). Rule: [`LANGUAGE.md`](LANGUAGE.md).

Do not ask repository languages in this step.

### 3. First repository

If the manifest is empty, ask for id, URL, and path of the first repo.

Clone with `./orchestrator/scripts/bootstrap.sh --only ID`.

Ask that repository's writing language once.

Give short tips to start developing in that repo: read the child's `AGENTS.md`, work inside `repos/<id>/`, commit only when asked.

### 4. Fill `setting/`

Walk [`FILL-SETTING.md`](../FILL-SETTING.md). Help fill routing, guardrails, memory, skills proxies, and `routing.json` if the user wants that now. Optional reference snippets: [`docs/examples/minimal-instance/README.md`](../docs/examples/minimal-instance/README.md).

### 5. Import toolkit (optional)

Offer skill [`import-toolkit`](../orchestrator/skills/import-toolkit/SKILL.md) to copy skills, rules, and agents from a local path or git repo. Dry-run first. History: [`imports.json`](imports.json).

### 6. Skills

Explain:

- Generic portable skills live in `orchestrator/skills/generic/`.
- Hub skills live in `orchestrator/skills/`.
- A child skill lives in the child repo. The hub keeps a thin proxy in `setting/skills/<group>/`.
- Canonical path in a proxy starts from the hub root (`repos/...`). No `../`.
- After a new skill, refresh the adapter with bootstrap `--host-only`.
- Catalog: [`orchestrator/skills/README.md`](../orchestrator/skills/README.md).

### 7. Agents

Explain [`SUBAGENTS.md`](SUBAGENTS.md) and sample contracts in [`docs/examples/minimal-instance/SUBAGENTS.sample.md`](../docs/examples/minimal-instance/SUBAGENTS.sample.md).

A domain subagent is a prompt contract plus a parent skill. Gates stay in the parent. The template has no generic subagent skill.

### 8. Rules

Explain:

- Canonical rules live in `orchestrator/rules/`.
- The host adapter links to those files.
- Do not copy the canonical body into the adapter.
- Current always-on rule: [`orchestrator/rules/hub-orchestrator.mdc`](../orchestrator/rules/hub-orchestrator.mdc).
- A new rule file belongs in `orchestrator/rules/`, then refresh the adapter.

### 9. Bootstrap, smoke, sync

Show:

```bash
./orchestrator/scripts/bootstrap.sh --host-only
python3 orchestrator/scripts/harness/smoke_routing.py
./orchestrator/scripts/sync_repos/sync_repos.sh --status
```

Skill: `sync-repos`. Force push only if the user allows it. Commit only when asked.

## End

Set [`init.json`](init.json): `"started": true` and `"tutorial": "done"` if the tutorial ran to the end, or `"tutorial": "skipped"` if the user skipped the rest.

If the first repo was handled or declined, set `"first_repo": true`.
