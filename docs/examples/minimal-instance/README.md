# Minimal instance example (reference only)

This folder is **not** copied into `setting/`. It shows how a filled fork might look after you start the template and follow [FILL-SETTING.md](../../../FILL-SETTING.md).

## How to use

1. Start the template ([setting/INIT.md](../../../setting/INIT.md)).
2. Copy **snippets** from the sample files below into the matching paths under `setting/`.
3. Adjust ids, URLs, and paths for your project.
4. Run `python3 orchestrator/scripts/harness/validate_setting.py --instance` after you fill `setting/`.

Do not replace the whole `setting/` folder with this example.

## Sample files

| File | Paste into |
|------|------------|
| [repos.manifest.sample.json](repos.manifest.sample.json) | `setting/repos.manifest.json` (merge or replace `repos` array) |
| [routing.sample.json](routing.sample.json) | `setting/routing.json` |
| [skills-proxy.sample.md](skills-proxy.sample.md) | New file under `setting/skills/<group>/<name>/SKILL.md` |
| [SUBAGENTS.sample.md](SUBAGENTS.sample.md) | Inspiration for `setting/SUBAGENTS.md` |

## Optional reference repository

You may keep a **sibling repository** (for example `development-orquestrator-instance-demo`) with one real child clone and a filled `setting/`. That repo is optional; this template does not clone it in CI.

Bootstrap after editing manifest:

```bash
./orchestrator/scripts/bootstrap.sh --only demo-api
python3 orchestrator/scripts/bootstrap.py --host-only
```

## Validation

```bash
python3 orchestrator/scripts/harness/validate_setting.py --instance
python3 orchestrator/scripts/harness/smoke_routing.py
```