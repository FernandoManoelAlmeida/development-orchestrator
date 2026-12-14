# Memory — generic hub map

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
