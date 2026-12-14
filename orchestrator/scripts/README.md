# Hub scripts

Init, harness, and multi-repo sync scripts. Content CLIs enter later if the project needs them. Before persisting a new CLI, AskQuestion.

## Bootstrap — child repos

The CLI lives in this folder. Canonical implementation: [`bootstrap.py`](bootstrap.py). Wrappers: [`bootstrap.sh`](bootstrap.sh) and [`bootstrap.bat`](bootstrap.bat). Bootstrap information, flags, and directions: [`setting/README.md`](../../setting/README.md). Catalog: [`setting/repos.manifest.json`](../../setting/repos.manifest.json).

The CLI first reads `setting/README.md`. Then it detects the IDE and the AI, creates only that host's adapter with links to `orchestrator/` and `setting/skills/`, and writes `setting/host.json`. The clone does not ship a host adapter. The first bootstrap creates it. The AI finds those links in the paths the host already loads. Bootstrap may leave empty folders listed in `sandbox_keep_empty` per the host registry when the environment recreates them.

```bash
python3 orchestrator/scripts/bootstrap.py
python3 orchestrator/scripts/bootstrap.py --host-only
./orchestrator/scripts/bootstrap.sh --host-only
```

Windows: [`bootstrap.bat`](bootstrap.bat). On Windows, bootstrap tries a symlink first. If the symlink fails, a folder uses a junction. A file is copied. Smoke on Windows accepts a link or a file copy that matches the canonical file.

## Harness

Verification and hooks. Not a content CLI.

| File | Role |
|------|------|
| [`harness/smoke_routing.py`](harness/smoke_routing.py) | Routing smoke |
| [`harness/session_start.py`](harness/session_start.py) | Session context |
| [`harness/before_shell.py`](harness/before_shell.py) | Shell blocks |
| [`harness/README.md`](harness/README.md) | How to run the smoke |

```bash
python3 orchestrator/scripts/harness/smoke_routing.py
```

## sync_repos — hub + clones

Pull, commit, and push of the hub and of clones in `repos/*/`. IDs come from [`setting/repos.manifest.json`](../../setting/repos.manifest.json). Content versioned on the parent: `hub_owned_repos` in [`setting/routing.json`](../../setting/routing.json). Skill: `sync-repos`.

| Intent | Command |
|--------|---------|
| State | `./orchestrator/scripts/sync_repos/sync_repos.sh --status` |
| Local pull | `... --pull-only` |
| Commit + push | `... --msg hub="…" --msg REPO_ID="…" -y` |
| Push only / commit only | `... --push-only` / `... --commit-only` |
| Simulate | `... --dry-run` |
| One repo | `... --only REPO_ID --msg REPO_ID="…" -y` |

Detail: [`sync_repos/README_SYNC_REPOS.md`](sync_repos/README_SYNC_REPOS.md). Force push only if the user allows it.

## import_toolkit — external skills, rules, agents

Copy a portable toolkit into `orchestrator/` from a local path or git URL. Skill: `import-toolkit`.

| Intent | Command |
|--------|---------|
| Preview | `python3 orchestrator/scripts/import_toolkit/import_toolkit.py --from PATH --dry-run` |
| Import | `python3 orchestrator/scripts/import_toolkit/import_toolkit.py --from PATH` |
| Git source | `... --git URL [--ref BRANCH] [--pack-root SUBDIR]` |
| On conflict | `... --mode skip\|merge\|force` |

Wrapper: [`import_toolkit/import_toolkit.sh`](import_toolkit/import_toolkit.sh). Bootstrap optional flags: `--import-from PATH`, `--import-git URL` (call this CLI).

## Create or persist a new script

Before writing any new script (`.py`, `.sh`, `.bat`) or folder in `orchestrator/scripts/`, use AskQuestion. Never assume permanence. If AskQuestion is not available, ask in text with the three options and stop until an answer.

Exceptions: run existing CLIs; one-liner without writing a file; edit files inside already versioned `orchestrator/scripts/{name}/`.

| Choice | Action |
|--------|--------|
| Permanent in orchestrator/scripts/ | Folder `orchestrator/scripts/{name}/` with OS wrappers if the project uses them; update this README |
| One-off | Prefer `/tmp`; delete in the same session; do not catalog |
| Do not create | Use an existing script or an inline command |
