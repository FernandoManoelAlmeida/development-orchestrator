# Host adapters (detect → apply)

The git clone does **not** include an IDE/agent adapter. Bootstrap detects your session environment, materializes **only** that host's adapter, and records the result in [`setting/host.json`](../../setting/host.json).

## Flow

1. Open the hub in your IDE or agent CLI.
2. Run `python3 orchestrator/scripts/bootstrap.py --host-only` (or `./orchestrator/scripts/bootstrap.sh --host-only`).
3. Bootstrap reads [`registry.json`](registry.json), matches environment signals, applies the host **profile**, prunes foreign adapter paths, writes `setting/host.json`.

Diagnostics (optional): `python3 orchestrator/scripts/bootstrap.py --print-detected-host`

## After bootstrap

Treat `setting/host.json` as the source of truth for this machine:

| Field | Meaning |
|-------|---------|
| `ide` | Detected host id (internal registry key) |
| `ai` | Detected agent label |
| `profile` | Applied materialization profile (e.g. linked_full, stub_skills) |
| `adapter` | Paths created for this host |
| `hooks` | Hook entrypoints when installed |
| `skill_refs` | Skills adapter folder, if any |
| `rule_refs` | Linked hub rule file, if any |
| `capabilities` | Boolean flags (see below) |
| `removed` | Foreign adapter paths removed on last bootstrap |

## Capabilities (generic)

| Capability | When true |
|------------|-----------|
| `project_index` | `AGENTS.md` at hub root is the index |
| `rules_link` | Hub rule file linked into the adapter |
| `skills_adapter` | Symlinked skill catalog under the adapter |
| `memory_link` | Generic memory folder linked |
| `harness_link` | Harness scripts folder linked |
| `session_hook` | Session-start hook configured |
| `shell_hook` | Shell guard hook configured (may use fail-closed) |

Not every environment enables every capability. Do not assume hooks or skill adapters exist until you read `host.json`.

## Unknown host

If `ide` is `unknown`, bootstrap does **not** remove existing adapter folders. Re-run bootstrap inside the correct IDE/agent CLI.

## Maintenance

Edit [`registry.json`](registry.json) to add hosts or change profiles. Run harness tests and smoke after changes:

```bash
python3 -m unittest discover -s orchestrator/scripts/harness -p 'test_*.py'
python3 orchestrator/scripts/harness/smoke_routing.py
```

Technical modules: [`detect.py`](detect.py), [`apply.py`](apply.py), [`links.py`](links.py).