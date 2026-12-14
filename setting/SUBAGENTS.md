# Subagents of this instance

The template has no generic subagent skill. This file declares this instance's contracts and templates, if any.

## Extra contracts

| Slug | Default floor | Upgrade if | Parent skill |
|------|---------------|------------|--------------|
| `sync-repos` | 1 | Complex git conflicts → 2–3 | `sync-repos` |
| (fill in if the domain has its own offload) | | | |

## Templates

The parent fills placeholders. The worker reads the parent skill. Do not ask the user. Do not advance a batch.

While there are no domain contracts, the parent does the work without a domain Task.
