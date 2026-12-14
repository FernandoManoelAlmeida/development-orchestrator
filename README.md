# Agent hub — template

Generic template to orchestrate child repositories from one workspace: instance config in [`setting/`](setting/), shared engine in [`orchestrator/`](orchestrator/), clones in [`repos/`](repos/).

| Audience | Start here |
|----------|------------|
| Humans | [`docs/README.md`](docs/README.md) |
| Agents | [`AGENTS.md`](AGENTS.md) → [`setting/README.md`](setting/README.md) |
| New fork | [`FILL-SETTING.md`](FILL-SETTING.md) |

Host adapters: [`orchestrator/hosts/README.md`](orchestrator/hosts/README.md). Example snippets: [`docs/examples/minimal-instance/README.md`](docs/examples/minimal-instance/README.md).

## Layout

```
.
├── AGENTS.md
├── FILL-SETTING.md
├── docs/                 # human guides and examples
├── setting/              # instance (skeleton until filled)
├── orchestrator/         # generic orchestrator
└── repos/                # child clones (gitignored)
```

Generated locally (not in git): host adapter paths per `setting/host.json`, plus [`setting/host.json`](setting/host.json) itself.

Scripts: [`orchestrator/scripts/README.md`](orchestrator/scripts/README.md).