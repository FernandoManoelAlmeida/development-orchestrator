# Proxy skill example

Create a file such as `setting/skills/demo-api/deploy/SKILL.md` with content like:

```markdown
---
name: demo-api-deploy
description: Deploy demo-api (canonical skill lives in the child repo).
---

# demo-api deploy (proxy)

Canonical skill: [`repos/demo-api/skills/deploy/SKILL.md`](repos/demo-api/skills/deploy/SKILL.md)

Read and follow the canonical file after bootstrap clones `demo-api`.
```

Rules:

- Path starts from the hub root (`repos/...`). No `../`.
- Re-run `bootstrap --host-only` after adding proxies so the IDE adapter picks up `setting/skills/`.