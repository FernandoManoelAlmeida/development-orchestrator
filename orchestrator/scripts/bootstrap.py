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

_HUB_IMPORT = Path(__file__).resolve().parent.parent.parent
if str(_HUB_IMPORT) not in sys.path:
    sys.path.insert(0, str(_HUB_IMPORT))

from orchestrator.hosts import (  # noqa: E402
    apply_profile,
    detect_host as registry_detect_host,
    load_registry,
    resolve_host_entry,
    should_keep_empty_sandbox,
)

DEFAULT_LANG = "en-US"
TUTORIAL_STATES = {"pending", "on", "skipped", "done"}
SETTING_SCHEMA_VERSION = 1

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


def manifest_repo_entries(data: dict) -> list[dict]:
    repos = data.get("repos")
    if isinstance(repos, list):
        return [r for r in repos if isinstance(r, dict)]
    return []


def stamp_setting_schema(data: dict) -> dict:
    out = dict(data)
    if out.get("schemaVersion") is None:
        out["schemaVersion"] = SETTING_SCHEMA_VERSION
    else:
        try:
            ver = int(out["schemaVersion"])
        except (TypeError, ValueError):
            ver = SETTING_SCHEMA_VERSION
            out["schemaVersion"] = ver
        if ver > SETTING_SCHEMA_VERSION:
            print(
                "  Warning: schemaVersion "
                f"{ver} newer than bootstrap supports ({SETTING_SCHEMA_VERSION})"
            )
    return out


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
        stamp_setting_schema(
            {
                "chat": data["chat"],
                "template": data["template"],
                "asked": bool(data.get("asked")),
                "repos": data.get("repos") or {},
            }
        ),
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
        print("  Say Start template, or the equivalent in your language.")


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
    write_json(path, stamp_setting_schema(data))
    print(
        "  init started="
        f"{str(data['started']).lower()} tutorial={data['tutorial']} "
        f"first_repo={str(data['first_repo']).lower()}"
    )
    if not data["started"]:
        print("  Template init has not started. Tell the user how to start.")


def keep_empty_cursor_sandbox_dir(ide: str, rel: str, path: Path) -> bool:
    registry = load_registry()
    entry = resolve_host_entry(registry, ide)
    return should_keep_empty_sandbox(entry, rel, path)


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
    registry = load_registry()
    ide, ai = registry_detect_host(registry)
    entry = resolve_host_entry(registry, ide)
    print(f"  IDE: {ide}")
    print(f"  AI:  {ai}")

    apply_profile(root, entry, registry)

    removed: list[str] = []
    kept_sandbox: list[str] = []
    if ide != "unknown":
        for rel in entry.get("remove") or []:
            path = root / rel
            if not (path.exists() or path.is_symlink()):
                continue
            if keep_empty_cursor_sandbox_dir(ide, rel, path):
                kept_sandbox.append(rel)
                continue
            if remove_path(path):
                removed.append(rel)

    capabilities = entry.get("capabilities")
    if not isinstance(capabilities, dict):
        capabilities = {}
    host = {
        "ide": ide,
        "ai": ai,
        "profile": str(entry.get("profile") or ""),
        "adapter": list(entry.get("keep") or []),
        "stubs": list(entry.get("stubs") or []),
        "hooks": list(entry.get("hooks") or []),
        "skill_refs": str(entry.get("skill_refs") or ""),
        "rule_refs": str(entry.get("rule_refs") or ""),
        "capabilities": capabilities,
        "removed": removed,
        "updated": date.today().isoformat(),
    }
    write_json(root / "setting" / "host.json", host)
    keep = entry.get("keep") or []
    print(f"  Adapter: {', '.join(keep) or 'none (uses AGENTS.md)'}")
    if removed:
        print("  Removed (not used in this environment): " + ", ".join(removed))
    if kept_sandbox:
        print(
            "  Left empty "
            + ", ".join(kept_sandbox)
            + " (empty path kept per host registry sandbox_keep_empty)."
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
    parser.add_argument(
        "--print-detected-host",
        action="store_true",
        help="Print detected host id and exit (diagnostics)",
    )
    parser.add_argument(
        "--import-from",
        action="append",
        default=[],
        metavar="PATH",
        help="Import toolkit from local path (repeatable; runs import_toolkit)",
    )
    parser.add_argument(
        "--import-git",
        metavar="URL",
        help="Import toolkit from git URL (runs import_toolkit once)",
    )
    parser.add_argument(
        "--import-ref",
        metavar="REF",
        help="Git ref for --import-git",
    )
    parser.add_argument(
        "--import-pack-root",
        metavar="SUBDIR",
        help="Subdirectory inside --import-from or --import-git clone",
    )
    return parser.parse_args(argv)


def run_import_toolkit(root: Path, argv: list[str]) -> int:
    script = root / "orchestrator" / "scripts" / "import_toolkit" / "import_toolkit.py"
    if not script.is_file():
        print(f"Error: missing {script}", file=sys.stderr)
        return 1
    code = subprocess.run([sys.executable, str(script), *argv], cwd=root).returncode
    return int(code)


def apply_import_flags(root: Path, args: argparse.Namespace) -> int:
    status = 0
    pack_root: list[str] = []
    if args.import_pack_root:
        pack_root = ["--pack-root", args.import_pack_root]
    for path in args.import_from or []:
        cmd = ["--from", path, *pack_root, "--no-bootstrap"]
        code = run_import_toolkit(root, cmd)
        if code != 0:
            status = code
    if args.import_git:
        cmd = ["--git", args.import_git, *pack_root, "--no-bootstrap"]
        if args.import_ref:
            cmd.extend(["--ref", args.import_ref])
        code = run_import_toolkit(root, cmd)
        if code != 0:
            status = code
    return status


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.print_detected_host:
        registry = load_registry()
        host_id, _ai = registry_detect_host(registry)
        print(host_id)
        return 0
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

    import_status = apply_import_flags(root, args)
    if args.import_from or args.import_git:
        print("=== Import toolkit ===")
        if import_status != 0:
            print(f"  Warning: import_toolkit exited {import_status}", file=sys.stderr)

    print("=== Environment (IDE / AI) ===")
    apply_host(root)

    if args.host_only:
        print("Host configured. No clone (--host-only).")
        return import_status

    manifest = load_json(manifest_path)
    repos = manifest_repo_entries(manifest)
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
            if os.environ.get("GITHUB_ACTIONS") == "true":
                print(
                    f"  Warning: clone failed for {repo_id} (exit {code}); CI continues.",
                    file=sys.stderr,
                )
            else:
                status = code

    if args.only and not found_only:
        print(f"Error: id not found in manifest: {args.only}", file=sys.stderr)
        return 1

    apply_language_repo_specs(root, args.language_repo)

    print()
    print("=== Bootstrap complete ===")
    print("Directions: read setting/README.md")
    print("AI instructions: read AGENTS.md at the hub root")
    return status if status != 0 else import_status


if __name__ == "__main__":
    raise SystemExit(main())
