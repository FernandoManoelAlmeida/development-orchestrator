#!/usr/bin/env python3
"""
sync_repos — pull, commit, and push of the hub and of clones in repos/*/

Usage (cwd = hub root):
  ./<scripts>/sync_repos/sync_repos.sh --status
  ./<scripts>/sync_repos/sync_repos.sh --msg hub="Update docs." --msg REPO_ID="Update content." -y

The CLI finds the root (AGENTS.md + setting/repos.manifest.json) and the
scripts folder `orchestrator/`. IDs come from the manifest.
Repos in setting/routing.json `hub_owned_repos` stay in the hub git.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple
import re

SECRET_PATTERNS = (
    re.compile(r"(^|/)\.env(\.|$)"),
    re.compile(r"(^|/)credentials(\.|$)", re.I),
    re.compile(r"(^|/)secrets?(\.|$)", re.I),
    re.compile(r"\.pem$", re.I),
    re.compile(r"id_rsa"),
)

ORCHESTRATOR_DIR_NAMES = ("orchestrator",)


@dataclass
class Repo:
    id: str
    path: Path
    is_hub: bool = False


@dataclass
class Result:
    repo_id: str
    action: str  # commit | push | status
    status: str  # OK | SKIP | FAIL
    detail: str = ""


@dataclass
class Report:
    results: List[Result] = field(default_factory=list)

    def add(self, repo_id: str, action: str, status: str, detail: str = "") -> None:
        self.results.append(Result(repo_id, action, status, detail))

    def has_fail(self) -> bool:
        return any(r.status == "FAIL" for r in self.results)

    def print_final(self) -> None:
        print()
        print("=" * 60)
        print("Final report — sync_repos")
        print("=" * 60)
        for label in ("OK", "SKIP", "FAIL"):
            rows = [r for r in self.results if r.status == label]
            print(f"\n{label} ({len(rows)}):")
            if not rows:
                print("  (none)")
                continue
            for r in rows:
                extra = f" — {r.detail}" if r.detail else ""
                print(f"  [{r.repo_id}] {r.action}{extra}")
        print()
        if self.has_fail():
            fails = [r for r in self.results if r.status == "FAIL"]
            print("Repos with failure:")
            for r in fails:
                print(f"  - {r.repo_id}: {r.action} — {r.detail}")
            print()


def find_hub_root(script_file: Path) -> Path:
    here = script_file.resolve()
    for candidate in (here, *here.parents):
        if (candidate / "AGENTS.md").is_file() and (
            candidate / "setting" / "repos.manifest.json"
        ).is_file():
            return candidate
    return here.parents[3]


def scripts_rel(hub_root: Path) -> str:
    for name in ORCHESTRATOR_DIR_NAMES:
        if (hub_root / name / "scripts" / "bootstrap.sh").is_file():
            return f"{name}/scripts"
    for name in ORCHESTRATOR_DIR_NAMES:
        if (hub_root / name / "scripts").is_dir():
            return f"{name}/scripts"
    return "orchestrator/scripts"


def bootstrap_cmd(hub_root: Path, repo_id: str) -> str:
    return f"./{scripts_rel(hub_root)}/bootstrap.sh --only {repo_id}"


def load_json(path: Path) -> dict:
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}
    return data if isinstance(data, dict) else {}


def load_hub_owned(hub_root: Path) -> set[str]:
    data = load_json(hub_root / "setting" / "routing.json")
    return {str(item).strip() for item in (data.get("hub_owned_repos") or []) if str(item).strip()}


def load_manifest_entries(hub_root: Path) -> List[Tuple[str, Path]]:
    data = load_json(hub_root / "setting" / "repos.manifest.json")
    entries: List[Tuple[str, Path]] = []
    for item in data.get("repos", []):
        rid = str(item.get("id", "")).strip()
        if not rid:
            continue
        rel = str(item.get("path", f"repos/{rid}")).strip()
        resolved = _confined_manifest_path(hub_root, rel)
        if resolved is None:
            continue
        entries.append((rid, resolved))
    return entries


def _confined_manifest_path(hub_root: Path, rel: str) -> Path | None:
    raw = (rel or "").strip().replace("\\", "/")
    if not raw:
        return None
    candidate = Path(raw)
    if candidate.is_absolute() or raw.startswith("/"):
        return None
    if ".." in Path(raw).parts:
        return None
    root_res = hub_root.resolve()
    full = (root_res / raw).resolve()
    try:
        full.relative_to(root_res)
    except ValueError:
        return None
    return full


def is_hub_owned_name(name: str, owned: set[str]) -> bool:
    return name in owned


def discover_repos(hub_root: Path) -> List[Repo]:
    repos: List[Repo] = [Repo(id="hub", path=hub_root, is_hub=True)]
    seen_paths: set[Path] = {hub_root.resolve()}
    owned = load_hub_owned(hub_root)
    manifest = load_manifest_entries(hub_root)

    for rid, path in manifest:
        if path in seen_paths:
            continue
        if path.is_dir() and (path / ".git").exists():
            repos.append(Repo(id=rid, path=path))
            seen_paths.add(path)

    repos_dir = hub_root / "repos"
    if repos_dir.is_dir():
        for child in sorted(repos_dir.iterdir(), key=lambda p: p.name.lower()):
            if not child.is_dir():
                continue
            if is_hub_owned_name(child.name, owned):
                continue
            resolved = child.resolve()
            if resolved in seen_paths:
                continue
            if (child / ".git").exists():
                repos.append(Repo(id=child.name, path=child))
                seen_paths.add(resolved)
    return repos


def manifest_repos_without_git(hub_root: Path, discovered_paths: set[Path]) -> List[Tuple[str, Path, str]]:
    """Manifest repos that do not yet enter sync (no git clone)."""
    missing: List[Tuple[str, Path, str]] = []
    owned = load_hub_owned(hub_root)
    for rid, path in load_manifest_entries(hub_root):
        if path in discovered_paths:
            continue
        if is_hub_owned_name(rid, owned) or is_hub_owned_name(path.name, owned):
            continue
        if not path.is_dir():
            missing.append((rid, path, "missing dir"))
        else:
            missing.append((rid, path, "no .git"))
    return missing


def hub_owned_entries(hub_root: Path) -> List[Tuple[str, Path]]:
    owned = load_hub_owned(hub_root)
    out: List[Tuple[str, Path]] = []
    for name in sorted(owned, key=str.lower):
        out.append((name, (hub_root / "repos" / name).resolve()))
    return out


def run_git(
    cwd: Path, args: Sequence[str], *, check: bool = False
) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        text=True,
        capture_output=True,
        check=check,
    )


def git_ok(cwd: Path, *args: str) -> Tuple[bool, str, str]:
    cp = run_git(cwd, args)
    out = (cp.stdout or "").strip()
    err = (cp.stderr or "").strip()
    return cp.returncode == 0, out, err


def short_err(stderr: str, stdout: str = "", limit: int = 200) -> str:
    text = stderr or stdout or "unknown error"
    text = " ".join(text.split())
    if len(text) > limit:
        return text[: limit - 1] + "…"
    return text


def branch_name(cwd: Path) -> str:
    ok, out, _ = git_ok(cwd, "rev-parse", "--abbrev-ref", "HEAD")
    return out if ok else "?"


def is_dirty(cwd: Path) -> bool:
    ok, out, _ = git_ok(cwd, "status", "--porcelain")
    return ok and bool(out)


def porcelain_summary(cwd: Path) -> str:
    ok, out, _ = git_ok(cwd, "status", "--porcelain")
    if not ok or not out:
        return "clean"
    counts: Dict[str, int] = {}
    for line in out.splitlines():
        code = (line[:2] if len(line) >= 2 else "??").strip() or "??"
        key = code[0] if code[0] != "?" else "?"
        if code == "??":
            key = "?"
        elif "M" in code:
            key = "M"
        elif "A" in code:
            key = "A"
        elif "D" in code:
            key = "D"
        elif "R" in code:
            key = "R"
        else:
            key = code.replace(" ", "") or "?"
        counts[key] = counts.get(key, 0) + 1
    return ",".join(f"{k}{v}" for k, v in sorted(counts.items()))


def ahead_behind(cwd: Path) -> str:
    ok, _, _ = git_ok(cwd, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
    if not ok:
        return "no upstream"
    ok, out, _ = git_ok(cwd, "rev-list", "--left-right", "--count", "HEAD...@{u}")
    if not ok or not out:
        return "?"
    parts = out.split()
    if len(parts) != 2:
        return out
    ahead, behind = parts
    return f"↑{ahead} ↓{behind}"


def has_remote(cwd: Path) -> bool:
    ok, out, _ = git_ok(cwd, "remote")
    return ok and bool(out.strip())


def commits_ahead(cwd: Path) -> int:
    ok, _, _ = git_ok(cwd, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
    if not ok:
        ok2, out2, _ = git_ok(cwd, "rev-list", "--count", "HEAD")
        return int(out2) if ok2 and out2.isdigit() else 0
    ok, out, _ = git_ok(cwd, "rev-list", "--count", "@{u}..HEAD")
    if ok and out.isdigit():
        return int(out)
    return 0


def list_changed_paths(cwd: Path) -> List[str]:
    ok, out, _ = git_ok(cwd, "status", "--porcelain")
    if not ok:
        return []
    paths = []
    for line in out.splitlines():
        if len(line) < 4:
            continue
        path = line[3:]
        if " -> " in path:
            path = path.split(" -> ", 1)[1]
        paths.append(path.strip())
    return paths


def has_secret_paths(paths: Sequence[str]) -> List[str]:
    bad = []
    for p in paths:
        for pat in SECRET_PATTERNS:
            if pat.search(p.replace("\\", "/")):
                bad.append(p)
                break
    return bad


def print_status(
    repos: Sequence[Repo],
    hub_root: Path,
    only: Optional[str] = None,
) -> None:
    print(f"{'ID':<32} {'BRANCH':<16} {'DIRTY':<12} {'AHEAD/BEHIND':<14} MSG?")
    print("-" * 90)
    for r in repos:
        if only and r.id != only:
            continue
        dirty = is_dirty(r.path)
        print(
            f"{r.id:<32} {branch_name(r.path):<16} {porcelain_summary(r.path):<12} "
            f"{ahead_behind(r.path):<14} {'yes' if dirty else 'no'}"
        )
    discovered_paths = {r.path.resolve() for r in repos}
    for rid, path, reason in manifest_repos_without_git(hub_root, discovered_paths):
        if only and rid != only:
            continue
        hint = bootstrap_cmd(hub_root, rid)
        label = "clone" if reason == "missing dir" else "bootstrap"
        print(f"{rid:<32} {'—':<16} {reason:<12} {'—':<14} ({label}: {hint})")
    if not only or only == "hub":
        for rid, path in hub_owned_entries(hub_root):
            state = "hub-owned" if path.is_dir() else "missing dir"
            print(f"{rid:<32} {'—':<16} {state:<12} {'—':<14} (commit on hub)")


def parse_msg_args(raw: Sequence[str]) -> Dict[str, str]:
    messages: Dict[str, str] = {}
    for item in raw:
        if "=" not in item:
            raise SystemExit(f"invalid --msg (use ID=text): {item}")
        rid, text = item.split("=", 1)
        rid = rid.strip()
        text = text.strip()
        if not rid or not text:
            raise SystemExit(f"invalid --msg (use ID=text): {item}")
        messages[rid] = text
    return messages


def load_messages_file(path: Path) -> Dict[str, str]:
    text = path.read_text(encoding="utf-8")
    data: dict
    if path.suffix.lower() in {".json"}:
        data = json.loads(text)
    else:
        text_stripped = text.strip()
        if text_stripped.startswith("{"):
            data = json.loads(text_stripped)
        else:
            data = {}
            for line in text.splitlines():
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if ":" not in line:
                    continue
                k, v = line.split(":", 1)
                data[k.strip()] = v.strip().strip("\"'")
    return {str(k): str(v) for k, v in data.items()}


def prompt_message(repo_id: str) -> str:
    print(f"\nCommit message for [{repo_id}] (empty = skip commit):")
    try:
        return input("> ").strip()
    except EOFError:
        return ""


def do_commit(
    repo: Repo,
    message: str,
    report: Report,
    *,
    dry_run: bool,
) -> None:
    if not is_dirty(repo.path):
        report.add(repo.id, "commit", "SKIP", "working tree clean")
        print(f"[{repo.id}] commit SKIP: clean")
        return

    secrets = has_secret_paths(list_changed_paths(repo.path))
    if secrets:
        detail = f"sensitive files: {', '.join(secrets[:5])}"
        report.add(repo.id, "commit", "FAIL", detail)
        print(f"[{repo.id}] commit FAIL: {detail}")
        return

    if not message:
        report.add(repo.id, "commit", "SKIP", "no message")
        print(f"[{repo.id}] commit SKIP: no message")
        return

    if dry_run:
        report.add(repo.id, "commit", "SKIP", f"dry-run: {message[:60]}")
        print(f"[{repo.id}] commit SKIP (dry-run): {message[:60]}")
        return

    ok, _, err = git_ok(repo.path, "add", "-A")
    if not ok:
        report.add(repo.id, "commit", "FAIL", short_err(err))
        print(f"[{repo.id}] commit FAIL: {short_err(err)}")
        return

    secrets = has_secret_paths(list_changed_paths(repo.path))
    if secrets:
        run_git(repo.path, ["reset", "HEAD"])
        detail = f"sensitive files: {', '.join(secrets[:5])}"
        report.add(repo.id, "commit", "FAIL", detail)
        print(f"[{repo.id}] commit FAIL: {detail}")
        return

    cp = subprocess.run(
        ["git", "commit", "-m", message],
        cwd=str(repo.path),
        text=True,
        capture_output=True,
    )
    if cp.returncode != 0:
        detail = short_err(cp.stderr or "", cp.stdout or "")
        if "nothing to commit" in (cp.stdout or "").lower() or "nothing to commit" in (
            cp.stderr or ""
        ).lower():
            report.add(repo.id, "commit", "SKIP", "nothing to commit")
            print(f"[{repo.id}] commit SKIP: nothing to commit")
            return
        report.add(repo.id, "commit", "FAIL", detail)
        print(f"[{repo.id}] commit FAIL: {detail}")
        return

    report.add(repo.id, "commit", "OK", message.splitlines()[0][:80])
    print(f"[{repo.id}] commit OK")


def do_pull(repo: Repo, report: Report, *, dry_run: bool) -> None:
    if not has_remote(repo.path):
        report.add(repo.id, "pull", "SKIP", "no remote")
        print(f"[{repo.id}] pull SKIP: no remote")
        return

    if is_dirty(repo.path):
        detail = "working tree dirty — commit, stash, or discard before pull"
        report.add(repo.id, "pull", "FAIL", detail)
        print(f"[{repo.id}] pull FAIL: {detail}")
        return

    if dry_run:
        report.add(repo.id, "pull", "SKIP", "dry-run")
        print(f"[{repo.id}] pull SKIP (dry-run)")
        return

    ok, out, err = git_ok(repo.path, "pull", "--rebase")
    if ok:
        combined = (out + "\n" + err).lower()
        if "already up to date" in combined or "já está atualizado" in combined:
            report.add(repo.id, "pull", "SKIP", "already up to date")
            print(f"[{repo.id}] pull SKIP: already up to date")
        else:
            summary = short_err("", out or err, limit=80)
            report.add(repo.id, "pull", "OK", summary or "updated")
            print(f"[{repo.id}] pull OK")
        return

    detail = short_err(err, out)
    report.add(repo.id, "pull", "FAIL", detail)
    print(f"[{repo.id}] pull FAIL: {detail}")


def do_push(repo: Repo, report: Report, *, dry_run: bool) -> None:
    if not has_remote(repo.path):
        report.add(repo.id, "push", "SKIP", "no remote")
        print(f"[{repo.id}] push SKIP: no remote")
        return

    ahead = commits_ahead(repo.path)
    ok_up, _, _ = git_ok(
        repo.path, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}"
    )
    if ahead == 0 and ok_up:
        report.add(repo.id, "push", "SKIP", "already synced")
        print(f"[{repo.id}] push SKIP: already synced")
        return

    if dry_run:
        report.add(repo.id, "push", "SKIP", f"dry-run (ahead={ahead})")
        print(f"[{repo.id}] push SKIP (dry-run)")
        return

    ok, out, err = git_ok(repo.path, "push")
    if ok:
        report.add(repo.id, "push", "OK", "sent")
        print(f"[{repo.id}] push OK")
        return

    combined = (err + "\n" + out).lower()
    if "rejected" in combined or "fetch first" in combined or "non-fast-forward" in combined:
        print(f"[{repo.id}] push rejected — pull --rebase…")
        ok_r, _, err_r = git_ok(repo.path, "pull", "--rebase")
        if not ok_r:
            report.add(repo.id, "push", "FAIL", f"rebase: {short_err(err_r)}")
            print(f"[{repo.id}] push FAIL: rebase — {short_err(err_r)}")
            return
        ok2, out2, err2 = git_ok(repo.path, "push")
        if ok2:
            report.add(repo.id, "push", "OK", "rebase + push")
            print(f"[{repo.id}] push OK (after rebase)")
            return
        report.add(repo.id, "push", "FAIL", short_err(err2, out2))
        print(f"[{repo.id}] push FAIL: {short_err(err2, out2)}")
        return

    if "has no upstream" in combined or "no upstream" in combined:
        ok3, out3, err3 = git_ok(repo.path, "push", "-u", "origin", "HEAD")
        if ok3:
            report.add(repo.id, "push", "OK", "push -u origin HEAD")
            print(f"[{repo.id}] push OK (-u)")
            return
        report.add(repo.id, "push", "FAIL", short_err(err3, out3))
        print(f"[{repo.id}] push FAIL: {short_err(err3, out3)}")
        return

    report.add(repo.id, "push", "FAIL", short_err(err, out))
    print(f"[{repo.id}] push FAIL: {short_err(err, out)}")


def filter_repos(
    repos: Sequence[Repo], hub_root: Path, only: Optional[str]
) -> List[Repo]:
    if not only:
        return list(repos)
    matched = [r for r in repos if r.id == only]
    if matched:
        return matched
    discovered_paths = {r.path.resolve() for r in repos}
    for rid, path, reason in manifest_repos_without_git(hub_root, discovered_paths):
        if rid == only:
            raise SystemExit(
                f"Repo [{rid}] is in the manifest but has no git ({reason}). "
                f"Run: {bootstrap_cmd(hub_root, rid)}"
            )
    owned = load_hub_owned(hub_root)
    if only in owned:
        raise SystemExit(
            f"Repo [{only}] is hub-owned. The commit goes in the hub git, not in a clone."
        )
    raise SystemExit(f"Repo not found: {only}")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Commit and push of the hub and of clones in repos/*/"
    )
    p.add_argument("--status", action="store_true", help="Show state only (no changes)")
    p.add_argument("--dry-run", action="store_true", help="Simulate commit/push")
    p.add_argument("--commit-only", action="store_true", help="Commit only")
    p.add_argument("--push-only", action="store_true", help="Push only")
    p.add_argument(
        "--pull-only",
        action="store_true",
        help="Only pull --rebase (update local clones)",
    )
    p.add_argument("--only", metavar="ID", help="Limit to one repo (hub|manifest id)")
    p.add_argument(
        "--msg",
        action="append",
        default=[],
        metavar="ID=text",
        help="Commit message per repo (repeatable)",
    )
    p.add_argument(
        "--messages-file",
        metavar="PATH",
        help="JSON file or id: message lines",
    )
    p.add_argument(
        "-y",
        "--yes",
        action="store_true",
        help="Do not prompt; require --msg for each dirty repo",
    )
    return p


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    hub_root = find_hub_root(Path(__file__))
    if not (hub_root / ".git").exists():
        print(f"Error: hub has no .git in {hub_root}", file=sys.stderr)
        return 1

    repos = filter_repos(discover_repos(hub_root), hub_root, args.only)
    report = Report()

    if args.status:
        print_status(repos, hub_root, args.only)
        report.add("—", "status", "OK", f"{len(repos)} repo(s)")
        report.print_final()
        return 0

    if args.pull_only and (args.commit_only or args.push_only):
        print(
            "Error: --pull-only does not combine with --commit-only or --push-only",
            file=sys.stderr,
        )
        return 1

    messages = parse_msg_args(args.msg)
    if args.messages_file:
        messages.update(load_messages_file(Path(args.messages_file)))

    do_pull_phase = True
    do_commit_phase = not args.push_only and not args.pull_only
    do_push_phase = not args.commit_only and not args.pull_only

    print_status(repos, hub_root, args.only)
    print()

    if do_pull_phase:
        for r in repos:
            do_pull(r, report, dry_run=args.dry_run)
        print()

    if do_commit_phase:
        dirty_repos = [r for r in repos if is_dirty(r.path)]
        if args.yes:
            missing = [r.id for r in dirty_repos if r.id not in messages]
            if missing:
                print(
                    f"Error: -y requires --msg for each dirty repo: {', '.join(missing)}",
                    file=sys.stderr,
                )
                for mid in missing:
                    report.add(mid, "commit", "FAIL", "missing --msg")
                report.print_final()
                return 1

        for r in repos:
            if not is_dirty(r.path):
                report.add(r.id, "commit", "SKIP", "clean")
                continue
            msg = messages.get(r.id, "")
            if not msg and not args.yes and sys.stdin.isatty():
                msg = prompt_message(r.id)
            do_commit(r, msg, report, dry_run=args.dry_run)

    if do_push_phase:
        for r in repos:
            do_push(r, report, dry_run=args.dry_run)

    report.print_final()
    return 1 if report.has_fail() else 0


if __name__ == "__main__":
    sys.exit(main())
