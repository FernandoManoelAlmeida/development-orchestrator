#!/usr/bin/env python3
"""beforeShellExecution — ask on force-push; deny hub commits of child clones.

Internal hook errors deny the command. The process exits 2 so Cursor failClosed
also blocks a crash that never prints JSON.
"""
from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

GIT_BIN = r"(?:(?:command|builtin)\s+)*(?:\S+=\S+\s+)*(?:\S+[\\/])?git(?:\.exe)?"
GIT_COMMIT_RE = re.compile(
    rf"(?:^|[;&|\n])\s*{GIT_BIN}\b[^\n]*\bcommit\b",
    re.IGNORECASE,
)
GIT_ADD_RE = re.compile(
    rf"(?:^|[;&|\n])\s*{GIT_BIN}\b[^\n]*\badd\b",
    re.IGNORECASE,
)

GIT_GLOBAL_WITH_ARG = {
    "-c",
    "-C",
    "--git-dir",
    "--work-tree",
    "--namespace",
    "--exec-path",
    "--config-env",
    "--super-prefix",
}
GIT_GLOBAL_FLAGS = {
    "-p",
    "--paginate",
    "--no-pager",
    "--bare",
    "--no-replace-objects",
    "--literal-pathspecs",
    "--glob-pathspecs",
    "--noglob-pathspecs",
    "--icase-pathspecs",
    "--no-optional-locks",
}
ENV_ASSIGN_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
SHELL_PREFIXES = {"command", "builtin"}
GIT_BINARIES = {"git", "git.exe"}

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


def _norm_rel(path: str) -> str:
    return path.replace("\\", "/").strip().strip("/")


def _is_git_binary(tok: str) -> bool:
    name = Path(tok.replace("\\", "/")).name.lower()
    return name in GIT_BINARIES


def _is_force_push(command: str) -> bool:
    for segment in re.split(r"(?:&&|\|\||[;&|\n])", command):
        try:
            tokens = shlex.split(segment, posix=True)
        except ValueError:
            tokens = segment.split()
        i = 0
        while i < len(tokens) and (
            ENV_ASSIGN_RE.match(tokens[i]) or tokens[i] in SHELL_PREFIXES
        ):
            i += 1
        if i >= len(tokens):
            continue
        if not _is_git_binary(tokens[i]):
            continue
        i += 1
        while i < len(tokens):
            tok = tokens[i]
            if tok in GIT_GLOBAL_WITH_ARG:
                i += 2
                continue
            if (
                tok.startswith("--git-dir=")
                or tok.startswith("--work-tree=")
                or tok.startswith("--namespace=")
                or tok.startswith("--exec-path=")
                or tok.startswith("--config-env=")
                or tok.startswith("--super-prefix=")
                or (tok.startswith("-c") and tok != "-c")
                or (tok.startswith("-C") and tok != "-C")
            ):
                i += 1
                continue
            if tok in GIT_GLOBAL_FLAGS:
                i += 1
                continue
            break
        if i >= len(tokens) or tokens[i] != "push":
            continue
        force_flag = False
        plus_ref = False
        for tok in tokens[i + 1 :]:
            if tok.startswith("+"):
                plus_ref = True
            if tok in {"-f", "--force", "--force-with-lease"}:
                force_flag = True
            if tok.startswith("--force-with-lease="):
                force_flag = True
            if tok.startswith("-") and not tok.startswith("--") and "f" in tok[1:]:
                force_flag = True
        if plus_ref or force_flag:
            return True
    return False


def _load_clone_policy(root: Path) -> tuple[frozenset[str], frozenset[str]]:
    """Return (forbidden clone paths, hub-owned paths under repos/)."""
    forbidden: set[str] = set()
    owned: set[str] = set()
    owned_ids: set[str] = set()
    manifest = root / "setting" / "repos.manifest.json"
    if manifest.is_file():
        data = json.loads(manifest.read_text(encoding="utf-8"))
        for item in data.get("repos", []):
            rid = str(item.get("id") or "").strip()
            if not rid:
                continue
            rel = _norm_rel(str(item.get("path") or f"repos/{rid}"))
            if rel:
                forbidden.add(rel)
    routing = root / "setting" / "routing.json"
    if routing.is_file():
        data = json.loads(routing.read_text(encoding="utf-8"))
        owned_ids = {str(name) for name in data.get("hub_owned_repos") or []}
        for name in owned_ids:
            owned.add(_norm_rel(f"repos/{name}"))
        for child in data.get("children") or []:
            cid = str(child.get("id") or "").strip()
            if not cid:
                continue
            rel = _norm_rel(str(child.get("path") or f"repos/{cid}"))
            if child.get("in_manifest"):
                if rel:
                    forbidden.add(rel)
            elif cid not in owned_ids:
                owned_ids.add(cid)
                if rel:
                    owned.add(rel)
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
    norm = _norm_rel(rel)
    for prefix in forbidden:
        if norm == prefix or norm.startswith(prefix + "/"):
            return prefix
    return None


def _command_mentions_forbidden_add(
    command: str, forbidden: frozenset[str], owned: frozenset[str]
) -> str | None:
    if not GIT_ADD_RE.search(command):
        return None
    for prefix in forbidden:
        if re.search(rf"(?:^|[\s\"']){re.escape(prefix)}(?:/|\s|$|[\"'])", command):
            return prefix
    # Broad: git add repos/ or git add . — allow if the command only names owned paths
    if re.search(rf"{GIT_BIN}\b[^\n]*\badd\b[^\n]*\brepos/(?:\"|$|\s)", command, re.IGNORECASE) or re.search(
        rf"{GIT_BIN}\b[^\n]*\badd\b[^\n]*(?:\s\.|\s-A|\s--all)(?:\s|$)",
        command,
        re.IGNORECASE,
    ):
        mentioned_owned = any(
            re.search(rf"(?:^|[\s\"']){re.escape(prefix)}(?:/|\s|$|[\"'])", command)
            for prefix in owned
        )
        mentioned_forbidden = any(
            re.search(rf"(?:^|[\s\"']){re.escape(prefix)}(?:/|\s|$|[\"'])", command)
            for prefix in forbidden
        )
        if mentioned_owned and not mentioned_forbidden:
            return None
        return "repos/* (clone)"
    return None


def evaluate(command: str, cwd: str) -> dict:
    if _is_force_push(command):
        return _ask(
            "Force push needs your permission.",
            "Hook: git push --force / -f / --force-with-lease / +refspec needs user allow. Do not force push unless the user allowed it.",
        )

    root = _hub_root(cwd)
    forbidden: frozenset[str] = frozenset()
    owned: frozenset[str] = frozenset()
    if root:
        forbidden, owned = _load_clone_policy(root)

    forbidden_add = (
        _command_mentions_forbidden_add(command, forbidden, owned) if root else None
    )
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
                        f"Staging includes a forbidden clone: {hit}/. Remove it from the index before commit on the hub.",
                        f"Hook: git commit on the hub with files from {hit}/ blocked.",
                    )
                if not forbidden:
                    norm = _norm_rel(rel)
                    owned_hit = any(
                        norm == prefix or norm.startswith(prefix + "/") for prefix in owned
                    )
                    if (norm == "repos" or norm.startswith("repos/")) and not owned_hit:
                        return _deny(
                            "Staging includes a clone under repos/. Remove it from the index before commit on the hub.",
                            "Hook: git commit on the hub with files from repos/ blocked.",
                        )

    if NEW_SCRIPTS_DIR_RE.search(command):
        return _ask(
            "New path in orchestrator/scripts/ — confirm whether it is permanent (AskQuestion).",
            "Hook: creating a new folder/file in orchestrator/scripts/ requires AskQuestion "
            "(Permanent / One-off / Do not create). Do not assume permanence.",
        )

    return _allow()


def _fail_closed(user: str, agent: str) -> int:
    sys.stdout.write(json.dumps(_deny(user, agent), ensure_ascii=False))
    return 2


def main() -> int:
    try:
        raw = sys.stdin.read()
    except OSError as exc:
        return _fail_closed(
            "Hub shell hook failed to read input. Command blocked.",
            f"Hook before_shell: stdin read failed (fail-closed): {exc}",
        )

    if not raw.strip():
        return _fail_closed(
            "Hub shell hook received empty input. Command blocked.",
            "Hook before_shell: empty stdin (fail-closed); deny.",
        )

    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return _fail_closed(
            "Hub shell hook received invalid JSON. Command blocked.",
            "Hook before_shell: invalid stdin JSON (fail-closed); deny.",
        )

    if not isinstance(data, dict):
        return _fail_closed(
            "Hub shell hook received a non-object JSON payload. Command blocked.",
            "Hook before_shell: stdin JSON is not an object (fail-closed); deny.",
        )

    command = data.get("command") or ""
    cwd = data.get("cwd") or os.getcwd()
    try:
        result = evaluate(command, cwd)
    except Exception as exc:  # noqa: BLE001 — fail-closed
        return _fail_closed(
            "Hub shell hook failed. Command blocked.",
            f"Hook before_shell failed (fail-closed): {exc}",
        )

    sys.stdout.write(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
