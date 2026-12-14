#!/usr/bin/env python3
"""Cross-check setting/ JSON files. --template = skeleton hub; --instance = filled fork."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from _setting_io import (
    check_schema_version,
    hub_root_from_file,
    load_json,
    load_manifest,
    manifest_repo_entries,
    norm_rel,
    path_confined,
)

TUTORIAL_STATES = frozenset({"pending", "on", "skipped", "done"})
ROUTING_REPO_REF_RE = re.compile(r"repos/([A-Za-z0-9_.-]+)")


def validate_init(root: Path, errors: list[str], warnings: list[str]) -> dict:
    path = root / "setting" / "init.json"
    if not path.is_file():
        errors.append("init: setting/init.json missing")
        return {}
    try:
        data = load_json(path)
    except (OSError, json.JSONDecodeError):
        errors.append("init: setting/init.json invalid JSON")
        return {}
    check_schema_version(data, "init", errors, warnings)
    tutorial = str(data.get("tutorial") or "").strip()
    if tutorial not in TUTORIAL_STATES:
        errors.append("init: tutorial must be pending, on, skipped, or done")
    if not data.get("started"):
        warnings.append(
            "init: started=false — template not started; instance checks may be skipped"
        )
    return data


def validate_language(root: Path, errors: list[str], warnings: list[str]) -> dict:
    path = root / "setting" / "language.json"
    if not path.is_file():
        errors.append("language: setting/language.json missing")
        return {}
    try:
        data = load_json(path)
    except (OSError, json.JSONDecodeError):
        errors.append("language: setting/language.json invalid JSON")
        return {}
    check_schema_version(data, "language", errors, warnings)
    for key in ("chat", "template"):
        if not str(data.get(key) or "").strip():
            errors.append(f"language: {key} missing")
    repos_map = data.get("repos")
    if repos_map is not None and not isinstance(repos_map, dict):
        errors.append("language: repos must be a map")
    if not data.get("asked"):
        warnings.append("language: asked=false — start languages not chosen yet")
    manifest = load_manifest(root)
    repos_map = repos_map if isinstance(repos_map, dict) else {}
    for item in manifest_repo_entries(manifest):
        rid = str(item.get("id") or "").strip()
        rel = str(item.get("path") or f"repos/{rid}").strip()
        if not rid:
            continue
        clone = root / rel
        if clone.is_dir() and (clone / ".git").exists():
            if not str(repos_map.get(rid) or "").strip():
                warnings.append(
                    f"language: repo {rid} cloned without repos[{rid}]; default en-US"
                )
    return data


def validate_manifest(root: Path, errors: list[str], warnings: list[str]) -> tuple[dict, list[dict]]:
    path = root / "setting" / "repos.manifest.json"
    if not path.is_file():
        errors.append("manifest: setting/repos.manifest.json missing")
        return {}, []
    try:
        data = load_json(path)
    except (OSError, json.JSONDecodeError):
        errors.append("manifest: invalid JSON")
        return {}, []
    check_schema_version(data, "manifest", errors, warnings)
    entries = manifest_repo_entries(data)
    if data and "repos" in data and not isinstance(data.get("repos"), list):
        errors.append("manifest: repos must be an array")
        entries = []
    seen_ids: set[str] = set()
    seen_paths: set[str] = set()
    for repo in entries:
        rid = str(repo.get("id") or "").strip()
        if not rid:
            errors.append("manifest: repo entry missing id")
            continue
        if rid in seen_ids:
            errors.append(f"manifest: duplicate id {rid}")
        seen_ids.add(rid)
        rel = str(repo.get("path") or f"repos/{rid}").strip()
        if not path_confined(rel):
            errors.append(f"manifest: invalid path for {rid}: {rel}")
        else:
            nrel = norm_rel(rel)
            if nrel in seen_paths:
                errors.append(f"manifest: duplicate path {nrel}")
            seen_paths.add(nrel)
    return data, entries


def validate_routing(
    root: Path,
    manifest_entries: list[dict],
    errors: list[str],
    warnings: list[str],
    *,
    instance_mode: bool,
    init_data: dict,
) -> dict:
    path = root / "setting" / "routing.json"
    if not path.is_file():
        errors.append("routing: setting/routing.json missing")
        return {}
    try:
        data = load_json(path)
    except (OSError, json.JSONDecodeError):
        errors.append("routing: invalid JSON")
        return {}
    check_schema_version(data, "routing", errors, warnings)

    manifest_ids_map = {
        str(r.get("id") or "").strip(): norm_rel(str(r.get("path") or "").strip() or f"repos/{r.get('id')}")
        for r in manifest_entries
        if str(r.get("id") or "").strip()
    }
    owned = {norm_rel(f"repos/{name}") for name in (data.get("hub_owned_repos") or []) if str(name).strip()}
    owned_ids = {str(name).strip() for name in (data.get("hub_owned_repos") or []) if str(name).strip()}

    for name in owned_ids:
        if name in manifest_ids_map:
            errors.append(f"routing: hub_owned_repos {name} conflicts with manifest clone id")

    for repo_id, mpath in manifest_ids_map.items():
        if mpath in owned or repo_id in owned_ids:
            errors.append(f"routing: manifest path {mpath} conflicts with hub_owned_repos")

    children = [c for c in (data.get("children") or []) if isinstance(c, dict)]
    child_ids: set[str] = set()
    for child in children:
        cid = str(child.get("id") or "").strip()
        if not cid:
            errors.append("routing: child missing id")
            continue
        if cid in child_ids:
            errors.append(f"routing: duplicate child id {cid}")
        child_ids.add(cid)
        in_manifest = child.get("in_manifest", True)
        if in_manifest is not False and cid not in manifest_ids_map:
            errors.append(f"routing: child {cid} not in repos.manifest.json")
        if in_manifest is False and cid not in manifest_ids_map and instance_mode:
            rel = str(child.get("path") or "").strip()
            if not rel:
                warnings.append(f"routing: child {cid} in_manifest=false without path")

    proxy_groups = [g for g in (data.get("proxy_groups") or []) if isinstance(g, dict)]
    started = bool(init_data.get("started"))
    for group in proxy_groups:
        gdir = str(group.get("dir") or "").strip()
        if not gdir:
            errors.append("routing: proxy_group missing dir")
            continue
        full = root / gdir
        if not full.is_dir():
            if instance_mode or started:
                errors.append(f"routing: proxy group folder missing — {gdir}")
            else:
                warnings.append(f"routing: proxy group folder missing — {gdir}")

    if instance_mode and manifest_entries:
        if not children:
            warnings.append("routing: instance mode but children[] empty while manifest has repos")
        for rid in manifest_ids_map:
            if rid not in child_ids:
                warnings.append(f"routing: manifest id {rid} missing from routing.json children")

    return data


def validate_routing_md(
    root: Path,
    manifest_entries: list[dict],
    routing_data: dict,
    warnings: list[str],
    *,
    instance_mode: bool,
) -> None:
    if not instance_mode:
        return
    path = root / "setting" / "ROUTING.md"
    if not path.is_file():
        warnings.append("routing.md: setting/ROUTING.md missing")
        return
    text = path.read_text(encoding="utf-8", errors="replace")
    manifest_ids_set = {str(r.get("id") or "").strip() for r in manifest_entries if str(r.get("id") or "").strip()}
    child_ids = {
        str(c.get("id") or "").strip()
        for c in (routing_data.get("children") or [])
        if isinstance(c, dict) and str(c.get("id") or "").strip()
    }
    known = manifest_ids_set | child_ids
    table_ids: set[str] = set()
    for repo_ref in ROUTING_REPO_REF_RE.findall(text):
        if repo_ref in {"<id>", "id"}:
            continue
        table_ids.add(repo_ref)
        if repo_ref not in known:
            warnings.append(f"routing.md: table cites repos/{repo_ref} not in manifest/children")
    for rid in manifest_ids_set:
        if rid and rid not in table_ids:
            warnings.append(f"routing.md: manifest id {rid} not found in routing table (heuristic)")


def validate_imports(root: Path, errors: list[str], warnings: list[str]) -> None:
    path = root / "setting" / "imports.json"
    if not path.is_file():
        return
    try:
        data = load_json(path)
    except (OSError, json.JSONDecodeError):
        errors.append("imports: setting/imports.json invalid JSON")
        return
    check_schema_version(data, "imports", errors, warnings)
    sources = data.get("sources")
    if sources is not None and not isinstance(sources, list):
        errors.append("imports: sources must be a list")


def run_validate(root: Path, *, instance_mode: bool) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    init_data = validate_init(root, errors, warnings)
    validate_language(root, errors, warnings)
    validate_imports(root, errors, warnings)
    _manifest_data, entries = validate_manifest(root, errors, warnings)
    routing_data = validate_routing(
        root,
        entries,
        errors,
        warnings,
        instance_mode=instance_mode,
        init_data=init_data,
    )
    if instance_mode:
        validate_routing_md(root, entries, routing_data, warnings, instance_mode=True)
    elif entries:
        warnings.append(
            "manifest: repos declared — use --instance for full cross-checks"
        )
    return errors, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate setting/ JSON consistency")
    parser.add_argument(
        "--instance",
        action="store_true",
        help="Full fork checks including ROUTING.md heuristics (default: --template)",
    )
    parser.add_argument("--root", type=Path, default=None, help="Hub root")
    args = parser.parse_args(argv)
    instance_mode = bool(args.instance)
    root = (args.root or hub_root_from_file(Path(__file__))).resolve()

    if not (root / "AGENTS.md").is_file():
        print(f"FAIL: AGENTS.md missing in {root}", file=sys.stderr)
        return 1

    errors, warnings = run_validate(root, instance_mode=instance_mode)
    for w in warnings:
        print(f"WARN: {w}")
    if errors:
        for e in errors:
            print(f"FAIL: {e}", file=sys.stderr)
        print(
            f"validate_setting: {len(errors)} error(s), {len(warnings)} warning(s)",
            file=sys.stderr,
        )
        return 1
    mode_label = "instance" if instance_mode else "template"
    print(f"validate_setting: OK ({len(warnings)} warning(s)) mode={mode_label} root={root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())