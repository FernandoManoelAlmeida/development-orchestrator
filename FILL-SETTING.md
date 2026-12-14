# Fill `setting/` in a fork

This guide teaches how to fill the `setting/` folder of a new project. It does not describe a concrete domain.

After filling, the AI reads `setting/` first and configures the project from there. The rest of the hub stays generic: `AGENTS.md`, `orchestrator/`, this guide.

## What not to put outside `setting/` and `repos/`

Do not write in `AGENTS.md`, the root `README.md`, or `orchestrator/`:

- child repo lists and routing goals
- vault, apps, pipelines, or conventions of this project
- named git exceptions
- child skill proxies
- instance memory wings and landmarks
- domain-specific Task contracts

Those data live in `setting/`. Child content lives in `repos/`.

## Files to create

| File | What to declare |
|------|-----------------|
| [`setting/README.md`](setting/README.md) | First AI read. Bootstrap commands. What to do after clone. |
| [`setting/INIT.md`](setting/INIT.md) | Start the template after clone. Tutorial or skip. Required config. |
| [`setting/init.json`](setting/init.json) | `started`, `tutorial`, `first_repo`. Do not delete this file. |
| [`setting/TUTORIAL.md`](setting/TUTORIAL.md) | Tutorial steps. Each step can be skipped. |
| [`setting/LANGUAGE.md`](setting/LANGUAGE.md) | Ask chat and template languages after init starts. Ask each repo language at install. Default: `en-US`. |
| [`setting/language.json`](setting/language.json) | `chat`, `template`, `asked`, and `repos` map. Git template keeps `"asked": false`. Do not delete this file. |
| [`setting/repos.manifest.json`](setting/repos.manifest.json) | `id`, URL, path, and description of each clone in `repos/`. |
| [`setting/ROUTING.md`](setting/ROUTING.md) | Goal → repo → instruction table. Paths. Cross-repo flows. Child summary. |
| [`setting/GUARDRAILS.md`](setting/GUARDRAILS.md) | Instance prohibitions. Git exceptions in `repos/`. Conventions that must not mix. |
| [`setting/routing.json`](setting/routing.json) | `children`, `proxy_groups` (folders in `setting/skills/`), `hub_owned_repos`. Smoke and the hook read this JSON. |
| [`setting/MEMORY.md`](setting/MEMORY.md) | Instance wings, landmarks, and doors (skills). The generic map stays in `orchestrator/memory/MEMORY.md`. |
| [`setting/skills/`](setting/skills/) | One proxy group per child or family. Each proxy points to the canonical skill in `repos/...`. |
| [`setting/SUBAGENTS.md`](setting/SUBAGENTS.md) | Task contracts of this instance, if any. The template has no subagent skill. |
| [`setting/imports.json`](setting/imports.json) | Optional log of toolkit imports (skill `import-toolkit`). Skeleton ships with `sources: []`. |

Do not fill `setting/host.json` by hand. The bootstrap generates that file.

To pull in external skills, rules, or agents anytime, use skill [`import-toolkit`](orchestrator/skills/import-toolkit/SKILL.md) (not a fill-step requirement).

## Schema versions

Setting JSON files use optional top-level `"schemaVersion": 1` (`init.json`, `language.json`, `routing.json`, `repos.manifest.json`). The manifest keeps `repos` as an array alongside `schemaVersion`. Bootstrap stamps version `1` when it writes `init.json` and `language.json`. Older forks without `schemaVersion` still work; validators and bootstrap treat missing version as legacy. If `schemaVersion` is newer than the hub supports, bootstrap prints a warning.

## Steps

1. Copy this hub into the new project folder.
2. After clone, tell the user how to start. Wait until they start the template. Then ask chat and template languages. Default for each: `en-US`. Store them in `setting/language.json`. Rule: `setting/INIT.md` and `setting/LANGUAGE.md`. When a repository is installed, ask that repository's writing language.
3. Write `setting/README.md` with the project name, the clone command, and the steps after bootstrap.
4. Fill `setting/repos.manifest.json` with the children to clone. Content already versioned in the parent stays out of the manifest and goes in `hub_owned_repos`.
5. Write `setting/ROUTING.md` with the routing table and the instance operating rules.
6. Write `setting/GUARDRAILS.md` with what the AI must not do without a request.
7. Create `setting/skills/<group>/` with thin proxies. Canonical path from the hub root (`repos/...`). No `../`.
8. Fill `setting/routing.json` with the same children and groups.
9. Write `setting/MEMORY.md` with wings and landmarks.
10. If the domain has offload, write `setting/SUBAGENTS.md`.
11. Keep `AGENTS.md` as an index. It only points to `setting/` and `orchestrator/`.

## See also

- Minimal filled-instance samples (reference only, not a copy-paste of `setting/`): [`docs/examples/minimal-instance/README.md`](docs/examples/minimal-instance/README.md)
- Cross-check JSON after editing: `python3 orchestrator/scripts/harness/validate_setting.py --instance`

## After filling

Run bootstrap from the root:

```bash
python3 orchestrator/scripts/bootstrap.py
```

Host adapter only:

```bash
python3 orchestrator/scripts/bootstrap.py --host-only
```

Check the harness:

```bash
python3 orchestrator/scripts/harness/smoke_routing.py
python3 orchestrator/scripts/harness/validate_setting.py --instance
```

The clone does not ship a host adapter. Bootstrap reads `setting/README.md`, detects the IDE and the AI, creates adapter links to `orchestrator/` and `setting/skills/`, writes `setting/host.json`, and clones children from the manifest. Git ignores the generated adapter.

## CI (GitHub Actions)

The default workflow validates the **skeleton** hub only (`bootstrap --host-only`, smoke without clones). After this instance has a non-empty manifest and `routing.json` children, extend `.github/workflows/harness.yml` so CI can clone children and run `validate_setting.py --instance`. Full steps, token setup, and limitations: [docs/README.md — CI for a filled instance](docs/README.md#ci-for-a-filled-instance).

## Minimum checklist

- [ ] `setting/init.json` has `"started": true` after the user started the template
- [ ] `setting/language.json` has `chat`, `template`, `"asked": true` after init, and a `repos` map filled per installed repository
- [ ] `setting/README.md` explains the first read and bootstrap
- [ ] `setting/repos.manifest.json` lists the clones
- [ ] `setting/ROUTING.md` says where to go
- [ ] `setting/GUARDRAILS.md` lists this instance's prohibitions
- [ ] `setting/routing.json` matches children and proxies
- [ ] `setting/MEMORY.md` maps the wings
- [ ] `setting/skills/` points to canonical skills that bootstrap will clone
- [ ] `AGENTS.md` and `orchestrator/` do not cite this fork's domain
- [ ] bootstrap and smoke pass
- [ ] (optional) CI workflow updated for a filled instance — see [docs/README.md](docs/README.md#ci-for-a-filled-instance)
