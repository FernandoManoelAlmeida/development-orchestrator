# Agent hub — template

Generic template to orchestrate a project with child repos, skills, harness, and bootstrap.

The AI first reads [`setting/README.md`](setting/README.md). The instance (repos, routing, conventions) lives only in `setting/`. Outside `repos/` and `setting/`, files are generic.

How to fill `setting/` in a fork: [`FILL-SETTING.md`](FILL-SETTING.md).

Agents: [`AGENTS.md`](AGENTS.md).

## Setup

```bash
git clone https://github.com/FernandoManoelAlmeida/development-orquestrator.git
cd development-orquestrator
./orchestrator/scripts/bootstrap.sh
```

The bootstrap reads `setting/`, detects the IDE and the AI, creates the host adapter, and clones child repos from the manifest.

After clone, the agent tells you how to start. Say `Iniciar template` (or the equivalent in your language) to start with the tutorial. You can skip the tutorial and still run the required setup. Languages and the first repo wait until that start. Defaults: `en-US`. Rules: [`setting/INIT.md`](setting/INIT.md) and [`setting/LANGUAGE.md`](setting/LANGUAGE.md).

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

Instance catalog and instructions: [`setting/README.md`](setting/README.md) · [`setting/repos.manifest.json`](setting/repos.manifest.json).

Scripts: [`orchestrator/scripts/README.md`](orchestrator/scripts/README.md).
