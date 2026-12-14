@echo off
setlocal EnableDelayedExpansion

set "ROOT=%~dp0..\.."
for %%I in ("%ROOT%") do set "ROOT=%%~fI"
set "MANIFEST=%ROOT%\setting\repos.manifest.json"
set "ONLY="
set "SKIP_PULL=0"
set "HOST_ONLY=0"
set "LANGUAGE="
set "LANGUAGE_CHAT="
set "LANGUAGE_TEMPLATE="
set "LANGUAGE_REPO_SPECS="

:parse
if "%~1"=="" goto run
if /I "%~1"=="--only" (
  set "ONLY=%~2"
  shift
  shift
  goto parse
)
if /I "%~1"=="--skip-pull" (
  set "SKIP_PULL=1"
  shift
  goto parse
)
if /I "%~1"=="--host-only" (
  set "HOST_ONLY=1"
  shift
  goto parse
)
if /I "%~1"=="--language" (
  set "LANGUAGE=%~2"
  shift
  shift
  goto parse
)
if /I "%~1"=="--language-chat" (
  set "LANGUAGE_CHAT=%~2"
  shift
  shift
  goto parse
)
if /I "%~1"=="--language-template" (
  set "LANGUAGE_TEMPLATE=%~2"
  shift
  shift
  goto parse
)
if /I "%~1"=="--language-repo" (
  set "LANGUAGE_REPO_SPECS=%LANGUAGE_REPO_SPECS% %~2"
  shift
  shift
  goto parse
)
if /I "%~1"=="--help" goto usage
if /I "%~1"=="-h" goto usage
echo Unknown option: %~1
goto usage

:usage
echo Usage: bootstrap.bat [--only REPO_ID] [--skip-pull] [--host-only] [--language CODE] [--language-chat CODE] [--language-template CODE] [--language-repo ID=CODE]
exit /b 1

:run
if not exist "%ROOT%\setting\README.md" (
  echo Error: install instructions missing: %ROOT%\setting\README.md
  exit /b 1
)
if not exist "%MANIFEST%" (
  echo Error: manifest not found: %MANIFEST%
  exit /b 1
)
echo === Setting first read ===
echo   Instructions: setting\README.md
echo   Build from: orchestrator\

python - "%ROOT%" "%LANGUAGE%" "%LANGUAGE_CHAT%" "%LANGUAGE_TEMPLATE%" <<PYEOF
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
    extra = (" " + suffix) if suffix else ""
    asked = "true" if data.get("asked") else "false"
    print("  chat=%s template=%s asked=%s%s" % (data["chat"], data["template"], asked, extra))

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
PYEOF

python - "%ROOT%" <<PYEOF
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
print("  init started=%s tutorial=%s first_repo=%s" % (str(data["started"]).lower(), data["tutorial"], str(data["first_repo"]).lower()))
if not data["started"]:
    print("  Template init has not started. Tell the user how to start.")
PYEOF

python - "%ROOT%" <<PYEOF
from pathlib import Path
import sys

root = Path(sys.argv[1])
src = (root / "orchestrator" / "scripts" / "bootstrap.sh").read_text(encoding="utf-8")
marker = "python3 - \"$ROOT\" <<'PY'\n"
start = src.find(marker)
if start < 0:
    raise SystemExit("bootstrap.sh: host detection block missing")
start += len(marker)
end = src.find("\nPY\n", start)
if end < 0:
    raise SystemExit("bootstrap.sh: host block close missing")
code = src[start:end]
sys.argv = ["bootstrap-host", str(root)]
exec(compile(code, "bootstrap.sh:host", "exec"), {"__name__": "__main__"})
PYEOF

if "%HOST_ONLY%"=="1" (
  echo Host configured. No clone --host-only.
  exit /b 0
)

python - "%MANIFEST%" "%ONLY%" "%SKIP_PULL%" "%ROOT%" %LANGUAGE_REPO_SPECS% <<PYEOF
import json, os, subprocess, sys

manifest_path, only, skip_pull, root = sys.argv[1:5]
specs = sys.argv[5:]
skip_pull = skip_pull == "1"
DEFAULT = "en-US"
lang_path = os.path.join(root, "setting", "language.json")

def load_lang():
    if not os.path.isfile(lang_path):
        return {"chat": DEFAULT, "template": DEFAULT, "asked": False, "repos": {}}
    try:
        with open(lang_path, encoding="utf-8") as f:
            data = json.load(f)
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

def save_lang(data):
    os.makedirs(os.path.dirname(lang_path), exist_ok=True)
    with open(lang_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")

def ask_new_repo_language(repo_id):
    forced = ""
    for spec in specs:
        if "=" not in spec:
            continue
        rid, code = spec.split("=", 1)
        if rid.strip() == repo_id and code.strip():
            forced = code.strip()
            break
    data = load_lang()
    if forced:
        data["repos"][repo_id] = forced
        save_lang(data)
        print(f"  Writing language [{repo_id}]={forced} (--language-repo)")
        return
    current = str(data["repos"].get(repo_id) or "").strip()
    if current:
        print(f"  Writing language [{repo_id}]={current}")
        return
    interactive = sys.stdin.isatty() and not os.environ.get("CURSOR_AGENT")
    if not interactive:
        print(f"  Ask writing language for repository {repo_id}. Default: en-US.")
        return
    print(f"  Writing language for repository {repo_id}. Default: en-US. Empty answer keeps en-US.")
    try:
        answer = input(f"  Language for {repo_id} [en-US]: ").strip()
    except EOFError:
        answer = ""
    data["repos"][repo_id] = answer or DEFAULT
    save_lang(data)
    print(f"  Writing language [{repo_id}]={data['repos'][repo_id]}")


with open(manifest_path, encoding="utf-8") as f:
    repos = json.load(f)["repos"]

if only:
    repos = [r for r in repos if r["id"] == only]
    if not repos:
        print(f"Error: id not found in manifest: {only}", file=sys.stderr)
        sys.exit(1)

def is_dirty(path):
    r = subprocess.run(
        ["git", "-C", path, "status", "--porcelain"],
        capture_output=True, text=True,
    )
    return bool(r.stdout.strip())

for repo in repos:
    repo_id = repo["id"]
    url = repo["url"]
    rel_path = repo["path"]
    desc = repo["description"]
    full_path = os.path.join(root, rel_path.replace("/", os.sep))

    print()
    print(f"=== {repo_id} ===")
    print(f"  {desc}")
    print(f"  Path: {rel_path}")

    git_dir = os.path.join(full_path, ".git")
    if os.path.isdir(git_dir):
        if skip_pull:
            print("  Already cloned (--skip-pull).")
            continue
        if is_dirty(full_path):
            print("  Warning: dirty working tree — git pull skipped.")
            continue
        print("  Updating (git pull)...")
        subprocess.run(["git", "-C", full_path, "pull", "--ff-only"], check=True)
        continue

    if os.path.exists(full_path):
        print(f"  Error: folder exists but is not a git repo: {full_path}", file=sys.stderr)
        sys.exit(1)

    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    print("  Cloning...")
    subprocess.run(["git", "clone", url, full_path], check=True)
    ask_new_repo_language(repo_id)

for spec in specs:
    if "=" not in spec:
        print(f"Error: --language-repo requires ID=CODE: {spec}", file=sys.stderr)
        sys.exit(1)
    rid, code = spec.split("=", 1)
    rid, code = rid.strip(), code.strip()
    if not rid or not code:
        print(f"Error: --language-repo requires ID=CODE: {spec}", file=sys.stderr)
        sys.exit(1)
    data = load_lang()
    data["repos"][rid] = code
    save_lang(data)
    print(f"  Writing language [{rid}]={code} (--language-repo)")

print()
print("=== Bootstrap complete ===")
print("Directions: read setting/README.md")
print("AI instructions: read AGENTS.md at the hub root")
PYEOF

exit /b %ERRORLEVEL%
