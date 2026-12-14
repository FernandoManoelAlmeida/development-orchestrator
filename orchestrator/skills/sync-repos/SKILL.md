---
name: sync-repos
description: >-
  Sync git of the hub and clones in repos/*/ via orchestrator/scripts/sync_repos
  (pull, status, commit per repo, push with rebase). Use when the user asks to
  commit and push all repositories, sync repos, or equivalent.
---

# sync-repos

Multi-repo pull, commit, and push of the hub. Do not run manual `git pull` loops per child. The CLI pulls before commit/push.

## CLI

```bash
# cwd = hub root
./orchestrator/scripts/sync_repos/sync_repos.sh --status
./orchestrator/scripts/sync_repos/sync_repos.sh --pull-only
./orchestrator/scripts/sync_repos/sync_repos.sh --msg hub="…" --msg REPO_ID="…" -y
```

Docs: [`orchestrator/scripts/sync_repos/README_SYNC_REPOS.md`](../../scripts/sync_repos/README_SYNC_REPOS.md).

Hub ID: `hub`. Children: ids and paths from [`setting/repos.manifest.json`](../../../setting/repos.manifest.json). Content versioned on the parent: `hub_owned_repos` in [`setting/routing.json`](../../../setting/routing.json) and [`setting/GUARDRAILS.md`](../../../setting/GUARDRAILS.md). The scripts folder is `orchestrator/`.

If `--status` shows no `.git` or a missing folder for a manifest id, run `python3 orchestrator/scripts/bootstrap.py --only ID` before the sync.

## Agent flow

1. Optional (recommended before commit/push): `python3 orchestrator/scripts/harness/smoke_routing.py`. Fails if the host adapter, child AGENTS, or proxies are broken. Does not block the sync if the user asked for an immediate sync; report smoke FAIL and ask whether to continue.
2. Run `--status` and list dirty / ahead / missing clones to the user if useful.
3. If the request is only to update local: `--pull-only` (or a normal sync, which already includes pull).
4. Draft one message per dirty repo: hub uses `template`; a child repo uses `repos[id]` (default: `en-US`; 1–2 sentences on the why).
5. Run sync with `--msg ID=text` (repeatable) and `-y`.
6. Show the CLI final report (OK / SKIP / FAIL). If pull FAIL because of dirty, warn (no automatic stash). Do not invent force push. Force push only if the user allows it.
7. If the user asked for push only: `--push-only`. Commit only: `--commit-only`. Simulate: `--dry-run`.

## Rules

- Do not run `--force` / `push --force` unless the user allows it. The hub `beforeShellExecution` hook asks before a force push.
- Never change `.git/config`.
- Do not commit secrets (the CLI refuses `.env` / credentials; if it fails for that, warn).
- Do not `git add` clones in `repos/` in the hub commit, except exceptions in `setting/GUARDRAILS.md`. The harness hook denies it.
- Partial failure is expected: the CLI continues on the other repos; exit 1 if any FAIL.
- Commits only when the user asked for sync/commit/push (this request counts as explicit authorization for those dirty repos).
