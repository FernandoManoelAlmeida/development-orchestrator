#!/usr/bin/env python3
"""Bootstrap hub adapters and child clones. Reads setting/ first."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

DEFAULT_LANG = "en-US"
TUTORIAL_STATES = {"pending", "on", "skipped", "done"}

HOSTS = {
    "cursor": {
        "keep": [".cursor"],
        "remove": ["CLAUDE.md", "GEMINI.md", "TRAE.md", ".claude", ".gemini", ".trae"],
        "stubs": [],
        "hooks": [
            ".cursor/hooks.json",
            ".cursor/hooks/session_start.py",
            ".cursor/hooks/before_shell.py",
        ],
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
        "remove": [
            "CLAUDE.md",
            "GEMINI.md",
            "TRAE.md",
            ".cursor",
            ".claude",
            ".gemini",
            ".trae",
        ],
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

CURSOR_HOOKS = {
    "version": 1,
    "hooks": {
        "sessionStart": [{"command": "python3 .cursor/hooks/session_start.py"}],
        "beforeShellExecution": [
            {
                "command": "python3 .cursor/hooks/before_shell.py",
                "failClosed": True,
            }
        ],
    },
}


def hub_root() -> Path:
    here = Path(__file__).resolve()
    for candidate in (here.parent, *here.parents):
        if (candidate / "AGENTS.md").is_file() and (candidate / "setting").is_dir():
            return candidate
    raise SystemExit("Error: hub root not found (AGENTS.md + setting/).")


def load_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    if path.is_file() and path.read_text(encoding="utf-8") == payload:
        return
    path.write_text(payload, encoding="utf-8")


def repos_map(data: dict) -> dict[str, str]:
    raw = data.get("repos")
    if isinstance(raw, dict):
        return {
            str(k): str(v).strip() or DEFAULT_LANG
            for k, v in raw.items()
            if str(k).strip()
        }
    return {}


def normalize_language(data: dict) -> dict:
    fallback = DEFAULT_LANG
    chat = DEFAULT_LANG
    template = DEFAULT_LANG
    asked = False
    if data:
        fallback = str(data.get("primary") or "").strip() or DEFAULT_LANG
        chat = str(data.get("chat") or fallback).strip() or DEFAULT_LANG
        template = str(data.get("template") or fallback).strip() or DEFAULT_LANG
        asked = bool(data.get("asked"))
    return {
        "chat": chat,
        "template": template,
        "asked": asked,
        "repos": repos_map(data),
    }


def load_language(root: Path) -> dict:
    path = root / "setting" / "language.json"
    if not path.is_file():
        return normalize_language({})
    return normalize_language(load_json(path))


def save_language(root: Path, data: dict) -> None:
    write_json(
        root / "setting" / "language.json",
        {
            "chat": data["chat"],
            "template": data["template"],
            "asked": bool(data.get("asked")),
            "repos": data.get("repos") or {},
        },
    )


def print_language(data: dict, suffix: str = "") -> None:
    extra = f" {suffix}" if suffix else ""
    asked = "true" if data.get("asked") else "false"
    print(f"  chat={data['chat']} template={data['template']} asked={asked}{extra}")


def apply_language_flags(root: Path, args: argparse.Namespace) -> None:
    data = load_language(root)
    if args.language:
        data["chat"] = args.language
        data["template"] = args.language
        data["asked"] = True
        save_language(root, data)
        print_language(data, "(--language)")
        return

    changed = False
    if args.language_chat:
        data["chat"] = args.language_chat
        changed = True
    if args.language_template:
        data["template"] = args.language_template
        changed = True
    if changed:
        if args.language_chat and args.language_template:
            data["asked"] = True
        save_language(root, data)
        print_language(data, "(flags)")
        if not data.get("asked"):
            print("  Ask the remaining start language questions. Default: en-US.")
        return

    save_language(root, data)
    print_language(data)
    if not data.get("asked"):
        print("  Start languages wait until the user starts the template. Default: en-US.")
        print("  Say Iniciar template, or the equivalent in your language.")


def apply_init(root: Path) -> None:
    path = root / "setting" / "init.json"
    data = {"started": False, "tutorial": "pending", "first_repo": False}
    if path.is_file():
        loaded = load_json(path)
        if loaded:
            data["started"] = bool(loaded.get("started"))
            tutorial = str(loaded.get("tutorial") or "pending").strip() or "pending"
            data["tutorial"] = tutorial if tutorial in TUTORIAL_STATES else "pending"
            data["first_repo"] = bool(loaded.get("first_repo"))
    write_json(path, data)
    print(
        "  init started="
        f"{str(data['started']).lower()} tutorial={data['tutorial']} "
        f"first_repo={str(data['first_repo']).lower()}"
    )
    if not data["started"]:
        print("  Template init has not started. Tell the user how to start.")


def detect_host() -> tuple[str, str]:
    env = os.environ
    if (
        env.get("CURSOR_AGENT")
        or env.get("CURSOR_WORKSPACE_LABEL")
        or env.get("CURSOR_SANDBOX")
        or "cursor" in env.get("CHROME_DESKTOP", "").lower()
        or env.get("CURSOR_LAYOUT")
    ):
        return "cursor", "cursor-agent" if env.get("CURSOR_AGENT") else "cursor"
    if env.get("CLAUDECODE") or env.get("CLAUDE_CODE") or env.get("CLAUDE_AGENT"):
        return "claude", "claude"
    if env.get("GEMINI_CLI") or env.get("GEMINI_CLI_HOME") or (
        env.get("TERM_PROGRAM", "").lower() == "gemini"
    ):
        return "gemini", "gemini"
    if env.get("TRAE") or "trae" in env.get("TERM_PROGRAM", "").lower():
        return "trae", "trae"
    if env.get("TERM_PROGRAM", "").lower() in {"vscode", "code"}:
        return "vscode", env.get("TERM_PROGRAM", "vscode")
    return "unknown", "unknown"


def _windows_host() -> bool:
    return os.name == "nt"


def _link_or_junction(link: Path, target: Path, *, directory: bool) -> None:
    rel = os.path.relpath(target, link.parent)
    try:
        link.symlink_to(rel, target_is_directory=directory)
        return
    except OSError:
        if not _windows_host():
            raise
    if directory:
        completed = subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(link), str(target)],
            check=False,
            capture_output=True,
            text=True,
        )
        if completed.returncode == 0 and (link.exists() or link.is_symlink()):
            return
        raise OSError(completed.stderr or completed.stdout or "junction failed")
    shutil.copy2(target, link)


def ensure_dir_link(link: Path, target: Path) -> None:
    if link.is_symlink() and link.resolve() == target.resolve():
        return
    if link.exists() and not link.is_symlink() and link.is_dir() and link.resolve() == target.resolve():
        return
    if link.is_symlink() or link.is_file():
        link.unlink()
    elif link.is_dir():
        shutil.rmtree(link)
    _link_or_junction(link, target, directory=True)


def ensure_file_link(link: Path, target: Path) -> None:
    if link.is_symlink() and link.resolve() == target.resolve():
        return
    if (
        _windows_host()
        and link.is_file()
        and not link.is_symlink()
        and link.read_bytes() == target.read_bytes()
    ):
        return
    if link.is_symlink() or link.is_file():
        link.unlink()
    elif link.is_dir():
        shutil.rmtree(link)
    link.parent.mkdir(parents=True, exist_ok=True)
    _link_or_junction(link, target, directory=False)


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
    _link_or_junction(dst, canonical, directory=False)


def write_cursor_hooks(hooks_json: Path) -> None:
    payload = json.dumps(CURSOR_HOOKS, indent=2, ensure_ascii=False) + "\n"
    if hooks_json.is_file() and hooks_json.read_text(encoding="utf-8") == payload:
        return
    hooks_json.write_text(payload, encoding="utf-8")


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
    write_cursor_hooks(cursor / "hooks.json")


def ensure_stub(path: Path, body: str) -> None:
    if path.is_file() and path.read_text(encoding="utf-8") == body:
        return
    path.write_text(body, encoding="utf-8")


def _dir_empty(path: Path) -> bool:
    if path.is_symlink() or not path.is_dir():
        return False
    try:
        next(path.iterdir())
    except StopIteration:
        return True
    except OSError:
        return False
    return False


def keep_empty_cursor_sandbox_dir(ide: str, rel: str, path: Path) -> bool:
    """Cursor Linux sandbox creates empty .claude when the folder is missing.

    Deleting that empty folder makes the next sandboxed command recreate it.
    Leave the empty leftover. Remove .claude only when it has Claude adapter files.
    """
    return ide == "cursor" and rel == ".claude" and _dir_empty(path)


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


def apply_host(root: Path) -> None:
    ide, ai = detect_host()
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
            "# Project instructions\n\nRead and follow the file [AGENTS.md](./AGENTS.md) at the root of this repository.\n\nDo not duplicate rules here. AGENTS.md is the single source.\n",
        )
        (root / ".gemini").mkdir(exist_ok=True)
    elif ide == "trae":
        ensure_stub(
            root / "TRAE.md",
            "# Project instructions — Trae AI\n\nRead and follow the file [AGENTS.md](./AGENTS.md) at the root of this repository.\n\nDo not duplicate rules here. AGENTS.md is the single source.\n",
        )
        write_rule_ref(
            root / ".trae" / "rules",
            root / "orchestrator" / "rules" / "hub-orchestrator.mdc",
            "hub-orchestrator.md",
        )

    removed: list[str] = []
    kept_sandbox: list[str] = []
    if ide != "unknown":
        for rel in spec["remove"]:
            path = root / rel
            if not (path.exists() or path.is_symlink()):
                continue
            if keep_empty_cursor_sandbox_dir(ide, rel, path):
                kept_sandbox.append(rel)
                continue
            if remove_path(path):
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
    write_json(root / "setting" / "host.json", host)
    print(f"  Adapter: {', '.join(spec['keep']) or 'none (uses AGENTS.md)'}")
    if removed:
        print("  Removed (not used in this environment): " + ", ".join(removed))
    if kept_sandbox:
        print(
            "  Left empty "
            + ", ".join(kept_sandbox)
            + " (Cursor sandbox mount point, not a Claude adapter)."
        )
    if ide == "unknown":
        print("  Uncertain host: adapters not removed. Run bootstrap inside the IDE/AI.")


def git_dirty(path: Path) -> bool:
    proc = subprocess.run(
        ["git", "-C", str(path), "status", "--porcelain"],
        capture_output=True,
        text=True,
        check=False,
    )
    return bool((proc.stdout or "").strip())


def ask_new_repo_language(root: Path, repo_id: str, specs: list[str]) -> None:
    data = load_language(root)
    forced = ""
    for spec in specs:
        if "=" not in spec:
            continue
        rid, code = spec.split("=", 1)
        if rid.strip() == repo_id and code.strip():
            forced = code.strip()
            break
    if forced:
        data["repos"][repo_id] = forced
        save_language(root, data)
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
    print(
        f"  Writing language for repository {repo_id}. Default: en-US. Empty answer keeps en-US."
    )
    try:
        answer = input(f"  Language for {repo_id} [en-US]: ").strip()
    except EOFError:
        answer = ""
    data["repos"][repo_id] = answer or DEFAULT_LANG
    save_language(root, data)
    print(f"  Writing language [{repo_id}]={data['repos'][repo_id]}")


def confined_clone_path(root: Path, rel: str) -> Path:
    raw = (rel or "").strip().replace("\\", "/")
    if not raw:
        raise ValueError("clone path is empty")
    candidate = Path(raw)
    if candidate.is_absolute() or raw.startswith("/"):
        raise ValueError(f"clone path must be relative: {rel}")
    if ".." in Path(raw).parts:
        raise ValueError(f"clone path must stay inside the hub: {rel}")
    root_res = root.resolve()
    full = (root_res / raw).resolve()
    try:
        full.relative_to(root_res)
    except ValueError as exc:
        raise ValueError(f"clone path must stay inside the hub: {rel}") from exc
    return full


def clone_or_update(
    root: Path,
    repo: dict,
    *,
    skip_pull: bool,
    specs: list[str],
) -> int:
    repo_id = str(repo.get("id") or "").strip()
    url = str(repo.get("url") or "").strip()
    rel = str(repo.get("path") or f"repos/{repo_id}").strip()
    desc = str(repo.get("description") or "")
    print()
    print(f"=== {repo_id} ===")
    print(f"  {desc}")
    print(f"  Path: {rel}")
    try:
        full_path = confined_clone_path(root, rel)
    except ValueError as exc:
        print(f"  Error: {exc}", file=sys.stderr)
        return 1

    if (full_path / ".git").is_dir():
        if skip_pull:
            print("  Already cloned (--skip-pull).")
            return 0
        if git_dirty(full_path):
            print("  Warning: dirty working tree — git pull skipped.")
            return 0
        print("  Updating (git pull)...")
        proc = subprocess.run(
            ["git", "-C", str(full_path), "pull", "--ff-only"],
            check=False,
        )
        return proc.returncode

    if full_path.exists():
        print(f"  Error: folder exists but is not a git repo: {full_path}", file=sys.stderr)
        return 1

    full_path.parent.mkdir(parents=True, exist_ok=True)
    print("  Cloning...")
    proc = subprocess.run(["git", "clone", url, str(full_path)], check=False)
    if proc.returncode != 0:
        return proc.returncode
    ask_new_repo_language(root, repo_id, specs)
    return 0


def apply_language_repo_specs(root: Path, specs: list[str]) -> None:
    if not specs:
        return
    data = load_language(root)
    for spec in specs:
        if "=" not in spec:
            raise SystemExit(f"Error: --language-repo requires ID=CODE: {spec}")
        rid, code = spec.split("=", 1)
        rid, code = rid.strip(), code.strip()
        if not rid or not code:
            raise SystemExit(f"Error: --language-repo requires ID=CODE: {spec}")
        data["repos"][rid] = code
        print(f"  Writing language [{rid}]={code} (--language-repo)")
    save_language(root, data)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Bootstrap hub adapters and child clones.",
    )
    parser.add_argument("--only", metavar="REPO_ID", help="Clone or update only this id")
    parser.add_argument(
        "--skip-pull",
        action="store_true",
        help="Clone missing repos only; do not git pull existing clones",
    )
    parser.add_argument(
        "--host-only",
        action="store_true",
        help="Detect IDE/AI and apply the adapter only; do not clone",
    )
    parser.add_argument("--language", metavar="CODE", help="Set chat and template languages")
    parser.add_argument("--language-chat", metavar="CODE", help="Set the chat language")
    parser.add_argument(
        "--language-template",
        metavar="CODE",
        help="Set the template-file language",
    )
    parser.add_argument(
        "--language-repo",
        action="append",
        default=[],
        metavar="ID=CODE",
        help="Store the writing language of repository ID (repeatable)",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    root = hub_root()
    setting_readme = root / "setting" / "README.md"
    manifest_path = root / "setting" / "repos.manifest.json"
    if not setting_readme.is_file():
        print(f"Error: install instructions missing: {setting_readme}", file=sys.stderr)
        return 1
    if not manifest_path.is_file():
        print(f"Error: manifest not found: {manifest_path}", file=sys.stderr)
        return 1

    print("=== Setting (first read) ===")
    print("  Instructions: setting/README.md")
    print("  Build from: orchestrator/")

    print("=== Language ===")
    apply_language_flags(root, args)
    apply_init(root)

    print("=== Environment (IDE / AI) ===")
    apply_host(root)

    if args.host_only:
        print("Host configured. No clone (--host-only).")
        return 0

    manifest = load_json(manifest_path)
    repos = [r for r in (manifest.get("repos") or []) if isinstance(r, dict)]
    found_only = False
    status = 0
    for repo in repos:
        repo_id = str(repo.get("id") or "").strip()
        if not repo_id:
            continue
        if args.only and repo_id != args.only:
            continue
        if args.only:
            found_only = True
        code = clone_or_update(
            root,
            repo,
            skip_pull=args.skip_pull,
            specs=args.language_repo,
        )
        if code != 0:
            status = code

    if args.only and not found_only:
        print(f"Error: id not found in manifest: {args.only}", file=sys.stderr)
        return 1

    apply_language_repo_specs(root, args.language_repo)

    print()
    print("=== Bootstrap complete ===")
    print("Directions: read setting/README.md")
    print("AI instructions: read AGENTS.md at the hub root")
    return status


if __name__ == "__main__":
    raise SystemExit(main())
