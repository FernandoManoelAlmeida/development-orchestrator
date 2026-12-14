#!/usr/bin/env python3
"""beforeShellExecution — deny force-push and hub commits of child clones."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

FORCE_PUSH_RE = re.compile(
    r"(?:^|[;&|\n])\s*git\s+push\b[^\n]*?(?:--force(?:-with-lease)?|\s-f\b)",
    re.IGNORECASE,
)

GIT_COMMIT_RE = re.compile(r"(?:^|[;&|\n])\s*git\s+commit\b", re.IGNORECASE)
GIT_ADD_RE = re.compile(r"(?:^|[;&|\n])\s*git\s+add\b", re.IGNORECASE)

# New permanent script trees under orchestrator/scripts/ (warn → ask)
NEW_SCRIPTS_DIR_RE = re.compile(
    r"(?:^|[;&|\n])\s*(?:mkdir(?:\s+-p)?|touch|install)\s+[^\n]*\borchestrator/scripts/[A-Za-z0-9_.-]+",
    re.IGNORECASE,
)


def _allow(msg: str | None = None) -> dict:
    out: dict = {"permission": "allow"}
    if msg:
        out["agent_message"] = msg
    return out


def _deny(user: str, agent: str) -> dict:
    return {
        "permission": "deny",
        "user_message": user,
        "agent_message": agent,
    }


def _ask(user: str, agent: str) -> dict:
    return {
        "permission": "ask",
        "user_message": user,
        "agent_message": agent,
    }


def _hub_root(cwd: str) -> Path | None:
    p = Path(cwd).resolve()
    for candidate in (p, *p.parents):
        if (candidate / "AGENTS.md").is_file() and (candidate / "setting/repos.manifest.json").is_file():
            return candidate
    return None


def _load_clone_policy(root: Path) -> tuple[frozenset[str], frozenset[str]]:
    """Return (forbidden clone ids, hub-owned repo names under repos/)."""
    forbidden: set[str] = set()
    owned: set[str] = set()
    manifest = root / "setting" / "repos.manifest.json"
    if manifest.is_file():
        data = json.loads(manifest.read_text(encoding="utf-8"))
        forbidden = {str(r["id"]) for r in data.get("repos", []) if r.get("id")}
    routing = root / "setting" / "routing.json"
    if routing.is_file():
        data = json.loads(routing.read_text(encoding="utf-8"))
        owned = {str(name) for name in data.get("hub_owned_repos") or []}
        for child in data.get("children") or []:
            cid = child.get("id")
            if not cid:
                continue
            if child.get("in_manifest"):
                forbidden.add(str(cid))
            elif cid not in owned:
                # child outside the manifest but versioned on the parent
                owned.add(str(cid))
    forbidden -= owned
    return frozenset(forbidden), frozenset(owned)


def _staged_paths(cwd: str) -> list[str]:
    try:
        r = subprocess.run(
            ["git", "diff", "--cached", "--name-only", "--diff-filter=ACMR"],
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return []
    if r.returncode != 0:
        return []
    return [line.strip() for line in r.stdout.splitlines() if line.strip()]


def _path_hits_forbidden_clone(rel: str, forbidden: frozenset[str]) -> str | None:
    parts = Path(rel).parts
    if len(parts) < 2 or parts[0] != "repos":
        return None
    name = parts[1]
    if name in forbidden:
        return name
    return None


def _command_mentions_forbidden_add(
    command: str, forbidden: frozenset[str], owned: frozenset[str]
) -> str | None:
    if not GIT_ADD_RE.search(command):
        return None
    for name in forbidden:
        if re.search(rf"\brepos/{re.escape(name)}(?:/|\s|$|[\"'])", command):
            return name
    # Broad: git add repos/ or git add . — allow if the command only names owned paths
    if re.search(r"\bgit\s+add\b[^\n]*\brepos/(?:\"|$|\s)", command) or re.search(
        r"\bgit\s+add\b[^\n]*(?:\s\.|\s-A|\s--all)\b", command
    ):
        mentioned_owned = any(
            re.search(rf"\brepos/{re.escape(name)}(?:/|\s|$|[\"'])", command) for name in owned
        )
        mentioned_forbidden = any(
            re.search(rf"\brepos/{re.escape(name)}(?:/|\s|$|[\"'])", command) for name in forbidden
        )
        if mentioned_owned and not mentioned_forbidden:
            return None
        return "repos/* (clone)"
    return None


def evaluate(command: str, cwd: str) -> dict:
    if FORCE_PUSH_RE.search(command):
        return _deny(
            "Force push blocked by the hub harness.",
            "Hook: git push --force / -f / --force-with-lease denied. No force push in this hub.",
        )

    root = _hub_root(cwd)
    forbidden: frozenset[str] = frozenset()
    owned: frozenset[str] = frozenset()
    if root:
        forbidden, owned = _load_clone_policy(root)

    forbidden_add = _command_mentions_forbidden_add(command, forbidden, owned) if forbidden else None
    if forbidden_add:
        owned_txt = ", ".join(sorted(owned)) if owned else "none declared"
        return _deny(
            f"Do not commit clones in repos/ on the hub (attempt: {forbidden_add}). Exceptions: {owned_txt}.",
            "Hook: git add of a child clone in repos/ blocked on the parent repo. Commits of that content go to the child repo.",
        )

    if GIT_COMMIT_RE.search(command):
        check_cwd = str(root) if root else cwd
        if root and Path(cwd).resolve() == root.resolve():
            for rel in _staged_paths(check_cwd):
                hit = _path_hits_forbidden_clone(rel, forbidden)
                if hit:
                    return _deny(
                        f"Staging includes a forbidden clone: repos/{hit}/. Remove it from the index before commit on the hub.",
                        f"Hook: git commit on the hub with files from repos/{hit}/ blocked.",
                    )

    if NEW_SCRIPTS_DIR_RE.search(command):
        return _ask(
            "New path in orchestrator/scripts/ — confirm whether it is permanent (AskQuestion).",
            "Hook: creating a new folder/file in orchestrator/scripts/ requires AskQuestion "
            "(Permanent / One-off / Do not create). Do not assume permanence.",
        )

    return _allow()


def main() -> int:
    try:
        raw = sys.stdin.read()
        data = json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError:
        sys.stdout.write(json.dumps(_allow("Hook before_shell: invalid stdin JSON; allow.")))
        return 0

    command = data.get("command") or ""
    cwd = data.get("cwd") or os.getcwd()
    try:
        result = evaluate(command, cwd)
    except Exception as exc:  # noqa: BLE001 — fail-open
        result = _allow(f"Hook before_shell failed (fail-open): {exc}")

    sys.stdout.write(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
