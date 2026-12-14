# Agent hub — human setup guide

This file is for human readers. Files under `setting/` follow the template-file language in [`setting/LANGUAGE.md`](../setting/LANGUAGE.md) (default `en-US`).

## What this is

A template to orchestrate multiple child repositories from one AI workspace: routing in `setting/`, generic engine in `orchestrator/`, clones in `repos/`.

## After clone

```bash
git clone https://github.com/FernandoManoelAlmeida/development-orquestrator.git
cd development-orquestrator
./orchestrator/scripts/bootstrap.sh --host-only
```

1. Open the project in your IDE or agent CLI.
2. Run bootstrap **inside** that environment so detection works.
3. Start the template: say **Start template** or equivalent ([`setting/INIT.md`](../setting/INIT.md)).
4. Choose chat and template-file languages; then add the first child repository if you want.
5. Fill the instance per [`FILL-SETTING.md`](../FILL-SETTING.md).

## Optional checks

```bash
python3 orchestrator/scripts/harness/validate_setting.py
python3 orchestrator/scripts/harness/smoke_routing.py
```

After you fill `setting/`:

```bash
python3 orchestrator/scripts/harness/validate_setting.py --instance
```

## Hosts and capabilities

Bootstrap detects the environment and writes [`setting/host.json`](../setting/host.json). See [`orchestrator/hosts/README.md`](../orchestrator/hosts/README.md).

## Expected initial state

- `setting/init.json` has `"started": false` until you start the template.
- Manifest and routing are empty until you configure the fork.
- Generated adapter paths and `setting/host.json` come from bootstrap (not in git).

## Examples

Reference snippets only — do not copy over `setting/` wholesale.

| Example | Purpose |
|---------|---------|
| [minimal-instance](examples/minimal-instance/README.md) | Sample manifest, routing, skill proxy, and SUBAGENTS ideas |

## More

Agent index: [`AGENTS.md`](../AGENTS.md). Root overview: [`README.md`](../README.md).

Python `__pycache__` dirs are gitignored; safe to delete locally if they appear after tests.