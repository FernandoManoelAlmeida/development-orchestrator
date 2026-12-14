#!/usr/bin/env python3
"""Import skills, rules, and agents from a local path or git URL into orchestrator/."""
from __future__ import annotations

import argparse
import hashlib
import subprocess
import sys
from pathlib import Path

def _ensure_hub_on_path() -> Path:
    here = Path(__file__).resolve()
    for candidate in (here.parent, *here.parents):
        if (candidate / "AGENTS.md").is_file() and (candidate / "setting").is_dir():
            if str(candidate) not in sys.path:
                sys.path.insert(0, str(candidate))
            return candidate
    raise SystemExit("Error: hub root not found (AGENTS.md + setting/).")


_ensure_hub_on_path()

from orchestrator.imports.apply import (  # noqa: E402
    apply_items,
    update_imports_manifest,
)
from orchestrator.imports.discover import discover_pack  # noqa: E402


def hub_root() -> Path:
    return _ensure_hub_on_path()


def _cache_dir(hub: Path, url: str) -> Path:
    slug = hashlib.sha256(url.encode()).hexdigest()[:16]
    return hub / ".orchestrator" / "import-cache" / slug


def _git_clone(url: str, dest: Path, ref: str | None) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        subprocess.run(
            ["git", "-C", str(dest), "fetch", "--depth", "1", "origin", ref or "HEAD"],
            check=False,
        )
        subprocess.run(
            ["git", "-C", str(dest), "checkout", ref or "FETCH_HEAD"],
            check=True,
        )
        return
    cmd = ["git", "clone", "--depth", "1"]
    if ref:
        cmd.extend(["--branch", ref])
    cmd.extend([url, str(dest)])
    subprocess.run(cmd, check=True)


def _resolve_pack(base: Path, pack_root: str | None) -> Path:
    base = base.resolve()
    if pack_root:
        pack = (base / pack_root).resolve()
    else:
        pack = base
    if not pack.is_dir():
        raise SystemExit(f"Error: pack root not found: {pack}")
    return pack


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Import toolkit into orchestrator/.")
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--from", dest="from_path", metavar="PATH", help="Local toolkit path")
    src.add_argument("--git", dest="git_url", metavar="URL", help="Git repository URL")
    parser.add_argument("--ref", metavar="REF", help="Git ref (branch/tag) for --git")
    parser.add_argument(
        "--pack-root",
        metavar="SUBDIR",
        default=None,
        help="Subdirectory inside path or clone that holds the pack",
    )
    parser.add_argument("--dry-run", action="store_true", help="List items only")
    parser.add_argument(
        "--mode",
        choices=("skip", "merge", "force"),
        default="skip",
        help="When destination exists (default: skip)",
    )
    parser.add_argument("--max-files", type=int, default=500)
    parser.add_argument("--max-mb", type=int, default=50)
    parser.add_argument(
        "--no-bootstrap",
        action="store_true",
        help="Do not run bootstrap --host-only after import",
    )
    parser.add_argument(
        "--no-manifest-update",
        action="store_true",
        help="Do not append to setting/imports.json",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    root = hub_root()
    max_bytes = args.max_mb * 1024 * 1024

    source_type = "path"
    source_label = ""
    base: Path

    if args.from_path:
        base = Path(args.from_path).expanduser()
        if not base.is_absolute():
            base = (root / base).resolve()
        source_label = str(base)
    else:
        source_type = "git"
        url = args.git_url or ""
        source_label = url
        base = _cache_dir(root, url)
        try:
            _git_clone(url, base, args.ref)
        except subprocess.CalledProcessError as exc:
            print(f"Error: git clone failed: {exc}", file=sys.stderr)
            return 1

    pack = _resolve_pack(base, args.pack_root)
    items, discover_warnings = discover_pack(
        pack, root, max_files=args.max_files, max_bytes=max_bytes
    )

    for w in discover_warnings:
        print(f"WARN: {w}")

    if not items:
        print("No importable items found.")
        return 0

    print(f"Pack: {pack}")
    print(f"{'KIND':<8} {'SLUG':<24} {'ORIGIN':<28} DESTINATION")
    for item in items:
        rel_dst = item.dst.relative_to(root).as_posix()
        print(f"{item.kind:<8} {item.slug:<24} {item.origin:<28} {rel_dst}")

    if args.dry_run:
        print(f"\nDry run: {len(items)} item(s).")
        return 0

    applied = apply_items(items, args.mode)
    print(f"\nCopied: {len(applied.copied)}  Merged: {len(applied.merged)}  Skipped: {len(applied.skipped)}")
    for w in applied.warnings:
        print(f"WARN: {w}")

    if not args.no_manifest_update and (applied.copied or applied.merged):
        update_imports_manifest(
            root,
            source_type=source_type,
            source_label=source_label,
            items=items,
            applied=applied,
        )
        print("Updated setting/imports.json")

    if not args.no_bootstrap and (applied.copied or applied.merged):
        bootstrap = root / "orchestrator" / "scripts" / "bootstrap.py"
        code = subprocess.run(
            [sys.executable, str(bootstrap), "--host-only"],
            cwd=root,
        ).returncode
        if code != 0:
            print("Warning: bootstrap --host-only exited with", code, file=sys.stderr)
            return code

    return 0


if __name__ == "__main__":
    raise SystemExit(main())