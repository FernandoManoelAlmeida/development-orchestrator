"""Detect host id from environment using orchestrator/hosts/registry.json."""
from __future__ import annotations

import json
import os
from pathlib import Path


def hosts_dir() -> Path:
    return Path(__file__).resolve().parent


def load_registry(path: Path | None = None) -> dict:
    reg_path = path or (hosts_dir() / "registry.json")
    with reg_path.open(encoding="utf-8") as f:
        data = json.load(f)
    return data if isinstance(data, dict) else {}


def _env_nonempty(name: str) -> bool:
    return bool(os.environ.get(name, "").strip())


def _match_detect(detect: dict) -> bool:
    if not detect:
        return False
    for name in detect.get("env_any") or []:
        if _env_nonempty(str(name)):
            return True
    term = os.environ.get("TERM_PROGRAM", "").lower()
    if detect.get("env_term_program"):
        if term == str(detect["env_term_program"]).lower():
            return True
    for val in detect.get("env_term_program_in") or []:
        if term == str(val).lower():
            return True
    if detect.get("env_term_program_contains"):
        if str(detect["env_term_program_contains"]).lower() in term:
            return True
    chrome = os.environ.get("CHROME_DESKTOP", "").lower()
    token = detect.get("env_chrome_desktop_contains")
    if token and str(token).lower() in chrome:
        return True
    return False


def resolve_ai_label(entry: dict) -> str:
    ai_if = entry.get("ai_if_env")
    if isinstance(ai_if, dict):
        env_name = str(ai_if.get("env") or "")
        if env_name and _env_nonempty(env_name):
            return str(ai_if.get("then") or entry.get("id") or "unknown")
        return str(ai_if.get("else") or entry.get("id") or "unknown")
    if entry.get("ai_from_term_program"):
        return os.environ.get("TERM_PROGRAM", "vscode")
    return str(entry.get("ai_default") or entry.get("id") or "unknown")


def detect_host(registry: dict | None = None) -> tuple[str, str]:
    reg = registry or load_registry()
    hosts = [h for h in (reg.get("hosts") or []) if isinstance(h, dict) and h.get("id") != "unknown"]
    hosts.sort(key=lambda h: int(h.get("priority") or 0), reverse=True)
    for entry in hosts:
        detect = entry.get("detect") or {}
        if _match_detect(detect):
            hid = str(entry.get("id") or "unknown")
            return hid, resolve_ai_label(entry)
    unknown = resolve_host_entry(reg, "unknown")
    return "unknown", resolve_ai_label(unknown)


def resolve_host_entry(registry: dict, host_id: str) -> dict:
    for entry in registry.get("hosts") or []:
        if isinstance(entry, dict) and str(entry.get("id")) == host_id:
            return entry
    for entry in registry.get("hosts") or []:
        if isinstance(entry, dict) and str(entry.get("id")) == "unknown":
            return entry
    return {"id": "unknown", "keep": [], "remove": [], "stubs": [], "hooks": [], "capabilities": {}}


def foreign_adapter_paths(registry: dict, active_host_id: str) -> list[str]:
    """Paths that belong to other hosts (keep + stub files), excluding active."""
    active = resolve_host_entry(registry, active_host_id)
    active_paths = set(active.get("keep") or []) | set(active.get("stubs") or [])
    foreign: set[str] = set()
    for entry in registry.get("hosts") or []:
        if not isinstance(entry, dict):
            continue
        hid = str(entry.get("id") or "")
        if hid == active_host_id or hid == "unknown":
            continue
        for rel in list(entry.get("keep") or []) + list(entry.get("stubs") or []):
            if rel and rel not in active_paths:
                foreign.add(rel)
    return sorted(foreign)

