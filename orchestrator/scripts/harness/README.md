# Hub harness

Harness verification tools. They are not content CLIs.

| File | Role |
|------|------|
| [`routing.fixture.json`](routing.fixture.json) | Generic smoke: hub skills, minimum presence, host |
| [`setting/routing.json`](../../../setting/routing.json) | Children and proxy groups of this instance. Smoke merges the two |
| [`session_start.py`](session_start.py) | Canonical start hook. The host adapter points to this file |
| [`before_shell.py`](before_shell.py) | Canonical shell hook. Forbidden clones come from `setting/repos.manifest.json`; exceptions from `setting/routing.json` |
| [`smoke_routing.py`](smoke_routing.py) | Validates the host adapter in `setting/host.json`, skills folder with links, rules, hooks, child AGENTS, and proxies |

```bash
# cwd = hub root
python3 orchestrator/scripts/harness/smoke_routing.py
```

Exit `0` = OK. Exit `1` = error (broken proxy, missing AGENTS, adapter without links). `WARN` = missing clone or proxy without hint. Alone it does not fail.

Enforcement hooks: canonical files in this folder. The host adapter uses links. Index: [`AGENTS.md`](../../../AGENTS.md). Instance: [`setting/README.md`](../../../setting/README.md).
