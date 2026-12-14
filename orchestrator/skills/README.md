# Orchestrator skills

## Layout

| Folder | Contents |
|--------|----------|
| `generic/` | Portable skills in `generic/<slug>/` (Apache-2.0 / opt-in where noted) |
| `sync-repos/` | Multi-repo pull, commit, and push |
| `import-toolkit/` | Import skills, rules, and agents from an external path or git repo |
| [`setting/skills/`](../../setting/skills/) | Child proxies of this instance |

## Generic

| Skill | Path | When |
|-------|------|------|
| `caveman` | [`generic/caveman/SKILL.md`](generic/caveman/SKILL.md) | Default short chat voice |
| `ultracave` | [`generic/ultracave/SKILL.md`](generic/ultracave/SKILL.md) | Maximum compression (opt-in) |
| `megacave` | [`generic/megacave/SKILL.md`](generic/megacave/SKILL.md) | Classical Chinese register (opt-in) |
| `asd-ste100` | [`generic/asd-ste100/SKILL.md`](generic/asd-ste100/SKILL.md) | File prose |
| `no-ai-slop` | [`generic/no-ai-slop/SKILL.md`](generic/no-ai-slop/SKILL.md) | Edit or detect slop |

## Sync

| Skill | When |
|-------|------|
| `sync-repos` | Request to sync, commit, or push the hub and the clones |

## Import

| Skill | When |
|-------|------|
| `import-toolkit` | Import external skills, rules, or agents from a folder or git URL |

## Discovery

1. Generic and sync skills: `orchestrator/skills/`.
2. Instance proxies: `setting/skills/`.
3. IDE adapter: host skills folder with links to those two places.
4. Instance routing: `setting/ROUTING.md`. Index: `AGENTS.md`.
5. Smoke: `python3 orchestrator/scripts/harness/smoke_routing.py`.

Do not copy the canonical body into the IDE folder.

New domain skill: proxy in `setting/skills/` and canonical skill in the child repo. Extra generic skill: only if the fork declares it portable.
