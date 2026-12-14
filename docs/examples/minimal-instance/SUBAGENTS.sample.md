# SUBAGENTS — example contracts (copy ideas into setting/SUBAGENTS.md)

The template does not ship domain subagents. Declare contracts here when this instance needs Task-style offload.

## Example: demo-api-investigator

| Field | Value |
|-------|--------|
| When | User asks to locate code only in `demo-api` |
| Repo | `repos/demo-api` |
| Output | Path:line citations only; no drive-by edits |
| Parent gates | Commit, push, and cross-repo changes stay with the hub agent |

## Example: cross-repo-smoke

| Field | Value |
|-------|--------|
| When | Validate hub + all manifest ids after routing changes |
| Commands | `validate_setting.py --instance`, `smoke_routing.py` |
| Stop condition | Exit 0 on both; report WARN lines without hiding FAIL |