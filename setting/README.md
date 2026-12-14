# Setting — hub install

On install and at session start, the AI reads this folder first. From here it builds the environment with the content of `orchestrator/`.

The CLI that runs bootstrap lives in `orchestrator/scripts/`. Canonical file: `orchestrator/scripts/bootstrap.py`. Do not duplicate the catalog or the instructions outside this folder.

The git clone does not include a host adapter. Run bootstrap after clone. The adapter is local. Git ignores it.

This `setting/` is a skeleton. Fill it according to [`FILL-SETTING.md`](../FILL-SETTING.md) before using the hub on a concrete project.

## First AI read

1. List `setting/`.
2. Read this file.
3. Read the other instruction files in this folder, if they exist.
4. Detect the session IDE and AI.
5. Build the current host adapter with links to `orchestrator/` and `setting/skills/`.
6. Remove adapters of other hosts. On Cursor, leave an empty `.claude` folder. That empty folder is a Cursor sandbox mount point. It is not a Claude adapter.
7. Read [`INIT.md`](INIT.md) and [`init.json`](init.json). If `"started": false`, tell the user how to start the template. Offer start with the tutorial or skip the tutorial. Do not ask start languages until the user starts the template.
8. Read [`LANGUAGE.md`](LANGUAGE.md) and [`language.json`](language.json). After init starts, ask chat and template languages. Default for each: `en-US`. Store the answers in `language.json`. Ask each new repository when it is installed.
9. Read [`ROUTING.md`](ROUTING.md), [`GUARDRAILS.md`](GUARDRAILS.md), and [`MEMORY.md`](MEMORY.md).
10. Read [`AGENTS.md`](../AGENTS.md) — generic root index.
11. If the install is complete and init has started, clone children according to [`repos.manifest.json`](repos.manifest.json).

Do not start from the IDE folder. Do not copy the canonical body of `orchestrator/` into the adapter.

## Files

| File | Role |
|------|------|
| [`README.md`](README.md) | Primary install instructions for the AI and the human |
| [`INIT.md`](INIT.md) | Start rule: clone notice, chat trigger, required config |
| [`init.json`](init.json) | Whether init started, tutorial state, first repo |
| [`TUTORIAL.md`](TUTORIAL.md) | Tutorial steps. Run only when the user starts with the tutorial |
| [`LANGUAGE.md`](LANGUAGE.md) | Language rule: chat and template after init; each repo at install. Default: `en-US` |
| [`language.json`](language.json) | Chosen languages, `asked` flag, and per-repo map |
| [`ROUTING.md`](ROUTING.md) | Routing, paths, flows, and child summary of this instance |
| [`GUARDRAILS.md`](GUARDRAILS.md) | Instance prohibitions |
| [`MEMORY.md`](MEMORY.md) | Instance wings and landmarks |
| [`routing.json`](routing.json) | Children, proxies, and git exceptions for smoke and the hook |
| [`skills/`](skills/) | Child skill proxies |
| [`SUBAGENTS.md`](SUBAGENTS.md) | Task contracts and templates of this instance |
| [`repos.manifest.json`](repos.manifest.json) | Ids, URLs, paths, and descriptions of child clones |
| `host.json` | IDE, AI, and adapter of the current environment. The bootstrap generates this file. It is not a clone catalog. |

While the manifest is empty, bootstrap only configures the adapter. It does not clone children.

## Commands

cwd = hub root.

```bash
python3 orchestrator/scripts/bootstrap.py
./orchestrator/scripts/bootstrap.sh
./orchestrator/scripts/bootstrap.sh --only REPO_ID
./orchestrator/scripts/bootstrap.sh --skip-pull
./orchestrator/scripts/bootstrap.sh --host-only
./orchestrator/scripts/bootstrap.sh --language en-US
./orchestrator/scripts/bootstrap.sh --language-chat en-US --language-template en-US
./orchestrator/scripts/bootstrap.sh --only REPO_ID --language-repo REPO_ID=en-US
```

Windows:

```cmd
orchestrator\scripts\bootstrap.bat
```

| Flag | Effect |
|------|--------|
| `--only REPO_ID` | Clone or update only the given id |
| `--skip-pull` | Clone what is missing. Do not `git pull` existing clones |
| `--host-only` | Detect IDE and AI. Apply this host's adapter. Do not clone |
| `--language CODE` | Set chat and template languages in `setting/language.json` to `CODE`. Does not set repo languages. Default without an answer: `en-US` |
| `--language-chat CODE` | Set the chat language |
| `--language-template CODE` | Set the template-file language |
| `--language-repo ID=CODE` | Store the writing language of repository `ID` (repeatable) |
| `--help` | Show CLI usage |

The CLI first reads this folder. Then it reads `setting/repos.manifest.json`. Do not use a copy or shortcut at the root.

## What bootstrap does

First actions, before cloning:

1. Reads the instructions in this folder (`setting/README.md`).
2. Detects the session IDE and AI (environment variables and host signals).
3. Creates only the agent files that host needs. IDE folders hold links to `orchestrator/` and `setting/skills/`. The AI finds those links in the paths the host already loads. Cursor is the complete adapter. Claude, Gemini, and Trae are partial. See root `AGENTS.md`.
4. Removes adapters and stubs of other hosts that do not serve this environment. On Cursor, leave an empty `.claude` folder. The Linux sandbox of Cursor creates that empty folder when it is missing. It is not a Claude adapter. An empty leftover folder of another host is not a smoke failure.
5. Writes the result to `setting/host.json`.

Run bootstrap inside the IDE or the agent CLI. Outside that environment the host may be `unknown` and the CLI does not remove adapters.

Then:

1. Reads the manifest in this folder.
2. For each repo (or only `--only`):
   - if `.git` exists and `--skip-pull`: leave as is
   - if `.git` exists and the working tree is dirty: skip pull
   - if `.git` exists and the tree is clean: `git pull --ff-only`
   - if the folder does not exist: `git clone` to the manifest path. After init has started, ask that repository's writing language
3. If the folder exists and is not a git repo: fail.

Clones in `repos/` stay gitignored on the parent, except exceptions declared in [`GUARDRAILS.md`](GUARDRAILS.md).

## After bootstrap

If init has not started, tell the user to start the template. See [`INIT.md`](INIT.md).

Fill [`ROUTING.md`](ROUTING.md) with this instance's destinations.

How to fill this folder: [`FILL-SETTING.md`](../FILL-SETTING.md). CLI catalog: [`orchestrator/scripts/README.md`](../orchestrator/scripts/README.md).
