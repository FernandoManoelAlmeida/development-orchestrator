# sync_repos

Pull, commit, and push of the hub and of git clones declared in the manifest.

## Usage

From the hub root. The scripts folder is `orchestrator/` in this template. The CLI also runs if the folder is named `orquestrator/`.

```bash
./orchestrator/scripts/sync_repos/sync_repos.sh --status
./orchestrator/scripts/sync_repos/sync_repos.sh --msg hub="Update hub docs." \
  --msg REPO_ID="Update child content." -y
./orchestrator/scripts/sync_repos/sync_repos.sh --dry-run --msg hub="test"
./orchestrator/scripts/sync_repos/sync_repos.sh --push-only
./orchestrator/scripts/sync_repos/sync_repos.sh --pull-only
./orchestrator/scripts/sync_repos/sync_repos.sh --only REPO_ID --msg REPO_ID="…" -y
```

Windows: `orchestrator\scripts\sync_repos\sync_repos.bat …`

## Flags

| Flag | Effect |
|------|--------|
| `--status` | List state only |
| `--msg ID=text` | Message per repo (repeatable). ID = `hub` or a manifest id |
| `--messages-file PATH` | JSON `{ "hub": "…" }` or `id: message` lines |
| `-y` / `--yes` | No prompts; requires `--msg` for each dirty repo |
| `--commit-only` / `--push-only` | One phase only (pull runs first, except with `--pull-only`) |
| `--pull-only` | Only `git pull --rebase` in each repo |
| `--dry-run` | Does not change git (pull/commit/push SKIP dry-run) |
| `--only ID` | One repo |

## Behavior

- Finds the root via `AGENTS.md` + `setting/repos.manifest.json`.
- Finds clones: manifest entries with `.git`, then `repos/*/` folders with `.git` that the manifest does not cover.
- Canonical IDs come from the manifest when the path matches. Does not use an alias of a concrete project.
- Content in `setting/routing.json` → `hub_owned_repos` is not a clone. It appears in `--status` as hub-owned. The commit goes in the hub git.
- In `--status`, manifest repos without a clone appear with `no .git` / `missing dir` and the bootstrap command of the detected scripts folder.
- Normal sync: pull (`git pull --rebase`) in each repo with a remote → then commit/push. `--status` does not pull.
- Dirty working tree → pull FAIL on that repo (commit, stash, or discard first).
- Failure on one repo does not abort the others. At the end it prints an OK / SKIP / FAIL report.
- Exit `0` if no FAIL; `1` if there was a failure.
- Rejected push → `git pull --rebase` + push. Never force push.
- Refuses commit if sensitive paths are present (`.env`, `credentials`, etc.).

## Skill

Agents: [`orchestrator/skills/sync-repos/SKILL.md`](../../skills/sync-repos/SKILL.md).
