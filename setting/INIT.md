# Init

This file is the start rule of a project copied from this template.

The git version of this template is initial. Languages are defaults. Init has not started.

## When it runs

Configuration and the tutorial run only after the user starts the template.

Do not ask start languages, do not clone the first repo, and do not run the tutorial merely because a session opened or because `language.json` has `"asked": false`.

## After clone

On the first session after clone, and on any later session while [`init.json`](init.json) has `"started": false`:

1. Tell the user how to start.
2. Offer two choices: start with the tutorial, or skip the tutorial.

If the user skips the tutorial, still run the required configuration. Do not run the tutorial steps.

If the user starts with the tutorial, run [`TUTORIAL.md`](TUTORIAL.md).

## Chat trigger

The most likely phrase is `Start template` or an equivalent in the user's language. The AI evaluates the phrase. Any request that clearly means start the template counts.

That phrase starts the template with the tutorial.

## Required configuration

Run this after the user starts the template, with or without the tutorial:

1. Ask the chat language and the template-file language. Default for each: `en-US`. Store them in [`language.json`](language.json) and set `"asked": true`. Rule: [`LANGUAGE.md`](LANGUAGE.md).
2. First repository:
   - If [`repos.manifest.json`](repos.manifest.json) is empty, ask for the first repo id, URL, and path.
   - Write the manifest entry.
   - Clone with `./orchestrator/scripts/bootstrap.sh --only ID`.
   - Ask that repository's writing language once. Store it in `language.json` `repos`.
3. Give short tips on how to start developing in that first cloned repo.
4. **Optional:** offer to import skills, rules, or agents from another folder or git repository via skill [`import-toolkit`](../orchestrator/skills/import-toolkit/SKILL.md). The user may do this now or anytime later.

Set `"first_repo": true` after the first repo is cloned, or after the user declines to add a first repo now.

Later repositories keep the existing rule: ask that repo's writing language only when that repo is installed.

## Persist

```json
{
  "started": true,
  "tutorial": "done",
  "first_repo": true
}
```

| Key | Use |
|-----|-----|
| `started` | `true` after the user started the template and required configuration finished or was completed as far as the user allowed |
| `tutorial` | `pending` before start; `on` while the tutorial runs; `skipped` if the user skipped the tutorial; `done` if the tutorial finished |
| `first_repo` | `true` after the first repository was handled |

Do not delete [`init.json`](init.json).

## Tutorial skip

The tutorial runs only when the user starts with the tutorial.

- Skip one step: leave that step undone and continue.
- Skip the rest of the tutorial: set `tutorial` to `skipped` and still finish the required configuration that is not done yet.
- Skip the tutorial at the clone offer: set `tutorial` to `skipped` and run required configuration.

## Bootstrap

The bootstrap creates `init.json` if it is missing (`started: false`, `tutorial: pending`, `first_repo: false`).

The bootstrap does not ask start languages. The AI asks after the user starts the template.

Index: [`README.md`](README.md). Tutorial: [`TUTORIAL.md`](TUTORIAL.md). Root index: [`AGENTS.md`](../AGENTS.md).
