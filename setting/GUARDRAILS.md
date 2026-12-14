# Guardrails of this instance

Read after [`README.md`](README.md) and [`ROUTING.md`](ROUTING.md).

## Do not do without an explicit request

- Commit clones in `repos/` on the parent, except exceptions declared below.
- Duplicate a child's rules in root `AGENTS.md`. Delegate to the child's AGENTS.
- Apply one area's conventions to another.
- Change `.git/config` or force push.
- Create a permanent script in `orchestrator/scripts/` without AskQuestion.
- Leave temporary artifacts in `/tmp` after an approved batch or at close.

## Git on the parent

Do not commit paths under `repos/` except the names in `hub_owned_repos` of [`routing.json`](routing.json).

While that list is empty, the hook treats every clone in [`repos.manifest.json`](repos.manifest.json) as forbidden in the parent git.

## Conventions

Declare here the areas whose conventions must not mix.
