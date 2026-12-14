#!/usr/bin/env python3
"""Shared loading helpers for harness tools (smoke, validate_setting)."""
from __future__ import annotations

import json
from pathlib import Path

SUPPORTED_SCHEMA_VERSION = 1


def hub_root_from_file(here: Path) -> Path:
    for candidate in (here.resolve(), *here.resolve().parents):
        if (candidate / "AGENTS.md").is_file() and (candidate / "setting").is_dir():
            return candidate
    raise ValueError(f"hub root not found from {here}")


def load_json(path: Path) -> dict:
    with path.open(encoding="utf-8") as f:
        data = json.load(f)
    return data if isinstance(data, dict) else {}


def schema_version(data: dict) -> int | None:
    if not data:
        return None
    raw = data.get("schemaVersion")
    if raw is None:
        return None
    try:
        return int(raw)
    except (TypeError, ValueError):
        return None


def check_schema_version(data: dict, label: str, errors: list[str], warnings: list[str]) -> None:
    ver = schema_version(data)
    if ver is None:
        return
    if ver > SUPPORTED_SCHEMA_VERSION:
        warnings.append(
            f"{label}: schemaVersion {ver} is newer than supported {SUPPORTED_SCHEMA_VERSION}"
        )
    elif ver < 1:
        errors.append(f"{label}: unsupported schemaVersion {ver}")


def manifest_repo_entries(data: dict) -> list[dict]:
    repos = data.get("repos")
    if isinstance(repos, list):
        return [r for r in repos if isinstance(r, dict)]
    return []


def load_manifest(root: Path) -> dict:
    path = root / "setting" / "repos.manifest.json"
    if not path.is_file():
        return {}
    try:
        return load_json(path)
    except (OSError, json.JSONDecodeError):
        return {}


def manifest_ids(root: Path) -> set[str]:
    data = load_manifest(root)
    return {
        str(r.get("id") or "").strip()
        for r in manifest_repo_entries(data)
        if str(r.get("id") or "").strip()
    }


def norm_rel(path: str) -> str:
    return path.replace("\\", "/").strip().strip("/")


def path_confined(rel: str) -> bool:
    raw = (rel or "").strip().replace("\\", "/")
    if not raw or raw.startswith("/"):
        return False
    parts = Path(raw).parts
    return ".." not in parts