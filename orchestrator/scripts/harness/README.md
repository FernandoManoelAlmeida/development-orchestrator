# Hub harness

Harness verification tools. They are not content CLIs.

| File | Role |
|------|------|
| [`routing.fixture.json`](routing.fixture.json) | Generic smoke: hub skills, minimum presence, host |
| [`setting/routing.json`](../../../setting/routing.json) | Children and proxy groups of this instance. Smoke merges the two |
| [`session_start.py`](session_start.py) | Canonical start hook. The host adapter points to this file |
| [`before_shell.py`](before_shell.py) | Canonical shell hook. Forbidden clones come from `setting/repos.manifest.json`; exceptions from `setting/routing.json` |
| [`smoke_routing.py`](smoke_routing.py) | Validates the host adapter in `setting/host.json`, skills folder with links, rules, hooks, child AGENTS, and proxies |
| [`validate_setting.py`](validate_setting.py) | Cross-checks `setting/*.json` (manifest, routing, language, init). Default: template mode |

```bash
# cwd = hub root
python3 -m unittest discover -s orchestrator/scripts/harness -p 'test_*.py'
python3 orchestrator/scripts/harness/smoke_routing.py
python3 orchestrator/scripts/harness/validate_setting.py
python3 orchestrator/scripts/harness/validate_setting.py --instance
```

Exit `0` = OK. Exit `1` = error (broken proxy, missing AGENTS, adapter without links, foreign adapter with content). `WARN` = missing clone, proxy without hint, empty foreign adapter folder, init not started, or start languages not asked. Alone a WARN does not fail.

Smoke warns on non-empty foreign adapter folders; hosts may leave empty paths listed in registry `sandbox_keep_empty`.

`before_shell.py` asks before `git push --force`, `-f`, `--force-with-lease`, and a `+` refspec. Force push runs only if the user allows it. The hook also matches `git.exe`, a path such as `/usr/bin/git`, and the prefixes `command` and `builtin`. The hook does not parse `python3 -c` or other interpreters. Cursor runs this hook with `failClosed: true`. If the hook process crashes, times out, or prints no JSON, Cursor denies the command. If stdin JSON is invalid, empty, or not an object, or if `evaluate` raises, the hook itself returns `deny` and exits `2`. `session_start.py` stays fail-open. That hook only injects context.

The clone has no host adapter. Run `python3 orchestrator/scripts/bootstrap.py --host-only` before smoke if `setting/host.json` is missing.

Optional instance overlay (expects WARN for missing clones):

```bash
python3 orchestrator/scripts/harness/smoke_routing.py \
  --overlay docs/examples/minimal-instance/routing.sample.json
```

CI (`workflow_dispatch`) runs `validate_setting.py --instance` only — see [`.github/workflows/harness.yml`](../../../.github/workflows/harness.yml).

Enforcement hooks: canonical files in this folder. The host adapter uses links. Index: [`AGENTS.md`](../../../AGENTS.md). Instance: [`setting/README.md`](../../../setting/README.md).
