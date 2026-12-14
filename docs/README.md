# Agent hub — human setup guide

This file is for human readers. Files under `setting/` follow the template-file language in [`setting/LANGUAGE.md`](../setting/LANGUAGE.md) (default `en-US`).

## What this is

A template to orchestrate multiple child repositories from one AI workspace: routing in `setting/`, generic engine in `orchestrator/`, clones in `repos/`.

## After clone

```bash
git clone https://github.com/FernandoManoelAlmeida/development-orchestrator.git
cd development-orchestrator
./orchestrator/scripts/bootstrap.sh --host-only
```

1. Open the project in your IDE or agent CLI.
2. Run bootstrap **inside** that environment so detection works.
3. Start the template: say **Start template** or equivalent ([`setting/INIT.md`](../setting/INIT.md)).
4. Choose chat and template-file languages; then add the first child repository if you want.
5. Fill the instance per [`FILL-SETTING.md`](../FILL-SETTING.md).

## Optional checks

```bash
python3 orchestrator/scripts/harness/validate_setting.py
python3 orchestrator/scripts/harness/smoke_routing.py
```

After you fill `setting/`:

```bash
python3 orchestrator/scripts/harness/validate_setting.py --instance
```

## CI for a filled instance

The template ships a **minimal** [`.github/workflows/harness.yml`](../.github/workflows/harness.yml): bootstrap `--host-only`, unit tests, smoke, and `validate_setting` in template mode. That matches an empty skeleton (`setting/routing.json` without manifest children).

When your fork lists clones in `setting/repos.manifest.json` and children in `setting/routing.json`, GitHub Actions only checks out the hub. Child paths under `repos/` are gitignored, so smoke would miss `repos/<id>/AGENTS.md` unless you adapt the workflow.

**Engine behavior (already in `orchestrator/`):** on `GITHUB_ACTIONS`, bootstrap logs clone failures but does not fail the job; smoke **warns** (instead of failing) when a child's `AGENTS.md` path is missing.

**Recommended fork changes** to [`.github/workflows/harness.yml`](../.github/workflows/harness.yml):

```yaml
permissions:
  contents: read

# …
      - name: Bootstrap adapter and clone manifest children
        env:
          CURSOR_AGENT: "1"
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
        run: |
          git config --global url."https://x-access-token:${GITHUB_TOKEN}@github.com/".insteadOf "https://github.com/"
          python3 orchestrator/scripts/bootstrap.py --skip-pull
# …
      - name: Validate setting (instance)
        run: python3 orchestrator/scripts/harness/validate_setting.py --instance
```

Notes:

- `git config --global` runs on the CI runner only; it does not modify this repository's `.git/config`.
- `GITHUB_TOKEN` can clone **private** repositories owned by the same GitHub account as the hub, when `contents: read` is allowed.
- Pull requests from **forks** may not have access to private children; expect warnings or skipped clones unless you add a PAT or make those repos public.
- Keep the fill guide filename (`FILL-SETTING.md` or a localized name such as `PREENCHER-SETTING.md`); integration tests accept either.
- Reference implementation: the [ttrpg](https://github.com/FernandoManoelAlmeida/ttrpg) hub instance.

Do not replace the template workflow in the upstream template repo unless you intentionally turn this fork into a documented golden instance.

## Hosts and capabilities

Bootstrap detects the environment and writes [`setting/host.json`](../setting/host.json). See [`orchestrator/hosts/README.md`](../orchestrator/hosts/README.md).

## Importing a toolkit

Use skill **`import-toolkit`** when you want to copy skills, rules, or agents from another folder or git repository into `orchestrator/`. The source may ship a `toolkit.manifest.json` or rely on generic layout detection (hub, Cursor, Claude, flat `SKILL.md` trees).

```bash
python3 orchestrator/scripts/import_toolkit/import_toolkit.py --from /path/to/pack --dry-run
python3 orchestrator/scripts/import_toolkit/import_toolkit.py --from /path/to/pack
```

Imports append to [`setting/imports.json`](../setting/imports.json). Git clone cache: `.orchestrator/import-cache/` (gitignored).

## Expected initial state

- `setting/init.json` has `"started": false` until you start the template.
- Manifest and routing are empty until you configure the fork.
- Generated adapter paths and `setting/host.json` come from bootstrap (not in git).

## Examples

Reference snippets only — do not copy over `setting/` wholesale.

| Example | Purpose |
|---------|---------|
| [minimal-instance](examples/minimal-instance/README.md) | Sample manifest, routing, skill proxy, and SUBAGENTS ideas |

## More

Agent index: [`AGENTS.md`](../AGENTS.md). Root overview: [`README.md`](../README.md).

Python `__pycache__` dirs are gitignored; safe to delete locally if they appear after tests.