---
name: import-toolkit
description: >-
  Import skills, rules, and agents from a local folder or git repo into
  orchestrator/ using discover heuristics or toolkit.manifest.json. Use when
  the user asks to import a toolkit, bring in external skills or rules, or add
  agent configs from another repository or path.
---

# import-toolkit

Copy portable agent assets into this hub. Sources may use any layout: hub `orchestrator/`, IDE adapter folders (`.cursor/`, `.claude/`), flat `SKILL.md` trees, or a **`toolkit.manifest.json`** at the pack root.

Destination is always under `orchestrator/skills`, `orchestrator/rules`, or `orchestrator/agents`. History appends to [`setting/imports.json`](../../../setting/imports.json).

## CLI

```bash
# cwd = hub root
python3 orchestrator/scripts/import_toolkit/import_toolkit.py --from /path/to/pack --dry-run
python3 orchestrator/scripts/import_toolkit/import_toolkit.py --from /path/to/pack
python3 orchestrator/scripts/import_toolkit/import_toolkit.py --git https://example.com/toolkit.git --ref main --pack-root vendor/toolkit
```

| Flag | Effect |
|------|--------|
| `--dry-run` | List discoveries only |
| `--mode skip\|merge\|force` | When destination exists (default `skip`) |
| `--pack-root SUBDIR` | Pack inside a monorepo or clone |
| `--no-bootstrap` | Skip `bootstrap --host-only` after import |
| `--no-manifest-update` | Do not append `setting/imports.json` |

Shell: [`orchestrator/scripts/import_toolkit/import_toolkit.sh`](../../scripts/import_toolkit/import_toolkit.sh).

## Source manifest (optional)

At pack root, `toolkit.manifest.json` or `.orchestrator-toolkit.json`:

```json
{
  "schemaVersion": 1,
  "items": [
    { "kind": "skill", "slug": "my-skill", "from": "relative/dir" },
    { "kind": "rule", "from": "policies/team.mdc" },
    { "kind": "agent", "from": "roster/reviewer.md" }
  ]
}
```

If present, **only** manifest entries are imported (no convention scan).

## Agent flow

1. Ask for **local path** or **git URL** (+ ref and `--pack-root` if needed). User may skip.
2. Run **`--dry-run`** and show kind, slug, origin, destination.
3. If destinations exist, ask **`skip`**, **`merge`** (new files only), or **`force`** (confirm for `--force`).
4. Run apply without `--dry-run`. Never overwrite `hub-orchestrator.mdc` from the pack.
5. Bootstrap refreshes adapter links: `python3 orchestrator/scripts/bootstrap.py --host-only`.
6. Optional: `python3 orchestrator/scripts/harness/smoke_routing.py`.
7. Tell the user copied files may be committed in the hub.

## Limits

- Skips secrets (`.env`, credentials patterns) and `hub-orchestrator.mdc` from the pack.
- Does not import into `setting/skills/` (child proxies stay manual per `ROUTING.md`).