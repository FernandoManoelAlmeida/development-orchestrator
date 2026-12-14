# Agent hub — template

Generic template to orchestrate a project with child repos, skills, harness, and bootstrap.

The AI first reads [`setting/README.md`](setting/README.md). The instance (repos, routing, conventions) lives only in `setting/`. Outside `repos/` and `setting/`, files are generic.

How to fill `setting/` in a fork: [`FILL-SETTING.md`](FILL-SETTING.md).

Agents: [`AGENTS.md`](AGENTS.md).

## Setup

```bash
git clone https://github.com/FernandoManoelAlmeida/development-orquestrator.git
cd development-orquestrator
./orchestrator/scripts/bootstrap.sh --host-only
```

The clone does not include a host adapter. Run bootstrap after clone. Use `--host-only` to create the adapter without cloning children.

Bootstrap reads `setting/`, detects the IDE and the AI, creates only that host's adapter, and clones child repos from the manifest.

Cursor is the complete adapter: skills, rules, memory, harness, and hooks. Claude gets a stub and skill links. Gemini gets a stub. Trae gets a stub and a rule link. Those hosts are not equivalent to Cursor.

After clone, the agent tells you how to start. Start rule: [`setting/INIT.md`](setting/INIT.md). Languages: [`setting/LANGUAGE.md`](setting/LANGUAGE.md). Defaults: `en-US`.

## Structure

```
.
├── AGENTS.md                 # generic index
├── FILL-SETTING.md           # how to fill setting/
├── README.md
├── LICENSE
├── setting/                  # project instance (skeleton until filled)
├── orchestrator/             # generic orchestrator
│   ├── agents/
│   ├── memory/
│   ├── rules/
│   ├── scripts/
│   └── skills/
└── repos/                    # children; catalog in setting/repos.manifest.json
```

Host adapters (`.cursor/`, `.claude/`, `.gemini/`, `.trae/`) are local. Git ignores them.

Instance catalog and instructions: [`setting/README.md`](setting/README.md) · [`setting/repos.manifest.json`](setting/repos.manifest.json).

Scripts: [`orchestrator/scripts/README.md`](orchestrator/scripts/README.md).
