# Language

This file is the language rule of this hub and of projects started from this template.

Default for every language: English (`en-US`).

## When to ask

Do not ask start languages only because a session opened, because bootstrap ran, or because `"asked": false`.

Ask chat and template languages only after the user starts the template. Rule: [`INIT.md`](INIT.md).

### New repository install

Ask the writing language of a child repository only when that repository is installed or added to the project. Ask once per repository. Ask each new repository separately.

The first repository language is part of required configuration after init starts.

Do not assume Portuguese or any other language.

If a cloned repository has no entry in `repos` of `language.json`, ask that repository before writing its files.

## Questions

Offer English (`en-US`) as the default for each. Accept a language name or a BCP-47 tag (`en-US`, `pt-BR`, `es`, …).

After init starts:

1. Which language to use for communication with the agent?
2. Which language to write the template files?

On each new repository install:

- Which language to use for writing this repository (`REPO_ID`)?

If the user does not answer a question, keep `en-US` for that channel.

## Persist

Write the answers to [`language.json`](language.json):

```json
{
  "chat": "en-US",
  "template": "en-US",
  "asked": true,
  "repos": {
    "REPO_ID": "en-US"
  }
}
```

| Key | Use |
|-----|-----|
| `chat` | Communication with the agent (chat replies) |
| `template` | Prose in hub / template files: `AGENTS.md`, `setting/`, `orchestrator/`, root docs, hub commit messages |
| `asked` | `true` after the start language questions are answered during init, or after the user accepts the `en-US` defaults |
| `repos` | Map of repository id → writing language. Fill one id when that repository is installed |

The git template keeps `"asked": false` until init runs.

Change a language later only if the user asks.

## What uses each language

- Chat with the agent: `chat`, unless the user asks for another reply language.
- Template and hub files: `template`.
- Files of a child repo: `repos[id]` for that id, unless that child already declares another language in its own `AGENTS.md`. Until the id is asked, use `en-US` and ask before writing that repo.

File names, folder names and skill slugs stay in English.

`caveman` compresses style. It does not pick the language. Chat language is `chat` in `language.json`.

`asd-ste100` applies its clarity rules in `template` for hub files and in `repos[id]` for files of that child repo.

## Bootstrap

The bootstrap creates `language.json` if it is missing (`chat` and `template`: `en-US`; `asked: false`; `repos`: `{}`). If an old `primary` key exists, it copies that value into a missing `chat` or `template`. A leftover global `repos` string is not a start question; per-repo entries are written at install.

The bootstrap does not ask start languages on a TTY. After a new clone it may ask that repository if init has started and the repo has no language yet.

Flags:

- `--language CODE` sets chat and template to `CODE` and `asked: true`. It does not set repo languages.
- `--language-chat CODE`
- `--language-template CODE`
- `--language-repo ID=CODE` (repeatable) stores the writing language of that repository

In an agent session the AI asks after the user starts the template. The bootstrap does not block the agent hook.

Index: [`README.md`](README.md). Init: [`INIT.md`](INIT.md). Root index: [`AGENTS.md`](../AGENTS.md).
