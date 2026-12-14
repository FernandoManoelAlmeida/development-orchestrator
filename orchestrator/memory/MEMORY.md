# Memory — generic hub map

Hub working memory for agents. It lives in hub files. Do not use agent stores as the source.

| File | Role |
|------|------|
| [`MEMORY.md`](MEMORY.md) | Generic map: hub wing, ritual, doors |
| [`setting/MEMORY.md`](../../setting/MEMORY.md) | Wings and landmarks of this instance |
| [`HANDOFF.md`](HANDOFF.md) | Live state between chats (room, hot files, next step) |
| [`HANDOFF.template.md`](HANDOFF.template.md) | Permanent template. Do not delete. |

- [`AGENTS.md`](../../AGENTS.md) — generic index.
- [`setting/ROUTING.md`](../../setting/ROUTING.md) — where to go.
- `MEMORY.md` and `setting/MEMORY.md` — what lives in each room and how to enter/leave.
- `HANDOFF.md` — where the session stopped.

Atrium: [`AGENTS.md`](../../AGENTS.md). Instance: [`setting/README.md`](../../setting/README.md). Language: [`setting/LANGUAGE.md`](../../setting/LANGUAGE.md). Instance wings: [`setting/MEMORY.md`](../../setting/MEMORY.md).

Ritual and handoff: this folder. Live state: [`HANDOFF.md`](HANDOFF.md). Single handoff source = hub.

Recovery protocol: intent → routing in `setting/` → skill → landmark → `HANDOFF.md` / room `PROGRESS` → only then act.

Task contracts of this instance: [`setting/SUBAGENTS.md`](../../setting/SUBAGENTS.md).

## Hub wing

| Field | Path |
|-------|------|
| Landmark | [`AGENTS.md`](../../AGENTS.md) |
| Setting | [`setting/README.md`](../../setting/README.md) |
| Scripts | [`orchestrator/scripts/README.md`](../scripts/README.md) |
| Skills catalog | [`orchestrator/skills/README.md`](../skills/README.md) |
| Harness | [`orchestrator/scripts/harness/`](../scripts/harness/) |
| Memory | this folder |

Skill doors: `caveman`, `ultracave`, `megacave`, `asd-ste100`, `no-ai-slop`, `sync-repos`.

Child wings of this instance are in `setting/MEMORY.md`. Do not duplicate that map here.
