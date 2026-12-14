# Generic skills (portable)

These skills do not depend on the hub domain. They can be copied into another project.

| Slug | Role |
|------|------|
| `caveman` | Default short chat voice; Apache-2.0 upstream JuliusBrussee/caveman |
| `ultracave` | Maximum caveman compression (opt-in `/ultracave`) |
| `megacave` | Caveman in Classical Chinese (opt-in `/megacave`) |
| `asd-ste100` | Clear language ~80% ASD-STE100 (file prose only) |
| `no-ai-slop` | Edit or detect “AI slop” prose |

Chat vs files: chat → `caveman`; files → `asd-ste100`. `ultracave` and `megacave` are opt-in chat modes. `no-ai-slop` applies when the request is to edit or audit slop.

Discovery: `orchestrator/skills/generic/<slug>/SKILL.md`.
