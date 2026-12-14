#!/usr/bin/env bash
# Bootstrap of hub child repos. Reads setting/ first.
# Usage: ./orchestrator/scripts/bootstrap.sh [--only ID] [--skip-pull]

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$SCRIPT_DIR"
while [[ "$ROOT" != "/" && ! -f "$ROOT/AGENTS.md" ]]; do
  ROOT="$(dirname "$ROOT")"
done
MANIFEST="${ROOT}/setting/repos.manifest.json"
ONLY=""
SKIP_PULL=0
HOST_ONLY=0
LANGUAGE=""
LANGUAGE_CHAT=""
LANGUAGE_TEMPLATE=""
LANGUAGE_REPO_SPECS=""

usage() {
  cat <<EOF
Usage: $(basename "$0") [--only REPO_ID] [--skip-pull] [--language CODE]
       [--language-chat CODE] [--language-template CODE] [--language-repo ID=CODE]

  --only ID                 Clone/update only the repo with the manifest id
  --skip-pull               Clone what is missing only; do not git pull existing clones
  --host-only               Detect IDE/AI and apply the adapter only; do not clone
  --language CODE           Set chat and template languages to CODE
  --language-chat CODE      Set the chat language
  --language-template CODE  Set the template-file language
  --language-repo ID=CODE   Store the writing language of repository ID (repeatable)
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --only)
      ONLY="${2:-}"
      [[ -n "$ONLY" ]] || { echo "Error: --only requires an id." >&2; exit 1; }
      shift 2
      ;;
    --skip-pull)
      SKIP_PULL=1
      shift
      ;;
    --host-only)
      HOST_ONLY=1
      shift
      ;;
    --language)
      LANGUAGE="${2:-}"
      [[ -n "$LANGUAGE" ]] || { echo "Error: --language requires a code." >&2; exit 1; }
      shift 2
      ;;
    --language-chat)
      LANGUAGE_CHAT="${2:-}"
      [[ -n "$LANGUAGE_CHAT" ]] || { echo "Error: --language-chat requires a code." >&2; exit 1; }
      shift 2
      ;;
    --language-template)
      LANGUAGE_TEMPLATE="${2:-}"
      [[ -n "$LANGUAGE_TEMPLATE" ]] || { echo "Error: --language-template requires a code." >&2; exit 1; }
      shift 2
      ;;
    --language-repo)
      spec="${2:-}"
      [[ "$spec" == *=* && -n "${spec%%=*}" && -n "${spec#*=}" ]] || {
        echo "Error: --language-repo requires ID=CODE." >&2
        exit 1
      }
      LANGUAGE_REPO_SPECS="${LANGUAGE_REPO_SPECS:+$LANGUAGE_REPO_SPECS }$spec"
      shift 2
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      usage
      exit 1
      ;;
  esac
done

SETTING_README="${ROOT}/setting/README.md"
if [[ ! -f "$SETTING_README" ]]; then
  echo "Error: install instructions missing: $SETTING_README" >&2
  exit 1
fi
if [[ ! -f "$MANIFEST" ]]; then
  echo "Error: manifest not found: $MANIFEST" >&2
  exit 1
fi

echo "=== Setting (first read) ==="
echo "  Instructions: setting/README.md"
echo "  Build from: orchestrator/"

echo "=== Language ==="
python3 - "$ROOT" "$LANGUAGE" "$LANGUAGE_CHAT" "$LANGUAGE_TEMPLATE" <<'PY'
import json, os, sys
from pathlib import Path

root = Path(sys.argv[1])
forced_all = (sys.argv[2] or "").strip()
forced_chat = (sys.argv[3] or "").strip()
forced_template = (sys.argv[4] or "").strip()
path = root / "setting" / "language.json"
DEFAULT = "en-US"

def repos_map(data):
    raw = data.get("repos") if isinstance(data, dict) else None
    if isinstance(raw, dict):
        return {str(k): str(v).strip() or DEFAULT for k, v in raw.items() if str(k).strip()}
    return {}

def normalize(data):
    fallback = DEFAULT
    asked = False
    chat = DEFAULT
    template = DEFAULT
    if isinstance(data, dict):
        fallback = str(data.get("primary") or "").strip() or DEFAULT
        chat = str(data.get("chat") or fallback).strip() or DEFAULT
        template = str(data.get("template") or fallback).strip() or DEFAULT
        asked = bool(data.get("asked"))
    return {"chat": chat, "template": template, "asked": asked, "repos": repos_map(data if isinstance(data, dict) else {})}

def load():
    if not path.is_file():
        return normalize({})
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return normalize({})
    return normalize(data)

def save(data):
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "chat": data["chat"],
        "template": data["template"],
        "asked": bool(data.get("asked")),
        "repos": data.get("repos") or {},
    }
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

def summary(data, suffix=""):
    extra = f" {suffix}" if suffix else ""
    asked = "true" if data.get("asked") else "false"
    print(f"  chat={data['chat']} template={data['template']} asked={asked}{extra}")

data = load()
if forced_all:
    data["chat"] = forced_all
    data["template"] = forced_all
    data["asked"] = True
    save(data)
    summary(data, "(--language)")
    raise SystemExit(0)

changed = False
if forced_chat:
    data["chat"] = forced_chat
    changed = True
if forced_template:
    data["template"] = forced_template
    changed = True
if changed:
    if forced_chat and forced_template:
        data["asked"] = True
    save(data)
    summary(data, "(flags)")
    if not data.get("asked"):
        print("  Ask the remaining start language questions. Default: en-US.")
    raise SystemExit(0)

save(data)
summary(data)
if not data.get("asked"):
    print("  Start languages wait until the user starts the template. Default: en-US.")
    print("  Say Iniciar template, or the equivalent in your language.")
PY

python3 - "$ROOT" <<'PY'
import json
from pathlib import Path
import sys

root = Path(sys.argv[1])
path = root / "setting" / "init.json"
default = {"started": False, "tutorial": "pending", "first_repo": False}
data = dict(default)
if path.is_file():
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            data["started"] = bool(loaded.get("started"))
            tutorial = str(loaded.get("tutorial") or "pending").strip() or "pending"
            data["tutorial"] = tutorial if tutorial in {"pending", "on", "skipped", "done"} else "pending"
            data["first_repo"] = bool(loaded.get("first_repo"))
    except (json.JSONDecodeError, OSError):
        data = dict(default)
path.parent.mkdir(parents=True, exist_ok=True)
path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
print(f"  init started={str(data['started']).lower()} tutorial={data['tutorial']} first_repo={str(data['first_repo']).lower()}")
if not data["started"]:
    print("  Template init has not started. Tell the user how to start.")
PY

echo "=== Environment (IDE / AI) ==="
python3 - "$ROOT" <<'PY'
import json, os, shutil, sys
from datetime import date
from pathlib import Path

root = Path(sys.argv[1])
env = os.environ

def detect():
    ide = "unknown"
    ai = "unknown"
    if env.get("CURSOR_AGENT") or env.get("CURSOR_WORKSPACE_LABEL") or env.get("CURSOR_SANDBOX") or "cursor" in env.get("CHROME_DESKTOP", "").lower() or env.get("CURSOR_LAYOUT"):
        ide, ai = "cursor", "cursor-agent" if env.get("CURSOR_AGENT") else "cursor"
    elif env.get("CLAUDECODE") or env.get("CLAUDE_CODE") or env.get("CLAUDE_AGENT"):
        ide, ai = "claude", "claude"
    elif env.get("GEMINI_CLI") or env.get("GEMINI_CLI_HOME") or (
        env.get("TERM_PROGRAM", "").lower() == "gemini"
    ):
        ide, ai = "gemini", "gemini"
    elif env.get("TRAE") or "trae" in env.get("TERM_PROGRAM", "").lower():
        ide, ai = "trae", "trae"
    elif env.get("TERM_PROGRAM", "").lower() in {"vscode", "code"}:
        ide, ai = "vscode", env.get("TERM_PROGRAM", "vscode")
    return ide, ai

HOSTS = {
    "cursor": {
        "keep": [".cursor"],
        "remove": ["CLAUDE.md", "GEMINI.md", "TRAE.md", ".claude", ".gemini", ".trae"],
        "stubs": [],
        "hooks": [".cursor/hooks.json", ".cursor/hooks/session_start.py", ".cursor/hooks/before_shell.py"],
    },
    "claude": {
        "keep": ["CLAUDE.md", ".claude"],
        "remove": ["GEMINI.md", "TRAE.md", ".cursor", ".gemini", ".trae"],
        "stubs": ["CLAUDE.md"],
        "hooks": [],
    },
    "gemini": {
        "keep": ["GEMINI.md", ".gemini"],
        "remove": ["CLAUDE.md", "TRAE.md", ".cursor", ".claude", ".trae"],
        "stubs": ["GEMINI.md"],
        "hooks": [],
    },
    "trae": {
        "keep": ["TRAE.md", ".trae"],
        "remove": ["CLAUDE.md", "GEMINI.md", ".cursor", ".claude", ".gemini"],
        "stubs": ["TRAE.md"],
        "hooks": [],
    },
    "vscode": {
        "keep": [],
        "remove": ["CLAUDE.md", "GEMINI.md", "TRAE.md", ".cursor", ".claude", ".gemini", ".trae"],
        "stubs": [],
        "hooks": [],
    },
    "unknown": {
        "keep": [],
        "remove": [],
        "stubs": [],
        "hooks": [],
    },
}

def ensure_dir_link(link: Path, target: Path) -> None:
    if link.is_symlink() and link.resolve() == target.resolve():
        return
    if link.is_symlink() or link.is_file():
        link.unlink()
    elif link.is_dir():
        shutil.rmtree(link)
    link.symlink_to(os.path.relpath(target, link.parent))


def ensure_file_link(link: Path, target: Path) -> None:
    if link.is_symlink() and link.resolve() == target.resolve():
        return
    if link.is_symlink() or link.is_file():
        link.unlink()
    elif link.is_dir():
        shutil.rmtree(link)
    link.parent.mkdir(parents=True, exist_ok=True)
    link.symlink_to(os.path.relpath(target, link.parent))


def ensure_skill_adapter(adapter: Path, root: Path) -> None:
    if adapter.is_symlink() or adapter.is_file():
        adapter.unlink()
    adapter.mkdir(parents=True, exist_ok=True)
    wanted: dict[str, Path] = {}
    hub_skills = root / "orchestrator" / "skills"
    instance_skills = root / "setting" / "skills"
    if hub_skills.is_dir():
        for item in hub_skills.iterdir():
            if item.name.startswith("."):
                continue
            wanted[item.name] = item
    if instance_skills.is_dir():
        for item in instance_skills.iterdir():
            if item.name.startswith(".") or item.name == "README.md":
                continue
            if item.name in wanted:
                continue
            wanted[item.name] = item
    for child in list(adapter.iterdir()):
        if child.name not in wanted:
            if child.is_symlink() or child.is_file():
                child.unlink()
            elif child.is_dir():
                shutil.rmtree(child)
    for name, target in wanted.items():
        dst = adapter / name
        if target.is_dir():
            ensure_dir_link(dst, target)
        else:
            ensure_file_link(dst, target)


def write_rule_ref(adapter_rules: Path, canonical: Path, filename: str) -> None:
    if adapter_rules.is_symlink() or adapter_rules.is_file():
        adapter_rules.unlink()
    adapter_rules.mkdir(parents=True, exist_ok=True)
    dst = adapter_rules / filename
    if dst.is_symlink() or dst.exists():
        if dst.is_symlink() and dst.resolve() == canonical.resolve():
            return
        if dst.is_dir() and not dst.is_symlink():
            shutil.rmtree(dst)
        else:
            dst.unlink()
    dst.symlink_to(os.path.relpath(canonical, adapter_rules))


def ensure_cursor(root: Path) -> None:
    cursor = root / ".cursor"
    cursor.mkdir(exist_ok=True)
    harness = root / "orchestrator" / "scripts" / "harness"
    ensure_dir_link(cursor / "memory", root / "orchestrator" / "memory")
    ensure_dir_link(cursor / "harness", harness)
    ensure_skill_adapter(cursor / "skills", root)
    write_rule_ref(
        cursor / "rules",
        root / "orchestrator" / "rules" / "hub-orchestrator.mdc",
        "hub-orchestrator.mdc",
    )
    hooks_dir = cursor / "hooks"
    if hooks_dir.is_symlink():
        hooks_dir.unlink()
    hooks_dir.mkdir(exist_ok=True)
    ensure_file_link(hooks_dir / "session_start.py", harness / "session_start.py")
    ensure_file_link(hooks_dir / "before_shell.py", harness / "before_shell.py")
    hooks_json = cursor / "hooks.json"
    if not hooks_json.is_file():
        hooks_json.write_text(
            json.dumps(
                {
                    "version": 1,
                    "hooks": {
                        "sessionStart": [{"command": "python3 .cursor/hooks/session_start.py"}],
                        "beforeShellExecution": [
                            {"command": "python3 .cursor/hooks/before_shell.py", "failClosed": False}
                        ],
                    },
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

def ensure_stub(path: Path, body: str) -> None:
    if not path.is_file():
        path.write_text(body, encoding="utf-8")

def remove_path(path: Path) -> bool:
    if not path.exists() and not path.is_symlink():
        return True
    try:
        if path.is_symlink() or path.is_file():
            path.unlink()
            return True
        shutil.rmtree(path)
        return True
    except OSError as exc:
        print(f"  Warning: did not remove {path.name}: {exc}")
        return False

ide, ai = detect()
spec = HOSTS.get(ide, HOSTS["unknown"])
print(f"  IDE: {ide}")
print(f"  AI:  {ai}")

if ide == "cursor":
    ensure_cursor(root)
elif ide == "claude":
    ensure_stub(root / "CLAUDE.md", "@AGENTS.md\n")
    claude = root / ".claude"
    claude.mkdir(exist_ok=True)
    ensure_skill_adapter(claude / "skills", root)
elif ide == "gemini":
    ensure_stub(
        root / "GEMINI.md",
        "# Project instructions\n\nRead and follow the file [AGENTS.md](./AGENTS.md) at the root of this repository.\n\nDo not duplicate rules here — AGENTS.md is the single source.\n",
    )
    (root / ".gemini").mkdir(exist_ok=True)
elif ide == "trae":
    ensure_stub(
        root / "TRAE.md",
        "# Project instructions — Trae AI\n\nRead and follow the file [AGENTS.md](./AGENTS.md) at the root of this repository.\n\nDo not duplicate rules here — AGENTS.md is the single source.\n",
    )
    write_rule_ref(
        root / ".trae" / "rules",
        root / "orchestrator" / "rules" / "hub-orchestrator.mdc",
        "hub-orchestrator.md",
    )

removed = []
if ide != "unknown":
    for rel in spec["remove"]:
        p = root / rel
        if p.exists() or p.is_symlink():
            if remove_path(p):
                removed.append(rel)

host = {
    "ide": ide,
    "ai": ai,
    "adapter": spec["keep"],
    "stubs": spec["stubs"],
    "hooks": spec["hooks"],
    "skill_refs": {
        "cursor": ".cursor/skills",
        "claude": ".claude/skills",
    }.get(ide, ""),
    "rule_refs": {
        "cursor": ".cursor/rules/hub-orchestrator.mdc",
        "trae": ".trae/rules/hub-orchestrator.md",
    }.get(ide, ""),
    "removed": removed,
    "updated": date.today().isoformat(),
}
setting = root / "setting"
setting.mkdir(exist_ok=True)
(setting / "host.json").write_text(json.dumps(host, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(f"  Adapter: {', '.join(spec['keep']) or 'none (uses AGENTS.md)'}")
if removed:
    print("  Removed (not used in this environment): " + ", ".join(removed))
if ide == "unknown":
    print("  Uncertain host: adapters not removed. Run bootstrap inside the IDE/AI.")
PY

if [[ "$HOST_ONLY" -eq 1 ]]; then
  echo "Host configured. No clone (--host-only)."
  exit 0
fi

read_manifest() {
  if command -v jq >/dev/null 2>&1; then
    jq -r "$1" "$MANIFEST"
  else
    python3 - "$MANIFEST" "$1" <<'PY'
import json, sys
manifest_path, jq_expr = sys.argv[1], sys.argv[2]
with open(manifest_path, encoding="utf-8") as f:
    data = json.load(f)
repos = data.get("repos", [])
if jq_expr == ".repos[].id":
    for r in repos:
        print(r["id"])
elif jq_expr.startswith(".repos[] | select(.id=="):
    repo_id = jq_expr.split('"')[1]
    for r in repos:
        if r["id"] == repo_id:
            print(json.dumps(r))
            break
else:
    raise SystemExit(f"Unsupported expression without jq: {jq_expr}")
PY
  fi
}

is_git_dirty() {
  local dir="$1"
  [[ -n "$(git -C "$dir" status --porcelain 2>/dev/null)" ]]
}

clone_or_update() {
  local id="$1" url="$2" path="$3" desc="$4"
  local full_path="${ROOT}/${path}"

  echo ""
  echo "=== ${id} ==="
  echo "  ${desc}"
  echo "  Path: ${path}"

  if [[ -d "${full_path}/.git" ]]; then
    if [[ "$SKIP_PULL" -eq 1 ]]; then
      echo "  Already cloned (--skip-pull)."
      return 0
    fi
    if is_git_dirty "$full_path"; then
      echo "  Warning: dirty working tree — git pull skipped."
      return 0
    fi
    echo "  Updating (git pull)..."
    git -C "$full_path" pull --ff-only
    return 0
  fi

  if [[ -d "$full_path" ]]; then
    echo "  Error: folder exists but is not a git repo: ${full_path}" >&2
    return 1
  fi

  mkdir -p "$(dirname "$full_path")"
  echo "  Cloning..."
  git clone "$url" "$full_path"
  ask_new_repo_language "$id"
}

ask_new_repo_language() {
  local id="$1"
  python3 - "$ROOT" "$id" $LANGUAGE_REPO_SPECS <<'PY'
import json, os, sys
from pathlib import Path

root = Path(sys.argv[1])
repo_id = sys.argv[2]
specs = sys.argv[3:]
path = root / "setting" / "language.json"
DEFAULT = "en-US"

def load():
    if not path.is_file():
        return {"chat": DEFAULT, "template": DEFAULT, "asked": False, "repos": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    repos = data.get("repos") if isinstance(data.get("repos"), dict) else {}
    return {
        "chat": str(data.get("chat") or DEFAULT),
        "template": str(data.get("template") or DEFAULT),
        "asked": bool(data.get("asked")),
        "repos": {str(k): str(v) for k, v in repos.items()},
    }

def save(data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

forced = ""
for spec in specs:
    if "=" not in spec:
        continue
    rid, code = spec.split("=", 1)
    if rid.strip() == repo_id and code.strip():
        forced = code.strip()
        break

data = load()
if forced:
    data["repos"][repo_id] = forced
    save(data)
    print(f"  Writing language [{repo_id}]={forced} (--language-repo)")
    raise SystemExit(0)

current = str(data["repos"].get(repo_id) or "").strip()
if current:
    print(f"  Writing language [{repo_id}]={current}")
    raise SystemExit(0)

interactive = sys.stdin.isatty() and not os.environ.get("CURSOR_AGENT")
if not interactive:
    print(f"  Ask writing language for repository {repo_id}. Default: en-US.")
    raise SystemExit(0)

print(f"  Writing language for repository {repo_id}. Default: en-US. Empty answer keeps en-US.")
try:
    answer = input(f"  Language for {repo_id} [en-US]: ").strip()
except EOFError:
    answer = ""
data["repos"][repo_id] = answer or DEFAULT
save(data)
print(f"  Writing language [{repo_id}]={data['repos'][repo_id]}")
PY
}

ids="$(read_manifest '.repos[].id')"
found_only=0

while IFS= read -r id; do
  [[ -n "$id" ]] || continue
  if [[ -n "$ONLY" && "$id" != "$ONLY" ]]; then
    continue
  fi
  if [[ -n "$ONLY" ]]; then
    found_only=1
  fi

  if command -v jq >/dev/null 2>&1; then
    url="$(jq -r --arg id "$id" '.repos[] | select(.id==$id) | .url' "$MANIFEST")"
    path="$(jq -r --arg id "$id" '.repos[] | select(.id==$id) | .path' "$MANIFEST")"
    desc="$(jq -r --arg id "$id" '.repos[] | select(.id==$id) | .description' "$MANIFEST")"
  else
    entry="$(python3 - "$MANIFEST" "$id" <<'PY'
import json, sys
with open(sys.argv[1], encoding="utf-8") as f:
    data = json.load(f)
for r in data["repos"]:
    if r["id"] == sys.argv[2]:
        print(r["url"])
        print(r["path"])
        print(r["description"])
        break
PY
)"
    url="$(echo "$entry" | sed -n '1p')"
    path="$(echo "$entry" | sed -n '2p')"
    desc="$(echo "$entry" | sed -n '3p')"
  fi

  clone_or_update "$id" "$url" "$path" "$desc"
done <<< "$ids"

if [[ -n "$ONLY" && "$found_only" -eq 0 ]]; then
  echo "Error: id not found in manifest: ${ONLY}" >&2
  exit 1
fi

if [[ -n "$LANGUAGE_REPO_SPECS" ]]; then
  python3 - "$ROOT" $LANGUAGE_REPO_SPECS <<'PY'
import json, sys
from pathlib import Path

root = Path(sys.argv[1])
path = root / "setting" / "language.json"
DEFAULT = "en-US"
data = {"chat": DEFAULT, "template": DEFAULT, "asked": False, "repos": {}}
if path.is_file():
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            data["chat"] = str(loaded.get("chat") or DEFAULT)
            data["template"] = str(loaded.get("template") or DEFAULT)
            data["asked"] = bool(loaded.get("asked"))
            repos = loaded.get("repos") if isinstance(loaded.get("repos"), dict) else {}
            data["repos"] = {str(k): str(v) for k, v in repos.items()}
    except (json.JSONDecodeError, OSError):
        pass
for spec in sys.argv[2:]:
    if "=" not in spec:
        raise SystemExit(f"Error: --language-repo requires ID=CODE: {spec}")
    rid, code = spec.split("=", 1)
    rid, code = rid.strip(), code.strip()
    if not rid or not code:
        raise SystemExit(f"Error: --language-repo requires ID=CODE: {spec}")
    data["repos"][rid] = code
    print(f"  Writing language [{rid}]={code} (--language-repo)")
path.parent.mkdir(parents=True, exist_ok=True)
path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
PY
fi

echo ""
echo "=== Bootstrap complete ==="
echo "Directions: read setting/README.md"
echo "AI instructions: read AGENTS.md at the hub root"
